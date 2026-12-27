import unittest

import devices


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
        self.assertEqual(found("cold as a stone", "I like a warm room", "like they told me"), [])
        self.assertEqual(found("quiet, as bright as a coin"), [("simile", 0, "as bright as a coin")])

    def test_brackets(self):
        self.assertEqual(found("[Hook]", "", "over the hill (over it)"), [("adlib", 2, "(over it)")])
