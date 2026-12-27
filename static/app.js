import { initLibrary } from "/library.js";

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
let wanted = null, follow = true; // wanted: uri being shown or loaded
let draft = null, markStart = null, rows = [], userScrolled = 0;

async function api(path, method = "GET", body) {
  let response;
  try {
    response = await fetch(path, method === "GET" ? {} :
      { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
  } catch { throw new Error("Spot Notes has stopped. Start it again to continue."); }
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
  if (follow && !draft && now.track && now.track.uri !== wanted) await show(now.track.uri);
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
  $("banner").hidden = !elsewhere;
  if (elsewhere) {
    const line = `Now playing: ${now.track.name}.` + (draft ? " Your note is still for the song below." : "");
    if ($("banner-text").textContent !== line) $("banner-text").textContent = line;
    $("banner-go").hidden = !!draft;
  }
  $("toggle").textContent = isLive() && now.state === "playing" ? "Pause" : "Play";
  $("back15").disabled = $("ahead15").disabled = !isLive();
  $("note-now").disabled = $("mark").disabled = !isLive();
}

// ---- showing a song ----
async function show(uri) {
  wanted = uri;
  try {
    const got = await api("/api/song?uri=" + encodeURIComponent(uri));
    if (wanted !== uri) return;
    ({ song, notes } = got);
  } catch (e) {
    if (wanted === uri) { wanted = null; $("message").textContent = e.message; }
    return;
  }
  lyrics = null; lyricsProblem = ""; markStart = null; userScrolled = 0;
  $("mark").textContent = "Mark start";
  $("name").textContent = song.name;
  $("artist").textContent = [song.artist, song.album].filter(Boolean).join(" · ");
  const local = uri.startsWith("spotify:local:"), podcast = uri.startsWith("spotify:episode:");
  $("credit").hidden = local; // files from this Mac are not Spotify's content
  $("open-spotify").href = uri;
  $("back15").hidden = $("ahead15").hidden = !podcast;
  $("art").hidden = !song.artwork;
  if (song.artwork) $("art").src = song.artwork;
  document.title = song.name + " – Spot Notes";
  $("length").textContent = clock(song.duration_ms);
  $("timeline").setAttribute("aria-valuemax", song.duration_ms);
  $("player").hidden = false;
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

function render() {
  const lines = lyrics?.lines || [], items = [], byLine = new Map(), loose = [];
  for (const n of notes.filter(n => n.kind === "lyric")) {
    let i = lines[n.line_index]?.text === n.line_text ? n.line_index : -1;
    if (i < 0) { // lyrics were replaced: use the nearest identical line
      const same = lines.map((l, k) => k).filter(k => lines[k].text === n.line_text);
      i = same.sort((a, b) => Math.abs(a - n.line_index) - Math.abs(b - n.line_index))[0] ?? -1;
    }
    if (i < 0) loose.push(n);
    else byLine.set(i, [...(byLine.get(i) || []), n]);
  }
  lines.forEach((line, i) => {
    if (!line.text) return items.push({ ms: line.ms, end: line.ms, order: 2, node: el("li", "gap"), line: true });
    const own = byLine.get(i) || [], li = el("li", "row lyric" + (own.length ? " noted" : ""));
    const b = el("button", "line", line.text);
    b.title = "Annotate this line";
    b.onclick = () => compose({ kind: "lyric", start_ms: line.ms, line_index: i, line_text: line.text });
    const margin = el("div", "margin");
    margin.append(...own.map(n => noteButton(n)));
    li.append(timeButton(line.ms), b, margin);
    items.push({ ms: line.ms, order: 2, node: li, line: true });
  });
  for (const n of [...notes.filter(n => n.kind !== "lyric"), ...loose]) {
    const li = el("li", "row " + (n.kind === "section" ? "head-row" : "sound"));
    let text = n.body;
    if (n.kind === "lyric") text = `“${n.line_text}”\n${n.body}`;
    else if (n.kind === "sound" && n.end_ms != null) text = `Until ${clock(n.end_ms)}: ${n.body}`;
    li.append(timeButton(n.start_ms), noteButton(n, text));
    items.push({ ms: n.start_ms, end: n.end_ms ?? (n.start_ms ?? 0) + 5000, order: n.kind === "section" ? 0 : 1, node: li });
  }
  // Untimed lyrics keep their own order after everything that has a time.
  items.forEach((it, i) => it.i = i);
  items.sort((a, b) => (a.ms ?? Infinity) - (b.ms ?? Infinity) || a.order - b.order || a.i - b.i || 0);
  if (lyrics && !lyrics.timed) items.sort((a, b) => !!a.line - !!b.line);
  rows = items;
  $("sheet").replaceChildren(...items.map(it => it.node));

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

let current = null;
function frame() {
  const at = position();
  $("head").hidden = at == null;
  if (at != null) {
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
    current?.node.classList.remove("on");
    line?.node.classList.add("on");
    current = line;
    if (line && !draft && now.state === "playing" && performance.now() > userScrolled) {
      const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
      line.node.scrollIntoView({ block: "center", behavior: calm ? "auto" : "smooth" });
    }
  }
  for (const b of $("sections").children)
    b.classList.toggle("on", at != null && +b.dataset.from <= at && at < +b.dataset.to);
}
setInterval(frame, 100);
for (const kind of ["wheel", "touchmove"]) // leave the page alone for a while after manual scrolling
  addEventListener(kind, () => userScrolled = performance.now() + 6000, { passive: true });

// ---- writing notes ----
function parseClock(text) {
  text = text.trim();
  if (!text) return null;
  const m = text.match(/^(?:(\d+):)?(\d{1,2})(?:\.(\d))?$/);
  if (!m) throw new Error("Write times like 1:23.");
  return (+(m[1] || 0) * 60 + +m[2]) * 1000 + +(m[3] || 0) * 100;
}
const precise = ms => ms == null ? "" : clock(ms) + (Math.floor(ms / 100) % 10 ? "." + Math.floor(ms / 100) % 10 : "");
const unsaved = () => draft && $("body").value.trim() !== (draft.body || "").trim();

function compose(next) {
  if (unsaved() && !confirm("Discard the note you are writing?")) return;
  draft = { uri: song.uri, ...next };
  const lyric = draft.kind === "lyric";
  $("about").textContent = lyric ? `On “${draft.line_text}”` :
    draft.id ? (draft.kind === "section" ? "Section" : "Sound") +
      ` at ${clock(draft.start_ms)}${draft.end_ms != null ? "–" + clock(draft.end_ms) : ""}` : `Sound in ${song.name}`;
  $("times").hidden = lyric || !!draft.id;
  $("from").value = precise(draft.start_ms);
  $("to").value = precise(draft.end_ms);
  $("is-section").checked = draft.kind === "section";
  $("body").value = draft.body || "";
  $("delete").hidden = !draft.id;
  $("problem").textContent = "";
  $("composer").hidden = false;
  $("body").focus();
  status();
}
function closeComposer() {
  draft = null;
  $("composer").hidden = true;
  markStart = null;
  $("mark").textContent = "Mark start";
  $("range").hidden = true;
  status();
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
    const body = $("body").value, { uri, id } = draft;
    if (id) await api("/api/notes/" + id, "PUT", { body });
    else {
      const note = { ...draft, body };
      if (note.kind !== "lyric") {
        note.kind = $("is-section").checked ? "section" : "sound";
        note.start_ms = parseClock($("from").value);
        note.end_ms = parseClock($("to").value);
        if (note.start_ms == null) throw new Error("Add a start time.");
        if (note.kind === "section" && note.end_ms == null) throw new Error("A section needs an end time.");
      }
      await api("/api/notes", "POST", note);
    }
    closeComposer();
    await reloadNotes(uri);
  } catch (e) { $("problem").textContent = e.message; }
  saving = false;
};
$("cancel").onclick = () => { if (!unsaved() || confirm("Discard this note?")) closeComposer(); };
$("delete").onclick = async () => {
  if (!confirm("Delete this note? This can't be undone.")) return;
  const { id, uri } = draft;
  try { await api("/api/notes/" + id, "DELETE"); closeComposer(); await reloadNotes(uri); }
  catch (e) { $("problem").textContent = e.message; }
};
const setNow = id => () => {
  if (position() == null || draft?.uri !== song.uri) $("problem").textContent = "Play this song to use the current time.";
  else $(id).value = precise(position());
};
$("from-now").onclick = setNow("from");
$("to-now").onclick = setNow("to");
$("body").onkeydown = e => { if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) $("composer").requestSubmit(); };

const noteNow = () => { if (position() != null) compose({ kind: "sound", start_ms: Math.floor(position()) }); };
function mark(which) {
  const at = position();
  if (at == null) return;
  if (which === "start" || markStart == null) {
    markStart = Math.floor(at);
    $("mark").textContent = `Mark end (from ${clock(markStart)})`;
  } else if (at > markStart) compose({ kind: "sound", start_ms: markStart, end_ms: Math.floor(at) });
}
$("note-now").onclick = noteNow;
$("mark").onclick = () => mark();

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
  if (!isLive()) return control("play_track", { uri: song.uri });
  now = { ...now, position_ms: position(), state: now.state === "playing" ? "paused" : "playing" };
  nowAt = performance.now();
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
async function openSong(picked) {
  if (unsaved() && !confirm("Discard the note you are writing?")) return;
  if (draft) closeComposer();
  try { await api("/api/songs", "POST", picked); }
  catch (e) { $("message").textContent = e.message; return; }
  follow = picked.uri === now.track?.uri;
  closePanels();
  await show(picked.uri);
}
const library = initLibrary({ root: $("library"), openSong });
const panels = { "open-notes": "notes-panel", "open-library": "library-panel" };
function closePanels() {
  for (const [b, p] of Object.entries(panels)) { $(p).hidden = true; $(b).setAttribute("aria-expanded", false); }
}
function openPanel(button) {
  const opening = $(panels[button]).hidden;
  closePanels();
  if (!opening) return;
  $(panels[button]).hidden = false;
  $(button).setAttribute("aria-expanded", true);
  if (button === "open-notes") { $("search").focus(); search(); } else library.show();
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
    hit.append(title, ...s.notes.map(n => {
      const b = el("button", "note");
      if (n.start_ms != null) b.append(el("span", "time", clock(n.start_ms) + " "));
      if (n.line_text) b.append(el("span", "quote", `“${n.line_text}” `));
      b.append(n.body);
      b.onclick = () => openSong(s);
      return b;
    }));
    return hit;
  }));
}
$("search").oninput = () => { clearTimeout(typing); typing = setTimeout(search, 150); };

addEventListener("keydown", e => {
  if (e.key === "Escape") {
    if (draft) $("cancel").click(); else closePanels();
    return;
  }
  if (e.metaKey || e.ctrlKey || e.altKey || e.target.closest("input, textarea, select")) return;
  if (e.key === " " && !e.target.closest("button, a")) { e.preventDefault(); toggle(); }
  else if (e.key === "n") { e.preventDefault(); noteNow(); }
  else if (e.key === "[") mark("start");
  else if (e.key === "]") mark("end");
});
addEventListener("beforeunload", e => { if (unsaved()) e.preventDefault(); });
if (location.hash.startsWith("#library")) openPanel("open-library");
poll();
