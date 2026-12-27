// The last fathom without a graphics card, and while its shader compiles: pictures the same ray tracer made for this file (deep.py),
// shown by where the engine's tooth is over the stone. Between two pictures one fades into the other. The flare is its own picture,
// laid over by the energy and the age of the landing.
export function createDeep({ canvas, meta, sheets }) {
  const cx = canvas.getContext('2d'), D = { on: false, alpha: 0 }, im = {}; let W = 0, H = 0, m = null, was = '';
  D.pick = tall => { const k = tall ? 'tall' : 'wide'; m = meta?.[k] || null; if (!m) return; if (!im[k]) { im[k] = new Image(); im[k].src = sheets[m.sheet]; } m.im = im[k]; };
  D.size = (w, h) => { const r = Math.min(devicePixelRatio || 1, 1.5); if (canvas.width !== Math.round(w * r) || canvas.height !== Math.round(h * r)) { canvas.width = Math.round(w * r); canvas.height = Math.round(h * r); was = ''; } W = canvas.width; H = canvas.height; };
  D.ready = () => !!(m && m.im?.complete && m.im.naturalWidth);
  // where on the chain of pictures the tooth is: the nearest point of the line through their places
  const where = q => { let best = [0, 0], bd = 1e9; const A = m.at; for (let i = 0; i < A.length - 1; i++) { if (!A[i]) continue; let j = i + 1; if (!A[j]) j++; if (!A[j]) continue; const ax = A[i][0], ay = A[i][1], dx = A[j][0] - ax, dy = A[j][1] - ay, u = Math.min(1, Math.max(0, ((q.s - ax) * dx + (q.h - ay) * dy) / (dx * dx + dy * dy || 1))), e = Math.hypot(ax + dx * u - q.s, ay + dy * u - q.h); if (e < bd) { bd = e; best = [i, u, j]; } } return best; };
  // size: the picture shrinks as the eye leaves
  D.draw = (alpha, q, landing, jolt, size = 1) => {
    D.alpha = alpha; const on = alpha > 0 && D.ready(); if (on !== D.on) { D.on = on; canvas.style.visibility = on ? 'visible' : 'hidden'; } if (!on) return; const o = alpha.toFixed(2); if (canvas.style.opacity !== o) canvas.style.opacity = o;
    const [i, u, j] = q ? where(q) : [m.at.length - 1, 0, 0], f = landing && landing.since >= 0 ? Math.min(landing.energy_J * 1e6 / .126, 2) * Math.exp(-landing.since / .0009) : 0, dy = (jolt || 0) / .05 * H * .4, key = [i, u.toFixed(2), Math.min(f, 1).toFixed(2), dy.toFixed(1), size.toFixed(3)].join(); if (key === was) return; was = key;
    const [w, h] = m.cell, k = Math.max(W / w, H / h) * 1.03 * size, x = (W - w * k) / 2, y = (H - h * k) / 2 + Math.max(-H * .014, Math.min(H * .014, dy)), put = (n, a) => { if (a < .01) return; cx.globalAlpha = a; cx.drawImage(m.im, n % m.cols * w, Math.floor(n / m.cols) * h, w, h, x, y, w * k, h * k); };
    put(i, 1); if (j) put(j, u); put(m.flare, Math.min(f, 1)); cx.globalAlpha = 1; };
  return D;
}
