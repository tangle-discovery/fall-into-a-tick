// Unpacks the watch: base64 -> gzip -> meshopt streams -> three.js geometries. The writer is build.mjs.
import { BufferAttribute, BufferGeometry, Group, Mesh } from 'three';
import { MeshoptDecoder } from 'meshoptimizer/decoder';

export async function inflate(from) {
  const bin = typeof from === "string" ? Uint8Array.from(atob(from), c => c.charCodeAt(0)) : from;
  return new Uint8Array(await new Response(new Blob([bin]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
}
export async function unpack(from) {
  const [raw] = await Promise.all([inflate(from), MeshoptDecoder.ready]); const n = new DataView(raw.buffer).getUint32(0, true);
  const head = JSON.parse(new TextDecoder().decode(raw.subarray(4, 4 + n))), base = 4 + n, out = [];
  for (const p of head.parts) {
    const g = new BufferGeometry(), pos = new Uint8Array(p.nv * 8), nor = new Uint8Array(p.nv * 4), idx = new Uint8Array(p.ni * 4);
    MeshoptDecoder.decodeGltfBuffer(pos, p.nv, 8, raw.subarray(base + p.pos[0], base + p.pos[0] + p.pos[1]), 'ATTRIBUTES');
    MeshoptDecoder.decodeGltfBuffer(nor, p.nv, 4, raw.subarray(base + p.nor[0], base + p.nor[0] + p.nor[1]), 'ATTRIBUTES', 'OCTAHEDRAL');
    MeshoptDecoder.decodeGltfBuffer(idx, p.ni, 4, raw.subarray(base + p.idx[0], base + p.idx[0] + p.idx[1]), 'TRIANGLES');
    const q = new Int16Array(pos.buffer), v = new Float32Array(p.nv * 3), s = p.scale; for (let i = 0; i < p.nv; i++) { v[3 * i] = q[4 * i] * s + p.mid[0]; v[3 * i + 1] = q[4 * i + 1] * s + p.mid[1]; v[3 * i + 2] = q[4 * i + 2] * s + p.mid[2]; }
    const nn = new Int8Array(nor.buffer), n3 = new Int8Array(p.nv * 4); n3.set(nn);
    g.setAttribute('position', new BufferAttribute(v, 3)); g.setAttribute('normal', new BufferAttribute(n3, 4, true)); g.attributes.normal.itemSize = 4;
    g.setIndex(new BufferAttribute(p.nv < 65536 ? Uint16Array.from(new Uint32Array(idx.buffer)) : new Uint32Array(idx.buffer), 1)); out.push({ ...p, geometry: g });
  }
  return { ...head, parts: out };
}
void Group; void Mesh;
