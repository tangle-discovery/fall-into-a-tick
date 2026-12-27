// Reads the crew's GLB files, made coarse to `err` mm: one mesh a piece, for the checks (solid.mjs) and for page/src/standin_machine.js.
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { MeshoptSimplifier } from 'meshoptimizer/simplifier';
export async function crewParts(dir, err = .03) {
  await MeshoptSimplifier.ready; const out = [];
  for (const f of readdirSync(dir).filter(f => f.endsWith('.glb')).sort()) {
    const b = readFileSync(join(dir, f)), n = b.readUInt32LE(12), j = JSON.parse(b.subarray(20, 20 + n)), o = 28 + n, meta = JSON.parse(readFileSync(join(dir, f.replace('.glb', '.json')))).parts;
    const get = i => { const a = j.accessors[i], v = j.bufferViews[a.bufferView], c = a.count * (a.type === 'VEC3' ? 3 : 1), at = o + (v.byteOffset || 0), s = b.buffer.slice(b.byteOffset + at, b.byteOffset + at + c * 4); return a.componentType === 5126 ? new Float32Array(s) : new Uint32Array(s); };
    j.meshes.forEach((m, mi) => {
      const places = j.nodes.filter(x => x.mesh === mi), P = [], N = [], I = [], big = meta[m.name] && Math.max(...meta[m.name].hi.map((v, k) => v - meta[m.name].lo[k]));
      for (const p of m.primitives) { const a = get(p.attributes.POSITION), q = get(p.attributes.NORMAL), base = P.length / 3; let ix = get(p.indices); if (ix.length > 900) [ix] = MeshoptSimplifier.simplify(ix, a, 3, 0, Math.min(err, big / 200), ['ErrorAbsolute', 'Prune', 'Permissive']); for (let i = 0; i < a.length; i += 3) { P.push(a[i], -a[i + 2], a[i + 1]); N.push(q[i], -q[i + 2], q[i + 1]); } for (const i of ix) I.push(i + base); }
      places.forEach((x, k) => out.push({ id: places.length > 1 ? `${m.name}.${k}` : m.name, kind: m.name, sub: f.slice(0, -4), moves: x.extras?.moves || 'fixed', blow: meta[m.name]?.blow, box: meta[m.name] && [meta[m.name].lo, meta[m.name].hi], material: j.materials[m.primitives[0].material]?.name || '', at: [x.translation[0], -x.translation[2], x.translation[1]], turn: 2 * Math.atan2(x.rotation[1], x.rotation[3]), key: f + mi, geometry: k ? null : { attributes: { position: { array: Float32Array.from(P) }, normal: { array: Float32Array.from(N) } }, index: { array: Uint32Array.from(I) } } }));
    });
  }
  return out;
}
