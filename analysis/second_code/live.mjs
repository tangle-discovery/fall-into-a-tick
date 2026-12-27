#!/usr/bin/env node
// Asks the live engine the questions the second code answers, and writes live.json. No number is typed here except the grid that is asked for.
//   node live.mjs        reads build/params.json, build/geometry.json and engine/
import fs from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { createEngine, perfectSpring, ENGINE_DEFAULTS } from '../../engine/engine.js';
import { makeHairspring, freePeriod, rateSecondsPerDay } from '../../engine/hairspring.js';
import { makeTrain } from '../../engine/train.js';
import { makePositions, POSITIONS as GRAVITY } from '../../engine/positions.js';

const HERE = path.dirname(fileURLToPath(import.meta.url)), ROOT = path.resolve(HERE, '../..'), DEG = Math.PI / 180, g = 9.80665;
const NAME = { dial_up: 'CH dial up', dial_down: 'FH dial down', crown_up: '3H crown up', crown_down: '9H crown down', twelve_up: '12H', six_up: '6H' };   // the names in rate2.py
const POSITIONS = Object.fromEntries(Object.entries(NAME).map(([k, n]) => [n, GRAVITY[k]]));
const read = f => JSON.parse(fs.readFileSync(path.join(ROOT, 'build', f))), params = read('params.json'), geometry = read('geometry.json');
const sha = f => createHash('sha1').update(fs.readFileSync(path.join(ROOT, 'engine', f))).digest('hex').slice(0, 12), t0 = Date.now();
const val = o => (o !== null && typeof o === 'object' && 'v' in o) ? o.v : o, nominal = 7200 / val(params.beat.beats_per_hour);
const R = { stamp: execFileSync('python', [path.join(HERE, 'inputs.py'), '--params'], { encoding: 'utf8' }).trim(),
  engine: Object.fromEntries(['engine.js', 'hairspring.js', 'positions.js', 'mainspring.js', 'train.js'].map(f => [f, sha(f)])) };

// what stops the balance, as the engine's hot loop has it, at 20 C, new oil, sea level
R.loss_constants = { ...makePositions(params).fast, wire_per_radian: ENGINE_DEFAULTS.spring_loss_factor, mu_lever_pivot: ENGINE_DEFAULTS.mu_lever_pivot };
{ const t = makeTrain(params, { oilYears: 0 }); R.train = { efficiency: t.efficiency, efficiency_back: t.efficiency_back, back_ratio: 1 / (t.efficiency * t.efficiency_back), inertia_mgcm2: t.inertia_mg_cm2 }; }
R.jewel_deg = val(params.layout?.line_of_centres ?? 90) - 180;      // where the impulse jewel points at rest: the engine puts the heavy spot there

// the hairspring by itself: torque, side force, free rate against swing, and what its weight does in four standing positions
const S = makeHairspring(params), G4 = Object.entries(POSITIONS).filter(([, v]) => !v[2]), amps = [120, 150, 180, 220, 250, 270, 300, 320];
const table = gravity => S.table({ thetaMax: 330 * DEG, n: 81, gravity }), T0 = table([0, 0, 0]);
const day = (t, a, o) => rateSecondsPerDay(freePeriod(t, a * DEG, o).period, nominal), free = amps.map(a => day(T0, a)), still = amps.map(a => day(T0, a, { springInertia: false }));
R.spring = { thickness_mm: S.thickness_m * 1e3, EI_over_L: S.linear_stiffness, mass_mg: S.mass_kg * 1e6, amps_deg: amps, iso: free, iso_without_moving_mass: still,
  rows: [-300, -270, -180, -90, 90, 180, 270, 300].map(d => [d, T0.torque(d * DEG) * 1e6, ...T0.force(d * DEG).map(x => x * 1e6)]),
  weight: Object.fromEntries(G4.map(([k, v]) => { const t = table(v); return [k, amps.map((a, i) => day(t, a) - free[i])]; })) };
console.log(`spring  ${Date.now() - t0} ms`);

// the watch: made with the push of the train levelled out, because the second code has no train ripple
const make = (set, opt = {}) => createEngine(params, geometry, { ...opt, set: { trainRipple: false, ...set } });
const turnsAt = (s, h) => s.info.fullTurns - Math.max(0.5, h / s.info.hoursPerTurn);
const look = s => { const r = s.readout(), L = s.loss, wheel = L.given - L.train; return { amp_deg: r.amplitude_deg, machine_deg: r.machine.amplitude_deg, rate: r.rate_s_per_day, barrel_Nmm: r.barrel_torque_Nmm, escape_torque_uNm: r.escape_torque_Nm * 1e6, train_efficiency: r.train_efficiency,
  passes: (L.air + L.pivot + L.pivot_oil + L.wire) / (L.given * r.train_efficiency), tick_ms: r.machine.first_to_loudest_ms, lift_deg: r.lift_angle_deg, loss_share: Object.fromEntries(Object.keys(L).filter(k => !['given', 'train'].includes(k)).map(k => [k, L[k] / wheel])) }; };

// escapement alone: a perfect spring, no gravity, no poise error, and mainsprings of three strengths. The balance finds its own swing.
R.escapement = [];
for (const strength of [0.6, 0.8, 1.0]) { const s = make({ gravity: [0, 0, g], poise: { ug_cm: 0, angle: 0 }, springStrength: strength }, { spring: perfectSpring(params) }); s.settle({ seconds: 2, tol: 0.2 }); R.escapement.push(look(s)); }
console.log(`escapement  ${Date.now() - t0} ms`);

// the whole watch
R.positions = {};
let last = 270;
for (const h of [0, 24]) { const q = R.positions[h] = {}; for (const [k, grav] of Object.entries(POSITIONS)) { if (k === 'FH dial down') { q[k] = q['CH dial up']; continue; }   // nothing in the engine tells the two apart
    const s = make({ gravity: grav }); s.set({ windTurns: turnsAt(s, h) }); s.settle({ seconds: 2, start: last, tol: 0.2 }); q[k] = look(s); last = q[k].amp_deg; } }
console.log(`positions  ${Date.now() - t0} ms`);
fs.writeFileSync(path.join(HERE, 'live.json'), JSON.stringify(R, null, 1) + '\n');
for (const h of [0, 24]) console.log(`${h} h  ` + Object.entries(R.positions[h]).map(([k, r]) => `${k} ${r.amp_deg.toFixed(1)} deg ${r.rate.toFixed(2)}`).join('   '));
console.log(`wrote live.json in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
