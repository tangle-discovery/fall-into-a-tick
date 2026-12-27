// The blade's true section. Every part it meets is cut on its own: its closed triangles against the plane, the pieces of line joined into loops, the loops filled.
// So a screw in its thread or a stone in its seat keeps its own outline and its own metal, whatever lies round it. Small parts are laid over the large ones they sit in.
// Only what has moved since the last picture is cut again. No WebGL here: page/tools/section_check.mjs measures the areas against the crew's exact solids.
import { ShapeUtils, Vector2 } from 'three';

// one solid at one fineness: points that lie on each other made one, triangles by them. tris: runs of [first, count] in I; box: corner and step
export function weld(P, I, tris, box) {
  const id = new Map(), X = [], T = []; const at = v => { const k = P[4 * v] + 65536 * P[4 * v + 1] + 4294967296 * P[4 * v + 2]; let q = id.get(k); if (q === undefined) { id.set(k, q = X.length / 3); X.push(P[4 * v] * box[3] + box[0], P[4 * v + 1] * box[3] + box[1], P[4 * v + 2] * box[3] + box[2]); } return q; };
  for (const [s, n] of tris) for (let i = s; i < s + n; i += 3) { const a = at(I[i]), b = at(I[i + 1]), c = at(I[i + 2]); if (a !== b && b !== c && a !== c) T.push(a, b, c); } return { X: new Float32Array(X), T: new Uint32Array(T), D: new Float32Array(X.length / 3) };
}
// loops of the solid S in the plane x . n = w (its own frame): each a flat list of x, y in the basis u, v
export function loops(S, n, w, u, v) {
  const { X, T, D } = S, N = D.length; let any = 0; for (let i = 0; i < N; i++) { const d = X[3 * i] * n[0] + X[3 * i + 1] * n[1] + X[3 * i + 2] * n[2] - w; D[i] = d; any |= d >= 0 ? 1 : 2; } if (any !== 3) return [];
  const next = new Map(), spare = []; for (let i = 0; i < T.length; i += 3) { const a = T[i], b = T[i + 1], c = T[i + 2], k = (D[a] >= 0 ? 1 : 0) + (D[b] >= 0 ? 2 : 0) + (D[c] >= 0 ? 4 : 0); if (k === 0 || k === 7) continue;
    let from, to; const e = (p, q) => p < q ? p * N + q : q * N + p; if (k === 1) { from = e(c, a); to = e(a, b); } else if (k === 2) { from = e(a, b); to = e(b, c); } else if (k === 4) { from = e(b, c); to = e(c, a); } else if (k === 6) { from = e(a, b); to = e(c, a); } else if (k === 5) { from = e(b, c); to = e(a, b); } else { from = e(c, a); to = e(b, c); } if (next.has(from)) spare.push([from, to]); else next.set(from, to); }
  const point = (k, o) => { const a = Math.floor(k / N), b = k - a * N, t = D[a] / (D[a] - D[b]), x = X[3 * a] + (X[3 * b] - X[3 * a]) * t, y = X[3 * a + 1] + (X[3 * b + 1] - X[3 * a + 1]) * t, z = X[3 * a + 2] + (X[3 * b + 2] - X[3 * a + 2]) * t, p = x * u[0] + y * u[1] + z * u[2], q = x * v[0] + y * v[1] + z * v[2], l = o.length; if (l < 2 || Math.abs(o[l - 2] - p) + Math.abs(o[l - 1] - q) > 1e-6) o.push(p, q); };
  const out = []; while (next.size) { const first = next.keys().next().value, o = []; let k = first; for (let i = 0; i < 2e5; i++) { const t = next.get(k); if (t === undefined) break; point(k, o); next.delete(k); k = t; if (k === first) break; if (!next.has(k) && spare.length) { const j = spare.findIndex(s => s[0] === k); if (j >= 0) { next.set(k, spare[j][1]); spare.splice(j, 1); } } } if (o.length >= 6) out.push(o); } return out;
}
export const area = o => { let a = 0; for (let i = 0, j = o.length - 2; i < o.length; j = i, i += 2) a += o[j] * o[i + 1] - o[i] * o[j + 1]; return a / 2; };
export const inside = (o, x, y) => { let c = false; for (let i = 0, j = o.length - 2; i < o.length; j = i, i += 2) if (o[i + 1] > y !== o[j + 1] > y && x < (o[j] - o[i]) * (y - o[i + 1]) / (o[j + 1] - o[i + 1]) + o[i]) c = !c; return c; };
// loops to triangles: { p: x, y ..., t: triangles, L: loops, area }
export function fill(L) {
  const A = L.map(o => ({ o, a: area(o) })).filter(q => Math.abs(q.a) > 1e-9).sort((p, q) => Math.abs(q.a) - Math.abs(p.a)); if (!A.length) return null; const s = Math.sign(A[0].a), outer = [], p = [], t = []; let sum = 0;
  for (const q of A) if (Math.sign(q.a) === s) outer.push({ ...q, h: [] }); for (const q of A) if (Math.sign(q.a) !== s) { let home = null; for (const c of outer) if (Math.abs(c.a) > Math.abs(q.a) && inside(c.o, q.o[0], q.o[1])) home = c; home?.h.push(q); }
  const vec = o => { const r = []; for (let i = 0; i < o.length; i += 2) r.push(new Vector2(o[i], o[i + 1])); return r; }; for (const c of outer) { const base = p.length / 2; for (const o of [c.o, ...c.h.map(q => q.o)]) for (const v of o) p.push(v); for (const f of ShapeUtils.triangulateShape(vec(c.o), c.h.map(q => vec(q.o)))) t.push(base + f[0], base + f[1], base + f[2]); sum += Math.abs(c.a) - c.h.reduce((x, q) => x + Math.abs(q.a), 0); } return { p, t, L: A.map(q => q.o), area: sum };
}
/** Keeps the section of all parts. cut(parts, plane): parts = [{ key, m: 12 numbers (rows), solid: () => weld(...), size }]; plane = { n: [x, y, z], w }. Gives { changed, pos, id, idx, line, lineId }. */
export function sectioner() {
  const have = new Map(); let plane = '', n = [0, 0, 1], w = 0, u = [1, 0, 0], v = [0, 1, 0], out = { pos: new Float32Array(0), id: new Float32Array(0), idx: new Uint32Array(0), line: new Float32Array(0), lineId: new Float32Array(0) };
  return { get basis() { return { n, w, u, v }; }, have, cut(parts, P) {
    const key = [...P.n, P.w].map(x => x.toFixed(6)).join(); let changed = false; if (key !== plane) { plane = key; n = P.n; w = P.w; const a = Math.abs(n[2]) < .9 ? [0, 0, 1] : [1, 0, 0], c = [a[1] * n[2] - a[2] * n[1], a[2] * n[0] - a[0] * n[2], a[0] * n[1] - a[1] * n[0]], l = Math.hypot(...c); u = c.map(x => x / l); v = [n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0]]; have.clear(); changed = true; }
    const live = new Set(); for (const q of parts) { live.add(q.id); const m = q.m; let s = ''; for (let i = 0; i < 12; i++) s += Math.round(m[i] * 1e5) + ','; s += q.key; const old = have.get(q.id); if (old && old.s === s) continue; changed = true;
      const turn = a => [m[0] * a[0] + m[4] * a[1] + m[8] * a[2], m[1] * a[0] + m[5] * a[1] + m[9] * a[2], m[2] * a[0] + m[6] * a[1] + m[10] * a[2]], t = [m[3], m[7], m[11]], dot = a => a[0] * t[0] + a[1] * t[1] + a[2] * t[2], du = dot(u), dv = dot(v), L = loops(q.solid(), turn(n), w - dot(n), turn(u), turn(v)); for (const o of L) for (let i = 0; i < o.length; i += 2) { o[i] += du; o[i + 1] += dv; } have.set(q.id, { s, size: q.size, f: L.length ? fill(L) : null }); }
    for (const id of have.keys()) if (!live.has(id)) { have.delete(id); changed = true; } if (!changed) return { changed, ...out };
    const all = [...have].filter(e => e[1].f).sort((a, b) => b[1].size - a[1].size); let np = 0, nt = 0, nl = 0; for (const [, h] of all) { np += h.f.p.length / 2; nt += h.f.t.length; for (const o of h.f.L) nl += o.length; } const pos = new Float32Array(np * 3), id = new Float32Array(np), idx = new Uint32Array(nt), line = new Float32Array(nl * 3), lineId = new Float32Array(nl); let a = 0, b = 0, c = 0; const put = (A, i, x, y) => { A[3 * i] = u[0] * x + v[0] * y + n[0] * w; A[3 * i + 1] = u[1] * x + v[1] * y + n[1] * w; A[3 * i + 2] = u[2] * x + v[2] * y + n[2] * w; };
    for (const [i, h] of all) { const f = h.f, base = a; for (let k = 0; k < f.p.length; k += 2) { put(pos, a, f.p[k], f.p[k + 1]); id[a++] = i; } for (const k of f.t) idx[b++] = base + k; for (const o of f.L) for (let k = 0, j = o.length - 2; k < o.length; j = k, k += 2) { put(line, c, o[j], o[j + 1]); lineId[c++] = i; put(line, c, o[k], o[k + 1]); lineId[c++] = i; } }
    out = { pos, id, idx, line, lineId }; return { changed, ...out }; },
  // which part lies open at a point of the plane: the smallest first
  at(x) { const p = x[0] * u[0] + x[1] * u[1] + x[2] * u[2], q = x[0] * v[0] + x[1] * v[1] + x[2] * v[2]; let best = -1, size = 1e9; for (const [id, h] of have) if (h.f && h.size < size) { let c = 0; for (const o of h.f.L) if (inside(o, p, q)) c++; if (c & 1) { best = id; size = h.size; } } return best; } };
}
