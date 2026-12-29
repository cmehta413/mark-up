import { initLibrary } from "/library.js";
import { initCollections } from "/collections.js";
import { drawStats } from "/stats.js";
import { dipPen, drawWet, dryUp, liftPen, makePicture, movePen, onWetInk, picture, plainHand, pressPen, wetHand, wetNow } from "/ink.js";

const $ = id => document.getElementById(id);
const clock = ms => `${Math.floor(ms / 60000)}:${String(Math.floor(ms / 1000) % 60).padStart(2, "0")}`;
const el = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
};

let now = { state: "connecting" }, nowAt = 0, epoch = 0, pending = 0; // latest reading from Spotify
let song = null, notes = [], lyrics = null, lyricsProblem = ""; // what is on the page
let marks = [], voices = [], labels = {}, rhymes = null, devices = null, rhymeProblem = "", stats, traced = null, heard = -1; // markup on the lyrics
let wanted = null, follow = true; // wanted: uri being shown or loaded
let shownPen = "all", cards = [];
let shownAt = 0, revealing = null, autoScroll = 0; // last position shown; a note to bring into view; until when scrolling is ours
let draft = null, taking = null, rows = [], userScrolled = 0; // taking: a note being marked out as the song plays

async function api(path, method = "GET", body) {
  let response;
  try {
    response = await fetch(path, method === "GET" ? {} :
      { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
  } catch { throw new Error("Mark Up has stopped. Start it again to continue."); }
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Something went wrong.");
  return data;
}

// ---- playback ----
const isLive = () => song && now.track?.uri === song.uri;
function position() {
  if (!isLive()) return null;
  const moved = now.state === "playing" ? performance.now() - nowAt : 0;
  return Math.min(song.duration_ms, now.position_ms + moved);
}

async function poll() {
  const started = epoch, asked = performance.now();
  try {
    const reading = await api("/api/now");
    if (started === epoch && !pending) { // ignore readings from before or during a jump
      now = reading;
      nowAt = (asked + performance.now()) / 2;
    }
  } catch (e) {
    if (started === epoch && !pending) now = { state: "problem", error: e.message };
  }
  if (isLive() && wanted === song.uri) follow = true; // a song opened by hand is followed again once it plays
  if (taking && now.track && now.track.uri !== taking.uri) finishTaking(); // the song ended: keep what was marked
  if (follow && !draft && !busyReading() && now.track && now.track.uri !== wanted) await show(now.track.uri);
  status();
  setTimeout(poll, document.hidden ? 3000 : 1000);
}

async function control(action, extra = {}) {
  epoch++; pending++;
  try { await api("/api/player", "POST", { action, ...extra }); }
  catch (e) { $("message").textContent = e.message; }
  epoch++; pending--;
}

async function jump(ms) {
  ms = Math.max(0, Math.round(ms));
  userScrolled = 0;
  if (isLive()) {
    now = { ...now, position_ms: ms };
    nowAt = performance.now();
    await control("seek", { ms });
  } else await control("play_track", { uri: song.uri, ms });
}

function status() {
  const idle = { connecting: "Connecting to Spotify…", closed: "Open Spotify and play a song. It will appear here.",
    stopped: "Play a song in Spotify. It will appear here.", unsupported: "An advert is playing. The next song will appear here.",
    problem: now.error }[now.state];
  let text = "";
  if (!song) text = idle || "Loading…";
  else if (now.state === "problem") text = now.error;
  else if (lyricsProblem) text = lyricsProblem;
  else if (!lyrics) text = "Looking for lyrics…";
  else if (lyrics.status === "missing") text = "No lyrics found for this song. You can still annotate the sound.";
  else if (lyrics.status === "instrumental") text = "This one is instrumental. Annotate the sound on the timeline.";
  else if (!lyrics.timed) text = "These lyrics have no timing, so they won't follow along. You can still annotate each line.";
  if ($("message").textContent !== text) $("message").textContent = text;
  $("retry").hidden = !song || !(lyricsProblem || lyrics?.status === "missing");
  const elsewhere = song && now.track && now.track.uri !== song.uri;
  const line = elsewhere ? draft ? `${now.track.name} is playing now. This note is still for ${song.name}.` : `Now playing: ${now.track.name}.`
    : song && { closed: "Spotify is closed. Open it to carry on.", unsupported: "An advert is playing. Your song will carry on after it." }[now.state] || "";
  $("banner").hidden = !line;
  if ($("banner-text").textContent !== line) $("banner-text").textContent = line;
  $("banner-go").hidden = !elsewhere || !!draft;
  $("toggle").textContent = isLive() && now.state === "playing" ? "Pause" : "Play";
  $("back15").disabled = $("ahead15").disabled = !isLive();
  {
    const b = $("take");
    b.disabled = !taking && (!isLive() || !!draft);
    b.title = draft ? "Finish the note you are writing first" : isLive() || taking ? "Highlights each line as it plays until you finish. Shortcut: N" : "Play this song to start a note";
  }
}

// ---- showing a song ----
async function show(uri) {
  wanted = uri;
  try {
    const got = await api("/api/song?uri=" + encodeURIComponent(uri));
    if (wanted !== uri) return;
    ({ song, notes, marks, voices, color_labels: labels } = got);
    fillSongNote(got.song_note);
  } catch (e) {
    if (wanted === uri) { wanted = song?.uri ?? null; $("message").textContent = e.message; }
    return;
  }
  dropHint(); hinted = null;
  lyrics = rhymes = devices = traced = null; stats = undefined; heard = -1; lyricsProblem = rhymeProblem = ""; stopTaking(); userScrolled = 0;
  shownAt = 0; $("clock").textContent = "0:00";
  arrive();
  hideToolbar();
  $("name").textContent = song.name;
  $("name").className = song.name.length > 36 ? "longer" : song.name.length > 16 ? "long" : "";
  $("artist").textContent = [song.artist, song.album].filter(Boolean).join(" · ");
  const local = uri.startsWith("spotify:local:"), podcast = uri.startsWith("spotify:episode:");
  $("credit").hidden = local; // files from this Mac are not Spotify's content
  $("open-spotify").href = uri;
  $("back15").hidden = $("ahead15").hidden = !podcast;
  $("scrap").hidden = !song.artwork;
  if (song.artwork) $("art").src = song.artwork;
  document.title = song.name + " – Mark Up";
  $("length").textContent = clock(song.duration_ms);
  $("timeline").setAttribute("aria-valuemax", song.duration_ms);
  $("player").hidden = $("lyrics-bar").hidden = $("divider").hidden = $("margins").hidden = false;
  drawKey(); drawRhymeTools(); drawDevices(); showStats();
  autoScroll = performance.now() + 500;
  window.scrollTo(0, 0);
  render(); status();
  loadLyrics(uri);
}

async function loadLyrics(uri, refresh = "") {
  let got = null, problem = "";
  try { got = await api("/api/lyrics?uri=" + encodeURIComponent(uri) + refresh); }
  catch (e) { problem = e.message; }
  if (song?.uri !== uri) return;
  lyrics = got; lyricsProblem = problem;
  render(); status();
  loadRhymes(); loadDevices();
  if (revealing != null) { showNote(revealing); revealing = null; }
}

const place = ms => 100 * Math.min(1, ms / (song.duration_ms || 1)) + "%";
const width = ms => 100 * ms / (song.duration_ms || 1) + "%";

function timeButton(ms) {
  if (ms == null) return el("span");
  const b = el("button", "time", clock(ms));
  b.setAttribute("aria-label", "Jump to " + clock(ms));
  b.onclick = () => jump(ms);
  return b;
}
function noteButton(note, text = note.body) {
  const b = el("button", "note", text);
  b.title = "Edit note";
  b.onclick = () => compose({ ...note });
  return b;
}

// Where something was written; if the lyrics were replaced since, the nearest identical line.
function findLine(item, lines) {
  if (lines[item.line_index]?.text === item.line_text) return item.line_index;
  return lines.map((l, k) => k).filter(k => lines[k].text === item.line_text)
    .sort((a, b) => Math.abs(a - item.line_index) - Math.abs(b - item.line_index))[0] ?? -1;
}

// Every line a note covers. A note with an end time runs over all the lines sung before then.
function noteLines(note, lines) {
  const first = note.kind === "lyric" ? findLine(note, lines) : -1;
  if (first < 0) return [];
  if (note.end_ms == null || lines[first].ms == null) return [first];
  return [first, ...linesBetween(lines[first].ms + 1, note.end_ms - 1, lines).filter(i => i > first)];
}
const linesBetween = (from, to, lines) => lines.map((l, i) => i).filter(i => lines[i].text && lines[i].ms != null && lines[i].ms >= from && lines[i].ms <= to);
function lineNames(covered) {
  const a = lineNumber(covered[0]), b = lineNumber(covered.at(-1));
  return a === b ? `line ${a}` : `lines ${a}–${b}`;
}

const foundRhymes = () => (rhymes?.spans || []).filter(s => s.sure || showMaybe);
// Rhymes the user's own marks have left with a single word, which then rhymes with nothing.
let lonely = new Set();
function findLonely(lines) {
  const own = marks.filter(m => m.style === "rhyme").map(m => ({ ...m, line: findLine(m, lines) })), left = new Map();
  for (const s of foundRhymes()) {
    let from = s.start; // how far this word is covered by marks
    for (const m of own.filter(m => m.line === s.line).sort((a, b) => a.start - b.start)) if (m.start <= from) from = Math.max(from, m.end);
    left.set(s.group, (left.get(s.group) || 0) + (from < s.end ? 1 : 0));
  }
  lonely = new Set([...left].filter(([, n]) => n < 2).map(([group]) => group));
}
// Every mark has a stroke of its own. Until its picture is drawn, a ready-made one stands in.
function inkStroke(stroke, { id, color, hand }) {
  hand ||= plainHand(id);
  const show = url => { stroke.style.borderImageSource = `url(${url})`; }, own = picture(color, hand);
  show(own || `/strokes/${color}-${id % 3}.webp`);
  if (!own) makePicture(color, hand).then(url => { if (url) show(url); });
}
// Splits a line into pieces wherever a highlight, underline or rhyme begins or ends.
function paintLine(text, i, lines) {
  const here = marks.filter(m => findLine(m, lines) === i);
  const auto = foundRhymes().filter(s => s.line === i && !lonely.has(s.group));
  const used = devicesOn(i);
  const cuts = [...new Set([0, text.length, ...[...here, ...auto, ...used].flatMap(m => [m.start, m.end])])].sort((a, b) => a - b);
  const pieces = [];
  let stroke = null, inked = null; // one marker stroke holds every piece it covers, so it reads as a single sweep
  for (let k = 0; k + 1 < cuts.length; k++) {
    const [a, b] = [cuts[k], cuts[k + 1]], over = m => m.start <= a && m.end >= b, cls = [], says = [];
    let group = null, edge = null;
    const marker = here.find(m => over(m) && m.style === "highlight");
    if (marker !== inked) {
      inked = marker;
      stroke = marker ? el("span", "stroke hl" + marker.color) : null;
      if (stroke) {
        pieces.push(stroke);
        inkStroke(stroke, marker);
      }
      if (stroke && labels[marker.color]) stroke.title = labels[marker.color];
    }
    const put = piece => stroke ? stroke.append(piece) : pieces.push(piece);
    if (marker && labels[marker.color]) says.push(labels[marker.color]);
    for (const m of here.filter(m => over(m) && m.style === "underline")) {
      cls.push("ul ul" + m.color);
      if (labels[m.color]) says.push(labels[m.color]);
    }
    if (rhymes) {
      const own = here.find(m => m.style === "rhyme" && over(m)), found = auto.find(over);
      if (own) { if (own.color) { cls.push("rh rh" + own.color); group = "own" + own.color; edge = own; } }
      else if (found) {
        group = found.group; edge = found;
        cls.push("rh rh" + (found.group % 8 + 1) + (found.sure ? "" : " maybe"));
        if (!found.sure) says.push(found.why === "accent" ? "Possible rhyme: works in another accent" : "Possible rhyme: a close call");
      }
    }
    const under = used.filter(over);
    if (under.length) cls.push("dv", ...under.map(d => "dv-" + d.kind));
    if (!cls.length) { put(text.slice(a, b)); continue; }
    const s = el("span", cls.join(" "), text.slice(a, b));
    if (group != null) s.dataset.group = group;
    if (under.length) s.dataset.devices = under.map(d => d.group).join(" ");
    if (edge) { s.classList.toggle("begins", edge.start === a); s.classList.toggle("ends", edge.end === b); }
    if (says.length) s.title = [...new Set(says)].join(", ");
    put(s);
  }
  return pieces;
}

const capital = s => s[0].toUpperCase() + s.slice(1);
const PENS = ["meaning", "rhyme", "sound", "question"];
function smallButton(text, action, says) {
  const b = el("button", "act", text);
  b.setAttribute("aria-label", says);
  b.onclick = action;
  return b;
}
function textLink(text, action) {
  const b = el("button", "textlink", text);
  b.onclick = action;
  return b;
}
async function tearOff(note) {
  if (draft?.id === note.id) return $("delete").click();
  if (!confirm("Tear off this note? This can't be undone.")) return;
  try { await api("/api/notes/" + note.id, "DELETE"); await reloadNotes(note.uri); } catch (e) { alert(e.message); }
}
function drawCards(shown, lineOf) {
  $("pens").replaceChildren(...["all", ...PENS].map(p => {
    const b = el("button", "pen", p === "all" ? "All pens" : capital(p));
    b.setAttribute("aria-pressed", shownPen === p);
    b.onclick = () => { shownPen = p; render(); [...$("pens").children].find(c => c.textContent === b.textContent).focus(); };
    return b;
  }));
  const order = n => n.start_ms ?? (lineOf(n) < 0 ? Infinity : 1e9 + lineOf(n));
  cards = [...shown].sort((a, b) => order(a) - order(b) || a.id - b.id).map((note, k) => {
    const covered = noteLines(note, lyrics?.lines || []), line = covered[0] ?? -1, card = el("article", "card" + (k % 2 ? " even" : "")), top = el("div", "card-top");
    top.append(el("span", "penned " + note.pen, capital(note.pen)), smallButton("Edit", () => compose({ ...note }), "Edit this note"),
      smallButton("Tear off", () => tearOff(note), "Tear off this note"));
    const words = (note.line_text || "").split(" ");
    const where = note.kind !== "lyric" ? clock(note.start_ms) + (note.end_ms != null ? "–" + clock(note.end_ms) : "")
      : (line < 0 ? "" : capital(lineNames(covered)) + ": ") + words.slice(0, 4).join(" ") + (words.length > 4 ? "…" : "");
    const go = textLink(where, () => {
      if (note.kind !== "lyric") return jump(note.start_ms);
      userScrolled = performance.now() + 6000;
      $("sheet").querySelector(`[data-line="${line}"]`)?.scrollIntoView({ block: "center" });
    });
    go.title = note.kind === "lyric" ? "Show this line" : "Play from here";
    go.disabled = note.kind === "lyric" && line < 0;
    const text = el("p", "", note.body);
    text.title = "Click to edit";
    text.onclick = () => { if (getSelection().isCollapsed) compose({ ...note }); };
    card.append(top, go, text);
    return { id: note.id, node: card, covered, ms: note.kind === "lyric" ? null : note.start_ms, end: note.end_ms ?? (note.start_ms ?? 0) + 5000 };
  });
  $("cards").replaceChildren(...(cards.length ? cards.map(c => c.node) : [el("p", "none", shownPen === "all"
    ? "Nothing here yet. Pick a line and start one." : "Nothing in this pen yet. Pick a line and start one.")]));
}
// The column can be minimized to one button. Writing a note opens it for as long as that takes.
const wide = matchMedia("(min-width: 861px)");
let folded = localStorage.getItem("notes-folded") === "on";
function drawFold() {
  const small = folded && !(draft && wide.matches), n = notes.filter(n => n.kind !== "section").length;
  $("margins").classList.toggle("folded", small);
  $("divider").classList.toggle("sr", small);
  $("divider").inert = small;
  $("margins").classList.toggle("writing", !!draft);
  $("fold-notes").textContent = small ? `Show notes (${n})` : "Minimize";
  $("fold-notes").setAttribute("aria-expanded", !small);
}
function fold(on) { folded = on; localStorage.setItem("notes-folded", on ? "on" : "off"); drawFold(); }
$("fold-notes").onclick = () => keepPlace(() => fold(!folded));
wide.onchange = drawFold;
// The bar between the lyrics and the notes. Dragged far enough to the right, it minimizes the notes.
const USUAL = 36, clampWidth = w => Math.min(60, Math.max(24, w));
let notesWidth = clampWidth(+localStorage.getItem("notes-width") || USUAL);
function setNotesWidth(w, keep = true) {
  notesWidth = clampWidth(w);
  document.documentElement.style.setProperty("--notes", notesWidth);
  $("divider").setAttribute("aria-valuemin", 24); $("divider").setAttribute("aria-valuemax", 60);
  $("divider").setAttribute("aria-valuenow", Math.round(notesWidth));
  if (keep) localStorage.setItem("notes-width", notesWidth);
}
setNotesWidth(notesWidth, false);
$("divider").onpointerdown = e => {
  if (e.button) return;
  const bar = $("divider"), box = bar.parentElement, style = getComputedStyle(box);
  const right = box.getBoundingClientRect().right - parseFloat(style.paddingRight), all = box.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
  const grip = e.clientX - $("margins").getBoundingClientRect().left;
  const before = notesWidth;
  let wanted = before;
  bar.setPointerCapture(e.pointerId); bar.classList.add("held"); document.body.classList.add("resizing");
  bar.onpointermove = m => { wanted = 100 * (right - m.clientX + grip) / all; keepPlace(() => setNotesWidth(wanted)); };
  bar.onlostpointercapture = () => {
    bar.onpointermove = bar.onlostpointercapture = null;
    bar.classList.remove("held"); document.body.classList.remove("resizing");
    if (wanted < 14 && !draft) keepPlace(() => { setNotesWidth(before); fold(true); });
  };
};
$("divider").ondblclick = () => keepPlace(() => setNotesWidth(USUAL));
$("divider").onkeydown = e => {
  const by = { ArrowLeft: 2, ArrowRight: -2 }[e.key];
  if (by) { e.preventDefault(); keepPlace(() => setNotesWidth(notesWidth + by)); }
};
// Lines wrap differently when the column comes or goes. Keep the one being read where it is.
function keepPlace(change, at) {
  const top = $("player").getBoundingClientRect().bottom, seen = r => r.line && r.node.getBoundingClientRect();
  const row = rows.find(r => r.line && r.at === at) || rows.find(r => seen(r) && seen(r).top >= top);
  const before = row?.node.getBoundingClientRect().top;
  change();
  const moved = row && before < innerHeight ? row.node.getBoundingClientRect().top - before : 0;
  if (moved) { autoScroll = performance.now() + 500; scrollBy({ top: moved, behavior: "instant" }); }
}
// Brings a note's card into view and lights it for a moment; toLine also goes to the lyric it is about.
function showNote(id, toLine = true) {
  if (!cards.some(c => c.id === id)) { shownPen = "all"; render(); }
  const card = cards.find(c => c.id === id), box = $("cards");
  if (!card) return;
  if (folded) keepPlace(() => fold(false));
  userScrolled = performance.now() + 10000;
  const line = toLine && rows.find(r => r.line && r.at === card.covered[0]);
  if (line) line.node.scrollIntoView({ block: "center" });
  if (box.scrollHeight > box.clientHeight) box.scrollTop = card.node.offsetTop - box.offsetTop - 24;
  else if (!toLine) card.node.scrollIntoView({ block: "nearest" });
  card.node.classList.remove("found"); void card.node.offsetWidth; card.node.classList.add("found");
}
const lineNumber = i => lyrics.lines.slice(0, i + 1).filter(l => l.text).length;

function render() {
  const lines = lyrics?.lines || [], items = [], byLine = new Map();
  findLonely(lines);
  const shown = notes.filter(n => n.kind !== "section" && (shownPen === "all" || n.pen === shownPen));
  for (const n of shown.filter(n => n.kind === "lyric")) {
    noteLines(n, lines).forEach((i, k) => byLine.set(i, [...(byLine.get(i) || []), { id: n.id, pen: n.pen, first: !k }]));
  }
  drawMarked();
  drawCards(shown, n => findLine(n, lines));
  const names = voicesByLine(lines);
  drawFold();
  lines.forEach((line, i) => {
    if (!line.text) return items.push({ ms: line.ms, end: line.ms, order: 2, node: el("li", "gap"), line: true });
    const own = byLine.get(i) || [], begin = own.filter(n => n.first), li = el("li", "row lyric" + (own.length ? " noted" : ""));
    const b = el("div", "line");
    const penned = el("span", own.length ? "penned " + own.at(-1).pen : "");
    penned.append(...paintLine(line.text, i, lines));
    b.append(penned);
    b.dataset.line = i;
    if (names.has(i)) b.dataset.voice = names.get(i); // drawn by the stylesheet, so it is never part of the lyric
    b.tabIndex = 0;
    b.setAttribute("role", "button");
    b.title = "Click to write a note, or select words to mark them";
    const write = () => taking && line.ms != null ? finishAt(line.ms) : compose({ kind: "lyric", start_ms: line.ms, line_index: i, line_text: line.text });
    // Wait a moment: a second click means "select this word", not "write a note".
    b.onclick = e => { clearTimeout(clicked); if (e.detail < 2) clicked = setTimeout(() => { if (getSelection().isCollapsed) write(); }, 260); };
    b.onkeydown = e => {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); e.stopPropagation(); write(); }
      if (e.key === "m" && !e.metaKey && !e.ctrlKey) { e.preventDefault(); getSelection().selectAllChildren(b); offerToolbar(true); }
    };
    li.classList.toggle("picked", draft?.kind === "lyric" && noteLines(draft, lines).includes(i));
    li.append(timeButton(line.ms), b);
    const tags = deviceTags(i);
    if (tags.length) { const box = el("div", "tags"); box.append(...tags); li.append(box); }
    if (begin.length) {
      const c = el("button", "count", begin.length === 1 ? "1 note" : begin.length + " notes");
      c.title = "Show this note";
      c.onclick = () => showNote(begin[0].id, false);
      li.append(c);
    }
    items.push({ ms: line.ms, order: 2, node: li, line: true, at: i });
  });
  for (const n of notes.filter(n => n.kind === "section")) {
    const li = el("li", "row head-row"), title = el("h2");
    title.append(noteButton(n));
    li.append(timeButton(n.start_ms), title);
    items.push({ ms: n.start_ms, end: n.end_ms, order: 0, node: li });
  }
  // Untimed lyrics keep their own order after everything that has a time.
  items.forEach((it, i) => it.i = i);
  items.sort((a, b) => (a.ms ?? Infinity) - (b.ms ?? Infinity) || a.order - b.order || a.i - b.i || 0);
  if (lyrics && !lyrics.timed) items.sort((a, b) => !!a.line - !!b.line);
  rows = items;
  $("paper").hidden = !items.length;
  $("how").hidden = !lines.some(l => l.text) || notes.length + marks.length > 0; // only until it has been done once
  $("sheet").replaceChildren(...items.map(it => it.node));
  trace(traced); pointed = null; light([]);

  $("sections").replaceChildren(...notes.filter(n => n.kind === "section").map(n => {
    const b = el("button", "", n.body);
    b.style.left = place(n.start_ms); b.style.width = width(n.end_ms - n.start_ms);
    b.title = `${n.body}, ${clock(n.start_ms)}–${clock(n.end_ms)}`;
    b.dataset.from = n.start_ms; b.dataset.to = n.end_ms;
    b.onclick = () => jump(n.start_ms);
    return b;
  }));
  $("marks").replaceChildren(...notes.filter(n => n.kind !== "section" && n.start_ms != null).map(n => {
    const m = el("div", "mark");
    m.style.left = place(n.start_ms);
    if (n.end_ms != null) m.style.width = width(n.end_ms - n.start_ms);
    m.title = `${clock(n.start_ms)} ${n.body}`;
    return m;
  }));
}

let current = null, clicked;
let catchUp = true, arriving = true; // catchUp: the line being heard still has to be brought into view.
// arriving: the page was just opened, so go straight there, even if the song is paused.
function arrive() { catchUp = arriving = true; }
document.addEventListener("visibilitychange", () => { if (!document.hidden && !userScrolledAway()) arrive(); });
const userScrolledAway = () => performance.now() <= userScrolled;
history.scrollRestoration = "manual";
function frame() {
  const at = position();
  $("head").hidden = at == null;
  if (at != null) {
    shownAt = at;
    $("head").style.left = place(at);
    if ($("clock").textContent !== clock(at)) {
      $("clock").textContent = clock(at);
      $("timeline").setAttribute("aria-valuenow", Math.round(at));
      $("timeline").setAttribute("aria-valuetext", clock(at));
    }
  }
  let line = null;
  for (const r of rows) {
    if (r.line) { if (at != null && r.ms != null && r.ms <= at) line = r; }
    else r.node.classList.toggle("on", at != null && r.ms != null && r.ms <= at && at < r.end);
  }
  if (line !== current) {
    if (line?.at != null) heard = line.at;
    drawScheme(line?.at);
    current?.node.classList.remove("on");
    line?.node.classList.add("on");
    current = line;
    catchUp = true;
  }
  if (catchUp && line && !document.hidden && !draft && !busyReading() && !userScrolledAway() && (arriving || now.state === "playing")) {
    const calm = arriving || matchMedia("(prefers-reduced-motion: reduce)").matches;
    autoScroll = performance.now() + 1500;
    line.node.scrollIntoView({ block: "center", behavior: calm ? "auto" : "smooth" });
    catchUp = arriving = false;
  }
  if (taking) showTaking(at);
  let lit = null;
  for (const c of cards) {
    const on = c.ms != null ? at != null && c.ms <= at && at < c.end : c.covered.includes(current?.at);
    if (on && !c.node.classList.contains("on")) lit ??= c.node;
    c.node.classList.toggle("on", on);
  }
  // Bring the card being heard into view inside its own column.
  const box = $("cards");
  if (lit && !draft && box.scrollHeight > box.clientHeight && now.state === "playing" && performance.now() > userScrolled)
    box.scrollTop = lit.offsetTop - box.offsetTop - 24;
  for (const b of $("sections").children)
    b.classList.toggle("on", at != null && +b.dataset.from <= at && at < +b.dataset.to);
}
setInterval(frame, 100);
// Leave the page alone for a while after any scrolling that isn't ours: wheel, touch, keys or the scrollbar.
function scrolledByHand() { userScrolled = Math.max(userScrolled, performance.now() + 6000); if (now.state !== "playing") arriving = false; }
for (const kind of ["wheel", "touchmove"]) addEventListener(kind, scrolledByHand, { passive: true });
addEventListener("scroll", () => { if (performance.now() > autoScroll) scrolledByHand(); }, { passive: true });
addEventListener("keydown", e => {
  if (["Home", "End", "PageUp", "PageDown", "ArrowUp", "ArrowDown", "Tab"].includes(e.key) && !e.target.closest("textarea, select")) scrolledByHand();
});

// ---- marking lyrics ----
const busyReading = () => !$("toolbar").hidden ||
  document.activeElement?.matches("#song-note, #settings :is(select, input:not([type=checkbox]))");
let picked = null; // the selected stretches of lyrics
let lastInk = null; // the highlighter last used, which the cursor draws with
const penColor = () => myColors().includes(lastInk) ? lastInk : myColors()[0];

function readSelection() {
  const s = getSelection();
  if (!s.rangeCount || s.isCollapsed) return null;
  const range = s.getRangeAt(0), out = [];
  for (const node of $("sheet").querySelectorAll(".line")) {
    if (!range.intersectsNode(node)) continue;
    const text = node.textContent, part = document.createRange();
    part.selectNodeContents(node);
    const offset = (container, at) => { const r = part.cloneRange(); r.setEnd(container, at); return r.toString().length; };
    let start = node.contains(range.startContainer) ? offset(range.startContainer, range.startOffset) : 0;
    let end = node.contains(range.endContainer) ? offset(range.endContainer, range.endOffset) : text.length;
    while (start < end && /\s/.test(text[start])) start++;
    while (end > start && /\s/.test(text[end - 1])) end--;
    if (start < end) out.push({ line_index: +node.dataset.line, line_text: text, start, end });
  }
  return out.length ? { ranges: out, box: range.getBoundingClientRect() } : null;
}

function hideToolbar(keepInk) { $("toolbar").hidden = true; picked = null; if (!keepInk) dryUp(); }

function offerToolbar(focus) {
  const found = readSelection();
  if (!found || draft) return hideToolbar();
  picked = { uri: song.uri, ranges: found.ranges };
  const group = (name, style, colors, cls) => {
    const row = el("div");
    row.append(el("span", "kind", name));
    for (const c of colors) {
      const b = el("button", "swatch " + cls(c), style === "rhyme" ? "a" : "");
      const called = style === "rhyme" ? `${name} color ${c}` : `${name} in ${COLOR_NAMES[c].toLowerCase()}`;
      b.setAttribute("aria-label", called + (style !== "rhyme" && labels[c] ? `, ${labels[c]}` : ""));
      b.title = style !== "rhyme" && labels[c] || called;
      if (style !== "highlight") b.style.setProperty("--c", `var(--${style === "rhyme" ? "rh" : "ul"}${c})`);
      b.onclick = () => paint(style, c);
      if (style === "highlight") b.onpointerenter = b.onfocus = () => dipPen(c); // see it before choosing it
      row.append(b);
    }
    const add = (text, color) => { const b = el("button", "", text); b.onclick = () => paint(style, color); row.append(b); };
    if (style === "rhyme") { add("Not a rhyme", 0); add("Reset", null); } else add("Clear", null);
    return row;
  };
  const mine = myColors(), last = el("div"), pair = el("button", "", "Pair with a scene");
  pair.onclick = () => { const m = momentFrom(picked.ranges); hideToolbar(); getSelection().removeAllRanges(); pairWithScene(m); };
  last.append(pair);
  $("toolbar").replaceChildren(group("Highlight", "highlight", mine, c => "hl" + c), group("Underline", "underline", mine, () => "ulsw"),
    ...(rhymes ? [group("Rhyme", "rhyme", [1, 2, 3, 4, 5, 6, 7, 8], () => "rhsw")] : []), voiceRow(), last);
  $("toolbar").hidden = false;
  const bar = $("toolbar").getBoundingClientRect(), above = found.box.top - bar.height - 8;
  const top = above > $("player").getBoundingClientRect().bottom ? above : Math.min(found.box.bottom + 8, innerHeight - bar.height - 8);
  $("toolbar").style.top = top + scrollY + "px";
  $("toolbar").style.left = Math.max(8, Math.min(found.box.left, document.documentElement.clientWidth - bar.width - 8)) + "px";
  if (focus) $("toolbar").querySelector("button").focus();
}

// ---- who is performing: named once, where the voice changes ----
function voicesByLine(lines) {
  const at = voices.map(v => [findLine(v, lines), v.name]).filter(([i]) => i >= 0).sort((a, b) => a[0] - b[0]);
  return new Map(at.filter(([, name], k) => name !== at[k - 1]?.[1]));
}
// Names worth offering: the ones already used here, the song's artist, and guests credited in its title.
function knownVoices() {
  const guests = /[([\s](?:feat|ft|featuring|with)\b\.?\s+([^)\]]+)/i.exec(song.name)?.[1] || "";
  return [...new Set([...voices.map(v => v.name), song.artist, ...guests.split(/\s*(?:,(?!\s*the\b)|&|\band\b)\s*/i)].map(n => (n || "").trim()).filter(Boolean))].slice(0, 6);
}
async function nameVoice(name) {
  const { uri, ranges: [{ line_index, line_text }] } = picked;
  hideToolbar();
  getSelection().removeAllRanges();
  try {
    const got = await api("/api/voice", "PUT", { uri, line_index, line_text, name });
    if (song.uri === uri) { voices = got.voices; render(); }
  } catch (e) { alert(e.message); }
}
function voiceRow() {
  const row = el("div"), here = voices.find(v => v.line_index === picked.ranges[0].line_index);
  const add = (text, run) => { const b = el("button", "", text); b.onclick = run; row.append(b); return b; };
  row.append(el("span", "kind", "Performer"));
  for (const name of knownVoices()) {
    const b = add(name, () => nameVoice(name));
    b.title = `${name} performs from this line on`;
    b.setAttribute("aria-pressed", here?.name === name);
  }
  add("Someone else…", () => { const name = prompt("Who performs from this line on?"); if (name?.trim()) nameVoice(name); });
  if (here) add("Clear", () => nameVoice(""));
  return row;
}
async function paint(style, color) {
  const { uri } = picked, inking = style === "highlight" && color != null;
  const ranges = picked.ranges.map(r => inking ? { ...r, hand: wetHand(r.line_index) || plainHand(Math.floor(Math.random() * 1e9)) } : r);
  if (inking) { lastInk = color; dipPen(color); }
  const wet = wetNow();
  hideToolbar(inking); // wet ink stays until the saved stroke is there to replace it
  getSelection().removeAllRanges();
  try {
    const [got] = await Promise.all([api("/api/marks", "POST", { uri, style, color, ranges }), ...(inking ? ranges.map(r => makePicture(color, r.hand)) : [])]);
    if (song.uri === uri) { marks = got.marks; render(); if (style === "rhyme") loadRhymes(); }
  } catch (e) { alert(e.message); }
  if (inking && wetNow() === wet) dryUp(); // unless the next stroke has begun
}
// A finished stroke stays as it was drawn: pressing or pulling on it does nothing to it. On a saved one, a pull only selects the words.
$("sheet").addEventListener("mousedown", e => { if (e.button === 0 && !e.shiftKey && onWetInk(e.clientX, e.clientY)) e.preventDefault(); });
$("sheet").addEventListener("dragstart", e => e.preventDefault());
$("sheet").addEventListener("pointerdown", e => {
  if (e.button !== 0 || e.pointerType === "touch" || !lyrics?.lines?.length || draft || onWetInk(e.clientX, e.clientY)) return;
  if (e.target.closest?.(".stroke")) dryUp(); else pressPen(e, penColor());
});
document.addEventListener("pointermove", movePen);
document.addEventListener("pointercancel", () => { if (!picked) dryUp(); });
document.addEventListener("pointerup", liftPen);
addEventListener("scroll", drawWet, { passive: true });
addEventListener("resize", drawWet);
document.addEventListener("pointerup", e => { if (!$("toolbar").contains(e.target)) setTimeout(offerToolbar); });
document.addEventListener("keyup", e => { if (e.shiftKey || e.key === "Shift") offerToolbar(); });

function momentFrom(ranges) {
  const lines = lyrics.lines, first = lines[ranges[0].line_index], last = ranges.at(-1).line_index;
  const start_ms = first.ms, next = lines.slice(last + 1).find(l => l.ms != null && l.ms > start_ms);
  return { start_ms, end_ms: start_ms == null ? null : next ? next.ms : song.duration_ms > start_ms ? song.duration_ms : null,
    line_text: ranges.map(r => r.line_text.slice(r.start, r.end)).join("\n") };
}
function pairWithScene(moment) {
  if ($("collections-panel").hidden) openPanel("open-collections", false);
  collections.add({ uri: song.uri, name: song.name, artist: song.artist, ...moment });
}

const COLOR_NAMES = [, "Yellow", "Purple", "Blue", "Pink", "Orange"];
const COLOR_IDEAS = [, "Favorite line", "Double meaning", "Wordplay", "Storytelling", "Look up later"];
const myColors = () => [1, 2, 3, 4, 5].filter(c => c in labels);
async function setColor(c, label) {
  try { await api("/api/color-label", "PUT", { color: c, label }); } catch (e) { return alert(e.message); }
  if (label == null) delete labels[c]; else labels[c] = label.trim();
  render();
  return true;
}
// The user's own list: rename any color, take it off, or add one until all five are in use.
function drawKey(focus) {
  const mine = myColors(), next = [1, 2, 3, 4, 5].find(c => !(c in labels)), add = el("button", "", "Add a color");
  $("key").replaceChildren(...mine.map(c => {
    const row = el("div"), input = el("input"), remove = el("button", "act", "Remove");
    input.value = labels[c];
    input.placeholder = `e.g. ${COLOR_IDEAS[c]}`;
    input.maxLength = 60;
    input.setAttribute("aria-label", `What ${COLOR_NAMES[c].toLowerCase()} means`);
    input.onchange = () => setColor(c, input.value);
    remove.hidden = mine.length < 2;
    remove.title = "Takes it off this list. Lyrics already marked keep their color.";
    remove.setAttribute("aria-label", "Remove " + COLOR_NAMES[c].toLowerCase());
    remove.onclick = async () => { if (await setColor(c, null)) { drawKey(); $("key").querySelector("input").focus(); } };
    row.append(el("span", "swatch hl" + c), input, remove);
    if (focus === c) requestAnimationFrame(() => input.focus());
    return row;
  }), ...(next ? [add] : []));
  add.onclick = async () => { if (await setColor(next, "")) drawKey(next); };
}
// Everything that needs explaining lives in here, closed until it is wanted.
// ---- everything marked in this song, as a table ----
let shownColor = 0; // 0: every color
$("open-marked").onclick = () => {
  $("marked").hidden = !$("marked").hidden;
  $("open-marked").setAttribute("aria-expanded", !$("marked").hidden);
  drawMarked();
};
function drawMarked() {
  const lines = lyrics?.lines || [], place = m => (m.at < 0 ? Infinity : m.at);
  const all = marks.filter(m => m.style !== "rhyme").map(m => ({ ...m, at: findLine(m, lines) })).sort((a, b) => place(a) - place(b) || a.start - b.start);
  $("open-marked").textContent = `Highlights (${all.length})`;
  if ($("marked").hidden) return;
  const used = [...new Set(all.map(m => m.color))].sort();
  if (!used.includes(shownColor)) shownColor = 0;
  const means = c => labels[c] || COLOR_NAMES[c], pick = el("div", "pens"), table = el("table"), head = el("tr"), body = el("tbody");
  if (!all.length) return $("marked").replaceChildren(el("p", "hint", "Nothing highlighted yet. Select words in the lyrics, then pick a color."));
  for (const c of [0, ...used]) {
    const b = el("button", "pen", c ? means(c) : "All colors");
    b.setAttribute("aria-pressed", shownColor === c);
    b.onclick = () => { shownColor = c; drawMarked(); $("marked").querySelector(".pen[aria-pressed=true]").focus(); };
    pick.append(b);
  }
  for (const name of ["Meaning", "Words", "Time", ""]) { const th = el("th", "", name); th.scope = "col"; if (!name) th.append(el("span", "sr", "Remove")); head.append(th); }
  for (const m of all.filter(m => !shownColor || m.color === shownColor)) {
    const row = el("tr"), cells = [0, 1, 2, 3].map(() => el("td")), words = m.line_text.slice(m.start, m.end), under = m.style === "underline";
    const chip = el("span", "swatch " + (under ? "ulsw" : "hl" + m.color));
    if (under) chip.style.setProperty("--c", `var(--ul${m.color})`);
    cells[0].append(chip, means(m.color) + (under ? " (underline)" : ""));
    const go = textLink(words, () => {
      userScrolled = performance.now() + 6000;
      $("sheet").querySelector(`[data-line="${m.at}"]`)?.scrollIntoView({ block: "center" });
    });
    go.title = m.at < 0 ? "This line is no longer in the lyrics" : "Show this line";
    go.disabled = m.at < 0;
    cells[1].append(go);
    if (m.at >= 0) cells[2].append(lines[m.at].ms == null ? `line ${lineNumber(m.at)}` : timeButton(lines[m.at].ms));
    cells[3].append(smallButton("Remove", () => unmark(m), `Remove the mark on “${words}”`));
    row.append(...cells);
    body.append(row);
  }
  const top = el("thead"), scroll = el("div", "marked-rows");
  top.append(head); table.append(top, body); scroll.append(table);
  $("marked").replaceChildren(...(used.length > 1 ? [pick] : []), scroll);
}
async function unmark({ line_index, line_text, start, end, style }) {
  const { uri } = song, at = [...$("marked").querySelectorAll(".act")].indexOf(document.activeElement);
  try {
    const got = await api("/api/marks", "POST", { uri, style, color: null, ranges: [{ line_index, line_text, start, end }] });
    if (song.uri !== uri) return;
    marks = got.marks; render();
    const left = $("marked").querySelectorAll(".act");
    (left[Math.min(Math.max(at, 0), left.length - 1)] || $("open-marked")).focus();
  } catch (e) { alert(e.message); }
}

$("open-settings").onclick = () => {
  $("settings").hidden = !$("settings").hidden;
  $("open-settings").setAttribute("aria-expanded", !$("settings").hidden);
};

// ---- the note about the whole song ----
let songNoteTimer, songNoteSaved = "", songNoteFor = null;
function fillSongNote(text) {
  saveSongNote(); // anything still unsaved belongs to the previous song
  songNoteFor = song.uri; songNoteSaved = text;
  $("song-note").value = text;
  $("song-note-state").textContent = "";
}
async function saveSongNote() {
  clearTimeout(songNoteTimer);
  const uri = songNoteFor, body = $("song-note").value;
  if (!uri || body === songNoteSaved) return;
  songNoteSaved = body;
  try {
    await api("/api/song-note", "PUT", { uri, body });
    if (songNoteFor === uri) $("song-note-state").textContent = "Saved";
  } catch (e) {
    if (songNoteFor === uri) { songNoteSaved = null; $("song-note-state").textContent = "Not saved. " + e.message; }
    else alert("Your song note wasn't saved. " + e.message + "\n\n" + body);
  }
}
$("song-note").oninput = () => { $("song-note-state").textContent = ""; clearTimeout(songNoteTimer); songNoteTimer = setTimeout(saveSongNote, 700); };
$("song-note").onblur = saveSongNote;

// ---- rhymes: on until switched off ----
let showRhymes = localStorage.getItem("rhymes") !== "off";
$("rhymes-on").checked = showRhymes;
$("rhymes-on").onchange = () => {
  showRhymes = $("rhymes-on").checked;
  localStorage.setItem("rhymes", showRhymes ? "on" : "off");
  if (showRhymes) loadRhymes(); else { rhymes = traced = null; rhymeProblem = ""; render(); drawRhymeTools(); }
};
let showMaybe = localStorage.getItem("maybe") !== "off";
$("maybe-on").checked = showMaybe;
$("maybe-on").onchange = () => {
  showMaybe = $("maybe-on").checked;
  localStorage.setItem("maybe", showMaybe ? "on" : "off");
  render();
};
// Pointing at a rhyme lights up everything it rhymes with.
function trace(group) {
  traced = group;
  const same = group == null ? [] : [...$("sheet").querySelectorAll(`.rh[data-group="${group}"]`)];
  $("sheet").classList.toggle("tracing", same.length > 0);
  for (const s of $("sheet").querySelectorAll(".rh")) s.classList.toggle("same", same.includes(s));
}
$("sheet").addEventListener("pointerover", e => {
  const group = e.buttons || picked || !getSelection().isCollapsed ? null : e.target.closest(".rh")?.dataset.group ?? null; // not while words are being selected
  if (group !== traced) trace(group);
});
$("sheet").addEventListener("pointerleave", () => trace(null));
$("sheet").addEventListener("pointerdown", () => trace(null));

// ---- repetition, similes and ad-libs, found in devices.py: on until switched off ----
let showDevices = localStorage.getItem("devices") !== "off";
const hiddenKinds = new Set((localStorage.getItem("devices-hidden") || "").split(" ").filter(Boolean));
$("devices-on").checked = showDevices;
$("devices-on").onchange = () => {
  showDevices = $("devices-on").checked;
  localStorage.setItem("devices", showDevices ? "on" : "off");
  if (!showDevices) { devices = null; render(); }
  drawDevices(); loadDevices();
};
async function loadDevices() {
  if (!showDevices || !lyrics || !song) return;
  const uri = song.uri;
  let got = null, problem = "";
  try { got = await api("/api/devices?uri=" + encodeURIComponent(uri)); } catch (e) { problem = e.message; }
  if (song.uri !== uri || !showDevices) return;
  devices = got;
  render(); drawDevices(problem);
}
const devicesOn = i => devices ? devices.spans.filter(d => d.line === i && !hiddenKinds.has(d.kind)) : [];
// The key: every kind found in this song, how it is drawn, and a switch for it.
function drawDevices(problem = "") {
  $("devices").hidden = !showDevices;
  $("devices-off").hidden = showDevices;
  if (!devices) return $("devices").replaceChildren(el("p", "hint", problem || lyricsProblem || "Looking…"));
  const rows = Object.entries(devices.kinds).flatMap(([kind, [sign, name, what]]) => {
    const n = new Set(devices.spans.filter(d => d.kind === kind).map(d => d.group)).size;
    if (!n) return [];
    const label = el("label"), box = el("input"), sample = el("span", "dv dv-" + kind, capital(name));
    box.type = "checkbox"; box.checked = !hiddenKinds.has(kind);
    box.onchange = () => {
      hiddenKinds[box.checked ? "delete" : "add"](kind);
      localStorage.setItem("devices-hidden", [...hiddenKinds].join(" "));
      render();
    };
    label.append(box, el("span", "sign", sign), sample, el("span", "hint", `${capital(what)} (${n})`));
    return [label];
  });
  $("devices").replaceChildren(...rows.length ? [...rows, el("p", "hint", "R for a refrain line and a sound between slashes, like /p/, are standard signs. The others are this app’s shorthand: R1 and R2 are different repeated lines, a is the repeated words, … is the rest of the line. Puns, punchlines and double meanings depend on meaning, so mark those in your own notes.")] : [el("p", "hint", "None found in this song.")]);
}
// Only the sign is shown, once, where a pattern starts (every time for a repeated line). Pointing at it, or at the words, explains it.
function deviceTags(i) {
  const seen = new Set();
  return devicesOn(i).flatMap(d => {
    if (d.kind === "adlib" || seen.has(d.group) || d.kind !== "refrain" && devices.spans.find(o => o.group === d.group).line !== i) return [];
    seen.add(d.group);
    const t = el("button", "tag sign", d.sign);
    t.setAttribute("aria-label", explain(d).join(": "));
    t.onpointerenter = t.onfocus = t.onclick = () => light([d], t);
    t.onpointerleave = t.onblur = () => light([]);
    return [t];
  });
}
function explain(d) {
  const all = devices.spans.filter(o => o.group === d.group), [, name, what] = devices.kinds[d.kind];
  const extra = d.kind === "refrain" ? `, ${all.indexOf(d) + 1} of ${all.length}` : ["simile", "alliteration", "adlib"].includes(d.kind) ? "" : ` ×${d.count}`;
  return [capital(name) + extra, capital(what)];
}
// Lights up everything in these patterns and explains them beside `near`.
function light(found, near) {
  const groups = found.map(d => String(d.group)), tip = $("tip");
  for (const s of $("sheet").querySelectorAll(".dv")) s.classList.toggle("lit", s.dataset.devices.split(" ").some(g => groups.includes(g)));
  tip.hidden = !found.length;
  explained = found.length ? { found, near } : null;
  if (!found.length) return;
  tip.replaceChildren(...found.map(d => {
    const [name, what] = explain(d), p = el("p");
    p.append(el("span", "sign", d.sign), el("strong", "", name), el("span", "", what));
    return p;
  }));
  // Above or below the whole line, so it never covers the words it is explaining.
  const at = near.getClientRects()[0], row = near.closest(".row").getBoundingClientRect(), box = tip.getBoundingClientRect(), above = row.top - box.height - 4;
  tip.style.setProperty("left", Math.max(8, Math.min(at.left, document.documentElement.clientWidth - box.width - 8)) + "px");
  tip.style.setProperty("top", (above > $("player").getBoundingClientRect().bottom ? above : row.bottom + 4) + "px");
}
let pointed = null, explained = null;
$("sheet").addEventListener("pointerover", e => {
  if (e.target.closest(".tag")) return void (pointed = null);
  const word = e.buttons || picked || !getSelection().isCollapsed ? null : e.target.closest(".dv");
  if (word === pointed) return;
  pointed = word;
  const line = +word?.closest(".line").dataset.line, ids = word?.dataset.devices.split(" ") || [];
  light(word ? devicesOn(line).filter((d, k, all) => ids.includes(String(d.group)) && all.findIndex(o => o.group === d.group) === k) : [], word);
});
for (const what of ["pointerleave", "pointerdown"]) $("sheet").addEventListener(what, e => { if (!e.target.closest?.(".tag")) { pointed = null; light([]); } });
addEventListener("scroll", () => {
  if ($("tip").hidden) return;
  if (explained.near === document.activeElement) return light(explained.found, explained.near); // reached with the keyboard: keep it, and keep up
  pointed = null; light([]);
}, { passive: true });

// The rhymes around the line being heard, one cell a line: A, B, C in order of appearance, x for an ending that rhymes with nothing near.
function drawScheme(at) {
  const passages = lyrics?.timed && rhymes?.scheme || [], from = at ?? heard;
  $("scheme").hidden = !passages.length;
  if (!passages.length) return;
  const passage = passages.findLast(p => p[0].line <= from) || passages[0], k = passage.findIndex(p => p.line === at), here = passage[k];
  if (passage !== drawn) drawPassage(passage);
  [...$("letters").children].forEach((b, i) => {
    b.className = "letter" + (i === k ? " on" : passage[i].line > from ? " ahead" : "");
    if (i === k) b.setAttribute("aria-current", "true"); else b.removeAttribute("aria-current");
  });
  const on = $("letters").children[Math.max(k, 0)]; // a busy passage is wider than the strip: keep this line in the middle
  $("letters").scrollLeft = on.offsetLeft - $("letters").offsetLeft - ($("letters").clientWidth - on.offsetWidth) / 2;
  const row = here?.row.map(r => r.letter).join("");
  $("scheme-says").textContent = !here ? "Each box is one line. The same letter means the same rhyme." : here.group == null
    ? row === "x" ? "x: no rhyme found for this line." : row.endsWith("x") ? "x: this line’s ending rhymes with nothing." : "The ending rhymes, but not with another ending near this line."
    : `${schemeName(passage.map(p => p.letter), k)}: ` + [here, ...passage.filter(p => p.letter === here.letter && p !== here)].map(p => p.word)
      .filter((w, i, all) => w && all.findIndex(x => x.toLowerCase() === w.toLowerCase()) === i).slice(0, 4).map(w => `“${w}”`).join(", ");
}
let drawn = null; // the passage in the strip: its boxes stay put while the lines go by, so the keyboard keeps its place
function drawPassage(passage) {
  const typing = $("letters").contains(document.activeElement);
  drawn = passage;
  $("letters").replaceChildren(...passage.map(p => {
    const b = el("button", "letter"), text = lyrics.lines[p.line].text;
    b.append(...p.row.map(r => {
      const s = el("span", r.group == null ? "" : "rh rh" + (typeof r.group === "number" ? r.group % 8 + 1 : r.group.slice(3)), r.letter);
      s.onpointerenter = () => trace(r.group);
      return s;
    }));
    b.title = text;
    b.setAttribute("aria-label", `${b.textContent}, line ${lineNumber(p.line)}: ${text}`);
    b.onclick = () => jump(lyrics.lines[p.line].ms);
    b.onpointerleave = () => trace(null);
    return b;
  }));
  if (typing) $("letters").firstChild.focus({ preventScroll: true });
}
function schemeName(letters, k) {
  const a = letters[k], enclosed = (i, j) => letters[i] && letters[i] !== "x" && letters[i] === letters[j];
  let from = k, to = k;
  while (letters[from - 1] === a) from--;
  while (letters[to + 1] === a) to++;
  if (to - from > 1) return "Monorhyme run";
  if (to - from === 1) return enclosed(from - 1, to + 1) ? "Enclosed rhyme" : "Couplet";
  const weave = [-1, 1].filter(n => letters[k + 2 * n] === a); // the lines in between must rhyme with each other too: ABAB
  if (weave.some(n => enclosed(k + n, k + n - 2) || enclosed(k + n, k + n + 2))) return "Alternate rhyme";
  if (weave.length) return "Every other line";
  if (letters[k + 3] === a && enclosed(k + 1, k + 2) || letters[k - 3] === a && enclosed(k - 2, k - 1)) return "Enclosed rhyme";
  return "End rhyme";
}

$("open-stats").onclick = () => {
  $("stats").hidden = !$("stats").hidden;
  $("open-stats").setAttribute("aria-expanded", !$("stats").hidden);
  if (!$("stats").hidden) { showStats(); loadRhymes(); }
};
function showStats(problem = "") {
  if ($("stats").hidden) return;
  if (stats === undefined || !lyrics) $("stats").replaceChildren(el("p", "hint", problem || lyricsProblem || "Counting…"));
  else drawStats($("stats"), stats, lyrics.lines, jump);
}
async function loadRhymes() {
  if (!(showRhymes || !$("stats").hidden) || !lyrics || !song) { showStats(); return drawRhymeTools(); }
  const uri = song.uri;
  let got = null, problem = "";
  try { got = await api("/api/rhymes?uri=" + encodeURIComponent(uri)); } catch (e) { problem = e.message; }
  if (song.uri !== uri) return;
  if (got) stats = got.stats;
  showStats(problem);
  if (!showRhymes) return;
  rhymes = got; rhymeProblem = problem;
  render(); drawRhymeTools();
  suggestAccent(uri);
}
// Where the artist was born is a hint, never applied by itself. Looking it up can take a while, so the page asks now and then.
let hinted = null, hintTimer = 0;
function dropHint() { clearTimeout(hintTimer); hintTimer = 0; showHint(false); }
// The suggestion waits in the settings, so their button says there is one.
function showHint(on, useful = false) { $("accent-hint").hidden = !on; $("open-settings").textContent = on && useful ? "Settings (1 suggestion)" : "Settings"; }
async function suggestAccent(uri, tries = 12) {
  if (!rhymes || tries === 12 && hinted === uri) return;
  dropHint();
  hinted = uri;
  const mine = hintTimer = setTimeout(() => {}, 0); // choosing an accent or changing song clears this
  let hint = {};
  try { hint = await api("/api/accent-hint?uri=" + encodeURIComponent(uri)); } catch { return; }
  if (hintTimer !== mine || song?.uri !== uri || !showRhymes) return;
  if (hint.looking && tries > 1) return void (hintTimer = setTimeout(() => suggestAccent(uri, tries - 1), 3000));
  if (!hint.accent) return;
  const name = hint.name.replace(/ \(.*/, ""), pick = async accent => {
    try { await api("/api/accent", "PUT", { uri, scope: "artist", accent }); } catch (e) { return alert(e.message); }
    dropHint();
    if (song.uri === uri) loadRhymes();
  };
  const said = el("p", "", `${hint.artist} ${hint.place}, says MusicBrainz. ` + (hint.more > 0
    ? `The ${name} accent finds ${hint.more} more end rhyme${hint.more === 1 ? "" : "s"} in this song.`
    : `The ${name} accent finds no more end rhymes in this song, so there is no need to switch.`));
  $("accent-hint").replaceChildren(said);
  if (hint.more > 0) {
    const yes = el("button", "", `Use ${name} for this artist`), no = el("button", "", "Keep General American");
    yes.onclick = () => pick(hint.accent); no.onclick = () => pick("standard");
    $("accent-hint").append(yes, no);
  }
  showHint(true, hint.more > 0);
}
function drawRhymeTools() {
  drawScheme(current?.at);
  $("rhyme-tools").hidden = !showRhymes;
  $("rhymes-off").hidden = showRhymes;
  $("rhyme-problem").textContent = showRhymes ? rhymeProblem : "";
  if (!rhymes) { $("rhyme-state").textContent = ""; return; }
  for (const [id, names, now] of [["accent", rhymes.accents, rhymes.accent], ["strictness", rhymes.levels, rhymes.strictness]]) {
    $(id).replaceChildren(...Object.entries(names).map(([value, name]) => { const o = el("option", "", name); o.value = value; return o; }));
    $(id).value = now;
  }
  const list = words => words.slice(0, 6).join(", ") + (words.length > 6 ? ` and ${words.length - 6} more` : "");
  $("rhyme-state").textContent = !lyrics.lines.length ? "There are no lyrics to check." : [
    "Words in the same color rhyme. Colors repeat further down the song.",
    rhymes.guessed.length && `Pronunciation guessed: ${list(rhymes.guessed)}.`,
    rhymes.unknown.length && `Not checked: ${list(rhymes.unknown)}.`,
    "Each block is one rhyme. Point at a colored word to see what it rhymes with."].filter(Boolean).join(" ");
  const who = { song: "this song", artist: "this artist", all: "every song" };
  $("corrections").replaceChildren(...rhymes.corrections.map(c => {
    const li = el("li"), b = el("button", "", "Remove");
    b.onclick = () => correct(c.scope, c.word, "");
    li.append(el("span", "", `${c.word} sounds like ${c.sounds_like}, for ${who[c.scope]}`), b);
    return li;
  }));
}
async function correct(scope, word, sounds_like) {
  try { await api("/api/correction", "PUT", { uri: song.uri, scope, word, sounds_like }); await loadRhymes(); return true; }
  catch (e) { $("rhyme-said").textContent = e.message; }
}
$("correction").onsubmit = async e => {
  e.preventDefault();
  if (!$("sounds").value.trim()) { $("rhyme-said").textContent = "Say what it sounds like."; return; }
  const word = $("word").value.trim().toLowerCase();
  if (await correct($("word-scope").value, $("word").value, $("sounds").value)) {
    if (!lyrics?.lines.some(l => l.text.toLowerCase().replace(/’/g, "'").includes(word.replace(/’/g, "'")))) $("rhyme-said").textContent = `Saved, but “${word}” isn’t in this song.`;
    $("word").value = $("sounds").value = ""; $("word").focus();
  }
};
$("accent").onchange = $("accent-scope").onchange = async () => {
  dropHint();
  let saved = "";
  try {
    const { used } = await api("/api/accent", "PUT", { uri: song.uri, scope: $("accent-scope").value, accent: $("accent").value });
    saved = `Accent saved for ${$("accent-scope").selectedOptions[0].text}.`;
    if (used !== $("accent").value) saved += ` ${song.artist || "This artist"} keeps the accent you chose for them: ${rhymes?.accents[used] || used}.`;
  }
  catch (e) { alert(e.message); }
  await loadRhymes();
  $("rhyme-said").textContent = saved;
};
$("strictness").onchange = async () => {
  try { await api("/api/strictness", "PUT", { strictness: $("strictness").value }); } catch (e) { alert(e.message); }
  await loadRhymes();
};

// The notes column starts right under the bar at the top, whatever the bar is showing.
new ResizeObserver(() => document.documentElement.style.setProperty("--bar", $("player").offsetHeight + "px")).observe($("player"));

// ---- writing notes ----
function parseClock(text) {
  text = text.trim();
  if (!text) return null;
  const m = text.match(/^(?:(\d+):)?(\d{1,2})(?:\.(\d))?$/);
  if (!m) throw new Error("Write times like 1:23.");
  return (+(m[1] || 0) * 60 + +m[2]) * 1000 + +(m[3] || 0) * 100;
}
const precise = ms => ms == null ? "" : clock(ms) + (Math.floor(ms / 100) % 10 ? "." + Math.floor(ms / 100) % 10 : "");
const pen = () => $("composer").elements.pen.value;
// The lyric quoted in the form wears the mark its line will get, so nobody has to guess what a kind of note looks like.
const PEN_LOOKS = { meaning: "shaded", rhyme: "marked with a wavy underline", sound: "boxed", question: "marked with a dashed underline" };
function showPen() {
  const lyric = draft?.kind === "lyric" && !$("is-section").checked;
  for (const words of $("about").children) words.className = lyric ? "penned " + pen() : "";
  $("pen-hint").textContent = lyric ? `In the lyrics it will be ${PEN_LOOKS[pen()]}, like the line above.` : "";
}
$("which-pen").onchange = showPen;
const movedTimes = () => draft?.id && draft.kind !== "lyric" && ($("from").value.trim() !== precise(draft.start_ms) || $("to").value.trim() !== precise(draft.end_ms));
const unsaved = () => draft && (movedTimes() || $("body").value.trim() !== (draft.body || "").trim() || (draft.id && draft.pen && pen() !== draft.pen));

function compose(next) {
  if (unsaved() && !confirm("Discard the note you are writing?")) return;
  if (!letGo()) return;
  hideToolbar();
  draft = { uri: song.uri, ...next };
  const lyric = draft.kind === "lyric";
  const covered = noteLines(draft, lyrics?.lines || []), several = covered.length > 1;
  $("scribble").textContent = lyric ? "Scribble on " + (covered.length ? lineNames(covered) : "a line")
    : draft.kind === "section" ? "Name this section" : "Scribble on the sound";
  if (lyric) {
    $("about").replaceChildren(el("span", "", draft.line_text));
    if (several) $("about").append(" to ", el("span", "", lyrics.lines[covered.at(-1)].text));
  } else $("about").textContent = draft.id
    ? clock(draft.start_ms) + (draft.end_ms != null ? "–" + clock(draft.end_ms) : "") : `In ${song.name}`;
  $("which-pen").elements[0].form.elements.pen.value = draft.pen || (lyric ? "meaning" : "sound");
  $("which-pen").hidden = draft.kind === "section";
  for (const r of rows) if (r.line) r.node.classList.toggle("picked", covered.includes(r.at));
  $("times").hidden = lyric && (!!draft.id || !several);
  $("is-section").parentElement.hidden = !!draft.id;
  $("from-to").hidden = lyric;
  $("from").value = precise(draft.start_ms);
  $("to").value = precise(draft.end_ms);
  $("is-section").checked = draft.kind === "section";
  showPen();
  $("body").value = draft.body || "";
  $("delete").hidden = !draft.id;
  $("problem").textContent = "";
  if (wide.matches) closePanels(); // they would cover the form
  keepPlace(() => { $("composer").hidden = false; drawFold(); }, covered[0]);
  $("body").focus({ preventScroll: true });
  clearOfForm(covered[0]);
  setTimeout(() => { if (draft) clearOfForm(covered[0]); }, 350); // a scroll that was still gliding can undo the first move
  status();
}
function clearOfForm(at) {
  const shown = rows.find(r => r.line && r.at === at)?.node.getBoundingClientRect();
  const top = $("player").getBoundingClientRect().bottom, floor = wide.matches ? innerHeight : $("composer").getBoundingClientRect().top;
  if (shown && (shown.bottom > floor || shown.top < top)) { autoScroll = performance.now() + 500; scrollBy({ top: shown.top - top - Math.max(8, (floor - top - shown.height) / 2), behavior: "instant" }); }
  // Under the song's name the form can reach past the window: move up until its buttons show, but keep the line in view.
  const under = wide.matches ? $("composer").getBoundingClientRect().bottom + 12 - innerHeight : 0;
  const room = (rows.find(r => r.line && r.at === at)?.node.getBoundingClientRect().top ?? Infinity) - top - 8;
  if (under > 0 && room > 0) { autoScroll = performance.now() + 500; scrollBy({ top: Math.min(under, room), behavior: "instant" }); }
}
// After a note is saved or dropped, the keyboard goes back to the line it was about.
function returnTo(line) { ($("sheet").querySelector(`[data-line="${line}"]`) || $("take")).focus({ preventScroll: true, focusVisible: false }); }
function closeComposer() {
  const line = draft?.line_index;
  draft = null;
  keepPlace(() => { $("composer").hidden = true; drawFold(); }, line);
  for (const r of rows) r.node.classList.remove("picked");
  $("range").hidden = true;
  status();
  returnTo(line);
}
async function reloadNotes(uri) {
  const got = await api("/api/song?uri=" + encodeURIComponent(uri));
  if (song?.uri === uri) { notes = got.notes; render(); }
}

let saving = false;
$("composer").onsubmit = async event => {
  event.preventDefault();
  if (saving) return;
  saving = true;
  try {
    const body = $("body").value, { uri, id, line_index } = draft;
    let saved = id;
    if (id) await api("/api/notes/" + id, "PUT", { body, pen: draft.pen ? pen() : null, ...(movedTimes() ? { start_ms: parseClock($("from").value), end_ms: parseClock($("to").value) } : {}) });
    else {
      const note = { ...draft, body, pen: pen() };
      if (note.kind === "lyric") {
        if (!$("times").hidden && $("is-section").checked) Object.assign(note, { kind: "section", line_index: null, line_text: null });
      } else {
        note.kind = $("is-section").checked ? "section" : "sound";
        note.start_ms = parseClock($("from").value);
        note.end_ms = parseClock($("to").value);
        if (note.start_ms == null) throw new Error("Add a start time.");
        if (note.kind === "section" && note.end_ms == null) throw new Error("A section needs an end time.");
      }
      saved = (await api("/api/notes", "POST", note)).id;
      if (note.kind === "section") saved = null;
    }
    closeComposer();
    await reloadNotes(uri);
    if (song?.uri === uri) { if (saved && !folded && notes.some(n => n.id === saved && n.kind !== "section")) showNote(saved, false); returnTo(line_index); }
  } catch (e) { $("problem").textContent = e.message; }
  saving = false;
};
$("cancel").onclick = () => { if (!unsaved() || confirm("Discard this note?")) closeComposer(); };
$("delete").onclick = async () => {
  if (!confirm("Tear off this note? This can't be undone.")) return;
  const { id, uri } = draft;
  try { await api("/api/notes/" + id, "DELETE"); closeComposer(); await reloadNotes(uri); }
  catch (e) { $("problem").textContent = e.message; }
};
$("pair").onclick = () => {
  let moment;
  try {
    moment = draft.kind === "lyric"
      ? momentFrom(noteLines(draft, lyrics?.lines || []).map(i => ({ line_index: i, line_text: lyrics.lines[i].text, start: 0, end: lyrics.lines[i].text.length })))
      : { start_ms: draft.id ? draft.start_ms : parseClock($("from").value), end_ms: draft.id ? draft.end_ms : parseClock($("to").value), line_text: "" };
  } catch (e) { $("problem").textContent = e.message; return; }
  if (unsaved() && !confirm("Leave this note without saving it?")) return;
  closeComposer();
  pairWithScene(moment);
};
const setNow = id => () => {
  if (position() == null || draft?.uri !== song.uri) $("problem").textContent = "Play this song to use the current time.";
  else $(id).value = precise(position());
};
$("from-now").onclick = setNow("from");
$("to-now").onclick = setNow("to");
$("body").onkeydown = e => { if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) $("composer").requestSubmit(); };

// ---- one button for notes: start, let the lines light up as they are heard, finish ----
$("is-section").onchange = () => { $("which-pen").hidden = $("is-section").checked; showPen(); };
function take() {
  if (taking) return finishTaking();
  const at = position();
  if (at == null || draft) return;
  const line = lyrics?.lines.filter(l => l.ms != null && l.ms <= at).at(-1); // a gap has no text
  taking = { uri: song.uri, from: line?.text ? line.ms : Math.floor(at), at };
  userScrolled = 0; catchUp = true;
  showTaking(at);
}
function finishAt(ms) { taking.at = ms; finishTaking(); }
// Anything that would lose the lines being gathered asks first.
function letGo() {
  if (taking && !confirm("Stop gathering this note? The highlighted lines will be let go.")) return false;
  stopTaking();
  return true;
}
const takenLines = () => linesBetween(Math.min(taking.from, taking.at), Math.max(taking.from, taking.at), lyrics?.lines || []);
function showTaking(at) {
  if (at != null) taking.at = at;
  const covered = takenLines(), bars = covered.length;
  for (const r of rows) if (r.line) r.node.classList.toggle("taken", covered.includes(r.at));
  const label = "Finish note" + (bars ? ` (${bars} ${bars === 1 ? "line" : "lines"})` : "");
  if ($("take").textContent !== label) $("take").textContent = label;
  $("take").classList.add("primary");
  $("untake").hidden = false;
  const [a, b] = [taking.from, taking.at].sort((x, y) => x - y);
  $("range").hidden = false;
  $("range").style.left = place(a); $("range").style.width = width(b - a);
}
function stopTaking() {
  if (!taking) return;
  taking = null;
  for (const r of rows) r.node.classList.remove("taken");
  $("take").textContent = "Start a note";
  $("take").classList.remove("primary");
  $("untake").hidden = $("range").hidden = true;
}
function finishTaking() {
  const lines = lyrics?.lines || [], covered = takenLines(), [a, b] = [taking.from, Math.floor(taking.at)].sort((x, y) => x - y);
  // Started in an instrumental part and mostly stayed there: the note is about the sound, not the line that came next.
  const instrumental = covered.length && lyrics.timed && lines[covered[0]].ms - a > b - lines[covered[0]].ms;
  stopTaking();
  if (!covered.length || instrumental) return compose({ kind: "sound", start_ms: a, end_ms: b - a > 1000 ? b : null });
  const first = lines[covered[0]], after = lines.slice(covered.at(-1) + 1).find(l => l.ms > lines[covered.at(-1)].ms);
  compose({ kind: "lyric", line_index: covered[0], line_text: first.text, start_ms: first.ms,
    end_ms: covered.length > 1 ? after?.ms ?? Math.max(song.duration_ms, b) : null });
}
$("take").onclick = take;
$("untake").onclick = () => { stopTaking(); $("take").focus(); };

// ---- timeline: click to jump, drag to select a stretch ----
let drag = null;
const at = e => {
  const box = $("timeline").getBoundingClientRect();
  return Math.round(Math.min(1, Math.max(0, (e.clientX - box.left) / box.width)) * song.duration_ms);
};
$("timeline").onpointerdown = e => {
  if (e.button) return;
  drag = { x: e.clientX, ms: at(e), wide: false };
  $("timeline").setPointerCapture(e.pointerId);
};
$("timeline").onpointermove = e => {
  if (!drag) return;
  if (Math.abs(e.clientX - drag.x) > 5) drag.wide = true;
  if (!drag.wide) return;
  const [a, b] = [drag.ms, at(e)].sort((x, y) => x - y);
  $("range").hidden = false;
  $("range").style.left = place(a); $("range").style.width = width(b - a);
};
$("timeline").onpointerup = e => {
  if (!drag) return;
  const { wide, ms } = drag, end = at(e);
  drag = null;
  if (!wide) return jump(end);
  const [a, b] = [ms, end].sort((x, y) => x - y);
  if (b > a) compose({ kind: "sound", start_ms: a, end_ms: b });
  if (!draft) $("range").hidden = true;
};
$("timeline").onpointercancel = () => { drag = null; $("range").hidden = true; };
$("timeline").onkeydown = e => {
  const step = { ArrowLeft: -5000, ArrowRight: 5000 }[e.key];
  if (step && position() != null) { e.preventDefault(); jump(Math.min(song.duration_ms, position() + step)); }
};

function toggle() {
  if (!song) return;
  if (!isLive()) return control("play_track", { uri: song.uri, ms: shownAt < song.duration_ms - 5000 ? Math.floor(shownAt) : 0 });
  now = { ...now, position_ms: position(), state: now.state === "playing" ? "paused" : "playing" };
  nowAt = performance.now();
  if (now.state === "playing") { userScrolled = 0; catchUp = true; }
  status();
  control("toggle");
}
const skip = ms => { if (position() != null) jump(Math.min(song.duration_ms, position() + ms)); };
$("back15").onclick = () => skip(-15000);
$("ahead15").onclick = () => skip(15000);
$("toggle").onclick = toggle;
$("banner-go").onclick = () => { follow = true; if (now.track) show(now.track.uri); };
$("retry").onclick = () => { lyrics = null; lyricsProblem = ""; status(); loadLyrics(song.uri, "&refresh=1"); };

// ---- side panels ----
async function openSong(picked, note) {
  if (unsaved() && !confirm("Discard the note you are writing?")) return;
  if (!letGo()) return;
  if (draft) closeComposer();
  const before = [follow, wanted];
  follow = picked.uri === now.track?.uri;
  wanted = picked.uri; // from here on, the song that is playing must not take the page back
  try { await api("/api/songs", "POST", picked); }
  catch (e) { [follow, wanted] = before; $("message").textContent = e.message; return; }
  if (wanted !== picked.uri) return; // another song was opened meanwhile
  closePanels();
  revealing = note ?? null;
  await show(picked.uri);
}
const library = initLibrary({ root: $("library"), openSong: s => openSong(s) });
const collections = initCollections({ root: $("collections"), playAt: async p => {
  if (p.uri !== song?.uri) {
    if (unsaved() && !confirm("Discard the note you are writing?")) return;
    if (!letGo()) return;
    if (draft) closeComposer();
    follow = false;
    await show(p.uri);
  }
  if (song?.uri === p.uri) jump(p.start_ms ?? 0);
} });
const panels = { "open-notes": "notes-panel", "open-collections": "collections-panel", "open-library": "library-panel" };
function closePanels() {
  for (const [b, p] of Object.entries(panels)) { $(p).hidden = true; $(b).setAttribute("aria-expanded", false); }
}
function openPanel(button, load = true) {
  const opening = $(panels[button]).hidden;
  closePanels();
  if (!opening) return;
  $(panels[button]).hidden = false;
  $(button).setAttribute("aria-expanded", true);
  if (!load) return;
  if (button === "open-notes") { $("search").focus(); search(); }
  else (button === "open-library" ? library : collections).show();
}
for (const b of Object.keys(panels)) $(b).onclick = () => openPanel(b);
for (const c of document.querySelectorAll(".close")) c.onclick = () => {
  const button = Object.keys(panels).find(b => !$(panels[b]).hidden);
  closePanels(); $(button)?.focus();
};

let searchId = 0, typing;
async function search() {
  const id = ++searchId, q = $("search").value;
  let found;
  try { found = await api("/api/search?q=" + encodeURIComponent(q)); }
  catch (e) { return $("results").replaceChildren(el("p", "problem", e.message)); }
  if (id !== searchId) return;
  if (!found.length) return $("results").replaceChildren(
    el("p", "message", q.trim() ? "Nothing matches that." : "Your notes from every song will collect here."));
  $("results").replaceChildren(...found.map(s => {
    const hit = el("section", "hit"), title = el("button", "", [s.name, s.artist].filter(Boolean).join(" – "));
    title.onclick = () => openSong(s);
    if (s.song_note) { const b = el("button", "note", s.song_note); b.onclick = () => openSong(s); hit.append(b); }
    hit.prepend(title);
    hit.append(...s.notes.map(n => {
      const b = el("button", "note");
      if (n.start_ms != null) b.append(el("span", "time", clock(n.start_ms) + " "));
      if (n.line_text) b.append(el("span", "quote", `“${n.line_text}” `));
      b.append(n.body);
      b.onclick = () => openSong(s, n.id);
      return b;
    }));
    return hit;
  }));
}
$("search").oninput = () => { clearTimeout(typing); typing = setTimeout(search, 150); };

addEventListener("keydown", e => {
  if (e.key === "Escape") {
    if (!$("toolbar").hidden) { hideToolbar(); getSelection().removeAllRanges(); }
    else if (draft) $("cancel").click(); else if (taking) stopTaking(); else closePanels();
    return;
  }
  if (e.metaKey || e.ctrlKey || e.altKey || e.target.closest("input, textarea, select")) return;
  if (e.key === " " && !e.target.closest("button, a, summary")) { e.preventDefault(); toggle(); }
  else if (e.key === "n") { e.preventDefault(); take(); }
});
addEventListener("beforeunload", e => { if (unsaved() || collections.hasDraft() || $("song-note").value !== (songNoteSaved ?? "")) e.preventDefault(); });
if (location.hash.startsWith("#library")) openPanel("open-library");
poll();
