"""Mark Up: a private page on this Mac. Run: python3 server.py"""
import json
import os
import pathlib
import re
import sys
import threading
import time
import traceback
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import lyrics
import rhyme_stats
import devices
import hometown
import rhymes
import sharing
from spotify_library import Library, LibraryError
from spotify_local import Player, PlayerError
from store import Store, collection_to_markdown, to_markdown, width

HERE = pathlib.Path(__file__).resolve().parent
PORT = 8765
FILES = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
         "/style.css": ("style.css", "text/css"), "/library.js": ("library.js", "text/javascript"),
         "/stats.js": ("stats.js", "text/javascript"), "/ink.js": ("ink.js", "text/javascript"), "/library.css": ("library.css", "text/css"),
         "/collections.js": ("collections.js", "text/javascript"),
         "/collections.css": ("collections.css", "text/css"),
         "/grain.svg": ("grain.svg", "image/svg+xml"), "/spotify-black.svg": ("spotify-black.svg", "image/svg+xml"),
         "/spotify-white.svg": ("spotify-white.svg", "image/svg+xml"),
         "/fonts/shantell-sans.woff2": ("fonts/shantell-sans.woff2", "font/woff2"),
         "/fonts/shantell-sans-ext.woff2": ("fonts/shantell-sans-ext.woff2", "font/woff2"),
         **{f"/strokes/{ink}-{n}.webp": (f"strokes/{ink}-{n}.webp", "image/webp") for ink in range(1, 6) for n in range(3)}}
MISSING_RETRY = 7 * 86400
HOMETOWN_RETRY = 90 * 86400
UNREACHABLE_RETRY = 600


def as_browsers_count(spans, lines):
    """The page counts characters the way browsers do, which differs after an emoji."""
    for span in spans:
        text = lines[span["line"]]
        span["start"], span["end"] = width(text[:span["start"]]), width(text[:span["end"]])
    return spans


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, data, status=200, kind="application/json", headers=()):
        body = data if isinstance(data, bytes) else data.encode() if isinstance(data, str) else json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; img-src 'self' https: blob:; frame-ancestors 'none'")
        for pair in headers:
            self.send_header(*pair)
        self.end_headers()
        self.wfile.write(body)

    def handle_request(self):
        try:
            port = self.server.server_port
            hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
            origin = self.headers.get("Origin")
            if self.headers.get("Host") not in hosts or (origin and origin not in {"http://" + h for h in hosts}):
                return self.reply({"error": "Blocked"}, 403)
            url = urllib.parse.urlsplit(self.path)
            if url.path.startswith("/api/") and self.headers.get("Sec-Fetch-Site") == "cross-site":
                return self.reply({"error": "Blocked"}, 403)
            query = dict(urllib.parse.parse_qsl(url.query))
            data = {}
            if self.command != "GET":
                if self.headers.get_content_type() != "application/json":
                    return self.reply({"error": "Expected JSON"}, 415)
                length = int(self.headers.get("Content-Length") or 0)
                if length > 1_000_000:
                    return self.reply({"error": "Too large"}, 413)
                data = json.loads(self.rfile.read(length) or b"{}")
                if not isinstance(data, dict):
                    raise ValueError("Expected an object")
            self.route(self.command, url.path, query, data)
        except (ValueError, OverflowError) as e:
            self.reply({"error": str(e)}, 400)
        except (PlayerError, LibraryError, lyrics.LyricsError) as e:
            self.reply({"error": str(e)}, 502)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            traceback.print_exc()
            self.reply({"error": "Something went wrong in Mark Up."}, 500)

    do_GET = do_POST = do_PUT = do_DELETE = handle_request

    def route(self, method, path, query, data):
        s = self.server
        note = re.fullmatch(r"/api/notes/(\d+)", path)
        coll = re.fullmatch(r"/api/collections/(\d+)(/pairings|/order|/export|/share)?", path)
        pair = re.fullmatch(r"/api/pairings/(\d+)", path)
        match (method, path):
            case ("GET", _) if path in FILES:
                name, kind = FILES[path]
                self.reply((HERE / "static" / name).read_bytes(), kind=kind)
            case ("GET", "/api/now"):
                now = s.player.now()
                track = now.get("track")
                if track and track != s.last_track:  # details can arrive after the song starts
                    s.store.save_song(track)
                    s.last_track = track
                self.reply(now)
            case ("POST", "/api/player"):
                s.player.control(data.get("action"), data.get("uri") or "", data.get("ms") or 0)
                self.reply({"ok": True})
            case ("POST", "/api/songs"):
                s.store.save_song(data)
                self.reply({"ok": True})
            case ("GET", "/api/song"):
                song = s.store.song(query.get("uri"))
                if not song:
                    return self.reply({"error": "Unknown song"}, 404)
                self.reply({"song": song, "notes": s.store.notes(song["uri"]), **s.store.markup(song["uri"])})
            case ("GET", "/api/lyrics"):
                self.reply(self.find_lyrics(query.get("uri"), "refresh" in query))
            case ("PUT", "/api/song-note"):
                s.store.save_song_note(data.get("uri"), data.get("body"))
                self.reply({"ok": True})
            case ("POST", "/api/marks"):
                s.store.paint(data.get("uri"), data.get("style"), data.get("color"), data.get("ranges"))
                self.reply(s.store.markup(data["uri"]))
            case ("PUT", "/api/voice"):
                s.store.name_voice(data.get("uri"), data.get("line_index"), data.get("line_text"), data.get("name"))
                self.reply(s.store.markup(data["uri"]))
            case ("PUT", "/api/color-label"):
                s.store.label_color(data.get("color"), data.get("label"))
                self.reply({"ok": True})
            case ("GET", "/api/rhymes"):
                self.reply(self.find_rhymes(query.get("uri")))
            case ("GET", "/api/devices"):
                self.reply(self.find_devices(query.get("uri")))
            case ("GET", "/api/accent-hint"):
                self.reply(self.accent_hint(query.get("uri")))
            case ("PUT", "/api/accent"):
                if data.get("accent") not in rhymes.ACCENTS:
                    raise ValueError("Unknown accent")
                s.store.set_accent(data.get("uri"), data.get("scope"), data["accent"])
                self.reply({"ok": True, "used": s.store.rhyme_settings(data["uri"])["accent"]})  # an artist's own accent outranks "every song"
            case ("PUT", "/api/strictness"):
                if data.get("strictness") not in rhymes.STRICTNESS:
                    raise ValueError("Unknown strictness")
                s.store.set_strictness(data["strictness"])
                self.reply({"ok": True})
            case ("PUT", "/api/correction"):
                word = str(data.get("word") or "").strip().lower().replace("’", "'")
                sounds = " ".join(str(data.get("sounds_like") or "").lower().replace("’", "'").split())
                if not re.fullmatch(r"['$]?[^\W_](?:[^\W_]|['*_$-])*", word):
                    raise ValueError("Correct one word at a time")
                if sounds and not rhymes.can_say(sounds):
                    raise ValueError("Use ordinary words for how it sounds, like “more” or “ten sin”")
                s.store.set_correction(data.get("uri"), data.get("scope"), word, sounds)
                self.reply({"ok": True})
            case ("GET", "/api/collections"):
                self.reply(s.store.collections())
            case ("POST", "/api/collections"):
                self.reply(s.store.name_collection(data.get("name")), 201)
            case ("POST", "/api/collections/import"):
                self.reply(s.store.import_collection(sharing.unpack(data.get("code"))), 201)
            case (_, _) if coll:
                self.collection(method, int(coll[1]), coll[2], data)
            case ("PUT", _) if pair:
                saved = s.store.save_pairing(data, pid=int(pair[1]))
                self.reply(saved or {"error": "That pairing no longer exists"}, 200 if saved else 404)
            case ("DELETE", _) if pair:
                gone = s.store.delete_pairing(int(pair[1]))
                self.reply({"ok": gone}, 200 if gone else 404)
            case ("POST", "/api/notes"):
                self.reply(s.store.add_note(data), 201)
            case ("PUT", _) if note:
                saved = s.store.edit_note(int(note[1]), data.get("body"), data.get("pen"),
                                          (data["start_ms"], data.get("end_ms")) if "start_ms" in data else None)
                self.reply(saved or {"error": "That note no longer exists"}, 200 if saved else 404)
            case ("DELETE", _) if note:
                gone = s.store.delete_note(int(note[1]))
                self.reply({"ok": gone}, 200 if gone else 404)
            case ("GET", "/api/search"):
                self.reply(s.store.search(query.get("q", "")))
            case ("GET", "/api/export"):
                songs, day = s.store.everything(), time.strftime("%Y-%m-%d")
                md = query.get("format") == "md"
                self.reply(to_markdown(songs) if md else json.dumps(songs, indent=2, ensure_ascii=False),
                           kind="text/markdown" if md else "application/json",
                           headers=[("Content-Disposition",
                                     f'attachment; filename="mark-up-{day}.{"md" if md else "json"}"')])
            case ("GET", "/api/library/status"):
                self.reply(s.library.status())
            case ("POST", "/api/library/client"):
                s.library.set_client(data.get("client_id"))
                self.reply(s.library.status())
            case ("GET", "/api/library/login"):
                try:
                    where = s.library.login_url()
                except LibraryError as e:
                    where = "/#library-error=" + urllib.parse.quote(str(e))
                self.reply(b"", 302, headers=[("Location", where)])
            case ("GET", "/callback"):
                try:
                    s.library.finish_login(query.get("state"), query.get("code"))
                    where = "/#library"
                except LibraryError as e:
                    where = "/#library-error=" + urllib.parse.quote(str(e))
                self.reply(b"", 302, headers=[("Location", where)])
            case ("GET", "/api/library/playlists"):
                self.reply(s.library.playlists(int(query.get("offset", 0))))
            case ("GET", "/api/library/tracks"):
                page = s.library.tracks(query.get("playlist", "liked"), int(query.get("offset", 0)))
                counts = s.store.counts()
                for song in page["items"]:
                    song["note_count"] = counts.get(song["uri"], 0)
                self.reply(page)
            case _:
                self.reply({"error": "Not found"}, 404)

    def collection(self, method, cid, part, data):
        store = self.server.store
        found = store.collection(cid)
        if not found:
            return self.reply({"error": "That collection no longer exists"}, 404)
        match (method, part):
            case ("GET", None):
                self.reply(found)
            case ("PUT", None):
                self.reply(store.name_collection(data.get("name"), cid))
            case ("DELETE", None):
                self.reply({"ok": store.delete_collection(cid)})
            case ("PUT", "/order"):
                store.order_collection(cid, data.get("ids"))
                self.reply({"ok": True})
            case ("POST", "/pairings"):
                self.reply(store.save_pairing(data, cid=cid), 201)
            case ("GET", "/share"):
                self.reply({"code": sharing.pack(found)})
            case ("GET", "/export"):
                name = re.sub(r"[^A-Za-z0-9]+", "-", found["name"]).strip("-").lower() or "collection"
                self.reply(collection_to_markdown(found), kind="text/markdown",
                           headers=[("Content-Disposition", f'attachment; filename="{name}.md"')])
            case _:
                self.reply({"error": "Not found"}, 404)

    def lines_of(self, uri):
        saved = self.server.store.lyrics(uri)
        return [l["text"] for l in lyrics.to_lines(saved["synced"], saved["plain"])[1]] if saved else []

    def accent_hint(self, uri):
        """Where the artist is from and what that accent would change here. Nothing once an accent has been chosen.
        Answers at once: while MusicBrainz is being asked it says "looking", and the page asks again."""
        store = self.server.store
        song = store.song(uri)
        if not song:
            raise ValueError("Unknown song")
        artist = (song["artist"] or "").strip()
        if not artist or not uri.startswith("spotify:track:") or store.accent_chosen(uri):
            return {}
        home = known_hometown(store, artist)
        if not home:
            return {"looking": True} if look_up(self.server, artist) else {}
        if not home["accent"]:
            return {}
        lines, settings = self.lines_of(uri), store.rhyme_settings(uri)
        words = settings["corrections"]
        ends = []
        for accent in ("standard", home["accent"]):
            heard = rhyme_stats.with_marks(lines, rhymes.analyse(lines, accent, words, settings["strictness"])["spans"], store.markup(uri)["marks"])
            ends.append((rhyme_stats.stats(lines, rhymes.beats(lines, accent, words), heard) or {"endings": 0})["endings"])
        return {"artist": artist, "place": home["place"], "accent": home["accent"], "name": rhymes.ACCENTS[home["accent"]], "more": ends[1] - ends[0]}

    def find_devices(self, uri):
        lines = self.lines_of(uri)
        return {"spans": as_browsers_count(devices.find(lines), lines), "kinds": devices.KINDS}

    def find_rhymes(self, uri):
        store = self.server.store
        settings = store.rhyme_settings(uri)
        lines = self.lines_of(uri)
        found = rhymes.analyse(lines, settings["accent"], settings["corrections"], settings["strictness"])
        heard = rhyme_stats.with_marks(lines, found["spans"], store.markup(uri)["marks"])
        beats = rhymes.beats(lines, settings["accent"], settings["corrections"])
        numbers, scheme = rhyme_stats.stats(lines, beats, heard), rhyme_stats.scheme(lines, beats, heard)
        if numbers:
            numbers["strictness"] = settings["strictness"]
        as_browsers_count(found["spans"], lines)
        return {**found, "stats": numbers, "scheme": scheme, "accent": settings["accent"], "accents": rhymes.ACCENTS, "corrections": settings["listed"],
                "strictness": settings["strictness"], "levels": {k: name for k, (name, _) in rhymes.STRICTNESS.items()}}

    def find_lyrics(self, uri, refresh):
        store = self.server.store
        song = store.song(uri)
        if not song:
            raise ValueError("Unknown song")
        saved = store.lyrics(uri)
        stale = saved and saved["status"] == "missing" and time.time() - saved["fetched_at"] > MISSING_RETRY
        if not saved or stale or refresh:
            if uri.startswith("spotify:track:"):
                saved = self.server.fetch_lyrics(song)
            else:
                saved = {"status": "missing", "synced": None, "plain": None}
            store.save_lyrics(uri, saved)
        timed, lines = lyrics.to_lines(saved["synced"], saved["plain"])
        return {"status": saved["status"], "timed": timed, "lines": lines}


def known_hometown(store, artist):
    home = store.hometown(artist)
    return home if home and time.time() - home["fetched_at"] < HOMETOWN_RETRY else None


def look_up(server, artist):
    """Asks for a hometown in the background, one artist at a time. True while any lookup is running, False during the
    pause after MusicBrainz could not be reached."""
    if time.time() < server.lookups_paused_until:
        return False
    if not server.looking.acquire(blocking=False):
        return True

    def work():
        try:
            if not known_hometown(server.store, artist):
                server.store.save_hometown(artist, server.find_hometown(artist))
        except hometown.Unreachable:
            server.lookups_paused_until = time.time() + UNREACHABLE_RETRY
        except Exception:
            traceback.print_exc()
            server.lookups_paused_until = time.time() + UNREACHABLE_RETRY
        finally:
            server.looking.release()

    threading.Thread(target=work, daemon=True).start()
    return True


def make_server(data_dir, port=PORT, player=None, fetch_lyrics=lyrics.fetch, find_hometown=hometown.find):
    data_dir = pathlib.Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(data_dir, 0o700)
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.daemon_threads = True
    server.store = Store(data_dir / "notes.db")
    server.library = Library(data_dir / "spotify.json", f"http://127.0.0.1:{PORT}/callback")
    server.player = player or Player()
    server.fetch_lyrics = fetch_lyrics
    server.find_hometown = find_hometown
    server.looking, server.lookups_paused_until = threading.Lock(), 0
    server.last_track = None
    return server


if __name__ == "__main__":
    address = f"http://127.0.0.1:{PORT}"
    try:
        server = make_server(HERE / "data")
    except OSError:
        sys.exit(f"Port {PORT} is busy. Mark Up may already be open at {address}")
    print(f"Mark Up is running at {address}\nPress Control-C to stop.")
    if "--no-open" not in sys.argv:
        threading.Timer(0.4, webbrowser.open, [address]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
