// Runs the ten moments of moments.json in the live engine and writes what it showed: crew/voice/moments_check.json
//   node crew/voice/moments.mjs          (about two minutes on a busy box)
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url'; import { createEngine } from '../../engine/engine.js';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..'), read = f => JSON.parse(fs.readFileSync(path.join(ROOT, f)));
const P = read('build/params.json'), G = read('build/geometry.json'), g = 9.80665, LYING = [0, 0, g], SIX_UP = [0, -g, 0], TWELVE_UP = [0, g, 0];
const make = (set = {}, opt = {}) => createEngine(P, G, { ...opt, set: { trainRipple: false, gravity: LYING, ...set } }), r = (x, n = 1) => +x.toFixed(n);
const steady = set => { const e = make(set), a = e.settle(); return { swing: r(a.amplitude_deg), rate: r(a.rate_s_per_day), printed: r(a.machine.amplitude_deg, 0), beat_error_ms: r(a.machine.beat_error_ms, 2), broken: e.state.broken?.kind ?? null }; };
const knock = set => {                                                             // the worst way, while the balance is away from the fork
  const e = make(set, { amplitude: 320 }); e.step(0.35); while (Math.abs(e.state.theta) < 2.2) e.step(0.002);
  const t0 = e.state.t; e.shock({ g: 100, ms: 2, direction: [e.state.phi > 0 ? 1 : -1, 0, 0] }); let dead = null;
  for (let i = 0; i < 1000; i++) { e.step(0.01); if (e.state.broken && dead === null) { dead = r(e.state.t - t0, 2); break; } }
  return { broken: e.state.broken?.kind ?? null, dead_after_s: dead, swing: dead === null ? r(e.state.amplitude_deg) : null, guard_pin_touches: e.events.filter(x => x.kind === 'guard_pin').length };
};
const jobs = {
  as_it_is: () => steady({}),
  pump_out_the_air: () => [500, 100, 10].map(h => ({ pressure_hPa: h, ...steady({ pressure_hPa: h }) })),
  pull_the_guard_pin_and_knock: () => ({ with_pin: knock({}), without: knock({ guardPin: false }) }),
  cut_the_horns_and_knock: () => knock({ horns: false }),
  heavy_spot_then_weaker_spring: () => [1, 0.55].map(k => ({ springStrength: k, six_up: steady({ gravity: SIX_UP, poise: { ug_cm: 60, angle: 0 }, springStrength: k }), twelve_up: steady({ gravity: TWELVE_UP, poise: { ug_cm: 60, angle: 0 }, springStrength: k }) })),
  age_the_oil: () => [0, 10, 20].map(y => ({ oilYears: y, ...steady({ oilYears: y }) })),
  bend_the_hairspring_and_put_it_back: () => { const e = make(), q = () => { const a = e.settle(); return { swing: r(a.amplitude_deg), rate: r(a.rate_s_per_day, 2) }; }; const before = q(); e.set({ springBend_mm: 0.15 }); const bent = q(); e.set({ springBend_mm: 0 }); return { before, bent, put_back: q() }; },
  fit_the_spring_of_2010: () => ({ springStrength: r(21.08 / 19.13, 3), ...steady({ springStrength: 21.08 / 19.13 }) }),
  hang_it_up: () => ({ lying: steady({}), hanging: steady({ gravity: SIX_UP }) }),
  lay_it_down: () => { const e = make({ gravity: SIX_UP }); e.settle(); const t0 = e.state.t, from = r(e.state.amplitude_deg); e.set({ gravity: LYING }); const at = {}; for (const s of [10, 20, 30, 60, 90, 120, 180, 300]) { e.step(t0 + s - e.state.t); at[s + '_s'] = r(e.state.amplitude_deg); } return { from, at }; },
  turn_the_stud_one_degree: () => steady({ beatErrorDeg: 1 }),
  turn_the_index_one_degree: () => [-1, 0, 1].map(d => ({ indexDeg: d, ...steady({ indexDeg: d }) })),
  take_out_the_fork: () => { const e = createEngine(P, G, { escapement: false, amplitude: 329, set: { gravity: LYING } }); e.step(1.05); const t0 = e.state.t, a0 = e.state.amplitude_deg, out = [{ s: 0, swing: r(a0) }]; let half = null, tenth = null; for (let i = 0; i < 6000 && tenth === null; i++) { e.step(0.2); const a = e.state.amplitude_deg; if (half === null && a < a0 / 2) half = r(e.state.t - t0); if (a < a0 / 10) tenth = r(e.state.t - t0); } return { start: out[0].swing, half_after_s: half, tenth_after_s: tenth }; },
  warm_it: () => [8, 23, 38].map(t => ({ temperature: t, ...steady({ temperature: t }) })),
  let_it_run_down: () => [0.25, 0.5, 1].map(w => ({ windTurns: w, ...steady({ windTurns: w }) })),
};
const only = process.argv[2]?.split(','), file = path.join(ROOT, 'crew/voice/moments_check.json'), out = only && fs.existsSync(file) ? read('crew/voice/moments_check.json') : {};
for (const [k, f] of Object.entries(jobs)) if (!only || only.includes(k)) { out[k] = f(); console.log(k, JSON.stringify(out[k])); }
fs.writeFileSync(file, JSON.stringify(out, null, 1) + '\n');
