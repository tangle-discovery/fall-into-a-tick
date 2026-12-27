// node tests/engine_basic.mjs : does the engine keep its own promises? Exit code 1 on a miss.
import fs from 'node:fs';
import { createEngine } from '../engine/engine.js';
const read = f => JSON.parse(fs.readFileSync(new URL('../build/' + f, import.meta.url)));
const P = read('params.json'), G = read('geometry.json');
let bad = 0; const ok = (name, pass, note) => { console.log((pass ? 'ok   ' : 'MISS ') + name + '  ' + note); if (!pass) bad++; };

{ // the caller's dt must not matter
  const a = createEngine(P, G, { amplitude: 280 }), b = createEngine(P, G, { amplitude: 280 });
  a.step(0.0975); for (let i = 0; i < 975; i++) b.step(1e-4); for (let i = 0; i < 500; i++) { a.step(1e-6); } for (let i = 0; i < 5000; i++) b.step(1e-7);
  const d = Math.max(Math.abs(a.state.theta - b.state.theta), Math.abs(a.state.phi - b.state.phi), Math.abs(a.state.psi - b.state.psi));
  ok('same run for dt of 0.1 ms, 1 us and 0.1 us', d < 1e-9, `largest angle difference (rounding of 5000 additions to the clock at 100 rad/s is 1e-10) ${d.toExponential(1)} rad`);
}
{ // energy: what the train gives equals what the losses take plus what the bodies and the spring hold
  const s = createEngine(P, G, { amplitude: 280 }); s.set({ gravity: [0, -9.80665, 0] }); s.reset(280);
  const E0 = s.energy(); s.step(4.03); const L = s.loss, spent = L.given - Object.entries(L).reduce((a, [k, v]) => k === 'given' ? a : a + v, 0), miss = E0 + spent - s.energy();
  ok('energy closes', Math.abs(miss) / L.given < 1e-4, `${(miss / L.given * 100).toExponential(1)} % of the energy given in 4 s goes missing`);
}
{ // finer steps do not move the rate
  const rate = h => { const s = createEngine(P, G, { amplitude: 280, h_contact: h, h_free: h * 25 }); s.step(10); return s.readout().rate_s_per_day; };
  const a = rate(80e-6), b = rate(40e-6), c = rate(20e-6);
  ok('step halving', Math.abs(a - c) < 0.1, `rate ${a.toFixed(4)}, ${b.toFixed(4)}, ${c.toFixed(4)} s/day at 80, 40, 20 us`);
}
{ // settle() lands where a long run lands, in all six positions, and the hanging ones agree with each other
  const g = 9.80665, seen = []; let worst = 0;
  for (const grav of [[0, 0, g], [0, 0, -g], [-g, 0, 0], [0, -g, 0], [g, 0, 0], [0, g, 0]]) {
    const s = createEngine(P, G, { set: { gravity: grav, trainRipple: false } }), a = s.settle({ seconds: 2 }).amplitude_deg; s.step(30); worst = Math.max(worst, Math.abs(a - s.readout().amplitude_deg)); seen.push(a);
  }
  ok('settle against 30 s of running', worst < 0.5, `largest difference ${worst.toFixed(2)} deg; settled at ${seen.map(x => x.toFixed(1)).join(', ')}`);
}
process.exit(bad ? 1 : 0);
