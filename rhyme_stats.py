"""How a song rhymes, in numbers. Works from the rhymes the engine found plus the user's own rhyme colours."""
from store import cut

# The middle half of 45 mostly 1990s and 2000s rap songs, measured with this same code (see docs/rap-reference.md).
TYPICAL = {"density": (.13, .21), "endings": (.52, .73), "inside": (.23, .45)}


def with_marks(lines, spans, marks):
    """The engine's sure rhymes with the user's changes on top, as the page shows them. Offsets are Python characters."""
    cells = [[None] * len(text) for text in lines]
    for n, s in enumerate(spans):
        if s["sure"]:
            cells[s["line"]][s["start"]:s["end"]] = [(s["group"], n)] * (s["end"] - s["start"])
    for m in marks:
        if m["style"] != "rhyme":
            continue
        same = [i for i, text in enumerate(lines) if text == m["line_text"]]
        if not same:
            continue
        at = min(same, key=lambda i: abs(i - m["line_index"]))
        a, b = len(cut(lines[at], 0, m["start"])), len(cut(lines[at], 0, m["end"]))
        cells[at][a:b] = [(f"own{m['color']}", f"own{m['id']}") if m["color"] else None] * (b - a)
    out = []
    for i, row in enumerate(cells):
        for k, cell in enumerate(row):
            if cell and k and row[k - 1] == cell:
                out[-1]["end"] = k + 1
            elif cell:
                out.append({"line": i, "start": k, "end": k + 1, "group": cell[0]})
    size = {}  # one rhyme cut in two by a mark still counts once
    for group, n in {cell for row in cells for cell in row if cell}:
        size[group] = size.get(group, 0) + 1
    return [s for s in out if size[s["group"]] > 1]


def _whole_words(text, start, end):
    """"sentative" reads better as "representative"."""
    inside = lambda k: text[k].isalnum() or text[k] in "'’"
    while start and inside(start - 1) and inside(start):
        start -= 1
    while end < len(text) and inside(end - 1) and inside(end):
        end += 1
    return text[start:end].strip()


def stats(lines, beats, spans):
    """None when there are too few lines to say anything."""
    bars = [i for i, (syllables, _) in enumerate(beats) if syllables]
    if len(bars) < 4:
        return None
    rhymed, ending, inside, lengths, families = {i: set() for i in bars}, {}, 0, [0, 0, 0], {}
    for s in spans:
        i = s["line"]
        hit = [k for k, (a, b) in enumerate(beats[i][0]) if a < s["end"] and b > s["start"]] if i in rhymed else []
        if not hit:
            continue
        rhymed[i].update(hit)
        lengths[min(len(hit), 3) - 1] += 1
        last = beats[i][1]
        if last and s["start"] < last[1] and s["end"] >= last[1]:
            ending[i] = s["group"]
        else:
            inside += 1
        families.setdefault(s["group"], []).append((len(hit), _whole_words(lines[i], s["start"], s["end"])))

    # Sort each bar by the shape its ending makes with the bars around it.
    ends, pattern = [ending.get(i) for i in bars], dict.fromkeys(("runs", "pairs", "enclosed", "alternating", "skipping", "apart", "none"), 0)
    k = longest_run = 0
    end = lambda i: ends[i] if 0 <= i < len(ends) else None
    # ABBA: a pair between two lines that rhyme with each other and with neither neighbour.
    enclosed = {i + n for i in range(len(ends) - 3) for n in range(4)
                if None not in ends[i:i + 2] and ends[i] == ends[i + 3] != ends[i + 1] == ends[i + 2]
                and end(i - 1) != ends[i] != end(i + 4)}
    while k < len(ends):
        if k in enclosed:
            pattern["enclosed"] += 1
            k += 1
            continue
        stop = k + 1
        while ends[k] is not None and stop < len(ends) and ends[stop] == ends[k]:
            stop += 1
        size = stop - k
        if size > 1:
            pattern["pairs" if size == 2 else "runs"] += size
            longest_run = max(longest_run, size)
        elif ends[k] is None:
            pattern["none"] += 1
        else:
            # ABAB needs the lines in between to rhyme with each other too; AxA only skips a line.
            weave = [n for n in (-2, 2) if end(k + n) == ends[k]]
            both = any(end(k + n // 2) is not None and end(k + n // 2) in (end(k + n // 2 - 2), end(k + n // 2 + 2)) for n in weave)
            pattern["alternating" if both else "skipping" if weave else "apart"] += 1
        k = stop

    def words(group):
        return list({w.lower(): w for _, w in reversed(families[group])}.values())[::-1]
    def long_words(group):  # longest first, without the one-syllable words that joined the same rhyme
        most = sorted(families[group], key=lambda m: -m[0])
        return list({w.lower(): w for n, w in reversed(most) if 2 * n >= most[1][0]}.values())[::-1]
    shown = [g for g in families if len(words(g)) > 1]
    longest = max(shown, key=lambda g: (sorted((n for n, _ in families[g]), reverse=True)[1], len(families[g])), default=None)
    biggest = max(shown, key=lambda g: (len(words(g)), len(families[g])), default=None)
    total = sum(len(beats[i][0]) for i in bars)
    return {
        "bars": len(bars), "syllables": total, "typical": TYPICAL,
        "density": round(sum(map(len, rhymed.values())) / total, 3),
        "endings": sum(e is not None for e in ends), "inside": round(inside / len(bars), 2),
        "syllables_per_bar": round(total / len(bars), 1),
        "pattern": pattern, "longest_run": longest_run, "lengths": lengths,
        "longest": long_words(longest)[:4] if longest is not None else [],
        "biggest": words(biggest)[:12] if biggest is not None else [],
        "biggest_count": len(words(biggest)) if biggest is not None else 0,
        "by_bar": [{"line": i, "rhymed": len(rhymed[i]), "syllables": len(beats[i][0])} for i in bars],
    }


def scheme(lines, beats, spans):
    """Rhymes in rhyme-scheme letters, extended to rhymes inside the line, passage by passage: A, B, C… in order of appearance. `row` spells out every rhyme in a
    line, so "skating … town … down … relating" is ABBA, and ends in x if the ending rhymes with nothing in the song.
    `letter` is the line's end rhyme alone, x if no other ending in the passage shares it. A passage ends where no end rhyme crosses: at a gap in the lyrics, or once
    it is eight lines long. Sixteen lines is the limit."""
    ending = {}
    for s in spans:
        last = beats[s["line"]][1]
        if last and s["start"] < last[1] and s["end"] >= last[1]:
            ending[s["line"]] = s["group"]
    passages, now, gap = [], [], False
    for i, text in enumerate(lines):
        if not beats[i][0]:
            gap = gap or not text.strip()
            continue
        if len(now) >= (3 if gap else 8):
            before = {ending[k] for k in now[-3:] if k in ending}
            ahead = [k for k in range(i, len(lines)) if beats[k][0]][:3]
            if len(now) >= 16 or not before & {ending.get(k) for k in ahead}:
                passages.append(now)
                now = []
        now.append(i)
        gap = False
    if now:
        passages.append(now)
    out = []
    for passage in passages:
        groups, letters = [ending.get(i) for i in passage], {}
        inside = {i: sorted((s for s in spans if s["line"] == i), key=lambda s: s["start"]) for i in passage}
        found = []
        for i, g in zip(passage, groups):
            row = [{"letter": _letter(letters.setdefault(s["group"], len(letters))), "group": s["group"]}
                   for s in inside[i]]
            if g is None:
                row.append({"letter": "x", "group": None})
            paired = g is not None and groups.count(g) > 1
            found.append({"line": i, "letter": _letter(letters[g]) if paired else "x", "row": row, "group": g if paired else None,
                          "word": next((_whole_words(lines[i], s["start"], s["end"]) for s in inside[i]
                                        if s["group"] == g and s["end"] >= beats[i][1][1]), "") if paired else ""})
        out.append(found)
    return out


def _letter(n):
    return chr(65 + n % 26) + "\u2032" * (n // 26)
