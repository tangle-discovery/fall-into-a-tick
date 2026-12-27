// A second copy of the engine, in a worker. It takes the watch as it stands, runs it ahead at full speed and sends back what
// the timing machine will print once the swing has settled, so the paper can print the consequence while the visitor is still inside one tick.
// It also bends the hairspring: the shape at every angle of the balance, solved by engine/hairspring.js.
import { createEngine } from '#engine';
import { springShapes } from './spring_shapes.js';
let job = null;
// engine.settle goes straight to the swing at which a beat gives back what it costs, so an answer takes about a second
self.onmessage = e => {
  const m = e.data;
  if (m.shape) { const s = springShapes(m.params, m.shape); self.postMessage({ shape: s, n: m.n }, [s.data.buffer]); return; }
  const first = !job; job = m; if (first) setTimeout(run, 0);
};
function run() {
  const { id, params, geometry, set, amplitude, lift } = job, sim = createEngine(params, geometry, { amplitude: amplitude || 280 }); sim.set(set); const r = sim.settle({ seconds: 5 }), b = sim.state.broken;
  if (job.id === id) { self.postMessage({ id, true_deg: r.amplitude_deg, machine: r.machine, told_deg: lift ? sim.readout({ lift }).machine.amplitude_deg : null, broken: b, weak: !b && !(r.amplitude_deg > 80) }); job = null; } else setTimeout(run, 0);
}
