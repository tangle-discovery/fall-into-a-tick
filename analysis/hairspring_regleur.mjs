// Why does our watch run faster lying than standing, and can the place where the spring leaves the collet take it back?
//   node analysis/hairspring_regleur.mjs            both steps, writes build/hairspring_regleur.json
// Prediction, written first: analysis/hairspring_regleur.md. All computed. Rates are against the same watch at 312 degrees unless it says otherwise.
//
// Step 1. Rate against swing for the LYING watch in terms that add up:
//   spring   : the bent spring alone, pins closed. Out of plane its weight does nothing, so this is the side push and nothing else (exact free period)
//   play     : the same spring with play at the pins, less the line above
//   escapement: the running watch less its own spring at the same swing. Torque is stepped to change the swing
//   oil, air : a free balance with the pivots' and the air's brake on, less the same without, integrated here, not in the engine
// Step 2. Collet pinning point round in eight steps, wire retuned to the beat each time. Lying at its swing less the mean of four hanging positions at theirs.
import { readFileSync, writeFileSync } from 'node:fs';
import { makeHairspring, freePeriod, rateSecondsPerDay } from '../engine/hairspring.js';
import { makePositions, POSITIONS } from '../engine/positions.js';
import { createEngine, compileSpring } from '../engine/engine.js';
const D = Math.PI / 180, U = new URL('../build/', import.meta.url), read = f => JSON.parse(readFileSync(new URL(f, U))), P = read('params.json'), X = read('geometry.json');
const LIE = POSITIONS.dial_up, HANG = ['crown_up', 'crown_down', 'twelve_up', 'six_up'], GAPS = [0, 0.01, 0.02, 0.03], TODAY = P.hairspring.pin_gap, NOW = 0.03, REF = 312, SW = [150, 180, 210, 240, 270, 300, 312, 330];
P.hairspring.pin_gap = NOW;   // the question was asked of a watch with 0.030 mm. movement.yaml has been changed since, because of the answer; TODAY is what it says now
const f1 = (v, n = 7) => (v >= 0 ? '+' : '') .concat(v.toFixed(1)).padStart(n), mean = v => v.reduce((a, b) => a + b, 0) / v.length, out = { about: 'node analysis/hairspring_regleur.mjs', src: 'computed' };
// `turns` goes in as if movement.yaml said so: given as an option the solver would keep the wire cut for 13.3 coils and the beat would run off
const make = ({ turns = P.hairspring.turns, ...o } = {}) => makeHairspring({ ...P, hairspring: { ...P.hairspring, turns } }, o);
const table = (o, g) => make(o).table({ thetaMax: 350 * D, n: 81, gravity: g }), free = (tab, A) => rateSecondsPerDay(freePeriod(tab, A * D).period, 0.4);

// the running watch at a wind that is given, stepped until it holds its swing; settle() not used, ripple of the train off
function running(gravity, start, { hours, torque, spring = {} } = {}) {
  const s = make(spring), tab = s.table({ thetaMax: 350 * D, n: 81, gravity }), flat = { turns: 60, torque: t => t < 59 ? t : 20 };
  const sim = createEngine(P, X, { spring: compileSpring(tab, s), ...(torque ? { mainspring: flat } : {}), set: { gravity, trainRipple: false } }); sim.set({ poise: { ug_cm: 0, angle: 0 } });
  sim.set({ windTurns: torque ?? sim.info.fullTurns - Math.max(0.5, hours / sim.info.hoursPerTurn) }); sim.reset(start); let a = start, d = 9, t = 0;
  sim.step(2); a = sim.state.amplitude_deg; while (t < 120 && Math.abs(d) > 0.08) { sim.step(4); t += 4; d = sim.state.amplitude_deg - a; a += d; }
  sim.clearLog(); sim.step(4); const r = sim.readout(); return { swing: r.amplitude_deg, rate: r.rate_s_per_day, own: r.rate_s_per_day - free(tab, r.amplitude_deg), torque: r.barrel_torque_Nmm };
}
// a free balance under the brake alone: time of one full turn to and fro from the right hand rest, against no brake at the mean swing. Runge and Kutta, 4000 steps
function brakeRate(tab, A, g) {
  const f = makePositions(P).fast, mass = P.balance.mass * 1e-6, piv = f.end_Nm_per_N * mass * Math.abs(g[2]), I = tab.balance_inertia;
  const load = q => { const F = tab.force(q); return Math.hypot(F[0] + mass * g[0], F[1] + mass * g[1]); };
  const go = on => { let th = A * D, w = 0, t = 0; const h = 0.4 / 4000, sgn = [-1, 1]; let half = 0, A1 = A * D;
    const acc = (q, v) => (tab.torque(q) - on * (piv + f.side_m * load(q)) * sgn[half] - on * (f.viscous + f.air_linear + f.air_square * Math.abs(v)) * v - tab.inertiaSlope(q) * v * v / 2) / (I + tab.inertia(q));
    const T = []; while (T.length < 2) { const k1 = acc(th, w), k2 = acc(th + h / 2 * w, w + h / 2 * k1), k3 = acc(th + h / 2 * (w + h / 2 * k1), w + h / 2 * k2), k4 = acc(th + h * (w + h / 2 * k2), w + h * k3); const w2 = w + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4), th2 = th + h * w + h * h / 6 * (k1 + k2 + k3);
      if (w && w * sgn[half] > 0 && w2 * sgn[half] <= 0) { T.push(t + h * w / (w - w2)); half ^= 1; A1 = Math.abs(th2); } th = th2; w = w2; t += h; }
    return { T: T[1], end: A1 / D }; };
  const b = go(1), n = go(0), m = (A + b.end) / 2; return { rate: rateSecondsPerDay(b.T, 0.4) - rateSecondsPerDay(n.T, 0.4) - (free(tab, m) - free(tab, A)), lost: A - b.end };
}

if (!process.argv.includes('step2')) {
  const S = {}; for (const g of GAPS) { const t = table({ pinGap_mm: g }, LIE); S[g] = SW.map(a => free(t, a)); } const nt = table({ freeSprung: true }, LIE), none = SW.map(a => free(nt, a));
  let torque = 9; const esc = []; { const s = make({}), hold = [];
    for (const T of [5, 7, 10, 13, 16, 19, 22]) hold.push(running(LIE, hold.at(-1)?.swing ?? 140, { torque: T })); hold.sort((a, b) => a.swing - b.swing); out.held = hold; }
  const own = a => { const h = out.held; let i = 0; while (i < h.length - 2 && h[i + 1].swing < a) i++; const u = 1 / a, u0 = 1 / h[i].swing, u1 = 1 / h[i + 1].swing; return h[i].own + (h[i + 1].own - h[i].own) * (u - u0) / (u1 - u0); };   // straight in 1/swing
  const nowTab = table({}, LIE), br = SW.map(a => brakeRate(nowTab, a, LIE).rate), r = SW.indexOf(REF), rel = v => v.map(x => x - v[r]);
  const rows = [['spring, pins closed', rel(S[0])], ...GAPS.slice(1).map(g => [`play ${g * 1e3} um`, rel(S[g].map((v, i) => v - S[0][i]))]), ['escapement', rel(SW.map(own))], ['oil and air', rel(br)], ['(spring without pins)', rel(none)]];
  const tot = SW.map((a, i) => rows[0][1][i] + rows[3][1][i] + rows[4][1][i] + rows[5][1][i]); rows.push([`sum at ${NOW * 1e3} um`, tot]);
  console.log('Step 1. Lying watch, seconds a day against its rate at 312 degrees\nswing                 ' + SW.map(a => String(a).padStart(7)).join('')); for (const [n, v] of rows) console.log(n.padEnd(22) + v.map(x => f1(x)).join(''));
  console.log('escapement as run, torque N mm: swing, own rate: ' + out.held.map(h => `${h.torque.toFixed(1)}: ${h.swing.toFixed(1)}, ${h.own.toFixed(2)}`).join('; ')); out.step1 = { swings: SW, rows: Object.fromEntries(rows), oil_and_air_itself: br };
}
if (!process.argv.includes('step1')) {
  // the running watch at two winds: its swing in each position, and its own share of the rate there. Neither knows where the spring is pinned (checked below)
  const at = {}; for (const h of [0, 24]) { const l = running(LIE, h ? 286 : 312, { hours: h }), v = HANG.map(k => running(POSITIONS[k], h ? 240 : 267, { hours: h })); at[h] = { lie: l.swing, hang: mean(v.map(q => q.swing)), own: l.own - mean(v.map(q => q.own)), own_lie: l.own, own_hang: mean(v.map(q => q.own)), gap_as_run: l.rate - mean(v.map(q => q.rate)) }; }
  console.log(`\nStep 2. Running watch with 0.030 mm at the pins: ` + [0, 24].map(h => `${h} h lying ${at[h].lie.toFixed(1)}, standing ${at[h].hang.toFixed(1)} degrees, lying minus standing ${f1(at[h].gap_as_run, 0)} s/day of which escapement ${f1(at[h].own, 0)}`).join('; '));
  const pinsBack = Math.abs(P.hairspring.stud_angle - P.hairspring.pins_angle), toPins = t => (((t * 360 - pinsBack) % 360) + 540) % 360 - 180, rows = [];
  const one = (o, turns) => { const L = table(o, LIE), V = HANG.map(k => table(o, POSITIONS[k])), d = h => free(L, at[h].lie) - mean(V.map(t => free(t, at[h].hang))) + at[h].own; return { turns, touch_deg: L.touch ? L.touch.theta / D : null, past_whole_coils_at_pins: toPins(turns), play_um: o.pinGap_mm * 1e3, wound: d(0), day: d(24), standing_first_day: mean(V.map(t => free(t, at[24].hang) - free(t, at[0].hang))) + at[24].own_hang - at[0].own_hang, lying_first_day: free(L, at[24].lie) + at[24].own_lie - free(L, at[0].lie) - at[0].own_lie, thickness_um: make(o).thickness_m * 1e6 }; };
  const T0 = P.hairspring.turns, eighth = [...Array(8).keys()].map(i => T0 + (i - 4) / 8);
  for (const g of GAPS) for (const t of eighth) rows.push(one({ pinGap_mm: g, turns: t }, t));
  console.log('Lying minus standing, s/day, fully wound (after 24 h). Coils from collet to stud; degrees past whole coils counted to the pins\n' + 'coils    past    ' + GAPS.map(g => `play ${g * 1e3} um`.padStart(16)).join(''));
  for (const t of [...eighth].sort((a, b) => a - b)) console.log(t.toFixed(3) + String(Math.round(toPins(t))).padStart(6) + '    ' + GAPS.map(g => { const r = rows.find(q => q.turns === t && q.play_um === g * 1e3); return `${f1(r.wound, 6)} (${f1(r.day, 0)})${Math.abs(r.touch_deg ?? 999) < at[0].lie ? '!' : r.wound >= -3 && r.wound <= 2 ? '*' : ' '}`.padStart(16); }).join(''));
  console.log('* between -3 and +2 fully wound. The two real watches: W01 +0.5 (+1.6), W02 -3.3, its wind not said. ! two coils meet at that swing, and their push is not in the number');
  console.log('\nChange of rate over the first day, s/day, lying / mean of four standing (real watch W01: +7.7 / +6.5)\n' + 'coils    past    ' + GAPS.map(g => `play ${g * 1e3} um`.padStart(16)).join(''));
  for (const t of eighth) console.log(t.toFixed(3) + String(Math.round(toPins(t))).padStart(6) + '    ' + GAPS.map(g => { const q = rows.find(q => q.turns === t && q.play_um === g * 1e3); return `${f1(q.lying_first_day, 0)} / ${f1(q.standing_first_day, 0)}`.padStart(16); }).join(''));
  out.step2 = { running: at, rows };
}
if (!process.argv.includes('step1') && !process.argv.includes('step2')) {
  // Step 3. The same answers by another road, and the wire that leans on a pin
  const direct = (spring, h = 0) => { const l = running(LIE, h ? 286 : 312, { hours: h, spring }), v = HANG.map(k => running(POSITIONS[k], h ? 240 : 267, { hours: h, spring })); return { gap: l.rate - mean(v.map(q => q.rate)), lie_rate: l.rate, hang_rate: mean(v.map(q => q.rate)), lie: l.swing, hang: mean(v.map(q => q.swing)) }; };
  console.log('\nStep 3. The running watch with the spring in it, lying minus standing, wound (after 24 h):'); out.direct = [];
  for (const [t, g] of [[13.175, 0], [13.05, 0.01], [13.05, 0.03]]) { const a = direct({ turns: t, pinGap_mm: g }), b = direct({ turns: t, pinGap_mm: g }, 24); out.direct.push({ turns: t, play_um: g * 1e3, wound: a, day: b }); console.log(`  ${t} coils, play ${g * 1e3} um: ${f1(a.gap, 0)} (${f1(b.gap, 0)}), swings ${a.lie.toFixed(1)} and ${a.hang.toFixed(1)}`); }
  { const a = direct({ pinGap_mm: TODAY }), b = direct({ pinGap_mm: TODAY }, 24); out.today = { play_um: TODAY * 1e3, wound: a, day: b }; console.log(`  movement.yaml today, play ${TODAY * 1e3} um, as ETA draws the rest: ${f1(a.gap, 0)} (${f1(b.gap, 0)}); first day lying ${f1(b.lie_rate - a.lie_rate, 0)}, standing ${f1(b.hang_rate - a.hang_rate, 0)}`); }
  // length instead of thickness: today's wire, the outer coil's radius moved until the beat is right
  const at0 = out.step2.running[0], gapOf = (o, w = at0) => free(table(o, LIE), w.lie) - mean(HANG.map(k => free(table(o, POSITIONS[k]), w.hang))), th = make({}).thickness_m * 1e3, o0 = { turns: 13.05, pinGap_mm: 0.01, thickness_mm: th };
  let r0 = P.hairspring.outer_radius, r1 = r0 + 0.02; const err = r => free(table({ ...o0, outer_radius: r }, LIE), 270); let e0 = err(r0), e1 = err(r1); for (let k = 0; k < 6 && Math.abs(e1) > 0.05; k++) { const r2 = r1 - e1 * (r1 - r0) / (e1 - e0); r0 = r1; e0 = e1; r1 = r2; e1 = err(r1); }
  out.length = { by_thickness: gapOf({ turns: 13.05, pinGap_mm: 0.01 }), by_length: gapOf({ ...o0, outer_radius: r1 }), outer_radius_mm: r1 }; console.log(`  retuned by thickness ${f1(out.length.by_thickness, 0)}, by length at today's thickness ${f1(out.length.by_length, 0)} (spring alone, 13.05 coils, 10 um; outer coil ${P.hairspring.outer_radius} to ${r1.toFixed(3)} mm)`);
  const later = out.step2.running[24], base = gapOf({}), base2 = gapOf({}, later); out.lean = []; console.log('  wire leaning at the pins, play 30 um, 13.3 coils, change of lying minus standing, s/day. 15 um just touches. + leans out'); let a = '', b = '', c = '';
  for (const q of [-0.4, -0.3, -0.2, -0.15, -0.12, -0.1, -0.05, -0.015, 0.015, 0.05, 0.1, 0.12, 0.15, 0.2, 0.3, 0.4]) { const d = gapOf({ pin_offset: q }) - base; const d2 = gapOf({ pin_offset: q }, later) - base2; out.lean.push({ um: q * 1e3, change: d, change_day: d2 }); c += f1(d2); a += String(Math.round(q * 1e3)).padStart(7); b += f1(d); } console.log('  um     ' + a + '\n  wound  ' + b + '\n  24 h   ' + c);
}
if (process.argv.length < 3) writeFileSync(new URL('hairspring_regleur.json', U), JSON.stringify(out, (k, v) => typeof v === 'number' ? +v.toPrecision(6) : v, 1) + '\n');
