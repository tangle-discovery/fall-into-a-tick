// Temperature and air pressure through the live engine, as the chronometer test does it: 8, 23 and 38 C, and 900 to 1050 hPa.
//     node tolerances/climate.mjs        under a minute; writes climate.csv and climate.json
// What the engine knows: the wire's stiffness and length, the balance growing, the oils thinning, the air thinning. How stiff the wire gets with
// heat is ASSUMED in hairspring.js (thermoelastic): no figure for Nivarox 2 is on file. So the split is shown: oil and air alone, then the wire.
import fs from 'node:fs';
import { createEngine } from '../engine/engine.js';
import { makePositions } from '../engine/positions.js';
import { HAIRSPRING_DEFAULTS } from '../engine/hairspring.js';
const root = new URL('../', import.meta.url), read = f => JSON.parse(fs.readFileSync(new URL(f, root))), P = read('build/params.json'), G = read('build/geometry.json'), t0 = Date.now(), sim = createEngine(P, G), rows = [];
const LY = [0, 0, 9.80665], HANG = [0, -9.80665, 0], go = (o, what) => { sim.set(o); sim.reset(300); const r = sim.settle({ seconds: 3 }); const row = { what, ...o, rate: r.rate_s_per_day, swing: r.amplitude_deg }; rows.push(row); return row; };
for (const [name, gravity] of [['lying', LY], ['hanging', HANG]]) {
  for (const T of [8, 23, 38]) go({ temperature: T, pressure_hPa: 1013.25, gravity }, `${name}, ${T} C`);
  for (const p of [900, 1050]) go({ temperature: 23, pressure_hPa: p, gravity }, `${name}, ${p} hPa`);
}
const at = w => rows.find(r => r.what === w), slope = (n, a, b, d) => (at(`${n}, ${b}`).rate - at(`${n}, ${a}`).rate) / d;
// by hand
const val = x => x && typeof x === 'object' && 'v' in x ? x.v : x, I = val(P.balance.inertia) * 1e-10, H = { ...HAIRSPRING_DEFAULTS, ...Object.fromEntries(Object.entries(P.hairspring).map(([k, x]) => [k, val(x)])) };
const air = (p, T = 23) => makePositions(P, { temperature: T, pressure: p * 100 }).fast.air_inertia_kgm2, hand = { wire_s_per_day_per_C: 43200 * (H.thermoelastic + 3 * H.alpha_spring - 2 * H.alpha_balance), air_s_per_day_per_C: -43200 * (air(1013.25, 38) - air(1013.25, 8)) / 30 / I, air_s_per_day_per_hPa: -43200 * (air(1050) - air(900)) / 150 / I }; hand.both_per_C = hand.wire_s_per_day_per_C + hand.air_s_per_day_per_C;
const out = { rows, per_C: { lying: slope('lying', '8 C', '38 C', 30), hanging: slope('hanging', '8 C', '38 C', 30), lying_8_to_23: slope('lying', '8 C', '23 C', 15), lying_23_to_38: slope('lying', '23 C', '38 C', 15) }, per_hPa: { lying: slope('lying', '900 hPa', '1050 hPa', 150), hanging: slope('hanging', '900 hPa', '1050 hPa', 150) }, hand,
  assumed_wire: { thermoelastic_per_C: H.thermoelastic, alpha_spring: H.alpha_spring, alpha_balance: H.alpha_balance, one_part_per_million_per_C_is_s_per_day_per_C: 0.0432 } };
for (const r of rows) console.log(r.what.padEnd(20), 'rate', r.rate.toFixed(2), 'swing', r.swing.toFixed(1));
console.log(JSON.stringify({ per_C: out.per_C, per_hPa: out.per_hPa, hand }, (k, x) => typeof x === 'number' ? +x.toFixed(4) : x, 1));
const f = new URL('tolerances/climate.json', root); fs.writeFileSync(f, JSON.stringify(out, null, 1) + '\n');
fs.writeFileSync(new URL('tolerances/climate.csv', root), '# computed by tolerances/climate.mjs with the live engine, fully wound less half a turn, regulated at 20 C and 1013 hPa\nwatch,temperature_C,pressure_hPa,rate_s_per_day,swing_deg\n' + rows.map(r => [r.what.split(',')[0], r.temperature, r.pressure_hPa, r.rate.toFixed(3), r.swing.toFixed(2)].join(',')).join('\n') + '\n');
if (Math.abs(out.per_hPa.lying - hand.air_s_per_day_per_hPa) > 0.004 || Math.abs(out.per_C.lying - hand.both_per_C) > 0.03) { console.error('the engine and the hand sum have parted'); process.exit(1); }
if (Math.abs(out.per_hPa.lying + 0.0134) > 0.001 || Math.abs(out.per_C.lying + 0.006) > 0.02) { console.error('tolerances/README.md is out of date: per hPa and per C are now', out.per_hPa.lying, out.per_C.lying); process.exit(1); }
console.log(((Date.now() - t0) / 1e3).toFixed(0), 's');
