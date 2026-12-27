// Hold a finger on the mainspring and see its push run through the machine: a light on each place where one part leans on the next, and
// beside it how hard, as the weight that would press the same, and what is lost there. Every number is the engine's, for this moment:
// engine/train.js gives where the teeth touch and what they and their pivots take, the engine gives the tooth on the ruby.
import { Vector3 } from 'three';
import { rot2 } from './view.js';

const NS = 'http://www.w3.org/2000/svg', G = 9.80665, STEP = .62;
const weight = N => { const g = N / G * 1000; return g >= 10 ? g.toFixed(0) + ' g' : g >= 1 ? g.toFixed(1) + ' g' : g >= .1 ? (g * 1000).toFixed(0) + ' mg' : (g * 1000).toFixed(0) + ' mg'; };
export function createForce({ stage, svg, sim, view, layout, geometry }) {
  const Z = { barrel: -.05, centre: 1.02, third: -1.07, fourth: .025 }, F = { on: 0, t: 0, held: false }, box = document.createElement('div'); box.className = 'ladder'; stage.append(box);
  const mk = n => { const e = document.createElementNS(NS, n); svg.append(e); return e; }, path = mk('path'), rows = []; path.setAttribute('class', 'run'); const P = layout.positions, E = geometry.escapement, J = E.impulse_jewel?.outline || [], jc = J.reduce((a, p) => [a[0] + p[0] / J.length, a[1] + p[1] / J.length], [0, 0]), out = (x, y) => { const [a, b] = rot2(layout.angle, x, y); return [a + P.pallet[0], b + P.pallet[1]]; };
  const WHAT = ['The barrel leans on the centre pinion', 'Centre wheel on third pinion', 'Third wheel on fourth pinion', 'Fourth wheel on escape pinion', 'A tooth on the ruby', 'The ruby pin takes it home'];
  for (let i = 0; i < WHAT.length; i++) { const e = document.createElement('p'); e.innerHTML = '<b></b><i></i>'; box.append(e); const dot = mk('circle'), halo = mk('circle'), l = mk('path'); halo.setAttribute('class', 'halo'); dot.setAttribute('class', 'spark'); l.setAttribute('class', 'lead'); rows.push({ e, dot, halo, l }); }
  let stoneN = 0;
  F.read = () => { const r = sim.readout(), T = sim.train, c = sim.state.contact, st = sim.state; if (c?.normalForce_mN) stoneN = Math.max(stoneN * .995, c.normalForce_mN * 1e-3); const q = T.contacts ? T.contacts(st.train, r.barrel_torque_Nmm) : [], tooth = view.tooth(), [jx, jy] = rot2(st.theta, ...jc), j = out(jx + (E.C_pb?.[0] || 0), jy + (E.C_pb?.[1] || 0));
    const L = q.map((m, i) => ({ at: [...m.point, Object.values(Z)[i]], n: weight(m.push_N), lost: `${((T.stages[i].teeth + T.stages[i].pivots) * 100).toFixed(0)} % stays here as rubbing` }));
    L.push({ at: tooth ? [tooth.at[0], tooth.at[1], tooth.at[2]] : [...view.stoneRest.o, layout.zLever], n: weight(stoneN || .9e-3), lost: 'five times a second' }); L.push({ at: [j[0], j[1], -1.1], n: `${(r.energy_per_beat_J * 1e6).toFixed(1)} \u00b5J`, lost: 'a beat, before the ruby takes its share' }); return L; };
  const v = new Vector3(); let data = null, age = 9;
  F.step = dt => {
    F.t = F.held ? F.t + dt : F.t; F.on = F.held ? Math.min(1, F.on + dt * 4) : Math.max(0, F.on - dt * 1.6); box.style.opacity = F.on; svg.classList.toggle('force', F.on > 0); if (!F.on) { if (!F.held) F.t = 0; for (const r of rows) for (const e of [r.dot, r.halo, r.l]) e.style.opacity = 0; path.style.opacity = 0; return; }
    if ((age += dt) > .25 || !data) { age = 0; data = F.read(); } let d = '';
    data.forEach((k, i) => { const r = rows[i], u = Math.min(1, Math.max(0, (F.t - i * STEP) / STEP)), p = view.project(v.set(...k.at)), o = u * F.on; if (r.n !== k.n) { r.n = k.n; r.e.firstChild.textContent = `${WHAT[i]}: ${k.n}`; r.e.lastChild.textContent = k.lost; } r.e.style.opacity = u;
      if (u > 0) { const w = u; d += (i ? 'L' : 'M') + (i && u < 1 ? [0, 1].map(m => { const a = F.last[m], b = m ? p.y : p.x; return (a + (b - a) * w).toFixed(1); }).join(' ') : p.x.toFixed(1) + ' ' + p.y.toFixed(1)); } F.last = [p.x, p.y];
      const pulse = 1 + .35 * Math.sin((F.t * 5 - i * .9)); r.dot.setAttribute('cx', p.x); r.dot.setAttribute('cy', p.y); r.dot.setAttribute('r', 2.4); r.halo.setAttribute('cx', p.x); r.halo.setAttribute('cy', p.y); r.halo.setAttribute('r', 11 * pulse); r.dot.style.opacity = o; r.halo.style.opacity = o * .55;
      const b = r.e, x = b.offsetLeft + box.offsetLeft + b.firstChild.offsetWidth + 6, y = b.offsetTop + box.offsetTop + 10; r.l.setAttribute('d', `M${x} ${y}L${p.x.toFixed(1)} ${p.y.toFixed(1)}`); r.l.style.opacity = u * F.on * .38; });
    path.setAttribute('d', d); path.style.opacity = F.on * .9;
  };
  return F;
}
