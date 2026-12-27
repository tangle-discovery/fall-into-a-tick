// The light for a watch: a dark bench at night, one lamp with a black card in front of it, a cold window far off,
// three hard points for sparkle. There is no texture file. Every light is a shape in direction space, and its
// reflection is blurred in closed form by the slope lobe of the metal it falls on, so a reflection is as sharp at
// 40 micrometres as at 40 millimetres.
//
// The closed form: the 1D marginal of the GGX slope distribution is (1/2a)(1+x^2/a^2)^(-3/2), and its integral is
// x/sqrt(a^2+x^2). So the share of the lobe that lands between the two edges of a softbox is one line of code.
//
// Use:
//   const studio = makeStudio({ level });          // level 0 phone or software, 1 normal, 2 large screen
//   studio.install(renderer);                      // tone curve; call once
//   studio.look(renderer, root);                   // once after loading, then every frame or every few frames:
//                                                  // renders the height and glow map that seats parts in each other
//   studio.update({ camera, renderer, deep, roof }) // every frame
// `root` is the movement group (movement frame, mm). Lights live in the room; the watch turns under them.
import * as THREE from 'three';

export function kelvin(T) {   // black body colour, linear sRGB, luminance 1. Planck times the CIE 1931 fit of Wyman 2013.
  let X = 0, Y = 0, Z = 0;
  for (let l = 390; l <= 720; l += 10) {
    const m = l * 1e-9, B = 1 / (m ** 5 * (Math.exp(0.014387769 / (m * T)) - 1)), c = cmf(l);
    X += B * c[0]; Y += B * c[1]; Z += B * c[2];
  }
  const c = xyz2rgb(X / Y, 1, Z / Y).map(v => Math.max(v, 0));
  if (T === WHITE) return c;
  const w = kelvin(WHITE), y = 0.2126 * c[0] / w[0] + 0.7152 * c[1] / w[1] + 0.0722 * c[2] / w[2];
  return c.map((v, i) => v / w[i] / y);
}
const WHITE = 4250;   // K, what the eye at the bench has settled on: the lamp looks a little warm, the window clearly blue
export function cmf(l) {
  const g = (m, a, b) => { const t = (l - m) * (l < m ? a : b); return Math.exp(-0.5 * t * t); };
  return [0.362 * g(442.0, 0.0624, 0.0374) + 1.056 * g(599.8, 0.0264, 0.0323) - 0.065 * g(501.1, 0.0490, 0.0382),
    0.821 * g(568.8, 0.0213, 0.0247) + 0.286 * g(530.9, 0.0613, 0.0322),
    1.217 * g(437.0, 0.0845, 0.0278) + 0.681 * g(459.0, 0.0385, 0.0725)];
}
export const xyz2rgb = (X, Y, Z) => [3.2406 * X - 1.5372 * Y - 0.4986 * Z, -0.9689 * X + 1.8758 * Y + 0.0415 * Z,
  0.0557 * X - 0.2040 * Y + 1.0570 * Z];

// dir: towards the light in the room (+z up, away from the bench). half: half width and height, as tangents of angles.
// flag: a black card across the box [offset, half width], along the box's x. grad: how much darker the low edge is.
export const LIGHTS = {
  reach: 85,           // mm from the watch to the lamps
  boxes: [
    { name: 'lamp', dir: [-0.20, 0.47, 0.86], up: [0, 1, 0.2], half: [0.62, 0.25], K: 3950, power: 3.0, soft: 0.05, flag: [0.30, 0.085], grad: 0.55 },
    { name: 'window', dir: [-0.90, -0.38, 0.36], up: [0, 0, 1], half: [0.24, 0.36], K: 12000, power: 1.0, soft: 0.04, flag: [0.0, 0.014], grad: 0.2 },
    { name: 'strip', dir: [0.80, -0.12, 0.58], up: [0.1, 1, 0], half: [0.95, 0.05], K: 5000, power: 3.0, soft: 0.02, flag: [9, 0.01], grad: 0.0 },
    { name: 'wall', dir: [0.12, 0.985, 0.13], up: [0, 0, 1], half: [1.30, 0.13], K: 3600, power: 1.5, soft: 0.06, flag: [-0.35, 0.12], grad: 0.3 },
    // A small lamp in the well of the stand, under the watch. It reaches the ruby through the plate's own opening below the entry stone. Seen by someone lying on the
    // locking face its upper edge stands 6 degrees over the horizon: the blade of light under the falling tooth. The rest is below the horizon and lights the stone from inside.
    { name: 'well', dir: [-0.4080, 0.0776, -0.9097], up: [0.3386, 0.9409, 0], half: [0.294, 0.055], K: 4300, power: 2.20, soft: 0.008, flag: [9, 0.01], grad: 0.00 },
    { name: 'glow', dir: [-0.4237, 0.0788, -0.9024], up: [0.3386, 0.9409, 0], half: [0.276, 0.222], K: 2700, power: 0.55, soft: 0.200, flag: [9, 0.01], grad: 0.00 },   // the lit wall of the well over it, dim and warm, brightest at the horizon: the tooth stands dark before it
    { name: 'coal', dir: [-0.3629, -0.4358, -0.8237], up: [0.3386, 0.9409, 0], half: [0.494, 0.191], K: 3400, power: 2.60, soft: 0.050, flag: [9, 0.01], grad: 0.00 },   // the same lamp seen from below the horizon only: nobody on the ruby sees it, it fills the stone with light
  ],
  points: [
    { dir: [0.16, 0.34, 0.92], K: 4600, power: 0.0100, size: 0.012 },
    { dir: [-0.62, 0.35, 0.70], K: 3500, power: 0.0070, size: 0.010 },
    { dir: [0.45, -0.35, 0.82], K: 6500, power: 0.0050, size: 0.008 },
  ],
  sky: [0.020, 0.022, 0.028],
  bench: [0.013, 0.0105, 0.0075],
};

const v3 = a => new THREE.Vector3(...a);
const f = x => { const s = (+x).toFixed(5); return s; };
const g3 = a => `vec3(${a.map(f).join(',')})`;

function frame(b) {
  const Z = v3(b.dir).normalize(), X = v3(b.up).cross(Z).normalize(), Y = Z.clone().cross(X);
  return { X: X.toArray(), Y: Y.toArray(), Z: Z.toArray() };
}
export function describeLights() {   // plain numbers for the Blender scripts, so the poster and the page share one studio
  return { boxes: LIGHTS.boxes.map(b => ({ ...b, ...frame(b), rgb: kelvin(b.K).map(c => c * b.power) })),
    points: LIGHTS.points.map(p => ({ ...p, Z: v3(p.dir).normalize().toArray(), rgb: kelvin(p.K).map(c => c * p.power) })),
    sky: LIGHTS.sky, bench: LIGHTS.bench };
}

function lightsGLSL() {
  let s = '', d = '';
  for (const b of LIGHTS.boxes) {
    const F = frame(b), c = kelvin(b.K).map(x => x * b.power), area = 4 * b.half[0] * b.half[1];
    s += `L+=${g3(c)}*boxLight(r,dT,dB,${g3(F.X)},${g3(F.Y)},${g3(F.Z)},vec2(${f(b.half[0])},${f(b.half[1])}),${f(b.soft)},vec2(${f(b.flag[0])},${f(b.flag[1])}),${f(b.grad)});\n`;
    d += `E+=${g3(c.map(x => x * area / Math.PI))}*wrapped(dot(n,${g3(F.Z)}));\n`;
  }
  for (const p of LIGHTS.points) {
    const Z = v3(p.dir).normalize().toArray(), c = kelvin(p.K).map(x => x * p.power);
    s += `L+=${g3(c)}*pointLight(r,dT,dB,${g3(Z)},${f(p.size)});\n`;
    d += `E+=${g3(c.map(x => x / Math.PI))}*max(dot(n,${g3(Z)}),0.);\n`;
  }
  return { s, d };
}

export const SHARED = {          // one set of uniform objects, referenced by every material
  uLanding: { value: new THREE.Vector4(0, 1, 1, 0) },   // the tooth over the entry stone: microjoule of its last landing, s since (or until, negative), gap mm, 1 while it lies there
  uToe: { value: new THREE.Vector4(0, 0, 0, 0) }, uToothN: { value: new THREE.Vector4(1, 0, 0, 1) },    // that tooth: toe in the wheel's middle plane, half thickness; outward normals of its flat plane and of its front (movement frame, mm)
  uGround: { value: new THREE.Vector4(0, 0, 0, 0) }, uGroundN: { value: new THREE.Vector4(0, 1, 1, 0) },  // the locking face it lands on: middle of the corner, 1 when known; its normal, and the way up the stone. Set by the stone itself
  uPix: { value: 0.001 },        // angle of one pixel, rad
  uRoom: { value: new THREE.Matrix3() },       // world to room (identity unless the page turns the room)
  uToMove: { value: new THREE.Matrix4() },     // world to movement frame
  uMap: { value: null }, uMapOn: { value: 0 },
  uMapBox: { value: new THREE.Vector4(0, 0, 1 / 40, 1) },  // centre x, y, 1/width, side (+1 seen from the bridges)
  uMapFine: { value: null }, uMapFineOn: { value: 0 }, uMapFineBox: { value: new THREE.Vector4(0, 0, 1, 1) },
  uPass: { value: 0 },           // 1 while the height map is being drawn
  uOut: { value: 1 },            // 1 tone curve and sRGB here (straight to the screen), 0 linear (a post pass finishes)
  uExposure: { value: 1 },
  uDeep: { value: 0 },           // 0 on the bench, 1 at the bottom of the fall
  uRoofC: { value: new THREE.Vector3(0, 0, 2) },      // centre of the balance, room frame, mm
  uRoofR: { value: new THREE.Vector4(5.3, 6.1, 0.65, 3.4) }, // rim inner, rim outer, first coil, last coil, mm
  uRoofS: { value: new THREE.Vector4(0, 3, 13.5, 0.0) },     // balance angle, arms, turns of the spring, spring angle
  uWet: { value: new THREE.Vector4(0, 0, 0, 0) }, uWetN: { value: new THREE.Vector3(0, 1, 0) },     // where oil climbs the steel: contact line (world, mm), how high (mm); normal of the stone
  uTime: { value: 0 },
};

const { s: SPEC, d: DIFF } = lightsGLSL();
export const STUDIO_GLSL = /* glsl */`
uniform float uPix, uDeep, uTime, uExposure; uniform int uOut; uniform mat3 uRoom; uniform mat4 uToMove;
uniform sampler2D uMap, uMapFine; uniform float uMapOn, uMapFineOn; uniform vec4 uMapBox, uMapFineBox;
uniform vec3 uRoofC; uniform vec4 uRoofR, uRoofS; uniform int uPass;
uniform vec4 uToe, uToothN, uGround, uGroundN, uLanding;
#ifndef LEVEL
#define LEVEL 1
#endif
float half1(float x, float a2) { return x * inversesqrt(a2 + x * x); }
float slab(float p, float a, float a2) { return .5 * (half1(a - p, a2) + half1(a + p, a2)); }
float wrapped(float x) { return max((x + .35) / 1.35, 0.) * max((x + .35) / 1.35, 0.); }

// r: mirror direction. dT, dB: how far r moves for one roughness width of the normal along and across the grain.
float boxLight(vec3 r, vec3 dT, vec3 dB, vec3 X, vec3 Y, vec3 Z, vec2 a, float soft, vec2 flag, float grad) {
  float dz = dot(r, Z), k = 1. / max(dz, .08);
  vec2 p = vec2(dot(r, X), dot(r, Y)) * k;
  vec2 jT = (vec2(dot(dT, X), dot(dT, Y)) - p * dot(dT, Z)) * k, jB = (vec2(dot(dB, X), dot(dB, Y)) - p * dot(dB, Z)) * k;
  float front = smoothstep(-.12, .12, dz + .5 * (abs(dot(dT, Z)) + abs(dot(dB, Z))));
  if (front <= 0.) return 0.;
  bool m = dot(jT, jT) > dot(jB, jB); vec2 J = m ? jT : jB, j = m ? jB : jT;
  float s = 0.;
#if LEVEL == 0
  vec2 v = J * J + j * j + soft * soft;
  s = slab(p.x, a.x, v.x) * slab(p.y, a.y, v.y) * (1. - .96 * slab(p.x - flag.x, flag.y, v.x)) * (1. - grad * (.5 - .5 * half1(p.y, v.y + .05)));
#else
  vec2 v = J * J * .12 + j * j + soft * soft;          // five equal shares of the long axis of the lobe
  for (int i = 0; i < 5; i++) {
    float o = i == 0 ? -1.333 : i == 1 ? -.436 : i == 2 ? 0. : i == 3 ? .436 : 1.333;
    vec2 q = p + J * o;
    s += .2 * slab(q.x, a.x, v.x) * slab(q.y, a.y, v.y) * (1. - .96 * slab(q.x - flag.x, flag.y, v.x)) * (1. - grad * (.5 - .5 * half1(q.y, v.y + .05)));
  }
#endif
  return s * front;
}
float pointLight(vec3 r, vec3 dT, vec3 dB, vec3 Z, float size) {     // GGX in slope space, seen through the mirror map
  float dz = dot(r, Z); if (dz < .15) return 0.;
  vec3 X = normalize(abs(Z.x) > .7 ? vec3(-Z.y, Z.x, 0.) : vec3(0., Z.z, -Z.y)), Y = cross(Z, X);
  vec2 p = vec2(dot(r, X), dot(r, Y)) / dz;
  vec2 jT = vec2(dot(dT, X), dot(dT, Y)) / dz, jB = vec2(dot(dB, X), dot(dB, Y)) / dz;
  // covariance of the lobe plus the size of the lamp
  float xx = jT.x * jT.x + jB.x * jB.x + size * size, yy = jT.y * jT.y + jB.y * jB.y + size * size, xy = jT.x * jT.y + jB.x * jB.y;
  float det = max(xx * yy - xy * xy, 1e-12), q = (p.x * p.x * yy - 2. * p.x * p.y * xy + p.y * p.y * xx) / det;
  return min(1. / (3.14159 * sqrt(det) * (1. + q) * (1. + q)), 900.);
}
vec3 roomSpec(vec3 wp, vec3 r, vec3 dT, vec3 dB) {      // everything the metal sees, room frame
  r += wp / ${f(LIGHTS.reach)};                                       // the lamp is a hand's breadth away, so its picture slides across the watch
  float sp = length(dT) + length(dB), up = .5 + .5 * half1(r.z + .06, .01 + .25 * sp * sp);
  vec3 L = mix(${g3(LIGHTS.bench)}, ${g3(LIGHTS.sky)} * (.35 + .65 * up), up);
  ${SPEC}
  return L;
}
vec3 roomDiffuse(vec3 n) {
  vec3 E = mix(${g3(LIGHTS.bench)}, ${g3(LIGHTS.sky)}, .5 + .5 * n.z);
  ${DIFF}
  return E;
}

// The roof at the bottom of the fall: the balance turning overhead against the lamp. Rays are met with its plane, so
// the picture slides over oil and ruby as it would. Returns how much light comes through at p (mm from the staff).
float ringGap(float x, float a, float b, float w) { return smoothstep(a - w, a + w, x) * (1. - smoothstep(b - w, b + w, x)); }
float roofOpen(vec2 p, float w) {
  float R = length(p), t = atan(p.y, p.x), o = 1.;
  o *= 1. - ringGap(R, uRoofR.x, uRoofR.y, w);                                       // the rim
  float A = uRoofS.y, a = (fract((t - uRoofS.x) * A / 6.2831853 + .5) - .5) * 6.2831853 / A * R;
  o *= 1. - ringGap(abs(a), -1., .42 - .02 * R, w) * step(R, uRoofR.x);              // the arms
  o *= smoothstep(.75 - w, .75 + w, R);                                              // roller and staff
  float pitch = (uRoofR.w - uRoofR.z) / uRoofS.z, c = (R - uRoofR.z) / pitch - (t + uRoofS.w) / 6.2831853;
  float d = abs(fract(c) - .5) * pitch, inside = ringGap(R, uRoofR.z, uRoofR.w, w);
  float line = 1. - smoothstep(.017, .017 + w, .5 * pitch - d);
  o *= 1. - inside * mix(line, .035 / pitch, smoothstep(.1, .5, w / pitch));          // the coils, edge on
  return o;
}
// The movement as a height field: rgb = light leaving the part, a = height (mm). Mips are wide averages, so one read
// is a cone. Good because a watch lies flat: seen from the bridges almost nothing hangs over an empty place.
bool inFine(vec2 p) { vec2 u = (p - uMapFineBox.xy) * uMapFineBox.z; return uMapFineOn > .5 && max(abs(u.x), abs(u.y)) < .48; }
vec4 fmap(vec2 p, float r) { return textureLod(uMapFine, (p - uMapFineBox.xy) * uMapFineBox.z * vec2(uMapFineBox.w, 1.) + .5, log2(max(r * uMapFineBox.z * max(float(textureSize(uMapFine, 0).x), 1024.), 1.))); }
vec4 cmap(vec2 p, float r) { return textureLod(uMap, (p - uMapBox.xy) * uMapBox.z * vec2(uMapBox.w, 1.) + .5, log2(max(r * uMapBox.z * max(float(textureSize(uMap, 0).x), 1024.), 1.))); }
vec4 hmap(vec2 p, float r) { return inFine(p) ? fmap(p, r) : cmap(p, r); }
// The map knows only upper faces. A place with something well above it is under a bridge or the balance, and there the wide
// map would answer with the bright top of the wrong part: it sees the dim floor instead, and the red of the stone near it.
float under(vec3 P) { return smoothstep(.12, .40, uMapBox.w * (cmap(P.xy, .14).a - P.z)); }
// A wall stands exactly on the border between two heights of the map. Read there, it finds its own top at one square and the floor at the next, and grows
// black teeth. So everything asks the map from a few squares in front of the wall.
vec3 clearOf(vec3 P, vec3 n) { float e = inFine(P.xy) ? 1. / (uMapFineBox.z * float(textureSize(uMapFine, 0).x)) : 1. / (uMapBox.z * float(textureSize(uMap, 0).x)), side = length(n.xy); return P + vec3(n.xy / max(side, .2) * smoothstep(.1, .5, side) * 3. * e, 0.); }
const float FLOOR = -.60;
vec3 dimFloor(vec2 p) { vec2 d = p - uMapFineBox.xy; return vec3(.026, .021, .015) + (uMapFineOn > .5 && uMapFineBox.z > .3 ? vec3(.16, .010, .020) * exp(-dot(d, d) * 2.2) : vec3(0.)); }
// Under the balance the lamps are the same lamps. They are seen only where nothing is in the way: the rim, the arms and the
// spring are met in their own plane, and the undersides of the bridges stop every ray that would come out where the height
// map says a bridge stands.
vec3 roofAbove(vec3 wp, vec3 r, vec3 dT, vec3 dB, float a) {
  float t = max(uRoofC.z - wp.z, .02) / r.z, w = .010 + .45 * a * t + t * uPix; vec2 q = wp.xy + r.xy * t; float o = roofOpen(q - uRoofC.xy, w);
  vec2 q0 = wp.xy + r.xy * max(-wp.z, .02) / r.z; float up = 0.;
  if (uMapOn > .5 && uPass == 0 && max(abs(q0.x), abs(q0.y)) < 20.) up = smoothstep(.45, 1.1, textureLod(uMap, (q0 - uMapBox.xy) * uMapBox.z * vec2(uMapBox.w, 1.) + .5, log2(max((.03 + .45 * a * abs(wp.z / r.z)) * uMapBox.z * max(float(textureSize(uMap, 0).x), 1024.), 1.))).a);
  vec3 L = roomSpec(wp, r, dT, dB) * o * (1. - up);
  float R = length(q - uRoofC.xy), lit = .5 + .5 * sin(atan(q.y - uRoofC.y, q.x - uRoofC.x) * 3. + 1.);
  L += (1. - o) * vec3(.94, .62, .30) * (.022 + .06 * lit * lit) + o * up * vec3(.050, .036, .022) * (.4 + .6 * lit);          // gilt overhead; brass and nickel beyond it, in the dark
  return L; }
// Under the feet is the main plate with ETA's two round openings, one below each pallet stone, where a watchmaker looks in at the lock.
// The lamp in the well of the stand is seen through them; the wall of the opening is lit, the floor beside it is not.
const vec3 HOLE_A = vec3(-7.619, -4.900, .8997), HOLE_B = vec3(-9.669, -7.300, .6996); const float PLATE_TOP = -1.35, PLATE_LOW = -2.15;
float inHole(vec2 p, vec3 H, float w) { return 1. - smoothstep(H.z - w, H.z + w, length(p - H.xy)); }
vec3 roofBelow(vec3 wp, vec3 r, vec3 dT, vec3 dB, float a) {
  float rz = max(-r.z, .03), t1 = max(wp.z - PLATE_TOP, 0.) / rz, t2 = max(wp.z - PLATE_LOW, 0.) / rz, w1 = .006 + .40 * a * t1, w2 = .006 + .40 * a * t2; vec2 q1 = wp.xy + r.xy * t1, q2 = wp.xy + r.xy * t2;
  float a1 = inHole(q1, HOLE_A, w1), b1 = inHole(q1, HOLE_B, w1), o = max(a1 * inHole(q2, HOLE_A, w2), b1 * inHole(q2, HOLE_B, w2)), wall = max(max(a1, b1) - o, 0.);
  vec3 L = roomSpec(wp, r, dT, dB) * o + wall * vec3(.40, .28, .15) * (.35 + .65 * smoothstep(PLATE_LOW, PLATE_TOP, wp.z + r.z * (t1 + t2) * .5));
  return L + (1. - max(a1, b1)) * vec3(.016, .012, .008) * (1. + 5. * exp(-abs(length(q1 - HOLE_A.xy) - HOLE_A.z) * 5.)); }
// The light guide of the picture: a glowing strip over the wheel (staging, assumed). Only the flat of the escape wheel is low enough to see it.
vec3 guide(vec3 wp, vec3 r, vec3 dT, vec3 dB) {
  const vec3 G = vec3(-8.713, -1.032, -.658), X = vec3(-.9384, .3377, -.0735), Z = vec3(.3386, .9409, 0.); vec3 Y = cross(Z, X), D = G - wp; float d = dot(D, Z); if (d < .1) return vec3(0.);
  vec3 s = D / d - Z; vec3 q = r - s * dot(r, Z); return vec3(5.4, 4.3, 3.1) * boxLight(q, dT, dB, X, Y, Z, vec2(.95, .16) / d, .03, vec2(9., .01), 0.) * (1. - smoothstep(-.80, -.70, wp.z)); }
vec3 roofSpec(vec3 wp, vec3 r, vec3 dT, vec3 dB) {
  float a = length(dT) + length(dB), up = smoothstep(-.04 - .3 * a, .04 + .3 * a, r.z); vec3 L = vec3(0.);
  if (up > 0.) L += up * roofAbove(wp, normalize(vec3(r.xy, max(r.z, .02))), dT, dB, a); if (up < 1.) L += (1. - up) * roofBelow(wp, r, dT, dB, a);
  L += guide(wp, r, dT, dB);
  // the ruby below: what looks down at it sees red
  float gd = dot(r.xy, uGroundN.xy); if (uGround.w > .5 && gd < 0.) { vec3 o = wp - uGround.xyz; float h = dot(o.xy, uGroundN.xy); if (h > .0002) { float t = -h / gd; vec3 x = o + r * t; float s = dot(x.xy, uGroundN.zw), w = .003 + .45 * a * t;
    float on = smoothstep(-w, w, s) * (1. - smoothstep(.55 - w, .55 + w, s)) * (1. - smoothstep(.17 - w, .17 + w, abs(x.z))) * exp(-t * .8); L = mix(L, vec3(.20, .012, .020) * (1. + .8 * smoothstep(.17, -.17, x.z)), on); } }
  return L; }
// The falling tooth, met exactly: a wedge behind its flat plane and its front. Returns the distance, or -1; n is the face it meets.
float toothHit(vec3 P, vec3 r, out vec3 n) {
  n = vec3(0.); if (uToe.w <= 0.) return -1.; vec3 o = P - uToe.xyz, a = vec3(uToothN.xy, 0.), b = vec3(uToothN.zw, 0.); float best = 1e3, da = dot(a, r), db = dot(b, r), t;
  vec2 f = vec2(-a.y, a.x); if (dot(f, b.xy) > 0.) f = -f;                                     // along the flat plane, from the toe to the heel
  if (da < 0.) { t = -dot(a, o) / da; vec3 x = o + r * t; float u = dot(x.xy, f); if (t > 0. && abs(x.z) < uToe.w && u > 0. && u < .274) { best = t; n = a; } }
  if (db < 0.) { t = -dot(b, o) / db; vec3 x = o + r * t; if (t > 0. && t < best && abs(x.z) < uToe.w && dot(a, x) < 0. && dot(a, x) > -.40) { best = t; n = b; } }
  if (abs(r.z) > 1e-4) { float z = r.z < 0. ? 1. : -1.; t = (z * uToe.w - o.z) / r.z; vec3 x = o + r * t; float dep = -dot(a, x); if (t > 0. && t < best && dep > 0. && dep < .42 && dot(b, x) < 0. && dot(x.xy, f) < max(.274 - .9 * dep, .13)) { best = t; n = vec3(0., 0., z); } }
  return best < 1e2 ? best : -1.; }
vec3 toothLook(vec3 P, vec3 r, vec3 n) { vec3 m = reflect(r, n), x = normalize(abs(m.z) < .9 ? cross(m, vec3(0, 0, 1)) : cross(m, vec3(1, 0, 0))), y = cross(m, x); return vec3(.56, .565, .575) * roofSpec(P, m, x * .3, y * .3); }

// share of the sky open at P, normal n (movement frame, mm)
// The spring is left out of the map of heights: its wire is thinner than a square of the map and would fall on the plate as dots. Its lamps
// are wide and it hangs a millimetre up, so its coils melt into one even shade.
float coils(vec3 P) { return P.z < .25 ? 1. - .36 * ringGap(length(P.xy - uRoofC.xy), uRoofR.z, uRoofR.w, .42) : 1.; }
float seated0(vec3 P, vec3 n); float seated(vec3 P, vec3 n) { return uMapOn < .5 || uPass == 1 ? 1. : seated0(clearOf(P, n), n) * coils(P); }
float seated0(vec3 P, vec3 n) {
  float o = 0., s = uMapBox.w; float hd = under(P); bool hid = hd > .5; float dark = mix(.10, .03, smoothstep(.4, 1.5, s * (cmap(P.xy, .14).a - P.z))); if (uDeep >= .5) hd = 0.; if (hd > .99) return dark;
#if LEVEL == 0
  for (int i = 0; i < 2; i++) { float r = i == 0 ? .35 : 1.1; vec2 q = P.xy + n.xy * r; float h = (hid && !inFine(q) ? FLOOR : s * hmap(q, r).a) - s * P.z; o += .5 * clamp(h / r, 0., 1.4); }
#else
  for (int i = 0; i < 3; i++) {
    float r = i == 0 ? .16 : i == 1 ? .45 : 1.2, b = 0.;
    for (int k = 0; k < 4; k++) { vec2 d = k == 0 ? vec2(.8, .6) : k == 1 ? vec2(-.6, .8) : k == 2 ? vec2(-.8, -.6) : vec2(.6, -.8);
      vec2 q = P.xy + (d + n.xy) * r; float h = (hid && !inFine(q) ? FLOOR : s * hmap(q, r * .6).a) - s * P.z - .01; float t = max(h / r, 0.); b += t * inversesqrt(1. + t * t); }
    o += b * .25 * (i == 1 ? .4 : .3);
  }
#endif
  return mix(clamp(1. - o * 1.15, .03, 1.), dark, hd);
}
// follow the mirror ray over the height field: rgb = light from the neighbour it meets, a = how much of the room it hides
vec4 neighbour(vec3 P, vec3 r, float rough) {
  if (uMapOn < .5 || uPass == 1) return vec4(0.);
  float s = uMapBox.w; vec4 c = vec4(0.); float hd = under(P);
  float l = length(r.xy) + 1e-4; vec2 d = r.xy / l; float up = s * r.z / l;
  const int N = LEVEL == 0 ? 3 : LEVEL == 1 ? 6 : 9;
  float x = LEVEL == 0 ? .25 : .07;
  for (int i = 0; i < N; i++) {
    float w = x * (.30 + rough) + (uMapFineOn > .5 ? .004 : .035); vec2 q = P.xy + d * x; vec4 m = hmap(q, w); if (hd > 0. && !inFine(q)) m = mix(m, vec4(dimFloor(q), s * FLOOR), hd);
    float z = s * P.z + up * x, hit = smoothstep(-.3 * w, .8 * w + .02, s * m.a - z) * (1. - c.a);
    c += vec4(m.rgb * hit, hit); x *= LEVEL == 0 ? 2.6 : LEVEL == 1 ? 1.9 : 1.6;
  }
  return c;
}
`;

// The tone curve. Khronos neutral keeps the hue of ruby and blued steel where ACES turns them orange and grey; the toe
// is pulled down a little so black polish is black.
export const LOOK_GLSL = /* glsl */`
vec3 watchTone(vec3 c) {
  c = max(c, vec3(0.));
  c = c * (c + .012) / (c + .034);                       // toe
  float p = max(c.r, max(c.g, c.b)); const float s = .76, d = .16;
  if (p > s) { float n = 1. - (1. - s) * (1. - s) / (p + 1. - 2. * s); c *= n / p; float g = 1. - 1. / (d * (p - n) + 1.); c = mix(c, vec3(n), g); }
  return c;
}
vec3 watchSRGB(vec3 c) { return mix(12.92 * c, 1.055 * pow(max(c, vec3(1e-6)), vec3(1. / 2.4)) - .055, step(vec3(.0031308), c)); }`;

// The fine map is cut just over the stone, or it would only see the balance rim that hangs above it.
let stoneTop = null;
function topOf(root) { if (stoneTop != null) return stoneTop; const o = root.getObjectByName('pallet_stone_entry'); if (!o) return 12; o.geometry.computeBoundingBox(); return stoneTop = o.position.z + o.geometry.boundingBox.max.z + .02; }

export function makeStudio({ level = 1, mapSize } = {}) {
  const S = SHARED; let size = mapSize || (level === 0 ? 512 : 1024);
  let rt = null, fine = null, cam = null;
  const target = n => { const t = new THREE.WebGLRenderTarget(n, n, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, generateMipmaps: true,
    minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, depthBuffer: true, wrapS: THREE.ClampToEdgeWrapping, wrapT: THREE.ClampToEdgeWrapping }); return t; };
  const api = {
    level, uniforms: S,
    sharper(n) { size = n; rt?.dispose(); rt = null; },      // for pictures made ahead of time: 2048 or 4096 squares, drawn at the next look()
    install(renderer, { exposure = 1 } = {}) {
      const k = 'vec3 CustomToneMapping( vec3 color ) { return color; }';
      if (THREE.ShaderChunk.tonemapping_pars_fragment.includes(k)) THREE.ShaderChunk.tonemapping_pars_fragment = THREE.ShaderChunk.tonemapping_pars_fragment.replace(k, LOOK_GLSL + '\nvec3 CustomToneMapping(vec3 c) { return watchTone(c * toneMappingExposure); }');
      renderer.toneMapping = THREE.CustomToneMapping; renderer.toneMappingExposure = exposure; S.uExposure.value = exposure;
      renderer.outputColorSpace = THREE.SRGBColorSpace;
    },
    // Draw the height and glow map. centre and width in the movement frame (mm). side = -1 when the dial side is seen.
    // Pass fineAt to add a second, sharper map around the place the visitor stands.
    look(renderer, root, { centre = [0, 0], width = 40, side = 1, fineAt = null, fineWidth = 2.4, fineTop } = {}) {
      if (!renderer.extensions.has('EXT_color_buffer_float') && !renderer.extensions.has('EXT_color_buffer_half_float')) { S.uMapOn.value = 0; return; }
      cam ||= new THREE.OrthographicCamera(-1, 1, 1, -1, 0.01, 60);
      const draw = (t, c, w, top = 12) => {
        const h = w / 2; cam.left = -h; cam.right = h; cam.top = h; cam.bottom = -h; cam.near = 0; cam.far = top + 13;
        root.updateWorldMatrix(true, false);
        const m = new THREE.Matrix4().lookAt(new THREE.Vector3(0, 0, side), new THREE.Vector3(), new THREE.Vector3(0, 1, 0));
        m.setPosition(c[0], c[1], side * top); m.premultiply(root.matrixWorld);
        cam.matrixAutoUpdate = false; cam.matrix.copy(m); cam.matrixWorld.copy(m); cam.matrixWorldInverse.copy(m).invert(); cam.matrixWorldAutoUpdate = false;
        cam.updateProjectionMatrix();
        const old = { t: renderer.getRenderTarget(), a: renderer.getClearAlpha(), c: renderer.getClearColor(new THREE.Color()) };
        S.uPass.value = 1; S.uMapOn.value = 0; S.uMapFineOn.value = 0; S.uToMove.value.copy(root.matrixWorld).invert();
        renderer.setRenderTarget(t); renderer.setClearColor(new THREE.Color(0, 0, 0), -side * 4); renderer.clear();
        const p = S.uPix.value; S.uPix.value = 0.002; renderer.render(root, cam); S.uPix.value = p;
        renderer.setRenderTarget(old.t); renderer.setClearColor(old.c, old.a); S.uPass.value = 0;
      };
      rt ||= target(size); S.uMap.value = null; draw(rt, centre, width);
      if (!fineAt) S.uMapFineOn.value = 0; else { const n = level === 0 ? (fineWidth > 4 ? 768 : 256) : 1024; if (fine && fine.width !== n) { fine.dispose(); fine = null; } fine ||= target(n); S.uMapFine.value = null; if (fineTop == null) fineTop = topOf(root); draw(fine, fineAt, fineWidth, fineTop); S.uMapFine.value = fine.texture; S.uMapFineBox.value.set(fineAt[0], fineAt[1], 1 / fineWidth, side); S.uMapFineOn.value = 1; }
      S.uMap.value = rt.texture; S.uMapBox.value.set(centre[0], centre[1], 1 / width, side); S.uMapOn.value = 1;
    },
    // deep: 0 bench, 1 the bottom of the fall. roof: {centre:[x,y,z], rim:[in,out], spring:[in,out,turns], theta, arms}
    update({ camera, renderer, root, deep = 0, roof, time = 0 } = {}) {
      if (camera && renderer) { const h = renderer.getDrawingBufferSize(new THREE.Vector2()).y; S.uPix.value = 2 * Math.tan(camera.fov * Math.PI / 360) / h / (camera.zoom || 1); }
      if (root) { root.updateWorldMatrix(true, false); S.uToMove.value.copy(root.matrixWorld).invert(); }
      S.uDeep.value = deep; S.uTime.value = time;
      if (roof) {
        if (roof.centre) S.uRoofC.value.set(...roof.centre);
        if (roof.rim && roof.spring) S.uRoofR.value.set(roof.rim[0], roof.rim[1], roof.spring[0], roof.spring[1]);
        S.uRoofS.value.set(roof.theta || 0, roof.arms || 3, roof.spring ? roof.spring[2] : 13.5, roof.springAngle || 0);
      }
    },
  };
  // The room itself, for the eye: the lamps far out of focus against the dark. Add it to the scene once.
  api.backdrop = ({ blur = .035 } = {}) => {
    const m = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, side: THREE.BackSide, depthWrite: false, defines: { LEVEL: 0 }, uniforms: { ...S, uBlur: { value: blur } },
      vertexShader: 'precision highp float; uniform mat4 viewMatrix, projectionMatrix; in vec3 position; out vec3 d; void main() { d = position; vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.); gl_Position = p.xyww; }',
      fragmentShader: `precision highp float; precision highp int; precision highp sampler2D; in vec3 d; layout(location = 0) out vec4 o; uniform vec3 cameraPosition; uniform float uBlur; ${STUDIO_GLSL}${LOOK_GLSL}
        void main() { if (uPass == 1) discard; vec3 r = normalize(uRoom * d), x = normalize(abs(r.z) < .9 ? cross(r, vec3(0, 0, 1)) : cross(r, vec3(1, 0, 0))), y = cross(r, x); vec3 c = roomSpec(uRoom * cameraPosition, r, x * uBlur * mix(1., .25, uDeep), y * uBlur * mix(1., .25, uDeep)) * mix(.35, .8, uDeep); if (uOut == 1) c = watchSRGB(watchTone(c * uExposure)); o = vec4(c, 1.); }` });
    const b = new THREE.Mesh(new THREE.IcosahedronGeometry(1, 2), m); b.frustumCulled = false; b.renderOrder = -10; b.name = 'room'; return b;
  };
  return api;
}
