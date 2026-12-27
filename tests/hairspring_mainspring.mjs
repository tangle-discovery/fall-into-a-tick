// The two springs keep their promises. node tests/hairspring_mainspring.mjs
import { readFileSync } from 'node:fs';
import { makeHairspring, freePeriod } from '../engine/hairspring.js';
import { makeMainspring, hoursPerBarrelTurn } from '../engine/mainspring.js';
const P = JSON.parse(readFileSync(new URL('../build/params.json', import.meta.url))), D = Math.PI / 180; let bad = 0;
const ok = (what, value, pass) => { console.log((pass ? 'ok   ' : 'FAIL ') + what + ': ' + value); if (!pass) bad++; };
const s = makeHairspring(P), t = s.table(), T = freePeriod(t, 270 * D).period, w = [3, -9, 0];
ok('free period at 270 deg closes the beat, relative error', (T * s.beat_hz - 1).toExponential(1), Math.abs(T * s.beat_hz - 1) < 1e-6);
let e = 0; for (const a of [-300, -90, 5, 120, 280]) { const h = 1e-3, x = a * D; e = Math.max(e, Math.abs(-(s.solve(x + h, w).energy_J - s.solve(x - h, w).energy_J) / 2 / h / s.solve(x, w).torque_Nm - 1)); }
ok('torque is the slope of the energy, worst relative error', e.toExponential(1), e < 1e-5);
const b = makeHairspring(P, { bend: { at: 0.6, mm: 0.01 } }).bend; ok('a 0.01 mm bend moves the wire by, mm', b.moved_mm.toFixed(5), Math.abs(b.moved_mm - 0.01) < 1e-6);
const drawn = 44; ok('wire thickness by the beat, um (ETA drawing 44 +/- 2, not tuned to it)', (s.thickness_m * 1e6).toFixed(1), Math.abs(s.thickness_m * 1e6 - drawn) < 2);
const far = s.table({ thetaMax: 330 * D }).touch, close = makeHairspring(P, { bend: { at: 0.85, mm: 0.2 } }).table({ thetaMax: 330 * D }).touch; ok('healthy coils stay clear to 330 deg, a 0.2 mm bend makes them touch at, deg', far + ', ' + (close?.theta / D).toFixed(0), far === null && close !== null);
{ // against brute force: every point of one coil to every piece of the next
  const q = s.points(-270 * D, null, 16), g = s.solve(-270 * D).coil_gap.gap_m; let b = 1;
  for (let i = 0; i < q.length; i += 2) for (let j = i + 128; j < q.length - 1; j++) { const [ax, ay] = q[j], dx = q[j + 1][0] - ax, dy = q[j + 1][1] - ay, u = Math.max(0, Math.min(1, ((q[i][0] - ax) * dx + (q[i][1] - ay) * dy) / (dx * dx + dy * dy))); b = Math.min(b, Math.hypot(ax + u * dx - q[i][0], ay + u * dy - q[i][1])); }
  ok('smallest gap between coils at -270 deg, um: solver, brute force', (g * 1e6).toFixed(1) + ', ' + ((b - s.thickness_m) * 1e6).toFixed(1), Math.abs(g - b + s.thickness_m) < 3e-6); }
{ const o = 270 * D, r = k => 86400 * (0.4 / freePeriod(makeHairspring(P, k ? { stuck: { turn: k } } : {}).table({ thetaMax: 300 * D }), o).period - 1) / 60, a = r(0), v = r(12) - a, l = 2 * Math.PI * 3.6e-3 / s.length_m;
  ok('outer coils stuck together: gains, min/day (by the lost length ' + (720 * l / (1 - l)).toFixed(0) + ')', v.toFixed(0), v > 60 && v < 130); }
const m = makeMainspring(P), h = hoursPerBarrelTurn(P.train), half = m.torque(m.turns - 0.5), day = m.torque(m.turns - 24 / h), M = P.mainspring;
let e10 = 0; while (e10 < m.turns && m.torque(e10) < half / 2) e10 += 0.01;
ok('tuned: torque half a turn down, N mm', half.toFixed(2), Math.abs(half - M.torque_half_turn_let_down_max) < 0.02);
console.log(`     strength that takes, MPa: ${m.yield_MPa.toFixed(0)}`);
// The next two are predictions held against ETA. They are printed, not enforced: a miss belongs in the report.
for (const [from, q] of [['full wind', day], ['half a turn down', m.torque(m.turns - 0.5 - 24 / h)]]) console.log(`     predicted torque after 24 h, counted from ${from}: ${q.toFixed(2)} N mm, ETA asks at least ${M.torque_24h_min} and does not say from where: ${q >= M.torque_24h_min ? 'met' : 'MISSED by ' + ((1 - q / M.torque_24h_min) * 100).toFixed(1) + ' %'}`);
console.log(`     turns ${m.turns.toFixed(2)}, spent after ${(m.turns * h).toFixed(1)} h, torque down to half after ${((m.turns - e10) * h).toFixed(1)} h, at 46 h ${m.torque(Math.max(0, m.turns - 46 / h)).toFixed(2)} N mm, energy ${m.energy().toFixed(3)} J`);
for (const [l, k] of [[440, .165], [440, .155], [530, .175], [530, .155]]) { const q = makeMainspring({ ...P, mainspring: { ...M, length: l, thickness: k } }); console.log(`     if the strip were ${k} x ${l}: 24 h ${q.torque(q.turns - 24 / h).toFixed(2)}, 46 h ${q.torque(Math.max(0, q.turns - 46 / h)).toFixed(2)} N mm, strength ${q.yield_MPa.toFixed(0)} MPa`); }
process.exit(bad ? 1 : 0);
