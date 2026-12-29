"""Songs, cached lyrics, notes, markup and collections in one SQLite file."""
import contextlib
import re
import sqlite3
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS songs(uri TEXT PRIMARY KEY, name TEXT NOT NULL, artist TEXT, album TEXT,
  artwork TEXT, duration_ms INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS lyrics(uri TEXT PRIMARY KEY REFERENCES songs(uri), status TEXT NOT NULL,
  synced TEXT, plain TEXT, fetched_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY AUTOINCREMENT, uri TEXT NOT NULL REFERENCES songs(uri),
  kind TEXT NOT NULL CHECK(kind IN ('lyric','sound','section')), start_ms INTEGER, end_ms INTEGER,
  line_index INTEGER, line_text TEXT, body TEXT NOT NULL, created_at REAL NOT NULL, updated_at REAL NOT NULL, pen TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS notes_uri ON notes(uri);
CREATE TABLE IF NOT EXISTS song_notes(uri TEXT PRIMARY KEY REFERENCES songs(uri), body TEXT NOT NULL,
  updated_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS marks(id INTEGER PRIMARY KEY AUTOINCREMENT, uri TEXT NOT NULL REFERENCES songs(uri),
  line_index INTEGER NOT NULL, line_text TEXT NOT NULL, start INTEGER NOT NULL, end INTEGER NOT NULL,
  style TEXT NOT NULL, color INTEGER NOT NULL, updated_at REAL NOT NULL, hand TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS marks_uri ON marks(uri);
-- Who performs from a line on, until the next name.
CREATE TABLE IF NOT EXISTS voices(uri TEXT NOT NULL REFERENCES songs(uri), line_index INTEGER NOT NULL, line_text TEXT NOT NULL,
  name TEXT NOT NULL, PRIMARY KEY(uri, line_index));
CREATE TABLE IF NOT EXISTS color_labels(color INTEGER PRIMARY KEY, label TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS collections(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, updated_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS pairings(id INTEGER PRIMARY KEY AUTOINCREMENT,
  collection_id INTEGER NOT NULL REFERENCES collections(id) ON DELETE CASCADE, position INTEGER NOT NULL,
  uri TEXT NOT NULL REFERENCES songs(uri), start_ms INTEGER, end_ms INTEGER, line_text TEXT NOT NULL,
  film TEXT NOT NULL, scene TEXT NOT NULL, film_time TEXT NOT NULL, link TEXT NOT NULL, idea TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS hometowns(artist TEXT PRIMARY KEY, place TEXT, accent TEXT, fetched_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS choices(name TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS accents(scope TEXT PRIMARY KEY, accent TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS corrections(scope TEXT NOT NULL, word TEXT NOT NULL, sounds_like TEXT NOT NULL,
  PRIMARY KEY(scope, word));
"""
SONG = ("uri", "name", "artist", "album", "artwork", "duration_ms")
# A "rhyme" mark is the user's own rhyme colour; colour 0 means "not a rhyme".
COLORS = {"highlight": range(1, 6), "underline": range(1, 6), "rhyme": range(0, 9)}
# The colours a new notebook starts with. A colour is on the user's list while it has a row, even with an empty name.
STARTERS = {1: "Favorite line", 3: "Wordplay", 4: "Storytelling"}
PENS = ("meaning", "rhyme", "sound", "question")  # what a note is about; section labels have none
SCENE = ("film", "scene", "film_time", "link", "idea")

PAIRING = f"""SELECT p.id, p.uri, s.name, s.artist, s.album, s.artwork, s.duration_ms, p.start_ms, p.end_ms, p.line_text,
  {", ".join("p." + k for k in SCENE)} FROM pairings p JOIN songs s USING(uri)"""


# Browsers count text in UTF-16 units, so an emoji is two; positions of marks do the same.
def width(text):
    return len(text.encode("utf-16-le", "surrogatepass")) // 2


def cut(text, start, end):
    return text.encode("utf-16-le", "surrogatepass")[start * 2:end * 2].decode("utf-16-le", "replace")


def _check_times(start, end, song):
    if end is not None and (start is None or end <= start):
        raise ValueError("The end must come after the start")
    if song["duration_ms"] and max(start or 0, end or 0) > song["duration_ms"] + 1000:
        raise ValueError("That time is past the end of the song")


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
            if "pen" not in [r["name"] for r in db.execute("PRAGMA table_info(notes)")]:  # notes from before pens
                db.execute("ALTER TABLE notes ADD COLUMN pen TEXT NOT NULL DEFAULT ''")
                db.execute("UPDATE notes SET pen=CASE kind WHEN 'lyric' THEN 'meaning' WHEN 'sound' THEN 'sound' ELSE '' END")
            if "hand" not in [r["name"] for r in db.execute("PRAGMA table_info(marks)")]:  # how the cursor moved, see ink.js
                db.execute("ALTER TABLE marks ADD COLUMN hand TEXT NOT NULL DEFAULT ''")
            if not db.execute("SELECT 1 FROM choices WHERE name='colors'").fetchone():
                db.executemany("INSERT OR IGNORE INTO color_labels VALUES(?,?)", STARTERS.items())
                db.execute("INSERT OR IGNORE INTO color_labels SELECT DISTINCT color, '' FROM marks WHERE style!='rhyme'")
                db.execute("INSERT INTO choices VALUES('colors','started')")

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
        pen = "" if kind == "section" else note.get("pen") or ("meaning" if kind == "lyric" else "sound")
        if pen and pen not in PENS:
            raise ValueError("Unknown pen")
        start = _whole(note.get("start_ms"), "Start", optional=kind == "lyric")
        end = _whole(note.get("end_ms"), "End", optional=kind != "section")
        index = _whole(note.get("line_index"), "Line", optional=kind != "lyric")
        _check_times(start, end, song)
        now = time.time()
        with self._db() as db:
            cur = db.execute("""INSERT INTO notes(uri,kind,start_ms,end_ms,line_index,line_text,body,created_at,updated_at,pen)
              VALUES(?,?,?,?,?,?,?,?,?,?)""",
                             (song["uri"], kind, start, end, index, note.get("line_text"), body, now, now, pen))
            return dict(db.execute("SELECT * FROM notes WHERE id=?", (cur.lastrowid,)).fetchone())

    def edit_note(self, note_id, body, pen=None, times=None):
        """times: (start, end) for a sound note or a section; a lyric note keeps its lines."""
        body = str(body or "").strip()
        if not body:
            raise ValueError("The note is empty")
        if pen and pen not in PENS:
            raise ValueError("Unknown pen")
        with self._db() as db:
            old = db.execute("SELECT * FROM notes WHERE id=?", (note_id,)).fetchone()
        if times and old and old["kind"] != "lyric":
            start, end = _whole(times[0], "Start"), _whole(times[1], "End", optional=old["kind"] != "section")
            _check_times(start, end, self.song(old["uri"]))
        else:
            times = None
        with self._db() as db:
            if times:
                db.execute("UPDATE notes SET start_ms=?, end_ms=? WHERE id=?", (start, end, note_id))
            db.execute("UPDATE notes SET body=?, updated_at=? WHERE id=?", (body, time.time(), note_id))
            if pen:
                db.execute("UPDATE notes SET pen=? WHERE id=? AND kind!='section'", (pen, note_id))
            row = db.execute("SELECT * FROM notes WHERE id=?", (note_id,)).fetchone()
        return dict(row) if row else None

    def delete_note(self, note_id):
        with self._db() as db:
            return db.execute("DELETE FROM notes WHERE id=?", (note_id,)).rowcount > 0

    # ---- markup ----
    def markup(self, uri):
        with self._db() as db:
            note = db.execute("SELECT body FROM song_notes WHERE uri=?", (uri,)).fetchone()
            marks = db.execute("SELECT * FROM marks WHERE uri=? ORDER BY line_index, start, id", (uri,))
            labels = db.execute("SELECT color, label FROM color_labels")
            voices = db.execute("SELECT line_index, line_text, name FROM voices WHERE uri=? ORDER BY line_index", (uri,))
            return {"song_note": note["body"] if note else "", "marks": [dict(m) for m in marks],
                    "voices": [dict(v) for v in voices],
                    "color_labels": {r["color"]: r["label"] for r in labels}}

    def save_song_note(self, uri, body):
        if not self.song(uri):
            raise ValueError("Unknown song")
        body = str(body or "").strip()
        with self._db() as db:
            if body:
                db.execute("INSERT OR REPLACE INTO song_notes VALUES(?,?,?)", (uri, body, time.time()))
            else:
                db.execute("DELETE FROM song_notes WHERE uri=?", (uri,))

    def name_voice(self, uri, line_index, line_text, name):
        """Says who performs from this line on. An empty name takes it away."""
        if not self.song(uri):
            raise ValueError("Unknown song")
        line, name = _whole(line_index, "Line"), " ".join(str(name or "").split())[:40]
        with self._db() as db:
            if name:
                db.execute("INSERT OR REPLACE INTO voices VALUES(?,?,?,?)", (uri, line, str(line_text or ""), name))
            else:
                db.execute("DELETE FROM voices WHERE uri=? AND line_index=?", (uri, line))

    def label_color(self, color, label):
        """Adds a colour to the user's list or renames it. A label of None takes it off; marks already made keep it."""
        if isinstance(color, bool) or color not in COLORS["highlight"]:
            raise ValueError("Unknown color")
        with self._db() as db:
            if label is not None:
                db.execute("INSERT OR REPLACE INTO color_labels VALUES(?,?)", (color, str(label).strip()[:60]))
            elif db.execute("SELECT 1 FROM color_labels WHERE color!=?", (color,)).fetchone():
                db.execute("DELETE FROM color_labels WHERE color=?", (color,))
            else:
                raise ValueError("Keep at least one color")

    def paint(self, uri, style, color, ranges):
        """Sets one style on some stretches of lyrics, replacing that style there. Colour None clears it."""
        if style not in COLORS or (color is not None and (isinstance(color, bool) or color not in COLORS[style])):
            raise ValueError("Unknown style or color")
        if not self.song(uri):
            raise ValueError("Unknown song")
        if not isinstance(ranges, list) or not ranges:
            raise ValueError("Select some lyrics first")
        clean = []
        for r in ranges:
            if not isinstance(r, dict) or not isinstance(r.get("line_text"), str):
                raise ValueError("Select some lyrics first")
            line, start, end = (_whole(r.get(k), "Selection") for k in ("line_index", "start", "end"))
            if not start < end <= width(r["line_text"]):
                raise ValueError("The selection doesn't fit the line")
            hand = r.get("hand") if style == "highlight" else None
            if hand and not (isinstance(hand, str) and re.fullmatch(r"[01][0-9]{14}", hand)):
                raise ValueError("Unknown stroke")
            clean.append((line, r["line_text"], start, end, hand or ""))
        now = time.time()
        add = "INSERT INTO marks(uri,line_index,line_text,start,end,style,color,updated_at,hand) VALUES(?,?,?,?,?,?,?,?,?)"
        with self._db() as db:
            for line, text, start, end, hand in clean:
                old = db.execute("""SELECT * FROM marks WHERE uri=? AND line_index=? AND line_text=? AND style=?
                  AND start<? AND end>?""", (uri, line, text, style, end, start)).fetchall()
                for m in old:  # keep whatever sticks out on either side
                    db.execute("DELETE FROM marks WHERE id=?", (m["id"],))
                    for a, b in ((m["start"], start), (end, m["end"])):
                        if a < b:
                            db.execute(add, (uri, line, text, a, b, style, m["color"], now, m["hand"]))
                if color is not None:
                    db.execute(add, (uri, line, text, start, end, style, color, now, hand))

    # ---- rhyme settings. Scopes, from widest to narrowest: "all", "artist:<name>", "song:<uri>" ----
    def _scopes(self, uri):
        song = self.song(uri)
        if not song:
            raise ValueError("Unknown song")
        return {"all": "all", "artist": "artist:" + (song["artist"] or "").strip().lower(), "song": "song:" + uri}

    def _scope(self, uri, scope):
        scopes = self._scopes(uri)
        if scope not in scopes:
            raise ValueError("Choose this song, this artist or every song")
        return scopes[scope]

    def rhyme_settings(self, uri):
        scopes = self._scopes(uri)
        accent, words, listed = "standard", {}, []
        with self._db() as db:
            for name, key in scopes.items():
                row = db.execute("SELECT accent FROM accents WHERE scope=?", (key,)).fetchone()
                accent = row["accent"] if row else accent
                for c in db.execute("SELECT word, sounds_like FROM corrections WHERE scope=? ORDER BY word", (key,)):
                    words[c["word"]] = c["sounds_like"]
                    listed.append({"scope": name, **dict(c)})
            row = db.execute("SELECT value FROM choices WHERE name='strictness'").fetchone()
        return {"accent": accent, "corrections": words, "listed": listed, "strictness": row["value"] if row else "balanced"}

    def set_strictness(self, strictness):
        """One choice for every song."""
        with self._db() as db:
            db.execute("INSERT OR REPLACE INTO choices VALUES('strictness',?)", (strictness,))

    def accent_chosen(self, uri):
        with self._db() as db:
            return any(db.execute("SELECT 1 FROM accents WHERE scope=?", (key,)).fetchone() for key in self._scopes(uri).values())

    def hometown(self, artist):
        with self._db() as db:
            row = db.execute("SELECT * FROM hometowns WHERE artist=?", (artist.strip().lower(),)).fetchone()
        return dict(row) if row else None

    def save_hometown(self, artist, found):
        found = found or {"place": None, "accent": None}
        with self._db() as db:
            db.execute("INSERT OR REPLACE INTO hometowns VALUES(?,?,?,?)", (artist.strip().lower(), found["place"], found["accent"], time.time()))

    def set_accent(self, uri, scope, accent):
        key, narrower = self._scope(uri, scope), self._scopes(uri)
        with self._db() as db:
            db.execute("INSERT OR REPLACE INTO accents VALUES(?,?)", (key, accent))
            if scope != "song":  # otherwise an older choice for this song would hide the new one
                db.execute("DELETE FROM accents WHERE scope=?", (narrower["song"],))

    def set_correction(self, uri, scope, word, sounds_like):
        key = self._scope(uri, scope)
        with self._db() as db:
            if sounds_like:
                db.execute("INSERT OR REPLACE INTO corrections VALUES(?,?,?)", (key, word, sounds_like))
            else:
                db.execute("DELETE FROM corrections WHERE scope=? AND word=?", (key, word))

    # ---- collections ----
    def collections(self):
        with self._db() as db:
            return [dict(r) for r in db.execute("""SELECT c.id, c.name, COUNT(p.id) AS count FROM collections c
              LEFT JOIN pairings p ON p.collection_id=c.id GROUP BY c.id ORDER BY c.updated_at DESC, c.id DESC""")]

    def collection(self, cid):
        with self._db() as db:
            found = db.execute("SELECT id, name FROM collections WHERE id=?", (cid,)).fetchone()
            if not found:
                return None
            rows = db.execute(PAIRING + " WHERE p.collection_id=? ORDER BY p.position, p.id", (cid,))
            return {**dict(found), "pairings": [dict(r) for r in rows]}

    def name_collection(self, name, cid=None):
        name = str(name or "").strip()[:120]
        if not name:
            raise ValueError("Give the collection a name")
        with self._db() as db:
            if cid is None:
                cid = db.execute("INSERT INTO collections(name,updated_at) VALUES(?,?)", (name, time.time())).lastrowid
            else:
                db.execute("UPDATE collections SET name=?, updated_at=? WHERE id=?", (name, time.time(), cid))
        return next((c for c in self.collections() if c["id"] == cid), None)

    def delete_collection(self, cid):
        with self._db() as db:
            return db.execute("DELETE FROM collections WHERE id=?", (cid,)).rowcount > 0

    def order_collection(self, cid, ids):
        with self._db() as db:
            have = [r["id"] for r in db.execute("SELECT id FROM pairings WHERE collection_id=?", (cid,))]
            if not isinstance(ids, list) or not all(type(i) is int for i in ids) or sorted(ids) != sorted(have):
                raise ValueError("This collection changed. Open it again.")
            db.executemany("UPDATE pairings SET position=? WHERE id=?", [(n, i) for n, i in enumerate(ids)])
            db.execute("UPDATE collections SET updated_at=? WHERE id=?", (time.time(), cid))

    def import_collection(self, shared):
        """Adds a friend's collection as a new one. Changes nothing that is already here; all or nothing."""
        with self._db() as db:
            db.executemany("INSERT OR IGNORE INTO songs VALUES(?,?,?,?,?,?)", [[s[k] for k in SONG] for s in shared["songs"]])
            cid = db.execute("INSERT INTO collections(name,updated_at) VALUES(?,?)", (shared["name"], time.time())).lastrowid
            for n, p in enumerate(shared["pairings"]):
                self._add_pairing(db, cid, n, p, self._scene(p))
        return self.collection(cid)

    @staticmethod
    def _scene(data):
        text = {k: str(data.get(k) or "").strip() for k in SCENE}
        if not (text["film"] or text["scene"] or text["idea"]):
            raise ValueError("Add a film, a scene or an idea")
        if text["link"] and not re.match(r"https?://[^\s/]", text["link"], re.I):
            raise ValueError("Links must start with http:// or https://")
        return [text[k] for k in SCENE]

    @staticmethod
    def _add_pairing(db, cid, position, data, scene):
        start = _whole(data.get("start_ms"), "Start", optional=True)
        end = _whole(data.get("end_ms"), "End", optional=True)
        if end is not None and (start is None or end <= start):
            raise ValueError("The end must come after the start")
        return db.execute(f"""INSERT INTO pairings(collection_id,position,uri,start_ms,end_ms,line_text,{",".join(SCENE)})
          VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                          (cid, position, data["uri"], start, end, str(data.get("line_text") or ""), *scene)).lastrowid

    def save_pairing(self, data, cid=None, pid=None):
        """Adds a pairing to a collection (cid) or edits the film side of one (pid)."""
        values = self._scene(data)
        with self._db() as db:
            if pid is None:
                if not db.execute("SELECT 1 FROM collections WHERE id=?", (cid,)).fetchone():
                    return None
                if not db.execute("SELECT 1 FROM songs WHERE uri=?", (data.get("uri"),)).fetchone():
                    raise ValueError("Unknown song")
                last = db.execute("SELECT COALESCE(MAX(position),-1) FROM pairings WHERE collection_id=?", (cid,)).fetchone()[0]
                pid = self._add_pairing(db, cid, last + 1, data, values)
            else:
                db.execute(f"UPDATE pairings SET {','.join(k + '=?' for k in SCENE)} WHERE id=?", (*values, pid))
            db.execute("UPDATE collections SET updated_at=? WHERE id=(SELECT collection_id FROM pairings WHERE id=?)",
                       (time.time(), pid))
            row = db.execute(PAIRING + " WHERE p.id=?", (pid,)).fetchone()
        return dict(row) if row else None

    def delete_pairing(self, pid):
        with self._db() as db:
            return db.execute("DELETE FROM pairings WHERE id=?", (pid,)).rowcount > 0

    # ---- finding things again ----
    def search(self, query=""):
        """Annotated songs with their matching notes, most recently annotated first."""
        like = "%" + query.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        with self._db() as db:
            rows = db.execute("""SELECT n.*, s.name, s.artist, s.album, s.artwork, s.duration_ms
              FROM notes n JOIN songs s USING(uri)
              WHERE n.body LIKE ?1 ESCAPE '\\' OR n.line_text LIKE ?1 ESCAPE '\\'
                 OR s.name LIKE ?1 ESCAPE '\\' OR s.artist LIKE ?1 ESCAPE '\\'
              ORDER BY n.start_ms, n.line_index, n.id""", (like,)).fetchall()
            general = db.execute("""SELECT g.body, g.updated_at, s.* FROM song_notes g JOIN songs s USING(uri)
              WHERE g.body LIKE ?1 ESCAPE '\\' OR s.name LIKE ?1 ESCAPE '\\' OR s.artist LIKE ?1 ESCAPE '\\'""",
                                 (like,)).fetchall()
        songs = {}
        for row in map(dict, rows):
            song = songs.setdefault(row["uri"], {**{k: row[k] for k in SONG}, "notes": [], "song_note": ""})
            song["notes"].append({k: v for k, v in row.items() if k not in SONG or k == "uri"})
        latest = {uri: max(n["updated_at"] for n in s["notes"]) for uri, s in songs.items()}
        for row in map(dict, general):
            song = songs.setdefault(row["uri"], {**{k: row[k] for k in SONG}, "notes": [], "song_note": ""})
            song["song_note"] = row["body"]
            latest[row["uri"]] = max(latest.get(row["uri"], 0), row["updated_at"])
        return sorted(songs.values(), key=lambda s: -latest[s["uri"]])

    def everything(self):
        """All annotated songs with their markup, for export."""
        songs = self.search()
        with self._db() as db:
            marked = [r["uri"] for r in db.execute("SELECT uri FROM marks GROUP BY uri ORDER BY MAX(updated_at) DESC")]
        known = {s["uri"] for s in songs}
        songs += [{**self.song(u), "notes": [], "song_note": ""} for u in marked if u not in known]
        for song in songs:
            extra = self.markup(song["uri"])
            song["performers"] = extra["voices"]
            song["marks"] = [{**{k: m[k] for k in ("line_index", "line_text", "start", "end", "style", "color")},
                              "text": cut(m["line_text"], m["start"], m["end"]),
                              "meaning": extra["color_labels"].get(m["color"], "") if m["style"] != "rhyme" else ""}
                             for m in extra["marks"]]
        return songs

    def counts(self):
        with self._db() as db:
            return dict(db.execute("SELECT uri, COUNT(*) FROM notes GROUP BY uri").fetchall())


def clock(ms):
    return f"{ms // 60000}:{ms // 1000 % 60:02d}"


def to_markdown(songs):
    out = ["# Mark Up"]
    for song in songs:
        out += ["", f"## {song['name']} – {song['artist'] or 'Unknown artist'}", ""]
        if song.get("song_note"):
            out += [song["song_note"], ""]
        for n in song["notes"]:
            when = "" if n["start_ms"] is None else clock(n["start_ms"])
            if n["end_ms"] is not None:
                when += "–" + clock(n["end_ms"])
            parts = [f"**{when}**" if when else "", f"“{n['line_text']}”" if n["line_text"] else "",
                     "Section:" if n["kind"] == "section" else f"({n['pen']})", n["body"].replace("\n", "\n  ")]
            out.append("- " + " ".join(p for p in parts if p))
        for m in song.get("marks", []):
            if m["style"] != "rhyme":
                meaning = f" ({m['meaning']})" if m["meaning"] else ""
                out.append(f"- {'Highlighted' if m['style'] == 'highlight' else 'Underlined'}{meaning}: “{m['text']}”")
    return "\n".join(out) + "\n"


def collection_to_markdown(collection):
    out = [f"# {collection['name']}"]
    for i, p in enumerate(collection["pairings"], 1):
        when = "" if p["start_ms"] is None else clock(p["start_ms"])
        if p["end_ms"] is not None:
            when += "–" + clock(p["end_ms"])
        out += ["", f"## {i}. {p['name']} – {p['artist'] or 'Unknown artist'}" + (f", {when}" if when else ""), ""]
        if p["line_text"]:
            out += ["> " + p["line_text"].replace("\n", "  \n> "), ""]
        for label, key in (("Film", "film"), ("Film time", "film_time"), ("Scene", "scene"), ("Idea", "idea"), ("Link", "link")):
            if p[key]:
                out.append(f"- {label}: " + p[key].replace("\n", "\n  "))
    return "\n".join(out) + "\n"
