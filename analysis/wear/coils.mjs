// How much the strip is bent and unbent, coil by coil, from the live mainspring. Prints JSON: strain range on its surface for our watch and for the
// spring that was run to breaking in EP 2447387 A1 (1.18 x 0.115 x 455 mm on a 2.40 core; its barrel bore is not given, 10.6 mm ASSUMED).
import fs from 'node:fs';
import { makeMainspring } from '../../engine/mainspring.js';
const elements = Number(process.argv[2] ?? 220);      // pieces of strip; the check doubles it
const root = new URL('../../', import.meta.url), P = JSON.parse(fs.readFileSync(new URL('build/params.json', root)));
const range = (m, h, t0, t1) => { const a = m.coils(t0), b = m.coils(t1); let top = 0, at = 0, tight = Infinity; for (let i = 0; i < a.length; i++) { const d = Math.abs(1 / a[i] - 1 / b[i]) * h / 2; if (d > top) { top = d; at = i / a.length; } tight = Math.min(tight, a[i], b[i]); } return { range: top, at_share_of_length: at, tightest: h / 2 / tight }; };
const ours = makeMainspring(P, { elements }), M = P.mainspring, h = M.thickness, day = 24 / (P.train.barrel / P.train.centre_pinion);
const test = makeMainspring({ mainspring: { length: 455, thickness: 0.115, width: 1.18, barrel_bore: 10.6, arbor_core_diameter: 2.40, young: 210 } }, { yield_MPa: 2400, elements });
console.log(JSON.stringify({ turns: ours.turns, torque_full: ours.torque(ours.turns), day_turns: day, full: range(ours, h, 0, ours.turns), daily: range(ours, h, ours.turns - day, ours.turns), test: range(test, 0.115, test.turns * 0.1, test.turns * 0.9), test_turns: test.turns }));
