#!/usr/bin/env node
// Is the fall a real path through the real movement? Walks it in 600 steps and measures the distance from the eye to every part of
// build/movement.glb, with the lever on both bankings and the balance turned through a full circle. Fails if the eye touches metal.
import { readFileSync } from 'node:fs';
import { Vector3 } from 'three';
import { S } from './solid.mjs';
import { makePath, stations, eyeDistance, depthOf } from '../src/fall.js';
const L = S.layout, P = L.positions, r2 = (a, x, y) => [x * Math.cos(a) - y * Math.sin(a), x * Math.sin(a) + y * Math.cos(a)], mv = (x, y) => { const [a, b] = r2(L.angle, x, y); return [a + P.pallet[0], b + P.pallet[1]]; }, e = S.stones.entry;
const stone = { o: mv(...e.o), t: r2(L.angle, ...e.t), n: r2(L.angle, ...e.n), w: e.w }, BANK = .096;
const G = JSON.parse(readFileSync(new URL('../../build/geometry.json', import.meta.url))).escapement.stones.entry, [f0, f1] = G.locking_face, fl = Math.hypot(f1[0] - f0[0], f1[1] - f0[1]), lock = { o: mv(...f0), s: r2(L.angle, (f1[0] - f0[0]) / fl, (f1[1] - f0[1]) / fl), n: r2(L.angle, ...G.normal_locking), l: fl };
const tris = S.parts.map(p => { const Q = p.geometry.attributes.position.array, I = p.geometry.index.array, lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let i = 0; i < Q.length; i++) { lo[i % 3] = Math.min(lo[i % 3], Q[i]); hi[i % 3] = Math.max(hi[i % 3], Q[i]); } return { ...p, Q, I, lo, hi }; });
const dist = (x, y, z, Q, a, b, c) => { // point to triangle, squared (Ericson, Real-Time Collision Detection, 5.1.5)
  const ax = Q[a], ay = Q[a + 1], az = Q[a + 2], ux = Q[b] - ax, uy = Q[b + 1] - ay, uz = Q[b + 2] - az, vx = Q[c] - ax, vy = Q[c + 1] - ay, vz = Q[c + 2] - az, px = x - ax, py = y - ay, pz = z - az;
  const d1 = ux * px + uy * py + uz * pz, d2 = vx * px + vy * py + vz * pz, uu = ux * ux + uy * uy + uz * uz, uv = ux * vx + uy * vy + uz * vz, vv = vx * vx + vy * vy + vz * vz, D = uu * vv - uv * uv; let s = (vv * d1 - uv * d2) / D, t = (uu * d2 - uv * d1) / D; const at = (s, t) => (px - s * ux - t * vx) ** 2 + (py - s * uy - t * vy) ** 2 + (pz - s * uz - t * vz) ** 2, k = v => Math.min(1, Math.max(0, v));
  if (s >= 0 && t >= 0 && s + t <= 1) return at(s, t); const q = k((d2 - d1 + uu - uv) / (uu - 2 * uv + vv)); return Math.min(at(k(d1 / uu), 0), at(0, k(d2 / vv)), at(1 - q, q)); };
const TURN = { balance: 24, escape: 4 }; let bad = 0;
for (const portrait of [false, true]) {
  const path = stations({ ...L, stone, lock, portrait }), at = makePath(path, portrait), out = []; const N = 600;
  for (let i = 0; i <= N; i++) { const d = i / N, c = at(d, portrait ? .55 : 1.93), E = c.eye, Lm = eyeDistance(d), ride = Math.min(1, Math.max(0, (d - .72) / .18)), sm = ride * ride * (3 - 2 * ride); let best = 1e9, who = '';
    for (const phi of [-BANK, BANK]) { let [x, y] = r2(phi * sm, E.x - P.pallet[0], E.y - P.pallet[1]); x += P.pallet[0]; y += P.pallet[1];
      for (const p of tris) { const n = TURN[p.rotor] || 1; for (let k = 0; k < n; k++) { const a = p.rotor === 'balance' ? k / n * 2 * Math.PI / 3 : p.rotor === 'escape' ? k / n * 2 * Math.PI / 15 : p.rotor === 'lever' ? phi : 0, [X, Y] = r2(-a, x - p.at[0], y - p.at[1]), Z = E.z - p.at[2];
          const bx = Math.max(p.lo[0] - X, 0, X - p.hi[0]), by = Math.max(p.lo[1] - Y, 0, Y - p.hi[1]), bz = Math.max(p.lo[2] - Z, 0, Z - p.hi[2]); if (Math.hypot(bx, by, bz) >= best) continue;
          let m = best * best; for (let j = 0; j < p.I.length; j += 3) { const q = dist(X, Y, Z, p.Q, 3 * p.I[j], 3 * p.I[j + 1], 3 * p.I[j + 2]); if (q < m) m = q; } if (m < best * best) { best = Math.sqrt(m); who = p.id; } } } }
    out.push({ d, L: Lm, clear: best, who }); }
  const worst = out.reduce((a, b) => b.clear / b.L < a.clear / a.L ? b : a), near = out.reduce((a, b) => b.clear < a.clear ? b : a);
  console.log(`${portrait ? 'tall' : 'wide'} screen: closest ${(near.clear * 1000).toFixed(0)} um to ${near.who} at depth ${near.d.toFixed(3)} (eye ${(near.L * 1000).toFixed(0)} um); tightest for its size ${(worst.clear / worst.L).toFixed(2)} of the eye distance, ${worst.who}, depth ${worst.d.toFixed(3)}`);
  if (process.argv.includes('-v')) for (let i = 120; i <= N; i += 12) console.log(`  ${out[i].d.toFixed(2)}  L ${out[i].L.toFixed(3)}  clear ${out[i].clear.toFixed(3)}  ${out[i].who}`);
  if (near.clear < .012) { bad = 1; console.error('  the eye touches the watch'); }
}
void Vector3; void depthOf; process.exit(bad);
