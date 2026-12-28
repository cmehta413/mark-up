import unittest

import rhyme_stats
import rhymes


def count(lines, marks=()):
    spans = rhyme_stats.with_marks(lines, rhymes.analyse(lines)["spans"], marks)
    return rhyme_stats.stats(lines, rhymes.beats(lines), spans)


def mark(line, i, word, color):
    start = line.index(word)
    return {"id": i, "style": "rhyme", "color": color, "line_index": i, "line_text": line, "start": start, "end": start + len(word)}


class StatsTest(unittest.TestCase):
    PAIRS = ["I walked into the night", "holding on to the light", "nobody saw the car", "parked beside the bar"]

    def test_pairs(self):
        got = count(self.PAIRS)
        self.assertEqual((got["bars"], got["endings"], got["pattern"]["pairs"], got["longest_run"]), (4, 4, 4, 2))
        self.assertEqual(sum(got["pattern"].values()), got["bars"])
        self.assertEqual(got["syllables"], sum(b["syllables"] for b in got["by_bar"]))
        self.assertTrue(0 < got["density"] < 1)

    def test_run_and_every_other_bar(self):
        a, b, c, d = self.PAIRS
        self.assertEqual(count([a, b, "we got into a fight", d])["pattern"]["runs"], 3)
        self.assertEqual(count([a, c, b, d])["pattern"]["alternating"], 4)

    def test_every_other_line_is_only_alternate_when_both_sounds_do_it(self):
        a, b, c, d = self.PAIRS
        got = count([a, "purple", b, "silver"])["pattern"]  # AxAx
        self.assertEqual((got["alternating"], got["skipping"], got["none"]), (0, 2, 2))

    def test_enclosed_is_not_a_couplet(self):
        a, b, c, d = self.PAIRS
        got = count([a, c, d, b])["pattern"]  # ABBA
        self.assertEqual((got["enclosed"], got["pairs"], got["apart"]), (4, 0, 0))
        got = count([a, b, c, d])["pattern"]
        self.assertEqual((got["enclosed"], got["pairs"]), (0, 4))

    def test_nothing_rhymes(self):
        got = count(["purple", "window", "lamp", "silver"])
        self.assertEqual((got["density"], got["endings"], got["longest"], got["biggest"]), (0, 0, [], []))

    def test_longest_leaves_out_short_members(self):
        lines = ["a yellow banana", "we rode through Savannah", "he played the piano, Hannah", "she wore a bandana"]
        spans = [{"line": 0, "start": 2, "end": 15, "group": 0}, {"line": 1, "start": 8, "end": 24, "group": 0},
                 {"line": 2, "start": 21, "end": 27, "group": 0}, {"line": 3, "start": 11, "end": 18, "group": 0}]
        spans[2]["end"] = spans[2]["start"] + 1  # one syllable
        got = rhyme_stats.stats(lines, rhymes.beats(lines), spans)
        self.assertEqual(got["longest"][:2], ["yellow banana", "through Savannah"])
        self.assertNotIn("Hannah", got["longest"])

    def test_too_short_and_empty(self):
        for lines in ([], [""], ["one", "", "two"], ["♪"] * 9):
            self.assertIsNone(count(lines), lines)

    def test_own_colors_count(self):
        lines = ["purple", "window", "lamp", "silver"]
        self.assertEqual(count(lines, [mark("purple", 0, "purple", 1), mark("window", 1, "window", 1)])["endings"], 2)
        a = self.PAIRS[0]
        self.assertEqual(count(self.PAIRS, [mark(a, 0, "night", 0)])["endings"], 2)  # "Not a rhyme" leaves "light" alone too

    def test_emoji_before_a_marked_word(self):
        lines = ["🔥 purple", "🔥 window", "lamp", "silver"]
        marks = [dict(mark(l, i, l[2:], 1), start=3, end=9) for i, l in enumerate(lines[:2])]  # browsers count the emoji as two
        self.assertEqual(count(lines, marks)["longest"], ["purple", "window"])

    def test_shows_whole_words(self):
        self.assertEqual(rhyme_stats._whole_words("a representative from", 7, 21), "representative from")
        self.assertEqual(rhyme_stats._whole_words("done, it", 0, 4), "done")


class SchemeTest(unittest.TestCase):
    def letters(self, lines, marks=()):
        spans = rhyme_stats.with_marks(lines, rhymes.analyse(lines)["spans"], marks)
        return ["".join(x["letter"] for x in p) for p in rhyme_stats.scheme(lines, rhymes.beats(lines), spans)]

    def test_couplets_alternate_enclosed(self):
        a, b, c, d = StatsTest.PAIRS
        self.assertEqual(self.letters([a, b, c, d]), ["AABB"])
        self.assertEqual(self.letters([a, c, b, d]), ["ABAB"])
        self.assertEqual(self.letters([a, c, d, b]), ["ABBA"])

    def test_every_rhyme_in_a_line_is_spelled_out(self):
        lines = ["shaking by the crown, looking down, waking", "we were baking", "a purple lamp"]
        spans = rhyme_stats.with_marks(lines, rhymes.analyse(lines)["spans"], ())
        self.assertEqual(["".join(r["letter"] for r in x["row"]) for x in rhyme_stats.scheme(lines, rhymes.beats(lines), spans)[0]], ["ABBA", "A", "x"])

    def test_unrhymed_lines_and_gaps(self):
        a, b, c, d = StatsTest.PAIRS
        self.assertEqual(self.letters([a, "purple", b, "", c, d]), ["AxA", "AA"])
        self.assertEqual(self.letters([]), [])

    def test_long_verse_never_splits_a_couplet(self):
        a, b, c, d = StatsTest.PAIRS
        got = self.letters([a, b, c, d, "give me the keys", "down on your knees", "purple", "I rode on the train", "home in the rain", c, d])
        self.assertEqual("".join(got).count("x"), 1)
        self.assertEqual(sum(map(len, got)), 11)


class NewYorkTest(unittest.TestCase):
    def test_stressed_vowel_keeps_its_r(self):
        self.assertEqual(rhymes._accented(("B", "ER1", "D"), "new_york")[1][0], "ER")
        self.assertEqual(rhymes._accented(("B", "EH1", "T", "ER0"), "new_york")[-1][0], "AH")
        self.assertEqual(rhymes._accented(("D", "AO1", "R"), "new_york"), [("D", ""), ("OW", "1")])

    def test_caught_and_cot(self):
        self.assertEqual(rhymes._accented(("K", "AO1", "T"), "new_york")[1][0], "AO")
        self.assertEqual(rhymes._accented(("K", "AO1", "T"), "standard")[1][0], "AA")


if __name__ == "__main__":
    unittest.main()
