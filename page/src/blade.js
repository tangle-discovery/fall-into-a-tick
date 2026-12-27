// The blade: a thin steel edge that stands beside the watch. Drawn across, it cuts away all that lies beyond it. In the watch it stays where
// it was left and turns with it; drawn out again, it goes back to its place at the side of the picture.
import { BufferAttribute, BufferGeometry, Matrix4, Mesh, Quaternion, ShaderMaterial, Vector3 } from 'three';

const LONG = 31, HIGH = 3.6, THICK = .3, GROUND = 1.1, OUT = 20.5, AWAY = 28, SIDE = 23, FACE = 38 * Math.PI / 180;      // mm, degrees between the plane and your line of sight
const strip = () => {                 // a bar with one ground edge: outline in (n, up), drawn out along its length
  const p = [[0, 0], [THICK, GROUND], [THICK, HIGH], [0, HIGH]], P = [], N = [], put = (a, b, c, n) => { for (const q of [a, b, c]) { P.push(...q); N.push(...n); } };
  for (let i = 0; i < 4; i++) { const a = p[i], b = p[(i + 1) % 4], l = Math.hypot(b[0] - a[0], b[1] - a[1]), n = [(b[1] - a[1]) / l, -(b[0] - a[0]) / l], v = (q, u) => [q[0], q[1], u * LONG], m = [n[0], n[1], 0]; put(v(a, -1), v(b, -1), v(b, 1), m); put(v(a, -1), v(b, 1), v(a, 1), m); }
  for (const u of [-1, 1]) { const v = q => [q[0], q[1], u * LONG]; put(v(p[0]), v(p[1]), v(p[2]), [0, 0, u]); put(v(p[0]), v(p[2]), v(p[3]), [0, 0, u]); }
  const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(new Float32Array(P), 3)); g.setAttribute('normal', new BufferAttribute(new Float32Array(N), 3)); return g;
};
const steel = () => new ShaderMaterial({ side: 2, transparent: true, uniforms: { glint: { value: -9 }, lit: { value: 0 }, fade: { value: 1 } },
  vertexShader: 'varying vec3 p, n, w; void main() { p = position; n = normalize(mat3(modelMatrix) * normal); vec4 q = modelMatrix * vec4(position, 1.); w = q.xyz - cameraPosition; gl_Position = projectionMatrix * viewMatrix * q; }',
  fragmentShader: `varying vec3 p, n, w; uniform float glint, lit, fade; float h(float x) { return fract(sin(x * 91.7) * 43758.5); }
    void main() { vec3 r = reflect(normalize(w), normalize(n)); float ground = smoothstep(${(GROUND + .02).toFixed(2)}, ${(GROUND - .02).toFixed(2)}, p.y), a = p.z * 9., g = mix(h(floor(a)), h(floor(a) + 1.), smoothstep(0., 1., fract(a))), u = p.y / ${HIGH.toFixed(1)};
      // the body mirrors the dark room with one soft window in it, the ground bevel the lamp; the edge itself is a hair of light
      float body = .05 + .16 * exp(-pow((u - .62) * 5., 2.)) + .10 * smoothstep(.3, .9, r.z), bevel = .50 + .28 * smoothstep(0., ${GROUND.toFixed(1)}, p.y) + .10 * (g - .5); float c = mix(body, bevel, ground);
      c += .8 * exp(-p.y * p.y * 900.) + .35 * smoothstep(${(HIGH - .06).toFixed(2)}, ${HIGH.toFixed(2)}, p.y) + .9 * exp(-pow((p.z - glint) * .5, 2.)) * (.25 + ground) + lit * .10;
      gl_FragColor = vec4(pow(vec3(c, c * .985, c * .955), vec3(.75)), fade); }` });

export function createBlade({ view }) {
  const mesh = new Mesh(strip(), steel()), B = { mesh, s: null, held: false, cut: null, at: OUT, n: new Vector3(), up: new Vector3() }, inv = new Matrix4(), qi = new Quaternion(), r = new Vector3(), e = new Vector3(), v = new Vector3(), w = new Vector3(), u = new Vector3(), m = new Matrix4(), long = new Vector3(), top = up => Math.abs(up.z) * 2.6 + Math.hypot(up.x, up.y) * 19.5 + .5;
  mesh.matrixAutoUpdate = false; mesh.renderOrder = 5; let slide = AWAY, rest = SIDE, key = '', grab = 0, back = 1, idle = 0;
  // the plane as it stands at the side: upright in the room, turned a little to you, so that you see what it opens
  const side = () => { const a = view.path[0], x = a.eye.x - a.target.x, y = a.eye.y - a.target.y, l = Math.hypot(x, y), ex = x / l, ey = y / l; return r.set(-ey, ex, 0).multiplyScalar(Math.cos(FACE)).add(e.set(ex, ey, 0).multiplyScalar(Math.sin(FACE))).clone(); };
  const hit = (x, y, n, up, h) => { const q = view.ray(x, y); inv.copy(view.group).invert(); q.applyMatrix4(inv); const k = (h - q.origin.dot(up)) / q.direction.dot(up); return q.direction.multiplyScalar(k).add(q.origin).dot(n); };
  const settle = () => { if (B.s !== null) return; qi.copy(view.turned).invert(); B.n.copy(side()).applyQuaternion(qi); B.up.set(0, 0, 1).applyQuaternion(qi); };
  const put = (s, slide) => { long.crossVectors(B.up, B.n); m.makeBasis(B.n, B.up, w.copy(long).negate()); v.copy(B.n).multiplyScalar(s).addScaledVector(B.up, top(B.up)).addScaledVector(long, slide); m.setPosition(v); mesh.matrix.multiplyMatrices(view.group, m); mesh.matrixWorldNeedsUpdate = true; };
  // is the finger on the steel?
  B.near = (x, y) => { if (!mesh.visible) return false; let best = 1e9; for (let i = -6; i <= 6; i++) for (const h of [0, HIGH]) { const q = v.set(0, h, i / 6 * LONG).applyMatrix4(mesh.matrix).project(view.camera); best = Math.min(best, Math.hypot((q.x + 1) / 2 * view.W - x, (1 - q.y) / 2 * view.H - y)); } return best < 34; };
  B.handle = () => { const q = v.set(0, 2, 11).applyMatrix4(mesh.matrix).project(view.camera); return [(q.x + 1) / 2 * view.W, (1 - q.y) / 2 * view.H]; };
  B.take = (x, y) => { settle(); if (B.s === null) B.s = rest; B.held = true; grab = B.s - hit(x, y, B.n, B.up, top(B.up)); };
  B.move = (x, y) => { B.s = Math.max(-19, Math.min(rest, hit(x, y, B.n, B.up, top(B.up)) + grab)); };
  B.drop = () => { B.held = false; if (B.s !== null && B.s > OUT - 4) back = 0; };
  B.step = (dt, M) => {
    const far = view.L > 60; if (B.s === null) settle();
    if (back < 1 && B.s !== null) { back = Math.min(1, back + dt * 1.6); B.s += (rest - B.s) * Math.min(1, dt * 7); if (rest - B.s < .15 || back >= 1) { B.s = null; back = 1; settle(); } }
    const s = B.s ?? rest; slide += ((B.s === null ? AWAY : 0) - slide) * Math.min(1, dt * 7); put(s, slide); mesh.visible = far || (B.s !== null && view.L > 30); mesh.material.uniforms.fade.value = Math.min(1, Math.max(0, (view.L - (B.s === null ? 70 : 32)) / 25)); mesh.material.uniforms.lit.value = B.held ? 1 : 0;
    idle += dt; const g = idle % 9; mesh.material.uniforms.glint.value = B.s === null && g < 1.6 ? -LONG + g / 1.6 * 2 * LONG : -99;
    const on = B.s !== null && B.s < OUT, k = on ? [s, ...B.n.toArray()].map(q => q.toFixed(3)).join() : ''; if (k !== key) { key = k; M.blade(on ? { point: u.copy(B.n).multiplyScalar(s).clone(), normal: B.n.clone() } : null); } return on;
  };
  return B;
}
