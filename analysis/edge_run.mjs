// Edge question, runs A and B (edge.md). One command:  node analysis/edge_run.mjs
// The spring alone: planar elastic rod, both ends clamped, no pins, its own weight in the plane from eight directions, balance
// turned slowly from -330 to +330 degrees. Writes build/edge.json and prints the table.
//
// The spring is FROZEN at the numbers the prediction was written for, so that a later change of movement.yaml cannot move the result
// it is judged against. The same run on today's movement.yaml is appended as a separate case.
//
// Direction: the angle of the pull of gravity, anticlockwise from the line staff -> stud, seen from +z. 0 = the stud is at the bottom.
// Rate: edge.md's formula, -86400/(2 pi K A) * integral over a cycle of torque(A sin u) sin u du, torque = with weight minus without.
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs';
import { makeHairspring, freePeriod, rateSecondsPerDay } from '../engine/hairspring.js';

const t0 = performance.now(), D = Math.PI / 180, G = 9.81, TH = 346 * D;
const FROZEN = { beat: { beats_per_hour: 18000 }, balance: { inertia: 63 }, hairspring: { young: 190, density: 8.0, height: 0.15, thickness: 0.048, turns: 13.5, collet_radius: 0.65, outer_radius: 3.4 } };
const CASES = {
  A_plain: { name: 'Run A, plain flat spiral', params: FROZEN, opts: { terminalCurve: 'spiral' } },
  B_outer: { name: 'Run B, outer curve meets Phillips', params: FROZEN, opts: { terminalCurve: 'phillips' } },
  B_inner: { name: 'Run B, inner curve meets Phillips', params: FROZEN, opts: { terminalCurve: 'spiral', innerCurve: 'phillips' } },
  B_both: { name: 'Run B, both curves', params: FROZEN, opts: { terminalCurve: 'phillips', innerCurve: 'phillips' } },
};
const file = new URL('../build/params.json', import.meta.url);
if (existsSync(file)) {
  const p = JSON.parse(readFileSync(file)), h = p.hairspring, z = FROZEN.hairspring;
  if (p.balance.inertia !== 63 || ['young', 'density', 'height', 'turns', 'collet_radius', 'outer_radius'].some(k => h[k] !== z[k])) CASES.A_today = { name: 'Run A on today\'s movement.yaml, with its dogleg and outer arc, no pins', params: p, opts: { terminalCurve: 'flat' } };
}
const DIRS = [0, 45, 90, 135, 180, 225, 270, 315], AMPS = Array.from({ length: 33 }, (_, i) => 10 * (i + 1));

function rateCurve(tg, t0b, K) { // A in rad -> s/day
  const n = 720;
  return A => { let s = 0; for (let i = 0; i < n; i++) { const u = 2 * Math.PI * (i + 0.5) / n, x = A * Math.sin(u); s += (tg.torque(x) - t0b.torque(x)) * Math.sin(u); } return -86400 / (2 * Math.PI * K * A) * s * 2 * Math.PI / n; };
}
function zeros(f, a = 20, b = 330) {
  const z = []; let p = f(a * D);
  for (let q = a + 1; q <= b; q++) { const v = f(q * D); if (p * v < 0) { let lo = q - 1, hi = q, fl = p; for (let k = 0; k < 40; k++) { const m = (lo + hi) / 2, w = f(m * D); if (w * fl > 0) { lo = m; fl = w; } else hi = m; } z.push((lo + hi) / 2); } p = v; }
  return z;
}
function sweep(c, { elements = 200, g = G, n = 97, dirs = DIRS } = {}) {
  const s = makeHairspring(c.params, { ...c.opts, freeSprung: true, elements }), stud = Math.atan2(s.stud[1], s.stud[0]);
  const K = s.balance_inertia * (2 * Math.PI * s.beat_hz) ** 2, base = s.table({ thetaMax: TH, n });
  const w = a => [g * Math.cos(stud + a * D), g * Math.sin(stud + a * D), 0], tables = dirs.map(a => s.table({ thetaMax: TH, n, gravity: w(a) }));
  return { s, K, base, tables, f: tables.map(t => rateCurve(t, base, K)), w };
}
// Bessel functions by their integrals, enough for the split below
const J = (n, x) => { let s = 0; for (let i = 0; i < 400; i++) { const t = Math.PI * (i + 0.5) / 400; s += Math.cos(n * t - x * Math.sin(t)); } return s / 400; };

const out = { about: 'node analysis/edge_run.mjs. rates in seconds a day, angles in degrees, direction of gravity anticlockwise from staff to stud', src: 'computed', g: G, cases: {}, checks: {} };
for (const [id, c] of Object.entries(CASES)) {
  const r = sweep(c), rates = r.f.map(f => AMPS.map(a => f(a * D)));
  // split into a part along the stud (x), a part square to it (y) and a part that does not change sign with gravity (sag)
  const part = (h, a) => r.f.reduce((q, f, i) => q + f(a) * h(DIRS[i] * D), 0) / 4;
  const Rx = AMPS.map(a => part(Math.cos, a * D)), Ry = AMPS.map(a => part(Math.sin, a * D)), sag = AMPS.map(a => r.f.reduce((q, f) => q + f(a * D), 0) / 8);
  // least squares: R(A) = constant + C * U(A), U = alpha J0 + J1/A, over 30 to 330 degrees
  const h = c.params.hairspring, q = (h.collet_radius / h.outer_radius) ** 2, alpha = (2 + q) / (3 * (1 + q)), U = a => alpha * J(0, a) + J(1, a) / a;
  const fit = R => { let n = 0, su = 0, suu = 0, sr = 0, sur = 0; AMPS.forEach((A, i) => { if (A < 30) return; const u = U(A * D); n++; su += u; suu += u * u; sr += R[i]; sur += u * R[i]; }); const C = (n * sur - su * sr) / (n * suu - su * su), S = (sr - C * su) / n; let e = 0; AMPS.forEach((A, i) => { if (A >= 30) e = Math.max(e, Math.abs(R[i] - S - C * U(A * D))); }); return { constant: S, swinging: C, worst_misfit: e }; };
  const fx = fit(Rx), fy = fit(Ry);
  const z = r.f.map(f => zeros(f));
  // where the lines of an opposite pair cross: the difference of the two directions
  const pairs = [0, 1, 2, 3].map(i => ({ pair: [DIRS[i], DIRS[i + 4]], cross: zeros(a => r.f[i](a) - r.f[i + 4](a)) }));
  // exact free period (no averaging) for the same thing
  const exact = [100, 160, 220, 270, 320].map(a => ({ amplitude: a, averaged: r.f.map(f => f(a * D)), exact: r.tables.map(t => { const P0 = freePeriod(r.base, a * D).period; return rateSecondsPerDay(freePeriod(t, a * D).period, P0); }) }));
  let gap = 0; exact.forEach(e => e.averaged.forEach((v, i) => gap = Math.max(gap, Math.abs(v - e.exact[i]))));
  out.cases[id] = {
    name: c.name, spring: { length_mm: r.s.length_m * 1e3, thickness_um: r.s.thickness_m * 1e6, mass_mg: r.s.mass_kg * 1e6, elements: r.s.N, turns: r.s.turns, collet_radius_mm: h.collet_radius, outer_radius_mm: h.outer_radius },
    directions: DIRS, amplitudes: AMPS, rates, zeros: z, opposite_pairs: pairs,
    vector: { along_stud: Rx, square_to_stud: Ry, sag }, alpha,
    split: { along_stud: fx, square_to_stud: fy, constant_size: Math.hypot(fx.constant, fy.constant), constant_direction: Math.atan2(fy.constant, fx.constant) / D, swinging_size_at_220: Math.hypot(fx.swinging, fy.swinging) * Math.abs(U(220 * D)), swinging_direction: Math.atan2(fy.swinging, fx.swinging) / D },
    averaged_against_exact_period: { worst_gap_s_per_day: gap },
    com_path_um: [-300, -200, -100, 0, 100, 200, 300].map(a => [a, ...r.base.com(a * D).map(v => v * 1e6)]),
  };
}
// ---- collet part and stud part, split without assuming any curve --------------------------------------------------------
// Turn the pinning point round the collet in eight steps of an eighth of a turn (13.0625 to 13.9375 turns). What belongs to the collet
// turns with it, what belongs to the stud stays. The mean over the eight is the stud part, the first harmonic is the collet part.
out.split = {};
for (const id of ['A_plain', 'B_outer']) {
  const c = CASES[id], turns = Array.from({ length: 8 }, (_, i) => 13.5 + (i - 3.5) / 8), fine = Array.from({ length: 326 }, (_, i) => 20 + i);
  const R = turns.map(t => { const p = { ...c.params, hairspring: { ...c.params.hairspring, turns: t } }, r = sweep({ ...c, params: p }, { dirs: [0, 90, 180, 270], n: 73 }); return fine.map(a => [(r.f[0](a * D) - r.f[2](a * D)) / 2, (r.f[1](a * D) - r.f[3](a * D)) / 2]); });
  const harm = k => fine.map((_, q) => { let x = 0, y = 0; R.forEach((v, j) => { const g = 2 * Math.PI * k * turns[j], [a, b] = v[q]; x += (a * Math.cos(g) - b * Math.sin(g)) / 8; y += (a * Math.sin(g) + b * Math.cos(g)) / 8; }); return [x, y]; });
  const S = harm(0), C = harm(1), size = v => v.map(q => Math.hypot(...q)), at = a => a - 20;
  const ax = Math.atan2(C[0][1], C[0][0]), along = C.map(([x, y]) => x * Math.cos(ax) + y * Math.sin(ax)), across = C.map(([x, y]) => -x * Math.sin(ax) + y * Math.cos(ax)), z = [];
  for (let i = 1; i < along.length; i++) if (along[i - 1] * along[i] < 0) z.push(fine[i - 1] + along[i - 1] / (along[i - 1] - along[i]));
  const rest = Math.max(...[2, 3, 4, 5, 6].map(k => Math.max(...size(harm(k)))));
  out.split[id] = { swings: fine, stud_part: S, collet_part_along_its_axis: along, collet_part_across: across, collet_zeros_deg: z, largest_across: Math.max(...across.map(Math.abs)), other_harmonics_largest: rest,
    stud_size: { 20: size(S)[0], 100: size(S)[at(100)], 160: size(S)[at(160)], 220: size(S)[at(220)], 300: size(S)[at(300)], 330: size(S)[at(330)] }, collet_axis_from_collet_pin_deg: ax / D };
}
// poise error on the rim, for scale: 0.4 ug cm = 0.4e-11 kg m. Weight 90 degrees off is nothing; this is the worst direction.
{ const r = sweep(CASES.A_plain, { dirs: [0] }), m = 0.4e-11; out.poise_0p4_ug_cm = AMPS.map(A => { const a = A * D; return 86400 * m * G * J(1, a) / a / r.K; }); }

// ---- checks edge.md asks for, on run A and on the outer curve -----------------------------------------------------------
for (const id of ['A_plain', 'B_outer']) {
  const c = CASES[id], a = sweep(c), g2 = sweep(c, { g: 2 * G }), e2 = sweep(c, { elements: 400 }), n2 = sweep(c, { n: 193 }), za = a.f.map(f => zeros(f));
  let worst = 0, scale = 0; for (let i = 0; i < 8; i++) for (const A of AMPS) { const x = a.f[i](A * D), y = g2.f[i](A * D); worst = Math.max(worst, Math.abs(y - 2 * x)); scale = Math.max(scale, Math.abs(2 * x)); }
  const shift = b => { let m = 0, lost = 0; za.forEach((z, i) => { const w = zeros(b.f[i]); if (w.length !== z.length) lost++; else z.forEach((v, j) => m = Math.max(m, Math.abs(v - w[j]))); }); return { largest_shift_deg: m, directions_with_a_different_number_of_zeros: lost }; };
  // slope of the total energy, five point difference of two independent numbers of the solver, weight on minus weight off
  let slope = 0, big = 0; for (const i of [0, 1, 2]) for (const x of [-300, -160, -40, 25, 140, 220, 310]) {
    const h = 2e-3, E = (y, w) => a.s.solve(y, w).energy_J, d = w => (8 * (E(x * D + h, w) - E(x * D - h, w)) - (E(x * D + 2 * h, w) - E(x * D - 2 * h, w))) / (12 * h), w = a.w(DIRS[i]), o = [0, 0, 0];
    const T = a.s.solve(x * D, w).torque_Nm - a.s.solve(x * D, o).torque_Nm; slope = Math.max(slope, Math.abs(T + d(w) - d(o))); big = Math.max(big, Math.abs(T));
  }
  out.checks[id] = { double_g: { largest_miss_s_per_day: worst, of_largest_rate: scale, relative: worst / scale }, half_elements: shift(e2), half_theta_step: shift(n2), torque_is_energy_slope: { worst_Nm: slope, largest_weight_torque_Nm: big, relative: slope / big } };
}
out.seconds = (performance.now() - t0) / 1e3;
mkdirSync(new URL('../build/', import.meta.url), { recursive: true });
writeFileSync(new URL('../build/edge.json', import.meta.url), JSON.stringify(out, (k, v) => typeof v === 'number' ? +v.toPrecision(6) : v, 1));

// ---- table ---------------------------------------------------------------------------------------------------------
const F = (v, w = 7, d = 2) => v.toFixed(d).padStart(w);
for (const c of Object.values(out.cases)) {
  console.log(`\n${c.name}: ${c.spring.turns.toFixed(2)} turns, ${c.spring.length_mm.toFixed(1)} mm, ${c.spring.thickness_um.toFixed(1)} um, ${c.spring.mass_mg.toFixed(2)} mg`);
  console.log('swing  ' + DIRS.map(d => String(d).padStart(7)).join('') + '     sag');
  for (const a of [20, 60, 100, 130, 140, 150, 160, 170, 180, 200, 220, 240, 270, 300, 320, 330]) { const i = AMPS.indexOf(a); console.log(String(a).padStart(5) + '  ' + c.rates.map(r => F(r[i])).join('') + F(c.vector.sag[i], 8, 3)); }
  console.log('zeros  ' + c.zeros.map(z => z.map(v => v.toFixed(1)).join('/') || 'none').join('  '));
  const s = c.split; console.log(`constant part ${s.constant_size.toFixed(2)} s/d toward ${s.constant_direction.toFixed(0)} deg, swinging part at 220 ${s.swinging_size_at_220.toFixed(2)} s/d toward ${s.swinging_direction.toFixed(0)} deg, worst misfit of that split ${Math.max(s.along_stud.worst_misfit, s.square_to_stud.worst_misfit).toFixed(2)}`);
  console.log(`averaging formula against exact period: worst gap ${c.averaged_against_exact_period.worst_gap_s_per_day.toFixed(3)} s/d`);
}
for (const [k, v] of Object.entries(out.split)) { console.log(`\nsplit by turning the pinning point, ${CASES[k].name}\n  collet part: zeros ${v.collet_zeros_deg.map(q => q.toFixed(1)).join(', ')}; at 20: ${v.collet_part_along_its_axis[0].toFixed(2)}, 150: ${v.collet_part_along_its_axis[130].toFixed(2)}, 220: ${v.collet_part_along_its_axis[200].toFixed(2)}, 300: ${v.collet_part_along_its_axis[280].toFixed(2)} s/d; off its axis at most ${v.largest_across.toFixed(2)}\n  stud part, size: ` + Object.entries(v.stud_size).map(([a, q]) => `${a}: ${q.toFixed(2)}`).join('  ') + `; everything else at most ${v.other_harmonics_largest.toFixed(3)}`); }
console.log('\npoise error 0.4 ug cm, worst direction: ' + [20, 100, 150, 220, 300].map(a => a + ': ' + out.poise_0p4_ug_cm[AMPS.indexOf(a)].toFixed(2)).join('  '));
console.log('\nchecks'); for (const [k, v] of Object.entries(out.checks)) console.log(k, JSON.stringify(v, (q, x) => typeof x === 'number' ? +x.toPrecision(3) : x));
console.log(`\n${out.seconds.toFixed(1)} s`);
const bad = []; for (const [k, v] of Object.entries(out.checks)) {
  if (v.double_g.relative > 0.02) bad.push(k + ': double gravity does not double the answer');
  if (v.half_elements.largest_shift_deg > 1 || v.half_elements.directions_with_a_different_number_of_zeros) bad.push(k + ': a zero moves when the elements are halved');
  if (v.torque_is_energy_slope.relative > 1e-6) bad.push(k + ': torque is not the slope of the energy');
}
if (Math.abs(out.split.A_plain.collet_zeros_deg[0] - 163.8) > 0.5) bad.push('the collet zero in edge.md has drifted');
if (bad.length) { console.error('FAILED\n' + bad.join('\n')); process.exit(1); }
