// Takes triangles away where nobody can see them go. Reads a job file from build.py, writes the new triangles beside it.
// A vertex may move the surface by at most `err` mm, and turning a normal by `turn` rad counts as much as moving by `err`.
import { readFileSync, writeFileSync } from 'node:fs';
import { MeshoptSimplifier as S } from '../page/node_modules/meshoptimizer/meshopt_simplifier.js';
await S.ready;
const dir = process.argv[2], jobs = JSON.parse(readFileSync(`${dir}/jobs.json`)), bin = readFileSync(`${dir}/in.bin`), buf = bin.buffer.slice(bin.byteOffset, bin.byteOffset + bin.length);
const out = []; let at = 0;
for (const j of jobs) {
  const xyz = new Float32Array(buf, j.v, j.nv * 3), n = new Float32Array(buf, j.n, j.nv * 3), idx = new Uint32Array(buf, j.t, j.nt * 3);
  const w = j.err / (S.getScale(xyz, 3) * j.turn);
  const [t] = S.simplifyWithAttributes(idx, xyz, 3, n, 3, [w, w, w], null, 0, j.err, ['ErrorAbsolute']);
  out.push(Buffer.from(t.buffer, t.byteOffset, t.byteLength)); j.at = at; j.count = t.length; at += t.length;
}
writeFileSync(`${dir}/out.bin`, Buffer.concat(out)); writeFileSync(`${dir}/out.json`, JSON.stringify(jobs.map(j => ({ id: j.id, at: j.at, count: j.count }))));
