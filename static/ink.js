// Highlighter ink. Each stroke is drawn once from its "hand", 15 digits saved with the mark, and kept as a picture:
// heading (1 = right to left), how long the pen rested at the end, how wet the ink is in eight places from left to right
// (9 slow and soaked, 0 fast and dry), how high the pen was at each side, and three digits that make it like no other.
const W = 672, H = 88, CAP = 40, PLACES = 8, SPAN = 572;
const DEEP = { 1: "240,189,0", 2: "160,119,242", 3: "54,169,236", 4: "247,100,159", 5: "249,138,31" }; // the ink where it pools
const clamp = (n, low, high) => Math.min(high, Math.max(low, n));
const digit = n => clamp(Math.round(n), 0, 9);
const board = (w, h) => Object.assign(document.createElement("canvas"), { width: w, height: h });

function dice(seed) {
  return () => {
    seed = seed + 0x6D2B79F5 | 0;
    let t = Math.imul(seed ^ seed >>> 15, 1 | seed);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}
// A slow wave between -1 and 1, for hands that are never quite steady.
function wave(roll) {
  const parts = [1.3, 2.9, 6.1].map((f, i) => [f * (.8 + roll() * .5), roll() * 7, [.6, .3, .15][i]]);
  return at => parts.reduce((sum, [f, phase, size]) => sum + size * Math.sin(at * f * 6.28 + phase), 0);
}

// ---- the ink itself, from the pictures in strokes/: long strips to cut from anywhere ----
const inks = new Map();
export function loadInk(color) {
  if (!inks.has(color)) inks.set(color, { strips: null, ready: Promise.all([0, 1, 2].map(async n => {
    const image = new Image();
    image.src = `/strokes/${color}-${n}.webp`;
    await image.decode();
    const strip = board(SPAN * 4, H), c = strip.getContext("2d");
    for (let k = 0; k < 4; k++) { // every other copy is mirrored, so they join without a seam
      c.setTransform(k % 2 ? -1 : 1, 0, 0, 1, (k + k % 2) * SPAN, 0);
      c.drawImage(image, 50, 0, SPAN, H, 0, 0, SPAN, H);
    }
    return strip;
  })).then(strips => { inks.get(color).strips = strips; }).catch(() => inks.delete(color)) });
  return inks.get(color).ready;
}
let scratches = null; // where a fast, dry pen misses the paper
function dryness() {
  if (scratches) return scratches;
  scratches = board(W * 2, H);
  const c = scratches.getContext("2d"), roll = dice(7);
  for (let i = 0; i < 620; i++) {
    c.fillStyle = `rgba(0,0,0,${.25 + roll() * .7})`;
    c.fillRect(roll() * W * 2, roll() * H, 14 + roll() * 110, .8 + roll() * 1.9);
  }
  return scratches;
}

let sheet, layer;
// Returns a shared canvas with the stroke on it, or null while the ink is still loading.
function drawStroke(color, hand) {
  const strips = inks.get(color)?.strips;
  if (!strips) { loadInk(color); return null; }
  sheet ??= board(W, H); layer ??= board(W, H);
  const n = [...hand].map(Number), back = n[0], rest = n[1], wet = n.slice(2, 10), roll = dice(+hand.slice(12) + 1);
  const c = sheet.getContext("2d"), l = layer.getContext("2d"), drift = wave(roll), press = wave(roll);
  const strip = strips[Math.floor(roll() * 3)], from = roll() * SPAN * 2, turned = roll() < .5;
  c.setTransform(1, 0, 0, 1, 0, 0); c.globalCompositeOperation = "source-over"; c.clearRect(0, 0, W, H);
  for (let x = 0; x < W; x += 4) {
    const at = x / W, lift = (n[10] + (n[11] - n[10]) * at - 4.5) * .9 + drift(at) * 2.2, tall = H * (1 + press(at) * .05);
    if (turned) c.setTransform(1, 0, 0, -1, 0, H);
    c.drawImage(strip, from + x, 0, 4, H, x, (H - tall) / 2 + (turned ? -lift : lift), 4, tall);
    if (turned) c.setTransform(1, 0, 0, 1, 0, 0);
  }
  // Fast stretches skip, slow ones soak.
  const along = value => {
    const g = c.createLinearGradient(0, 0, W, 0);
    wet.forEach((w, i) => g.addColorStop((i + .5) / PLACES, value(w)));
    return g;
  };
  l.globalCompositeOperation = "source-over"; l.clearRect(0, 0, W, H);
  l.drawImage(dryness(), -roll() * W, 0);
  l.globalCompositeOperation = "destination-in";
  l.fillStyle = along(w => `rgba(0,0,0,${clamp((5 - w) / 5, 0, 1) * .85})`);
  l.fillRect(0, 0, W, H);
  c.globalCompositeOperation = "destination-out"; c.drawImage(layer, 0, 0);
  const pool = (x, y, r, strength) => {
    const g = c.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, `rgba(${DEEP[color]},${strength})`); g.addColorStop(.6, `rgba(${DEEP[color]},${strength * .55})`); g.addColorStop(1, `rgba(${DEEP[color]},0)`);
    c.fillStyle = g; c.fillRect(x - r, y - r, 2 * r, 2 * r);
  };
  c.globalCompositeOperation = "source-atop";
  c.fillStyle = along(w => `rgba(${DEEP[color]},${clamp((w - 5) / 4, 0, 1) * .42})`);
  c.fillRect(0, 0, W, H);
  wet.forEach((w, i) => { if (w > 7) for (let k = 0; k < 3; k++) pool((i + .2 + roll() * .6) * W / PLACES, 14 + roll() * 60, 16 + roll() * 22, .5); });
  // Slanted ends, each cut a little differently, with ink pooled where the pen came down and where it stopped.
  const ends = [[20 + roll() * 12, 6 + roll() * 9], [W - 4 - roll() * 10, W - 22 - roll() * 14]];
  const edge = ([top, bottom]) => Array.from({ length: 12 }, (_, i) => [top + (bottom - top) * i / 11 + (roll() - .5) * 3, i * 8]);
  const [left, right] = ends.map(edge);
  [left, right].forEach((side, i) => {
    const last = i !== back, held = last ? rest : 3;
    c.strokeStyle = `rgba(${DEEP[color]},${.3 + held * .05})`; c.lineWidth = 9 + held; c.beginPath();
    for (const [x, y] of side) c.lineTo(x, y);
    c.stroke();
    for (let k = 0; k < 3; k++) { const y = 16 + roll() * 56; pool(ends[i][0] + (ends[i][1] - ends[i][0]) * y / H + (i ? -8 : 8), y, 14 + held * 3.2 + roll() * 8, .22 + held * .07); }
  });
  c.globalCompositeOperation = "destination-in"; c.fillStyle = "#000"; c.beginPath();
  for (const [x, y] of [...left, ...right.reverse()]) c.lineTo(x, y);
  c.fill();
  return sheet;
}

// ---- pictures of finished strokes ----
const pictures = new Map(), waiting = new Map();
export const plainHand = seed => { // for marks made without a cursor, and those from before hands were kept
  const roll = dice(seed);
  return "0" + digit(2 + roll() * 4) + Array.from({ length: PLACES }, () => digit(3.4 + roll() * 3.4)).join("") + digit(3 + roll() * 3) + digit(3 + roll() * 3) + String(Math.floor(roll() * 1000)).padStart(3, "0");
};
export const picture = (color, hand) => pictures.get(color + hand);
export function makePicture(color, hand) {
  const key = color + hand;
  if (pictures.has(key)) return Promise.resolve(pictures.get(key));
  if (!waiting.has(key)) waiting.set(key, (async () => {
    try {
      await loadInk(color);
      const drawn = drawStroke(color, hand);
      if (!drawn) return null;
      const url = URL.createObjectURL(await new Promise((done, fail) => drawn.toBlob(b => b ? done(b) : fail(), "image/webp", .88)));
      const image = new Image();
      image.src = url;
      await image.decode();
      pictures.set(key, url);
      while (pictures.size > 600) { const [old, was] = pictures.entries().next().value; pictures.delete(old); URL.revokeObjectURL(was); }
      return url;
    } catch { return null; } // the ready-made stroke stays
    finally { waiting.delete(key); }
  })());
  return waiting.get(key);
}

// ---- wet ink that follows the cursor ----
// Leaves out spaces at either end, as the saved highlight does.
function trim(part, node) {
  const words = part.toString(), before = document.createRange();
  before.selectNodeContents(node); before.setEnd(part.startContainer, part.startOffset);
  const from = before.toString().length + words.length - words.trimStart().length, to = from + words.trim().length;
  if (words === words.trim() || from === to) return;
  const walk = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
  for (let at = 0, t; t = walk.nextNode(); at += t.length) {
    if (from >= at && from < at + t.length) part.setStart(t, from - at);
    if (to > at && to <= at + t.length) { part.setEnd(t, to - at); break; }
  }
}
// The rows of text a range covers inside one lyric line, as boxes on the screen.
function rowsOf(range, node) {
  const part = document.createRange();
  part.selectNodeContents(node);
  if (node.contains(range.startContainer)) part.setStart(range.startContainer, range.startOffset);
  if (node.contains(range.endContainer)) part.setEnd(range.endContainer, range.endOffset);
  trim(part, node);
  const rows = [];
  for (const r of part.getClientRects()) {
    if (r.width < 1) continue;
    const row = rows.find(o => Math.abs(o.top + o.bottom - r.top - r.bottom) < r.height);
    if (row) { row.left = Math.min(row.left, r.left); row.right = Math.max(row.right, r.right); }
    else rows.push({ left: r.left, right: r.right, top: r.top, bottom: r.bottom });
  }
  return rows;
}
// Reads the cursor's trail over one line: x and y on the page, and when.
function readHand(rows, trail, seed, resting) {
  const time = Array(PLACES).fill(0), total = rows.reduce((sum, r) => sum + r.right - r.left, 0);
  const place = p => {
    let before = 0;
    for (const r of rows) {
      if (p.y - scrollY >= r.top - 9 && p.y - scrollY <= r.bottom + 9) return { at: clamp((before + clamp(p.x, r.left, r.right) - r.left) / total, 0, .999), row: r };
      before += r.right - r.left;
    }
    return null;
  };
  const seen = trail.map(p => ({ ...p, ...place(p) })).filter(p => p.row);
  for (let i = 1; i < seen.length; i++) {
    const [a, b] = [seen[i - 1].at, seen[i].at].sort((p, q) => p - q).map(v => Math.floor(v * PLACES));
    for (let k = a; k <= b; k++) time[k] += (seen[i].t - seen[i - 1].t) / (b - a + 1);
  }
  const calm = plainHand(seed), first = seen[0], last = seen.at(-1);
  if (seen.length < 3 || Math.abs(first.at - last.at) * total < 12) return calm.slice(0, 12) + String(seed).padStart(3, "0");
  const wet = time.map((ms, i) => ms ? digit(5 - 2 * Math.log2(total / PLACES / ms / .4)) : +calm[2 + i]);
  const high = p => digit(4.5 + (p.y - scrollY - (p.row.top + p.row.bottom) / 2) / (p.row.bottom - p.row.top) * 9);
  const [l, r] = first.at < last.at ? [first, last] : [last, first];
  return (first.at > last.at ? "1" : "0") + (resting == null || seen.at(-1).t !== trail.at(-1).t ? 3 : digit(1 + resting / 90)) + wet.join("") + high(l) + high(r) + String(seed).padStart(3, "0");
}

let wetInk = null; // { dry, trail, seeds, hands, color, range, lifted, drawn }
let glass = null;
export const wetNow = () => wetInk;
export const wetHand = line => wetInk?.hands.get(line);
export function pressPen(e, color) {
  loadInk(color);
  wetInk = { dry: false, trail: [{ x: e.clientX, y: e.clientY + scrollY, t: e.timeStamp }], seeds: new Map(), hands: new Map(), color, range: null, lifted: 0, drawn: "" };
  const follow = () => { if (!wetInk || wetInk.lifted) return; drawWet(); requestAnimationFrame(follow); };
  requestAnimationFrame(follow);
}
export function movePen(e) {
  if (!wetInk || wetInk.lifted) return;
  for (const p of e.getCoalescedEvents?.().length ? e.getCoalescedEvents() : [e]) wetInk.trail.push({ x: p.clientX, y: p.clientY + scrollY, t: p.timeStamp });
}
export function liftPen(e) { if (wetInk && !wetInk.lifted) { wetInk.lifted = e.timeStamp; drawWet(); } }
export function dipPen(color) { if (wetInk) { wetInk.color = color; loadInk(color).then(drawWet); } }
// Is this point on a finished stroke that is not saved yet?
export function onWetInk(x, y) {
  if (!wetInk?.lifted || !wetInk.range || getSelection().isCollapsed) return false;
  return [...document.querySelectorAll("#sheet .line")].some(node => wetInk.range.intersectsNode(node) &&
    rowsOf(wetInk.range, node).some(r => x >= r.left - 10 && x <= r.right + 10 && y >= r.top - 7 && y <= r.bottom + 7));
}
export function dryUp() {
  wetInk = null;
  document.documentElement.classList.remove("inking");
  if (glass) glass.hidden = true;
}
export function drawWet() {
  if (!wetInk) return;
  const s = getSelection();
  if (s.rangeCount && !s.isCollapsed) wetInk.range = s.getRangeAt(0).cloneRange();
  const { range, trail, seeds, hands, color } = wetInk, lines = [];
  if (!wetInk.lifted && s.isCollapsed) wetInk.range = null;
  else if (range) for (const node of document.querySelectorAll("#sheet .line")) if (range.intersectsNode(node)) {
    const rows = rowsOf(range, node);
    if (rows.length) lines.push([+node.dataset.line, rows]);
  }
  const resting = (wetInk.lifted || performance.now()) - trail.at(-1).t;
  const dry = wetInk.lifted && wetInk.dry; // once the pen is up, a stroke never changes again
  if (!dry) hands.clear();
  for (const [line, rows] of lines) {
    if (dry && hands.has(line)) continue;
    if (!seeds.has(line)) seeds.set(line, Math.floor(Math.random() * 1000));
    hands.set(line, readHand(rows, trail, seeds.get(line), resting));
  }
  wetInk.dry = !!wetInk.lifted;
  const look = JSON.stringify([color, [...hands], lines, innerWidth, innerHeight, !!inks.get(color)?.strips]);
  if (look === wetInk.drawn) return; // nothing moved
  wetInk.drawn = look;
  if (!glass) { glass = board(1, 1); glass.className = "wet-ink"; glass.setAttribute("aria-hidden", "true"); document.body.append(glass); }
  const dpr = Math.min(devicePixelRatio, 2), w = Math.round(innerWidth * dpr), h = Math.round(innerHeight * dpr);
  if (glass.width !== w || glass.height !== h) { glass.width = w; glass.height = h; }
  const c = glass.getContext("2d");
  c.setTransform(dpr, 0, 0, dpr, 0, 0); c.clearRect(0, 0, innerWidth, innerHeight);
  const ready = !!inks.get(color)?.strips && lines.length > 0;
  glass.hidden = !ready;
  document.documentElement.classList.toggle("inking", ready); // until then the ordinary selection shows
  if (!ready) return;
  const roof = document.getElementById("player").getBoundingClientRect().bottom;
  c.save(); c.beginPath(); c.rect(0, roof, innerWidth, innerHeight); c.clip();
  for (const [line, rows] of lines) {
    if (rows.at(-1).bottom < roof || rows[0].top > innerHeight) continue;
    const stroke = drawStroke(color, hands.get(line));
    for (const r of rows) { // the same box as .stroke in style.css
      const x = r.left - 10, y = r.top - 7, w = r.right - r.left + 20, h = r.bottom - r.top + 14, cap = Math.min(15, w / 2);
      c.drawImage(stroke, 0, 0, CAP, H, x, y, cap, h);
      c.drawImage(stroke, CAP, 0, W - 2 * CAP, H, x + cap, y, w - 2 * cap, h);
      c.drawImage(stroke, W - CAP, 0, CAP, H, x + w - cap, y, cap, h);
    }
  }
  c.restore();
}
