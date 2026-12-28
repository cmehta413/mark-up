"""Devices that can be spotted from the words alone: forms of repetition, alliteration, similes and ad-libs.

Terms follow standard rhetoric: anaphora (lines that open alike), epistrophe (lines that close alike), anadiplosis (a line
opening with the last line's ending), epizeuxis (words said again at once). The rules were checked on lines that scholars print
as examples of each device: tests/scholars.py. See docs/rap-reference.md."""
import re

import rhymes

KINDS = {  # sign, name, what it means. R and /p/ are common signs; the rest is this app's shorthand.
    "refrain": ("R", "repeated line", "the same whole line comes back, as in a hook"),
    "anaphora": ("a… a…", "anaphora", "nearby lines open with the same words"),
    "epistrophe": ("…a …a", "epistrophe", "nearby lines close with the same words"),
    "anadiplosis": ("…a a…", "anadiplosis", "a line opens with the words that closed the last one"),
    "epizeuxis": ("a a", "epizeuxis", "words said again straight away"),
    "alliteration": ("/p/", "alliteration", "words close together start with the same sound: three in a row, or a pair joined by “and”"),
    "simile": ("≈", "simile", "a likely comparison, using “like” or “as”"),
    "adlib": ("( )", "ad-lib", "words in brackets: an ad-lib or a backing vocal")}
IPA = {"CH": "tʃ", "JH": "dʒ", "TH": "θ", "DH": "ð", "SH": "ʃ", "ZH": "ʒ", "HH": "h", "Y": "j"}  # other sounds are written as they are
ALIKE = 3  # words in a row that make alliteration
NEAR = 2  # lines apart that still sound like one pattern
SMALL = rhymes.FUNCTION_WORDS | rhymes.AD_LIBS
STARTERS = {"a", "an", "some"}  # "like a" compares with a thing; "like they" and "like when" mostly do not
OWNERS = set("the my your his her our their".split())
LEADS = OWNERS | set("a an and but or for that this these those so then even cause 'cause in of to with".split())  # may come before a repeated word
CLAUSE = set("and but or so cause 'cause cuz because when while if that i i'm".split())  # a simile is over by here
# Before "like", these make it a verb or a filler: "I like the", "would like a".
LIKERS = set("""i you we they he she who to don't didn't doesn't do did really also i'd you'd we'd they'd he'd she'd would might
may i'll never if everybody nobody somebody""".split())
QUOTERS = {"i'm", "it's", "that's", "all"}  # "I'm like a match" compares; "I'm like, whoa" does not
# "Cold as ice": describing words that Wilstach's Dictionary of Similes (1924 edition) often has before a lone "as".
QUALITIES = set("""sweet soft white bright fair pure clear swift pale fresh black calm light thick cold red free dark silent still true
beautiful happy smooth dull mild dead strong sad chaste dry gay straight fast deep useless busy firm blind fierce lovely wild bare
keen loud quiet hard sharp plain clean hot proud warm quick stiff vain gentle graceful naked merry thin tender blue rich weak drunk
mute faint glad green motionless safe barren false flat foolish round deaf yellow high noisy rare helpless hollow hungry restless
slow bitter harmless lonely peaceful strange low careless brown loose poor wide fat cool dim pleasant plump stupid tight bald
crooked cruel fickle frail grim mad pretty rigid heavy mean jealous rough solid brave holy humble lazy lean nimble sacred silly
sleek blunt ugly tough sour vast young big old tall small""".split())
MEASURES = set("much many long soon far well good".split())  # "as long as", "as far as" are not comparisons with a thing
NOT_THINGS = set("""i you we they he she it i'm you're we're they're he's she's it's can could me mine us him them this that these those
ever another everyday whoa ugh duh burp look going""".split())


class _Words:
    """A line's words, leaving out section names in square brackets and anything in round ones."""

    def __init__(self, text):
        shown = re.sub(r"\[[^\]]*\]|\([^)]*\)?", lambda m: " " * len(m[0]), text)
        found = [(m[0].lower().replace("’", "'"), m.start(), m.end()) for m in re.finditer(r"[^\W_]+(?:['’][^\W_]+)*['’]?", shown)]
        self.words = [re.sub(r"in'$", "ing", w).strip("'") for w, _, _ in found]
        self.at = [(a, b) for _, a, b in found]
        self.shown = shown

    def span(self, i, first, stop):
        return i, self.at[first][0], self.at[stop - 1][1]


def _content(words):
    return any(w not in SMALL for w in words)


def _shared(a, b, end):
    """How many words two lines share at their start, or at their end."""
    n = 0
    for x, y in zip(reversed(a), reversed(b)) if end else zip(a, b):
        if x != y:
            break
        n += 1
    return n


def _runs(lines, real, end):
    """Nearby lines that open (or close) with the same words: (line numbers, how many words)."""
    k = 0
    while k < len(real):
        best = None
        for n in range(min(8, len(lines[real[k]].words)), 0, -1):
            run, seen = [k], {tuple(lines[real[k]].words)}
            for m in range(k + 1, len(real)):
                if m - run[-1] > (NEAR if n > 1 else 1):
                    break
                words = lines[real[m]].words
                if _shared(lines[real[k]].words, words, end) >= n and len(words) > n:
                    run.append(m)
                    seen.add(tuple(words))
            words = lines[real[k]].words
            part = words[-n:] if end else words[:n]
            need = 2 if n >= 3 or _content(part) and (n == 2 or end) else 3 if n == 2 or end or _content(part) else 4
            if len(seen) >= need and len(words) > n:  # the same whole line again is a refrain, not this
                best = [real[m] for m in run], n
                break
        if best:
            yield best
            k = real.index(best[0][-1])
        k += 1


def _alliteration(line):
    """Runs of different words that start with the same consonant sound, small words between them left out: three in a row, or
    two joined by "and". Any other pair is not marked: in real verses pairs are hardly commoner than in shuffled words."""
    heard = [(k, w, rhymes.first_sound(w)) for k, w in enumerate(line.words) if w not in SMALL]
    runs, run = [], []
    for item in heard + [(None, None, None)]:
        if run and (not item[2] or item[2] != run[-1][2]):
            if len({w for _, w, _ in run}) > 1:
                runs.append(run)
            run = []
        if item[2]:
            run.append(item)
    for run in runs:
        joined = any(b[0] - a[0] == 2 and line.words[a[0] + 1] in ("and", "n", "or") and a[1] != b[1] for a, b in zip(run, run[1:]))
        if joined or len({w for _, w, _ in run}) >= ALIKE:
            yield [k for k, _, _ in run]


def _similes(line):
    words = line.words
    for k, w in enumerate(words):
        before, after = words[k - 1] if k else "", words[k + 1:k + 2]
        if not after:
            continue
        if w == "like":
            thing = after[0] in STARTERS | OWNERS
            # "Treat you like a slave", but not "you like a party".
            them = before == "you" and after[0] in STARTERS and k > 1 and words[k - 2] not in SMALL
            if (after[0] in NOT_THINGS  # "another": "like another Helen" gives an instance, not a likeness (Gummere)
                    or before in LIKERS and not them or not thing and (after[0] in SMALL or before in QUOTERS)
                    or thing and k + 2 >= len(words) or before in ("feel", "feels", "felt") and after[0].endswith("ing")):
                continue
            stop = k + 1
        elif w == "as":
            second = next((m for m in (k + 2, k + 3) if words[m:m + 1] == ["as"]), None)
            if second and words[second - 1] not in MEASURES | SMALL:
                stop = second + 1
            elif before in QUALITIES and "as" not in words[max(0, k - 3):k]:
                stop = k + 1
            else:
                continue
            if stop >= len(words) or words[stop] in NOT_THINGS | CLAUSE:
                continue
        else:
            continue
        first = stop
        while stop < len(words) and not (words[stop] in CLAUSE and words[stop + 1:stop + 2] not in (['a'], ['an'])) and not re.search(r"[,.;:!?\u2014]", line.shown[line.at[stop - 1][1]:line.at[stop][0]]):
            stop += 1
        if stop > first:
            yield k, stop


def _doubling(x, y):
    """(words shared, words before them) when line y opens with the words that end line x, as in "to fear, / That fear"."""
    for lead in range(3):
        if any(w not in LEADS for w in y[:lead]):
            break
        for n in range(min(8, len(x) - 1, len(y) - lead - 1), 0, -1):
            if x[-n:] == y[lead:lead + n] and _content(x[-n:]) and x[:n] != x[-n:]:
                return n, lead
    return None


def find(texts):
    """[{line, start, end, kind, group, count, sign}]: every place a device is used. The same group belongs together."""
    lines = [_Words(t or "") for t in texts]
    real = [i for i, line in enumerate(lines) if line.words]
    out, group = [], 0

    def add(kind, places, count=None, sign=None):
        nonlocal group
        out.extend({"line": i, "start": a, "end": b, "kind": kind, "group": group, "count": count or len(places),
                    "sign": sign or KINDS[kind][0]} for i, a, b in places)
        group += 1

    whole = {}
    for i in real:
        if len(lines[i].words) >= 3:
            whole.setdefault(tuple(lines[i].words), []).append(i)
    for n, same in enumerate([same for same in whole.values() if len(same) > 1], 1):
        add("refrain", [lines[i].span(i, 0, len(lines[i].words)) for i in same], sign=f"R{n}")
    for kind, end in (("anaphora", False), ("epistrophe", True)):
        for run, n in _runs(lines, real, end):
            add(kind, [lines[i].span(i, *((len(lines[i].words) - n, len(lines[i].words)) if end else (0, n))) for i in run])
    for a, b in zip(real, real[1:]):
        x, y = lines[a].words, lines[b].words
        if found := _doubling(x, y):
            n, lead = found
            add("anadiplosis", [lines[a].span(a, len(x) - n, len(x)), lines[b].span(b, lead, lead + n)])
    for i in real:
        words, k = lines[i].words, 0
        while k < len(words):
            best = 0, 1
            for n in range(1, min(6, (len(words) - k) // 2) + 1):
                part, times = words[k:k + n], 1
                while words[k + times * n:k + (times + 1) * n] == part:
                    times += 1
                if (times > 1 and not part[0].isdigit() and (_content(part) or times > 2 or n > 2)
                        and n * times > best[0] * best[1]):
                    best = n, times
            n, times = best
            if n:
                add("epizeuxis", [lines[i].span(i, k, k + times * n)], times)
                k += times * n - 1
            k += 1
        for run in _alliteration(lines[i]):
            sound = rhymes.first_sound(lines[i].words[run[0]])
            add("alliteration", [lines[i].span(i, k, k + 1) for k in run], sign="/" + "".join(IPA.get(x, x.lower()) for x in sound) + "/")
        for first, stop in _similes(lines[i]):
            add("simile", [lines[i].span(i, first, stop)])
    for i, text in enumerate(texts):
        for m in re.finditer(r"\([^)]*\w[^)]*\)?", text or ""):
            add("adlib", [(i, m.start(), m.end())])
    return sorted(out, key=lambda s: (s["line"], s["start"], -s["end"]))
