// node tests/engine_failures.mjs : break the watch on purpose. Does it fail the way a watch fails, and does it say so? Exit code 1 on a miss.
import fs from 'node:fs';
import { createEngine } from '../engine/engine.js';
const read = f => JSON.parse(fs.readFileSync(new URL('../build/' + f, import.meta.url)));
const P = read('params.json'), G = read('geometry.json');
let bad = 0; const ok = (name, pass, note) => { console.log((pass ? 'ok   ' : 'MISS ') + name + '  ' + note); if (!pass) bad++; };
const both = (what, unit, d) => ({ [what]: { ['entry_' + unit]: d, ['exit_' + unit]: d } });
const start = (set = {}, amplitude = 300) => createEngine(P, G, { amplitude, set: { trainRipple: false, ...set } });
const until = (s, seconds) => { for (let t = 0; t < seconds && !s.state.broken; t += 0.1) s.step(0.1); return s.state.broken?.kind ?? 'runs'; };
const count = (s, kind) => s.events.filter(e => e.kind === kind).length;
// a push on the case the worst way for this lever, while the balance is out on its swing
const knock = (s, g, ms) => { s.step(0.35); while (Math.abs(s.state.theta) < 2.2) s.step(0.002); s.events.length = 0; return s.shock({ g, ms, direction: [Math.sign(s.state.phi), 0, 0] }); };

{ const s = start(); ok('a sound watch', until(s, 3) === 'runs', `swings ${s.state.amplitude_deg.toFixed(0)} deg`); }
{ const s = start(both('stoneShift', 'mm', -0.07)), k = until(s, 5); ok('stones 0.07 mm too far in', k === 'no_lock', `${k} after ${s.state.t.toFixed(1)} s`); }
{ const s = start({ springStrength: 1.6 }, 335), k = until(s, 8); ok('mainspring 1.6 times as strong', k === 'rebanking', `${k}, gains ${(s.readout().rate_s_per_day / 60).toFixed(0)} minutes a day`); }
{ const a = start(), b = start(both('drawShift', 'deg', -13)); for (const s of [a, b]) { knock(s, 100, 2); s.step(0.03); }
  ok('draw brings the lever home after a knock', a.state.banked && !b.state.banked, `with draw ${a.state.banked}, without it the lever stands ${(6.25 - Math.abs(b.state.phi) * 57.2958).toFixed(2)} deg off its banking`); }
{ const s = knock(start(), 100, 2), k = until(s, 2); ok('a knock of 100 g, guard pin in place', k === 'runs' && count(s, 'guard_pin') > 0, `${k}, the pin met the roller ${count(s, 'guard_pin')} times`); }
{ const s = knock(start({ guardPin: false }), 100, 2), k = until(s, 2); ok('the same without the guard pin', k === 'overbanked', k); s.step(3); ok('  and it comes to rest', Math.abs(s.state.omega) < 1, `speed ${s.state.omega.toFixed(2)} rad/s after 3 s`); }
{ const s = start({ windTurns: 0.02 }, 60), k = until(s, 30); ok('run down', k === 'run_down' || k === 'stopped', `${k} after ${s.state.t.toFixed(1)} s`); s.set({ windTurns: 6 }); s.twist(40); s.step(3); ok('  wound again and given a twist', !s.state.broken && s.state.amplitude_deg > 60, `swings ${s.state.amplitude_deg.toFixed(0)} deg`); }
{ const s = start({ springBend_mm: { at: 0.7, mm: 0.3 } }), k = until(s, 2); ok('hairspring bent 0.3 mm', k === 'coils_touch', k); s.set({ springBend_mm: 0 }); s.step(1); ok('  and straightened', !s.state.broken, s.state.broken?.kind ?? 'runs'); }
{ const a = start({ stoneFriction: 0.12 }).settle({ seconds: 1 }).amplitude_deg, b = start({ stoneFriction: 0.30 }).settle({ seconds: 1 }).amplitude_deg; ok('dry stones cost swing', b < a - 30, `${a.toFixed(0)} deg oiled, ${b.toFixed(0)} dry`); }
{ const s = start({ guardPin: false }); s.step(0.3); s.shock({ g: 5000, ms: 3 }); const e = s.events.find(e => e.kind === 'blow_refused') ?? (s.step(0.01), s.events.find(e => e.kind === 'blow_refused')); s.step(1); ok('a blow beyond any watch is refused', !!e?.why && Number.isFinite(s.state.theta) && !s.state.broken, e?.why); }
{ const s = start({ guardPin: false }); s.step(0.3); s.shock({ g: 1600, ms: 1 }); s.step(1); ok('the hardest blow taken, no guard pin', Number.isFinite(s.state.theta), s.state.broken?.kind ?? 'runs'); }
{ const a = start().settle({ seconds: 1 }), s = start(); s.set({ pinningShift_deg: 90 }); const b = s.settle({ seconds: 1 }); s.set({ pinningShift_deg: 0 }); const c = s.settle({ seconds: 1 }); ok('pinning point turned and turned back', Math.abs(b.rate_s_per_day - a.rate_s_per_day) > 0.5 && Math.abs(c.rate_s_per_day - a.rate_s_per_day) < 0.05, `${a.rate_s_per_day.toFixed(2)}, ${b.rate_s_per_day.toFixed(2)}, ${c.rate_s_per_day.toFixed(2)} s/day`); }
process.exit(bad ? 1 : 0);
