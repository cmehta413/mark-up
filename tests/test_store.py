import pathlib, tempfile, unittest
from store import Store, to_markdown

SONG = dict(uri="spotify:track:abc", name="Song", artist="Artist", album="Al", artwork=None, duration_ms=200000)

class Notes(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        self.path = pathlib.Path(d.name) / "n.db"
        self.s = Store(self.path); self.s.save_song(SONG)

    def test_strictness_is_one_choice_for_every_song(self):
        self.assertEqual(self.s.rhyme_settings(SONG["uri"])["strictness"], "balanced")
        self.s.set_strictness("more")
        self.s.set_strictness("fewer")
        self.s.save_song({**SONG, "uri": "spotify:track:other", "artist": "Someone else"})
        self.assertEqual({Store(self.path).rhyme_settings(u)["strictness"] for u in (SONG["uri"], "spotify:track:other")}, {"fewer"})

    def add(self, **k):
        return self.s.add_note({"uri": SONG["uri"], "kind": "sound", "start_ms": 1000, "body": "x", **k})

    def test_round_trip_survives_reopen(self):
        self.add(body="bass drops", start_ms=80000, end_ms=105000)
        self.assertEqual(Store(self.path).notes(SONG["uri"])[0]["body"], "bass drops")

    def test_edit_delete(self):
        n = self.add()
        self.assertEqual(self.s.edit_note(n["id"], " new ")["body"], "new")
        self.assertTrue(self.s.delete_note(n["id"])); self.assertFalse(self.s.delete_note(n["id"]))
        self.assertIsNone(self.s.edit_note(n["id"], "x"))

    def test_correct_times(self):
        n = self.add(end_ms=5000)
        got = self.s.edit_note(n["id"], "x", None, (2000, 9000))
        self.assertEqual((got["start_ms"], got["end_ms"]), (2000, 9000))
        self.assertIsNone(self.s.edit_note(n["id"], "x", None, (2000, None))["end_ms"])
        for bad in ((5000, 4000), (None, 4000), (999999, None)):
            with self.subTest(bad), self.assertRaises(ValueError):
                self.s.edit_note(n["id"], "changed", None, bad)
        self.assertEqual(self.s.notes(SONG["uri"])[0]["body"], "x")  # a refused edit changes nothing
        section = self.add(kind="section", end_ms=5000)
        with self.assertRaises(ValueError): self.s.edit_note(section["id"], "x", None, (1000, None))
        line = self.add(kind="lyric", line_index=0, line_text="a")
        self.assertEqual(self.s.edit_note(line["id"], "x", None, (7000, 8000))["start_ms"], 1000)

    def test_rejects_bad_notes(self):
        for bad in (dict(body=" "), dict(end_ms=500), dict(start_ms=None), dict(start_ms=999999),
                    dict(kind="section"), dict(kind="zzz"), dict(uri="nope"), dict(start_ms="1")):
            with self.subTest(bad), self.assertRaises(ValueError):
                self.add(**bad)

    def test_untimed_lyric_note(self):
        n = self.add(kind="lyric", start_ms=None, line_index=4, line_text="hello")
        self.assertIsNone(n["start_ms"])

    def test_search_is_literal_and_covers_lyrics_and_artist(self):
        self.add(body="100% loud"); self.add(kind="lyric", line_index=0, line_text="needle")
        self.assertEqual(len(self.s.search("%")[0]["notes"]), 1)
        self.assertEqual(self.s.search("needle")[0]["notes"][0]["kind"], "lyric")
        self.assertEqual(len(self.s.search("artist")[0]["notes"]), 2)
        self.assertEqual(self.s.search("zzz"), [])

    def test_saving_song_again_keeps_notes(self):
        self.add(); self.s.save_song(SONG); self.assertEqual(self.s.counts(), {SONG["uri"]: 1})

    def test_markdown(self):
        self.add(start_ms=80000, end_ms=105000, body="bass")
        md = to_markdown(self.s.search())
        self.assertIn("## Song – Artist", md); self.assertIn("- **1:20–1:45** (sound) bass", md)

    def test_markdown_keeps_note_text_as_written(self):
        self.add(body="wait-  what"); self.add(kind="lyric", start_ms=None, line_index=0, line_text="hey", body="b")
        md = to_markdown(self.s.search())
        self.assertIn("- **0:01** (sound) wait-  what\n", md); self.assertIn("- “hey” (meaning) b\n", md)
