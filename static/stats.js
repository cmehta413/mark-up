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
  const start = "Each column is one bar of lyrics. Taller means more of it rhymes. Click one to hear it.";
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
  strip.setAttribute("aria-label", `Share of each bar that rhymes, from first to last. The densest is “${lines[best.line].text}”.`);
  say(null);
  box.append(el("h3", "", "Through the song"), strip, said);
  return box;
}

export function drawStats(box, stats, lines, jump) {
  if (!stats) return box.replaceChildren(el("p", "hint", "There aren’t enough lyrics to count."));
  const t = stats.typical, p = stats.pattern, figures = el("div", "figures");
  figures.append(
    figure(percent(stats.density), "of syllables rhyme", `${percent(t.density[0])} to ${percent(t.density[1])}`),
    figure(percent(stats.endings / stats.bars), `of bars end on a rhyme (${stats.endings} of ${stats.bars})`, `${percent(t.endings[0])} to ${percent(t.endings[1])}`),
    figure(stats.inside.toFixed(1), "rhymes inside each bar, before its ending", `${t.inside[0].toFixed(1)} to ${t.inside[1].toFixed(1)}`));
  const words = [];
  const list = (title, found, more = 0) => {
    if (!found.length) return;
    const s = el("section", "stat");
    s.append(el("h3", "", title), el("p", "stat-words", found.join(" / ") + (more > 0 ? ` and ${more} more` : "")));
    words.push(s);
  };
  list("Longest rhyme", stats.longest);
  list("Sound that returns most", stats.biggest, stats.biggest_count - stats.biggest.length);
  box.replaceChildren(figures,
    bars("How bars end", [["Same rhyme, 3+ bars", p.runs], ["Pairs", p.pairs], ["Every other bar", p.alternating], ["Further apart", p.apart], ["No rhyme found", p.none]],
      stats.longest_run > 2 ? `Bars, by the rhyme at the end. The longest run is ${stats.longest_run} bars.` : "Bars, by the rhyme at the end."),
    bars("Size of rhymes", [["1 syllable", stats.lengths[0]], ["2 syllables", stats.lengths[1]], ["3 or more", stats.lengths[2]]], "Every rhyming word or phrase, by length."),
    throughSong(stats, lines, jump), ...words,
    el("p", "hint wide", "Counted from the written lyrics, so rhymes made by delivery can be missed. A bar here is one line of lyrics. Rhyme colors you add or remove count too. “Usually” is the middle half of 45 rap songs, mostly from the 1990s and 2000s."));
}
