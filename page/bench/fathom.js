// The last fathom by itself, from the engine's poses. #ms=-.15&tall=1&level=1&frames=8  (ms from the first touch; pull=1: the unlocking)
import * as THREE from 'three';
import { createFathom } from '../src/fathom.js';
import geometry from '../../build/geometry.json';
import poses from '../../build/poses.json';
import cameras from '../src/cameras.json';
const q = Object.fromEntries(new URLSearchParams(location.hash.slice(1))), num = (k, d) => +(q[k] ?? d), W = innerWidth, H = innerHeight, level = num('level', 1), r = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true }); r.setSize(W, H); document.body.append(r.domElement); r.outputColorSpace = THREE.LinearSRGBColorSpace;
r.debug.onShaderError = (gl, p, v, f) => console.error((gl.getShaderInfoLog(f) || gl.getShaderInfoLog(v) || gl.getProgramInfoLog(p)).slice(0, 1800));
const F = createFathom({ geometry, level }), R = q.pull ? poses.landing.unlocking.rows : poses.landing.rows, ms = num('ms', -.15), row = R.reduce((a, b) => Math.abs(b[0] - ms) < Math.abs(a[0] - ms) ? b : a), c = { ...cameras.stone[H > W ? 'portrait' : 'landscape'] }; for (const k of ['u', 'w', 'h', 'yaw', 'pitch', 'fov']) if (q[k]) c[k] = +q[k];
const st = { phi: row[2], psi: row[3], landing: q.pull ? { gap: Math.max(row[7], 0) / 1e3, since: 1, energy_J: 0 } : { gap: Math.max(row[7], 0) / 1e3, since: row[0] / 1e3, energy_J: .126e-6 } }; F.pose(st); if (q.exp) F.exposure.value = +q.exp;
const y = c.yaw * Math.PI / 180, p = c.pitch * Math.PI / 180, S = geometry.escapement.stones.entry, len = Math.hypot(S.locking_face[1][0] - S.locking_face[0][0], S.locking_face[1][1] - S.locking_face[0][1]), w = (s, h, z) => new THREE.Vector3(F.k[0] + F.t[0] * s + F.n[0] * h, F.k[1] + F.t[1] * s + F.n[1] * h, geometry.layout.escape_plane_z + z), eye = w(c.u * len, c.h, c.w * S.thickness / 2), aim = w(c.u * len - Math.cos(y) * Math.cos(p), c.h + Math.sin(p), c.w * S.thickness / 2 + Math.sin(y) * Math.cos(p));
const f = c.fov * Math.PI / 180, cam = new THREE.PerspectiveCamera(W > H ? 2 * Math.atan(Math.tan(f / 2) * H / W) * 180 / Math.PI : c.fov, W / H, .002, 60); cam.up.set(F.n[0], F.n[1], 0); cam.position.copy(eye); cam.lookAt(aim); cam.updateMatrixWorld();
const gl = r.getContext(), px = new Uint8Array(4), T = []; for (let i = 0; i < num('frames', 8); i++) { const t = performance.now(); F.render(r, cam, st); gl.readPixels(0, 0, 1, 1, 6408, 5121, px); T.push(Math.round(performance.now() - t)); }
console.log('gap um', (st.landing.gap * 1e3).toFixed(1), 'toe', F.toe.map(v => (v * 1e3).toFixed(1)).join(), 'ms a frame', T.join(' ')); document.body.dataset.done = 1;
