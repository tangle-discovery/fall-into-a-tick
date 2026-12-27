#!/usr/bin/env node
// Builds page/index.html: one file, no network. Geometry from build/movement.glb (or stand-ins until it exists), numbers from
// build/params.json and build/geometry.json, the engine from engine/, poster and light from page/src.
import * as esbuild from 'esbuild';
import { gzipSync } from 'node:zlib';
import { readFileSync as read, writeFileSync as write, existsSync as has, mkdirSync, readdirSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { MeshoptEncoder } from 'meshoptimizer/encoder';
import { MeshoptSimplifier } from 'meshoptimizer/simplifier';
import { build as standin } from './tools/standin.mjs';
import { readGlb } from './tools/glb.mjs';
import { crewParts } from './tools/standin_crew.mjs';
import { execFileSync } from 'node:child_process';

const here = dirname(fileURLToPath(import.meta.url)), root = resolve(here, '..'), src = join(here, 'src'), B = f => join(root, 'build', f);
const json = (f, d) => has(f) ? JSON.parse(read(f, 'utf8')) : d;
await Promise.all([MeshoptEncoder.ready, MeshoptSimplifier.ready]);

const params = json(B('params.json'), { beat: { beats_per_hour: 18000, lift_angle: 44 }, hairspring: {}, balance: {} });
const geometry = json(B('geometry.json'), null), real = has(B('movement.glb')) && geometry?.layout, S = real ? readGlb(B('movement.glb'), geometry) : (s => ({ ...s, stones: { entry: s.escapement.entry, exit: s.escapement.exit } }))(standin(geometry));

// ---- weld, quantise, compress
const chunks = []; let at = 0; const put = u8 => { const r = [at, u8.length]; chunks.push(u8); at += u8.length; return r; };
function packPart(p) {
  const P = p.geometry.attributes.position.array, N = p.geometry.attributes.normal.array, I = p.geometry.index?.array, n = I ? I.length : P.length / 3;
  const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let i = 0; i < P.length; i++) { lo[i % 3] = Math.min(lo[i % 3], P[i]); hi[i % 3] = Math.max(hi[i % 3], P[i]); }
  const mid = lo.map((v, i) => (v + hi[i]) / 2), scale = Math.max(...hi.map((v, i) => v - lo[i])) / 2 / 32700 || 1e-6;
  const map = new Map(), pos = [], nor = [], idx = new Uint32Array(n);
  for (let k = 0; k < n; k++) { const i = I ? I[k] : k, q = [0, 1, 2].map(j => Math.round((P[3 * i + j] - mid[j]) / scale)), m = [0, 1, 2].map(j => Math.round(N[3 * i + j] * 40)); const key = q.join() + '|' + m.join(); let v = map.get(key); if (v === undefined) { v = map.size; map.set(key, v); pos.push(...q, 0); nor.push(N[3 * i], N[3 * i + 1], N[3 * i + 2], 0); } idx[k] = v; }
  const keep = []; for (let k = 0; k < n; k += 3) if (idx[k] !== idx[k + 1] && idx[k + 1] !== idx[k + 2] && idx[k] !== idx[k + 2]) keep.push(idx[k], idx[k + 1], idx[k + 2]);
  let index = Uint32Array.from(keep); const nv0 = map.size; const [remap, unique] = MeshoptEncoder.reorderMesh(index, true, true);
  const pp = new Int16Array(unique * 4), nn = new Float32Array(unique * 4); for (let i = 0; i < nv0; i++) { const r = remap[i]; if (r === 0xffffffff) continue; pp.set(pos.slice(4 * i, 4 * i + 4), 4 * r); nn.set(nor.slice(4 * i, 4 * i + 4), 4 * r); }
  // coarser index lists over the same vertices: 5 um and 30 um of error, for parts seen from farther away
  const xyz = new Float32Array(unique * 3); for (let i = 0; i < unique; i++) for (let j = 0; j < 3; j++) xyz[3 * i + j] = pp[4 * i + j] * scale; const lods = [[0, index.length]]; let all = index, prev = index;
  for (const err of [.005, .03]) { const [li] = MeshoptSimplifier.simplify(prev, xyz, 3, 0, err, ['ErrorAbsolute', 'Prune', 'Permissive']); if (li.length < prev.length * .8 && li.length) { const o = MeshoptEncoder.reorderMesh ? li : li; lods.push([all.length, o.length]); const j = new Uint32Array(all.length + o.length); j.set(all); j.set(o, all.length); all = j; prev = li; } else lods.push(lods.at(-1)); }
  index = all;
  return { id: p.id, lods, at: p.at, rotor: p.rotor, radius: +Math.max(hi[0], -lo[0], hi[1], -lo[1]).toFixed(3), scale, mid, nv: unique, ni: index.length, pos: put(MeshoptEncoder.encodeGltfBuffer(new Uint8Array(pp.buffer), unique, 8, 'ATTRIBUTES')), nor: put(MeshoptEncoder.encodeGltfBuffer(MeshoptEncoder.encodeFilterOct(nn, unique, 4, 8), unique, 4, 'ATTRIBUTES')), idx: put(MeshoptEncoder.encodeGltfBuffer(new Uint8Array(index.buffer), index.length, 4, 'TRIANGLES')) };
}
// ---- the machine: page/src/machine.js with the bytes of page/tools/pack_crew.py; while they are not there, the crew's files made coarse here
const machine = has(join(src, 'machine.js')) && has(B('page/coarse.bin')) && process.env.STANDIN !== '1', axes = {};
let parts = [], head = null, packed, fine = Buffer.alloc(0);
if (machine) { packed = read(process.env.COARSE || B('page/coarse.bin')); if (has(B('page/fine.bin'))) fine = read(B('page/fine.bin')); }
else if (has(B('page/standin.bin'))) packed = read(B('page/standin.bin'));
else {
const pose = JSON.parse(execFileSync('python3', ['-c', 'import json;from crew.pose import POSE;from crew.kit import AT,AXIS;print(json.dumps([POSE,{k:list(map(float,AT[v]))[:2] for k,v in AXIS.items()}]))'], { cwd: root }).toString()), at0 = geometry.layout.arbors; for (const [k, v] of Object.entries(pose[1])) axes[k] = { at: v };
for (const [k, a] of Object.entries({ winding: 'barrel', crown_wheel: 'crown_wheel', regulator: 'balance', hairspring: 'balance', motion_cannon: 'centre', motion_hour: 'centre', motion_minute: 'minute_wheel' })) if (at0[a]) axes[k] = { at: at0[a].slice(0, 2) };
const seen = new Map(); parts = (await crewParts(B('crew'))).map(p => { const { geometry: g, ...rest } = p; if (g) seen.set(p.key, packPart({ id: p.id, at: [0, 0, 0], geometry: g })); const { id, at, rotor, ...q } = seen.get(p.key); return { ...q, ...rest }; });
head = Buffer.from(JSON.stringify({ parts, pose: pose[0], axis: axes }));
const len = Buffer.alloc(4); len.writeUInt32LE(head.length); packed = gzipSync(Buffer.concat([len, head, ...chunks.map(c => Buffer.from(c))]), { level: 9 }); mkdirSync(B('page'), { recursive: true }); write(B('page/standin.bin'), packed);
}

// ---- code
const opt = (f, d) => has(join(src, f)) ? join(src, f) : join(src, d);
const alias = { '#machine': join(src, machine ? 'machine.js' : 'standin_machine.js'), '#hairspring': join(root, 'engine/hairspring.js'), '#engine': has(join(root, 'engine/engine.js')) ? join(root, 'engine/engine.js') : join(src, 'standin_engine.js'), '#ruby': opt('ruby.js', 'no_ruby.js'), '#fathom': opt('fathom.js', 'no_ruby.js') };
const common = { bundle: true, minify: true, write: false, format: 'esm', target: 'es2022', nodePaths: [join(here, 'node_modules')], alias, legalComments: 'none', logLevel: 'warning' };
const voices = () => { const all = {}; for (const f of readdirSync(join(root, 'crew/voice')).filter(f => f.endsWith('.json') && !/^(moments|sums)/.test(f))) for (const [k, v] of Object.entries(json(join(root, 'crew/voice', f), {}))) if (Array.isArray(v)) all[k] = v.filter(q => q.say).map(({ say, src, tag }) => ({ say, src, tag })); return `export default ${JSON.stringify(all)}`; };
common.plugins = [{ name: 'voices', setup(b) { b.onResolve({ filter: /^#voices$/ }, () => ({ path: 'voices', namespace: 'voices' })); b.onLoad({ filter: /.*/, namespace: 'voices' }, () => ({ contents: voices(), loader: 'js' })); } }];
const worker = (await esbuild.build({ ...common, entryPoints: [join(src, 'ahead.js')], format: 'iife' })).outputFiles[0].text;
const { springShapes } = await import('data:text/javascript;base64,' + Buffer.from((await esbuild.build({ ...common, minify: false, entryPoints: [join(src, 'spring_shapes.js')] })).outputFiles[0].text).toString('base64'));
const sp = springShapes(params, { gap: .011 }), spring = { n: sp.n, m: sp.m, height: sp.height, thickness: sp.thickness, q: Buffer.from(Int16Array.from(sp.data, v => Math.round(v * 6000)).buffer).toString('base64') };
// half a minute of beats already on the paper when the page opens, from the same engine and the same settings as the page starts with
const START = { windTurns: 6, gravity: [0, 0, -9.80665], beatErrorDeg: .6, pinGap_mm: .011 };
const past = await (async () => { const { createEngine } = await import(alias['#engine']); const e = createEngine(params, geometry, { amplitude: 290, set: START }), out = []; let last = -1; while (e.state.t < 60) { e.step(.02); for (const v of e.events.splice(0)) if (v.kind === 'jewel_strikes_notch' && v.t - last > .1) { last = v.t; if (v.t > 30) out.push(v.t); } } return { start: START, amplitude: e.state.amplitude_deg, beats: out.map(v => +(v - out.at(-1)).toFixed(6)) }; })();
const res = await esbuild.build({ ...common, entryPoints: [join(src, 'main.js')], define: { __WORKER__: JSON.stringify(worker) }, loader: { '.json': 'json' }, metafile: true }), js = res.outputFiles[0].text;

// ---- html
const b64 = f => read(f).toString('base64'), font = (n, f, s = 'normal') => `@font-face{font-family:${n};font-style:${s};src:url(data:font/ttf;base64,${b64(join(here, 'fonts', f))})}`;
// the still picture and its balance frames: page/src/plate/, made by page/plate.py from the live watch or by the light artist
const mime = f => f.endsWith('png') ? 'png' : f.endsWith('webp') ? 'webp' : f.endsWith('avif') ? 'avif' : 'jpeg', uri = f => `data:image/${mime(f)};base64,${b64(f)}`, pd = join(src, 'plate'), plate = json(join(pd, 'plate.json'), null), sheets = {};
if (plate) for (const k of Object.keys(plate)) for (const l of plate[k].layers) sheets[l.sheet] = uri(join(pd, l.sheet));
const dd = join(src, 'deep'), deep = json(join(dd, 'deep.json'), null); if (deep) for (const k of Object.keys(deep)) sheets[deep[k].sheet] = uri(join(dd, deep[k].sheet));
const pic = plate ? `<picture id="poster"><source media="(max-aspect-ratio:1/1)" srcset="${uri(join(pd, plate.portrait.plate))}"><img alt="An open watch movement, seen from the balance side, running" src="${uri(join(pd, plate.landscape.plate))}"></picture>` : '<div id="poster"></div>';
const html = read(join(src, 'shell.html'), 'utf8').replace('/*FONTS*/', () => font('Routed', 'routed-gothic.ttf') + font('Routed', 'routed-gothic-half-italic.ttf', 'italic') + font('Routed Narrow', 'routed-gothic-narrow.ttf'))
  .replace('<!--POSTER-->', () => pic).replace('/*DATA*/', () => `globalThis.WATCH=${JSON.stringify({ params, geometry, spring, past, layout: S.layout, stones: S.stones, plate, sheets, deep }).replace(/</g, '\\u003c')}`).replace('<!--GEO-->', () => `<script type="text/plain" id="geo-coarse">${packed.toString('base64')}</script><script type="text/plain" id="geo-fine">${fine.toString('base64')}</script>`).replace('/*MAIN*/', () => js.replace(/<\/script/g, '<\\/script'));
write(process.env.OUT || join(here, 'index.html'), html);
const mb = Buffer.byteLength(html) / 2 ** 20;
console.log(`page/index.html ${mb.toFixed(2)} MB  geometry ${(packed.length / 1024).toFixed(0)} + ${(fine.length / 1024).toFixed(0)} kB  code ${(js.length / 1024).toFixed(0)} kB  ${machine ? 'machine.js' : 'stand-in machine'}, ${alias['#engine'].includes('standin') ? 'stand-in engine' : 'engine.js'}, ${alias['#ruby'].includes('no_ruby') ? 'flat ruby' : 'ruby.js'}`);
if (mb > 7) { console.error('over 7 MB'); process.exit(1); }
