// What oilYears means, year by year, from the live law (engine/train.js, oilAge and viscosity). Writes analysis/wear/oil_ageing.csv.
//     node analysis/wear/oil.mjs        20 s
import fs from 'node:fs';
import { makeTrain, oilAge, viscosity } from '../../engine/train.js';
import { createEngine } from '../../engine/engine.js';
const root = new URL('../../', import.meta.url), P = JSON.parse(fs.readFileSync(new URL('build/params.json', root)));
const wet = P.train_pivots?.friction_pivots ?? 0.11, dry = P.train_pivots?.friction_pivots_dry ?? 0.30, rows = [], sim = createEngine(P, JSON.parse(fs.readFileSync(new URL('build/geometry.json', root)))), runs = new Set([0, 5, 10, 15, 20, 40]),
  swing = (y, gravity) => { sim.set({ oilYears: y, gravity }); const o = sim.settle({ seconds: 1, start: 290 }); return sim.state.broken ? sim.state.broken.kind : o.amplitude_deg.toFixed(1); }, BAADER = 95, thin = y => 1.07 ** (y * 365.25 / 50 / 2 ** ((BAADER - 30) / 10));   // C, 35 days of the Baader test as watch makers run it: Beyer-Faiss, Dr. Tillwich GmbH, 2005
for (const y of [0, 1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40]) {
  const a = oilAge(y), t = makeTrain(P, { oilYears: y });
  rows.push([y, a.thicker.toFixed(3), thin(y).toFixed(3), oilAge(y, 20).thicker.toFixed(3), a.dry.toFixed(3), (wet + (dry - wet) * a.dry).toFixed(3), (1e3 * viscosity(9010, 20) * a.thicker).toFixed(0), (1e3 * viscosity('HP1300', 20) * a.thicker).toFixed(0), t.efficiency.toFixed(4), runs.has(y) ? swing(y, [0, 0, 9.80665]) : '', runs.has(y) ? swing(y, [0, -9.80665, 0]) : '']);
}
const head = ['# written by analysis/wear/oil.mjs from engine/train.js. thicker: reported oven tests brought to a wrist at 30 C by "half as fast for every 10 C less". dry_share: ASSUMED, half of the bearings after 15 years. Sources: analysis/wear/README.md',
  'years,thicker,thicker_low_Baader,thicker_at_20C_in_a_drawer,dry_share,friction_steel_on_ruby,9010_at_20C_mPas,HP1300_at_20C_mPas,train_efficiency,swing_lying_deg,swing_hanging_deg'];
fs.writeFileSync(new URL('analysis/wear/oil_ageing.csv', root), [...head, ...rows.map(r => r.join(','))].join('\n') + '\n'); console.log(head[1]); for (const r of rows) console.log(r.join('  '));
