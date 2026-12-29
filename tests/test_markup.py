import pathlib, sqlite3, tempfile, unittest
from store import Store, collection_to_markdown, to_markdown

SONG = dict(uri="spotify:track:abc", name="Song", artist="Artist", album="Al", artwork=None, duration_ms=200000)
OTHER = dict(SONG, uri="spotify:track:def", name="Other")
U, LINE = SONG["uri"], "one two three"


def sel(a, b, line=0, text=LINE):
    return [{"line_index": line, "line_text": text, "start": a, "end": b}]


class Base(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        self.path = pathlib.Path(d.name) / "n.db"
        self.s = Store(self.path); self.s.save_song(SONG); self.s.save_song(OTHER)

    def marks(self):
        return [(m["start"], m["end"], m["style"], m["color"]) for m in self.s.markup(U)["marks"]]


class Marks(Base):
    def test_a_highlight_keeps_the_hand_that_drew_it(self):
        hand = "104567765434123"
        self.s.paint(U, "highlight", 1, [{**sel(0, 13)[0], "hand": hand}])
        self.s.paint(U, "highlight", 3, sel(4, 7))
        self.s.paint(U, "underline", 1, [{**sel(0, 3)[0], "hand": hand}])
        self.assertEqual([(m["start"], m["style"], m["hand"]) for m in self.s.markup(U)["marks"]],
                         [(0, "highlight", hand), (0, "underline", ""), (4, "highlight", ""), (7, "highlight", hand)])
        for bad in ("2" + hand[1:], hand + "1", "x", 7, hand + "\n"):
            with self.assertRaises(ValueError): self.s.paint(U, "highlight", 1, [{**sel(0, 3)[0], "hand": bad}])

    def test_marks_from_before_hands_still_open(self):
        self.s.paint(U, "highlight", 1, sel(0, 3))
        with sqlite3.connect(self.path) as db: db.execute("ALTER TABLE marks DROP COLUMN hand")
        db.close()
        self.assertEqual([m["hand"] for m in Store(self.path).markup(U)["marks"]], [""])

    def test_pens(self):
        note = self.s.add_note(dict(uri=U, kind="sound", start_ms=1, body="x"))
        self.assertEqual(note["pen"], "sound")
        self.assertEqual(self.s.edit_note(note["id"], "y", "question")["pen"], "question")
        self.assertEqual(self.s.edit_note(note["id"], "z")["pen"], "question")
        for bad in ("crayon", 5):
            with self.assertRaises(ValueError): self.s.edit_note(note["id"], "y", bad)
            with self.assertRaises(ValueError): self.s.add_note(dict(uri=U, kind="sound", start_ms=1, body="x", pen=bad))
        section = self.s.add_note(dict(uri=U, kind="section", start_ms=1, end_ms=5, body="x", pen="rhyme"))
        self.assertEqual((section["pen"], self.s.edit_note(section["id"], "x", "rhyme")["pen"]), ("", ""))

    def test_notes_from_before_pens(self):
        self.s.add_note(dict(uri=U, kind="sound", start_ms=1, body="old"))
        with self.s._db() as db: db.execute("ALTER TABLE notes DROP COLUMN pen")
        self.assertEqual([(n["body"], n["pen"]) for n in Store(self.s.path).notes(U)], [("old", "sound")])

    def test_repaint_middle_splits(self):
        self.s.paint(U, "highlight", 1, sel(0, 13)); self.s.paint(U, "highlight", 2, sel(4, 7))
        self.assertEqual(self.marks(), [(0, 4, "highlight", 1), (4, 7, "highlight", 2), (7, 13, "highlight", 1)])

    def test_styles_are_independent_and_clearing_is_partial(self):
        self.s.paint(U, "highlight", 1, sel(0, 7)); self.s.paint(U, "underline", 3, sel(0, 7))
        self.s.paint(U, "highlight", None, sel(0, 3))
        self.assertEqual(self.marks(), [(0, 7, "underline", 3), (3, 7, "highlight", 1)])

    def test_bad_selection_changes_nothing(self):
        self.s.paint(U, "highlight", 1, sel(0, 7))
        for bad in (dict(style="x"), dict(color=6), dict(color=True), dict(ranges=[]), dict(ranges=sel(3, 3)),
                    dict(ranges=sel(0, 99)), dict(ranges=sel(0, 3) + sel(5, 99)), dict(uri="nope")):
            a = {"uri": U, "style": "highlight", "color": 2, "ranges": sel(0, 3), **bad}
            with self.subTest(bad), self.assertRaises(ValueError):
                self.s.paint(a["uri"], a["style"], a["color"], a["ranges"])
        self.assertEqual(self.marks(), [(0, 7, "highlight", 1)])

    def test_emoji_positions_count_like_a_browser(self):
        self.s.paint(U, "highlight", 1, sel(3, 5, text="😀 hi"))
        self.assertEqual(self.s.everything()[0]["marks"][0]["text"], "hi")

    def test_song_note_and_label_appear_in_search_and_export(self):
        self.s.save_song_note(U, " about grief "); self.s.label_color(1, "imagery"); self.s.paint(U, "highlight", 1, sel(0, 3))
        self.assertEqual(self.s.search("grief")[0]["song_note"], "about grief")
        md = to_markdown(self.s.everything())
        self.assertIn("about grief", md); self.assertIn("Highlighted (imagery): “one”", md)
        self.s.save_song_note(U, ""); self.assertEqual(self.s.search("grief"), [])

    def test_colors_start_named_and_stay_as_the_user_leaves_them(self):
        labels = lambda s: s.markup(U)["color_labels"]
        self.assertEqual(labels(self.s), {1: "Favorite line", 3: "Wordplay", 4: "Storytelling"})
        self.s.label_color(1, " Hook "); self.s.label_color(2, ""); self.s.label_color(3, None); self.s.label_color(4, None)
        self.assertEqual(labels(Store(self.path)), {1: "Hook", 2: ""})
        self.s.label_color(2, None)
        with self.assertRaises(ValueError): self.s.label_color(1, None)
        with self.assertRaises(ValueError): self.s.label_color(6, "x")

    def test_colors_already_in_use_are_kept_when_the_list_arrives(self):
        self.s.label_color(1, "imagery"); self.s.paint(U, "underline", 5, sel(0, 3)); self.s.paint(U, "rhyme", 2, sel(4, 7))
        db = sqlite3.connect(self.path); db.execute("DELETE FROM choices"); db.execute("DELETE FROM color_labels WHERE color>1"); db.commit(); db.close()
        self.assertEqual(Store(self.path).markup(U)["color_labels"], {1: "imagery", 3: "Wordplay", 4: "Storytelling", 5: ""})

    def test_a_performer_is_named_from_a_line_on(self):
        voices = lambda uri=U: [(v["line_index"], v["name"]) for v in Store(self.path).markup(uri)["voices"]]
        self.s.name_voice(U, 4, LINE, "  Guest   One "); self.s.name_voice(U, 0, LINE, "Artist")
        self.assertEqual(voices(), [(0, "Artist"), (4, "Guest One")]); self.assertEqual(voices(OTHER["uri"]), [])
        self.s.paint(U, "highlight", 1, sel(0, 3)); self.assertEqual(self.s.everything()[0]["performers"][1]["name"], "Guest One")
        self.s.name_voice(U, 4, LINE, "Two"); self.s.name_voice(U, 0, LINE, "")
        self.assertEqual(voices(), [(4, "Two")])
        for bad in (("x", 0), (U, -1), (U, None)):
            with self.subTest(bad), self.assertRaises(ValueError): self.s.name_voice(*bad, LINE, "A")

    def test_marks_only_song_is_exported(self):
        self.s.paint(OTHER["uri"], "underline", 2, sel(0, 3))
        self.assertEqual([x["name"] for x in self.s.everything()], ["Other"])


class Rhymes(Base):
    def test_narrower_settings_win(self):
        self.s.set_correction(U, "all", "ten", "tin"); self.s.set_correction(U, "song", "ten", "ton")
        self.assertEqual(self.s.rhyme_settings(U)["corrections"], {"ten": "ton"})
        self.assertEqual(self.s.rhyme_settings(OTHER["uri"])["corrections"], {"ten": "tin"})
        self.s.set_correction(U, "song", "ten", ""); self.assertEqual(self.s.rhyme_settings(U)["corrections"], {"ten": "tin"})

    def test_artist_accent_applies_everywhere_and_replaces_song_choice(self):
        self.s.set_accent(U, "song", "new_york"); self.s.set_accent(U, "artist", "southern")
        self.assertEqual({self.s.rhyme_settings(u)["accent"] for u in (U, OTHER["uri"])}, {"southern"})


class Collections(Base):
    def add(self, cid, **k):
        return self.s.save_pairing({"uri": U, "start_ms": 1000, "end_ms": 5000, "line_text": LINE, "film": "Heat", **k}, cid=cid)

    def test_flow(self):
        c = self.s.name_collection("Edits")["id"]
        a, b = self.add(c)["id"], self.add(c, uri=OTHER["uri"], scene="Diner")["id"]
        self.s.order_collection(c, [b, a])
        self.assertEqual([p["id"] for p in self.s.collection(c)["pairings"]], [b, a])
        for ids in ([a], [a, a], [a, b, 99], None):
            with self.assertRaises(ValueError): self.s.order_collection(c, ids)
        edited = self.s.save_pairing({"idea": "cut on snare", "uri": "ignored"}, pid=a)
        self.assertEqual((edited["film"], edited["idea"], edited["uri"]), ("", "cut on snare", U))
        md = collection_to_markdown(self.s.collection(c))
        self.assertIn("## 1. Other – Artist, 0:01–0:05", md); self.assertIn("- Scene: Diner", md)
        self.assertTrue(self.s.delete_collection(c)); self.assertIsNone(self.s.save_pairing({"idea": "x"}, pid=a))

    def test_rejects(self):
        c = self.s.name_collection("Edits")["id"]
        for bad in (dict(film=" "), dict(link="javascript:alert(1)"), dict(link="https://"), dict(uri="x"), dict(end_ms=10)):
            with self.subTest(bad), self.assertRaises(ValueError): self.add(c, **bad)
        with self.assertRaises(ValueError): self.s.name_collection(" ")
        self.assertIsNone(self.add(999))

    def test_older_database_gains_new_tables_and_keeps_notes(self):
        note = self.s.add_note(dict(uri=U, kind="sound", start_ms=1, body="keep"))
        db = sqlite3.connect(self.path)
        for t in ("pairings", "collections", "marks", "song_notes", "corrections", "accents", "color_labels"): db.execute("DROP TABLE " + t)
        db.commit(); db.close()
        s = Store(self.path)
        self.assertEqual(s.notes(U)[0]["id"], note["id"]); self.assertEqual(s.collections(), [])
