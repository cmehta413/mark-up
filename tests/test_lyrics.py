import http.client, io, unittest, urllib.error
from unittest import mock
import lyrics

SONG = {"name": "Song - 2011 Remaster", "artist": "A", "album": "B", "duration_ms": 200000}

class Lyrics(unittest.TestCase):
    def test_parse(self):
        got = lyrics.parse_lrc("[ar:X]\n[00:10.5]<00:10.50> Two\n[00:01.02][01:00.123]Chorus\n[00:20]\n")
        self.assertEqual(got, [{"ms": 1020, "text": "Chorus"}, {"ms": 10500, "text": "Two"},
                               {"ms": 20000, "text": ""}, {"ms": 60123, "text": "Chorus"}])

    def test_offset(self):
        self.assertEqual(lyrics.parse_lrc("[offset:500]\n[00:02.00]x")[0]["ms"], 1500)

    def test_plain_falls_back(self):
        self.assertEqual(lyrics.to_lines(None, "a\n\nb"),
                         (False, [{"ms": None, "text": t} for t in ("a", "", "b")]))

    def test_search_fallback_checks_duration_and_cleans_title(self):
        calls = []
        def get(path, **p):
            calls.append((path, p))
            if path == "get":
                return None
            return [{"duration": 300, "syncedLyrics": "[00:01.00]wrong"},
                    {"duration": 201, "syncedLyrics": "[00:01.00]right"}]
        self.assertIn("right", lyrics.fetch(SONG, get)["synced"])
        self.assertEqual(calls[1][1]["track_name"], "Song")

    def test_missing_and_instrumental(self):
        self.assertEqual(lyrics.fetch(SONG, lambda *a, **k: None)["status"], "missing")
        self.assertEqual(lyrics.fetch(SONG, lambda *a, **k: {"instrumental": True})["status"], "instrumental")

    def test_incomplete_song_is_not_looked_up(self):
        for gap in (dict(artist=None), dict(duration_ms=0)):
            with self.subTest(gap), self.assertRaises(lyrics.LyricsError):
                lyrics.fetch({**SONG, **gap}, lambda *a, **k: self.fail("looked up"))

    def test_rejected_lookup_means_no_match(self):  # LRCLIB answers 400 for songs over an hour
        error = urllib.error.HTTPError("u", 400, "", {}, io.BytesIO())
        with mock.patch("urllib.request.urlopen", side_effect=error):
            self.assertIsNone(lyrics._get("get"))

    def test_reply_cut_short_is_an_outage(self):
        with mock.patch("urllib.request.urlopen", side_effect=http.client.IncompleteRead(b"")):
            with self.assertRaises(lyrics.LyricsError): lyrics._get("get")
