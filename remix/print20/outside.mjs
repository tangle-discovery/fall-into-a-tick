#!/usr/bin/env node
// Outside test: a printed Swiss lever that somebody built and filmed, put in our engine.
//   node remix/print20/outside.mjs            writes out/outside.json
//
// THE MACHINE. Jacques Favre's printed clock with a Swiss lever. Published by him:
//   video https://www.youtube.com/watch?v=_UerMt-mUqg : 90 beats a minute, 0.5 mm piano wire for the hairspring, 3.5 kg falling 1 m in 12 h,
//   "between 15 and 20 degrees" of draw found by trial where the books say 12 to 15; "two minutes fast for 24 hours"
//   3D page https://jacprog.github.io/swissLever/mov.xhtml : the shape. We measured corners there. None of his files are in this repository.
// WHAT HE DOES NOT SAY: amplitude, bolts in the balance, friction, train losses, bankings. These are ranges below, all assumed.
//
// PASS LINES, written before the first run:
//   A. at the middle of every range the engine keeps his clock going, every beat locked, for 5 minutes
//   B. its amplitude there lies between 120 and 300 degrees (he says it should ideally be 270 or 300, and shows the balance mostly free)
//   C. with the draw he left behind (12 degrees at the stone) and dry printed friction (0.25 to 0.35) the engine stops or loses a fifth of its swing
//
// FIRST RUN (kept in README.md): the clock stopped at the middle of every range. Two of our own guesses were then looked at again, not his numbers:
// we had taken all plastic as solid, and the train behind the escape wheel as heavy as the escape wheel itself. The train can be measured on his page:
// a 36 tooth wheel of 1.50e-6 kg m2 drives his 12 tooth escape pinion, and a 90 tooth wheel of 6.97e-5 drives that one 7.5 to 1. Seen from the escape
// wheel that is 1.8e-7, eight times less than our guess. The fill of the plastic is now a range like the others.
import fs from 'node:fs';
import { createEngine, perfectSpring } from '../../engine/engine.js';
import { margins } from './tolerance.mjs';
const HERE = new URL('.', import.meta.url).pathname, D = JSON.parse(fs.readFileSync(HERE + 'out/print20.json')), DEG = Math.PI / 180, g = 9.80665;
const hyp = Math.hypot, unit = v => v.map(q => q / hyp(...v)), rot = (a, p) => [Math.cos(a) * p[0] - Math.sin(a) * p[1], Math.sin(a) * p[0] + Math.cos(a) * p[1]];

// measured on his 3D page, mm, turned into our frame (escape wheel below, balance above, wheel clockwise). First letting-in point of each face
const M = {
  centres: [34.6, 51.8], teeth: 15, toe: [-3.28, -29.74], heel: [-1.31, -31.41], root: [0.91, -22.30],
  entry: { lock: [-16.76, -7.81], lockTop: [-17.76, 1.37], drop: [-12.71, -8.89], dropTop: [-13.46, -1.99] },
  exit: { lock: [14.76, -6.87], lockTop: [18.58, -1.99], drop: [15.90, -11.12], dropTop: [23.04, -1.99] },
  notch: { half_width: 3.30, mouth_y: 33.01, bottom_y: 29.01 }, hornTip: [12.4, 40.8], hornOut: [14.4, 39.5], nose: [43.0, 1.0], pin: { centre_radius: 21.0, round_radius: 3.0 }, safety: 10.0,
  lever: { mass: 4.62e-3, inertia: 1.78e-6 }, wheel: { mass: 7.83e-3, inertia: 1.52e-6 }, balance: { mass: 21.6e-3, inertia: 1.58e-5 }, train: 1.5e-6 / 9 + 6.97e-5 / 9 / 56.25,   // volumes of his solids at 1.24 g/cm3, solid plastic
};

export function favre({ run = 1.0, drawTurn = 0 } = {}) {
  const X = structuredClone(D.geometry.escapement), W = X.escape_wheel, a0 = Math.PI / 2 - Math.atan2(M.toe[1], M.toe[0]);
  X.C_ep = [0, -M.centres[0]]; X.C_pb = [0, M.centres[1]];
  W.toe = rot(a0, M.toe); W.heel = rot(a0, M.heel); W.front_root = rot(a0, M.root);
  W.normal_plane = unit([W.toe[1] - W.heel[1], W.heel[0] - W.toe[0]].map(q => -q)); if (W.normal_plane[1] < 0) W.normal_plane = W.normal_plane.map(q => -q);
  W.normal_front = unit([W.toe[1] - W.front_root[1], W.front_root[0] - W.toe[0]]); if (W.normal_front[0] < 0) W.normal_front = W.normal_front.map(q => -q);
  W.toe_radius = hyp(...M.toe); W.heel_radius = hyp(...M.heel); W.mass_mg = M.wheel.mass * 1e6; W.inertia_mg_cm2 = M.wheel.inertia * 1e10;
  for (const k of ['entry', 'exit']) {
    const q = M[k], s = X.stones[k], u = rot(-drawTurn * DEG, unit([q.lockTop[0] - q.lock[0], q.lockTop[1] - q.lock[1]])), w = unit([q.dropTop[0] - q.drop[0], q.dropTop[1] - q.drop[1]]);
    const L = hyp(q.lockTop[0] - q.lock[0], q.lockTop[1] - q.lock[1]), out = (p, v, c) => { let n = [-v[1], v[0]]; if (n[0] * (p[0] - c[0]) + n[1] * (p[1] - c[1]) < 0) n = n.map(z => -z); return n; }, mid = [0, 1].map(i => (q.lock[i] + q.drop[i] + q.lockTop[i] + q.dropTop[i]) / 4);
    Object.assign(s, { locking_corner: q.lock, letoff_corner: q.drop, locking_face: [q.lock, [q.lock[0] + L * u[0], q.lock[1] + L * u[1]]], impulse_face: [q.lock, q.drop], letoff_face: [q.drop, q.dropTop],
      normal_locking: out(q.lock, u, mid), normal_impulse: out(q.lock, unit([q.drop[0] - q.lock[0], q.drop[1] - q.lock[1]]), mid), normal_letoff: out(q.drop, w, mid) });
    s.slot_axis.direction = u; s.push_direction = s.normal_locking.map(z => -z);
  }
  const F = X.fork; Object.assign(F.notch, M.notch); F.horn.inner = [[M.notch.half_width, M.notch.mouth_y], M.hornTip]; F.horn.tip_outer = M.hornOut; F.horn.outer = [M.hornOut, [M.hornOut[0], M.notch.mouth_y]];   // filled in behind the horn: the engine wants a prong without hollows
  F.guard_pin.nose_centre = [0, M.nose[0]]; F.guard_pin.nose_radius = M.nose[1]; F.mass_mg = M.lever.mass * 1e6; F.inertia_mg_cm2 = M.lever.inertia * 1e10; F.centre_of_mass = [1.4, 11];
  Object.assign(X.impulse_jewel, { ...M.pin, flat_offset: 0, half_chord: M.pin.round_radius }); X.roller.safety_radius = M.safety; X.roller.crescent.half_angle_deg = 28;
  const c = m => m.info.letoff; X.angles_deg.bank = 9; const i = margins(X).info; X.angles_deg.bank = Math.max(c({ info: i }).entry, c({ info: i }).exit) + run;   // bankings: just past the later let-off
  const a = X.angles_deg.bank * DEG; X.bankings.left.contact = [-25 * Math.sin(a), 25 * Math.cos(a)]; X.bankings.right.contact = [25 * Math.sin(a), 25 * Math.cos(a)]; X.angles_deg.drop = 2;
  return X;
}
// angle by which the locking face leans past square to the line from the pallet arbor, where the tooth rests with the lever on its banking
export function draw(X, k) {
  const s = X.stones[k], a = (k === 'entry' ? 1 : -1) * X.angles_deg.bank * DEG, Rt = hyp(...X.escape_wheel.toe), L = rot(a, s.locking_corner), u = rot(a, s.slot_axis.direction), n = rot(a, s.normal_locking);
  const b = L[0] * u[0] + (L[1] - X.C_ep[1]) * u[1], c = L[0] ** 2 + (L[1] - X.C_ep[1]) ** 2 - Rt * Rt, t = -b + Math.sqrt(b * b - c), p = [L[0] + t * u[0], L[1] + t * u[1]];
  return (k === 'entry' ? 1 : -1) * Math.asin((p[1] * n[0] - p[0] * n[1]) / hyp(...p)) / DEG;
}

export function runFavre({ bolts = 18e-3, fill = .75, train = .65, mu = .25, bearing = .02e-3, wire = 1e-3, bounce = .5, minutes = 5, ...geo } = {}) {
  const I = M.balance.inertia * fill + bolts * .04 ** 2, X = favre(geo); for (const q of [X.escape_wheel, X.fork]) { q.mass_mg *= fill; q.inertia_mg_cm2 *= fill; } const P = structuredClone(D.params), f = .75, perBeat = 3.5 * g * 1 / (12 * 3600 * 2 * f), torque = perBeat / (Math.PI / 15);
  Object.assign(P.balance, { outer_diameter: 80, inertia: I * 1e10, mass: (M.balance.mass * fill + bolts) * 1e6, rim_width: 5, rim_height: 12, arms: 4, arm_height: 12, pivot_diameter: 2 }); P.beat.beats_per_hour = 5400;
  P.escapement.friction_ruby_steel = mu; P.escapement.restitution = bounce; P.escapement.pallet_pivot_diameter = 2; P.mainspring.torque_half_turn_let_down_max = torque * 1e3;
  const sim = createEngine(P, { ...D.geometry, escapement: X }, { ...D.options, mu_jewel: mu, mu_guard: mu, train_efficiency: train, trainInertia: M.train * fill * 1e10, bearing_torque: bearing, spring_loss_factor: wire, spring: perfectSpring(P), h_contact: 5e-5, h_free: 5e-3, mainspring: { turns: 1e4, torque: () => 1 }, amplitude: 200, set: { gravity: [0, -g, 0] } });
  sim.reset(200); const hist = []; for (let i = 0; i < minutes * 3; i++) { sim.step(20); hist.push(+sim.state.amplitude_deg.toFixed(1)); if (sim.state.broken || hist.at(-1) < 35) break; const n = hist.length; if (n > 4 && Math.abs(hist[n - 1] - hist[n - 4]) < .4) break; }
  const l = sim.loss; return { runs: !sim.state.broken && hist.at(-1) >= 35, how: sim.state.broken?.kind ?? null, amplitude: hist.at(-1), hist, share: Object.fromEntries(Object.entries(l).filter(([k, v]) => typeof v === 'number' && k !== 'given' && v / l.given > .01).map(([k, v]) => [k, +(v / l.given).toFixed(2)])) };
}
if (process.argv[1]?.endsWith('outside.mjs')) {
  const X = favre(), m = margins(X), R = {}; const d = ['entry', 'exit'].map(k => +draw(X, k).toFixed(1));
  console.log(`his geometry in our words: draw ${d.join(' and ')} deg at rest, bankings at ${X.angles_deg.bank.toFixed(2)} deg (ours to choose)`); for (const [k, v] of Object.entries(m)) if (k !== 'info') console.log(`  ${k.padEnd(18)} ${v.mm.toFixed(2)} mm${v.deg !== undefined ? '  ' + v.deg.toFixed(2) + ' deg' : ''}`); console.log('  ', JSON.stringify(m.info));
  console.log('our own print, same measure:', ['entry', 'exit'].map(k => draw(D.geometry.escapement, k).toFixed(1)).join(' and '));
  if (!process.argv.includes('--shape')) {
    const go = (name, o) => { const r = runFavre(o); R[name] = { ...o, ...r }; console.log(`${name}: ${r.runs ? r.amplitude + ' deg' : 'STOPS ' + r.how} ${JSON.stringify(r.hist)} ${JSON.stringify(r.share)}`); fs.writeFileSync(HERE + 'out/outside.json', JSON.stringify({ about: 'Written by remix/print20/outside.mjs', draw_deg: d, runs: R }, null, 1) + '\n'); };
    go('middle of every range', {}); go('friction 0.35', { mu: .35 }); go('friction 0.15', { mu: .15 }); go('light bolts, 8 g', { bolts: 8e-3 }); go('heavy bolts, 30 g', { bolts: 30e-3 }); go('train 0.5', { train: .5 }); go('train 0.7', { train: .7 }); go('train 0.75', { train: .75 }); go('train 0.8', { train: .8 });
    go('stiff bearings', { bearing: .05e-3 }); go('free bearings', { bearing: .005e-3 }); go('solid plastic', { fill: 1 }); go('half filled', { fill: .5 }); go('bankings close, 0.3 deg', { run: .3 }); go('twice the weight', { train: 1.3 });
    for (const mu of [.15, .25, .35]) go(`draw 12 deg, friction ${mu}`, { mu, drawTurn: 12 - (d[0] + d[1]) / 2 });
    // forty machines drawn at random from the ranges, evenly, same seed every time
    let z = 6497; const rnd = (a, b) => { z = (z * 48271) % 2147483647; return a + (b - a) * z / 2147483647; }, all = [];
    for (let i = 0; i < 40; i++) { const o = { bolts: rnd(8e-3, 30e-3), fill: rnd(.5, 1), train: rnd(.5, .85), mu: rnd(.15, .35), bearing: rnd(.005e-3, .05e-3), run: rnd(.3, 1.5), bounce: rnd(.3, .7) }, r = runFavre(o); all.push({ ...o, runs: r.runs, amplitude: r.amplitude }); }
    R.random = all; const ok = all.filter(q => q.runs).map(q => q.amplitude).sort((a, b) => a - b); console.log(`${ok.length} of 40 random machines keep going, amplitudes ${ok.join(' ')}`);
    fs.writeFileSync(HERE + 'out/outside.json', JSON.stringify({ about: 'Written by remix/print20/outside.mjs', draw_deg: d, runs: R }, null, 1) + '\n');
  }
}
