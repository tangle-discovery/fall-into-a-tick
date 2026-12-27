// The microphone stand that holds the watch on test: a forked jaw either side of the stem, a sprung jaw opposite, two slide
// rods, an enamelled casting and the bench under it. It is why the watch can be turned: these stands turn it through the six
// positions while the machine listens. The crown leans on the pickup plate, which is where the tick goes into the wire.
// Shape and sizes are ASSUMED, after the usual timing stand. The enamel is after a Vibrograf B200 (Wikimedia Commons,
// "Watch timing machine.jpg", public domain).
//
//   const stand = makeStand({ level }); move.add(stand);      // movement frame, mm. About 5000 triangles, 13 meshes, all still.
import * as THREE from 'three';
import { makeMaterial, register, VERT, assemble } from './materials.js';
import { SHARED } from './studio.js';

const HEAD = /* glsl */`
precision highp float; precision highp int; precision highp sampler2D; uniform vec3 cameraPosition; in vec3 vP, vN, vW; flat in mat3 vM; layout(location = 0) out vec4 outColor;
/*STUDIO*/
/*NOISE*/
/*SHADE*/
/*LOOK*/
uniform vec3 uCol; uniform vec4 uKind;      // coat roughness, wrinkle size mm, wear, out of focus 0..1
void done(vec3 c, float z) { if (uPass == 1) { outColor = vec4(min(c, vec3(4.)), z); return; } if (uOut == 1) c = watchSRGB(watchTone(c * uExposure)); outColor = vec4(c, 1.); }
`;
// Baked enamel over cast iron: a wrinkled skin under gloss, worn through where hands and jaws have rubbed the corners.
const ENAMEL = HEAD + /* glsl */`
void main() {
  vec3 N = normalize(vN), V = normalize(cameraPosition - vW), v = V * vM; vec3 P = (uToMove * vec4(vW, 1.)).xyz; float up = max(max(abs(N.x), abs(N.y)), abs(N.z));
  vec2 q = abs(N.z) > .6 ? vP.xy : vec2(vP.x + vP.y, vP.z); float soft = uKind.w, k = 1. / uKind.y;
  vec2 g = vn2(q * k) * .11 + vn2(q * k * 2.3 + 5.) * .06; g *= 1. - .75 * soft; vec3 t = normalize(cross(N, vec3(.3, .9, .2))), b = cross(N, t), n = normalize(vM * normalize(N + t * g.x + b * g.y));
  if (dot(n, V) < .03) n = normalize(n + V * (.04 - dot(n, V))); float a = mix(uKind.x, .32, soft * .7);
  float w = smoothstep(.985, .80, up) * smoothstep(-.35, .35, vn(q * .40) * .8 + vn(q * 1.3) * .2 + uKind.z); w = max(w, smoothstep(.62, .75, vn(q * .9 + 3.) * .6 + vn(q * 3.7) * .4) * uKind.z);
  float open = seated(P, mat3(uToMove) * n), nv = max(dot(n, V), .04); vec3 r = reflect(-V, n), x = normalize(cross(r, vec3(.12, .9, .4))), y = cross(r, x), L = roomSpec(uRoom * vW, uRoom * r, uRoom * x * a * 2., uRoom * y * a * 2.) * open;
  vec4 M = neighbour(P, mat3(uToMove) * r, a); L = L * (1. - M.a) + M.rgb * .7; vec2 e = envBRDF(a, nv); vec3 E = roomDiffuse(uRoom * n) * open;
  vec3 paint = uCol * E * (.92 + .08 * vn(q * .12)) + L * (.045 * e.x + e.y), iron = L * (vec3(.42, .40, .38) * e.x + e.y) * .8 + vec3(.05, .035, .025) * E;
  done(mix(paint, iron, w * (1. - .5 * soft)), P.z); }`;
// The bench: dark oiled wood far out of focus, one pool of lamplight, the shadow of the stand.
const BENCH = HEAD + /* glsl */`
void main() {
  if (uPass == 1) discard; vec3 V = normalize(cameraPosition - vW); vec2 q = vP.xy; float g = vn(vec2(q.x * .012 + vn(q * .01) * .4, q.y * .11)) * .6 + vn(vec2(q.x * .03, q.y * .31 + 4.)) * .3;
  vec2 c = (q - vec2(-26., 44.)) / vec2(98., 74.); float pool = exp(-dot(c, c) * 1.25); float sh = 1. - .86 * exp(-pow(length((q - vec2(10., -12.)) / vec2(66., 40.)), 4.));
  vec3 w = vec3(.115, .062, .034) * (.75 + .5 * g); vec3 col = w * (pool * 1.9 * sh * vec3(1.05, .95, .80) + vec3(.010, .012, .018)); float f = pow(1. - max(V.z, 0.), 4.);
  vec3 r = reflect(-V, vec3(0, 0, 1)); col += (.02 + .3 * f) * roomSpec(uRoom * vW, uRoom * r, vec3(.55, 0, 0), vec3(0, .55, 0)) * sh * .5; done(col, -60.); }`;
const special = (frag, col, kind) => o => { const m = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VERT, fragmentShader: assemble(frag), defines: { LEVEL: Math.min(o.level, 1) }, name: o.part });
  m.uniforms = { ...SHARED, uMM: { value: 1 }, uOffset: { value: new THREE.Vector3() }, uCol: { value: new THREE.Vector3(...col) }, uKind: { value: new THREE.Vector4(...kind) } }; return m; };
register('enamel', special(ENAMEL, [.012, .030, .082], [.10, .8, .06, .85]));
register('bench', special(BENCH, [0, 0, 0], [0, 1, 0, 1]));

// Plain shapes with names and finishes; render/stand.mjs writes the same ones for Blender.
export function standShapes() {
  const S = [], arc = (s, r, a0, a1, cw) => s.absarc(0, 0, r, a0, a1, cw), slab = (shape, z0, z1, b, n = 9, seg = 1) => { const g = new THREE.ExtrudeGeometry(shape, { depth: z1 - z0 - 2 * b, bevelThickness: b, bevelSize: b, bevelOffset: -b, bevelSegments: seg, curveSegments: n }); g.translate(0, 0, z0 + b); return g; };
  const add = (id, finish, geometry, o = {}) => S.push({ id, finish, geometry, ...o });
  // a jaw as seen from above: bites the band of the plate (radius 18.3) from r0 outwards, between two half widths
  const jaw = (r0, r1, y0, y1) => { const s = new THREE.Shape(), a = Math.asin(y0 / r0), b = Math.asin(y1 / r0), k = 1.2; s.moveTo(r0 * Math.cos(a), y0); arc(s, r0, a, b, false); s.lineTo(r1 - k, y1); s.lineTo(r1, y1 - k); s.lineTo(r1, y0 + k); s.lineTo(r1 - k, y0); s.closePath(); return s; };
  const turn = g => g.rotateZ(Math.PI);
  // sprung jaw, away from the crown: a lip under the plate, a lip that stops short of its top
  add('jaw_low', 'jaw', turn(slab(jaw(17.2, 27, -6.4, 6.4), -4.4, -2.25, .22))); add('jaw_back', 'jaw', turn(slab(jaw(18.75, 27, -6.4, 6.4), -2.25, -.55, .18)));
  add('jaw_cap', 'jaw', turn(slab(jaw(18.32, 25.2, -4.9, 4.9), -.55, .62, .28)));
  // forked jaw: the stem and crown stand between its fingers
  for (const k of [-1, 1]) { const f = (a, r1, y) => k > 0 ? jaw(a, r1, 3.7, y) : jaw(a, r1, -y, -3.7); const n = k > 0 ? 'a' : 'b';
    add('fork_low_' + n, 'jaw', slab(f(17.2, 29, 8.6), -4.4, -2.25, .22)); add('fork_back_' + n, 'jaw', slab(f(18.75, 29, 8.6), -2.25, -.55, .18)); add('fork_cap_' + n, 'jaw', slab(f(18.32, 25.4, 7.4), -.55, .62, .28)); }
  const disc = (r, h, n = 64) => new THREE.CylinderGeometry(r, r, h, n, 1).rotateX(Math.PI / 2);
  // pickup plate against the crown, its axis along the stem
  const lathe = (P, n = 40) => new THREE.LatheGeometry(P.map(p => new THREE.Vector2(...p)), n).rotateX(Math.PI / 2);
  add('pickup', 'black_polish', lathe([[0, 0], [2.75, 0], [3.05, .3], [3.05, 1.5], [2.2, 1.7], [2.2, 6.6], [0, 6.6]]), { at: [22.52, 0, -.5], axisX: true, radius: 3.05 });
  // the screw that drives the sprung jaw: a knurled head
  add('thumbscrew', 'steel_knurled', lathe([[0, 6.4], [4.6, 6.4], [5.3, 5.7], [5.3, .7], [4.6, 0], [1.7, 0], [1.7, -7], [0, -7]], 48), { at: [-34, 0, -2.9], axisX: true, radius: 5.3 });
  for (const y of [-14, 14]) add(y < 0 ? 'rod_a' : 'rod_b', 'steel_turned', disc(1.7, 96, 24), { at: [2, y, -8.4], axisX: true, radius: 1.7 });
  const box = (w, h, r) => { const s = new THREE.Shape(), x = w / 2, y = h / 2; s.moveTo(-x + r, -y); s.lineTo(x - r, -y); s.absarc(x - r, -y + r, r, -Math.PI / 2, 0); s.lineTo(x, y - r); s.absarc(x - r, y - r, r, 0, Math.PI / 2); s.lineTo(-x + r, y); s.absarc(-x + r, y - r, r, Math.PI / 2, Math.PI); s.lineTo(-x, -y + r); s.absarc(-x + r, -y + r, r, Math.PI, 1.5 * Math.PI); return s; };
  const cast = box(104, 58, 13), well = new THREE.Path(); well.absarc(0, 0, 21.5, 0, 2 * Math.PI, true); cast.holes.push(well); add('casting', 'enamel', slab(cast, -34, -12.4, 2.6, 14, 3));
  const floor = new THREE.CircleGeometry(24, 24); add('well', 'enamel', floor, { at: [0, 0, -30] });
  for (const x of [-41, 45]) for (const y of [-14, 14]) { const s = box(9, 7.6, 2); add(`saddle_${x < 0 ? 'l' : 'r'}${y < 0 ? 'a' : 'b'}`, 'enamel', slab(s, -13, -5.6, .9, 4, 2), { at: [x, y, 0] }); }
  const b = new THREE.PlaneGeometry(520, 520, 1, 1); add('bench', 'bench', b, { at: [0, 0, -60] });
  return S;
}
export function makeStand({ level = 1 } = {}) {
  const g = new THREE.Group(); g.name = 'stand';
  for (const p of standShapes()) { const m = new THREE.Mesh(p.geometry, makeMaterial(p.finish, { part: p.id, level: Math.min(level, 1), radius: p.radius || 9 })); if (p.at) m.position.set(...p.at); if (p.axisX) m.rotation.set(0, Math.PI / 2, 0); m.name = 'stand_' + p.id; m.updateMatrix(); m.matrixAutoUpdate = false; g.add(m); }
  return g;
}
