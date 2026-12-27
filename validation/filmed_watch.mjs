#!/usr/bin/env node
// The largest miss, taken apart. A thesis filmed one new 6497-1 and gives a true swing of 192 degrees; the model swings far wider.
//   node validation/filmed_watch.mjs          writes build/filmed_watch.json, prints the table. Needs python for one row (another lift angle)
// 1. Everything the thesis measured goes into the engine, one at a time and together. Which one brings the swing down to 192?
// 2. How the 192 was read. The balance has three equal arms, so two pictures of it fix its turn only to within a third of a turn.
// Source: B. Naperkoski, Virginia Tech, 2022, https://vtechworks.lib.vt.edu/server/api/core/bitstreams/de16823f-d950-46e5-997c-22a892498e8f/content (PDF pages below)
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';
import { createEngine } from '../engine/engine.js';
import { makePositions } from '../engine/positions.js';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), at = (...p) => path.join(ROOT, ...p), json = f => JSON.parse(fs.readFileSync(at(f)));
const g = 9.80665, copy = x => JSON.parse(JSON.stringify(x));
const HOURS = 10 / 60;                                 // fully wound, then ten minutes (PDF p45); filmed from the back, in its case: lying, dial down

// What the thesis gives: validation/outside/thesis_6497.csv says which numbers it weighed, timed or filmed, which come out of its author's drawing and which were taken from elsewhere
const T6 = Object.fromEntries(fs.readFileSync(at('validation/outside/thesis_6497.csv'), 'utf8').split('\n').filter(l => l && l[0] !== '#').slice(1).map(l => [...l.matchAll(/(?:^|,)(?:"((?:[^"]|"")*)"|([^,]*))/g)].map(m => m[1] ?? m[2])).map(r => [r[0], { v: +r[2], unit: r[3], how: r[5], page: r[6], what: r[1] }]));
const THESIS = { guess: { v: 155, unit: 'mg', how: 'not theirs', what: 'balance, our guess until their weighed 199.0 mg went into movement.yaml' }, mass: T6.balance_mass, inertia: T6.balance_inertia, scaled: { ...T6.balance_inertia, v: T6.balance_inertia.v * T6.balance_mass.v / T6.balance_mass_drawn.v, how: 'drawn and weighed', what: 'the same, scaled up to the weighed balance' },
  fork: T6.fork_inertia, wheel: T6.wheel_inertia, lift: T6.lift, brake: T6.brake, friction: T6.friction, torque: T6.wheel_torque };
const SETS = { ours: [], 'before the scale': ['guess'], inertia: ['inertia'], scaled: ['scaled'], fork: ['fork'], wheel: ['wheel'], lift: ['lift'], brake: ['brake'], 'all it measured': ['mass', 'scaled', 'fork', 'wheel', 'lift', 'brake'], friction: ['friction'], torque: ['torque'], 'all it used': ['mass', 'inertia', 'fork', 'wheel', 'lift', 'brake', 'friction', 'torque'] };

function spinDown() {                                  // measured: slowing at two speeds, rad/s2
  const rows = fs.readFileSync(at('validation/outside/spin_down_6497.csv'), 'utf8').split('\n').filter(l => /^\d/.test(l)).map(l => l.split(',').map(Number));
  return w => { const i = Math.max(1, rows.findIndex(r => r[1] <= w)), a = rows[i - 1], b = rows[i]; return a[2] + (a[1] - w) / (a[1] - b[1]) * (b[2] - a[2]); };
}
// Give positions.js the pivot end and the air gap that make it brake as the real balance did, at 15 rad/s and at 75, the top speed of a swing of 270 degrees.
function brakeLike(params) {
  const real = spinDown(), I = params.balance.inertia * 1e-10, kg = params.balance.mass * 1e-6, P = copy(params), want = [15, 75].map(w => real(w) * I);
  const torque = w => { const f = makePositions(P).fast; return f.end_Nm_per_N * kg * g + (f.viscous + f.air_linear) * w + f.air_square * w * w; };
  const solve = (key, lo, hi, f) => { for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; P.balance[key] = m; if (f() > 0) hi = m; else lo = m; } };
  for (let k = 0; k < 12; k++) { solve('rim_gap', 0.05, 8, () => want[1] - torque(75)); solve('end_flat_radius', 0, 0.055, () => torque(15) - want[0]); }
  return { params: P, fit: { rim_gap: P.balance.rim_gap, end_flat_radius: P.balance.end_flat_radius, off_at: Object.fromEntries([15, 45, 75, 100].map(w => [w, torque(w) / (real(w) * I) - 1])) } };
}
function run({ keys, torqueFactor }) {
  let P = copy(workerData.P), fit = null; const G = copy(workerData.G), T = THESIS, has = k => keys.includes(k), opt = {};
  if (has('guess')) P.balance.mass = 155; if (has('mass')) P.balance.mass = T.mass.v; if (has('inertia')) P.balance.inertia = T.inertia.v; if (has('scaled')) P.balance.inertia = T.scaled.v;
  if (has('fork')) opt.leverInertia = T.fork.v; if (has('wheel')) opt.wheelInertia = T.wheel.v;
  if (has('friction')) { P.escapement.friction_ruby_steel = T.friction.v; opt.mu_jewel = T.friction.v; }
  if (has('lift')) G.escapement = JSON.parse(execFileSync('python', ['-c', `import json,sys\nfrom watch import params, escapement_geometry as e\nG=e.build(params.load({"beat.lift_angle":${T.lift.v}}))\nprint(json.dumps(e.clean(G)))`], { cwd: ROOT, env: { ...process.env, PYTHONPATH: ROOT }, encoding: 'utf8', maxBuffer: 1e8 })).escapement ?? (() => { throw new Error('no escapement came back'); })();
  if (has('brake')) { const b = brakeLike(P); P = b.params; fit = b.fit; }
  let sim = createEngine(P, G, { ...opt, set: { gravity: [0, 0, -g] } }); const wound = s => s.set({ windTurns: s.info.fullTurns - HOURS / s.info.hoursPerTurn }), quick = { seconds: 2, tol: 0.05, start: 290 }; wound(sim);
  const T0 = sim.readout().escape_torque_Nm, eff = sim.readout().train_efficiency; let factor = torqueFactor ?? 1; if (has('torque')) factor = T.torque.v * 1e-6 / T0;
  if (factor !== 1) { sim = createEngine(P, G, { ...opt, train_efficiency: eff * factor, set: { gravity: [0, 0, -g] } }); wound(sim); }
  const r = sim.settle(quick);
  return { swing: r.amplitude_deg, machine: r.machine.amplitude_deg, knocks: sim.state.broken?.kind ?? null, escape_torque_uNm: r.escape_torque_Nm * 1e6, lift: r.lift_angle_deg, ...(fit ? { fit } : {}) };
}
if (!isMainThread) parentPort.on('message', j => parentPort.postMessage({ id: j.id, out: run(j) }));
else if (process.argv[1] === fileURLToPath(import.meta.url)) await main();

async function main() {
  const jobs = Object.fromEntries(Object.entries(SETS).map(([k, keys]) => [k, { keys }])); for (const f of [0.3, 0.4, 0.5]) jobs[`x${f}`] = { keys: [], torqueFactor: f };
  const ids = Object.keys(jobs), R = Object.fromEntries(ids.map(k => [k, null])) /* one order, whoever ends first */, workerData = { P: json('build/params.json'), G: json('build/geometry.json') }; let next = 0;
  await Promise.all([0, 1, 2, 3].map(() => new Promise((ok, no) => { const w = new Worker(fileURLToPath(import.meta.url), { workerData }), give = () => next < ids.length ? w.postMessage({ id: ids[next], ...jobs[ids[next++]] }) : (w.terminate(), ok()); w.on('message', m => { R[m.id] = m.out; give(); }); w.on('error', no); give(); })));
  const fs_ = [0.3, 0.4, 0.5].map(f => [f, R[`x${f}`].swing]), said = T6.swing.v, k = fs_.findIndex(x => x[1] > said), [a, b] = k > 0 ? [fs_[k - 1], fs_[k]] : [fs_[0], fs_[1]], need = a[0] + (said - a[1]) / (b[1] - a[1]) * (b[0] - a[0]);
  // two rest pictures, 24.71 degrees apart between arms that look alike: the full travel is any multiple of 120 degrees, more or less 24.71
  const gap = 24.71, could = [3, 4, 5, 6].flatMap(n => [120 * n - gap, 120 * n + gap]).map(x => x / 2).filter(x => x > 160 && x < 350);
  // what the lever would have to pass on at each of those swings, by the thesis's own running down of the balance: what the balance loses in a beat over what the wheel is given
  const real = spinDown(), I = THESIS.scaled.v * 1e-10, w0 = 2 * Math.PI * 2.5, given = R.ours.escape_torque_uNm * 1e-6 * Math.PI / 15;
  const share = could.map(A => { let W = 0; const n = 400, top = A * Math.PI / 180 * w0; for (let i = 0; i < n; i++) { const w = top * Math.sin(Math.PI * (i + 0.5) / n); W += real(Math.max(w, 0.75)) * I * w * 0.2 / n; } return W / given; });
  const out = { about: 'node validation/filmed_watch.mjs. src: computed; thesis numbers: B. Naperkoski, Virginia Tech, 2022', said, hours: HOURS, thesis: THESIS, runs: R, torque_share_for_192: need, could_also_be: could.map((A, i) => ({ swing: A, lever_passes: share[i] })) };
  fs.writeFileSync(at('build/filmed_watch.json'), JSON.stringify(out, null, 1) + '\n');
  for (const [k, keys] of Object.entries(SETS)) console.log(k.padEnd(18), `true ${R[k].swing.toFixed(1)}`.padEnd(12), `machine ${R[k].machine.toFixed(1)}`.padEnd(15), (R[k].swing - R.ours.swing).toFixed(1).padStart(6), ' ', keys.length === 1 ? `${THESIS[keys[0]].how}: ${THESIS[keys[0]].what}${THESIS[keys[0]].v ? `, ${+THESIS[keys[0]].v.toFixed(3)} ${THESIS[keys[0]].unit}` : ''}` : keys.join(', '), R[k].knocks ?? '', R[k].fit ? JSON.stringify(R[k].fit) : '');
  console.log(`192 degrees needs ${(need * 100).toFixed(0)} percent of our torque at the escape wheel`, fs_.map(x => x.map(y => y.toFixed(1)).join(': ')).join(', ')); console.log('the pictures fit a swing of', could.map((x, i) => `${x.toFixed(1)} (lever passes ${(share[i] * 100).toFixed(0)} %)`).join(', '));
}
