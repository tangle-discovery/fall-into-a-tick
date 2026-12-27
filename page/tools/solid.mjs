// The watch as solid intervals: which part fills z between a and b above the point (x, y). Used to lay the path of the fall through
// free space and to check that it stays there. Movers that turn are taken as everything they sweep.
import { readGlb } from './glb.mjs';
import { readFileSync, existsSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { crewParts } from './standin_crew.mjs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
const root = join(dirname(fileURLToPath(import.meta.url)), '../..');
export const geo = JSON.parse(readFileSync(join(root, 'build/geometry.json'), 'utf8')), S = readGlb(join(root, 'build/movement.glb'), geo);
// the crew's whole machine stands in for the measured one as soon as it has been built: every piece turned back to its drawn zero, about its arbor
if (existsSync(join(root, 'build/crew/train.glb')) && process.env.OLD !== '1') {
  const [POSE, AX] = JSON.parse(execFileSync('python3', ['-c', 'import json;from crew.pose import POSE;from crew.kit import AT,AXIS;print(json.dumps([POSE,{k:list(map(float,AT[v]))[:2] for k,v in AXIS.items()}]))'], { cwd: root }).toString()), seen = {};
  S.parts = (await crewParts(join(root, 'build/crew'), .003)).filter(p => p.sub !== 'bench').map(p => { const g = p.geometry ? seen[p.key] = p.geometry : seen[p.key], c = AX[p.moves] || [0, 0], a = p.turn - (AX[p.moves] ? POSE[p.moves] || 0 : 0), q = AX[p.moves] ? POSE[p.moves] || 0 : 0, dx = p.at[0] - c[0], dy = p.at[1] - c[1], ox = dx * Math.cos(q) + dy * Math.sin(q), oy = dy * Math.cos(q) - dx * Math.sin(q), Q = g.attributes.position.array, V = new Float32Array(Q.length); for (let i = 0; i < Q.length; i += 3) { V[i] = Q[i] * Math.cos(a) - Q[i + 1] * Math.sin(a) + ox; V[i + 1] = Q[i] * Math.sin(a) + Q[i + 1] * Math.cos(a) + oy; V[i + 2] = Q[i + 2] + p.at[2]; } return { id: p.id, kind: p.kind, rotor: AX[p.moves] ? p.moves : null, at: [c[0], c[1], 0], geometry: { attributes: { position: { array: V } }, index: g.index } }; });
}
const C = .5, cells = new Map(); let laid = false;
const lay = () => { if (laid) return; laid = true; for (const p of S.parts) { const P = p.geometry.attributes.position.array, I = p.geometry.index.array; for (let k = 0; k < I.length; k += 3) { const t = [0, 1, 2].map(j => [P[3 * I[k + j]] + p.at[0], P[3 * I[k + j] + 1] + p.at[1], P[3 * I[k + j] + 2] + p.at[2]]); const x0 = Math.floor(Math.min(...t.map(q => q[0])) / C), x1 = Math.floor(Math.max(...t.map(q => q[0])) / C), y0 = Math.floor(Math.min(...t.map(q => q[1])) / C), y1 = Math.floor(Math.max(...t.map(q => q[1])) / C); for (let i = x0; i <= x1; i++) for (let j = y0; j <= y1; j++) { const key = i + ',' + j; if (!cells.has(key)) cells.set(key, []); cells.get(key).push([p.id, t]); } } } };
export function column(x, y) {        // [[id, z0, z1], ...] from the top down
  lay(); x += 1.37e-5; y += 2.11e-5; const hits = new Map(); for (const [id, [a, b, c]] of cells.get(Math.floor(x / C) + ',' + Math.floor(y / C)) || []) { const d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1]); if (Math.abs(d) < 1e-14) continue; const u = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / d, v = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / d, w = 1 - u - v; if (u < 0 || v < 0 || w < 0) continue; if (!hits.has(id)) hits.set(id, []); hits.get(id).push(u * a[2] + v * b[2] + w * c[2]); }
  const out = []; for (const [id, z] of hits) { z.sort((p, q) => p - q); for (let i = 0; i + 1 < z.length; i += 2) if (z[i + 1] - z[i] > 1e-5) out.push([id, z[i], z[i + 1]]); }
  const B = S.layout.positions.balance, r = Math.hypot(x - B[0], y - B[1]); if (r > 6.25 && r < 7.02) { /* rim itself is in the model */ } else if (r <= 6.25 && r > .9) out.push(['balance_arms_swept', S.layout.zRim - .11, S.layout.zRim + .11]);
  return out.sort((a, b) => b[2] - a[2]);
}
