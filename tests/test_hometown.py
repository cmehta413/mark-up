import unittest

import hometown

AREAS = {"q": ("Queens", "District", ["nyc"]), "nyc": ("New York", "City", ["ny"]), "ny": ("New York", "Subdivision", []),
         "h": ("Houston", "City", ["hc"]), "hc": ("Harris County", "County", ["tx"]), "tx": ("Texas", "Subdivision", []),
         "s": ("St. Louis", "City", []), "ga": ("Georgia", "Country", []), "tb": ("Tbilisi", "City", ["ga"]), "o": ("Oakland", "City", ["ca"]), "ca": ("California", "Subdivision", [])}


def area(key):
    name, kind, _ = AREAS[key]
    return {"id": key, "name": name, "type": kind, **({"iso-3166-2-codes": ["US-" + key.upper()]} if kind == "Subdivision" else {})}


def find(name, *artists):
    def get(path, **_):
        if path == "artist":
            return {"artists": [{"name": n, "score": 100, "disambiguation": about, "begin-area": town and area(town)} for n, about, town in artists]}
        return {"relations": [{"type": "part of", "direction": "backward", "area": area(k)} for k in AREAS[path[5:]][2]]}
    return hometown.find(name, get)


class Hometown(unittest.TestCase):
    def test_places_and_accents(self):
        for town, place, accent in (("q", "Queens", "new_york"), ("h", "Houston, Texas", "southern"), ("s", "St. Louis", "st_louis"),
                                    ("tx", "Texas", "southern"), ("o", "Oakland, California", None), ("tb", "Tbilisi", None)):
            self.assertEqual(find("Someone", ("Someone", "US rapper", town)), {"place": "was born in " + place, "accent": accent}, town)

    def test_only_a_rapper_with_that_exact_name(self):
        self.assertIsNone(find("Future", ("Future", "Danish pop duo", "h"), ("Future Kid", "US rapper", "h")))
        self.assertEqual(find("Future", ("Future", "Danish pop duo", "o"), ("Future", "US rapper", "h"))["accent"], "southern")

    def test_rap_inside_another_word_does_not_count(self):
        for about in ("Danish photographer", "biography author", "trapeze artist"):
            self.assertIsNone(find("Someone", ("Someone", about, "h")), about)
        for about in ("rapper", "Hip-Hop producer", "UK drill MC"):
            self.assertIsNotNone(find("Someone", ("Someone", about, "h")), about)

    def test_weak_match_is_ignored(self):
        self.assertIsNone(hometown.find("Someone", lambda path, **_: {"artists": [{"name": "Someone", "score": 60, "disambiguation": "rapper", "begin-area": area("s")}]}))

    def test_nothing_listed(self):
        self.assertIsNone(find("Someone"))
        self.assertIsNone(find("Someone", ("Someone", "US rapper", None)))
        self.assertIsNone(find(""))
