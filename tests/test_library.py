import http.client, io, os, pathlib, stat, tempfile, unittest, urllib.error, urllib.parse
from spotify_library import Library, LibraryError

def track(n, **k): return {"uri": "spotify:track:"+n, "name": n, "type": "track", "artists": [{"name": "A"}],
                           "album": {"name": "Al", "images": []}, "duration_ms": 1000, **k}

class Lib(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        self.path = pathlib.Path(d.name) / "s.json"; self.calls = []; self.fail = []
        self.lib = Library(self.path, "http://127.0.0.1:8765/callback", self.http)

    def http(self, url, data=None, token=None):
        self.calls.append((url, data, token))
        if self.fail:
            raise urllib.error.HTTPError(url, self.fail.pop(0), "", {}, io.BytesIO())
        if "api/token" in url:
            return {"access_token": f"t{len(self.calls)}", "expires_in": 3600, "refresh_token": "r"}
        if "/me/tracks" in url:
            return {"items": [{"track": track("a")}], "next": "more"}
        return {"items": [{"item": track("b")}, {"item": None}, {"item": track("c", is_local=True)}], "next": None}

    def connect(self):
        self.lib.set_client("a" * 32)
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(self.lib.login_url()).query))
        self.lib.finish_login(q["state"], "code")
        return q

    def test_sign_in(self):
        q = self.connect()
        self.assertEqual(q["code_challenge_method"], "S256")
        self.assertTrue(self.lib.status()["connected"])
        self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), 0o600)
        with self.assertRaises(LibraryError): self.lib.finish_login(q["state"], "code")

    def test_tracks_both_shapes(self):
        self.connect()
        self.assertEqual(self.lib.tracks()["next"], 50)
        self.assertEqual([t["name"] for t in self.lib.tracks("pl1")["items"]], ["b"])
        with self.assertRaises(ValueError): self.lib.tracks("../me")

    def test_expired_token_retries_once(self):
        self.connect(); self.fail = [401]
        self.assertEqual(len(self.lib.tracks()["items"]), 1)

    def test_revoked_asks_to_reconnect(self):
        self.connect(); self.fail = [401, 400]
        with self.assertRaisesRegex(LibraryError, "connect again"): self.lib.tracks()
        self.assertFalse(self.lib.status()["connected"])

    def test_bad_client_id(self):
        with self.assertRaises(ValueError): self.lib.set_client("nope")

    def test_reply_cut_short_is_an_outage(self):
        self.connect()
        def cut(*a, **k): raise http.client.IncompleteRead(b"")
        self.lib.http = cut
        with self.assertRaisesRegex(LibraryError, "reached"): self.lib.tracks()
        self.lib.saved["expires_at"] = 0
        with self.assertRaisesRegex(LibraryError, "reached"): self.lib.tracks()

    def test_refusal_mentions_playlist_access(self):
        self.connect(); self.fail = [403]
        with self.assertRaisesRegex(LibraryError, "playlist"): self.lib.tracks("pl1")
