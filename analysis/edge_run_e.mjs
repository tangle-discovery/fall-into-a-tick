// Edge question, run E (edge.md): three springs in the running watch. One command: node analysis/edge_run_e.mjs, writes build/edge_e.json
// As ETA draws it, whole coils at the pins, and the silent stud of run D. Same balance, each retimed by the solver. Lying and eight hanging directions, held at
// 150, 200, 250 and 300 degrees by the torque that swing needs. Balance in poise; what a heavy spot adds is worked out from the exact free period. Then each watch as it runs
// by itself, fully wound and after 24 h, lying and standing. All computed.
import { readFileSync, writeFileSync } from 'node:fs';
import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';
import { makeHairspring, freePeriod, rateSecondsPerDay } from '../engine/hairspring.js';
import { SPRINGS } from '../engine/springs.js';
import { createEngine, compileSpring } from '../engine/engine.js';
const D = Math.PI / 180, G = 9.80665, U = new URL('../build/', import.meta.url), read = f => JSON.parse(readFileSync(new URL(f, U))), P = read('params.json'), X = read('geometry.json');
const DIRS = [0, 45, 90, 135, 180, 225, 270, 315], SWINGS = [150, 200, 250, 300], IDS = Object.keys(SPRINGS), LIE = [0, 0, G], hang = d => [G * Math.cos(d * D), G * Math.sin(d * D), 0], mean = v => v.reduce((a, b) => a + b, 0) / v.length;
const jewel = ((P.layout?.line_of_centres ?? 90) - 180) * D, flat = { turns: 60, torque: t => t < 59 ? t : 20 }, UG = P.balance.poise_error;
const free = (tab, a, extra) => rateSecondsPerDay(freePeriod(tab, a * D, { extra }).period, 0.4);

function one([id, dir]) {
  const g = dir === 'lying' ? LIE : hang(dir), s = makeHairspring(P, SPRINGS[id].options), tab = s.table({ thetaMax: 350 * D, n: 81, gravity: g }), rows = [];
  if (SPRINGS[id].lift_mm) tab.touch = null;                            // the solver sees the lifted curve lie on the coils it passes over; clear() below looks at each plane by itself
  const spring = compileSpring(tab, s);
  const watch = main => { const e = createEngine(P, X, { spring, ...(main ? { mainspring: main } : {}), set: { gravity: g, trainRipple: false } }); e.set({ poise: { ug_cm: 0, angle: 0 } }); return e; };
  const sim = watch(flat); let last = 5;
  for (const A of SWINGS) {                                             // the torque that holds this swing, as in run C
    const run = t => { sim.set({ windTurns: t }); sim.reset(A); sim.step(1); const a = sim.state.amplitude_deg; sim.step(1.6); return sim.state.amplitude_deg - a; };
    let t0 = last * 1.35, f0 = run(t0), t1 = t0, f1 = f0; if (Math.abs(f0) > 0.12) { t1 = t0 * (f0 > 0 ? 0.92 : 1.09); f1 = run(t1); }
    for (let k = 0; k < 6 && Math.abs(f1) > 0.12; k++) { const t2 = Math.max(0.5, Math.min(55, t1 - f1 * (t1 - t0) / (f1 - f0 || 1e-9))); t0 = t1; f0 = f1; t1 = t2; f1 = run(t1); }
    last = t1; sim.step(0.6); sim.clearLog(); sim.step(4); const r = sim.readout(), own = free(tab, r.amplitude_deg);
    // the rate at exactly A: what was read, moved along the spring's own curve
    rows.push({ A, swing: r.amplitude_deg, rate: r.rate_s_per_day - own + free(tab, A), alone: free(tab, A), torque: r.barrel_torque_Nmm, broken: sim.state.broken?.kind ?? null, spot: [0, 90].map(w => { const m = UG * 1e-11; return g[2] ? 0 : free(tab, A, th => -m * (Math.cos(jewel + w * D + th) * g[0] + Math.sin(jewel + w * D + th) * g[1])) - free(tab, A); }) });
  }
  const by = []; if (dir === 'lying' || dir % 90 === 0) for (const h of [0, 24]) { const e = watch(); e.set({ windTurns: e.info.fullTurns - Math.max(0.5, h / e.info.hoursPerTurn) }); e.reset(dir === 'lying' ? 315 : 265); let a = 0, d = 9, t = 0; e.step(2); a = e.state.amplitude_deg; while (t < 120 && Math.abs(d) > 0.08) { e.step(4); t += 4; d = e.state.amplitude_deg - a; a += d; } e.clearLog(); e.step(4); const r = e.readout(); by.push({ h, swing: r.amplitude_deg, rate: r.rate_s_per_day, broken: e.state.broken?.kind ?? null }); }
  return { id, dir, rows, by, thickness_um: s.thickness_m * 1e6, length_mm: s.length_m * 1e3, touch: tab.touch ? tab.touch.theta / D : null };
}
// smallest room between coils, um, metal to metal, in the flat part and in the lifted curve: every piece against every other, 1400 pieces
function clear(options) {
  const s = makeHairspring(P, { ...options, elements: 1400 }), lift = options.terminalCurve.l.reduce((a, b) => a + b, 0) * P.hairspring.outer_radius * 1e-3, best = [Infinity, Infinity];
  for (const deg of [-300, -150, 0, 150, 300]) {
    const q = s.solve(deg * D, LIE).shape, a = [0]; for (let i = 1; i < q.length; i++) a.push(a[i - 1] + Math.hypot(q[i][0] - q[i - 1][0], q[i][1] - q[i - 1][1]));
    const cut = a.at(-1) - lift;
    for (let i = 0; i < q.length; i++) for (let j = i + 1; j < q.length - 1; j++) {
      const up = a[i] >= cut; if (a[j] - a[i] < 3e-3 || up !== a[j] >= cut) continue;
      const x = q[j][0] - q[i][0], y = q[j][1] - q[i][1], u = q[j + 1][0] - q[j][0], v = q[j + 1][1] - q[j][1], t = Math.max(0, Math.min(1, -(x * u + y * v) / (u * u + v * v)));
      best[+up] = Math.min(best[+up], (Math.hypot(x + t * u, y + t * v) - s.thickness_m) * 1e6);
    }
  }
  return best;
}
if (!isMainThread) { parentPort.on('message', j => parentPort.postMessage(one(j))); } else {
  const t0 = performance.now(), jobs = IDS.flatMap(id => ['lying', ...DIRS].map(d => [id, d])), all = []; let next = 0;
  await Promise.all([0, 1].map(() => new Promise((ok, no) => { const w = new Worker(new URL(import.meta.url)), give = () => next < jobs.length ? w.postMessage(jobs[next++]) : (w.terminate(), ok()); w.on('message', r => { all.push(r); if (process.env.PROGRESS) process.stderr.write(`${r.id} ${r.dir}\n`); give(); }); w.on('error', no); give(); })));
  const out = { about: 'node analysis/edge_run_e.mjs. Directions of gravity: 0 crown down, 90 twelve up, 180 crown up, 270 six up', src: 'computed', runs: all, table: {} }, f = v => (v >= 0 ? '+' : '') + v.toFixed(1);
  const get = (id, d) => all.find(r => r.id === id && r.dir === d), cross = (id, d) => { const a = get(id, d).rows, b = get(id, d + 180).rows, v = a.map((r, i) => r.rate - b[i].rate), z = []; for (let i = 1; i < v.length; i++) if (v[i] * v[i - 1] < 0) z.push(SWINGS[i - 1] + 50 * v[i - 1] / (v[i - 1] - v[i])); return z; };
  for (const id of IDS) {
    const L = get(id, 'lying'), H = DIRS.map(d => get(id, d)), T = out.table[id] = SWINGS.map((A, i) => { const h = H.map(q => q.rows[i].rate), spot = [0, 1].map(k => { const w = H.map(q => q.rows[i].rate + q.rows[i].spot[k]); return Math.max(...w) - Math.min(...w); }); return { A, lying_against_300: L.rows[i].rate - L.rows.at(-1).rate, spring_alone: L.rows[i].alone - L.rows.at(-1).alone, hanging_less_lying: mean(h) - L.rows[i].rate, worst_pair: Math.max(...h) - Math.min(...h), with_spot: spot }; });
    console.log(`\n${SPRINGS[id].name}: ${L.length_mm.toFixed(1)} mm of wire, ${L.thickness_um.toFixed(1)} um${L.touch ? `, coils touch at ${L.touch.toFixed(0)}` : ''}\n  swing                               ` + SWINGS.map(a => String(a).padStart(8)).join(''));
    for (const [n, k] of [['lying, against 300', 'lying_against_300'], ['  of which the spring alone', 'spring_alone'], ['mean of eight hanging, less lying', 'hanging_less_lying']]) console.log('  ' + n.padEnd(36) + T.map(q => f(q[k]).padStart(8)).join(''));
    console.log('  ' + 'largest difference between hanging'.padEnd(36) + T.map(q => q.worst_pair.toFixed(1).padStart(8)).join('')); console.log('  ' + `  with ${UG} ug cm at, or square to, the jewel`.padEnd(44) + T.map(q => q.with_spot.map(x => x.toFixed(1)).join(' / ')).join('   '));
    console.log('  opposite pairs cross at ' + [0, 45, 90, 135].map(d => cross(id, d).map(z => z.toFixed(0)).join('/') || 'none').join(', ') + ' (straight lines between four swings)');
    out.table[id + '_by_itself'] = [0, 24].map((h, i) => { const l = L.by[i], s = H.filter(q => q.by.length).map(q => q.by[i]), o = { h, lying: l.swing, standing: mean(s.map(q => q.swing)), lying_less_standing: l.rate - mean(s.map(q => q.rate)), lying_rate: l.rate, standing_rate: mean(s.map(q => q.rate)), worst_standing: Math.max(...s.map(q => q.rate)) - Math.min(...s.map(q => q.rate)) }; console.log(`  by itself, ${h} h: swings ${o.lying.toFixed(0)} and ${o.standing.toFixed(0)}, lying less standing ${f(o.lying_less_standing)}, four standing within ${o.worst_standing.toFixed(1)}`); return o; });
    if (SPRINGS[id].lift_mm) { const c = clear(SPRINGS[id].options); out.table[id + '_clear_um'] = { flat_coils: c[0], lifted_curve: c[1] }; console.log(`  smallest room out to 300 deg: ${c[0].toFixed(0)} um between flat coils, ${c[1].toFixed(0)} um in the lifted curve`); }
    const b = out.table[id + '_by_itself']; console.log(`  first day: lying ${f(b[1].lying_rate - b[0].lying_rate)}, standing ${f(b[1].standing_rate - b[0].standing_rate)}`);
  }
  const bad = all.flatMap(r => [...r.rows, ...r.by].filter(q => q.broken).map(q => `${r.id} ${r.dir} ${q.broken}`)); if (bad.length) console.log('\nstopped or broken: ' + [...new Set(bad)].join('; '));
  out.worst_miss_of_swing_deg = Math.max(...all.flatMap(r => r.rows.map(q => Math.abs(q.swing - q.A)))); out.seconds = (performance.now() - t0) / 1e3;
  writeFileSync(new URL('edge_e.json', U), JSON.stringify(out, (k, v) => typeof v === 'number' ? +v.toPrecision(7) : v, 1) + '\n'); console.log(`\nworst distance of a reading from its swing ${out.worst_miss_of_swing_deg.toFixed(1)} deg, ${out.seconds.toFixed(0)} s`);
}
