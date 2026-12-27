"""Songs, cached lyrics and notes in one SQLite file."""
import contextlib
import sqlite3
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS songs(uri TEXT PRIMARY KEY, name TEXT NOT NULL, artist TEXT, album TEXT,
  artwork TEXT, duration_ms INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS lyrics(uri TEXT PRIMARY KEY REFERENCES songs(uri), status TEXT NOT NULL,
  synced TEXT, plain TEXT, fetched_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY AUTOINCREMENT, uri TEXT NOT NULL REFERENCES songs(uri),
  kind TEXT NOT NULL CHECK(kind IN ('lyric','sound','section')), start_ms INTEGER, end_ms INTEGER,
  line_index INTEGER, line_text TEXT, body TEXT NOT NULL, created_at REAL NOT NULL, updated_at REAL NOT NULL);
CREATE INDEX IF NOT EXISTS notes_uri ON notes(uri);
"""
SONG = ("uri", "name", "artist", "album", "artwork", "duration_ms")


def _whole(value, name, optional=False):
    if value is None and optional:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
        raise ValueError(f"{name} must be a positive number")
    return int(value)


class Store:
    def __init__(self, path):
        self.path = str(path)
        with self._db() as db:
            db.executescript(SCHEMA)

    @contextlib.contextmanager
    def _db(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    def save_song(self, song):
        values = [song.get(k) for k in SONG]
        if not values[0] or not values[1]:
            raise ValueError("A song needs a link and a name")
        values[5] = _whole(values[5], "Duration")
        with self._db() as db:
            db.execute("""INSERT INTO songs VALUES(?,?,?,?,?,?) ON CONFLICT(uri) DO UPDATE SET name=excluded.name,
              artist=excluded.artist, album=excluded.album, artwork=COALESCE(excluded.artwork, artwork),
              duration_ms=excluded.duration_ms""", values)

    def song(self, uri):
        with self._db() as db:
            row = db.execute("SELECT * FROM songs WHERE uri=?", (uri,)).fetchone()
        return dict(row) if row else None

    def lyrics(self, uri):
        with self._db() as db:
            row = db.execute("SELECT * FROM lyrics WHERE uri=?", (uri,)).fetchone()
        return dict(row) if row else None

    def save_lyrics(self, uri, found):
        with self._db() as db:
            db.execute("INSERT OR REPLACE INTO lyrics VALUES(?,?,?,?,?)",
                       (uri, found["status"], found["synced"], found["plain"], time.time()))

    def notes(self, uri):
        with self._db() as db:
            rows = db.execute("SELECT * FROM notes WHERE uri=? ORDER BY start_ms, line_index, id", (uri,))
            return [dict(r) for r in rows]

    def add_note(self, note):
        song = self.song(note.get("uri"))
        if not song:
            raise ValueError("Unknown song")
        kind, body = note.get("kind"), str(note.get("body") or "").strip()
        if kind not in ("lyric", "sound", "section"):
            raise ValueError("Unknown kind of note")
        if not body:
            raise ValueError("The note is empty")
        start = _whole(note.get("start_ms"), "Start", optional=kind == "lyric")
        end = _whole(note.get("end_ms"), "End", optional=kind != "section")
        index = _whole(note.get("line_index"), "Line", optional=kind != "lyric")
        if end is not None and (start is None or end <= start):
            raise ValueError("The end must come after the start")
        if song["duration_ms"] and max(start or 0, end or 0) > song["duration_ms"] + 1000:
            raise ValueError("That time is past the end of the song")
        now = time.time()
        with self._db() as db:
            cur = db.execute("""INSERT INTO notes(uri,kind,start_ms,end_ms,line_index,line_text,body,created_at,updated_at)
              VALUES(?,?,?,?,?,?,?,?,?)""",
                             (song["uri"], kind, start, end, index, note.get("line_text"), body, now, now))
            return dict(db.execute("SELECT * FROM notes WHERE id=?", (cur.lastrowid,)).fetchone())

    def edit_note(self, note_id, body):
        body = str(body or "").strip()
        if not body:
            raise ValueError("The note is empty")
        with self._db() as db:
            db.execute("UPDATE notes SET body=?, updated_at=? WHERE id=?", (body, time.time(), note_id))
            row = db.execute("SELECT * FROM notes WHERE id=?", (note_id,)).fetchone()
        return dict(row) if row else None

    def delete_note(self, note_id):
        with self._db() as db:
            return db.execute("DELETE FROM notes WHERE id=?", (note_id,)).rowcount > 0

    def search(self, query=""):
        """Annotated songs with their matching notes, most recently annotated first."""
        like = "%" + query.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        with self._db() as db:
            rows = db.execute("""SELECT n.*, s.name, s.artist, s.album, s.artwork, s.duration_ms
              FROM notes n JOIN songs s USING(uri)
              WHERE n.body LIKE ?1 ESCAPE '\\' OR n.line_text LIKE ?1 ESCAPE '\\'
                 OR s.name LIKE ?1 ESCAPE '\\' OR s.artist LIKE ?1 ESCAPE '\\'
              ORDER BY n.start_ms, n.line_index, n.id""", (like,)).fetchall()
        songs = {}
        for row in map(dict, rows):
            song = songs.setdefault(row["uri"], {**{k: row[k] for k in SONG}, "notes": []})
            song["notes"].append({k: v for k, v in row.items() if k not in SONG or k == "uri"})
        return sorted(songs.values(), key=lambda s: -max(n["updated_at"] for n in s["notes"]))

    def counts(self):
        with self._db() as db:
            return dict(db.execute("SELECT uri, COUNT(*) FROM notes GROUP BY uri").fetchall())


def clock(ms):
    return f"{ms // 60000}:{ms // 1000 % 60:02d}"


def to_markdown(songs):
    out = ["# Song notes"]
    for song in songs:
        out += ["", f"## {song['name']} – {song['artist'] or 'Unknown artist'}", ""]
        for n in song["notes"]:
            when = "" if n["start_ms"] is None else clock(n["start_ms"])
            if n["end_ms"] is not None:
                when += "–" + clock(n["end_ms"])
            parts = [f"**{when}**" if when else "", f"“{n['line_text']}”" if n["line_text"] else "",
                     "Section:" if n["kind"] == "section" else "", n["body"].replace("\n", "\n  ")]
            out.append("- " + " ".join(p for p in parts if p))
    return "\n".join(out) + "\n"
