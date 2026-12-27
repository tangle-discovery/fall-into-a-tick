// The engine, unchanged, given the extra drag that screws.py found: a copy of the parameters with a larger air.rim_drag. Adds `engine` to screws.json.
import fs from 'node:fs';
import { createEngine } from '../../engine/engine.js';
import { makePositions, POSITIONS } from '../../engine/positions.js';
const at = f => new URL(f, import.meta.url), read = f => JSON.parse(fs.readFileSync(at(f))), params = read('../../build/params.json'), geometry = read('../../build/geometry.json'), J = read('screws.json');
const base = makePositions(params).fast.air_linear, HANG = ['crown_up', 'crown_down', 'twelve_up', 'six_up'], start = {};
function watch(extra) {
  const p = structuredClone(params), bump = 1e-11; p.air.rim_drag += bump; const per = (makePositions(p).fast.air_linear - base) / bump;   // positions.js scales the row a little with the size of the rim
  p.air.rim_drag = params.air.rim_drag + extra / per; const got = makePositions(p).fast.air_linear - base; if (Math.abs(got - extra) > 1e-3 * Math.abs(extra) + 1e-16) throw Error(`asked ${extra}, got ${got}`);
  const run = k => { const s = createEngine(p, geometry, { set: { trainRipple: false, gravity: POSITIONS[k] } }); s.set({ windTurns: s.info.fullTurns - 0.5 }); s.settle({ start: start[k] ?? 300, seconds: 3 }); const r = s.readout(); start[k] = r.amplitude_deg; r.broken = s.state.broken?.kind ?? null; r.knocks = s.events.filter(e => e.kind === 'rebank').length; return r; };
  const L = run('dial_up'), H = HANG.map(run), m = f => H.reduce((a, r) => a + f(r), 0) / H.length;
  return { lying_deg: L.amplitude_deg, lying_s_per_day: L.rate_s_per_day, hanging_deg: m(r => r.amplitude_deg), hanging_s_per_day: m(r => r.rate_s_per_day), ...(L.broken || L.knocks ? { lying_says: L.broken ?? `rebank ${L.knocks}` } : {}) };
}
const smooth = watch(0), E = J.engine = { what: 'half a turn down, true swing in degrees, rate in s/day; hanging is the mean of four positions; change is against the smooth rim', smooth };
for (const [k, v] of Object.entries(J.added)) { const r = watch(v); E[k] = { ...r, change: Object.fromEntries(Object.keys(smooth).map(q => [q, r[q] - smooth[q]])) }; }
fs.writeFileSync(at('screws.json'), JSON.stringify(J, null, 1) + '\n');
for (const [k, r] of Object.entries(E)) if (r.lying_deg) console.log(k.padEnd(26), `lying ${r.lying_deg.toFixed(1)} deg ${r.lying_s_per_day.toFixed(2)} s/day, hanging ${r.hanging_deg.toFixed(1)} deg ${r.hanging_s_per_day.toFixed(2)}`, r.change ? `  change ${Object.values(r.change).map(x => x.toFixed(2)).join('  ')}` : '', r.lying_says ?? '');
