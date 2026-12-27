"""Where an artist was born (or a group formed), by MusicBrainz, and which accent setting that points to. Only the artist's name is sent."""
import http.client
import json
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://musicbrainz.org/ws/2/"
RAP = ("rap", "hip hop", "hip-hop", "trap", "drill", "crunk", "grime")
NEW_YORK = {"new york", "new york city", "brooklyn", "queens", "the bronx", "bronx", "manhattan", "harlem", "staten island"}
RIVER = {"st. louis", "saint louis", "east st. louis", "memphis"}
SOUTH = {"texas", "louisiana", "mississippi", "alabama", "georgia", "florida", "south carolina", "north carolina", "tennessee", "arkansas", "virginia", "kentucky"}
_turn, _last = threading.Lock(), [0.0]


class Unreachable(Exception):
    pass


def _get(path, **params):
    """One request a second at most, as MusicBrainz asks, trying again when it is busy."""
    url = BASE + path + "?" + urllib.parse.urlencode({**params, "fmt": "json"})
    request = urllib.request.Request(url, headers={"User-Agent": "local-mark-up/1.0"})
    for wait in (0, 2, 5):
        time.sleep(max(wait, _last[0] + 1.1 - time.monotonic()))
        try:
            with urllib.request.urlopen(request, timeout=8) as response:
                return json.load(response)
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):
                return {}
        except (OSError, ValueError, http.client.HTTPException):
            pass
        finally:
            _last[0] = time.monotonic()
    raise Unreachable()


def _pick(name, artists):
    """The rapper with exactly this name; None when it is not clear who is meant."""
    same = [a for a in artists if a.get("name", "").casefold() == name.casefold() and a.get("score", 0) >= 80]
    rap = [a for a in same if any(r in " ".join([a.get("disambiguation") or ""] + [t["name"] for t in a.get("tags") or []]).lower() for r in RAP)]
    return rap[0] if rap else None


def find(name, get=_get):
    """{"place": "was born in Houston, Texas", "accent"}: accent is None when no setting fits. None when the artist or their town is not listed."""
    name = (name or "").strip()
    with _turn:
        artist = _pick(name, get("artist", query='artist:"%s"' % name.replace("\\", " ").replace('"', " "), limit=10).get("artists") or []) if name else None
        area = artist and artist.get("begin-area")
        if not area:
            return None
        place, names, state = area["name"], [], None
        for _ in range(4):  # a borough is part of a city, then a county, then a state
            names.append(area["name"].lower())
            if names[0] in NEW_YORK | RIVER or area.get("type") == "Subdivision":
                state = area if area.get("type") == "Subdivision" else None
                break
            above = [r["area"] for r in get("area/" + area["id"], inc="area-rels").get("relations") or []
                     if r.get("type") == "part of" and r.get("direction") == "backward"]
            if not above:
                break
            area = next((a for a in above if a.get("iso-3166-2-codes")), above[0])
            if area.get("iso-3166-2-codes"):
                state = area
                break
    accent = ("new_york" if NEW_YORK & set(names) else "st_louis" if RIVER & set(names) else "southern" if state and state["name"].lower() in SOUTH else None)
    return {"place": ("formed in " if artist.get("type") == "Group" else "was born in ") + place + (f", {state['name']}" if state and state["name"] != place else ""), "accent": accent}
