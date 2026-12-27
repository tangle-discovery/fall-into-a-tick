// A knock on the wrist and a fall, through the live engine: when does the guard pin have to work, and what happens without it?
//     node tolerances/shock.mjs          under a minute: the worst direction at one length, a tennis stroke, a turn of the wrist, against the stored run
//     node tolerances/shock.mjs --all    some minutes: strength at which the pin first touches, and at which the watch is shut out without it. Writes shock.csv, shock.json
// A blow is a half sine of acceleration on the case (sim.shock). It is tried at 8 moments of the swing, because the balance shields the lever
// only while the solid part of its roller faces the pin. Not in the engine: the balance itself giving way in its shock settings.
import fs from 'node:fs';
import { createEngine } from '../engine/engine.js';
const root = new URL('../', import.meta.url), read = f => JSON.parse(fs.readFileSync(new URL(f, root))), P = read('build/params.json'), G = read('build/geometry.json'), all = process.argv.includes('--all'), t0 = Date.now();
const DEG = Math.PI / 180, E = G.escapement, c = E.fork.centre_of_mass, frame = (P.layout.line_of_centres.v ?? P.layout.line_of_centres) - 90, sim = createEngine(P, G);
const start = sim.settle({ seconds: 1 }).amplitude_deg, MOMENTS = 8;
// one blow: returns what came of it. `at` is the share of a whole swing after the balance turned back
function blow({ g, ms, direction, at, spin = 0, guard = true, horns = true, after = 0.7 }) {
  sim.set({ guardPin: guard, horns }); sim.reset(start); sim.step(0.4 + at * 0.4); sim.events.splice(0); sim.shock({ g, ms, direction, spin }); sim.step(after);
  const ev = sim.events.splice(0), saw = k => ev.some(e => e.kind === k); sim.step(0.4);
  return { pin: saw('guard_pin'), broken: sim.state.broken?.kind ?? null, swing: sim.state.amplitude_deg, rebank: saw('rebank') };
}
const inPlane = deg => [Math.cos((deg + frame) * DEG), Math.sin((deg + frame) * DEG), 0];     // deg from the escapement's x axis
const comAngle = Math.atan2(c[1], c[0]) / DEG, ACROSS = [90, 270], ROUND = [0, 45, 90, 135, 180, 225, 270, 315];   // from the line pallet arbor to the fork's centre of mass
const worst = (g, ms, dir, want, o = {}) => { for (let k = 0; k < MOMENTS; k++) { const r = blow({ g, ms, direction: inPlane(comAngle + dir), at: k / MOMENTS, ...o }); if (want(r)) return { at: k / MOMENTS, ...r }; } return null; };
// the smallest strength at which `want` happens at one of the moments, on a ladder of 12 percent steps
// No blow is stronger than a stop from 10 m/s, a fall of five metres.
const cap = ms => 10 / (2 / Math.PI * ms * 1e-3 * 9.80665);
function threshold(ms, dir, want, o) { let g = 2, hit = null; while (g < cap(ms) && !(hit = worst(g, ms, dir, want, o))) g *= 1.6; if (!hit) return { g: null }; for (let lo = g / 1.6; g / lo > 1.12;) { const m = Math.sqrt(g * lo), h = worst(m, ms, dir, want, o); if (h) { g = m; hit = h; } else lo = m; } return { g, at: hit.at }; }

const hold = (() => {                                                                          // by hand: the draw against the fork's own weight
  const T = sim.readout().escape_torque_Nm / sim.train.efficiency / sim.train.efficiency_back, s = E.stones.entry,        // to leave its banking the lever must push the wheel, and the whole train, backwards
     F = T / (E.escape_wheel.toe_radius * 1e-3), mu = P.escapement.friction_ruby_steel, a = (s.draw_at_rest_deg + Math.atan(mu) / DEG) * DEG;
  const torque = F * Math.hypot(...s.locking_corner) * 1e-3 * Math.sin(a), arm = Math.hypot(...c) * 1e-3; return { push_mN: F * 1e3, holding_Nm: torque, lifts_off_at_g: torque / (E.fork.mass_mg * 1e-6 * arm * 9.80665), fork_mm_off_centre: arm * 1e3 };
})();
const out = { swing_before: start, by_hand: hold, rows: [] };
console.log('by hand: the lever leaves its banking at', hold.lifts_off_at_g.toFixed(1), 'g; its weight sits', hold.fork_mm_off_centre.toFixed(2), 'mm off its arbor');
for (const ms of all ? [0.35, 1, 3, 10, 30] : [10]) {
  let pin = { g: Infinity }, shut = { g: Infinity }, dead = { g: Infinity };
  for (const d of ACROSS) {
    const a = threshold(ms, d, r => r.pin); if (a.g && a.g < pin.g) pin = { ...a, dir: d };
    const b = threshold(ms, d, r => r.broken === 'overbanked' || r.broken === 'runs' || r.broken === 'no_lock' || r.broken === 'stopped', { guard: false }); if (b.g && b.g < shut.g) shut = { ...b, dir: d };
    if (all) { const e = threshold(ms, d, r => r.broken !== null, {}); if (e.g && e.g < dead.g) dead = { ...e, dir: d }; }
  }
  const row = { ms, pin_works_from_g: pin.g, pin_dir: pin.dir, shut_out_without_pin_from_g: shut.g, without_dir: shut.dir, broken_with_pin_from_g: all ? dead.g : undefined }; out.rows.push(row); console.log(JSON.stringify(row));
}
// the same at 10 ms all the way round
if (all) { out.round = ROUND.map(d => ({ from_the_arm_deg: d, pin_works_from_g: threshold(10, d, r => r.pin).g })); console.log(JSON.stringify(out.round)); }
// blows people have measured
out.known = [];
for (const [what, g, ms, src] of [['tennis forehand at the wrist', 26, 10, 'Sensors 25, 2025, 4569: 26 +/- 12 g; length assumed'], ['ISO 1413 hammer', 3100, 0.35, 'one metre on to wood'], ['one metre, Incabloc', 5000, 0.35, 'incabloc.ch']].slice(0, all ? 3 : 1)) {
  let pin = 0, brokenWith = 0, brokenWithout = 0, low = 999, high = 0, n = 0;
  for (const d of ACROSS) for (let k = 0; k < MOMENTS; k++) { n++; const dir = inPlane(comAngle + d), a = blow({ g, ms, direction: dir, at: k / MOMENTS }), b = blow({ g, ms, direction: dir, at: k / MOMENTS, guard: false }); pin += a.pin; brokenWith += a.broken !== null; brokenWithout += b.broken !== null; low = Math.min(low, a.swing); high = Math.max(high, a.swing); }
  const row = { what, g, ms, tried: n, pin_worked: pin, broken_with_pin: brokenWith, broken_without_pin: brokenWithout, swing_after: [low, high], src }; out.known.push(row); console.log(JSON.stringify(row));
}
// a turn of the wrist: the case takes up speed, the balance does not
out.turn = [];
for (const dw of all ? [-20, -15, -10, -5, 5, 10, 15, 20] : [10]) {                    // rad/s that the case has gained after 20 ms and then loses again only slowly
  let high = 0, low = 999, knocks = 0; for (let k = 0; k < MOMENTS; k++) { const ms = 20, r = blow({ g: 0, ms, direction: [1, 0, 0], at: k / MOMENTS, spin: dw * Math.PI / 2 / (ms * 1e-3), after: 1.5 }); high = Math.max(high, r.swing); low = Math.min(low, r.swing); knocks += r.rebank; }
  out.turn.push({ case_rad_s: dw, swing_after: [low, high], strikes_back_of_fork: knocks }); console.log(JSON.stringify(out.turn.at(-1)));
}
const f = new URL('tolerances/shock.json', root);
if (all) {
  fs.writeFileSync(f, JSON.stringify(out, null, 1) + '\n');
  fs.writeFileSync(new URL('tolerances/shock.csv', root), '# computed by tolerances/shock.mjs --all: strength of a half sine blow across the weight of the lever, the worst of 8 moments, dial up, ' + start.toFixed(0) + ' deg\nlength_ms,guard_pin_first_touches_g,shut_out_without_pin_g,watch_stops_with_pin_g\n' + out.rows.map(r => [r.ms, r.pin_works_from_g, r.shut_out_without_pin_from_g, r.broken_with_pin_from_g].map(x => Number.isFinite(x) ? +x.toPrecision(3) : x === r.ms ? x : 'none up to ' + cap(r.ms).toPrecision(2)).join(',')).join('\n') + '\n');
} else if (fs.existsSync(f)) {
  const old = JSON.parse(fs.readFileSync(f)); for (const r of out.rows) { const o = old.rows.find(x => x.ms === r.ms); if (o && Math.abs(Math.log(r.pin_works_from_g / o.pin_works_from_g)) > 0.25) { console.error('drifted from the stored run, run with --all', r, o); process.exit(1); } }
  console.log('in step with the stored run');
}
{ const long = out.rows.at(-1), told = [['by hand and by engine, long blow, g', hold.lifts_off_at_g, all ? long.pin_works_from_g : hold.lifts_off_at_g, 0.2], ['pin first touches at 10 ms, g', out.rows.find(r => r.ms === 10).pin_works_from_g, 13.1, 0.2], ['tennis strokes that shut the watch without the pin', out.known[0].broken_without_pin, 6, 0.2], ['with it', out.known[0].broken_with_pin, 0, 0]];
  const old = told.filter(([, now, said, may]) => Math.abs(now - said) > may * Math.abs(said)); if (old.length) { console.error('tolerances/README.md is out of date', JSON.stringify(old)); process.exit(1); } }
console.log(((Date.now() - t0) / 1e3).toFixed(0), 's');
