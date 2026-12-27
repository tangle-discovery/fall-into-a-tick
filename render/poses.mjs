// The watch caught at the instants the pictures need, from the engine itself: node render/poses.mjs > build/poses.json
// One tick on the entry stone, every 20 us, with what the contact is doing. Angles in rad, frames as in CONTRIBUTING.md.
import { readFileSync } from 'node:fs';
import { createEngine } from '../engine/engine.js';
const j = f => JSON.parse(readFileSync(new URL('../build/' + f, import.meta.url)));
const sim = createEngine(j('params.json'), j('geometry.json'), { amplitude: 290 });
const run = (t, h) => { while (sim.state.t < t - 1e-12) sim.step(Math.min(h, t - sim.state.t)); };
run(2, 1 / 120); sim.events.length = 0; let t0 = null;
while (t0 == null) { sim.step(1 / 2000); for (const e of sim.events.splice(0)) if (/jewel_strikes_notch/.test(e.kind) && e.stone === 'entry') t0 = e.t; }
const per = 0.4; run(t0 + per - 0.003, 1 / 2000); sim.events.length = 0; const rows = [], events = [];
for (let i = 0; i < 1100; i++) { sim.step(2e-5); const s = sim.state, c = s.contact || {}; events.push(...sim.events.splice(0).map(e => ({ t: +((e.t - t0 - per) * 1e3).toFixed(4), kind: e.kind, stone: e.stone })));
  rows.push([+((s.t - t0 - per) * 1e3).toFixed(3), +s.theta.toFixed(5), +s.phi.toFixed(6), +s.psi.toFixed(6), c.phase || null, c.stone || null, ...(c.point || [null, null]).map(v => v == null ? null : +v.toFixed(5))]); }
// The other half beat: a tooth comes down on the locking face of the same stone. 0 is the first touch. Every 10 us from 1.2 ms before it to 1.6 ms after, then the
// unlocking, when the lever drags the same tooth back over the corner. s_um: the toe along the face from the corner; h_um: its height over the ruby, both seen from the stone.
const X = j('geometry.json').escapement, E = X.stones.entry, K = E.locking_corner, V = [E.locking_face[1][0] - K[0], E.locking_face[1][1] - K[1]], vl = Math.hypot(...V), N = E.normal_locking, C = X.C_ep, Q = X.escape_wheel.toe, step = 2 * Math.PI / X.escape_wheel.teeth;
const toe = s => { let b = null; for (let k = 0; k < X.escape_wheel.teeth; k++) { const a = s.psi + k * step, x = Math.cos(a) * Q[0] - Math.sin(a) * Q[1] + C[0], y = Math.sin(a) * Q[0] + Math.cos(a) * Q[1] + C[1], c = Math.cos(s.phi), d = Math.sin(s.phi), X1 = c * x + d * y - K[0], Y1 = c * y - d * x - K[1];
  const u = (X1 * V[0] + Y1 * V[1]) / vl, h = X1 * N[0] + Y1 * N[1]; if (!b || Math.hypot(u - .06, h) < Math.hypot(b[1] - .06, b[2])) b = [k, u, h]; } return b; };
function film(from, ms, us) { run(from, 1 / 2000); const out = [], marks = []; sim.events.length = 0; for (let i = 0; i < ms * 1000 / us; i++) { sim.step(us * 1e-6); const s = sim.state, b = toe(s); marks.push(...sim.events.splice(0)); out.push([s.t, s.theta, s.phi, s.psi, (s.contact || {}).phase || null, b[0], b[1] * 1e3, b[2] * 1e3]); } return { out, marks }; }
let hit = null; { const t1 = sim.state.t; sim.events.length = 0; while (hit == null && sim.state.t < t1 + 1) { sim.step(1 / 2000); for (const e of sim.events.splice(0)) if (e.kind === 'lock' && e.stone === 'entry') hit = e.t; } } hit += per;
const near = (o, z) => o.out.map(r => [+((r[0] - z) * 1e3).toFixed(3), +r[1].toFixed(5), +r[2].toFixed(6), +r[3].toFixed(6), r[4], r[5], +r[6].toFixed(2), +r[7].toFixed(2)]), say = (o, z) => o.marks.map(e => ({ t: +((e.t - z) * 1e3).toFixed(4), kind: e.kind, stone: e.stone, speed: e.speed && +e.speed.toFixed(4) }));
const fall = film(hit - 1.2e-3, 2.8, 10); hit = fall.marks.find(e => e.kind === 'lock').t; const away = film(hit + per / 2 - 0.0112, 4.2, 20), pull = away.marks.find(e => e.kind === 'unlock').t;
const landing = { about: 'A tooth lands on the locking face of the entry stone; ms from the first touch. Then the unlocking of the same tooth; ms from the moment it moves.', columns: ['ms', 'theta', 'phi', 'psi', 'phase', 'tooth', 's_um', 'h_um'], events: say(fall, hit), rows: near(fall, hit), unlocking: { events: say(away, pull), rows: near(away, pull) } };
console.log(JSON.stringify({ landing, columns: ['ms after the jewel meets the notch', 'theta', 'phi', 'psi', 'phase', 'stone', 'x', 'y'], amplitude_deg: sim.state.amplitude_deg, events, rows }));
