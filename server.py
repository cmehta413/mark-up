"""Spot Notes: a private page on this Mac. Run: python3 server.py"""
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
from spotify_library import Library, LibraryError
from spotify_local import Player, PlayerError
from store import Store, to_markdown

HERE = pathlib.Path(__file__).resolve().parent
PORT = 8765
FILES = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
         "/style.css": ("style.css", "text/css"), "/library.js": ("library.js", "text/javascript"),
         "/library.css": ("library.css", "text/css"),
         "/spotify-black.svg": ("spotify-black.svg", "image/svg+xml"),
         "/spotify-white.svg": ("spotify-white.svg", "image/svg+xml")}
MISSING_RETRY = 7 * 86400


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
                         "default-src 'self'; img-src 'self' https:; frame-ancestors 'none'")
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
            self.reply({"error": "Something went wrong in Spot Notes."}, 500)

    do_GET = do_POST = do_PUT = do_DELETE = handle_request

    def route(self, method, path, query, data):
        s = self.server
        note = re.fullmatch(r"/api/notes/(\d+)", path)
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
                self.reply({"song": song, "notes": s.store.notes(song["uri"])})
            case ("GET", "/api/lyrics"):
                self.reply(self.find_lyrics(query.get("uri"), "refresh" in query))
            case ("POST", "/api/notes"):
                self.reply(s.store.add_note(data), 201)
            case ("PUT", _) if note:
                saved = s.store.edit_note(int(note[1]), data.get("body"))
                self.reply(saved or {"error": "That note no longer exists"}, 200 if saved else 404)
            case ("DELETE", _) if note:
                gone = s.store.delete_note(int(note[1]))
                self.reply({"ok": gone}, 200 if gone else 404)
            case ("GET", "/api/search"):
                self.reply(s.store.search(query.get("q", "")))
            case ("GET", "/api/export"):
                songs, day = s.store.search(), time.strftime("%Y-%m-%d")
                md = query.get("format") == "md"
                self.reply(to_markdown(songs) if md else json.dumps(songs, indent=2, ensure_ascii=False),
                           kind="text/markdown" if md else "application/json",
                           headers=[("Content-Disposition",
                                     f'attachment; filename="spot-notes-{day}.{"md" if md else "json"}"')])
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


def make_server(data_dir, port=PORT, player=None, fetch_lyrics=lyrics.fetch):
    data_dir = pathlib.Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(data_dir, 0o700)
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.daemon_threads = True
    server.store = Store(data_dir / "notes.db")
    server.library = Library(data_dir / "spotify.json", f"http://127.0.0.1:{PORT}/callback")
    server.player = player or Player()
    server.fetch_lyrics = fetch_lyrics
    server.last_track = None
    return server


if __name__ == "__main__":
    address = f"http://127.0.0.1:{PORT}"
    try:
        server = make_server(HERE / "data")
    except OSError:
        sys.exit(f"Port {PORT} is busy. Spot Notes may already be open at {address}")
    print(f"Spot Notes is running at {address}\nPress Control-C to stop.")
    if "--no-open" not in sys.argv:
        threading.Timer(0.4, webbrowser.open, [address]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
