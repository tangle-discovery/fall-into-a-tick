#!/usr/bin/env node
// Is there something to read all the way down? At twelve depths between 3 and 0.1 mm of eye distance, on both screens: the share of the
// frame that the largest single part takes. Fails if any part but the ruby takes more than 45 percent, or if no part of the
// escapement is in sight.   node tools/frame_check.mjs [picture.ppm]
import { readFileSync, writeFileSync } from 'node:fs';
import { S } from './solid.mjs';
import { view } from './raycast.mjs';
import { makePath, stations, depthOf, eyeDistance } from '../src/fall.js';
const L = S.layout, P = L.positions, r2 = (a, x, y) => [x * Math.cos(a) - y * Math.sin(a), x * Math.sin(a) + y * Math.cos(a)], mv = (x, y) => { const [a, b] = r2(L.angle, x, y); return [a + P.pallet[0], b + P.pallet[1]]; }, e = S.stones.entry;
const G = JSON.parse(readFileSync(new URL('../../build/geometry.json', import.meta.url))).escapement.stones.entry, [f0, f1] = G.locking_face, l = Math.hypot(f1[0] - f0[0], f1[1] - f0[1]);
const lock = { o: mv(...f0), s: r2(L.angle, (f1[0] - f0[0]) / l, (f1[1] - f0[1]) / l), n: r2(L.angle, ...G.normal_locking), l }, stone = { o: mv(...e.o), t: r2(L.angle, ...e.t), n: r2(L.angle, ...e.n), w: e.w };
const D = Array.from({ length: 12 }, (_, i) => depthOf(3) + (depthOf(.1) - depthOf(3)) * i / 11), ESC = /^(pallet_stone|pallet_fork|escape_wheel|impulse_jewel)/, LIMIT = .45; let bad = 0; const shots = [];
console.log('eye        wide screen                                   tall screen');
const cell = {}; for (const tall of [false, true]) { const at = makePath(stations({ ...L, stone, lock, portrait: tall }), tall), [w, h] = tall ? [78, 142] : [146, 76], A = tall ? 390 / 712 : 1440 / 746;
  for (const d of D) { const c = at(d, A), v = c.fov * Math.PI / 360, cam = { eye: c.eye.toArray(), target: c.target.toArray(), up: c.up.toArray(), fov: (A > 1 ? 2 * Math.atan(Math.tan(v) * A) : 2 * v) * 180 / Math.PI }, n = view(cam, w, h), a = Object.entries(n).map(([k, v]) => [k, v / w / h]).sort((a, b) => b[1] - a[1]), esc = a.filter(([k]) => ESC.test(k)).reduce((s, [, v]) => s + v, 0), top = a.find(([k]) => !/stone|jewel/.test(k)); shots.push([cam, w, h]);
    const ok = top[1] <= LIMIT && esc >= .04; if (!ok) bad = 1; (cell[d] ||= []).push(`${ok ? ' ' : '!'} ${top[0].padEnd(18)} ${(top[1] * 100).toFixed(0).padStart(3)} %  escapement ${(esc * 100).toFixed(0).padStart(2)} %`); } }
for (const d of D) console.log(`${eyeDistance(d) >= 1 ? eyeDistance(d).toFixed(1) + ' mm' : (eyeDistance(d) * 1000).toFixed(0) + ' um'}`.padEnd(9), cell[d].join('   '));
if (process.argv[2]) { const W = 12 * 150, H = 230, buf = new Uint8Array(W * H * 3).fill(70); shots.forEach(([c, w, h], i) => view(c, w, h, buf, (i % 12) * 150, i < 12 ? 0 : 82, W)); writeFileSync(process.argv[2], Buffer.concat([Buffer.from(`P6 ${W} ${H} 255\n`), Buffer.from(buf)])); }
console.log(bad ? 'FAIL: one part fills the frame, or nothing of the escapement is in it' : 'PASS: no part but the ruby takes more than 45 % of the frame'); process.exit(bad);
