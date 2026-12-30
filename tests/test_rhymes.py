"""All lines here are made up for the tests."""
import json
import math
import random
import threading
import time
import unittest
from unittest import mock

import rhymes


def run(*lines, **kw):
    return rhymes.analyse(list(lines), **kw)


def pieces(result, lines):
    """{group: [(line, text)]}"""
    out = {}
    for s in result["spans"]:
        out.setdefault(s["group"], []).append((s["line"], lines[s["line"]][s["start"]:s["end"]]))
    return out


class Base(unittest.TestCase):
    def assertValid(self, result, lines):
        order = [(s["line"], s["start"]) for s in result["spans"]]
        self.assertEqual(order, sorted(order))
        last, seen = {}, []
        for s in result["spans"]:
            self.assertEqual(set(s), {"line", "start", "end", "group", "sure", "why"})
            self.assertIs(type(s["sure"]), bool)
            self.assertIn(s["why"], ("",) if s["sure"] else ("close", "accent"))
            self.assertLess(s["start"], s["end"])
            self.assertLessEqual(s["end"], len(lines[s["line"]]))
            self.assertGreaterEqual(s["start"], last.get(s["line"], 0))
            last[s["line"]] = s["end"]
            text = lines[s["line"]][s["start"]:s["end"]]
            self.assertEqual(text, text.strip())
        for s in sorted(result["spans"], key=lambda s: not s["sure"]):  # sure rhymes are numbered first
            if s["group"] not in seen:
                seen.append(s["group"])
        self.assertEqual(seen, list(range(len(seen))))
        for g in seen:
            self.assertGreater(sum(s["group"] == g for s in result["spans"]), 1)

    def group_at(self, result, line, text, lines, sure=None):
        """Group of the span touching the last occurrence of text in a line, or None."""
        at = lines[line].rindex(text)
        for s in result["spans"]:
            if s["line"] == line and s["start"] < at + len(text) and s["end"] > at:
                if sure is None or s["sure"] == sure:
                    return s["group"]
        return None

    def assertLinked(self, a, b, sure=True, **kw):
        lines = [a, b]
        r = rhymes.analyse(lines, **kw)
        self.assertValid(r, lines)
        ga, gb = (self.group_at(r, i, l.split()[-1], lines, sure) for i, l in enumerate(lines))
        self.assertIsNotNone(ga, (a, b, r["spans"]))
        self.assertEqual(ga, gb, (a, b, r["spans"]))

    def assertNotLinked(self, a, b, **kw):
        r = run(a, b, **kw)
        self.assertEqual(r["spans"], [], (a, b))


class EndRhymes(Base):
    def test_perfect(self):
        self.assertLinked("I walked in the night", "she turned on the light")

    def test_slant(self):
        self.assertLinked("he parked by the gate", "they covered the lake")
        self.assertLinked("nobody knew my name", "so I hopped on a train")

    def test_plural_against_singular(self):
        self.assertLinked("we painted the walls", "she answered the call")

    def test_two_syllables(self):
        self.assertLinked("a pocket of paper", "I called up my neighbor")

    def test_same_ending_without_stress_is_not_a_rhyme(self):
        self.assertNotLinked("we were walking", "they kept jumping")

    def test_different_vowels(self):
        self.assertNotLinked("a cup of milk", "beside the road")

    def test_phrase_against_word(self):
        lines = ["standing in the city", "come and get it with me"]
        r = rhymes.analyse(lines)
        self.assertEqual(self.group_at(r, 0, "city", lines), self.group_at(r, 1, "with me", lines))
        self.assertIn("with me", [t for _, t in sum(pieces(r, lines).values(), [])])

    def test_shared_last_word(self):
        lines = ["somebody had to stop it", "keep it inside your pocket", "I saw the shelf and I shopped it"]
        r = rhymes.analyse(lines)
        self.assertEqual({s["line"] for s in r["spans"]}, {0, 1, 2})

    def test_same_word_is_not_a_rhyme(self):
        self.assertNotLinked("I need more money", "she wants that money")
        self.assertNotLinked("he was runnin'", "they kept running")

    def test_repeat_joins_an_existing_rhyme(self):
        lines = ["he saw the moon", "under the moon", "gone by noon"]
        r = rhymes.analyse(lines)
        self.assertEqual({s["line"] for s in r["spans"]}, {0, 1, 2})
        self.assertEqual(len({s["group"] for s in r["spans"]}), 1)

    def test_distance(self):
        filler = ["cold milk", "red car", "old dog", "big push", "wet leaf"]
        lines = ["dusty moon"] + filler + ["silver spoon"]
        self.assertIsNone(self.group_at(rhymes.analyse(lines), 0, "moon", lines))

    def test_returning_sound_gets_a_new_group(self):
        lines = ["dusty moon", "silver spoon", "cold milk", "red car", "old dog", "big push", "wet leaf",
                 "early June", "whistle a tune"]
        r = rhymes.analyse(lines)
        first, second = self.group_at(r, 0, "moon", lines), self.group_at(r, 7, "June", lines)
        self.assertIsNotNone(first)
        self.assertIsNotNone(second)
        self.assertNotEqual(first, second)

    def test_couplets_have_their_own_groups(self):
        lines = ["out in the night", "holding the light", "back in the snow", "nowhere to go"]
        r = rhymes.analyse(lines)
        g = [self.group_at(r, i, l.split()[-1], lines) for i, l in enumerate(lines)]
        self.assertEqual(g, [0, 0, 1, 1])

    def test_blank_lines_keep_indexes(self):
        lines = ["out in the night", "", "holding the light"]
        r = rhymes.analyse(lines)
        self.assertEqual({s["line"] for s in r["spans"]}, {0, 2})

    def test_ad_lib_after_the_rhyme(self):
        lines = ["out in the night (yeah)", "holding the light (woo)"]
        r = rhymes.analyse(lines)
        self.assertIsNotNone(self.group_at(r, 0, "night", lines))
        self.assertEqual(self.group_at(r, 0, "night", lines), self.group_at(r, 1, "light", lines))

    def test_second_pronunciation(self):
        self.assertLinked("tell me the route", "nobody would shoot")
        self.assertLinked("tell me the route", "scream and shout")


class Internal(Base):
    def test_lookalike_letters_from_lyric_sites(self):
        """Some lyrics hide Cyrillic letters that look Latin, such as the last one in "me"."""
        self.assertEqual(rhymes._clean("m\u0435")[0], "me")
        self.assertEqual(rhymes._clean("\u043c\u0435\u043d\u044f")[0], "\u043c\u0435\u043d\u044f")  # a Russian word stays Russian
        spans = lambda first: [(s["line"], s["start"], s["end"]) for s in rhymes.analyse([first, "sit by the sea"])["spans"]]
        self.assertEqual(len(spans("talk to me")), 2)
        self.assertEqual(spans("talk to m\u0435"), spans("talk to me"))

    def test_multi_syllable_inside_line(self):
        lines = ["the baker met a faker by the river"]
        self.assertEqual(pieces(rhymes.analyse(lines), lines), {0: [(0, "baker"), (0, "faker")]})

    def test_mosaic(self):
        lines = ["he hates the potato", "we ate a tomato"]
        r = rhymes.analyse(lines)
        self.assertValid(r, lines)
        self.assertLinked("she bought a new jacket", "you already packed it")

    def test_clear_pair_in_one_line(self):
        lines = ["a cat sat down and he never took his hat off", "nobody ever knew the reason"]
        self.assertEqual(pieces({"spans": [x for x in run(*lines)["spans"] if x["sure"]]}, lines), {0: [(0, "cat"), (0, "sat"), (0, "hat")]})

    def test_open_vowels_can_pair_in_one_line(self):
        lines = ["a tree fell down behind the sea today"]
        self.assertEqual(pieces({"spans": [x for x in run(*lines)["spans"] if x["sure"]]}, lines), {0: [(0, "tree"), (0, "sea")]})

    def test_single_joins_end_group(self):
        lines = ["bright fields out in the night", "holding the light"]
        r = rhymes.analyse(lines)
        self.assertEqual(self.group_at(r, 0, "bright", lines), self.group_at(r, 0, "night", lines))
        self.assertIsNotNone(self.group_at(r, 0, "bright", lines))

    def test_three_singles(self):
        lines = ["the cold rain on the train brought pain to everybody"]
        self.assertEqual(pieces(rhymes.analyse(lines), lines), {0: [(0, "rain"), (0, "train"), (0, "pain")]})

    def test_function_words_alone(self):
        lines = ["me and he went where we said she might be"]
        self.assertEqual(rhymes.analyse(lines)["spans"], [])

    def test_hook(self):
        self.assertEqual(run("wave your arms around", "wave your arms around", "wave your arms around")["spans"], [])
        lines = ["baker met a faker"] * 2
        r = rhymes.analyse(lines)
        self.assertEqual({s["line"] for s in r["spans"]}, {0, 1})


class Offsets(Base):
    def test_syllables_only(self):
        lines = ["a long situation", "more education"]
        r = rhymes.analyse(lines)
        for _, text in sum(pieces(r, lines).values(), []):
            self.assertTrue(text.endswith("ation"), text)
            self.assertLess(len(text), 9)

    def test_curly_apostrophes_and_accents(self):
        lines = ["\u201cWe’re at the café,” he’s sayin’", "¡Olé! everybody’s prayin’", "cafe\u0301 nights", "bright lights"]
        r = rhymes.analyse(lines)
        self.assertValid(r, lines)
        self.assertEqual(self.group_at(r, 0, "sayin’", lines), self.group_at(r, 1, "prayin’", lines))
        self.assertIsNotNone(self.group_at(r, 0, "sayin’", lines))
        self.assertIn((3, "lights"), sum(pieces(r, lines).values(), []))

    def test_initials(self):
        lines = ["sleeping in my PJ’s", "listening to DJs"]
        self.assertEqual(pieces(rhymes.analyse(lines), lines), {0: [(0, "PJ’s"), (1, "DJs")]})

    def test_random_text_is_safe(self):
        rnd = random.Random(3)
        chars = "aeioubdfgkrstn  ''’-()[]éİß🎤ﬁ1290,.\u0301AEXQ"
        for _ in range(150):
            lines = ["".join(rnd.choice(chars) for _ in range(rnd.randrange(30))) for _ in range(6)]
            self.assertValid(rhymes.analyse(lines), lines)


class Pronouncing(Base):
    def test_status(self):
        r = run("Homie was flippin’ zorbling xzqtv home")
        self.assertEqual(r["guessed"], ["flippin'", "zorbling"])
        self.assertEqual(r["unknown"], ["xzqtv"])

    def test_unique_in_order(self):
        r = run("Xzqtv bcdfg xzqtv", "BCDFG")
        self.assertEqual(r["unknown"], ["xzqtv", "bcdfg"])

    def test_rules(self):
        self.assertLinked("they never stopped grindin'", "nobody was findin'")
        self.assertLinked("moving even fasta", "calling me the masta")
        self.assertLinked("staring at the sky", "I am waving byeeeee")
        self.assertLinked("standing at the moonspoon", "back here by noon")
        self.assertLinked("yelling in the club-house", "quiet as a mouse")

    def test_slang(self):
        for w in "finna tryna imma gon' hunnid y'all skrrt playa gangsta shawty dawg thang ain't lil' 'em bruh".split():
            r = run(w)
            self.assertEqual((r["guessed"], r["unknown"]), ([], []), w)

    def test_every_slang_entry_is_readable(self):
        sounds = set("P T K B D G M N NG S Z SH ZH CH JH F V TH DH L R W Y HH".split())
        for w in rhymes.SLANG:
            self.assertTrue(rhymes._known(w), w)
            for p in rhymes._known(w):
                for phone in p:
                    self.assertIn(phone.rstrip("012"), set(rhymes.VOWELS) | sounds, w)

    def test_curly_correction_key(self):
        self.assertLinked("where’s D'zzq", "covered in snow", corrections={"D’zzq": "go"})

    def test_corrections(self):
        self.assertNotLinked("I spoke to Zyqx", "covered in snow")
        self.assertLinked("I spoke to Zyqx", "covered in snow", corrections={"zyqx": "go"})
        self.assertEqual(run("Zyqx", corrections={"zyqx": "go"})["unknown"], [])
        self.assertLinked("I drove to Blorvaq", "standing in the city", corrections={"blorvaq": "pit tea"})
        self.assertNotLinked("out in the night", "holding the light", corrections={"light": "cow"})
        self.assertLinked("where’s D’zzq", "covered in snow", corrections={"d'zzq": "go"})

    def test_unusable_correction_is_ignored(self):
        self.assertLinked("out in the night", "holding the light", corrections={"light": "xzqtv"})

    def test_can_say(self):
        self.assertTrue(rhymes.can_say("Running home, y’all"))
        self.assertTrue(rhymes.can_say("24"))
        for text in ("", "  ", "...", "go xzqtv", "東京"):
            self.assertFalse(rhymes.can_say(text), text)


class Accents(Base):
    def test_names(self):
        self.assertEqual(list(rhymes.ACCENTS), ["standard", "southern", "new_york", "st_louis"])
        with self.assertRaises(ValueError):
            run("hello", accent="martian")

    def test_caught_cot(self):
        self.assertLinked("up until the dawn", "talking to Don")

    def test_each(self):
        for accent, a, b in (("southern", "counted to ten", "a box made of tin"),
                             ("southern", "taking a ride", "a lightning rod"),
                             ("southern", "doing my thing", "it went with a bang"),
                             ("new_york", "open the door", "covered in snow"),
                             ("st_louis", "standing right there", "talking to her")):
            with self.subTest(a=a):
                self.assertLinked(a, b, accent=accent)
                self.assertLinked(a, b, sure=False if b.endswith("her") else True)  # most of these are near enough to rhyme in any accent

    def test_sure_link_wins(self):
        r = run("out in the night", "holding the light")
        self.assertTrue(all(s["sure"] for s in r["spans"]))


class Whole(Base):
    def verse(self, n, words=12):
        rnd = random.Random(5)
        bank = ("money rolling through the city never sleeping keep it moving under pressure brother stay awake "
                "midnight running paper chasing faded pages basement table heavy metal pedal river silver "
                "corner store open door cold floor time shine mind grind street heat beat feet back stack").split()
        return [" ".join(rnd.choice(bank) for _ in range(words)) for _ in range(n)]

    def test_empty(self):
        for lines in ([], [""], ["", "  "], ["[Chorus]"]):
            self.assertEqual(rhymes.analyse(lines), {"spans": [], "guessed": [], "unknown": []})

    def test_deterministic_and_valid(self):
        lines = self.verse(40)
        a = rhymes.analyse(lines)
        self.assertValid(a, lines)
        self.assertEqual(a, rhymes.analyse(lines))

    def test_speed(self):
        rhymes.can_say("warm")
        for lines, limit in ((self.verse(80, 9), 1), (self.verse(200, 12), 6)):
            took = []
            for _ in range(3):  # the best of three, since a busy computer slows any one run
                t = time.process_time()
                rhymes.analyse(lines)
                took.append(time.process_time() - t)
            self.assertLess(min(took), limit)

    def test_dictionary_loads_once_across_threads(self):
        real, calls, out = rhymes.gzip.open, [], []

        def counted(*a, **k):
            calls.append(1)
            return real(*a, **k)

        with mock.patch.object(rhymes, "_words", None), mock.patch.object(rhymes.gzip, "open", counted):
            ts = [threading.Thread(target=lambda: out.append(len(rhymes._dictionary()))) for _ in range(8)]
            [t.start() for t in ts]
            [t.join() for t in ts]
        self.assertEqual(len(calls), 1)
        self.assertEqual(len(set(out)), 1)


class SplitPhrases(Base):
    """One long phrase can hold two rhymes: "sipping" and "cold river"."""

    def test_first_sound_joins_its_own_group(self):
        lines = ["sipping by the cold river, tipping by the gold sliver", "bold giver, flipping, whipping, told shiver", "a stole, a rolled quiver"]
        r = run(*lines)
        self.assertValid(r, lines)
        group = {lines[x["line"]][x["start"]:x["end"]]: x["group"] for x in r["spans"]}
        self.assertEqual(len({group[w] for w in ("sipping", "tipping", "flipping", "whipping")}), 1, group)
        self.assertEqual(len({group[w] for w in ("cold river", "gold sliver", "told shiver")}), 1, group)
        self.assertNotEqual(group["sipping"], group["cold river"])

    def test_small_words_between_two_rhymes_split_them(self):
        lines = ["sipping by the cold river", "tipping by the gold sliver"]
        self.assertEqual([lines[x["line"]][x["start"]:x["end"]] for x in run(*lines)["spans"]], ["sipping", "cold river", "tipping", "gold sliver"])


class LooserEndings(Base):
    """Slant endings added after scoring against a hand-marked key."""

    def ends(self, *lines):
        r = run(*lines)
        self.assertValid(r, lines)
        last = {}
        for x in r["spans"]:
            if x["end"] == len(lines[x["line"]]):
                last[x["line"]] = x["group"]
        return last

    def test_open_long_vowel_on_the_next_line(self):
        last = self.ends("the wagon slowly rolled", "there was nowhere left to go")
        self.assertEqual(last.get(0, "none"), last.get(1))

    def test_neighboring_ends_may_close_on_other_sounds(self):  # experts marked 167 of 197 such pairs
        last = self.ends("she put it on the bed", "we heard it from the bell")
        self.assertEqual(last.get(0, "none"), last.get(1))
        self.assertEqual(self.ends("she put it on the bed", "we heard it from the ball"), {})

    def test_middle_consonants_may_differ(self):
        last = self.ends("he never told us nothin", "we knew that he was frontin")
        self.assertEqual(last.get(0, "none"), last.get(1))

    def test_one_light_syllable_may_differ(self):
        last = self.ends("the bell rang to me", "the choir sang with me")
        self.assertEqual(last.get(0, "none"), last.get(1))


class DenseVerses(Base):
    """Rules added after auditing verses known for dense rhyme. All lines are made up."""

    def groups(self, *lines):
        r = run(*lines)
        self.assertValid(r, lines)
        found = {}
        for x in r["spans"]:
            if not x["sure"]:
                continue
            for word in lines[x["line"]][x["start"]:x["end"]].lower().replace(",", "").split():
                found[word] = x["group"]
        return found

    def test_one_sound_is_one_group(self):
        """Found twice, once inside a line and once down the line endings."""
        r = run("a classic, drastic fall into the basket", "he paid the rent in plastic", "his nerves were all elastic")
        ends = [x["group"] for x in r["spans"]]
        self.assertGreater(len(ends), 3)
        self.assertEqual(len(set(ends)), 1)

    def test_two_rhymes_with_small_words_between(self):
        got = self.groups("the lighter in the coat", "a fighter on the boat")
        self.assertEqual((got["lighter"], got["coat"]), (got["fighter"], got["boat"]))
        self.assertNotEqual(got["lighter"], got["coat"])

    def test_one_small_word_stays_inside_a_rhyme(self):
        got = self.groups("he had to break the bank", "she had to shake the tank")
        self.assertEqual(got["break"], got["tank"])

    def test_two_syllable_words_inside_a_line(self):
        got = self.groups("the hammer and the grammar came apart", "nobody knew the reason why")
        self.assertEqual(got["hammer"], got["grammar"])

    def test_single_words_that_rhyme_get_a_block_each(self):
        lines = ["Mister Baker, paper maker, never was a faker", "Candy taker, city shaker, neighbor to the Quaker"]
        spans = run(*lines)["spans"]
        self.assertEqual([lines[x["line"]][x["start"]:x["end"]] for x in spans], ["Baker", "paper", "maker", "faker", "taker", "shaker", "neighbor", "Quaker"])
        self.assertEqual(len({x["group"] for x in spans}), 1)

    def test_open_ending_does_not_match_a_closed_one(self):
        for a, b in (("pocket", "water"), ("ticket", "bitter"), ("limit", "dinner")):
            self.assertEqual(self.groups(f"the {a} fell behind the chair tonight", f"we saw the {b} by the old gray house"), {}, a)

    def test_nearby_rhymes_that_need_several_clues(self):
        got = self.groups("I laced it in the morning then I went away", "they never could have placed it on another day", "and still I faced it")
        self.assertEqual({got["laced"], got["placed"]}, {got["faced"]})
        self.assertNotIn("in", self.groups("cold noon in a small room with a window"))  # never "noon in a"

    def test_a_stretch_is_filed_under_its_strong_syllable(self):
        """"to the light" goes with "night" and not with the "to" of another line."""
        got = run("I walked into the night", "holding on to the light", "we got into a fight", "parked beside the bar")["spans"]
        self.assertEqual({x["line"] for x in got if x["sure"]}, {0, 1, 2})
        self.assertEqual(len({x["group"] for x in got if x["sure"]}), 1)

    def test_plain_talk_stays_plain(self):
        self.assertEqual(self.groups("the kitchen in the winter had a table and a lamp", "my uncle fixed the engine on a Sunday after church"), {})
        self.assertEqual(self.groups("we ate some bread and went to see the garden", "the neighbor came and asked about the house"), {})

    def test_near_vowels_rhyme_only_at_line_ends(self):
        for a, b in (("so I picked up a pen", "wore my heart like a pin"), ("we were painting the building", "I remember the feeling")):
            got = self.groups(a, b)
            self.assertEqual(got.get(a.split()[-1], a), got.get(b.split()[-1], b))
        self.assertEqual(self.groups("my pen was on the table by the door", "a pin was in the garden with a cat"), {})
        self.assertEqual(self.groups("so I picked up a bed", "wore my heart like a pin"), {})  # the closing sounds differ too

    def test_line_ends_rhyme_on_the_vowel_alone(self):
        got = self.groups("we left it at the house", "before the lights went out")
        self.assertEqual(got["house"], got["out"])
        self.assertEqual(self.groups("we left it at the house", "he sat beside the lake"), {})

    def test_syllables_inside_longer_words(self):
        got = self.groups("I stood stuck inside the matrix", "they caught him almost naked", "I never had the patience", "and never would have faked it")
        self.assertEqual(len({got[w] for w in ("matrix", "naked", "patience", "faked")}), 1)
        self.assertEqual(self.groups("I bought a wagon", "the city slept in fog"), {})

    def test_close_calls_are_shown_as_possible(self):
        found = run("a cat ran past the other hat today")["spans"]  # a perfect rhyme needs nothing around it to back it up
        self.assertEqual([(x["start"], x["sure"]) for x in found], [(2, True), (25, True)])
        self.assertEqual(found[0]["group"], found[1]["group"])

    def test_close_calls_never_change_a_sure_rhyme(self):
        rnd = random.Random(11)
        bank = ("noon room feeling building kitchen engine winter thinner table label heart start road rolled again pen the a "
                "in on my with and you it me flow throw night light mind time placed it taste it").split()
        for _ in range(60):
            lines = [" ".join(rnd.choice(bank) for _ in range(10)) for _ in range(8)]
            sure = [x for x in run(*lines)["spans"] if x["sure"]]
            with mock.patch.object(rhymes, "CLOSE", 0):  # no close calls at all
                self.assertEqual(sure, [x for x in run(*lines)["spans"] if x["sure"]])

    def test_both_halves_of_a_rhyme_stay_together(self):
        """A weak link between the words before ("stopped", "was") must not pull the halves into different groups."""
        for a, b, one, two in (("they never stopped grindin'", "nobody was findin'", "grindin'", "findin'"),
                               ("yelling in the club-house", "quiet as a mouse", "house", "mouse")):
            found = [x for x in run(a, b)["spans"] if x["sure"]]
            ends = [x["group"] for x in found if (a, b)[x["line"]][x["start"]:x["end"]].endswith((one, two)) and x["end"] == len((a, b)[x["line"]])]
            self.assertEqual((len(ends), len(set(ends))), (2, 1), found)

    def test_strictness_moves_how_many_are_colored(self):
        rnd = random.Random(3)
        bank = "noon room feeling building kitchen engine winter thinner table label heart start road rolled pen again the a in on my with".split()
        count = dict.fromkeys(rhymes.STRICTNESS, 0)
        for _ in range(40):
            lines = [" ".join(rnd.choice(bank) for _ in range(9)) for _ in range(8)]
            self.assertEqual(rhymes.analyse(lines), rhymes.analyse(lines, strictness="balanced"))
            for level in count:
                r = rhymes.analyse(lines, strictness=level)
                self.assertValid(r, lines)
                count[level] += sum(x["sure"] for x in r["spans"])
        self.assertLess(count["fewer"], count["balanced"])
        self.assertLess(count["balanced"], count["more"])
        with self.assertRaises(ValueError):
            rhymes.analyse(["a cat"], strictness="x")

    def test_trees_look_only_at_clues_that_exist(self):
        """And they say the same as Python code as they do when walked by hand."""
        def used(tree):
            return {tree[0]} | used(tree[2]) | used(tree[3]) if type(tree) is list else set()

        def walk(tree, x):
            while type(tree) is list:
                tree = tree[3 if x[tree[0]] >= tree[1] else 2]
            return tree
        with rhymes.gzip.open(rhymes.ODDS, "rt", encoding="utf-8") as f:
            found = json.load(f)
        seen, judges = {}, rhymes._trees()
        steps = ("quick", "first", "second", "grade")

        def noting(step):
            return lambda x: (seen.setdefault(step, x), judges[step](x))[1]
        with mock.patch.object(rhymes, "_learned", {**judges, **{s: noting(s) for s in steps}}):
            rhymes.analyse(["I walked into the night", "holding on to the light", "we got into a fight"])
        rnd = random.Random(4)
        for step in steps:
            start, trees = found[step]
            self.assertLess(max(k for t in trees for k in used(t)), len(seen[step]), step)
            for _ in range(20):
                x = [rnd.choice((0, 0, 1, rnd.uniform(-2, 3))) for _ in seen[step]]
                self.assertAlmostEqual(judges[step](x), 1 / (1 + math.exp(-start - sum(walk(t, x) for t in trees))))

    def test_words_are_colored_whole(self):
        lines = ["she was baking by the river", "he was waking with a shiver"]
        for x in run(*lines)["spans"]:
            word = lines[x["line"]][x["start"]:x["end"]].split()[-1]
            self.assertIn(word, lines[x["line"]].split())

    def test_often_rhymed_words_count_for_more(self):
        words = rhymes._trees()["words"]
        self.assertGreater(words["flame"], 0)
        self.assertLess(words["because"], 0)

    def test_two_syllable_words_in_the_middle_of_two_lines(self):
        """Only the rule for two-syllable words finds this pair."""
        got = self.groups("my classic on a pencil", "my stencil on a plastic")
        self.assertEqual(got.get("classic"), got["plastic"])
        self.assertNotEqual(got["classic"], got["pencil"])

    def test_one_sound_started_twice_is_joined(self):
        """Only joining groups gives these four one color."""
        got = self.groups("my winter moon on a river tune", "my river tune on a winter moon", "he took the baker to a river tune")
        self.assertEqual(got["moon"], got["tune"])

    def test_dollar_signs_and_numbers(self):
        got = self.groups("he was the $hort one at the port")
        self.assertEqual(got["$hort"], got["port"])
        fix = lambda word, like, text: rhymes._Speaker({word: like}).say(text)[0]
        self.assertEqual(fix("24", "door", "24"), rhymes._known("door"))
        self.assertEqual(fix("'cause", "door", "'cause"), rhymes._known("door"))
        self.assertNotEqual(fix("'cause", "door", "cause"), rhymes._known("door"))
        self.assertEqual(fix("runnin", "door", "runnin'"), rhymes._known("door"))

    def test_two_syllable_words_need_like_consonants(self):
        self.assertEqual(self.groups("the wedding was a message for the town"), {})

    def test_phrase_does_not_end_on_a_leaning_word(self):
        lines = ["we left the pencil and it broke", "we kept the stencil and we ran"]
        spans = [x for x in run(*lines)["spans"] if x["sure"]]
        self.assertEqual([lines[x["line"]][x["start"]:x["end"]].split()[-1] for x in spans], ["pencil", "stencil"])

    def test_first_word_of_a_phrase_can_rhyme_elsewhere(self):
        got = self.groups("a silver mill", "it stood upon the hill", "the pills when they float", "were clear as a boat")
        self.assertEqual(got["pills"], got["hill"])
        self.assertEqual(got["float"], got["boat"])

    def test_pronunciations(self):
        say = lambda w: rhymes._pronounce(w)[0][0]
        self.assertEqual(say("atomically")[-4:], ("IH0", "K", "L", "IY0"))
        self.assertEqual(say("tearless")[-3:], ("L", "AH0", "S"))
        self.assertEqual(say("5th"), rhymes._known("fifth")[0])
        self.assertEqual(say("22nd"), rhymes._known("twenty")[0] + rhymes._known("second")[0])
        self.assertEqual(say("20th"), rhymes._known("twentieth")[0])

    def vowels(self, word, accent="standard", **fix):
        """{vowel: how likely} for the stressed syllable of a word, as a line would read it."""
        line = rhymes._Line(word, rhymes._Speaker(fix), accent)
        return max(line.syllables, key=lambda s: s.stress).odds

    def test_pronunciations_have_odds(self):
        for word, usual, other in (("ten", "EH", "IH"), ("forget", "EH", "IH"), ("feeling", "IY", "IH"), ("room", "UH", "UW")):
            odds = self.vowels(word)
            self.assertAlmostEqual(sum(odds.values()), 1, msg=word)
            self.assertGreater(odds[usual], odds[other], word)
            self.assertGreaterEqual(odds[other], rhymes.HEARD_LEAST, word)
        self.assertNotIn(("tent", 1, 0), rhymes._spoken())  # never heard, so its sound decides
        self.assertAlmostEqual(self.vowels("tent")["IH"], rhymes.SHIFTS["EH", "N"]["IH"])
        self.assertEqual(self.vowels("cat"), {"AE": 1})

    def test_small_words_do_not_set_the_odds_of_others(self):
        self.assertEqual(set(self.vowels("candy")), {"AE"})  # "and" is often "in"

    def test_delivery_is_guessed_from_the_words(self):
        lines = [rhymes._Line(t, rhymes._Speaker(), "standard") for t in ("walking to the kitchen", "", "grindin all the time")]
        got = rhymes._delivery(lines)
        self.assertEqual([len(r) for r in got], [len(l.syllables) for l in lines])
        self.assertTrue(all(0 < p < 1 for r in got for three in r for p in three))
        stressed, pause, _ = zip(*got[0])
        self.assertGreater(stressed[0], stressed[3])  # "walk" over "the"
        self.assertEqual(max(range(len(pause)), key=pause.__getitem__), len(pause) - 1)  # the line's end

    def test_small_words_in_slang_spelling_stay_small(self):
        self.assertTrue({"tha", "dat", "dem", "dey", "dont", "im"} <= rhymes.FUNCTION_WORDS)

    def test_the_learned_file_reads(self):
        heard = rhymes._spoken()
        self.assertGreater(len(heard), 500)
        for (word, n, k), counts in heard.items():
            self.assertTrue(0 <= k < n and counts and min(counts.values()) > 0, word)
            self.assertLessEqual(set(counts), set(rhymes.VOWELS), word)

    def test_a_rarer_pronunciation_makes_a_rhyme_less_likely(self):
        line = rhymes._Line("ten pen tin", rhymes._Speaker(), "standard")
        ten, pen, tin = line.syllables
        self.assertGreater(rhymes._shared(ten, pen), .9)
        self.assertLess(rhymes._shared(ten, tin), .5)
        self.assertGreater(rhymes._shared(ten, tin), 0)
        fit = lambda k, m: rhymes._fit([line], (0, k, 1), (0, m, 1))
        self.assertLess(fit(0, 2), fit(0, 1))

    def test_hidden_pronunciations_rhyme_and_the_usual_ones_still_do(self):
        for end, usual, hidden in (("forget", "bet", "quit"), ("ten", "men", "grin")):
            for other in (usual, hidden):
                got = run(f"they told me to {end}" if end == "forget" else f"they counted up to {end}", f"and that was all the {other}")
                self.assertEqual(len({s["group"] for s in got["spans"] if s["sure"]}), 1, (end, other))

    def test_a_song_correction_replaces_the_odds(self):
        self.assertEqual(rhymes._Speaker({"ten": "tan"}).say("ten")[0], rhymes._known("tan"))
        self.assertIsNone(self.vowels("ten", ten="tan"))

    def test_an_accent_that_changes_a_vowel_overrides_the_odds(self):
        self.assertIsNone(self.vowels("ten", "southern"))  # already "tin"
        self.assertEqual(self.vowels("forget", "southern"), self.vowels("forget"))

    def test_words_that_sound_alike_rhyme_the_same_however_spelled(self):
        for a, b in (("soul", "sole"), ("sun", "son"), ("write", "right"), ("prophet", "profit"), ("knight", "night"),
                     ("flow", "floe"), ("reign", "rain"), ("weigh", "way")):
            other = {"soul": "goal", "sun": "gun", "write": "kite", "prophet": "off it", "knight": "kite",
                     "flow": "snow", "reign": "train", "weigh": "clay"}[a]
            marks = [[(s["line"], s["group"]) for s in run(f"they looked upon the {w}", f"we stopped beside the {other}")["spans"]]
                     for w in (a, b)]
            self.assertTrue(marks[0], a)
            self.assertEqual(marks[0], marks[1], (a, b))

    def test_blanked_out_words_are_not_guessed(self):
        for word in ("f**k", "f----n'", "b****"):
            r = run(f"we never {word} around", "they made a sound")
            self.assertEqual(r["unknown"], [word])
        self.assertEqual(run("b--but we walk")["unknown"], [])
        got = rhymes.analyse(["what the f**k", "he had no luck"], corrections={"f**k": "duck"})
        self.assertEqual((got["unknown"], len(got["spans"])), ([], 2))


if __name__ == "__main__":
    unittest.main()
