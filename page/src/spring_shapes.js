// The hairspring's shape at evenly spaced angles of the balance, from engine/hairspring.js. Each point is stored turned back
// by the share of the balance's angle it carries, so the picture can blend two neighbours without cutting corners.
import { makeHairspring } from '#hairspring';
export const SPAN = 5.9;
export function springShapes(params, { bend = 0, index = 0, gap, pinning, temperature, gravity = [0, 0, -9.81], n = 25 } = {}) {
  const o = { index_deg: index }; if (bend) o.bend = { at: .93, mm: bend }; if (gap != null) o.pinGap_mm = gap; if (pinning) { o.pinningShift_deg = pinning; o.recut = true; } if (temperature) o.temperature = temperature;
  const s = makeHairspring(params, o); let data = null, m = 0;
  for (let i = 0; i < n; i++) {
    const th = -SPAN + 2 * SPAN * i / (n - 1), p = s.solve(th, gravity).shape; if (!data) { m = p.length; data = new Float32Array(n * m * 2); }
    for (let j = 0; j < m; j++) { const a = -th * (1 - j / (m - 1)), c = Math.cos(a), d = Math.sin(a), x = p[j][0] * 1e3, y = p[j][1] * 1e3; data[2 * (i * m + j)] = x * c - y * d; data[2 * (i * m + j) + 1] = x * d + y * c; }
  }
  return { n, m, data, height: s.height_m * 1e3, thickness: s.thickness_m * 1e3 };
}
export function springAt(S, theta, out) {        // out: Float32Array(2 m)
  const f = Math.min(S.n - 1.0001, Math.max(0, (theta + SPAN) / (2 * SPAN) * (S.n - 1))), i = f | 0, t = f - i, A = i * S.m * 2, B = A + S.m * 2, D = S.data;
  for (let j = 0; j < S.m; j++) { const x = D[A + 2 * j] * (1 - t) + D[B + 2 * j] * t, y = D[A + 2 * j + 1] * (1 - t) + D[B + 2 * j + 1] * t, a = theta * (1 - j / (S.m - 1)), c = Math.cos(a), d = Math.sin(a); out[2 * j] = x * c - y * d; out[2 * j + 1] = x * d + y * c; }
  return out;
}
