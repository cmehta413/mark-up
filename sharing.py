"""Collections as a short piece of text that friends can paste into their own copy.

Format: "markup" + version + "." + base64url(zlib(JSON)) + "." The final dot marks where the code ends, so a
whole chat message can be pasted. Everything inside comes from someone else and is checked before use.

Keeping old codes working (people keep them in chats for years):
- Adding optional information: add a key and keep VERSION. Older copies ignore keys they don't know,
  and reading must cope when the key is missing.
- Changing or removing anything: raise VERSION, write a new reader for it, and leave every older reader in
  READERS. Never delete or edit an old reader's meaning.
- Never change the saved sample codes in tests/test_sharing.py. Add one for each new version.
"""
import base64
import binascii
import json
import re
import zlib

from spotify_local import URI

VERSION = 1
LIMIT = 2_000_000  # characters of JSON after unpacking
MOST = 1000  # pairings
SONG = {"u": "uri", "n": "name", "a": "artist", "l": "album", "d": "duration_ms"}
PAIR = {"b": "start_ms", "e": "end_ms", "t": "line_text", "f": "film", "s": "scene", "m": "film_time", "k": "link", "i": "idea"}


def pack(collection):
    songs, pairs = {}, []
    for p in collection["pairings"]:
        if p["uri"].startswith("spotify:local:"):
            raise ValueError("Songs from files on this Mac can't be shared. Remove them from the collection first.")
        songs.setdefault(p["uri"], len(songs))
        pairs.append({"g": songs[p["uri"]], **{k: p[v] for k, v in PAIR.items() if p[v] not in (None, "")}})
    first = {p["uri"]: p for p in reversed(collection["pairings"])}
    data = {"name": collection["name"], "pairs": pairs,
            "songs": [{k: first[u][v] for k, v in SONG.items() if first[u][v] not in (None, "")} for u in songs]}
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
    return f"markup{VERSION}." + base64.urlsafe_b64encode(zlib.compress(raw, 9)).decode().rstrip("=") + "."


def _text(value, most):
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError
    return value[:most]


def _time(value):
    if value is None:
        return None
    if type(value) is not int or not 0 <= value < 10**9:
        raise ValueError
    return value


def _read1(data):
    name = _text(data["name"], 120).strip()
    if not name or not isinstance(data["songs"], list) or not isinstance(data["pairs"], list) or len(data["pairs"]) > MOST:
        raise ValueError
    songs = []
    for s in data["songs"]:
        uri = _text(s["u"], 200)
        if not URI.match(uri) or uri.startswith("spotify:local:"):
            raise ValueError
        songs.append({"uri": uri, "name": _text(s["n"], 500) or "Unknown title", "artist": _text(s.get("a"), 500),
                      "album": _text(s.get("l"), 500), "artwork": None, "duration_ms": _time(s.get("d")) or 0})
    pairings = []
    for p in data["pairs"]:
        if type(p["g"]) is not int or not 0 <= p["g"] < len(songs):
            raise ValueError
        item = {"uri": songs[p["g"]]["uri"]}
        for k, v in PAIR.items():
            item[v] = _time(p.get(k)) if v.endswith("_ms") else _text(p.get(k), 5000)
        pairings.append(item)
    return {"name": name, "songs": songs, "pairings": pairings}


READERS = {1: _read1}  # every version ever shared


def unpack(text):
    """Returns {name, songs, pairings}. Raises ValueError with a message for the user."""
    found = re.search(r"markup(\d{1,4})\.([A-Za-z0-9_\-\s]+)\.", str(text or ""))
    if not found:
        raise ValueError("That doesn't look like a complete share code. Copy the whole code and try again.")
    version = int(found[1])
    if version > VERSION:
        raise ValueError("This code was made by a newer Mark Up. Update yours, then try again.")
    try:
        code = re.sub(r"\s", "", found[2])
        unzip = zlib.decompressobj()
        raw = unzip.decompress(base64.urlsafe_b64decode(code + "=" * (-len(code) % 4)), LIMIT)
        if not unzip.eof:  # cut short, or far too large
            raise ValueError
        return READERS[version](json.loads(raw))
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError, binascii.Error, zlib.error):
        raise ValueError("This share code is damaged. Ask for a fresh copy.") from None
