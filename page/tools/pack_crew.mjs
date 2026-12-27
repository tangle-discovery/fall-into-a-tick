// Packs the crew's machine for the page. Reads build/crew/*.glb + .json, writes build/page/coarse.bin (level 0, everything) and
// build/page/fine.bin (level 1, everything; level 2, the small parts you go right up to). Run through pack_crew.py, which adds the pose.
//
// One kind is one closed solid with one finish a face. For each level it is simplified with its normals weighed in and the lines between two
// finishes held, long edges are split where the darkness in a gap changes along them, every corner gets two numbers of baked openness (in the
// watch, and alone), and the lot is quantised, coded with meshopt and gzipped. The error of each level is measured, not trusted.
import { readFileSync, readdirSync, writeFileSync, existsSync, mkdirSync, statSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import { createHash } from 'node:crypto';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';
import { serialize, deserialize } from 'node:v8';
import { MeshoptSimplifier as Simp } from 'meshoptimizer/simplifier';
import { MeshoptEncoder as Enc } from 'meshoptimizer/encoder';

const here = dirname(fileURLToPath(import.meta.url)), ROOT = resolve(here, '../..'), CREW = join(ROOT, 'build/crew'), OUT = join(ROOT, 'build/page'), TMP = join(ROOT, 'build/tmp/pack');
const json = f => JSON.parse(readFileSync(f, 'utf8'));

// ------------------------------------------------------------------ rays: a flat tree of boxes with skip links, any hit is enough
export function tree(V, T, who) {        // V Float32Array xyz, T Uint32Array, who: a number per triangle
  const n = T.length / 3, C = new Float32Array(n * 3), order = new Uint32Array(n); for (let i = 0; i < n; i++) { order[i] = i; for (let k = 0; k < 3; k++) C[3 * i + k] = (V[3 * T[3 * i] + k] + V[3 * T[3 * i + 1] + k] + V[3 * T[3 * i + 2] + k]) / 3; }
  const B = [], S = [];                  // B: 6 floats a node; S: first, count, skip
  const build = (a, b) => {
    const at = S.length / 3; S.push(0, 0, 0); const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9], cl = [1e9, 1e9, 1e9], ch = [-1e9, -1e9, -1e9];
    for (let i = a; i < b; i++) { const t = order[i]; for (let k = 0; k < 3; k++) { const c = C[3 * t + k]; if (c < cl[k]) cl[k] = c; if (c > ch[k]) ch[k] = c; for (let j = 0; j < 3; j++) { const v = V[3 * T[3 * t + j] + k]; if (v < lo[k]) lo[k] = v; if (v > hi[k]) hi[k] = v; } } }
    B.push(...lo, ...hi); const e = [0, 1, 2].map(k => ch[k] - cl[k]), ax = e[0] > e[1] ? (e[0] > e[2] ? 0 : 2) : e[1] > e[2] ? 1 : 2;
    if (b - a <= 4 || e[ax] < 1e-7) { S[3 * at] = a; S[3 * at + 1] = b - a; S[3 * at + 2] = S.length / 3; return; }
    // surface area split on 12 bins
    const K = 12, cnt = new Int32Array(K), bl = Array.from({ length: K }, () => [1e9, 1e9, 1e9, -1e9, -1e9, -1e9]), f = K / e[ax] * .99999; for (let i = a; i < b; i++) { const t = order[i], q = Math.floor((C[3 * t + ax] - cl[ax]) * f), x = bl[q]; cnt[q]++; for (let k = 0; k < 3; k++) for (let j = 0; j < 3; j++) { const v = V[3 * T[3 * t + j] + k]; if (v < x[k]) x[k] = v; if (v > x[k + 3]) x[k + 3] = v; } }
    const area = x => x[0] > x[3] ? 0 : (x[3] - x[0]) * (x[4] - x[1]) + (x[4] - x[1]) * (x[5] - x[2]) + (x[5] - x[2]) * (x[3] - x[0]), add = (x, y) => { for (let k = 0; k < 3; k++) { x[k] = Math.min(x[k], y[k]); x[k + 3] = Math.max(x[k + 3], y[k + 3]); } };
    const R = new Float64Array(K); let r = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9], c = 0; for (let q = K - 1; q > 0; q--) { add(r, bl[q]); c += cnt[q]; R[q] = area(r) * c; } let l = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9], best = 1e30, bq = 1; c = 0; for (let q = 1; q < K; q++) { add(l, bl[q - 1]); c += cnt[q - 1]; const s = area(l) * c + R[q]; if (c && c < b - a && s < best) { best = s; bq = q; } }
    let i = a, j = b - 1; while (i <= j) { const t = order[i]; if (Math.floor((C[3 * t + ax] - cl[ax]) * f) < bq) i++; else { order[i] = order[j]; order[j--] = t; } } if (i === a || i === b) i = (a + b) >> 1;
    build(a, i); build(i, b); S[3 * at + 2] = S.length / 3;
  };
  if (n) build(0, n); const sh = (A, x) => { const o = new A(new SharedArrayBuffer(x.length * A.BYTES_PER_ELEMENT)); o.set(x); return o; }, X = new Float32Array(n * 9), W = new Int32Array(n);
  for (let i = 0; i < n; i++) { const t = order[i]; W[i] = who ? who[t] : 0; for (let j = 0; j < 3; j++) for (let k = 0; k < 3; k++) X[9 * i + 3 * j + k] = j ? V[3 * T[3 * t + j] + k] - V[3 * T[3 * t] + k] : V[3 * T[3 * t] + k]; }
  return { B: sh(Float32Array, B), S: sh(Int32Array, S), X: sh(Float32Array, X), W: sh(Int32Array, W) };
}
function hit(t, ox, oy, oz, dx, dy, dz, far, only) {      // distance of a hit nearer than far, or -1. only: count this piece alone
  const { B, S, X, W } = t, N = S.length / 3, ix = 1 / dx, iy = 1 / dy, iz = 1 / dz; let i = 0;
  while (i < N) {
    const b = 6 * i; let a0 = (B[b] - ox) * ix, a1 = (B[b + 3] - ox) * ix; if (a0 > a1) { const q = a0; a0 = a1; a1 = q; } let b0 = (B[b + 1] - oy) * iy, b1 = (B[b + 4] - oy) * iy; if (b0 > b1) { const q = b0; b0 = b1; b1 = q; } if (b0 > a0) a0 = b0; if (b1 < a1) a1 = b1;
    b0 = (B[b + 2] - oz) * iz; b1 = (B[b + 5] - oz) * iz; if (b0 > b1) { const q = b0; b0 = b1; b1 = q; } if (b0 > a0) a0 = b0; if (b1 < a1) a1 = b1;
    if (a1 < 0 || a0 > a1 || a0 > far) { i = S[3 * i + 2]; continue; }
    const c = S[3 * i + 1]; if (c) for (let k = S[3 * i], e = k + c; k < e; k++) {
      if (only >= 0 && W[k] !== only) continue; const o = 9 * k, ux = X[o + 3], uy = X[o + 4], uz = X[o + 5], vx = X[o + 6], vy = X[o + 7], vz = X[o + 8], px = dy * vz - dz * vy, py = dz * vx - dx * vz, pz = dx * vy - dy * vx, det = ux * px + uy * py + uz * pz;
      if (det > -1e-14 && det < 1e-14) continue; const f = 1 / det, sx = ox - X[o], sy = oy - X[o + 1], sz = oz - X[o + 2], u = f * (sx * px + sy * py + sz * pz); if (u < 0 || u > 1) continue; const qx = sy * uz - sz * uy, qy = sz * ux - sx * uz, qz = sx * uy - sy * ux, v = f * (dx * qx + dy * qy + dz * qz); if (v < 0 || u + v > 1) continue;
      const d = f * (vx * qx + vy * qy + vz * qz); if (d > 1e-5 && d < far) return d;
    }
    i = c ? S[3 * i + 2] : i + 1;
  }
  return -1;
}
// openness at points: P, N world, piece number and group of each. Returns two bytes a point: in the watch, alone.
function openness({ P, N, who, grp, groups, rays, far, seed }) {
  const n = who.length, out = new Uint8Array(n * 2); void seed;      // the same rays at every point: neighbours agree, and nothing is split for the sake of noise
  for (let i = 0; i < n; i++) {
    const x = P[3 * i], y = P[3 * i + 1], z = P[3 * i + 2], a = N[3 * i], b = N[3 * i + 1], c = N[3 * i + 2]; const s = c >= 0 ? 1 : -1, k = -1 / (s + c), m = a * b * k, t0 = 1 + s * a * a * k, t1 = s * m, t2 = -s * a, b0 = m, b1 = s + b * b * k, b2 = -b, j0 = .37; let open = 0, alone = 0; const g = grp[i], e = .003;
    for (let q = 0; q < rays; q++) {
      const u = (q + .5) / rays, spin = q * 2.39996 + 1, v = 2 * Math.PI * (q * .61803398875 + j0), w = Math.sqrt(u), h = Math.sqrt(1 - u), cx = w * Math.cos(v), cy = w * Math.sin(v); const dx = t0 * cx + b0 * cy + a * h || 1e-9, dy = t1 * cx + b1 * cy + b * h || 1e-9, dz = t2 * cx + b2 * cy + c * h || 1e-9;
      const ox = x + a * e, oy = y + b * e, oz = z + c * e; let d = hit(groups[g].tree, ox, oy, oz, dx, dy, dz, far, who[i]), own = 1; if (d >= 0) own = Math.min(1, d / far); alone += own;
      let all = own; if (d < 0 || own > .3) {
        d = hit(groups[g].tree, ox, oy, oz, dx, dy, dz, far, -1); if (d >= 0) all = Math.min(all, d / far);
        for (let o = 0; o < groups.length && all > .02; o++) { if (o === g) continue; const G = groups[o]; let A = ox, B = oy, D = dx, E = dy; if (G.axis || groups[g].axis) {      // a turning wheel has no fixed neighbour: every ray meets it, or leaves it, at another angle
            const turn = (c, f, sg) => { const p = Math.cos(f), q = Math.sin(f) * sg, X = A - c[0], Y = B - c[1]; A = c[0] + p * X - q * Y; B = c[1] + q * X + p * Y; const D0 = D; D = p * D0 - q * E; E = q * D0 + p * E; };
            if (groups[g].axis) turn(groups[g].axis, spin, 1); if (G.axis) turn(G.axis, spin * 1.7 + o, 1); }
          d = hit(G.tree, A, B, oz, D || 1e-9, E || 1e-9, dz, far, -1); if (d >= 0) all = Math.min(all, d / far); } }
      open += all;
    }
    out[2 * i] = Math.round(255 * open / rays); out[2 * i + 1] = Math.round(255 * alone / rays);
  }
  return out;
}
// what each place in the watch sees of the light, by direction: a mean and a slope (r, x, y, z in bytes). It says that the light under a bridge comes in from the open side
function sky({ P, groups, rays, far }) {
  const n = P.length / 3, out = new Uint8Array(n * 4); for (let i = 0; i < n; i++) { const x = P[3 * i], y = P[3 * i + 1], z = P[3 * i + 2]; let m = 0, a = 0, b = 0, c = 0, inside = 0;
    for (let q = 0; q < rays; q++) { const dz = 1 - (2 * q + 1) / rays || 1e-9, h = Math.sqrt(1 - dz * dz), v = q * 2.39996323, dx = h * Math.cos(v) || 1e-9, dy = h * Math.sin(v) || 1e-9, spin = q * 1.93 + 1; let all = 1;
      for (let o = 0; o < groups.length && all > .02; o++) { const G = groups[o]; let A = x, B = y, D = dx, E = dy; if (G.axis) { const f = spin * 1.7 + o, p = Math.cos(f), k = Math.sin(f), X = A - G.axis[0], Y = B - G.axis[1]; A = G.axis[0] + p * X - k * Y; B = G.axis[1] + k * X + p * Y; const D0 = D; D = p * D0 - k * E; E = k * D0 + p * E; } const d = hit(G.tree, A, B, z, D || 1e-9, E || 1e-9, dz, far, -1); if (d >= 0) { all = Math.min(all, .5 * d / far); if (d < .12) inside++; } }
      m += all; a += all * dx; b += all * dy; c += all * dz; }
    const e = v => Math.max(0, Math.min(255, Math.round(127.5 + 127.5 * 3 * v / rays / 1.6))); out[4 * i] = Math.max(1, Math.round(255 * m / rays)); out[4 * i + 1] = e(a); out[4 * i + 2] = e(b); out[4 * i + 3] = e(c); if (m / rays < .03 || inside > .6 * rays) out[4 * i] = 0; } return out; }
if (!isMainThread) { const groups = workerData.groups; parentPort.on('message', m => { const o = m.sky ? sky({ ...m, groups }) : openness({ ...m, groups }); parentPort.postMessage({ id: m.id, o }, [o.buffer]); }); }
else await main();

async function main() {
  await Promise.all([Simp.ready, Enc.ready]); mkdirSync(OUT, { recursive: true }); mkdirSync(TMP, { recursive: true }); const t0 = Date.now(), say = (...a) => console.log(`[${((Date.now() - t0) / 1000).toFixed(0).padStart(4)} s]`, ...a), POSE = JSON.parse(process.env.POSE || '{}'), LAY = json(join(ROOT, 'crew/layout.json')), ARB = LAY.arbors;
  const AXIS = { escape: 'escape', fourth: 'fourth', third: 'third', centre: 'centre', barrel: 'barrel', mainspring: 'barrel', lever: 'pallet', balance: 'balance', winding: 'barrel', crown_wheel: 'crown_wheel', click: 'click', motion_cannon: 'centre', motion_minute: 'minute_wheel', motion_hour: 'centre', setting_wheel_1: 'setting_wheel_1', setting_wheel_2: 'setting_wheel_2' };
  const SIDE = new Set(['winding_stem', 'winding_pinion', 'sliding_pinion', 'crown', 'crown_core', 'crown_gasket', 'crown_tube', 'grease_ratchet_teeth']);      // turned about the stem, not about an upright

  // -------------------------------------------------------------- read
  const kinds = [], pieces = [], mats = [], matOf = m => { let i = mats.indexOf(m); if (i < 0) { i = mats.length; mats.push(m); } return i; };
  for (const f of readdirSync(CREW).filter(f => f.endsWith('.glb')).sort()) {
    const sub = f.slice(0, -4); let b, j; for (let k = 0; ; k++) try { b = readFileSync(join(CREW, f)); const n = b.readUInt32LE(12); if (b.readUInt32LE(8) !== b.length) throw new Error('half written'); j = JSON.parse(b.subarray(20, 20 + n)); writeFileSync(join(TMP, f), b); break; } catch (e) { if (k > 8) { b = readFileSync(join(TMP, f)); j = JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12))); say(f, 'is being written, using the last whole one'); break; } await new Promise(r => setTimeout(r, 1500)); }
    let meta = {}; try { meta = json(join(CREW, sub + '.json')).parts; } catch { } const o = 28 + b.readUInt32LE(12), arr = i => { const a = j.accessors[i], v = j.bufferViews[a.bufferView], c = a.type === 'VEC3' ? 3 : 1, s = b.byteOffset + o + v.byteOffset, q = b.buffer.slice(s, s + a.count * c * 4); return a.componentType === 5126 ? new Float32Array(q) : new Uint32Array(q); };
    const first = kinds.length;
    for (const M of j.meshes) {
      let nv = 0, ni = 0; const R = M.primitives.map(p => { const r = { P: arr(p.attributes.POSITION), N: arr(p.attributes.NORMAL), I: arr(p.indices), m: matOf(j.materials[p.material].name) }; nv += r.P.length / 3; ni += r.I.length; return r; });
      const P = new Float32Array(nv * 3), N = new Float32Array(nv * 3), m = new Uint16Array(nv), I = new Uint32Array(ni); let v = 0, i = 0;
      for (const r of R) { for (let k = 0; k < r.P.length; k += 3) { P.set([r.P[k], -r.P[k + 2], r.P[k + 1]], 3 * v + k); N.set([r.N[k], -r.N[k + 2], r.N[k + 1]], 3 * v + k); } m.fill(r.m, v, v + r.P.length / 3); for (const q of r.I) I[i++] = q + v; v += r.P.length / 3; }
      const word = w => R.reduce((a, r) => a + (w.test(mats[r.m]) ? r.I.length : 0), 0), pol = mats.indexOf('bevel_polished');      // a polish has no metal of its own: it is that of the piece
      if (pol >= 0 && R.some(r => r.m === pol)) { const W = [['bevel_gold', word(/^gold$/)], ['bevel_glucydur', word(/^glucydur$/)], ['bevel_brass', word(/^brass/)], ['bevel_nickel', word(/^nickel/)], ['bevel_steel', word(/^(steel|spring)/)]].sort((a, b) => b[1] - a[1]), to = matOf(W[0][1] ? W[0][0] : 'bevel_nickel'); for (let q = 0; q < nv; q++) if (m[q] === pol) m[q] = to; }
      if (sub === 'bench' && /^(holder|movement_holder)/.test(M.name)) { const bl = matOf('steel_blackened'), br = matOf('bench_brass'); for (let q = 0; q < nv; q++) { const w = mats[m[q]]; if (/^(nickel|steel|bevel_(nickel|steel)|engraving|rhodium|aluminium)/.test(w)) m[q] = bl; else if (/^(brass|bevel_brass)/.test(w)) m[q] = br; } }
      const h = createHash('md5').update(P).update(I).update(N).update(m).digest('hex'); kinds.push({ sub, name: M.name, P, N, m, I, meta: meta[M.name] || {}, h });
    }
    for (const n of j.nodes) { const [x, y, z] = n.translation || [0, 0, 0], q = n.rotation || [0, 0, 0, 1], k = first + n.mesh; pieces.push({ kind: k, at: [x, -z, y, 2 * Math.atan2(q[1], q[3])], moves: n.extras?.moves || 'fixed', blow: n.extras?.blow || [0, 0, 0], index: pieces.filter(p => p.kind === k).length }); }
  }
  say(`${kinds.length} kinds, ${pieces.length} pieces, ${(kinds.reduce((a, k) => a + k.I.length / 3, 0) / 1e6).toFixed(2)} M triangles read`);

  // -------------------------------------------------------------- patches: which finish, about which middle
  const middle = L => { let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (const [x, y] of L) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); } const c = [(x0 + x1) / 2, (y0 + y1) / 2], s = Math.max(1, L.length / 3000 | 0); for (let i = 1; i < 300; i++) { let b = -1, w = 0; for (let k = 0; k < L.length; k += s) { const d = (L[k][0] - c[0]) ** 2 + (L[k][1] - c[1]) ** 2; if (d > b) { b = d; w = k; } } c[0] += (L[w][0] - c[0]) / (i + 1); c[1] += (L[w][1] - c[1]) / (i + 1); } return c; };
  const snap = (c, at) => { const [x, y, , a] = at, w = [x + c[0] * Math.cos(a) - c[1] * Math.sin(a), y + c[0] * Math.sin(a) + c[1] * Math.cos(a)]; let best = .12, r = c; for (const q of Object.values(ARB)) { const d = Math.hypot(q[0] - w[0], q[1] - w[1]); if (d < best) { best = d; const X = q[0] - x, Y = q[1] - y; r = [X * Math.cos(a) + Y * Math.sin(a), -X * Math.sin(a) + Y * Math.cos(a)]; } } return r; };
  const patches = [], ROUND = /circular|sunray|gilt|brass_plain|glucydur|nickel_plain|nickel_grained/;
  kinds.forEach((K, k) => {
    const nv = K.m.length, at = pieces.find(p => p.kind === k).at, side = SIDE.has(K.name), own = new Map(), pt = v => side ? [K.P[3 * v + 1], K.P[3 * v + 2]] : [K.P[3 * v], K.P[3 * v + 1]]; K.patch = new Uint16Array(nv); K.at = at;
    const all = []; for (let v = 0; v < nv; v++) all.push(pt(v)); const c = side ? [0, -.4] : snap(middle(all), at); K.c = c; const rad = L => { let a = 1e9, b = 0; for (const [x, y] of L) { const d = Math.hypot(x - c[0], y - c[1]); a = Math.min(a, d); b = Math.max(b, d); } return [a, b]; };
    const base = m => { let q = own.get(m); if (q === undefined) { const L = []; for (let v = 0; v < nv; v++) if (K.m[v] === m) L.push(pt(v)); const [a, b] = rad(L); q = patches.length; patches.push([m, c[0], c[1], a, b, side ? 1 : 0, 0]); own.set(m, q); } return q; };
    for (let v = 0; v < nv; v++) K.patch[v] = base(K.m[v]);
    if (own.size > 1 && !side && pieces.find(p => p.kind === k).moves === 'fixed') {         // a plate or a bridge: every flat round floor turns about its own middle
      const up = new Uint32Array(nv).map((_, i) => i), root = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }; for (let i = 0; i < K.I.length; i += 3) { const a = root(K.I[i]), b = root(K.I[i + 1]), d = root(K.I[i + 2]), m = Math.min(a, b, d); up[a] = up[b] = up[d] = m; }
      const isl = new Map(); for (let v = 0; v < nv; v++) if (ROUND.test(mats[K.m[v]]) && Math.abs(K.N[3 * v + 2]) > .95) { const r = root(v); (isl.get(r) || isl.set(r, []).get(r)).push(v); }
      for (const [r, L] of isl) { if (L.length < 12) continue; const Q = L.map(pt), o = middle(Q), w = snap(o, at); let b = 0, a = 1e9; for (const [x, y] of Q) { const d = Math.hypot(x - w[0], y - w[1]); b = Math.max(b, d); a = Math.min(a, d); } if (b < .35) continue; let on = 0; for (const [x, y] of Q) if (Math.hypot(x - w[0], y - w[1]) > b * .985) on++; const round = on > Math.min(.25 * Q.length, 40) ? 1 : 0; const q = patches.length; patches.push([K.m[r], w[0], w[1], a, b, 0, round]); for (const v of L) K.patch[v] = q; }
    }
  });
  say(`${patches.length} patches of finish`);

  // -------------------------------------------------------------- simplify
  const BENCH = { holder_screw: 6, holder_spring: 5, loupe_barrel: 5, screwdriver_handle: 4, spare_bridge_screw: 3, spare_bridge_screw_2: 3 };
  const FINE = /^(escapement|jewels|shock|hairspring)$/, FINE2 = /^(balance_staff|roller_table|impulse_jewel|impulse_shellac|collet)$/, SPRING = 'hairspring', NEAR = /^(ratchet_wheel|crown_wheel|click|balance_cock|pallet_bridge|train_bridge|fourth_wheel)$/;      // what the eye comes close to; the rest stays at the far level
  const RAYS = +(process.env.PACK_RAYS || 32), LV = [{ e: .014, w: .028, dark: .06, thr: 28 }, { e: .004, w: .014, dark: .012, thr: 14 }, { e: .0009, w: .005, dark: 0 }], fresh = process.argv.includes('--fresh');
  function simplify(K, L, I = K.I, soft = 1) {
    const bench = K.sub === 'bench', f = (bench ? BENCH[K.name] || 2.5 : /^dial|^seconds|_ink/.test(K.name) && L.e > .01 ? .8 : 1) * soft, ext = Simp.getScale(K.P, 3), nv = K.patch.length, lock = new Uint8Array(nv), rm = Simp.generatePositionRemap(K.P, 3), seen = new Int32Array(nv).fill(-1);
    for (let v = 0; v < nv; v++) { const r = rm[v], q = patches[K.patch[v]][0]; if (seen[r] < 0) seen[r] = q; else if (seen[r] !== q) seen[r] = 1e6; } for (let v = 0; v < nv; v++) if (seen[rm[v]] === 1e6) lock[v] = 2;      // 2: the line between two finishes stays a line
    const w = L.w * f / ext; let [q] = Simp.simplifyWithAttributes(I, K.P, 3, K.N, 3, [w, w, w], lock, 3, L.e * f, ['ErrorAbsolute', 'Prune', 'Permissive']); if (q.length < 12) [q] = Simp.simplifyWithAttributes(I, K.P, 3, K.N, 3, [w, w, w], null, 36, L.e * f, ['ErrorAbsolute']); return q.length < 12 ? I : q;
  }
  const compact = (K, I) => { const map = new Int32Array(K.patch.length).fill(-1), P = [], N = [], patch = [], J = new Uint32Array(I.length); I.forEach((v, i) => { if (map[v] < 0) { map[v] = patch.length; P.push(K.P[3 * v], K.P[3 * v + 1], K.P[3 * v + 2]); N.push(K.N[3 * v], K.N[3 * v + 1], K.N[3 * v + 2]); patch.push(K.patch[v]); } J[i] = map[v]; }); return { P, N, patch, I: J }; };
  const cached = (key, make) => { const f = join(TMP, createHash('md5').update(key).digest('hex') + '.v8'); if (!fresh && existsSync(f)) return deserialize(readFileSync(f)); const r = make(); writeFileSync(f, serialize(r)); return r; };

  // the scene for the rays: a quick coarse copy of everything solid, set in place, one tree a turning group
  const CLEAR = /^(ruby|ruby_pallet|oil|grease|glass|shellac)$/, solid = K => !CLEAR.test(mats[K.m[0]]) && K.name !== SPRING, casts = K => solid(K) && !/_ink|^dial_(figure|minute|hour|track)|^seconds_(figure|track)|solder|weld|rivet|glue/.test(K.name) && !/_ink$/.test(mats[K.m[0]]), rough = kinds.map(K => casts(K) ? cached(`rough1 ${K.h}`, () => Simp.simplify(K.I, K.P, 3, 3, K.sub === 'bench' ? .06 : .02, ['ErrorAbsolute', 'Permissive', 'Prune'])[0]) : null);
  const TURNS = ['escape', 'fourth', 'third', 'centre', 'barrel', 'balance', 'winding', 'crown_wheel', 'motion_minute'], gi = m => { const i = TURNS.indexOf({ mainspring: 'barrel', motion_cannon: 'centre', motion_hour: 'centre' }[m] || m); return i + 1; }, G = [null, ...TURNS].map(t => ({ axis: t ? ARB[AXIS[t]] : null, V: [], T: [], W: [], n: 0 }));
  const world = (at, x, y, z, w) => { const c = Math.cos(at[3]), s = Math.sin(at[3]); return w ? [c * x - s * y + at[0], s * x + c * y + at[1], z + at[2]] : [c * x - s * y, s * x + c * y, z]; };
  pieces.forEach((p, i) => { const K = kinds[p.kind], R = rough[p.kind]; p.g = gi(p.moves); if (!R) return; const g = G[p.g], map = new Map(); for (const v of R) { let q = map.get(v); if (q === undefined) { q = g.n++; map.set(v, q); g.V.push(...world(p.at, K.P[3 * v], K.P[3 * v + 1], K.P[3 * v + 2], 1)); } g.T.push(q); } for (let k = 0; k < R.length; k += 3) g.W.push(i); });
  const groups = G.map(g => ({ axis: g.axis ? g.axis.slice(0, 2) : null, tree: tree(new Float32Array(g.V), new Uint32Array(g.T), g.W) })); say(`rays meet ${(G.reduce((a, g) => a + g.T.length / 3, 0) / 1000).toFixed(0)} k triangles in ${G.length} groups`);
  const W = Array.from({ length: +(process.env.PACK_WORKERS || 3) }, () => new Worker(fileURLToPath(import.meta.url), { workerData: { groups } })), wait = new Map(); let job = 0; W.forEach(w => { w.on('message', m => { wait.get(m.id)(m.o); wait.delete(m.id); }); w.on('error', e => { throw e; }); });
  const ask = (P, N, piece, rays, far) => { const n = P.length / 3, C = 4000, jobs = []; for (let a = 0; a < n; a += C) { const b = Math.min(n, a + C), m = b - a, X = new Float32Array(m * 3), Y = new Float32Array(m * 3); for (let i = 0; i < m; i++) { const j = 3 * (a + i); X.set(world(piece.at, P[j], P[j + 1], P[j + 2], 1), 3 * i); Y.set(world(piece.at, N[j], N[j + 1], N[j + 2], 0), 3 * i); }
      const id = job++; jobs.push(new Promise(r => wait.set(id, r))); W[id % W.length].postMessage({ id, P: X, N: Y, who: new Int32Array(m).fill(pieces.indexOf(piece)), grp: new Int32Array(m).fill(piece.g), rays, far, seed: 7919 * id + 1 }); }
    return Promise.all(jobs).then(L => { const o = new Uint8Array(n * 2); let q = 0; for (const x of L) { o.set(x, q); q += x.length; } return o; }); };

  // -------------------------------------------------------------- every kind, every level
  const key = p => `${Math.round(p[0] * 2e4)},${Math.round(p[1] * 2e4)},${Math.round(p[2] * 2e4)}`;
  async function level(k, l) {
    const K = kinds[k], piece = pieces.find(p => p.kind === k), L = LV[l], far = K.sub === 'bench' ? 14 : 2.2, file = join(TMP, createHash('md5').update(`lv11 ${K.h} ${l} ${JSON.stringify(L)} ${far} ${RAYS}`).digest('hex') + '.v8'); if (!fresh && existsSync(file)) return deserialize(readFileSync(file));
    let M = compact(K, simplify(K, L)); if (L.dark && M.I.length > 4000 && K.name !== SPRING) {      // where no light comes (threads in their holes, the inside of the barrel) the coarse levels may be coarser: the blade calls the finer one
      const o = await ask(M.P, M.N, piece, 6, 1.2), d = [], r = []; for (let i = 0; i < M.I.length; i += 3) (Math.max(o[2 * M.I[i]], o[2 * M.I[i + 1]], o[2 * M.I[i + 2]]) < L.thr ? d : r).push(M.I[i], M.I[i + 1], M.I[i + 2]);
      if (d.length > 600) { const [q] = Simp.simplify(new Uint32Array(d), new Float32Array(M.P), 3, 3, L.dark, ['ErrorAbsolute', 'LockBorder', 'Permissive']), I = new Uint32Array(r.length + q.length); I.set(r); I.set(q, r.length); M = compact(M, I); } }
    let ao = [...await ask(M.P, M.N, piece, RAYS, far)];
    // split long edges where the darkness is not a straight line between their ends
    const metal = !CLEAR.test(mats[K.m[0]]); if (metal && K.name !== SPRING) for (let round = 0; round < (l ? 5 : 4); round++) {
      const ids = new Map(), pid = M.patch.map((_, v) => { const s = key([M.P[3 * v], M.P[3 * v + 1], M.P[3 * v + 2]]); let i = ids.get(s); if (i === undefined) ids.set(s, i = ids.size); return i; }), E = new Map(), least = (K.sub === 'bench' ? 6 : .30) * (l ? .8 : 1);
      for (let i = 0; i < M.I.length; i += 3) for (let j = 0; j < 3; j++) { const a = M.I[i + j], b = M.I[i + (j + 1) % 3], d = Math.hypot(M.P[3 * a] - M.P[3 * b], M.P[3 * a + 1] - M.P[3 * b + 1], M.P[3 * a + 2] - M.P[3 * b + 2]); if (d < least) continue; const x = pid[a], y = pid[b], e = x < y ? x * 2 ** 26 + y : y * 2 ** 26 + x; (E.get(e) || E.set(e, []).get(e)).push(a, b, d); }
      if (!E.size) break; const list = [...E], P = [], N = [], T = []; for (const [e, s] of list) for (let i = 0; i < s.length; i += 3) { const a = s[i], b = s[i + 1], n = [0, 1, 2].map(c => M.N[3 * a + c] + M.N[3 * b + c]), h = Math.hypot(...n) || 1; P.push(...[0, 1, 2].map(c => (M.P[3 * a + c] + M.P[3 * b + c]) / 2)); N.push(...n.map(v => v / h)); T.push(e); }
      const o = await ask(P, N, piece, RAYS, far), cut = new Set(), lim = l ? 26 : 36; if (M.grown === undefined) M.grown = M.I.length / 3 + Math.max(300, M.I.length / 3 * (l ? .15 : .18)); { let t = 0; for (const [e, s] of list) for (let i = 0; i < s.length; i += 3, t++) { const a = s[i], b = s[i + 1], A = (ao[2 * a] + ao[2 * b]) / 2, d = Math.abs(o[2 * t] - A); if (d > lim * (s[i + 2] > 1.2 ? .7 : 1) || (round === 0 && s[i + 2] > (K.sub === 'bench' ? 40 : 6) && K.sub !== 'bench')) cut.add(e); } }
      if (!cut.size || M.I.length / 3 > M.grown) break; const mid = new Map(); { let t = 0; for (const [e, s] of list) for (let i = 0; i < s.length; i += 3, t++) if (cut.has(e)) { const a = Math.min(s[i], s[i + 1]), b = Math.max(s[i], s[i + 1]), y = a * 2 ** 26 + b; if (!mid.has(y)) { mid.set(y, M.patch.length); M.P.push(P[3 * t], P[3 * t + 1], P[3 * t + 2]); M.N.push(N[3 * t], N[3 * t + 1], N[3 * t + 2]); M.patch.push(M.patch[a]); ao.push(o[2 * t], o[2 * t + 1]); } } }
      const J = []; for (let i = 0; i < M.I.length; i += 3) { const t = [M.I[i], M.I[i + 1], M.I[i + 2]], m = t.map((a, j) => { const b = t[(j + 1) % 3]; return mid.get(Math.min(a, b) * 2 ** 26 + Math.max(a, b)); }), n = m.filter(v => v !== undefined).length;
        if (n === 0) J.push(...t); else if (n === 3) J.push(t[0], m[0], m[2], m[0], t[1], m[1], m[2], m[1], t[2], ...m); else if (n === 1) { const j = m.findIndex(v => v !== undefined), a = t[j], b = t[(j + 1) % 3], c = t[(j + 2) % 3]; J.push(a, m[j], c, m[j], b, c); } else { const j = m.findIndex(v => v === undefined), a = t[j], b = t[(j + 1) % 3], c = t[(j + 2) % 3], x = m[(j + 1) % 3], y = m[(j + 2) % 3]; J.push(x, c, y, a, b, x, a, x, y); } }
      M.I = new Uint32Array(J);
    }
    // a dark point (under another piece) may not throw its shade along a long edge: the longer the edge, the less two ends may differ
    if (metal && K.name !== SPRING) { const u = K.sub === 'bench' ? 9 : .55, floor = K.sub === 'bench' && !/^(bench_top|mat|movement_holder|holder_)/.test(K.name) ? 120 : 0; for (let v = 0; v < ao.length; v++) if (ao[v] < floor) ao[v] = floor; for (let turn = 0; turn < 3; turn++) for (let i = 0; i < M.I.length; i += 3) for (let j = 0; j < 3; j++) { const a = M.I[i + j], b = M.I[i + (j + 1) % 3], d = Math.hypot(M.P[3 * a] - M.P[3 * b], M.P[3 * a + 1] - M.P[3 * b + 1], M.P[3 * a + 2] - M.P[3 * b + 2]), may = 255 * Math.min(1, u / Math.max(d, .01)); for (const c of [0, 1]) { const x = ao[2 * a + c], y = ao[2 * b + c]; if (x < y - may) ao[2 * a + c] = y - may; else if (y < x - may) ao[2 * b + c] = x - may; } } }
    // how far the original stands from what is left: points of the original against the nearest triangle
    const [err, most] = K.name === SPRING ? [0, 0] : deviation(K, M); const r = { P: new Float32Array(M.P), N: new Float32Array(M.N), patch: new Uint16Array(M.patch), I: M.I, ao: new Uint8Array(ao), err, most }; writeFileSync(file, serialize(r)); return r;
  }
  const timed = async (k, l) => { const t = Date.now(), r = await level(k, l), d = Date.now() - t; if (d > 9000) say(`  ${kinds[k].name} level ${l}: ${(d / 1000).toFixed(0)} s, ${r.I.length / 3}`); return r; };
  const lv = [[], [], []]; for (let l = 0; l < 3; l++) { for (let k = 0; k < kinds.length; k++) { const K = kinds[k]; lv[l][k] = l > +(process.env.PACK_TO || 2) || K.name === SPRING || (l === 2 && !(FINE.test(K.sub) || FINE2.test(K.name))) || (l === 1 && !(FINE.test(K.sub) || K.sub === 'balance' || NEAR.test(K.name))) ? null : await timed(k, l); } say(`level ${l}: ${(lv[l].reduce((a, m, k) => a + (m ? m.I.length / 3 * pieces.filter(p => p.kind === k).length : 0), 0) / 1000).toFixed(0)} k triangles in place`); }
  // the light inside the watch, on a grid
  const SK = { n: [64, 64, 18], lo: [-19.2, -19.2, -5], step: [.6, .6, .55] }, skyFile = join(TMP, createHash('md5').update(`sky2 ${JSON.stringify(SK)} ${pieces.filter(p => kinds[p.kind].sub !== 'bench').map(p => kinds[p.kind].h + p.at.map(v => v.toFixed(3))).join()}`).digest('hex') + '.v8'); let light;
  if (existsSync(skyFile) && !fresh) light = deserialize(readFileSync(skyFile)); else { const [a, b, c] = SK.n, jobs = [], out = new Uint8Array(a * b * c * 4); for (let k = 0; k < c; k++) { const P = new Float32Array(a * b * 3); for (let j = 0; j < b; j++) for (let i = 0; i < a; i++) P.set([SK.lo[0] + (i + .5) * SK.step[0], SK.lo[1] + (j + .5) * SK.step[1], SK.lo[2] + (k + .5) * SK.step[2]], 3 * (j * a + i)); const id = job++; jobs.push(new Promise(r => wait.set(id, r)).then(o => out.set(o, k * a * b * 4))); W[id % W.length].postMessage({ id, sky: 1, P, rays: 64, far: 12 }); } await Promise.all(jobs);
    for (let turn = 0; turn < 12; turn++) { const was = out.slice(); let left = 0; for (let k = 0; k < c; k++) for (let j = 0; j < b; j++) for (let i = 0; i < a; i++) { const q = 4 * ((k * b + j) * a + i); if (was[q]) continue; const s = [0, 0, 0, 0]; let w = 0; for (const [x, y, z] of [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]]) { const I = i + x, J = j + y, Z = k + z; if (I < 0 || J < 0 || Z < 0 || I >= a || J >= b || Z >= c) continue; const o = 4 * ((Z * b + J) * a + I); if (!was[o]) continue; w++; for (let e = 0; e < 4; e++) s[e] += was[o + e]; } if (w) for (let e = 0; e < 4; e++) out[q + e] = Math.max(e ? 0 : 1, Math.round(s[e] / w)); else left++; } if (!left) break; }
    light = out; writeFileSync(skyFile, serialize(light)); } say('light inside the watch: 64 x 64 x 18 places');
  await Promise.all(W.map(w => w.terminate()));

  // -------------------------------------------------------------- write
  const CLASS = m => /^(nickel_striped|nickel_perlage)$/.test(m) ? 1 : /^(dial_enamel|dial_ink|lume|wood|leather|felt|rubber|engraving_ink|shellac)$/.test(m) ? 2 : /^ruby/.test(m) ? 3 : /^(oil|grease|glass)$/.test(m) ? 4 : 0;
  const blowup = { pieces: pieces.map(() => ({})), about: {} };
  const outs = []; for (const [file, levels] of [[0], [1, 2].filter(l => l <= +(process.env.PACK_TO || 2))].entries()) outs.push(await write(levels, file)); async function write(levels, file) {
    const chunks = []; let at = 0; const put = u => { const r = [at, u.length]; chunks.push(Buffer.from(u)); at += u.length; return r; }, head = { levels: [] }; const near = (k, v) => typeof v === 'number' ? +v.toFixed(5) : v; if (!file) Object.assign(head, { mats, patches: patches.map(p => p.map((v, i) => i > 0 && i < 5 ? +v.toFixed(4) : v)), pose: POSE, arbors: Object.fromEntries(Object.entries(ARB).map(([k, v]) => [k, v.slice(0, 2)])), kinds: kinds.map(K => ({ sub: K.sub, name: K.name, c: K.c.map(v => +v.toFixed(4)), mat: K.meta.material, clear: solid(K) ? 0 : 1, ...(/^(ruby|glass)/.test(mats[K.m[0]]) || /^ruby/.test(mats[K.m[K.m.length - 1]]) ? { body: bodyOf(K) } : {}) })), pieces: pieces.map((p, i) => ({ k: p.kind, i: p.index, at: p.at.map(v => +v.toFixed(7)), m: p.moves, ...(p.blow.some(v => v) ? { blow: p.blow } : {}), ...blowup.pieces[i] })), apart: blowup.about });
    for (const l of levels) {
      const ks = kinds.map((K, k) => lv[l][k]), P = [], N = [], A = [], I = [], R = []; let nv = 0, ni = 0;
      ks.forEach((M, k) => { if (!M) return; const n = M.patch.length, lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let i = 0; i < 3 * n; i++) { lo[i % 3] = Math.min(lo[i % 3], M.P[i]); hi[i % 3] = Math.max(hi[i % 3], M.P[i]); } const ext = Math.max(...hi.map((v, i) => v - lo[i])), s = Math.max(ext / 65500, LV[l].e * (kinds[k].sub === 'bench' ? 3 : 1) / (l ? 3.5 : 4));
        const cls = []; for (let i = 0; i < M.I.length; i += 3) cls.push(CLASS(mats[patches[M.patch[M.I[i]]][0]])); const J = [], ranges = [];
        for (let c = 0; c < 5; c++) { const T = []; for (let i = 0; i < cls.length; i++) if (cls[i] === c) T.push(M.I[3 * i], M.I[3 * i + 1], M.I[3 * i + 2]); if (T.length) { ranges.push(c, T.length); J.push(T); } }
        // points and triangles in the order they code best, each class on its own so that a draw is one run
        const map = new Int32Array(n).fill(-1); let m = 0; const X = []; for (const T of J) { const loc = new Map(), back = [], U = new Uint32Array(T.length); T.forEach((v, i) => { let q = loc.get(v); if (q === undefined) { loc.set(v, q = back.length); back.push(v); } U[i] = q; }); const [re, un] = Enc.reorderMesh(U, true, true), put_ = new Array(un); back.forEach((v, i) => { put_[re[i]] = v; }); X.push(...put_); for (const v of U) I.push(v + nv + m); m += un; }
        for (const v of X) { for (let c = 0; c < 3; c++) P.push(Math.round((M.P[3 * v + c] - lo[c]) / s)); P.push(M.patch[v]); N.push(M.N[3 * v], M.N[3 * v + 1], M.N[3 * v + 2], 0); const q = l ? 12 : 17; A.push(Math.round(M.ao[2 * v] / q), Math.round(M.ao[2 * v + 1] / q), 0, 0); }
        R.push([k, nv, m, ni, ...ranges]); R.at(-1).box = [lo, s]; nv += m; ni += M.I.length; });
      const pp = new Uint16Array(P), nn = oct(new Float32Array(N), l ? 10 : 9), aa = new Uint8Array(A), ii = new Uint32Array(I);
      const e = { l, err: +LV[l].e, nv, ni, runs: R.map(r => [...r]), errs: R.map(r => +Math.min(lv[l][r[0]].err, LV[l].e * 3).toFixed(5)), box: R.map(r => [...r.box[0].map(v => +v.toFixed(5)), +r.box[1].toFixed(7)]), pos: put(Enc.encodeGltfBuffer(new Uint8Array(pp.buffer), nv, 8, 'ATTRIBUTES')), nor: put(Enc.encodeGltfBuffer(new Uint8Array(nn.buffer), nv, 4, 'ATTRIBUTES')), q: l ? 12 : 17, ao: put(Enc.encodeGltfBuffer(aa, nv, 4, 'ATTRIBUTES')), idx: put(Enc.encodeGltfBuffer(new Uint8Array(ii.buffer), ni, 4, 'TRIANGLES')) };
      head.levels.push(e); say(`level ${l}: ${nv} points, ${ni / 3} triangles of ${R.length} kinds; places ${(e.pos[1] / 1024) | 0} kB, normals ${(e.nor[1] / 1024) | 0}, openness ${(e.ao[1] / 1024) | 0}, triangles ${(e.idx[1] / 1024) | 0} kB before deflate`);
    }
    if (!file) { const L = new Uint8Array(light.length), m = light.length / 4; for (let i = 0; i < m; i++) for (let c = 0; c < 4; c++) L[c * m + i] = light[4 * i + c] >> 2; for (let c = 0; c < 4; c++) for (let i = m - 1; i > 0; i--) L[c * m + i] = L[c * m + i] - L[c * m + i - 1] & 255; head.sky = { ...SK, at: put(L) }; const S = await shapes(); head.spring = { n: S.n, m: S.m, height: S.height, thickness: S.thickness, at: put(new Uint8Array(Int16Array.from(S.data, v => Math.round(v * 6000)).buffer)) }; }
    const h = Buffer.from(JSON.stringify(head, near)), n = Buffer.alloc(4); const pad = Buffer.alloc((4 - (4 + h.length) % 4) % 4, 32); n.writeUInt32LE(h.length + pad.length); let z = gzipSync(Buffer.concat([n, h, pad, ...chunks]), { level: 9 }); if (!file && existsSync(join(CREW, 'order.json'))) z = (await (await import('./apart.mjs')).ways(z, json(join(ROOT, 'build.json')), json(join(CREW, 'order.json')))).z; const f = join(OUT, file ? 'fine.bin' : 'coarse.bin'); writeFileSync(f, z); say(`${f.slice(ROOT.length + 1)} ${(z.length / 1e6).toFixed(3)} MB (words ${(h.length / 1024) | 0} kB before deflate)`); return z.length;
  }
  // the table: triangles, largest error, and from which eye distance on each level is good for half a pixel
  const px = (h, fov) => 2 * Math.tan(fov * Math.PI / 360) / h; for (let l = 0; l < 3; l++) { if (!lv[l].some(Boolean)) continue; const E = lv[l].map((m, k) => m ? { n: kinds[k].name, e: m.err, most: m.most, bench: kinds[k].sub === 'bench' } : null).filter(Boolean), w = E.filter(e => !e.bench && !/^(grease|oil)/.test(e.n)).sort((a, b) => b.e - a.e), e = w[0]?.e || 0, p99 = w[Math.floor(w.length * .02)]?.e || 0; say(`level ${l}: asked ${LV[l].e * 1000} um, 97 of 100 points nearer than ${(e * 1000).toFixed(1)} um on the worst kinds (${w.slice(0, 4).map(x => `${x.n} ${(x.e * 1000).toFixed(1)}`).join(', ')}), 98 of 100 kinds under ${(p99 * 1000).toFixed(1)} um; half a pixel at 1800 lines and 30 degrees from ${(LV[l].e / px(1800, 30) * 2).toFixed(1)} mm on`); }
  say(`together ${(outs.reduce((a, b) => a + b) / 1e6).toFixed(3)} MB`);
}
async function shapes() {      // the hairspring solved at 13 angles of the balance, as page/build.mjs does it
  const { build } = await import('esbuild'), r = await build({ bundle: true, write: false, format: 'esm', target: 'es2022', alias: { '#hairspring': join(ROOT, 'engine/hairspring.js') }, entryPoints: [join(ROOT, 'page/src/spring_shapes.js')] }), { springShapes } = await import('data:text/javascript;base64,' + Buffer.from(r.outputFiles[0].text).toString('base64')); return springShapes(json(join(ROOT, 'build/params.json')), { gap: .011, n: 13 });
}
function bodyOf(K) {      // what a clear body is to a ray inside it: [1, r, z0, z1, hole, top c, top R, top r, low c, low R, low r] about its axis, or [2, planes]
  const n = K.m.length, c = K.c; let r = 0, h = 1e9, z0 = 1e9, z1 = -1e9; const Q = []; for (let v = 0; v < n; v++) { const R = Math.hypot(K.P[3 * v] - c[0], K.P[3 * v + 1] - c[1]), z = K.P[3 * v + 2]; Q.push([R, z, K.N[3 * v + 2]]); r = Math.max(r, R); h = Math.min(h, R); z0 = Math.min(z0, z); z1 = Math.max(z1, z); }
  let area = 0, side = 0; const P = []; for (let i = 0; i < K.I.length; i += 3) { const [a, b, d] = [K.I[i], K.I[i + 1], K.I[i + 2]].map(v => [K.P[3 * v], K.P[3 * v + 1], K.P[3 * v + 2]]), u = b.map((x, k) => x - a[k]), w = d.map((x, k) => x - a[k]), N = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]], l = Math.hypot(...N); if (l < 1e-12) continue; const m = N.map(x => x / l), e = m[0] * a[0] + m[1] * a[1] + m[2] * a[2]; area += l; const q = P.find(q => q[0] * m[0] + q[1] * m[1] + q[2] * m[2] > .999 && Math.abs(q[3] - e) < .004); if (q) q[4] += l; else P.push([...m, e, l]); if (Math.abs(m[2]) < .3) { const R = a.map((x, k) => (x + b[k] + d[k]) / 3), rr = Math.hypot(R[0] - c[0], R[1] - c[1]); if (Math.abs(rr - r) < .05 * r && (m[0] * (R[0] - c[0]) + m[1] * (R[1] - c[1])) / rr > .98) side += l; } }
  P.sort((a, b) => b[4] - a[4]); const big = P.filter(p => p[4] > area * .004).slice(0, 12), cover = big.reduce((a, p) => a + p[4], 0) / area; const round = side / area;
  if (cover <= .9 && round < .1) { const H = []; for (const p of P) { const q = H.find(q => q[0] * p[0] + q[1] * p[1] + q[2] * p[2] > .90); if (q) { q[4] += p[4]; q[3] = Math.max(q[3], q[0] * 0 + p[3]); } else if (H.length < 12) H.push(p.slice()); } return { t: 2, p: H.map(p => p.slice(0, 4)) }; }      // round, but not about its own axis: a few planes round it
  if (cover > .9) return { t: 2, p: big.map(p => p.slice(0, 4)), cover, round };
  const ball = s => { const A = Q.filter(([R, z, nz]) => nz * s > .12 && nz * s < .9995 && R < r * .93 && Math.abs(z - (s > 0 ? z1 : z0)) > 1e-4 && (z - (z0 + z1) / 2) * s > -(z1 - z0) * .35); if (A.length < 24) return [0, 0, 0]; let sx = 0, sy = 0, sxx = 0, sxy = 0; for (const [R, z] of A) { const y = R * R + z * z; sx += z; sy += y; sxx += z * z; sxy += z * y; } const m = A.length, k = (m * sxy - sx * sy) / (m * sxx - sx * sx), b = (sy - k * sx) / m, C = k / 2, RR = Math.sqrt(Math.max(b + C * C, 0)); let e = 0, rm = 0; for (const [R, z] of A) { e = Math.max(e, Math.abs(Math.hypot(R, z - C) - RR)); rm = Math.max(rm, R); } return [C, (C - (s > 0 ? z1 : z0)) * s > 0 ? RR : -RR, rm, e]; };
  return { t: 1, r, z0, z1, h: h < .002 ? 0 : h, top: ball(1), low: ball(-1), cover, round };
}
function oct(N, bits) { const n = N.length / 4, o = new Int16Array(n * 2), m = (1 << (bits - 1)) - 1; for (let i = 0; i < n; i++) { let x = N[4 * i], y = N[4 * i + 1], z = N[4 * i + 2]; const s = Math.abs(x) + Math.abs(y) + Math.abs(z) || 1; x /= s; y /= s; z /= s; if (z < 0) { const a = (1 - Math.abs(y)) * (x >= 0 ? 1 : -1), b = (1 - Math.abs(x)) * (y >= 0 ? 1 : -1); x = a; y = b; } o[2 * i] = Math.round(x * m); o[2 * i + 1] = Math.round(y * m); } return o; }
function deviation(K, M) {       // the largest distance from 500 points of the original to the simplified surface, mm
  const n = K.patch.length, step = Math.max(1, Math.floor(n / 500)), T = M.I, P = M.P, m = T.length / 3, B = new Float32Array(m * 6); const D = [];
  for (let i = 0; i < m; i++) for (let c = 0; c < 3; c++) { const x = P[3 * T[3 * i] + c], y = P[3 * T[3 * i + 1] + c], z = P[3 * T[3 * i + 2] + c]; B[6 * i + c] = Math.min(x, y, z); B[6 * i + 3 + c] = Math.max(x, y, z); }
  for (let v = 0; v < n; v += step) { const p = [K.P[3 * v], K.P[3 * v + 1], K.P[3 * v + 2]]; let best = 1; for (let i = 0; i < m && best > 1e-11; i++) { const o = 6 * i, dx = Math.max(B[o] - p[0], p[0] - B[o + 3], 0), dy = Math.max(B[o + 1] - p[1], p[1] - B[o + 4], 0), dz = Math.max(B[o + 2] - p[2], p[2] - B[o + 5], 0); if (dx * dx + dy * dy + dz * dz >= best) continue; const d = toTri(p, P, T[3 * i], T[3 * i + 1], T[3 * i + 2]); if (d < best) best = d; } D.push(Math.sqrt(best)); }
  D.sort((a, b) => a - b); return [D[Math.floor((D.length - 1) * .97)], D.at(-1)];
}
function toTri(p, P, a, b, c) { const A = [P[3 * a], P[3 * a + 1], P[3 * a + 2]], ab = [P[3 * b] - A[0], P[3 * b + 1] - A[1], P[3 * b + 2] - A[2]], ac = [P[3 * c] - A[0], P[3 * c + 1] - A[1], P[3 * c + 2] - A[2]], ap = [p[0] - A[0], p[1] - A[1], p[2] - A[2]], dot = (u, v) => u[0] * v[0] + u[1] * v[1] + u[2] * v[2], at = (s, t) => { const x = ap[0] - ab[0] * s - ac[0] * t, y = ap[1] - ab[1] * s - ac[1] * t, z = ap[2] - ab[2] * s - ac[2] * t; return x * x + y * y + z * z; };
  const d1 = dot(ab, ap), d2 = dot(ac, ap); if (d1 <= 0 && d2 <= 0) return at(0, 0); const bb = dot(ab, ab), bc = dot(ab, ac), cc = dot(ac, ac), d3 = d1 - bb, d4 = d2 - bc; if (d3 >= 0 && d4 <= d3) return at(1, 0); const vc = d1 * d4 - d3 * d2; if (vc <= 0 && d1 >= 0 && d3 <= 0) return at(d1 / (d1 - d3), 0); const d5 = d1 - bc, d6 = d2 - cc; if (d6 >= 0 && d5 <= d6) return at(0, 1); const vb = d5 * d2 - d1 * d6; if (vb <= 0 && d2 >= 0 && d6 <= 0) return at(0, d2 / (d2 - d6)); const va = d3 * d6 - d5 * d4; if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) { const w = (d4 - d3) / ((d4 - d3) + (d5 - d6)); return at(1 - w, w); } const q = 1 / (va + vb + vc); return at(vb * q, vc * q); }
void statSync;
