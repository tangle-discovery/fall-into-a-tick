// Where a name may stand: beside its part, on a quiet dark patch, off the part itself. The picture is shrunk to a few thousand
// squares when the eye comes to rest and summed once, so any rectangle's mean light and unrest are four reads.
export function createFree() {
  const c = document.createElement('canvas'), x = c.getContext('2d', { willReadFrequently: true }), Q = 8; let w = 0, h = 0, S = null, D = null;
  const F = { ready: false };
  F.look = (W, H, paint) => { w = Math.ceil(W / Q); h = Math.ceil(H / Q); c.width = w; c.height = h; x.fillStyle = '#0d0c0b'; x.fillRect(0, 0, w, h); x.setTransform(w / W, 0, 0, h / H, 0, 0); try { paint(x); } catch { return; } x.setTransform(1, 0, 0, 1, 0, 0); const d = x.getImageData(0, 0, w, h).data, n = w + 1; S = new Float32Array(n * (h + 1)); D = new Float32Array(n * (h + 1));
    for (let j = 0; j < h; j++) { let r = 0, q = 0; for (let i = 0; i < w; i++) { const k = 4 * (j * w + i), l = (.3 * d[k] + .59 * d[k + 1] + .11 * d[k + 2]) / 255; r += l; q += l * l; S[(j + 1) * n + i + 1] = S[j * n + i + 1] + r; D[(j + 1) * n + i + 1] = D[j * n + i + 1] + q; } } F.ready = true; };
  F.cost = (X, Y, bw, bh) => { if (!S) return 0; const n = w + 1, a = Math.max(0, Math.floor(X / Q)), b = Math.max(0, Math.floor(Y / Q)), e = Math.min(w, Math.ceil((X + bw) / Q)), f = Math.min(h, Math.ceil((Y + bh) / Q)), m = Math.max(1, (e - a) * (f - b)), s = A => (A[f * n + e] - A[b * n + e] - A[f * n + a] + A[b * n + a]) / m, u = s(S); return u + 1.6 * Math.sqrt(Math.max(0, s(D) - u * u)); };
  // best corner for a box of bw x bh near (px, py), at least `reach` px clear of it, inside the window, off the boxes already taken
  F.place = (px, py, bw, bh, W, H, reach, taken) => { let best = null, bc = 1e9; for (let Y = 12; Y + bh <= H - 10; Y += 16) for (let X = 14; X + bw <= W - 14; X += 16) {
      const dx = Math.max(X - px, 0, px - X - bw), dy = Math.max(Y - py, 0, py - Y - bh), d = Math.hypot(dx, dy); if (d < reach) continue; if (taken.some(t => X < t.x + t.w + 14 && X + bw + 14 > t.x && Y < t.y + t.h + 12 && Y + bh + 12 > t.y)) continue;
      const k = F.cost(X - 6, Y - 4, bw + 12, bh + 8) * 3.2 + (d - reach) / Math.min(W, H) * 1.15; if (k < bc) { bc = k; best = { x: X, y: Y, w: bw, h: bh }; } } return best; };
  return F;
}
