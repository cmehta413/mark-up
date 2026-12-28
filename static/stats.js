// How the song rhymes, in numbers. The counting happens in rhyme_stats.py.
const el = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
};
const percent = n => Math.round(n * 100) + "%";
const some = (n, one, many = one + "s") => `${n} ${n === 1 ? one : many}`;

function figure(value, what, typical) {
  const box = el("div", "figure");
  box.append(el("strong", "", value), el("span", "", what), el("small", "", "Usually " + typical));
  return box;
}

// Rows of [name, count], drawn as bars from a shared start.
function bars(title, rows, hint) {
  const box = el("section", "stat"), list = el("dl", "stat-bars"), most = Math.max(1, ...rows.map(r => r[1]));
  for (const [name, count] of rows) {
    const value = el("dd"), bar = el("i");
    bar.style.setProperty("width", `${80 * count / most}%`);
    value.append(bar, el("span", "", count));
    list.append(el("dt", "", name), value);
  }
  box.append(el("h3", "", title), el("p", "hint", hint), list);
  return box;
}

function throughSong(stats, lines, jump) {
  const box = el("section", "stat wide"), strip = el("div", "strip"), said = el("p", "hint strip-says");
  const start = "Each column is one line. Taller means more of it rhymes. Click one to hear it.";
  const say = b => { said.textContent = b ? `${b.rhymed} of ${some(b.syllables, "syllable")} rhyme: “${lines[b.line].text}”` : start; };
  for (const b of stats.by_bar) {
    const column = el("div", "column"), fill = el("i");
    fill.style.setProperty("height", `${100 * b.rhymed / b.syllables}%`);
    column.append(fill);
    column.onpointerenter = () => say(b);
    if (lines[b.line].ms != null) column.onclick = () => jump(lines[b.line].ms);
    strip.append(column);
  }
  strip.onpointerleave = () => say(null);
  strip.setAttribute("role", "img");
  const best = stats.by_bar.reduce((a, b) => b.rhymed / b.syllables > a.rhymed / a.syllables ? b : a);
  strip.setAttribute("aria-label", `Share of each line that rhymes, from first to last. The densest is “${lines[best.line].text}”.`);
  say(null);
  box.append(el("h3", "", "Through the song"), strip, said);
  return box;
}

export function drawStats(box, stats, lines, jump) {
  if (!stats) return box.replaceChildren(el("p", "hint", "There aren’t enough lyrics to count."));
  const t = stats.typical, p = stats.pattern, figures = el("div", "figures");
  figures.append(
    figure(percent(stats.density), "rhyme density: syllables that rhyme", `${percent(t.density[0])} to ${percent(t.density[1])}`),
    figure(percent(stats.endings / stats.bars), `of lines have an end rhyme (${stats.endings} of ${stats.bars})`, `${percent(t.endings[0])} to ${percent(t.endings[1])}`),
    figure(stats.inside.toFixed(1), "rhyming words or phrases before the line’s end, per line", `${t.inside[0].toFixed(1)} to ${t.inside[1].toFixed(1)}`));
  const words = [];
  const list = (title, found, more = 0) => {
    if (!found.length) return;
    const s = el("section", "stat");
    s.append(el("h3", "", title), el("p", "stat-words", found.join(" / ") + (more > 0 ? ` and ${more} more` : "")));
    words.push(s);
  };
  list("Longest rhyme", stats.longest);
  list("Largest rhyme group", stats.biggest, stats.biggest_count - stats.biggest.length);
  box.replaceChildren(figures,
    bars("End rhymes", [["Couplets (AA)", p.pairs], ["Monorhyme (AAA+)", p.runs], ["Enclosed (ABBA)", p.enclosed], ["Alternate (ABAB)", p.alternating], ["Every other line (A–A)", p.skipping], ["Further apart", p.apart], ["None found (x)", p.none]],
      stats.longest_run > 2 ? `Lines in each pattern. The longest monorhyme is ${stats.longest_run} lines.` : "Lines in each pattern."),
    bars("Rhyme length", [["1 syllable", stats.lengths[0]], ["2 syllables", stats.lengths[1]], ["3 or more", stats.lengths[2]]], "Two syllables or more is a multisyllabic rhyme, or “multi”."),
    throughSong(stats, lines, jump), ...words,
    el("p", "hint wide", (stats.strictness === "balanced" ? "" : "The usual ranges were measured with “How strict” on Balanced, so compare with care. ") + "Counted from the written lyrics, so some rhymes are missed, mostly inside lines, and the true numbers are usually a little higher. Slant rhymes are included. A line is often one bar (four beats) but not always, so these count lines. Rhyme colors you add or remove count too. “Usually” is the middle half of 45 rap songs, mostly from the 1990s and 2000s, counted by this app, so don’t compare it with figures from elsewhere."));
}
