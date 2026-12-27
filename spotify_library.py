"""Optional: reads liked songs and playlists through the user's own Spotify developer app."""
import base64
import hashlib
import http.client
import json
import os
import re
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

ACCOUNTS = "https://accounts.spotify.com/"
API = "https://api.spotify.com/v1"
SCOPES = "user-library-read playlist-read-private playlist-read-collaborative"


class LibraryError(Exception):
    pass


def _http(url, data=None, token=None):
    headers = {"Authorization": "Bearer " + token} if token else {}
    body = urllib.parse.urlencode(data).encode() if data else None
    with urllib.request.urlopen(urllib.request.Request(url, body, headers), timeout=15) as response:
        return json.load(response)


class Library:
    def __init__(self, path, redirect, http=_http):
        self.path, self.redirect, self.http = str(path), redirect, http
        self._lock = threading.RLock()
        self._pending = {}
        try:
            with open(self.path) as f:
                self.saved = json.load(f)
        except (FileNotFoundError, ValueError):
            self.saved = {}

    def _save(self):
        temp = self.path + ".tmp"
        with os.fdopen(os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
            json.dump(self.saved, f)
        os.replace(temp, self.path)

    def status(self):
        return {"configured": bool(self.saved.get("client_id")),
                "connected": bool(self.saved.get("refresh_token")), "redirect": self.redirect}

    def set_client(self, client_id):
        client_id = str(client_id or "").strip()
        if not re.fullmatch(r"[0-9a-fA-F]{32}", client_id):
            raise ValueError("A Client ID is 32 letters and numbers. Don't paste the Client Secret.")
        with self._lock:
            self.saved = {"client_id": client_id}
            self._save()

    def login_url(self):
        if not self.saved.get("client_id"):
            raise LibraryError("Add your Client ID first.")
        state, verifier = secrets.token_urlsafe(24), secrets.token_urlsafe(64)
        self._pending = {state: verifier}
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        return ACCOUNTS + "authorize?" + urllib.parse.urlencode({
            "client_id": self.saved["client_id"], "response_type": "code", "redirect_uri": self.redirect,
            "scope": SCOPES, "state": state, "code_challenge_method": "S256", "code_challenge": challenge})

    def finish_login(self, state, code):
        verifier = self._pending.pop(state, None)
        if not verifier or not code:
            raise LibraryError("Sign-in was cancelled or expired. Try again.")
        self._token(grant_type="authorization_code", code=code, redirect_uri=self.redirect, code_verifier=verifier)

    def _token(self, **data):
        with self._lock:
            try:
                got = self.http(ACCOUNTS + "api/token", data={"client_id": self.saved["client_id"], **data})
            except urllib.error.HTTPError as e:
                if e.code == 400:
                    self.saved.pop("refresh_token", None)
                    self._save()
                    raise LibraryError("Spotify needs you to connect again.")
                raise LibraryError(f"Spotify sign-in failed ({e.code}).")
            except (OSError, http.client.HTTPException):
                raise LibraryError("Spotify could not be reached.")
            self.saved.update(access_token=got["access_token"], expires_at=time.time() + got["expires_in"] - 60)
            if got.get("refresh_token"):
                self.saved["refresh_token"] = got["refresh_token"]
            self._save()

    def _access(self, renew=False):
        with self._lock:
            if not self.saved.get("refresh_token"):
                raise LibraryError("Connect Spotify first.")
            if renew or time.time() >= self.saved.get("expires_at", 0):
                self._token(grant_type="refresh_token", refresh_token=self.saved["refresh_token"])
            return self.saved["access_token"]

    def _get(self, path, **params):
        url = API + path + "?" + urllib.parse.urlencode(params)
        for attempt in (0, 1):
            try:
                return self.http(url, token=self._access(renew=bool(attempt)))
            except urllib.error.HTTPError as e:
                if e.code == 401 and not attempt:
                    continue
                if e.code == 403:
                    raise LibraryError("Spotify refused. You may not have access to this playlist, "
                                       "or the developer app's owner may need Premium.")
                if e.code == 429:
                    raise LibraryError("Spotify is limiting requests. Wait a little and try again.")
                raise LibraryError(f"Spotify returned an error ({e.code}).")
            except (OSError, http.client.HTTPException):
                raise LibraryError("Spotify could not be reached.")

    def playlists(self, offset=0):
        page = self._get("/me/playlists", limit=50, offset=offset)
        return {"items": [{"id": p["id"], "name": p["name"]} for p in page["items"] if p],
                "next": offset + 50 if page.get("next") else None}

    def tracks(self, playlist="liked", offset=0):
        if playlist == "liked":
            page = self._get("/me/tracks", limit=50, offset=offset)
        elif re.fullmatch(r"[A-Za-z0-9]+", playlist):
            page = self._get(f"/playlists/{playlist}/items", limit=50, offset=offset)
        else:
            raise ValueError("Unknown playlist")
        songs = []
        for entry in page["items"]:
            t = entry.get("item") or entry.get("track")  # renamed by Spotify in 2026
            if not t or t.get("type", "track") != "track" or t.get("is_local"):
                continue
            images = t.get("album", {}).get("images") or []
            songs.append({"uri": t["uri"], "name": t["name"], "artist": ", ".join(a["name"] for a in t["artists"]),
                          "album": t.get("album", {}).get("name"), "artwork": images[0]["url"] if images else None,
                          "duration_ms": t["duration_ms"]})
        return {"items": songs, "next": offset + 50 if page.get("next") else None}
