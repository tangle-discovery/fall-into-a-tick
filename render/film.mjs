#!/usr/bin/env node
// One whole swing of the balance for the film, out of the engine: node render/film.mjs   writes render/film.json
// Two beats, 0.4 s, spread evenly over 6 s of 24 frames: every frame is 1/360 s of the watch. Four samples a frame, so that the shutter sees the blows as they are.
// All angles are radians from the DRAWN zero, anticlockwise from above, about each part's own arbor. The pieces in build/crew already stand at crew/pose.py: film.py takes that off.
// The swing begins and ends at the turning point, where the balance stands still. One escape tooth goes by in it, so the wheel comes back to itself; the train wheels do not, see `seam_deg`.
import fs from 'node:fs';
import { createEngine } from '../engine/engine.js';
import { makeHairspring } from '../engine/hairspring.js';
const at = f => new URL('../' + f, import.meta.url), read = f => JSON.parse(fs.readFileSync(at(f)));
const params = read('build/params.json'), geometry = read('build/geometry.json'), FRAMES = 144, SUB = 4, N = FRAMES * SUB, DEG = Math.PI / 180, HOURS = 12;      // HOURS: run since a full wind

const sim = createEngine(params, geometry, { set: { trainRipple: false } }); sim.set({ windTurns: sim.info.fullTurns - .5 - HOURS / sim.info.hoursPerTurn }); const told = sim.settle({ seconds: 2 }), s = sim.state;
if (s.broken) throw new Error(s.broken.why);
// to the next turning point on the + side: steps get finer as the speed runs out
while (!(s.omega > 5)) sim.step(1e-3); while (s.omega > .5) sim.step(1e-5); while (s.omega > 0) sim.step(1e-7);
const t0 = s.t; sim.events.length = 0;
const grab = () => ({ balance: s.theta, lever: s.phi, escape: s.psi }), rows = [grab()], period = 1 / (sim.settings.freq * (1 + told.rate_s_per_day / 86400)), events = [];
for (let i = 1; i <= N; i++) { while (s.t < t0 + period * i / N - 1e-12) sim.step(Math.min(2e-4, t0 + period * i / N - s.t)); rows.push(grab()); events.push(...sim.events.splice(0)); }
const E = geometry.escapement, pitch = 2 * Math.PI / E.escape_wheel.teeth, way = Math.sign(rows[N].escape - rows[0].escape), L = geometry.layout;
const open = { balance_deg: (rows[N].balance - rows[0].balance) / DEG, lever_deg: (rows[N].lever - rows[0].lever) / DEG, escape_deg: (rows[N].escape - rows[0].escape) / DEG - way * pitch / DEG };
for (const [k, v] of Object.entries(open)) if (Math.abs(v) > .05) throw new Error(`the swing does not close: ${k} ${v}`);
rows.forEach((r, i) => { r.balance -= open.balance_deg * DEG * i / N; r.lever -= open.lever_deg * DEG * i / N; r.escape -= open.escape_deg * DEG * i / N; });       // what is left is far under a pixel
const whole = Math.round((rows[0].escape - way * Math.abs(E.stones.exit.psi_rest_bank ?? 0)) / pitch) * pitch;      // whole teeth taken off, so that the first frame stands near the drawing
const z = k => L.gears[k].z, ratio = [['fourth', 'escape_pinion', 'fourth_wheel'], ['third', 'fourth_pinion', 'third_wheel'], ['centre', 'third_pinion', 'centre_wheel'], ['barrel', 'centre_pinion', 'barrel_teeth']];
for (const r of rows) { r.escape -= whole; let a = r.escape; for (const [k, p, w] of ratio) r[k] = a = -a * z(p) / z(w); }

// The hairspring at every frame and half frame: how each point of the wire stands off from the plain guess "turn by the share of the swing that is left there".
const C = geometry.hairspring.centreline, run = [0];      // length of wire up to each node: node k is point 3 k of the centre line, and the points between lie on one arc
for (let i = 0; i + 3 < C.length; i += 3) { const [a, b, c] = [C[i], C[i + 1], C[i + 3]], l = (p, q) => Math.hypot(p[0] - q[0], p[1] - q[1]), k = 2 * Math.abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) / (l(a, b) * l(b, c) * l(a, c)), h = l(a, c) / 2; run.push(run.at(-1) + (k * h < 1e-6 ? 2 * h : 2 * Math.asin(k * h) / k)); }
if (Math.abs(run.at(-1) - geometry.hairspring.length) > .01) throw new Error(`the wire is ${run.at(-1)} long, not ${geometry.hairspring.length}`);
const wire = makeHairspring(params, {}), turnBack = (p, th) => p.map((q, j) => { const a = -th * (1 - run[j] / run.at(-1)), c = Math.cos(a), d = Math.sin(a); return [q[0] * 1e3 * c - q[1] * 1e3 * d, q[0] * 1e3 * d + q[1] * 1e3 * c]; });
const flat = [0, 0, -9.80665], rest = turnBack(wire.solve(0, flat).shape, 0), SH = 2, spring = [];
const ends = [Math.hypot(rest[0][0] - C[0][0], rest[0][1] - C[0][1]), Math.hypot(rest.at(-1)[0] - C.at(-1)[0], rest.at(-1)[1] - C.at(-1)[1])];
if (Math.max(...ends) > .003) throw new Error(`the spring solved here is not the one in geometry.json: ends ${ends} mm apart`);
let most = 0, touch = null;
for (let i = 0; i <= N; i += SUB / SH) { const o = wire.solve(rows[i].balance, flat); touch ||= o.touch?.turn ? o.touch : null; spring.push(turnBack(o.shape, rows[i].balance).map((q, j) => { const d = [q[0] - rest[j][0], q[1] - rest[j][1]]; most = Math.max(most, Math.hypot(...d)); return d.map(v => +(v * 1e4).toFixed(0)); }).flat()); }

const groups = Object.keys(rows[0]), five = v => +v.toFixed(6), amp = rows.map(r => r.balance / DEG), seam = Object.fromEntries(ratio.map(([k]) => [k, +((rows[N][k] - rows[0][k]) / DEG).toFixed(3)]));
fs.writeFileSync(at('render/film.json'), JSON.stringify({
  about: 'One swing of the balance, made by render/film.mjs from engine/engine.js. Radians from the drawn zero, anticlockwise from above.', src: 'computed', hours_since_wound: HOURS, frames: FRAMES, fps: 24, samples_per_frame: SUB, swing_s: +period.toFixed(6), slower: +(FRAMES / 24 / period).toFixed(2),
  amplitude_deg: +((Math.max(...amp) - Math.min(...amp)) / 2).toFixed(1), seam_deg: seam, events: events.map(e => ({ frame: +(((e.t - t0) / period) * FRAMES).toFixed(2), kind: e.kind, stone: e.stone })),
  angles: Object.fromEntries(groups.map(k => [k, rows.map(r => five(r[k]))])), spring: { about: 'per half frame, x and y of every node, 1e-4 mm, to be added to the wire at rest before it is turned', s_mm: run.map(five), per_frame: SH, rows: spring } }));
console.log(`swing ${(period * 1e3).toFixed(3)} ms, ${(FRAMES / 24 / period).toFixed(1)} times slower than life, amplitude ${((Math.max(...amp) - Math.min(...amp)) / 2).toFixed(1)} deg, fastest ${(Math.max(...amp.map((a, i) => i ? Math.abs(a - amp[i - 1]) : 0)) * SUB).toFixed(1)} deg a frame`);
console.log('closes within', Object.entries(open).map(([k, v]) => `${k} ${v.toFixed(5)}`).join(', '), '| train steps on by', seam, '| wire off the plain guess by up to', most.toFixed(3), 'mm, coils touch:', touch);
console.log(events.filter(e => /unlock|drop|lock|notch/.test(e.kind)).map(e => `${e.kind} ${e.stone ?? ''} at frame ${(((e.t - t0) / period) * FRAMES).toFixed(1)}`).join('; '));
