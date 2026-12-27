// The live engine on bent watches: node tolerances/escapement_engine.mjs jobs.json [seconds]. Called by escapement_stack.py.
import fs from 'node:fs';
import { createEngine } from '../engine/engine.js';
const root = new URL('../', import.meta.url), P = JSON.parse(fs.readFileSync(new URL('build/params.json', root))), [, , file, sec = 3] = process.argv, out = [];
for (const j of JSON.parse(fs.readFileSync(file))) {
  let r = { name: j.name, swing: null, rate: null, fate: 'runs' };
  try {
    const sim = createEngine(P, { escapement: j.x }); sim.reset(290); sim.step(4); let b = sim.state.broken;     // does it run at all?
    if (!b) { const o = sim.settle({ seconds: +sec }); b = sim.state.broken; if (!b && o.amplitude_deg > 60 && Number.isFinite(o.rate_s_per_day)) Object.assign(r, { swing: o.amplitude_deg, rate: o.rate_s_per_day, beat_ms: o.beat_error_ms, lift: o.lift_angle_deg }); }
    if (r.swing && j.knock) {                                                      // then 16 tennis strokes, 26 g for 10 ms across the fork's weight, at 8 moments: does a tooth slip, does it stop?
      const c = j.x.fork.centre_of_mass, a = Math.atan2(c[1], c[0]) + ((P.layout.line_of_centres.v ?? P.layout.line_of_centres) - 90) * Math.PI / 180; r.knocks = { tried: 0, stopped: 0, least_swing: 999 };
      for (const s of [1, -1]) for (let k = 0; k < 8; k++) {
        sim.set({ guardPin: true }); sim.reset(r.swing); sim.step(0.4 + k * 0.05); sim.shock({ g: 26, ms: 10, direction: [-s * Math.sin(a), s * Math.cos(a), 0] }); sim.step(1.1);
        r.knocks.tried++; if (sim.state.broken) r.knocks.stopped++; else r.knocks.least_swing = Math.min(r.knocks.least_swing, sim.state.amplitude_deg);
      }
      b = null; const day = 24 / (P.train.barrel / P.train.centre_pinion);                                        // and the weakest moment of its day: hanging, a day after winding
      sim.set({ gravity: [0, -9.80665, 0], windTurns: sim.info.fullTurns - 0.5 - day }); sim.reset(240); const o = sim.settle({ seconds: 2, start: 240 }); r.weakest = sim.state.broken ? sim.state.broken.kind : o.amplitude_deg;
    }
    if (b) r.fate = b.kind; else if (r.swing === null) r.fate = 'dies away';
  } catch (e) { r.fate = 'cannot start: ' + String(e.message ?? e).slice(0, 80); }
  out.push(r);
}
process.stdout.write(JSON.stringify(out));
