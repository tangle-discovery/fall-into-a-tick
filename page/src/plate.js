// The first picture. A still of everything that does not move, printed in the page itself, and over it a run of small pictures of
// what does: the balance and its spring, one for each angle. The angle shown is the engine's, so the watch on this picture
// is already the running watch. No graphics card is asked for anything.
export function createPlate({ canvas, img, meta, sheets }) {
  const cx = canvas.getContext('2d'), P = { on: false, meta: null, zoom: 1 }; let layers = [], key = '', shown = '', box = null, W = 0, H = 0, dpr = 1;
  P.pick = portrait => { const k = portrait ? 'portrait' : 'landscape'; if (k === key || !meta?.[k]) return; key = k; P.meta = meta[k]; shown = ''; const mine = k;
    layers = P.meta.layers.map(l => ({ ...l, im: null })); P.on = false; Promise.all(layers.map(async l => { const i = new Image(); i.src = sheets[l.sheet]; await i.decode(); if (key === mine) l.im = i; })).then(() => { if (key === mine) P.on = true; }).catch(() => {}); };
  // one picture pixel in css pixels, and where its corner lies. The picture keeps the live camera's scale: short side of the screen.
  P.frame = (w, h) => { const [a, b] = P.meta.size, s = key === 'portrait' ? w / P.meta.view[0] : h / P.meta.view[1]; return { s: s, x: (w - a * s) / 2, y: (h - b * s) / 2, w: a * s, h: b * s }; };
  P.size = (w, h) => { W = w; H = h; if (!P.meta) return; dpr = Math.min(2, devicePixelRatio || 1); const f = P.frame(w, h); if (img) img.style.cssText = `left:${f.x}px;top:${f.y}px;width:${f.w}px;height:${f.h}px`; if (!P.meta.layers.length) { box = null; return; } const u = P.meta.layers.reduce((r, l) => [Math.min(r[0], l.box[0]), Math.min(r[1], l.box[1]), Math.max(r[2], l.box[0] + l.box[2]), Math.max(r[3], l.box[1] + l.box[3])], [1e9, 1e9, -1e9, -1e9]);
    box = { x: u[0], y: u[1], w: u[2] - u[0], h: u[3] - u[1] }; const k = Math.min(1, dpr * f.s); canvas.width = Math.round(box.w * k); canvas.height = Math.round(box.h * k); canvas.style.cssText = `position:absolute;left:${f.x + box.x * f.s}px;top:${f.y + box.y * f.s}px;width:${box.w * f.s}px;height:${box.h * f.s}px`; shown = ''; };
  const frameOf = (l, st) => { if (l.by === 'beat') return st.phi > 0 ? 0 : 1; let u = (st.theta - l.from) / (l.to - l.from); if (l.mod) return Math.floor((u - Math.floor(u)) * l.n + .5) % l.n; return Math.max(0, Math.min(l.n - 1, Math.round(u * (l.n - 1)))); };
  P.draw = st => { if (!P.on || !box) return false; const f = layers.map(l => frameOf(l, st)), k = f.join(); if (k === shown) return true; shown = k; const q = canvas.width / box.w; cx.clearRect(0, 0, canvas.width, canvas.height);
    layers.forEach((l, i) => { const w = l.cell[0], h = l.cell[1]; cx.drawImage(l.im, f[i] % l.cols * w, Math.floor(f[i] / l.cols) * h, w, h, (l.box[0] - box.x) * q, (l.box[1] - box.y) * q, l.box[2] * q, l.box[3] * q); }); return true; };
  return P;
}
