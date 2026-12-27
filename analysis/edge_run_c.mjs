// Edge question, run C (edge.md): escapement, spring, air and pivots together, hanging. One command: node analysis/edge_run_c.mjs
// Eight directions of gravity, swings from 130 to 310 degrees, four watches: poised without pins, poised with the index pins, and with
// the pins and 8 ug cm on the balance at two angles. For each, the swing where opposite directions agree in rate, beside
// the same crossing for the spring and the heavy spot alone (exact free period, no escapement, no drag).
//
// The barrel torque is stepped, and each reading is taken with the balance held near its swing: for every swing the torque that keeps it
// there is found first, then the watch runs 3 s to forget the start and is read for 4 s. engine.settle() is not used. The push is the
// mean of the train (trainRipple off): the ripple of the teeth would sit in the drift that tells us the torque is right.
import { readFileSync, writeFileSync } from 'node:fs';
import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';
import { makeHairspring, freePeriod, rateSecondsPerDay } from '../engine/hairspring.js';
import { createEngine, compileSpring } from '../engine/engine.js';
const D = Math.PI / 180, G = 9.80665, U = new URL('../build/', import.meta.url), read = f => JSON.parse(readFileSync(new URL(f, U)));
const P = read('params.json'), X = read('geometry.json');
if (process.env.FORK_MG !== undefined) (X.escapement ?? X).fork.mass_mg = +process.env.FORK_MG;   // FORK_MG=0: the same runs with a fork that weighs nothing (its inertia kept). Prints, writes no file
const DIRS = [0, 45, 90, 135, 180, 225, 270, 315], SWINGS = [130, 160, 190, 220, 250, 280, 310];
const CASES = [['no_pins', 'poised, no pins', { freeSprung: true }, 0, 0], ['pins', `poised, pins with ${P.hairspring.pin_gap} mm of play`, {}, 0, 0], ['poise_0', '8 ug cm at the impulse jewel, pins', {}, 8, 0], ['poise_90', '8 ug cm 90 degrees from the jewel, pins', {}, 8, Math.PI / 2]];
const jewel = ((P.layout?.line_of_centres ?? 90) - 180) * D;
const steady = { turns: 60, torque: t => t < 59 ? t : 20 };                       // a "mainspring" whose torque is what we ask for: 19.13/20 N mm a turn

function readAll(dirs) {
  const rows = [], held = {};                                                     // torque that held each swing last time: it hardly depends on the direction
  for (const [id, , opt, ug, angle] of CASES) {
    const s = makeHairspring(P, opt);
    for (const d of dirs) {
      const g = [G * Math.cos(d * D), G * Math.sin(d * D), 0], tab = s.table({ thetaMax: 350 * D, n: 81, gravity: g });
      const sim = createEngine(P, X, { spring: compileSpring(tab, s), mainspring: steady, set: { gravity: g, windTurns: 20, trainRipple: false } }); sim.set({ poise: { ug_cm: ug, angle } });
      const m = ug * 1e-11, extra = m ? th => -m * (Math.cos(jewel + angle + th) * g[0] + Math.sin(jewel + angle + th) * g[1]) : null;
      let turns = 6;
      for (const A of SWINGS) {
        // torque that holds this swing: two corrections from the drift between the 1st and the 3rd second
        const run = t => { sim.set({ windTurns: t }); sim.reset(A); sim.step(1); const a = sim.state.amplitude_deg; sim.step(1.6); return sim.state.amplitude_deg - a; };
        let t0 = held[A] ?? turns, f0 = run(t0), t1 = t0, f1 = f0;
        if (Math.abs(f0) > 0.12) { t1 = t0 * (f0 > 0 ? 0.92 : 1.09); f1 = run(t1); }
        for (let k = 0; k < 3 && Math.abs(f1) > 0.12; k++) { const t2 = Math.max(0.5, Math.min(55, t1 - f1 * (t1 - t0) / (f1 - f0 || 1e-9))); t0 = t1; f0 = f1; t1 = t2; f1 = run(t1); }
        turns = held[A] = t1; sim.step(0.6); sim.clearLog(); sim.step(4); const r = sim.readout();
        if (process.env.PROGRESS) process.stderr.write(`${id} ${d} ${A} ${(process.cpuUsage().user / 1e6).toFixed(0)} s cpu\n`);
        rows.push({ id, d, A, swing: r.amplitude_deg, rate: r.rate_s_per_day, beat_ms: r.beat_error_ms, torque: r.barrel_torque_Nmm, broken: sim.state.broken?.kind ?? null, free: rateSecondsPerDay(freePeriod(tab, r.amplitude_deg * D, { extra }).period, 0.4) });
      }
    }
  }
  return rows;
}
// value of a curve through points sorted by x, straight between them
const at = (xs, ys, x) => { let i = 0; while (i < xs.length - 2 && xs[i + 1] < x) i++; return ys[i] + (ys[i + 1] - ys[i]) * (x - xs[i]) / (xs[i + 1] - xs[i]); };
function crossings(f, lo = 125, hi = 315) { const z = []; let p = f(lo); for (let a = lo + 1; a <= hi; a++) { const v = f(a); if (p * v < 0) z.push(a - 1 + p / (p - v)); p = v; } return z; }

if (!isMainThread) { parentPort.postMessage(readAll(workerData)); } else {
  const t0 = performance.now();
  const parts = await Promise.all([[0, 180, 45, 225], [90, 270, 135, 315]].map(w => new Promise((ok, no) => { const k = new Worker(new URL(import.meta.url), { workerData: w }); k.on('message', ok); k.on('error', no); })));
  const rows = parts.flat(), out = { about: 'node analysis/edge_run_c.mjs. direction of gravity in the movement frame: 0 crown down, 90 twelve up, 180 crown up, 270 six up', src: 'computed', swings: SWINGS, rows, cases: {} };
  for (const [id, name] of CASES) {
    const get = (d, k) => rows.filter(r => r.id === id && r.d === d).sort((a, b) => a.swing - b.swing).map(r => r[k]);
    const line = (d, k) => { const x = get(d, 'swing'), y = get(d, k); return a => at(x, y, a); };
    const pairs = [0, 45, 90, 135].map(d => { const w = crossings(a => line(d, 'rate')(a) - line(d + 180, 'rate')(a)), f = crossings(a => line(d, 'free')(a) - line(d + 180, 'free')(a)); const worst = Math.max(...SWINGS.map(a => Math.abs((line(d, 'rate')(a) - line(d + 180, 'rate')(a)) - (line(d, 'free')(a) - line(d + 180, 'free')(a))))); return { pair: [d, d + 180], watch: w, alone: f, shift: w.length && w.length === f.length ? w.map((v, i) => v - f[i]) : null, largest_change_of_the_difference: worst }; });
    const spread = SWINGS.map(a => { const v = DIRS.map(d => line(d, 'rate')(a)); return Math.max(...v) - Math.min(...v); });
    out.cases[id] = { name, pairs, spread_over_eight: spread };
    console.log(`\n${name}\nswing  ` + DIRS.map(d => String(d).padStart(8)).join('') + '   spread'); SWINGS.forEach((a, i) => console.log(String(a).padStart(5) + '  ' + DIRS.map(d => line(d, 'rate')(a).toFixed(2).padStart(8)).join('') + spread[i].toFixed(1).padStart(9)));
    pairs.forEach(q => console.log(`  ${q.pair.join(' and ').padEnd(12)} cross in the running watch at ${q.watch.map(v => v.toFixed(1)).join(', ') || 'no swing'}; spring and spot alone at ${q.alone.map(v => v.toFixed(1)).join(', ') || 'no swing'}; escapement changes their difference by at most ${q.largest_change_of_the_difference.toFixed(2)} s/day`));
  }
  const bad = rows.filter(r => r.broken); if (bad.length) console.log('\nstopped or broken: ' + bad.map(r => `${r.id} ${r.d} ${r.A} ${r.broken}`).join('; '));
  out.worst_miss_of_swing_deg = Math.max(...rows.map(r => Math.abs(r.swing - r.A))); out.seconds = (performance.now() - t0) / 1e3; if (process.env.FORK_MG === undefined) writeFileSync(new URL('edge_c.json', U), JSON.stringify(out, (k, v) => typeof v === 'number' ? +v.toPrecision(7) : v, 1) + '\n');
  console.log(`\nworst distance of a reading from its swing ${out.worst_miss_of_swing_deg.toFixed(1)} deg, ${out.seconds.toFixed(0)} s`);
}
