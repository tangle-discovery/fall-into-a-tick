// Pivots and air: limits that must hold, and the numbers a reader can check by hand. node tests/hairspring_positions.mjs
import { readFileSync } from 'node:fs';
import { makePositions, oilViscosity, pivotFriction, airDrag, POSITIONS } from '../engine/positions.js';
import { makeHairspring } from '../engine/hairspring.js';
const P = JSON.parse(readFileSync(new URL('../build/params.json', import.meta.url))); let bad = 0;
const ok = (w, v, p) => { console.log((p ? 'ok   ' : 'FAIL ') + w + ': ' + v); if (!p) bad++; };
const nu20 = oilViscosity(20) / 907 * 1e6; ok('9010 at 20 C from the 0 and 40 C points, mm2/s (maker prints 150)', nu20.toFixed(0), Math.abs(nu20 / 150 - 1) < 0.05);
const m = makePositions(P), s = makeHairspring(P), W = P.balance.mass * 1e-6 * 9.80665, w = 2 * Math.PI * 2.5;
const hang = m.pivot(POSITIONS.crown_up).torque_Nm, hand = m.info.mu * W * P.balance.pivot_diameter / 2 * 1e-3; ok('hanging, no spring: mu W r by hand, relative', (hang / hand).toFixed(4), Math.abs(hang / hand - 1) < 0.01);
ok('no gravity and no spring: no friction', m.pivot([0, 0, 0]).torque_Nm, m.pivot([0, 0, 0]).torque_Nm === 0);
ok('air always brakes', airDrag(50, P) < 0 && airDrag(-50, P) > 0, airDrag(50, P) < 0 && airDrag(-50, P) > 0);
const f = m.fast, o = 60, lin = (f.air_linear + f.air_square * o) * o; ok('two constants against the full air law at 60 rad/s, relative', (lin / -airDrag(o, P)).toFixed(3), Math.abs(lin / -airDrag(o, P) - 1) < 0.03);
const cold = makePositions(P, { temperature: 0 }).info, old = makePositions(P, { oilYears: 10 }).info; ok('friction rises as the oil goes: mu new, 10 years', m.info.mu.toFixed(3) + ', ' + old.mu.toFixed(3), old.mu > m.info.mu);
// energy lost in one swing to and fro at 270 degrees, by position, the spring's push included
console.log('\nper period at 270 deg, nJ       pivots    of which spring push   oil shear   air      Q of the free balance');
const A = 270 * Math.PI / 180, k = P.balance.inertia * 1e-10 * w * w, n = 48;
for (const [name, g] of Object.entries(POSITIONS)) { const t = s.table({ gravity: g, n: 61 }); let piv = 0, own = 0, vis = 0, air = 0;
  for (let i = 0; i < 4 * n; i++) { const u = 2 * Math.PI * (i + 0.5) / (4 * n), th = A * Math.sin(u), om = A * w * Math.cos(u), dt = 1 / 2.5 / (4 * n); piv += m.pivot(g, t.force(th)).torque_Nm * Math.abs(om) * dt; own += m.pivot(g).torque_Nm * Math.abs(om) * dt; vis += f.viscous * om * om * dt; air -= m.air(om) * om * dt; }
  console.log(name.padEnd(28), (piv * 1e9).toFixed(2).padStart(9), ((piv - own) * 1e9).toFixed(2).padStart(16), (vis * 1e9).toFixed(3).padStart(18), (air * 1e9).toFixed(2).padStart(9), (2 * Math.PI * k * A * A / 2 / (piv + vis + air)).toFixed(0).padStart(8)); }
console.log('\n' + JSON.stringify({ ...m.info, ...f, air_inertia_share: f.air_inertia_kgm2 / (P.balance.inertia * 1e-10) }, (q, v) => typeof v === 'number' ? +v.toPrecision(4) : v)); console.log('at 0 C: film nm', cold.film_nm.toFixed(2), 'lambda', cold.lambda.toFixed(3), 'viscosity', cold.viscosity_Pas.toFixed(3));
process.exit(bad ? 1 : 0);
