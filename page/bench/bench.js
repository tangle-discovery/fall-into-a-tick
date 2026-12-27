// The test bench for finishes: every metal on a disc, a bar and a screw, under the watch's own light.
import * as THREE from 'three';
import { makeStudio, SHARED } from '../src/studio.js';
import { makeMaterial, FINISHES } from '../src/materials.js';
import * as rubyModule from '../src/ruby.js';
void rubyModule;
const q = Object.fromEntries(new URLSearchParams(location.hash.slice(1)));
const W = innerWidth, H = innerHeight, level = +(q.level ?? 1);
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); renderer.setSize(W, H); document.body.append(renderer.domElement);
renderer.debug.onShaderError = (gl, p, v, f) => { const s = gl.getShaderInfoLog(f) || gl.getShaderInfoLog(v) || gl.getProgramInfoLog(p); document.title = 'ERROR'; console.error(s.slice(0, 1500)); };
const studio = makeStudio({ level }); studio.install(renderer, { exposure: +(q.exp || 1) });
const scene = new THREE.Scene(); scene.background = new THREE.Color(0x070707); const root = new THREE.Group(); scene.add(root);
function plate(shape, h, z, bevel = .05) { const g = new THREE.ExtrudeGeometry(shape, { depth: h - 2 * bevel, bevelThickness: bevel, bevelSize: bevel, bevelOffset: -bevel, bevelSegments: 1, curveSegments: 60 }); g.translate(0, 0, z + bevel); return g; }
const ring = (R, r = 0) => { const s = new THREE.Shape(); s.absarc(0, 0, R, 0, 2 * Math.PI, false); if (r) { const h = new THREE.Path(); h.absarc(0, 0, r, 0, 2 * Math.PI, true); s.holes.push(h); } return s; };
function gear(R, n, r) { const s = new THREE.Shape(); for (let i = 0; i < n * 4; i++) { const a = i / n / 4 * 2 * Math.PI, k = (i % 4 === 1 || i % 4 === 2) ? R : R * .92; s[i ? 'lineTo' : 'moveTo'](k * Math.cos(a), k * Math.sin(a)); } if (r) { const h = new THREE.Path(); h.absarc(0, 0, r, 0, 2 * Math.PI, true); s.holes.push(h); } return s; }
function slotted(R) { const s = new THREE.Shape(), w = R * .13; s.absarc(0, 0, R, Math.asin(w / R), Math.PI - Math.asin(w / R), false); s.closePath(); return s; }
const add = (geo, fin, at, o = {}) => { const m = new THREE.Mesh(geo, makeMaterial(fin, { part: o.part || fin + at.join(), level, ...o })); m.position.set(...at); root.add(m); return m; };
const box = (w, h, r = .4) => { const s = new THREE.Shape(); s.moveTo(-w / 2 + r, -h / 2); s.lineTo(w / 2 - r, -h / 2); s.absarc(w / 2 - r, -h / 2 + r, r, -Math.PI / 2, 0); s.lineTo(w / 2, h / 2 - r); s.absarc(w / 2 - r, h / 2 - r, r, 0, Math.PI / 2); s.lineTo(-w / 2 + r, h / 2); s.absarc(-w / 2 + r, h / 2 - r, r, Math.PI / 2, Math.PI); s.lineTo(-w / 2, -h / 2 + r); s.absarc(-w / 2 + r, -h / 2 + r, r, Math.PI, Math.PI * 1.5); return s; };
const screw = (x, y, z, R, fin = 'blued') => { for (const a of [.5, .5 + Math.PI]) { const m = add(plate(slotted(R), .32, 0, .035), fin, [x, y, z], { radius: R, part: 's' + x + y }); m.rotation.z = a; } add(plate(ring(R * .97), .14, 0, .01), fin, [x, y, z - .02], { radius: R * 1.4, part: 's' + x + y }); };
if (q.scene === 'wall') {
  const names = Object.keys(FINISHES); names.forEach((n, i) => { const x = (i % 6 - 2.5) * 6, y = (1.5 - Math.floor(i / 6)) * 6; add(/geneva|perlage|ground|matt/.test(n) ? plate(box(5.2, 5.2, .6), .8, 0, .12) : /sunray|snail|gilt$/.test(n) ? plate(gear(2.6, 40, .5), .4, 0, .05) : plate(ring(2.6, .5), .8, 0, .12), n, [x, y, 0], { radius: 2.6 }); });
} else {
  add(plate(ring(18.3), 1, -1.4, .1), 'perlage', [0, 0, 0]);
  const br = new THREE.Shape(); br.moveTo(-17, 2); br.bezierCurveTo(-8, 5, 0, -1, 17.5, 2.5); br.absarc(0, 0, 17.6, .14, Math.PI - .12, false); for (const [x, y, r] of [[6, 7, 1.1], [-5, 8, .8], [-10, 6, .8]]) { const h = new THREE.Path(); h.absarc(x, y, r, 0, 2 * Math.PI, true); br.holes.push(h); }
  add(plate(br, 1.6, 0, .12), 'geneva', [0, 0, 0]);
  add(plate(gear(5.3, 52), .42, 0, .05), 'sunray', [6, 9, 1.62], { radius: 5.3 }); screw(6, 9, 2.02, 1.5);
  add(plate(gear(3.4, 34), .42, 0, .05), 'snail', [13.2, 4.2, 1.62], { radius: 3.4 }); screw(13.2, 4.2, 2.02, 1.0, 'steel_polished');
  for (const [x, y] of [[-14, 5], [-2, 14.5], [-9.6, 12.5]]) screw(x, y, 1.5, .85);
  add(plate(gear(5, 80, 4.1), .22, 0, .02), 'gilt', [-4, -5, .1], { radius: 5 }); { const arm = new THREE.Shape(); arm.moveTo(-4.3, -.3); arm.lineTo(4.3, -.3); arm.lineTo(4.3, .3); arm.lineTo(-4.3, .3); add(plate(arm, .22, 0, .02), 'gilt', [-4, -5, .1], { radius: 5 }); }
  add(plate(ring(6.1, 5.2), 1, 0, .1), 'gilt_balance', [8, -8, .6], { radius: 6.1 }); const a2 = new THREE.Shape(); a2.moveTo(-5.4, -.35); a2.lineTo(5.4, -.35); a2.lineTo(5.4, .35); a2.lineTo(-5.4, .35); add(plate(a2, .3, 0, .03), 'gilt_balance', [8, -8, .8], { radius: 6.1 });
  { const pts = [], idx = [], nor = [], n = 1600, T = 13.5; for (let i = 0; i <= n; i++) { const a = i / n * T * 2 * Math.PI, r = .65 + (3.4 - .65) * i / n; for (const s of [-1, 1]) for (const z of [0, .15]) { pts.push((r + s * .0175) * Math.cos(a), (r + s * .0175) * Math.sin(a), z); nor.push(0, 0, 0); } if (i < n) { const b = 4 * i; for (const [p, q2] of [[0, 1], [1, 3], [3, 2], [2, 0]]) idx.push(b + p, b + q2, b + p + 4, b + q2, b + q2 + 4, b + p + 4); } }
    let g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3)); g.setIndex(idx); g = g.toNonIndexed(); g.computeVertexNormals(); const m = add(g, 'hairspring', [8, -8, 1.75], { radius: 3.4 }); m.material.side = THREE.DoubleSide; }
  add(new THREE.CylinderGeometry(.35, .35, 3, 60).rotateX(Math.PI / 2), 'black_polish', [8, -8, 1], { radius: .35 });
  add(plate(box(7, 2.2, .5), .5, 0, .06), 'steel_matt', [-11, -9, 0]); add(plate(box(6, 1.6, .5), .5, 0, .1), 'black_polish', [-4, -13.5, 0]); add(plate(box(4, 1.4, .5), .4, 0, .1), 'steel_ground', [2.5, -15.2, 0]);
  if (globalThis.WITHRUBY !== 0) for (const [x, y, r] of [[6, 7, 1.1], [-5, 8, .8], [-10, 6, .8]]) if (y !== 7) try { add(plate(ring(r * .98, .12), .5, 0, .08), 'ruby', [x, y, .9], { radius: r }); } catch (e) { console.error(e); }
}
const cam = new THREE.PerspectiveCamera(+(q.fov || 32), W / H, .01, 400), v = (s, d) => new THREE.Vector3(...(s ? s.split(',').map(Number) : d));
cam.up.set(0, 0, 1); cam.position.copy(v(q.eye, [-3, -38, 52])); cam.lookAt(v(q.at, [0, 0, 0])); cam.updateMatrixWorld();
cam.near = Math.max(cam.position.distanceTo(v(q.at, [0, 0, 0])) * .02, .0005); cam.updateProjectionMatrix();
studio.update({ camera: cam, renderer, root, deep: +(q.deep || 0) });
const t0 = performance.now(); if (q.map !== '0') studio.look(renderer, root, { width: 40, fineAt: q.fine ? v(q.at).toArray() : null });
renderer.render(scene, cam); renderer.getContext().finish(); const px = new Uint8Array(4); renderer.getContext().readPixels(0, 0, 1, 1, 6408, 5121, px); const t1 = performance.now();
renderer.render(scene, cam); renderer.getContext().readPixels(0, 0, 1, 1, 6408, 5121, px);
console.log(`first ${Math.round(t1 - t0)} ms, then ${Math.round(performance.now() - t1)} ms, programs ${renderer.info.programs.length}, calls ${renderer.info.render.calls}`); document.body.dataset.done = 1;
