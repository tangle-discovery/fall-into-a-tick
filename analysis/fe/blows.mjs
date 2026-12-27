#!/usr/bin/env node
// Every kind of blow the engine deals, sound watch and sick ones: where, how fast, how much energy, and how the lever and balance stand.
//   node analysis/fe/blows.mjs        20 s, writes analysis/fe/out/blows.json (medians over some beats; angles in rad, points in the escapement frame, mm)
import fs from 'node:fs';
import { createEngine } from '../../engine/engine.js';
const read = f => JSON.parse(fs.readFileSync(new URL('../../build/' + f, import.meta.url))), P = read('params.json'), G = read('geometry.json');
const both = (what, unit, d) => ({ [what]: { ['entry_' + unit]: d, ['exit_' + unit]: d } }), med = a => a.sort((x, y) => x - y)[a.length >> 1];
const knock = (g, ms) => s => { s.step(.35); while (Math.abs(s.state.theta) < 2.2) s.step(.002); s.shock({ g, ms, direction: [s.state.phi > 0 ? 1 : -1, 0, 0] }); };
const cases = {
  sound: [{}, 312], gallop: [{ springStrength: 1.6 }, 335], dry: [{ stoneFriction: .30 }, 225], no_draw: [both('drawShift', 'deg', -22), 270], overbanked: [{ guardPin: false }, 300, knock(100, 2)], nearly_down: [{ windTurns: .25 }, 150], coils: [{ springBend_mm: { at: .7, mm: .3 } }, 300],
};
const out = {};
for (const [name, [set, amplitude, act]] of Object.entries(cases)) {
  const s = createEngine(P, G, { amplitude, set: { trainRipple: false, ...set } }), rows = []; if (act) act(s); else { s.step(1); s.events.length = 0; }
  // small steps, so that angle and speed at the blow are known to 5 us
  const T0 = s.state.t; for (let i = 0; i < 2.4 / 5e-6 && rows.length < 4000; i++) { s.step(5e-6); for (const e of s.events.splice(0)) rows.push({ ...e, theta: s.state.theta, phi: s.state.phi, psi: s.state.psi }); if (s.state.broken && s.state.t - T0 > 1.2) break; }
  const kinds = {}; for (const e of rows) { if (!(e.energy_J > 0)) continue; const k = `${e.kind}|${e.stone ?? ''}|${e.part ?? ''}`; (kinds[k] ??= []).push(e); }
  const beats = (s.state.t - T0) * 5; out[name] = { set, amplitude_deg: s.state.amplitude_deg, broken: s.state.broken?.kind ?? null, touch: s.state.broken?.from_deg ?? null, seconds: s.state.t - T0, blows: Object.fromEntries(Object.entries(kinds).map(([k, v]) => {
    const top = v.reduce((a, b) => b.energy_J > a.energy_J ? b : a), first = v.filter(e => e.energy_J > .3 * top.energy_J), E = med(first.map(e => e.energy_J)), e = first.reduce((a, b) => Math.abs(b.energy_J - E) < Math.abs(a.energy_J - E) ? b : a);
    return [k, { per_second: +(first.length / beats * 5).toFixed(2), energy_J: e.energy_J, speed: e.speed, point: e.point, theta: e.theta, phi: e.phi, psi: e.psi }]; })) };
  // one beat of the sound watch, blow by blow
  if (name === 'sound') { const a = rows.filter(e => e.kind === 'jewel_strikes_notch').slice(-3); out[name].beat = rows.filter(e => e.t >= a[0].t - 1e-4 && e.t < a[0].t + .05 && e.energy_J > 0).map(e => ({ ms: (e.t - a[0].t) * 1e3, kind: e.kind, stone: e.stone, part: e.part, energy_J: e.energy_J, speed: e.speed, point: e.point, theta: e.theta, phi: e.phi })); out[name].next = rows.filter(e => e.t >= a[1].t - 1e-4 && e.t < a[1].t + .05 && e.energy_J > 0).map(e => ({ ms: (e.t - a[1].t) * 1e3, kind: e.kind, stone: e.stone, part: e.part, energy_J: e.energy_J, speed: e.speed, point: e.point, theta: e.theta, phi: e.phi })); }
  console.log(name, out[name].broken ?? 'runs', s.state.amplitude_deg.toFixed(0)); for (const [k, v] of Object.entries(out[name].blows)) console.log('   ', k.padEnd(46), v.per_second, 'a second', (v.energy_J * 1e9).toFixed(1), 'nJ', v.speed.toFixed(3), 'm/s');
}
fs.mkdirSync(new URL('./out/', import.meta.url), { recursive: true }); fs.writeFileSync(new URL('./out/blows.json', import.meta.url), JSON.stringify(out) + '\n');
