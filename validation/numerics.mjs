#!/usr/bin/env node
// How much of each quoted number is arithmetic: the same watch run again with a finer grid in every place there is a grid.
//   node validation/numerics.mjs      writes build/numerics.json; `python validation/check_headlines.py --freeze` takes its tolerances from there
// Four refinements, one at a time: steps in time halved; twice the pieces in the hairspring and twice the knots in its table; twice the pieces and points
// in the mainspring; a tighter search for the steady swing, watched twice as long. The four changes are added up without regard to sign.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';
import { createEngine, buildSpring, ENGINE_DEFAULTS } from '../engine/engine.js';
import { makeMainspring } from '../engine/mainspring.js';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), json = f => JSON.parse(fs.readFileSync(path.join(ROOT, f))), g = 9.80665;
const POS = { CH: [0, 0, g], FH: [0, 0, -g], '3H': [-g, 0, 0], '6H': [0, -g, 0], '9H': [g, 0, 0], '12H': [0, g, 0] }, KINDS = ['as run', 'time', 'wire', 'mainspring', 'search'];

function run({ kind, pos, hours }) {
  const { P, G } = workerData, opt = { set: { gravity: POS[pos] } };
  if (kind === 'time') { opt.h_contact = ENGINE_DEFAULTS.h_contact / 2; opt.h_free = ENGINE_DEFAULTS.h_free / 2; }
  if (kind === 'mainspring') opt.mainspring = makeMainspring(P, { elements: 440, points: 128 });
  if (kind === 'wire') { const s = createEngine(P, G, opt); opt.spring = buildSpring(P, { ...s.springSpec(), elements: 280, knots: 161 }); }
  const s = createEngine(P, G, opt); s.set({ windTurns: s.info.fullTurns - Math.max(0.5, hours / s.info.hoursPerTurn) });
  const r = s.settle(kind === 'search' ? { seconds: 8, tol: 0.005 } : {}), push = s.noises().map(n => n.knocks.find(k => ['jewel_impulse', 'tooth_strikes'].includes(k.kind) && k.t_ms > 1.2)?.t_ms);
  s.clearLog(); s.step(20 * 0.5 / s.settings.freq); const L = s.loss, useful = L.air + L.pivot + L.pivot_oil + L.wire, wheel = L.given - L.train;
  return { swing: r.amplitude_deg, machine: r.machine.amplitude_deg, rate: r.rate_s_per_day, lift: r.lift_angle_deg, landing_ms: r.machine.first_to_loudest_ms, push_ms: (push[0] + push[1]) / 2, barrel_nJ: L.given / 20 * 1e9, train: wheel / L.given, lever: useful / wheel, whole: useful / L.given, torque: r.barrel_torque_Nmm, thickness_um: s.spring.thickness_mm * 1e3 };
}
if (!isMainThread) parentPort.on('message', j => parentPort.postMessage({ id: j.id, out: run(j) }));
else {
  const jobs = {}; for (const kind of KINDS) for (const hours of [0, 24]) for (const pos of ['CH', '3H', '6H', '9H', '12H']) jobs[`${kind}|${pos}|${hours}`] = { kind, pos, hours };
  const ids = Object.keys(jobs), R = {}, workerData = { P: json('build/params.json'), G: json('build/geometry.json') }; let next = 0;   // read once: others may rebuild them while this runs
  await Promise.all([0, 1, 2, 3].map(() => new Promise((ok, no) => { const w = new Worker(fileURLToPath(import.meta.url), { workerData }), give = () => next < ids.length ? w.postMessage({ id: ids[next], ...jobs[ids[next++]] }) : (w.terminate(), ok()); w.on('message', m => { R[m.id] = m.out; give(); }); w.on('error', no); give(); })));
  const out = {}; for (const hours of [0, 24]) for (const pos of ['CH', '3H', '6H', '9H', '12H']) { const a = R[`as run|${pos}|${hours}`]; out[`${pos}@${hours}`] = Object.fromEntries(Object.keys(a).map(q => { const by = Object.fromEntries(KINDS.slice(1).map(k => [k, R[`${k}|${pos}|${hours}`][q] - a[q]])); return [q, { value: a[q], sum: Object.values(by).reduce((x, y) => x + Math.abs(y), 0), by }]; })); }
  const e = json('build/edge.json'), worst = Object.fromEntries(['CH@0', '6H@0', 'CH@24', '6H@24'].map(k => [k, Object.fromEntries(Object.entries(out[k]).map(([q, v]) => [q, +v.sum.toPrecision(3)]))]));
  fs.writeFileSync(path.join(ROOT, 'build/numerics.json'), JSON.stringify({ about: 'node validation/numerics.mjs. src: computed. sum: how far a number moves when every grid is made twice as fine', runs: out, edge: { zero_deg: e.checks.A_plain.half_elements.largest_shift_deg, stud: e.cases.A_plain.split.constant_size * e.checks.A_plain.double_g.relative, from: 'build/edge.json, its own checks: half the pieces, twice the gravity' } }, null, 1) + '\n');
  console.log(JSON.stringify(worst, null, 1));
}
