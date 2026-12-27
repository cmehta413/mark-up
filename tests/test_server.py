import http.client, json, tempfile, threading, unittest
import lyrics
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
        self.srv = make_server(d.name, 0, FakePlayer(), fetch)
        threading.Thread(target=self.srv.serve_forever, kwargs={"poll_interval": .01}, daemon=True).start()
        self.addCleanup(self.srv.server_close); self.addCleanup(self.srv.shutdown)

    def call(self, method, path, data=None, **headers):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=5)
        h = {"Content-Type": "application/json"} if data is not None else {}
        c.request(method, path, None if data is None else json.dumps(data), {**h, **headers})
        r = c.getresponse(); body = r.read(); c.close()
        return r.status, body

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

    def test_blocks_other_sites(self):
        self.assertEqual(self.call("GET", "/api/search", Host="evil.com")[0], 403)
        self.assertEqual(self.call("POST", "/api/player", {"action": "toggle"}, Origin="http://evil.com")[0], 403)
        self.assertEqual(self.call("POST", "/api/player", {}, **{"Content-Type": "text/plain"})[0], 415)
        self.assertEqual(self.srv.player.calls, [])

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
