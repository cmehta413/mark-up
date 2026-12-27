"""Talks to the Spotify app on this Mac through macOS scripting."""
import json
import re
import subprocess
import threading
import time

URI = re.compile(r"^spotify:(track|episode):[A-Za-z0-9]+$|^spotify:local:[^\s\"]+$")

NOW = """
function run() {
  const a = Application('Spotify');
  if (!a.running()) return JSON.stringify({state: 'closed'});
  const state = a.playerState();
  if (state === 'stopped') return JSON.stringify({state});
  const t = a.currentTrack;
  const get = f => { try { return f() } catch (e) { return null } };
  for (let tries = 1; ; tries++) {
    const track = {
      uri: get(() => t.id()), name: get(() => t.name()), artist: get(() => t.artist()),
      album: get(() => t.album()), artwork: get(() => t.artworkUrl()), duration_ms: get(() => t.duration())
    };
    const position_ms = Math.round(a.playerPosition() * 1000);
    // Each field is a separate question to Spotify, so read again if the song changed in between.
    if (tries === 5 || get(() => t.id()) === track.uri) return JSON.stringify({state, position_ms, track});
  }
}"""

CONTROL = """
function run(argv) {
  const a = Application('Spotify');
  const [action, uri, ms] = argv;
  if (!a.running()) { if (action !== 'play_track') return 'closed'; a.launch(); delay(2); }
  if (action === 'toggle') a.playpause();
  // Spotify reports the old position for about a second after a jump, so wait until it catches up.
  const seek = () => {
    const target = Number(ms) / 1000, began = Date.now();
    a.playerPosition = target;
    while (Date.now() - began < 2500) {
      const off = a.playerPosition() - target;
      if (off > -0.5 && off < (Date.now() - began) / 1000 + 0.5) return;
      delay(0.1);
    }
  };
  if (action === 'seek') seek();
  if (action === 'play_track') {
    a.playTrack(uri);
    if (Number(ms) > 0) {
      for (let i = 0; i < 30; i++) {
        delay(0.1);
        try { if (a.currentTrack.id() === uri && a.playerState() === 'playing') {
          seek(); break; } } catch (e) {}
      }
    }
  }
  return 'ok';
}"""


class PlayerError(Exception):
    pass


def _run(script, *args):
    try:
        done = subprocess.run(["osascript", "-l", "JavaScript", "-e", script, *args],
                              capture_output=True, text=True, timeout=15)
    except subprocess.TimeoutExpired:
        raise PlayerError("Spotify did not respond. If macOS is asking for permission, allow it.")
    if done.returncode:
        if "-1743" in done.stderr:
            raise PlayerError("macOS blocked access. Allow it in System Settings > Privacy & Security > Automation.")
        raise PlayerError("Could not read the Spotify app.")
    return done.stdout.strip()


class Player:
    def __init__(self):
        self._lock = threading.Lock()
        self._cached = None
        self._at = 0.0

    def now(self):
        with self._lock:  # several open tabs share one reading
            if self._cached and time.monotonic() - self._at < 0.4:
                return self._cached
            data = json.loads(_run(NOW))
            track = data.get("track")
            if track and not URI.match(track.get("uri") or ""):
                data = {"state": "unsupported"}  # adverts
            elif track:
                track["name"] = track.get("name") or "Unknown title"
                track["duration_ms"] = track.get("duration_ms") or 0
            self._cached, self._at = data, time.monotonic()
            return data

    def control(self, action, uri="", ms=0):
        if action not in ("toggle", "seek", "play_track"):
            raise ValueError("Unknown player action")
        if action == "play_track" and not URI.match(uri):
            raise ValueError("Not a Spotify track")
        result = _run(CONTROL, action, uri, str(max(0, int(ms))))
        with self._lock:
            self._cached = None
        if result == "closed":
            raise PlayerError("Spotify is closed.")
