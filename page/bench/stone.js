// The bottom of the fall by itself: the real parts round the entry stone at an instant of the engine's tick, live shaders.
// #u=.97&w=-.95&h=.07&yaw=30&pitch=0&fov=95&ms=3&level=1   the same words as render/stone.py
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { makeStudio, SHARED } from '../src/studio.js';
import { makeMaterial, finishFor } from '../src/materials.js';
import * as ruby from '../src/ruby.js';
import glb from '../../build/movement.glb';
import geo from '../../build/geometry.json';
import poses from '../../build/poses.json';
void ruby; const q = Object.fromEntries(new URLSearchParams(location.hash.slice(1))), num = (k, d) => +(q[k] ?? d), level = num('level', 1), W = innerWidth, H = innerHeight;
const renderer = new THREE.WebGLRenderer({ antialias: level > 0, preserveDrawingBuffer: true }); renderer.setSize(W, H); document.body.append(renderer.domElement);
renderer.debug.onShaderError = (gl, p, v, f) => console.error((gl.getShaderInfoLog(f) || gl.getShaderInfoLog(v) || gl.getProgramInfoLog(p)).slice(0, 1500));
const studio = makeStudio({ level }); studio.install(renderer, { exposure: num('exp', 1) }); const scene = new THREE.Scene(), move = new THREE.Group(); scene.add(move); scene.background = new THREE.Color(0x020203);
const f = geo.layout.escapement_frame, L = geo.layout.arbors, A = f.angle_rad, zE = geo.layout.escape_plane_z, inMove = (x, y, phi = 0) => { const a = A + phi, c = Math.cos(a), s = Math.sin(a); return [c * x - s * y + f.origin[0], s * x + c * y + f.origin[1]]; };
const near = (q.parts || 'pallet_stone_entry,pallet_fork,balance_wheel,escape_wheel,escape_pinion,fourth_wheel,fourth_pinion,pallet_bridge,train_bridge,main_plate,centre_wheel,stud_holder,jewel_fourth_upper,jewel_escape_upper,jewel_third_upper,balance_cock,hairspring,roller_table')
  .split(','), all = !!q.eye && !q.parts;
const LK = q.face === 'lock', land = poses.landing, one = LK && (q.pull ? land.unlocking.rows : land.rows).reduce((a, r) => Math.abs(r[0] - num('ms', -.15)) < Math.abs(a[0] - num('ms', -.15)) ? r : a);      // #face=lock&ms=-.15 : the tooth coming down on the locking face, ms from the first touch
const row = LK ? [one[0], one[1], one[2], one[3], one[4], 'entry', null, null] : poses.rows.reduce((a, r) => Math.abs(r[0] - num('ms', 3)) < Math.abs(a[0] - num('ms', 3)) ? r : a), [, theta, phi, psi, phase, , cx, cy] = row, AX = { balance: ['balance', theta], lever: ['pallet', phi], escape: ['escape', psi], hairspring: ['balance', 0] };
const file = await new GLTFLoader().parseAsync(glb.buffer.slice(glb.byteOffset, glb.byteOffset + glb.byteLength), ''), mats = {};
for (const m of [...file.scene.children]) { if (!all && !near.includes(m.name)) continue; const ax = AX[m.userData.group], g = new THREE.BufferGeometry(), c = ax ? L[ax[0]] : [0, 0]; m.updateMatrix(); for (const k of ['position', 'normal']) { const a = m.geometry.attributes[k], b = new Float32Array(a.count * 3), v = new THREE.Vector3(); for (let i = 0; i < a.count; i++) { v.fromBufferAttribute(a, i); if (k === 'position') v.applyMatrix4(m.matrix); v.toArray(b, 3 * i); } g.setAttribute(k, new THREE.BufferAttribute(b, 3)); } g.setIndex(m.geometry.index);
  g.translate(-c[0], -c[1], 0); g.computeBoundingBox(); const b = g.boundingBox, own = ax ? [0, 0] : [(b.min.x + b.max.x) / 2, (b.min.y + b.max.y) / 2];
  const M = new THREE.Mesh(g, makeMaterial(finishFor(m.name), { part: m.name, level, centre: own, radius: (b.max.x - b.min.x) / 2 })); M.position.set(c[0], c[1], 0); if (ax) M.rotation.z = ax[1]; M.name = m.name; move.add(M); mats[m.name] = M.material; }
const S = geo.escapement.stones.entry, lock = inMove(...S.impulse_face[0], phi), off = inMove(...S.impulse_face[1], phi), O = inMove(0, 0, phi), nn = inMove(...S.normal_impulse, phi).map((v, i) => v - O[i]), len = Math.hypot(off[0] - lock[0], off[1] - lock[1]), t = [(off[0] - lock[0]) / len, (off[1] - lock[1]) / len], half = S.thickness / 2;
const stand = (u, w, h) => new THREE.Vector3(lock[0] + (off[0] - lock[0]) * u + nn[0] * h, lock[1] + (off[1] - lock[1]) * u + nn[1] * h, zE + w * half);
const kl = inMove(...S.locking_corner, phi), ku = inMove(...S.locking_face[1], phi), nl0 = inMove(...S.normal_locking, phi), nl = [nl0[0] - O[0], nl0[1] - O[1]], wl = Math.hypot(ku[0] - kl[0], ku[1] - kl[1]), tl = [(ku[0] - kl[0]) / wl, (ku[1] - kl[1]) / wl];
const free = q.eye ? q.eye.split(',').map(Number) : null; if (q.stand !== '0' && (free || q.stand)) { const { makeStand } = await import('../src/stand.js'); move.add(makeStand({ level })); }
const eye = free ? new THREE.Vector3(...free) : LK ? new THREE.Vector3(kl[0] + tl[0] * wl * num('u', .29) + nl[0] * num('h', .05), kl[1] + tl[1] * wl * num('u', .29) + nl[1] * num('h', .05), zE + num('w', 1.02) * half) : stand(num('u', .97), num('w', -.95), num('h', .07)), y = num('yaw', LK ? -43 : 30) * Math.PI / 180, p = num('pitch', LK ? 18 : 0) * Math.PI / 180, dir = new THREE.Vector3(-t[0] * Math.sin(y) * Math.cos(p) + nn[0] * Math.sin(p), -t[1] * Math.sin(y) * Math.cos(p) + nn[1] * Math.sin(p), Math.cos(y) * Math.cos(p));
if (LK) dir.set(-tl[0] * Math.cos(y) * Math.cos(p) + nl[0] * Math.sin(p), -tl[1] * Math.cos(y) * Math.cos(p) + nl[1] * Math.sin(p), Math.sin(y) * Math.cos(p));
const F = num('fov', LK ? 116 : 95) * Math.PI / 180, cam = new THREE.PerspectiveCamera(W > H ? 2 * Math.atan(Math.tan(F / 2) * H / W) * 180 / Math.PI : F * 180 / Math.PI, W / H, .002, 60); cam.up.set(...(LK ? nl : nn), 0); cam.position.copy(eye); cam.lookAt(eye.clone().add(dir)); if (free) { cam.fov = num('fov', 8); cam.near = 5; cam.far = 900; const r = num('roll', 26) * Math.PI / 180; cam.up.set(Math.sin(r), Math.cos(r), .1); cam.lookAt(...(q.at || '2,0,0').split(',').map(Number)); cam.updateProjectionMatrix(); } cam.updateMatrixWorld();
if (LK) { const E = geo.escapement.escape_wheel, a = A + psi + one[5] * 2 * Math.PI / 15, c = Math.cos(a), s = Math.sin(a), w = v => [c * v[0] - s * v[1], s * v[0] + c * v[1]], T = w(E.toe); SHARED.uToe.value.set(T[0] + L.escape[0], T[1] + L.escape[1], zE, E.thickness / 2); SHARED.uToothN.value.set(...w(E.normal_plane), ...w(E.normal_front)); SHARED.uLanding.value.set(.126, Math.max(one[0], -.6) * 1e-3, Math.max(one[7], 0) * 1e-3, one[7] <= 0 ? 1 : 0); }
move.updateMatrixWorld(true); const mid = stand(.5, 0, 0), touch = phase === 'impulse' ? [cx, cy] : null;
studio.update({ camera: cam, renderer, root: move, deep: num('deep', 1), roof: { centre: [...L.balance, 0], rim: [6.3, 7], spring: [.65, 3.65, 13.5], theta, arms: 3 } });
studio.look(renderer, move, { width: 48, fineAt: free ? null : [mid.x, mid.y], fineTop: num('ftop', zE + half + .02) }); globalThis.dispatchEvent(new Event('posed'));
mats.pallet_stone_entry.onBeforeRender(0, 0, 0, move.getObjectByName('pallet_stone_entry').geometry); if (mats.pallet_stone_entry.userData.oil) mats.pallet_stone_entry.userData.oil({ amount: num('oil', 1), touch: touch && (([a, b]) => { const c = Math.cos(A), s = Math.sin(A); return [c * a - s * b, s * a + c * b]; })(touch), pull: touch ? 1 : 0, mesh: move.getObjectByName('pallet_stone_entry') });
if (q.dust !== '0' && !free) { ruby.dustStone(move.getObjectByName('pallet_stone_entry'), { level }); move.updateMatrixWorld(true); }
if (studio.backdrop) scene.add(studio.backdrop());
const t0 = performance.now(), px = new Uint8Array(4), gl = renderer.getContext(); renderer.render(scene, cam); gl.readPixels(0, 0, 1, 1, 6408, 5121, px); const t1 = performance.now(); renderer.render(scene, cam); gl.readPixels(0, 0, 1, 1, 6408, 5121, px);
console.log(`phase ${phase}; first ${Math.round(t1 - t0)} ms, then ${Math.round(performance.now() - t1)} ms`); document.body.dataset.done = 1; void SHARED;
