import collections
import unittest

import devices
from tests.scholars import GOLD


def found(*lines):
    return [(s["kind"], s["line"], lines[s["line"]][s["start"]:s["end"]]) for s in devices.find(lines)]


class Repetition(unittest.TestCase):
    def test_repeated_line(self):
        got = devices.find(["keep the lamp on", "rain fell all night", "Keep the lamp on!"])
        self.assertEqual([(s["kind"], s["line"], s["count"]) for s in got], [("refrain", 0, 2), ("refrain", 2, 2)])
        self.assertEqual(got[0]["sign"], "R1")

    def test_same_opening_and_ending(self):
        self.assertEqual(found("give me the bread", "give me the wine"), [("anaphora", 0, "give me the"), ("anaphora", 1, "give me the")])
        self.assertEqual(found("we ran to the water", "nobody drank water"), [("epistrophe", 0, "water"), ("epistrophe", 1, "water")])

    def test_one_small_word_is_not_a_pattern(self):
        self.assertEqual(found("and the bread rose", "and my kettle sang", "it was quiet"), [])

    def test_ending_picked_up(self):
        self.assertEqual(found("walked out to the river", "river took my shoes"), [("anadiplosis", 0, "river"), ("anadiplosis", 1, "river")])

    def test_said_again(self):
        got = devices.find(["run, run, run to the hill", "walk with me, walk with me"])
        self.assertEqual([(s["kind"], s["count"]) for s in got], [("epizeuxis", 3), ("epizeuxis", 2)])


class Wordplay(unittest.TestCase):
    def test_alliteration_goes_by_sound(self):
        self.assertEqual([w for k, _, w in found("a phone for funny fishermen") if k == "alliteration"], ["phone", "funny", "fishermen"])
        self.assertEqual([w for _, _, w in found("a pot, a pan, a paper plate")], ["pot", "pan", "paper", "plate"])
        self.assertEqual(found("city cats carry"), [])
        self.assertEqual(found("seven stones sank"), [])

    def test_alliteration_sign_is_the_sound(self):
        self.assertEqual({s["sign"] for s in devices.find(["cheap chalk chips"])}, {"/tʃ/"})

    def test_alliteration_is_broken_by_other_words(self):
        self.assertEqual(found("big red boats drift by blue walls"), [])

    def test_simile(self):
        self.assertEqual(found("moved like a tired horse, then slept"), [("simile", 0, "like a tired horse")])
        self.assertEqual(found("cold as a stone"), [("simile", 0, "as a stone")])
        self.assertEqual(found("I like a warm room", "like they told me"), [])
        self.assertEqual(found("quiet, as bright as a coin"), [("simile", 0, "as bright as a coin")])

    def test_brackets(self):
        self.assertEqual(found("[Hook]", "", "over the hill (over it)"), [("adlib", 2, "(over it)")])


class Scholars(unittest.TestCase):
    """Lines that scholars print as examples. The numbers are what the rules find today: raise them, never lower them."""

    def test_finds_what_scholars_mark(self):
        got, all_ = collections.Counter(), collections.Counter()
        for kind, _, _, lines, wrong in GOLD:
            if not wrong:
                all_[kind] += 1
                got[kind] += any(s["kind"] == kind for s in devices.find(lines))
        least = {"anaphora": (9, 10), "epistrophe": (7, 8), "anadiplosis": (19, 20), "epizeuxis": (24, 25), "alliteration": (9, 38), "simile": (7, 12)}
        for kind, (found_, of) in least.items():
            self.assertEqual(all_[kind], of)
            self.assertGreaterEqual(got[kind], found_, kind)

    def test_leaves_what_scholars_rule_out(self):
        for kind, _, who, lines, wrong in GOLD:
            if wrong:
                self.assertNotIn(kind, {s["kind"] for s in devices.find(lines)}, who)


class NewRules(unittest.TestCase):
    def kinds(self, *lines):
        return {s["kind"] for s in devices.find(lines)}

    def test_ending_picked_up_after_a_small_word(self):
        self.assertEqual(found("walked out to a river", "that river took my shoes"), [("anadiplosis", 0, "river"), ("anadiplosis", 1, "river")])

    def test_alliteration_goes_by_the_stressed_syllable(self):
        self.assertNotIn("alliteration", self.kinds("bread brown below"))
        self.assertIn("alliteration", self.kinds("long along lamps"))

    def test_pair_joined_by_and(self):
        self.assertIn("alliteration", self.kinds("we had bread and butter"))
        self.assertNotIn("alliteration", self.kinds("we had brown butter"))

    def test_more_similes(self):
        for line in ("cold as ice", "shining like the moon", "they fold like paper", "hard as steel", "as simple as nursery rhymes", "it's like a dream"):
            self.assertIn("simile", self.kinds(line), line)

    def test_not_similes(self):
        for line in ("I like the bread", "she'd like a lamp", "as soon as the rain stops", "I'm like whoa", "do it like this", "I feel like dancing", "as long as you stay", "cold as I was"):
            self.assertNotIn("simile", self.kinds(line), line)
