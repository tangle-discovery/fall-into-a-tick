#!/usr/bin/env node
// The printed escapement in the watch's own engine: amplitude, beat, losses, margins, and where it stops.
//   node remix/print20/run.mjs              the machine as drawn, hairspring solved coil by coil: amplitude, beat, margins, the drive it needs
//   node remix/print20/run.mjs --corners    the 13 worst ways to print it 0.2 mm wrong, on an ordinary day and on a bad one (friction 0.35, spring loss 0.03, sticky bearings)
//   node remix/print20/run.mjs --push       one thing at a time made worse until it stops
//   node remix/print20/run.mjs --trace      one second of motion for build.py's clash check, out/trace.json
// Needs out/print20.json: python remix/print20/shape.py (and build.py before it, for the weights).
import fs from 'node:fs';
import { createEngine, compileSpring, noSpring } from '../../engine/engine.js';
import { makeHairspring, freePeriod } from '../../engine/hairspring.js';
import { margins, worst, perturb } from './tolerance.mjs';

const HERE = new URL('.', import.meta.url).pathname, OUT = HERE + 'out/', D = JSON.parse(fs.readFileSync(OUT + 'print20.json')), N = D.numbers;
const DEG = Math.PI / 180, g = 9.80665, MU = N.friction.stones;

// ---- the printed hairspring, from its shape and Young's modulus, wound and unwound to 250 degrees
export function hairspring({ young = N.hairspring.young, I = D.params.balance.inertia, thickness = N.hairspring.thickness, reach = 260 } = {}) {
  const h = N.hairspring, P = { ...structuredClone(D.params), hairspring: { young, density: N.plastic['density_' + h.material.toLowerCase()], height: h.height, turns: h.turns, collet_radius: h.collet_radius, outer_radius: h.outer_radius, stud_angle: h.stud_angle, hand: h.hand } };
  P.balance.inertia = I;
  const s = makeHairspring(P, { terminalCurve: 'spiral', freeSprung: true, pinGap_mm: null, thickness_mm: thickness, alpha_spring: 0, elements: 300 });
  const tab = s.table({ thetaMax: reach * DEG, n: 27, gravity: [0, -g, 0] });
  return { s, tab, compiled: compileSpring(tab, s, null), k: s.linear_stiffness, length_m: s.length_m, stress: d => s.solve(d * DEG, [0, -g, 0]).max_stress_Pa / 1e6 };
}
let kept = null; const theSpring = () => kept ??= hairspring();

// ---- one run: settle, then read 20 beats
export function run(o = {}) {
  const P = structuredClone(D.params), X = structuredClone(o.X ?? D.geometry.escapement), mu = o.mu ?? MU, kg = o.weight ?? N.drive.weight, r = N.drive.drum_radius * 1e-3;
  P.escapement.friction_ruby_steel = mu; P.escapement.restitution = o.bounce ?? N.friction.restitution; P.mainspring.torque_half_turn_let_down_max = kg * g * r * 1e3; if (o.I) P.balance.inertia = o.I * 1e10;
  const O = { ...D.options, mu_jewel: mu, mu_guard: mu, h_contact: o.h ?? 5e-5, h_free: 5e-3, mainspring: { turns: 1e4, torque: () => 1 }, spring: (o.spring ?? theSpring()).compiled, amplitude: o.start ?? 200, trainInertia: (o.cord === 'soft' ? 0 : kg * r * r) * 1e10, ...o.options };
  O.set = { gravity: o.flat ? [0, 0, -g] : [0, -g, 0], beatErrorDeg: (X.beat_shift_deg ?? 0) + (o.beatError ?? 0), ...o.set };
  const sim = createEngine(P, { ...D.geometry, escapement: X }, O); sim.reset(o.start ?? 200); if (o.raw) return sim;
  const hist = []; const out = () => ({ stopped: sim.state.broken?.kind ?? (sim.state.amplitude_deg < 25 ? 'swing too small to work the lever' : null), hist });
  for (let i = 0; i < (o.max ?? 30); i++) { sim.step(20); hist.push(+sim.state.amplitude_deg.toFixed(2)); const n = hist.length; if (sim.state.broken || hist[n - 1] < 25) return out(); if (n > 2 && Math.abs(hist[n - 1] - hist[n - 2]) < .15 && Math.abs(hist[n - 2] - hist[n - 3]) < .25) break; }
  if (o.knock) { sim.shock(o.knock); sim.step(10); if (sim.state.broken) return { ...out(), after: 'knock' }; hist.push(+sim.state.amplitude_deg.toFixed(2)); }
  sim.clearLog(); sim.events.splice(0); sim.step(20); if (sim.state.broken) return out();
  const R = sim.readout(), l = sim.loss, given = l.given, drops = sim.events.filter(e => e.kind === 'drop').length;
  return { amplitude: R.amplitude_deg, beats_per_hour: 7200 * D.params.beat.beats_per_hour / 7200 * (1 + R.rate_s_per_day / 86400), rate: R.rate_s_per_day, beat_error_ms: R.beat_error_ms, lift: R.lift_angle_deg, drops, mJ_per_beat: given / 20 * 1e3 * 3600 / P.beat.beats_per_hour,
    share: Object.fromEntries(Object.entries(l).filter(([k, v]) => typeof v === 'number' && k !== 'given' && v / given > .002).map(([k, v]) => [k, +(v / given).toFixed(3)])), nudges: sim.info.nudges, settled: hist.length < (o.max ?? 30), hist };
}
const say = r => r.stopped ? `STOPS (${r.stopped}) ${r.hist.slice(0, 4).join(' ')}${r.after ? ' after ' + r.after : ''}` : `${r.amplitude.toFixed(0)} deg${r.settled ? '' : ' (still moving: ' + r.hist.slice(-3).join(' ') + ')'}, ${(3600 * (1 + r.rate / 86400)).toFixed(0)} beats an hour, ${r.mJ_per_beat.toFixed(0)} mJ a beat${r.drops < 19 ? `, MISSES BEATS: ${r.drops} teeth in 20 beats` : ''}`;

// ---- free swing with lever and wheel taken out: the quality factor
export function freeSwing(o = {}) {
  const sim = run({ ...o, raw: true, options: { ...o.options, escapement: false }, start: 220 }), a = []; for (let i = 0; i < 40; i++) { const before = sim.state.amplitude_deg; sim.step(2); const q = sim.state.amplitude_deg; if (i > 1 && q > 20 && q < before) a.push([q, Math.PI / Math.log(before / q)]); } return a;   // the first swing starts in the middle of a reading
}
const save = (key, v) => { const f = OUT + 'run.json', J = fs.existsSync(f) ? JSON.parse(fs.readFileSync(f)) : { about: 'Written by remix/print20/run.mjs' }; J[key] = v; fs.writeFileSync(f, JSON.stringify(J, (k, x) => typeof x === 'number' && Math.abs(x) > 1e-3 ? +x.toPrecision(6) : x, 1) + '\n'); };

const arg = process.argv.slice(2), has = a => arg.includes(a), main = process.argv[1]?.endsWith('print20/run.mjs');
if (main && !arg.length) {
  const H = theSpring(), I = D.params.balance.inertia * 1e-10, per = freePeriod(H.tab, 180 * DEG, { inertia: I });
  console.log(`weights from ${D.weighed}: balance ${(D.params.balance.mass / 1e3).toFixed(0)} g, ${I.toExponential(3)} kg m2; lever ${(D.geometry.escapement.fork.mass_mg / 1e3).toFixed(0)} g; wheel with drum ${(D.geometry.escapement.escape_wheel.mass_mg / 1e3).toFixed(0)} g`);
  console.log(`hairspring ${H.length_m.toFixed(3)} m, ${H.k.toFixed(4)} N m/rad, free ${(7200 / per.period).toFixed(0)} beats an hour at 180 deg, stress ${H.stress(200).toFixed(1)} MPa at +200, ${H.stress(-200).toFixed(1)} at -200`);
  const q = freeSwing(), r = run(), m = worst(D.geometry.escapement, N.print_error);
  console.log(`free swing without lever: Q ${q[0][1].toFixed(0)} at ${q[0][0].toFixed(0)} deg, ${q.at(-1)[1].toFixed(0)} at ${q.at(-1)[0].toFixed(0)} deg`);
  console.log(`${N.drive.weight} kg on a ${N.drive.drum_radius} mm drum: ${say(r)}`); console.log('  where it goes:', JSON.stringify(r.share));
  const fall = 2 * Math.PI * N.drive.drum_radius / 1000 * 3600 * (1 + r.rate / 86400) / 30 / 60; console.log(`  weight falls ${(fall * 1e3).toFixed(0)} mm a minute`);
  console.log(`margins in mm, as drawn -> at the worst ${N.print_error} mm:`); for (const [k, v] of Object.entries(m)) console.log(`  ${k.padEnd(18)} ${v.nominal_mm.toFixed(2)} -> ${v.worst_mm.toFixed(2)}`);
  save('nominal', { spring: { length_m: H.length_m, k: H.k, free_beats_per_hour_180: 7200 / per.period, stress_MPa: [H.stress(200), H.stress(-200), H.stress(250), H.stress(-250)] }, Q: q, ...r, fall_mm_per_minute: fall * 1e3, margins: m });
}
if (has('--corners')) {
  const w = worst(D.geometry.escapement, N.print_error), out = {}, days = { 'an ordinary day': {}, 'a bad day': { mu: .35, options: { spring_loss_factor: .03, bearing_torque: .5e-3 } } };
  for (const [day, o] of Object.entries(days)) for (const [k, v] of Object.entries(w)) { const r = run({ X: perturb(D.geometry.escapement, v.errors), ...o }); (out[day] ??= {})[k] = { left_mm: v.worst_mm, ...r }; console.log(`${day}, worst ${k} (${v.worst_mm.toFixed(2)} mm left): ${say(r)}`); save('corners', out); }
}
if (has('--trace')) { const sim = run({ raw: true }); sim.step(30); const T = []; for (let i = 0; i < 400; i++) { sim.step(.005); T.push([sim.state.t, sim.state.theta, sim.state.phi, sim.state.psi].map(x => +x.toFixed(6))); } fs.writeFileSync(OUT + 'trace.json', JSON.stringify({ about: 'run.mjs --trace: t s, balance, lever, wheel in rad, two seconds', T }) + '\n'); console.log('wrote trace', T[0], T.at(-1)); }
if (has('--push')) {
  const X = D.geometry.escapement;
  const only = arg.find(a => a.startsWith('--only='))?.slice(7).split(','), all = { ...(fs.existsSync(OUT + 'run.json') ? JSON.parse(fs.readFileSync(OUT + 'run.json')).push : {}) };
  const list = [
    ['friction', 'friction of stones and pin', [.15, .25, .35, .45, .55, .65], mu => ({ mu })],
    ['weight', 'weight, kg', [2.5, 2, 1.5, 1, .75, .5, .35, .25, .15, .1, .05], weight => ({ weight, start: 150 })],
    ['bearings', 'drag of both balance bearings, N mm', [.2, .5, 1, 2, 4, 8, 12, 16], b => ({ options: { bearing_torque: b * 1e-3 } })],
    ['spring', 'loss factor of the hairspring', [.012, .02, .03, .05, .08, .15, .25], t => ({ options: { spring_loss_factor: t } })],
    ['steel', 'steel strip for a hairspring (loss factor 0.001), weight, kg', [1, .5, .25], weight => ({ weight, options: { spring_loss_factor: .001 } })],
    ['beat', 'spring set out of beat, deg', [10, 30, 45, 60, 75, 90], b => ({ beatError: b })],
    ['stones', 'both stones too short, mm', [.4, .8, 1, 1.2, 1.4, 1.6, 2], e => ({ X: perturb(X, { stone_in: -e, stone_out: -e }) })],
    ['wheel', 'wheel too small, mm on the radius', [.4, .8, 1, 1.2, 1.4, 1.6, 2], e => ({ X: perturb(X, { wheel_radius: -e }) })],
    ['draw', 'locking faces turned the wrong way, deg of draw lost', [2, 4, 6, 8, 10, 12, 14], d => ({ set: { drawShift: { entry_deg: -d, exit_deg: -d } } })],
    ['watchdraw', "the watch's own draw (9.5 and 5.4 deg less than here), printed wrong for", Object.keys(worst(X, N.print_error)), k => ({ X: perturb(X, worst(X, N.print_error)[k].errors), set: { drawShift: { entry_deg: -9.5, exit_deg: -5.4 } }, goOn: true })],
    ['size', 'every error at once against the lock of the exit stone, mm', [.2, .25, .3, .35, .4, .5], e => ({ X: perturb(X, worst(X, e).lock_exit.errors) })],
    ['run', 'every error at once against the run to the banking, mm', [.2, .25, .3, .35, .4, .5], e => ({ X: perturb(X, worst(X, e).run_exit.errors) })],
    ['knock', 'knock sideways, times gravity for 5 ms', [1, 2, 4, 8, 16, 32], a => ({ knock: { g: a, ms: 5, direction: [1, 0, 0], spin: 0 } })],
    ['push', 'first push by hand, deg', [90, 60, 45, 35, 25, 15], start => ({ start })],
    ['cord', 'stretchy cord, weight not felt by the wheel as mass', [0], () => ({ cord: 'soft' })],
    ['flat', 'lying flat', [0], () => ({ flat: true })],
  ];
  for (const [key, name, values, f] of list) { if (only && !only.includes(key)) continue; all[key] = { name, rows: [] }; for (const v of values) { const r = run(f(v)); all[key].rows.push({ value: v, ...r }); console.log(`${name} ${v}: ${say(r)}`); save('push', all); if (r.stopped && !f(v).goOn) break; } }
}
