import http.client, json, tempfile, threading, time, unittest
from unittest import mock
import hometown
import lyrics
import rhymes
from server import make_server

TRACK = dict(uri="spotify:track:abc", name="Song", artist="Ar", album="Al", artwork=None, duration_ms=200000)

class FakePlayer:
    def __init__(self): self.calls = []
    def now(self): return {"state": "playing", "position_ms": 5, "track": TRACK}
    def control(self, *a): self.calls.append(a)

class Api(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        self.down = True; self.fetches = 0
        def fetch(song):
            self.fetches += 1
            if self.down: raise lyrics.LyricsError("down")
            return {"status": "found", "synced": "[00:01.00]hi", "plain": None}
        self.srv = make_server(d.name, 0, FakePlayer(), fetch, lambda artist: {"place": "was born in Houston, Texas", "accent": "southern"})
        threading.Thread(target=self.srv.serve_forever, kwargs={"poll_interval": .01}, daemon=True).start()
        self.addCleanup(self.srv.server_close); self.addCleanup(self.srv.shutdown)

    def call(self, method, path, data=None, **headers):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=5)
        h = {"Content-Type": "application/json"} if data is not None else {}
        c.request(method, path, None if data is None else json.dumps(data), {**h, **headers})
        r = c.getresponse(); body = r.read(); c.close()
        return r.status, body

    def test_blanked_out_word_can_be_corrected(self):
        uri = json.loads(self.call("GET", "/api/now")[1])["track"]["uri"]
        put = lambda word: self.call("PUT", "/api/correction", {"uri": uri, "scope": "song", "word": word, "sounds_like": "duck"})[0]
        self.assertEqual((put("F**k"), put("f--k"), put("two words"), put("**")), (200, 200, 400, 400))
        self.assertEqual(self.srv.store.rhyme_settings(uri)["corrections"]["f**k"], "duck")

    def hint(self, uri):
        """The page asks again while a lookup is running."""
        for _ in range(200):
            got = json.loads(self.call("GET", "/api/accent-hint?uri=" + uri)[1])
            if not got.get("looking"):
                return got
            time.sleep(.01)
        self.fail("still looking")

    def test_marker_strokes_come_in_five_inks(self):
        got = {self.call("GET", f"/strokes/{ink}-{n}.webp") for ink in range(1, 6) for n in range(3)}
        self.assertEqual(({status for status, _ in got}, len(got)), ({200}, 15))
        self.assertEqual(self.call("GET", "/strokes/6-0.webp")[0], 404)

    def song(self):
        return json.loads(self.call("GET", "/api/now")[1])["track"]["uri"]

    def test_accent_is_suggested_until_one_is_chosen(self):
        uri = self.song()
        got = self.hint(uri)
        self.assertEqual((got["place"], got["accent"]), ("was born in Houston, Texas", "southern"))
        self.srv.find_hometown = None  # remembered, not asked again
        self.assertEqual(self.hint(uri), got)
        self.assertEqual(self.call("PUT", "/api/accent", {"uri": uri, "scope": "artist", "accent": "standard"})[0], 200)
        self.assertEqual(self.hint(uri), {})

    def test_slow_hometown_lookup_holds_nothing_up(self):
        """One lookup at a time, answered at once, and no suggestion after the listener has chosen."""
        uri, asked, go = self.song(), [], threading.Event()
        self.addCleanup(go.set)
        def slow(artist):
            asked.append(artist); go.wait(5)
            return {"place": "was born in Houston, Texas", "accent": "southern"}
        self.srv.find_hometown = slow
        self.srv.store.save_song({**TRACK, "uri": "spotify:track:other", "artist": "Someone else"})
        start = time.monotonic()
        for u in (uri, uri, "spotify:track:other"):
            self.assertEqual(json.loads(self.call("GET", "/api/accent-hint?uri=" + u)[1]), {"looking": True})
        self.assertLess(time.monotonic() - start, 2)
        self.assertEqual(asked, ["Ar"])
        self.call("PUT", "/api/accent", {"uri": uri, "scope": "song", "accent": "new_york"})
        go.set()
        self.assertEqual(self.hint(uri), {})

    def test_unreachable_musicbrainz_is_left_alone_for_a_while(self):
        uri, asked = self.song(), []
        def down(artist):
            asked.append(artist); raise hometown.Unreachable()
        self.srv.find_hometown = down
        self.assertEqual((self.hint(uri), self.hint(uri), asked), ({}, {}, ["Ar"]))
        self.assertIsNone(self.srv.store.hometown("Ar"))  # not mistaken for "not listed"
        self.srv.lookups_paused_until = 0
        self.hint(uri)
        self.assertEqual(len(asked), 2)

    def test_every_song_leaves_an_artists_own_accent(self):
        uri = self.song()
        put = lambda scope, accent: json.loads(self.call("PUT", "/api/accent", {"uri": uri, "scope": scope, "accent": accent})[1])["used"]
        self.assertEqual((put("all", "new_york"), put("artist", "southern"), put("all", "new_york")), ("new_york", "southern", "southern"))

    def test_words_that_can_be_corrected(self):
        uri = self.song()
        put = lambda word: self.call("PUT", "/api/correction", {"uri": uri, "scope": "song", "word": word, "sounds_like": "duck"})[0]
        for word in ("24", "5th", "'cause", "$hort", "a$ap", "runnin'"):
            self.assertEqual(put(word), 200, word)
        for word in ("$", "'", "--", "a b", ""):
            self.assertEqual(put(word), 400, word)

    def test_marks_after_an_emoji_use_browser_positions(self):
        self.srv.fetch_lyrics = lambda song: {"status": "found", "synced": None, "plain": "\U0001F525 cold like a stone\nplain words"}
        uri = self.song(); self.call("GET", "/api/lyrics?uri=" + uri)
        spans = json.loads(self.call("GET", "/api/devices?uri=" + uri)[1])["spans"]
        text = "\U0001F525 cold like a stone".encode("utf-16-le")
        got = [text[2 * s["start"]:2 * s["end"]].decode("utf-16-le", "replace") for s in spans]
        self.assertTrue(got and all(g == g.strip() and "\ufffd" not in g and g[0].isalpha() for g in got), got)
        self.assertTrue(any(g.endswith(("a", "stone")) for g in got), got)

    def test_note_flow(self):
        self.call("GET", "/api/now")
        status, body = self.call("POST", "/api/notes", dict(uri=TRACK["uri"], kind="sound", start_ms=1, body="<b>é"))
        self.assertEqual(status, 201)
        nid = json.loads(body)["id"]
        self.assertEqual(json.loads(self.call("GET", "/api/song?uri=" + TRACK["uri"])[1])["notes"][0]["body"], "<b>é")
        self.assertEqual(self.call("PUT", f"/api/notes/{nid}", {"body": "z"})[0], 200)
        self.assertIn(b"z", self.call("GET", "/api/export?format=md")[1])
        self.assertEqual(self.call("DELETE", f"/api/notes/{nid}", {})[0], 200)
        self.assertEqual(self.call("DELETE", f"/api/notes/{nid}", {})[0], 404)

    def test_lyrics_outage_is_not_remembered(self):
        self.call("GET", "/api/now"); path = "/api/lyrics?uri=" + TRACK["uri"]
        self.assertEqual(self.call("GET", path)[0], 502)
        self.down = False
        self.assertEqual(json.loads(self.call("GET", path)[1])["lines"], [{"ms": 1000, "text": "hi"}])
        self.call("GET", path); self.assertEqual(self.fetches, 2)

    def test_markup_rhymes_and_collections(self):
        self.down = False; uri = TRACK["uri"]; self.call("GET", "/api/now")
        self.assertEqual(json.loads(self.call("GET", "/api/rhymes?uri=" + uri)[1])["spans"], [])  # no lyrics yet
        self.call("GET", "/api/lyrics?uri=" + uri)
        r = {"line_index": 0, "line_text": "hi", "start": 0, "end": 2}
        got = json.loads(self.call("POST", "/api/marks", dict(uri=uri, style="highlight", color=2, ranges=[r]))[1])
        self.assertEqual(got["marks"][0]["color"], 2)
        self.assertEqual(self.call("PUT", "/api/song-note", dict(uri=uri, body="whole"))[0], 200)
        self.assertEqual(json.loads(self.call("GET", "/api/song?uri=" + uri)[1])["song_note"], "whole")
        self.assertEqual(self.call("PUT", "/api/accent", dict(uri=uri, scope="artist", accent="southern"))[0], 200)
        self.assertEqual(self.call("PUT", "/api/accent", dict(uri=uri, scope="artist", accent="x"))[0], 400)
        self.assertEqual(self.call("PUT", "/api/correction", dict(uri=uri, scope="song", word="Hi", sounds_like="hay"))[0], 200)
        for bad in (dict(word="two words"), dict(sounds_like="zzxqk"), dict(scope="x")):
            self.assertEqual(self.call("PUT", "/api/correction", dict(dict(uri=uri, scope="song", word="hi", sounds_like="hay"), **bad))[0], 400, bad)
        self.assertIn("anaphora", json.loads(self.call("GET", "/api/devices?uri=" + uri)[1])["kinds"])
        got = json.loads(self.call("GET", "/api/rhymes?uri=" + uri)[1])
        self.assertEqual((got["accent"], got["corrections"][0]["word"]), ("southern", "hi"))
        self.assertEqual((got["strictness"], list(got["levels"])), ("balanced", ["fewer", "balanced", "more"]))
        self.assertEqual(self.call("PUT", "/api/strictness", {"strictness": "fewer"})[0], 200)
        self.assertEqual(self.call("PUT", "/api/strictness", {"strictness": "x"})[0], 400)
        with mock.patch.object(rhymes, "analyse", wraps=rhymes.analyse) as used:
            self.assertEqual(json.loads(self.call("GET", "/api/rhymes?uri=" + uri)[1])["strictness"], "fewer")
        self.assertEqual(used.call_args.args[3], "fewer")
        cid = json.loads(self.call("POST", "/api/collections", {"name": "../Édits: 1\n"})[1])["id"]
        status, body = self.call("POST", f"/api/collections/{cid}/pairings", dict(uri=uri, start_ms=1, end_ms=9, line_text="hi", film="Heat"))
        self.assertEqual(status, 201); pid = json.loads(body)["id"]
        self.assertEqual(self.call("PUT", f"/api/collections/{cid}/order", {"ids": [pid]})[0], 200)
        self.assertIn(b"Heat", self.call("GET", f"/api/collections/{cid}/export")[1])
        self.assertEqual(self.call("PUT", f"/api/pairings/{pid}", {"idea": "z"})[0], 200)
        self.assertEqual(self.call("DELETE", f"/api/pairings/{pid}", {})[0], 200)
        self.assertEqual(self.call("DELETE", f"/api/collections/{cid}", {})[0], 200)
        self.assertEqual(self.call("GET", f"/api/collections/{cid}")[0], 404)

    def test_blocks_other_sites(self):
        self.assertEqual(self.call("GET", "/api/search", Host="evil.com")[0], 403)
        self.assertEqual(self.call("POST", "/api/player", {"action": "toggle"}, Origin="http://evil.com")[0], 403)
        self.assertEqual(self.call("POST", "/api/player", {}, **{"Content-Type": "text/plain"})[0], 415)
        self.assertEqual(self.srv.player.calls, [])
        self.assertEqual(self.call("GET", "/api/now", **{"Sec-Fetch-Site": "cross-site"})[0], 403)
        self.assertEqual(self.call("GET", "/api/now", **{"Sec-Fetch-Site": "same-origin"})[0], 200)
        self.assertEqual(self.call("GET", "/", **{"Sec-Fetch-Site": "cross-site"})[0], 200)  # following a link to the app

    def test_bad_requests(self):
        self.assertEqual(self.call("GET", "/../store.py")[0], 404)
        self.assertEqual(self.call("POST", "/api/notes", dict(uri="x", body="x"))[0], 400)

    def test_unexpected_failures_still_get_a_reply(self):
        def broken(*a): raise RuntimeError("secret detail")
        self.srv.player.now = broken
        status, body = self.call("GET", "/api/now")
        self.assertEqual(status, 500)
        self.assertIn("error", json.loads(body)); self.assertNotIn(b"secret", body)

    def test_huge_numbers_are_bad_requests(self):
        self.call("GET", "/api/now")
        note = dict(uri=TRACK["uri"], kind="lyric", start_ms=1, body="x")
        for index in (float("inf"), 10 ** 30):
            with self.subTest(index):
                self.assertEqual(self.call("POST", "/api/notes", {**note, "line_index": index})[0], 400)

    def test_song_details_that_arrive_late_are_saved(self):
        track = {**TRACK, "artist": None, "duration_ms": 0}
        self.srv.player.now = lambda: {"state": "playing", "position_ms": 5, "track": track}
        self.call("GET", "/api/now")
        track = TRACK
        self.call("GET", "/api/now")
        self.assertEqual(json.loads(self.call("GET", "/api/song?uri=" + TRACK["uri"])[1])["song"], TRACK)

    def test_sign_in_without_a_client_id_returns_to_the_page(self):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=5); self.addCleanup(c.close)
        c.request("GET", "/api/library/login")
        r = c.getresponse(); r.read()
        self.assertEqual((r.status, r.getheader("Location")), (302, "/#library-error=Add%20your%20Client%20ID%20first."))
