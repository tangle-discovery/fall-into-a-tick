// The strip of timing machine paper. One motor pulls it at one speed in your time; the watch's time slows as you fall, so
// the same paper first carries a dot a beat and at the bottom the sound of one tick. What has been printed stays printed.
import { mic, micEnvelope } from './sound.js';

const CROSS = [26, 64];              // your seconds for paper to cross the window, in the hand and on the stone (a whole tick)
const FULL_MS = 12;                  // milliseconds of timing error across the paper (one line below the other wraps, as on the machine)
const INK = '34,30,44';

export function createTape(canvas, { beat, soft }) {
  const cx = canvas.getContext('2d', { alpha: false, willReadFrequently: !!soft }); let W = 0, H = 0, dpr = 1, ring, rx, pos = 0, head = 0, drawn = -1;
  const events = []; let acc = 0, tLast = null, step = null, nextMark = 0, beat0 = null;
  const T = { height: 0, speed: 0, events };
  let paper;
  function grain() { const c = document.createElement('canvas'); c.width = 512; c.height = H; const g = c.getContext('2d'); g.fillStyle = '#e9e3d2'; g.fillRect(0, 0, 512, H); const im = g.getImageData(0, 0, 512, H), d = im.data; let s = 7; for (let i = 0; i < d.length; i += 4) { s = (s * 16807) % 2147483647; const n = ((s & 255) / 255 - .5) * 9 + (((s >> 9) & 1023) < 3 ? -26 : 0); d[i] += n; d[i + 1] += n; d[i + 2] += n * .8; } g.putImageData(im, 0, 0); return c; }
  T.resize = () => {
    dpr = Math.min(2, devicePixelRatio || 1); const r = canvas.getBoundingClientRect(), w = Math.max(2, Math.round(r.width * dpr)), h = Math.max(2, Math.round(r.height * dpr));
    if (w === W && h === H) return; const old = ring; W = w; H = h; canvas.width = W; canvas.height = H; paper = grain();
    ring = document.createElement('canvas'); ring.width = W; ring.height = H; rx = ring.getContext('2d', { alpha: false, willReadFrequently: !!soft }); blank(0, W); if (old) rx.drawImage(old, 0, 0, old.width, old.height, 0, 0, W, H); pos = 0; drawn = -1; T.height = r.height;   };
  function blank(x, w) { const o = ((head % 512) + 512) % 512; rx.save(); rx.beginPath(); rx.rect(x, 0, w, H); rx.clip(); for (let i = x - 512; i < x + w + 512; i += 512) rx.drawImage(paper, i - (o + x) % 512, 0); rx.restore();
    // two faint preprinted rules, as on the machine's own roll
    rx.fillStyle = 'rgba(120,70,60,.16)'; rx.fillRect(x, trace(0) | 0, w, 1); rx.fillRect(x, trace(1) | 0, w, 1); }
  const trace = f => H * (.17 + .55 * f);
  const dot = (x, y, r, a) => { rx.fillStyle = `rgba(${INK},${a})`; rx.beginPath(); rx.arc(x, y, r, 0, 7); rx.fill(); };
  const wrapDraw = (x, w, fn) => { fn(x); if (x + w > W) fn(x - W); if (x - w < 0) fn(x + W); };

  // the type bar: a line of print struck letter by letter beside the head, in the paper's lower margin. A newer line takes the place
  // of one that has not left the bar yet.
  let line = null, later = null; const rowY = () => H * .79;
  let lastEnd = -1e9; T.type = (text, more) => { if (block || feed || waiting.length) { later = [text, more]; return; } if (more && line && line.head >= head - W * .5) { line.text = text; return; } line = { text, shown: 0, head, at: 0 }; };
  function strike(dt) { if (!line) return; if (!line.shown && head - lastEnd < line.text.length * 7.2 * dpr) { feed = Math.ceil(line.text.length * 7.2 * dpr - (head - lastEnd)) + 20 * dpr; lastEnd = -1e9; line.head = head + feed; return; } line.at += dt * 42; const n = Math.min(line.text.length, Math.floor(line.at)); if (n === line.shown && line.was === line.text) return; line.shown = n; line.was = line.text;
    const px = Math.min(13.5 * dpr, (W - 34 * dpr) / Math.max(1, line.text.length) / .52), y = rowY(), h = H - y; rx.font = `${px}px Routed, monospace`; const full = line.wide = Math.max(line.wide || 0, rx.measureText(line.text).width); const x0 = W - 22 * dpr - full - (head - line.head), row = document.createElement('canvas'); row.width = Math.ceil(full) + 8; row.height = Math.ceil(h); const g = row.getContext('2d'); g.drawImage(paper, 0, 0); g.font = rx.font; g.textBaseline = 'middle'; g.fillStyle = `rgba(${INK},.93)`; g.fillText(line.text.slice(0, n), 4, h * .46);
    for (let s = 0; s < row.width; s++) { const X = Math.round(x0 - 4 + s); if (X < 0 || X >= W) continue; rx.drawImage(row, s, 0, 1, row.height, (X + pos) % W, y, 1, row.height); } drawn = -1; if (line.at > line.text.length + 400) line = null; }
  // a sentence: the machine pushes out a clean length of paper and strikes the words on it, the source small under them. The watch
  // goes on; the beats that pass while the paper runs out are not printed.
  let block = null, feed = 0; const waiting = [];
  // now: a hand is waiting for this one, so what was still to come is dropped
  T.say = (text, source, now) => { if (now) { waiting.length = 0; if (block && !feed) block = null; } waiting.push([text, source]); };
  // where on the strip the last sentence begins, in css pixels, while it can be seen
  T.anchor = () => { if (!mark) return null; const x = (W - (head - mark.from)) / dpr; return x > 6 && x < W / dpr - 8 ? { x, y: mark.y / dpr } : null; }; let mark = null;
  function set() { const [text, source] = waiting.shift(), px = (W / dpr < 700 ? 15.5 : 18) * dpr, max = Math.min(W - 58 * dpr, 640 * dpr); rx.font = `${px}px Routed, monospace`; const rows = ['']; for (const w of text.split(' ')) { const t = rows.at(-1) ? rows.at(-1) + ' ' + w : w; if (rx.measureText(t).width > max && rows.at(-1)) rows.push(w); else rows[rows.length - 1] = t; }
    const ps = Math.max(10.5 * dpr, px * .68), lh = px * 1.27, wide = Math.max(...rows.map(t => rx.measureText(t).width)); rx.font = `italic ${ps}px Routed, monospace`; const w = Math.ceil(Math.max(wide, source ? rx.measureText(source).width : 0)); const high = rows.length * lh + (source ? ps * 1.5 : 0); let y = (H - high) / 2 + lh * .5; const glyphs = [];
    const lay = (t, y, font) => { rx.font = font; for (let i = 0; i < t.length; i++) if (t[i] !== ' ') glyphs.push([t[i], rx.measureText(t.slice(0, i)).width, y, font, .82 + .16 * Math.random()]); }; for (const t of rows) { lay(t, y, `${px}px Routed, monospace`); y += lh; } if (source) lay(source, y + ps * .1, `italic ${ps}px Routed, monospace`);
    feed = w + 40 * dpr; block = { glyphs, from: head + 16 * dpr, end: head + feed, n: 0, at: 0 }; mark = { from: block.from, y: Math.max(2, (H - high) / 2 - 2 * dpr) }; }
  function words(dt) { if (later && !feed && !block && !waiting.length) { const l = later; later = null; T.type(...l); } if (feed > 0 || !block) return; block.at += dt * 70; const n = Math.min(block.glyphs.length, Math.floor(block.at)); rx.textBaseline = 'middle';
    for (; block.n < n; block.n++) { const [c, x, y, font, a] = block.glyphs[block.n], X = ((block.from + x - head + pos) % W + W) % W; if (block.from + x < head - W) continue; rx.font = font; rx.fillStyle = `rgba(${INK},${a})`; rx.fillText(c, X, y); if (X > W - 30 * dpr) rx.fillText(c, X - W, y); drawn = -1; } rx.textBaseline = 'alphabetic'; if (block.n >= block.glyphs.length) { lastEnd = block.end; block = null; } }
  T.feed = evs => { for (const e of evs) events.push(e); if (events.length > 600) events.splice(0, 300); };
  // dt: real seconds; t: watch time now; k: watch seconds per real second
  T.step = (dt, t, k, depth = 0) => { if (feed <= 0) strike(dt); words(dt);
    if (!W) T.resize(); if (tLast == null) { tLast = t; beat0 = t; }
    if (!feed && !block && waiting.length && !(line && line.at < line.text.length)) set();
    if (feed > 0) { const n = Math.min(W, Math.ceil(feed), Math.ceil(W * dt / .5)), f = Math.min(n, W - pos); blank(pos, f); if (n > f) blank(0, n - f); head += n; pos = (pos + n) % W; feed = Math.max(0, feed - n); if (feed < 1) feed = 0; tLast = t; acc = 0; if (step) nextMark = Math.ceil(t / step) * step; return; }
    T.speed = W / (CROSS[0] + (CROSS[1] - CROSS[0]) * clamp01(depth * 1.4)); const move = acc + T.speed * dt, n = Math.floor(move); acc = move - n; if (n < 1) return;
    const m = Math.min(n, W), t0 = tLast, span = t - t0; tLast = t; const per = span / m;             // watch seconds per column
    const x0 = pos; const first = Math.min(m, W - x0); blank(x0, first); if (m > first) blank(0, m - first); head += m; pos = (pos + m) % W;
    const col = i => (x0 + i) % W;
    const open = clamp01(Math.log10(2e-3 / Math.max(per, 1e-9)) / 1.6);                                 // 0: dots, 1: the sound itself
    // time marks along the lower edge
    const want = per * 70 * dpr, dec = 10 ** Math.ceil(Math.log10(want)), st = dec / 5 >= want ? dec / 5 : dec / 2 >= want ? dec / 2 : dec;
    if (st !== step) { step = st; nextMark = Math.ceil(t0 / step) * step; T.unit = st; }
    if (per > 0) while (nextMark < t) { const x = col(Math.floor((nextMark - t0) / per)); rx.fillStyle = `rgba(${INK},.62)`; rx.fillRect(x, 0, dpr, H * .07); const s5 = Math.round(nextMark / step); if (s5 % 5 === 0) rx.fillRect(x, 0, dpr, H * .11); if (T.markText !== step) { T.markText = step; print(unit(step), x + 4 * dpr, H * .115, .55, 9.5); } nextMark += step; }
    // the beats as dots
    if (open < 1) for (const e of events) { if (e.t < t0 || e.t >= t || !e.beat) continue; const n2 = Math.round((e.t - beat0) / beat); let dev = (e.t - beat0 - n2 * beat) * 1000 / FULL_MS + .5; dev -= Math.floor(dev); const x = col((e.t - t0) / Math.max(per, 1e-12)), r = (1.05 + .25 * Math.random()) * dpr, y = trace(1 - dev); wrapDraw(x, r, xx => dot(xx, y, r, (.75 + .2 * Math.random()) * (1 - open))); T.lastDot = y; }
    // the sound, column by column
    if (open > 0 && per > 0) {
      const mid = trace(.5), half = trace(1) - mid; let rec = events.slice(-40);
      for (let i = 0; i < m; i++) { const a = t0 + i * per, b = a + per; let lo = 0, hi = 0;
        if (per > 2.5e-5) { hi = micEnvelope(rec, a, b); lo = -hi; } else { const q = 4; for (let j = 0; j <= q; j++) { const y = mic(rec, a + per * j / q); lo = Math.min(lo, y); hi = Math.max(hi, y); } }
        const f = half * .95 * open, y0 = mid - Math.min(1.05, hi * .55) * f, y1 = mid - Math.max(-1.05, lo * .55) * f; rx.fillStyle = `rgba(${INK},${.18 + .72 * open})`; rx.fillRect(col(i), y0 - .5 * dpr, 1, Math.max(1.1 * dpr, y1 - y0 + dpr)); }
    }
    // names under the knocks when a tick has opened out
    if (per < 9e-5) for (const e of events) if (e.t >= t0 && e.t < t && nameOf(e)) { print(nameOf(e), col((e.t - t0) / per) + 3 * dpr, trace(1) + 3 * dpr, .8, 10.5); }
  };
  const NAMES = { impulse_starts: 'impulse', lock: 'drop' }, nameOf = e => e.beat ? 'unlock' : NAMES[e.kind];
  const pending = [];
  // text is wider than the paper fed so far, so the head carries it as a picture and lets it out as the paper moves
  function print(text, x, y, a, px) { rx.font = `${px * dpr}px Routed, monospace`; const w = rx.measureText(text).width; const c = document.createElement('canvas'); c.width = Math.ceil(w) + 2; c.height = Math.ceil(px * 1.35 * dpr); const g = c.getContext('2d'); g.font = rx.font; g.textBaseline = 'top'; g.fillStyle = `rgba(${INK},${a})`; g.fillText(text, 0, px * .12 * dpr); pending.push({ c, at: head - ((pos - x + W) % W), y, done: 0 }); return w; }
  T.flush = () => { for (let i = pending.length - 1; i >= 0; i--) { const p = pending[i], upto = Math.min(p.c.width, head - p.at); if (upto > p.done) { for (let s = p.done; s < upto; s++) rx.drawImage(p.c, s, 0, 1, p.c.height, (((p.at + s) - head + pos) % W + W) % W, p.y, 1, p.c.height); p.done = upto; } if (p.done >= p.c.width) pending.splice(i, 1); } };
  T.draw = () => { if (head === drawn) return; drawn = head; T.flush(); cx.drawImage(ring, pos, 0, W - pos, H, 0, 0, W - pos, H); if (pos) cx.drawImage(ring, 0, 0, pos, H, W - pos, 0, pos, H); };
  // the watch was running before you came: beats of the same engine, worked out when the page was built, already on the paper
  T.past = (beats, now) => { if (!W) T.resize(); const span = CROSS[0]; tLast = now - span; beat0 = now + beats[beats.length - 1]; for (const b of beats) if (now + b > tLast) events.push({ t: now + b, beat: true, energy_J: 0, kind: 'past' }); T.step(span, now, 1, 0); T.draw(); };
  return T;
}
const clamp01 = x => Math.min(1, Math.max(0, x));
export const unit = s => s >= 1 ? `${+s.toPrecision(2)} s` : s >= 1e-3 ? `${+(s * 1e3).toPrecision(2)} ms` : `${+(s * 1e6).toPrecision(2)} \u00b5s`;
