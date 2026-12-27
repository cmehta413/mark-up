"""Finds lyrics on LRCLIB and parses the timed LRC format."""
import http.client
import json
import re
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://lrclib.net/api/"
STAMP = re.compile(r"\[(\d+):(\d{1,2})(?:[.:](\d{1,3}))?\]")
SUFFIX = re.compile(r"\s+-\s+.*(remaster|version|edit|mix|live|mono|stereo).*$|\s*[\(\[](feat|ft|with)\.?\s.*?[\)\]]", re.I)


class LyricsError(Exception):
    pass


def parse_lrc(text):
    lines, offset = [], 0
    for raw in (text or "").splitlines():
        tag = re.match(r"\s*\[offset:\s*([+-]?\d+)\s*\]", raw, re.I)
        if tag:
            offset = int(tag[1])
            continue
        stamps = []
        rest = raw.strip()
        while m := STAMP.match(rest):
            stamps.append(int(m[1]) * 60000 + int(m[2]) * 1000 + int((m[3] or "0").ljust(3, "0")))
            rest = rest[m.end():].lstrip()
        words = re.sub(r"<\d+:\d+(?:\.\d+)?>\s*", "", rest).strip()
        lines += [{"ms": s, "text": words} for s in stamps]
    for line in lines:
        line["ms"] = max(0, line["ms"] - offset)  # positive offset means earlier
    return sorted(lines, key=lambda l: l["ms"])


def to_lines(synced, plain):
    timed = parse_lrc(synced)
    if timed:
        return True, timed
    return False, [{"ms": None, "text": t.strip()} for t in (plain or "").strip().splitlines()]


def _get(path, **params):
    url = BASE + path + "?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers={"User-Agent": "local-song-notes/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=12) as response:
            return json.load(response)
    except urllib.error.HTTPError as e:
        if e.code in (400, 404):  # 400: it won't look up songs over an hour long
            return None
        raise LyricsError(f"The lyrics service returned an error ({e.code}).")
    except (OSError, ValueError, http.client.HTTPException):
        raise LyricsError("The lyrics service could not be reached.")


def fetch(song, get=_get):
    """Returns {status: found|instrumental|missing, synced, plain}. Raises LyricsError if unreachable."""
    seconds = round((song["duration_ms"] or 0) / 1000)
    if not song["artist"] or not seconds:
        raise LyricsError("Spotify hasn't given this song's artist or length, so its lyrics can't be looked up.")
    hit = get("get", track_name=song["name"], artist_name=song["artist"],
              album_name=song["album"] or "", duration=seconds)
    if not hit or not (hit.get("syncedLyrics") or hit.get("instrumental")):
        title = SUFFIX.sub("", song["name"]).strip() or song["name"]
        near = [r for r in get("search", track_name=title, artist_name=song["artist"]) or []
                if abs((r.get("duration") or 0) - seconds) <= 3
                and (r.get("syncedLyrics") or r.get("plainLyrics"))]
        near.sort(key=lambda r: (not r.get("syncedLyrics"), abs(r["duration"] - seconds)))
        if near and (near[0].get("syncedLyrics") or not (hit and hit.get("plainLyrics"))):
            hit = near[0]
    if not hit:
        return {"status": "missing", "synced": None, "plain": None}
    synced, plain = hit.get("syncedLyrics"), hit.get("plainLyrics")
    status = "found" if synced or plain else "instrumental" if hit.get("instrumental") else "missing"
    return {"status": status, "synced": synced, "plain": plain}
