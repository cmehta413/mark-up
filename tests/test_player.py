import json, unittest
from unittest import mock
import spotify_local
from spotify_local import NOW, Player

TRACK = dict(uri="spotify:track:abc", name="Song", artist="Ar", album="Al", artwork=None, duration_ms=200000)

def reading(**k):
    data = json.dumps({"state": "playing", "position_ms": 5, "track": {**TRACK, **k}})
    with mock.patch.object(spotify_local, "_run", return_value=data):
        return Player().now()

class Now(unittest.TestCase):
    def test_missing_details_are_still_usable(self):
        track = reading(uri="spotify:local:::x:1", name="", duration_ms=None)["track"]
        self.assertEqual((track["name"], track["duration_ms"]), ("Unknown title", 0))

    def test_adverts_closed_and_stopped(self):
        self.assertEqual(reading(uri="spotify:ad:1"), {"state": "unsupported"})
        for state in ("closed", "stopped"):
            with mock.patch.object(spotify_local, "_run", return_value=json.dumps({"state": state})):
                self.assertEqual(Player().now(), {"state": state})

    def test_song_change_mid_read_does_not_mix_two_songs(self):
        """Runs the real script against a stand-in for Spotify that skips after the first id is read."""
        fake = """
          let reads = 0;
          const song = () => reads > 1 ? 'B' : 'A';
          const field = f => () => { reads++; return f + song(); };
          const standIn = {running: () => true, playerState: () => 'playing', playerPosition: () => 1,
            currentTrack: {id: field('id'), name: field('name'), artist: field('artist'), album: field('album'),
                           artworkUrl: field('art'), duration: field('len')}};"""
        self.assertIn("Application('Spotify')", NOW)
        track = json.loads(spotify_local._run(fake + NOW.replace("Application('Spotify')", "standIn")))["track"]
        self.assertEqual({v[-1] for v in track.values()}, {"B"})
