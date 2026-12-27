// Every finish a 6497 shows, computed from object space position. No texture files.
//
//   import { makeMaterial, finishFor } from './materials.js';
//   mesh.material = makeMaterial(finishFor('ratchet_wheel'), { part: 'ratchet_wheel', centre: [x, y], radius: 5.2, level: 1 });
//
// centre: axis of the part in the mesh's own coordinates (0,0 when the mesh is modelled about its axis). radius: outer radius, mm.
// mm: millimetres per unit of the mesh (1 when the GLB is in mm, 1000 when it is in metres).
// level: 0 phone or software, 1 normal, 2 large screen.
//
// How one shader holds from 40 mm to 40 um: a surface is a slope spectrum. Marks that the pixel can resolve tilt the normal;
// marks finer than the pixel widen the highlight by exactly the slope they no longer show. Falling moves marks from one
// account to the other, so nothing pops and no face is ever flat plastic.
import * as THREE from 'three';
import { SHARED, STUDIO_GLSL, LOOK_GLSL, cmf, xyz2rgb } from './studio.js';

// ---- oxide on steel -------------------------------------------------------------------------------------------------
// n and k at 400..700 nm in 20 nm steps. Iron: Johnson and Christy 1974. Magnetite: Querry 1985. Both tables are from the
// refractiveindex.info database (CC0), read at these wavelengths.
const FE = [2.261, 2.593, 2.401, 2.673, 2.530, 2.737, 2.626, 2.792, 2.695, 2.842, 2.759, 2.885, 2.855, 2.909, 2.921, 2.924, 2.947, 2.950, 2.941, 2.986, 2.909, 3.021, 2.883, 3.054, 2.902, 3.077, 2.919, 3.102, 2.892, 3.142, 2.865, 3.182];
const OX = [2.462, 0.062, 2.440, 0.034, 2.404, 0.026, 2.374, 0.042, 2.365, 0.063, 2.359, 0.071, 2.349, 0.083, 2.344, 0.099, 2.342, 0.112, 2.342, 0.125, 2.346, 0.136, 2.353, 0.144, 2.366, 0.145, 2.363, 0.137, 2.362, 0.131, 2.355, 0.124];
export function filmReflect(d, cosT) {   // linear sRGB reflectance of iron under d nm of magnetite, white = 1
  let X = 0, Y = 0, Z = 0, wx = 0, wy = 0, wz = 0;
  for (let i = 0; i < 16; i++) {
    const l = 400 + 20 * i, c = cmf(l), R = airy(l, d, cosT, [FE[i * 2], -FE[i * 2 + 1]], [OX[i * 2], -OX[i * 2 + 1]]);
    X += R * c[0]; Y += R * c[1]; Z += R * c[2]; wx += c[0]; wy += c[1]; wz += c[2];
  }
  // adapt the white of equal energy to the white of the screen, so bare metal of R = 1 is (1,1,1)
  return xyz2rgb(X / wx * 0.9505, Y / wy, Z / wz * 1.0890);
}
const C = { mul: (a, b) => [a[0] * b[0] - a[1] * b[1], a[0] * b[1] + a[1] * b[0]], add: (a, b) => [a[0] + b[0], a[1] + b[1]], sub: (a, b) => [a[0] - b[0], a[1] - b[1]],
  div: (a, b) => { const q = b[0] * b[0] + b[1] * b[1]; return [(a[0] * b[0] + a[1] * b[1]) / q, (a[1] * b[0] - a[0] * b[1]) / q]; },
  sqrt: a => { const m = Math.hypot(...a), r = Math.sqrt((m + a[0]) / 2), i = Math.sqrt(Math.max((m - a[0]) / 2, 0)); return [r, a[1] < 0 ? -i : i]; },
  exp: a => { const e = Math.exp(a[0]); return [e * Math.cos(a[1]), e * Math.sin(a[1])]; } };
function airy(l, d, c0, n2, n1) {        // one absorbing layer on an absorbing base, mean of the two polarisations
  const s2 = [1 - c0 * c0, 0], c1 = C.sqrt(C.sub([1, 0], C.div(s2, C.mul(n1, n1)))), c2 = C.sqrt(C.sub([1, 0], C.div(s2, C.mul(n2, n2))));
  const one = [1, 0], k0 = [c0, 0], s = (na, ca, nb, cb) => C.div(C.sub(C.mul(na, ca), C.mul(nb, cb)), C.add(C.mul(na, ca), C.mul(nb, cb)));
  const p = (na, ca, nb, cb) => C.div(C.sub(C.mul(nb, ca), C.mul(na, cb)), C.add(C.mul(nb, ca), C.mul(na, cb)));
  const ph = C.exp(C.mul([0, -4 * Math.PI * d / l], C.mul(n1, c1)));
  let R = 0;
  for (const q of [s, p]) { const a = q(one, k0, n1, c1), b = C.mul(q(n1, c1, n2, c2), ph), r = C.div(C.add(a, b), C.add(one, C.mul(a, b))); R += (r[0] * r[0] + r[1] * r[1]) / 2; }
  return R;
}
export const FILM_MAX = 128;             // nm across the table
let filmTex = null;
export function filmTexture() {          // 128 thicknesses by 16 angles, made once at load (about 30 ms)
  if (filmTex) return filmTex;
  const W = 128, H = 16, a = new Uint8Array(W * H * 4);
  for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) {
    const c = filmReflect(i / (W - 1) * FILM_MAX, 0.06 + 0.94 * j / (H - 1));
    for (let k = 0; k < 3; k++) a[(j * W + i) * 4 + k] = Math.round(255 * Math.sqrt(Math.min(Math.max(c[k], 0), 1)));
    a[(j * W + i) * 4 + 3] = 255;
  }
  filmTex = new THREE.DataTexture(a, W, H); filmTex.minFilter = filmTex.magFilter = THREE.LinearFilter; filmTex.needsUpdate = true;
  return filmTex;
}

// ---- metals: reflectance at normal incidence, linear sRGB -----------------------------------------------------------
const NICKEL = [0.665, 0.64, 0.60], RHODIUM = [0.72, 0.70, 0.66], STEEL = [0.56, 0.565, 0.575], GILT = [0.93, 0.70, 0.36], BRASS = [0.86, 0.70, 0.40],
  GOLD = [1.0, 0.71, 0.29], NIVAROX = [0.60, 0.585, 0.565], BERYL = [0.94, 0.68, 0.43];

// top: what the face square to z looks like. wall: what the sides look like. A slope is an rms tangent.
// a: roughness left when every mark is resolved. s: slope rms per octave of marks. f: marks per mm, coarse to fine.
const T = { polish: 0, geneva: 1, perlage: 2, sunray: 3, circle: 4, straight: 5, matt: 6 };
const W = { milled: 0, turned: 1, hobbed: 2, polished: 3, drawn: 4, knurled: 5 };
export const FINISHES = {
  geneva: { f0: NICKEL, top: T.geneva, wall: W.milled, a: 0.05, s: 0.030, f: [8, 900], bevel: 1, stripe: [2.9, 0.42] },
  perlage: { f0: NICKEL, top: T.perlage, wall: W.milled, a: 0.05, s: 0.040, f: [14, 1200], bevel: 1 },
  nickel_turned: { f0: NICKEL, top: T.circle, wall: W.turned, a: 0.05, s: 0.035, f: [6, 900], bevel: 1 },
  nickel_ground: { f0: NICKEL, top: T.straight, wall: W.milled, a: 0.06, s: 0.040, f: [6, 900], bevel: 1 },
  sunray: { f0: [0.60, 0.60, 0.60], top: T.sunray, wall: W.hobbed, a: 0.05, s: 0.045, f: [3, 800], bevel: 1, spiral: [0, 0], ring: 0.76 },
  snail: { f0: [0.60, 0.60, 0.60], top: T.sunray, wall: W.hobbed, a: 0.05, s: 0.045, f: [3, 800], bevel: 1, spiral: [1.15, -1.15], ring: 0.62 },
  black_polish: { f0: STEEL, top: T.polish, wall: W.polished, a: 0.012, s: 0.0022, f: [1, 3000], bevel: 1 },
  steel_polished: { f0: STEEL, top: T.polish, wall: W.polished, a: 0.03, s: 0.006, f: [1, 2500], bevel: 1 },
  steel_ground: { f0: STEEL, top: T.straight, wall: W.milled, a: 0.05, s: 0.040, f: [8, 1400], bevel: 1 },
  steel_turned: { f0: STEEL, top: T.circle, wall: W.turned, a: 0.04, s: 0.020, f: [10, 1800], bevel: 1 },
  jaw: { f0: [0.40, 0.405, 0.415], top: T.straight, wall: W.milled, a: 0.10, s: 0.055, f: [3, 700], bevel: 0.7, angle: 0.02 },
  tooth: { f0: STEEL, top: T.sunray, wall: W.polished, spiral: [0, 0], ring: 0, a: 0.150, s: 0.030, f: [6, 2500], bevel: 1, wet: 1 },
  steel_knurled: { f0: STEEL, top: T.circle, wall: W.knurled, a: 0.07, s: 0.03, f: [8, 900], bevel: 1 },
  steel_matt: { f0: [0.50, 0.50, 0.505], top: T.matt, wall: W.milled, a: 0.10, s: 0.085, f: [30, 900], bevel: 0.6 },
  pinion: { f0: STEEL, top: T.circle, wall: W.polished, a: 0.03, s: 0.012, f: [10, 1800], bevel: 1 },
  gilt: { f0: GILT, top: T.circle, wall: W.hobbed, a: 0.06, s: 0.042, f: [8, 1000], bevel: 1 },
  gilt_ground: { f0: GILT, top: T.straight, wall: W.hobbed, a: 0.06, s: 0.042, f: [8, 1000], bevel: 1 },
  gilt_balance: { f0: BERYL, top: T.circle, wall: W.turned, a: 0.060, s: 0.016, f: [10, 1600], bevel: 1 },
  brass_turned: { f0: BRASS, top: T.circle, wall: W.turned, a: 0.05, s: 0.032, f: [5, 1000], bevel: 1 },
  gold_spring: { f0: GOLD, top: T.polish, wall: W.polished, a: 0.06, s: 0.010, f: [4, 1500], bevel: 1 },
  blued: { f0: STEEL, top: T.polish, wall: W.turned, a: 0.03, s: 0.007, f: [2, 2500], bevel: 1, film: 56 },
  blued_ground: { f0: STEEL, top: T.straight, wall: W.polished, a: 0.04, s: 0.018, f: [6, 2500], bevel: 1, film: 56 },
  hairspring: { f0: NIVAROX, top: T.polish, wall: W.drawn, a: 0.05, s: 0.014, f: [12, 2500], bevel: 1 },
  mainspring: { f0: [0.55, 0.55, 0.56], top: T.polish, wall: W.drawn, a: 0.06, s: 0.018, f: [4, 1500], bevel: 1 },
};

// Which finish a part wears. First match wins; a page may override any of them.
const RULES = [
  [/jewel|incabloc.*stone|pallet_stone|cap_stone/, 'ruby'], [/oil/, 'oil'], [/shellac/, 'shellac'],
  [/hairspring(?!_)/, 'hairspring'], [/collet/, 'brass_turned'], [/mainspring/, 'mainspring'],
  [/screw_(ratchet|crown)/, 'black_polish'], [/screw/, 'blued'], [/ratchet/, 'sunray'], [/_post|pin_pallet|regulator_pin_\d/, 'steel_polished'], [/pallet_bridge/, 'nickel_ground'],
  [/crown_wheel_core/, 'steel_turned'], [/setting_wheel|minute_wheel/, 'steel_turned'], [/shock_block/, 'nickel_turned'], [/^crown$/, 'steel_polished'], [/crown_wheel/, 'snail'],
  [/barrel_bridge|train_bridge|wheel_bridge|balance_cock/, 'geneva'], [/main_plate/, 'perlage'],
  [/escape_wheel/, 'tooth'], [/pallet_fork|pallet_lever/, 'steel_matt'], [/guard|dart/, 'gilt'],
  [/incabloc.*(spring|lyre)|lyre/, 'gold_spring'], [/incabloc|shock/, 'gilt_balance'],
  [/balance_wheel|balance_rim/, 'gilt_balance'], [/roller/, 'steel_polished'],
  [/staff|arbor|stem|pivot/, 'black_polish'], [/pinion/, 'pinion'],
  [/barrel/, 'brass_turned'], [/(centre|center|third|fourth|minute|hour|intermediate|setting).*wheel|wheel/, 'gilt'],
  [/regulator|index|stud/, 'steel_polished'], [/click|yoke|lever|jumper|spring/, 'steel_ground'],
];
export const finishFor = part => (RULES.find(([r]) => r.test(part)) || [0, 'steel_ground'])[1];

const hash = s => { let h = 2166136261; for (const c of String(s)) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return (h >>> 0) / 4294967296; };

export const VERT = /* glsl */`
precision highp float;
uniform mat4 modelMatrix, viewMatrix, projectionMatrix; uniform vec3 cameraPosition; uniform float uMM; uniform vec3 uOffset;
in vec3 position, normal;
#ifdef INSTANCED
in mat4 instanceMatrix;
#endif
#ifdef BAKED
in float occlusion; out float vOcc;
#endif
out vec3 vP, vN, vW; flat out mat3 vM;
void main() {
  mat4 M = modelMatrix;
#ifdef INSTANCED
  M = M * instanceMatrix;
#endif
#ifdef BAKED
  vOcc = occlusion;
#endif
  vP = position * uMM - uOffset; vN = normal; vM = mat3(normalize(M[0].xyz), normalize(M[1].xyz), normalize(M[2].xyz));
  vec4 w = M * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * (viewMatrix * w);
}`;

export const NOISE_GLSL = /* glsl */`
uvec2 pcg(uvec2 v) { v = v * 1664525u + 1013904223u; v.x += v.y * 1664525u; v.y += v.x * 1664525u; v ^= v >> 16u; v.x += v.y * 1664525u; v.y += v.x * 1664525u; v ^= v >> 16u; return v; }
vec2 h22(vec2 p) { return vec2(pcg(uvec2(ivec2(floor(p)) + 32768 * 64)) >> 8u) / 16777216.; }
float h21(vec2 p) { return h22(p).x; }
float vn(vec2 p) { vec2 i = floor(p), f = p - i; f = f * f * (3. - 2. * f); return mix(mix(h21(i), h21(i + vec2(1, 0)), f.x), mix(h21(i + vec2(0, 1)), h21(i + vec2(1, 1)), f.x), f.y) * 2. - 1.; }
vec2 vn2(vec2 p) { vec2 i = floor(p), f = p - i; f = f * f * (3. - 2. * f); return mix(mix(h22(i), h22(i + vec2(1, 0)), f.x), mix(h22(i + vec2(0, 1)), h22(i + vec2(1, 1)), f.x), f.y) * 2. - 1.; }
#if LEVEL == 0
#define OCT 2
#elif LEVEL == 1
#define OCT 3
#else
#define OCT 5
#endif
// Marks along v, slope across u (mm). fp: pixel footprint, mm. lo, hi: marks per mm. Adds the slope it cannot show to var.
float marks(vec2 q, float lo, float hi, float s, float stretch, float fp, inout float var) {
  float L = log2(hi / lo), kc = clamp(log2(.32 / (fp * lo)), -1., L), b = floor(kc), fr = kc - b, z = 0.;
  for (int i = 0; i < OCT; i++) {
    float k = b + 1. - float(i); if (k < 0. || k > L + 1.) continue;
    float w = i == 0 ? fr : i == OCT - 1 ? 1. - fr : 1., f = lo * exp2(k);
    float n = vn(vec2(q.x * f + k * 17.3, q.y * f / stretch + k * 5.1));
    z += w * n * (.55 + 1.6 * n * n);          // a few deep ones among many shallow
  }
  var += s * s * max(L - kc, 0.);
  return z * s * 1.7;
}
vec2 grit(vec2 q, float lo, float hi, float s, float fp, inout float var) {   // the same without a direction
  float L = log2(hi / lo), kc = clamp(log2(.32 / (fp * lo)), -1., L), b = floor(kc), fr = kc - b; vec2 z = vec2(0.);
  for (int i = 0; i < OCT; i++) { float k = b + 1. - float(i); if (k < 0. || k > L + 1.) continue;
    float w = i == 0 ? fr : i == OCT - 1 ? 1. - fr : 1.; z += w * vn2(q * lo * exp2(k) + k * 17.3); }
  var += s * s * max(L - kc, 0.);
  return z * s * 1.7;
}`;

export const SHADE_GLSL = /* glsl */`
vec2 envBRDF(float a, float nv) {        // Karis 2014 fit; a = GGX alpha
  float r = sqrt(a); vec4 c = r * vec4(-1., -.0275, -.572, .022) + vec4(1., .0425, 1.04, -.04);
  float g = min(c.x * c.x, exp2(-9.28 * nv)) * c.x + c.y; return vec2(-1.04, 1.04) * g + c.zw; }
vec3 metal(vec3 n, vec3 t, float at, float ab, vec3 f0, vec3 V, vec3 wp, vec3 P, float open, out vec3 r) {
  float nv = max(dot(n, V), .04); r = 2. * dot(n, V) * n - V;
  vec3 b = cross(n, t), dT = 2. * ((dot(t, V)) * n + nv * t) * at, dB = 2. * ((dot(b, V)) * n + nv * b) * ab;
  vec3 L = vec3(0.); float a = sqrt(at * ab);
  if (uDeep < 1.) L += (1. - uDeep) * roomSpec(uRoom * wp, uRoom * r, uRoom * dT, uRoom * dB);
  if (uDeep > 0.) L += uDeep * roofSpec(uRoom * wp, uRoom * r, uRoom * dT, uRoom * dB);
  vec3 nM = mat3(uToMove) * n; vec4 N = neighbour(clearOf(P, nM), mat3(uToMove) * r, max(at, ab) + .4 * (1. - smoothstep(.1, .5, abs(nM.z))));      // a wall mirrors the steps of the map as wood grain, so it asks wider
  float close = uDeep * (1. - smoothstep(.25, .8, length(cameraPosition - wp))); N *= 1. - close; open = mix(open, .9, close);     // the map is too coarse for a tooth a hair's breadth away: there the light is met in roofSpec alone
  L = L * (1. - N.a) * mix(open, 1., .35 * (1. - N.a)) + N.rgb * .8;
  vec2 e = envBRDF(a, nv); return L * (f0 * e.x + e.y);
}`;

const FRAG = /* glsl */`
precision highp float; precision highp int; precision highp sampler2D;
uniform vec3 cameraPosition;
in vec3 vP, vN, vW; flat in mat3 vM;
#ifdef BAKED
in float vOcc;
#endif
layout(location = 0) out vec4 outColor;
uniform vec3 uF0; uniform vec4 uMarks; uniform vec4 uGeo; uniform vec4 uOpt; uniform vec4 uFilm; uniform sampler2D uFilmTex; uniform vec4 uWet; uniform vec3 uWetN;
// uMarks: a, s, lo, hi. uGeo: centre x, y, radius, seed. uOpt: per finish. uFilm: thickness nm, spread nm, height scale, wear
${'/*STUDIO*/'}
${'/*NOISE*/'}
${'/*SHADE*/'}
${'/*LOOK*/'}

struct Skin { vec2 slope; float at, ab; vec3 tint; float dark; };   // slope along t and b
const float PI = 3.14159265;

void main() {
  if (uPass == 1 && !gl_FrontFacing) discard;
  vec3 N0 = normalize(vN), V = normalize(cameraPosition - vW); if (!gl_FrontFacing) N0 = -N0;
  mat3 iM = transpose(vM); vec3 Vo = V * vM;
  float dist = length(cameraPosition - vW), nv0 = max(dot(N0, Vo), .08);
  float fp = uPass == 1 ? .04 : dist * uPix * uMM() / sqrt(nv0);
  vec3 p = vP; vec2 q = p.xy - uGeo.xy; float R = length(q), up = abs(N0.z);
  float face = smoothstep(.90, .985, up), side = 1. - smoothstep(.12, .4, up), bevel = clamp(1. - face - side, 0., 1.);
  vec3 t = vec3(1, 0, 0); float a0 = uMarks.x, s = uMarks.y, lo = uMarks.z, hi = uMarks.w;
  float vt = 0., vb = 0.; vec2 sl = vec2(0.); vec3 tint = vec3(1.); float dark = 1.; float film = uFilm.x;
  vec2 er = R > 1e-5 ? q / R : vec2(1, 0), et = vec2(-er.y, er.x); float th = atan(q.y, q.x);

  if (face > .01) {
#if TOP == 1       // Cotes de Geneve: a tilted wheel dragged in parallel passes. Each pass leaves a shallow hollow and a fan of arcs.
    float wS = uOpt.x, ca = cos(uOpt.y), sa = sin(uOpt.y); vec2 g = vec2(ca * p.x + sa * p.y, -sa * p.x + ca * p.y);
    float x = g.x / wS + uGeo.w * 7., i = floor(x), u = (x - i - .5) * wS, y = g.y + h21(vec2(i, 3.)) * 3.;
    float Rw = wS * .92, off = u + wS * .30, ry = sqrt(max(Rw * Rw - off * off, .02)); vec2 rad = vec2(off, ry) / Rw;   // away from the hub of the wheel
    float pitch = .105, acr = y - ry, ph = acr / pitch, j = floor(ph), w = ph - j; float h = h21(vec2(j, i)), h2 = h21(vec2(j, i + 40.));
    // how wide a pixel is across the arcs. Seen low over the bridge it is twice as wide one way as the other, and a ridge thinner than that turns into dashes: so ridge and burr are averaged over it
    float fa = clamp(length(vec2(dFdx(acr), dFdy(acr))), .5 * fp, 4. * fp), k = clamp(.75 * fa / pitch, .015, .5), dw = w > .5 ? w - 1. : w;
    float vis = 1. - smoothstep(.22, .75, fa / pitch);
    float saw = (dw - .5 * clamp(dw / k, -1., 1.)) * (.8 + .7 * h), lip = .10 / (.10 + 2. * k) * (1. - smoothstep(0., .10 + k, abs(dw + .05)));
    vec2 gt = vec2(-rad.y, rad.x);                         // the grain runs along the arc
    float gs = .19 * saw - .22 * lip * h2 + .05 * (h2 - .5);
    sl += vec2(0., -gs) * vis; vb += .19 * .19 * .10 * (1. - vis);
    float hollow = .120 * (2. * u / wS + .30);
    float edge = smoothstep(.485 - fp / wS, .5, abs(u) / wS);
    dark *= 1. - .45 * edge - .5 * lip * vis * (.4 + .6 * h);
    float alo = atan(off, ry) * Rw;      // straightened coordinates: across and along the arcs
    sl.y += marks(vec2(acr, alo), lo * 2.5, hi, s, 26., max(fp, 1.3 * fa), vb);
    vec2 hs = hollow * vec2(1., 0.);                       // tilt across the stripe, back to the grain frame
    t = vec3(ca * gt.x - sa * gt.y, sa * gt.x + ca * gt.y, 0.); vec2 bb = -rad;   // b = z x t
    sl += -vec2(dot(hs, gt), dot(hs, bb));
    a0 += .02;
#elif TOP == 2     // perlage: overlapping dabs of a turning abrasive peg, each one covering part of the last
    float D = uOpt.x, best = -1.; vec2 c = vec2(0.), bi = vec2(0.); vec2 gi = floor(p.xy / D);
    for (int yy = 1; yy >= -1; yy--) for (int xx = 1; xx >= -1; xx--) {
      vec2 id = gi + vec2(xx, yy); vec2 k = (id + .5 + (h22(id) - .5) * .10) * D; if (mod(id.y, 2.) > .5) k.x += D * .5;
      float o = id.y * 3. + float(xx) * .1; if (best < 0. && length(p.xy - k) < D * .80) { best = 1.; c = k; bi = id; } }
    vec2 k = p.xy - c; float rr = length(k) + 1e-4; vec2 kr = k / rr; t = vec3(-kr.y, kr.x, 0.);
    sl.y += marks(vec2(rr, atan(k.y, k.x) * rr), lo, hi, s, 40., fp, vb); float pv = 1. - smoothstep(.02, .10, fp);
    sl.y -= pv * (.012 * rr / D + .05 * smoothstep(.70, .79, rr / D)); vb += .0012 * (1. - pv);
    sl += (h22(bi + 9.) - .5) * .035; dark *= 1. - .22 * smoothstep(.74, .8, rr / D) * pv;
#elif TOP == 3     // sunray or snailed: marks run outward, straight or in spirals; a plain turned ring outside
    float rn = R / uGeo.z, inr = 1. - smoothstep(-.004, .004, rn - uOpt.z), z2 = step(uOpt.w, rn);
    float an = mix(uOpt.x, uOpt.y, z2); vec2 d = er * cos(an) + et * sin(an);
    float lr = log(max(R, .01)) * tan(an), us = (th - lr) * uGeo.z * .6; // logarithmic spiral keeps its angle
    float w1 = 0., s1 = marks(vec2(us, R), lo, hi, s, 60., fp * uGeo.z * .6 / max(R, .1), w1) ;
    float w2 = 0., s2 = marks(vec2(R, th * R), lo * 3., hi, s * .7, 70., fp, w2);
    t = vec3(inr > .5 ? d : et, 0.); vec2 bb = vec2(-t.y, t.x);
    sl.y += inr > .5 ? s1 : s2; vb += inr > .5 ? w1 : w2;
    float lip = (rn - uOpt.z) * uGeo.z; sl += .28 * exp(-lip * lip / .0012) * vec2(dot(er, t.xy), dot(er, bb));
#elif TOP == 4     // turned or circular grained
    t = vec3(et, 0.); sl.y += marks(vec2(R, th * R), lo, hi, s, 60., fp, vb);
    sl.y += marks(vec2(R, uGeo.w * 9.), 2., 14., s * .35, 1e4, fp, vb);
#elif TOP == 5     // straight grained
    float ca = cos(uOpt.y), sa = sin(uOpt.y); t = vec3(ca, sa, 0.); sl.y += marks(vec2(-sa * p.x + ca * p.y, ca * p.x + sa * p.y), lo, hi, s, 50., fp, vb);
#elif TOP == 6     // stamped and tumbled: matt, small pits, a few long scratches from handling
    sl += grit(p.xy, lo, hi, s, fp, vt); vb += vt;
    float pit = smoothstep(.62, .9, vn(p.xy * 55.)); dark *= 1. - .45 * pit; float e = 0.; sl.y += marks(p.xy * mat2(.8, .6, -.6, .8), 5., 400., s * .3, 200., fp, e);
#else              // polished: tin lap. Almost nothing, never nothing.
    sl += grit(p.xy, max(lo, 2.), hi, s * .6, fp, vt); vb += vt;
    float e1 = 0., e2 = 0.; sl.y += marks(p.xy * mat2(.92, .39, -.39, .92), 4., hi, s, 300., fp, e1); sl.x += marks(p.xy * mat2(.2, .98, -.98, .2), 6., hi, s * .7, 400., fp, e2);
    vb += e1; vt += e2;
#ifdef FILM          // a head comes off the lap very slightly domed and never quite square, so the lamp crosses it while the rest stays black
    if (uGeo.z > 0.) sl += -.115 * q / uGeo.z + (h22(vec2(uGeo.w * 917., 3.)) - .5) * .16;
#endif
#endif
  }
  if (side > .01 || bevel > .01) {
    vec3 T1 = cross(vec3(0, 0, 1), N0); T1 = T1 / max(length(T1), 1e-4); vec2 s1 = vec2(0.); float v1 = 0., v2 = 0.; vec3 tw = T1; float aw = a0;
    float ar = th * max(R, uGeo.z * .5);
#if WALL == 0      // milled: the side of the cutter leaves lines up and down
    tw = vec3(0, 0, 1); s1.y = marks(vec2(dot(p.xy, vec2(.83, .56)) + vn(p.xy * 2.) * .2, p.z), 9., 700., .05, 80., fp, v2); aw = .09;
#elif WALL == 1    // turned: rings round the axis
    s1.y = marks(vec2(p.z, ar), 14., hi, s * .8, 200., fp, v2);
#elif WALL == 2    // hobbed flanks: short scallops across the tooth, one per turn of the hob
    float hp = .055, hz = p.z / hp + dot(q, vec2(.7, .7)) * 1.3, hv = 1. - smoothstep(.25, .8, fp / hp);
    s1.y = (fract(hz) - .5) * .22 * hv; v2 += .003 * (1. - hv); s1.y += marks(vec2(p.z, ar), 20., 1200., .035, 40., fp, v2); aw = .10;
#elif WALL == 5    // knurled: two rolled screw threads crossing, points a little flattened by thumbs
    float ku = th * floor(uGeo.z * 6.2831853 / 1.0) / 6.2831853, kv = p.z / 1.0; vec2 kk = vec2(ku + kv, ku - kv) , kf = abs(fract(kk) - .5) * 2., ks = sign(fract(kk) - .5); float kh = 1. - smoothstep(.3, 1.2, fp);
    float flatTop = smoothstep(.10, .22, min(1. - kf.x, 1. - kf.y) + 0. * kf.x); vec2 sk = vec2(ks.x + ks.y, ks.x - ks.y) * .42 * kh * flatTop; s1 = vec2(sk.x, sk.y); v2 += .18 * (1. - kh); v1 += .18 * (1. - kh); dark *= mix(1., mix(.35, 1., smoothstep(.0, .5, max(1. - kf.x, 1. - kf.y))), kh); s1.y += marks(vec2(p.z, ar), 14., hi, s, 200., fp, v2);
#elif WALL == 4    // cold drawn and rolled wire: die lines along its length, burnished
    s1.y = marks(vec2(p.z, ar), lo, hi, s, 500., fp, v2);
#else
    s1 = grit(vec2(ar, p.z), max(lo, 3.), hi, s * .8, fp, v1); v2 = v1; s1.y += marks(vec2(p.z, ar), 8., hi, s, 200., fp, v2);
#endif
    if (side > face) { t = tw; sl = mix(sl, s1, clamp(side * 2., 0., 1.)); vt = v1; vb = v2; a0 = aw; }
    if (bevel > .3) {   // anglage: laid on by hand with a buff, brighter than anything round it
      float e = 0.; t = T1; a0 = mix(a0, .022, uFilm.z); sl = vec2(0.); vt = 0.; vb = 0.;
      sl.y += marks(vec2(p.z * 1.4 + R * .3, dot(p.xy, T1.xy)), 6., 1800., .009, 150., fp, vb); sl += grit(p.xy + p.z, 3., 40., .006, fp, vt); dark = 1.;
    }
  }

  // tarnish and handling: a metal is never one colour
  float cl = vn(p.xy * .37 + uGeo.w * 31.) * .6 + vn(p.xy * 1.9 + 7.) * .4;
  tint *= 1. + vec3(.030, .004, -.045) * cl;

#if LEVEL > 0      // dust: rare grains that settled after the case was shut
  float dustA = 0.; vec3 dustN = N0;
  if (fp < .02 && N0.z > .3 && uPass == 0) {
    vec2 cell = floor(p.xy / .11); vec2 h = h22(cell + uGeo.w * 97.); vec2 h3 = h22(cell + 411.);
    if (h3.y > .93) { vec2 c = (cell + .25 + .5 * h) * .11; float r = mix(.0035, .011, h3.x * h3.x); vec2 dd = (p.xy - c) / r; float an = atan(dd.y, dd.x);
      float k = length(dd) * (1. + .22 * sin(an * 3. + h.x * 9.) + .13 * sin(an * 5. + h.y * 7.) + .08 * sin(an * 11.)); float aa = clamp(fp / r, .04, 1.);
      dustA = (1. - smoothstep(1. - aa, 1. + aa, k)) * smoothstep(.02, .006, fp); dustN = normalize(vec3(dd * .9 + vn2(p.xy / r * 3.) * .35, sqrt(max(1.1 - k * k, .05))));
      dark *= mix(1., .55, (1. - smoothstep(1., 1.7, k)) * (1. - dustA)); } }
#endif

  vec3 b = cross(N0, t); t = normalize(t - N0 * dot(t, N0)); b = cross(N0, t);
  vec3 nO = normalize(N0 - t * sl.x - b * sl.y), n = normalize(vM * nO);
  if (dot(n, V) < .03) n = normalize(n + V * (.04 - dot(n, V)));
  vec3 tW = normalize(vM * t); tW = normalize(tW - n * dot(tW, n));
  float at = sqrt(a0 * a0 + 2. * vt), ab = sqrt(a0 * a0 + 2. * vb);

  vec3 f0 = uF0 * tint; float oily = 0.;
#ifdef WET         // the foot of the tooth stands in the oil: a film climbs it, thinning upwards to an uneven line
  if (uWet.w > 0.) { vec3 dw = vW - uWet.xyz; float hw = dot(dw, uWetN), rw = length(dw - uWetN * hw), z = uWet.w * exp(-rw * 5.) * (1. + .22 * vn(vec2(vP.z * 17., vP.x * 11.)) + .06 * vn(vec2(vP.z * 47., vP.x * 31.)));
    oily = smoothstep(z, z * .93, hw) * step(rw, .4); float bead = smoothstep(z * .72, z * .97, hw) * oily; n = normalize(mix(n, normalize(vM * N0), oily * .9) + uWetN * (bead * .55 - oily * .25 * exp(-hw / (z * .3)))); at = mix(at, .010, oily); ab = mix(ab, .010, oily); f0 = mix(f0, f0 * vec3(.80, .72, .55), oily); dark *= 1. - .35 * bead; }
#endif
#ifdef FILM        // oxide thickness: heat reached the thin edges and the slot last, so the film is thinner there
  float spot = vn(p.xy * 3.1 + uGeo.w * 50.) * .5 + vn(p.xy * 11. + 3.) * .25;
  float rim = uGeo.z > 0. ? smoothstep(.55, 1.05, R / uGeo.z) : 0.;
  film += uFilm.y * (spot * .5 - rim * rim * 1.15 + .35 * face) - bevel * uFilm.y * .9 - marks(p.xy, 6., 300., .5, 6., fp, vt) * 2.;
  vec3 ox = texture(uFilmTex, vec2(film / ${'/*FMAX*/'}, (max(dot(n, V), .06) - .06) / .94)).rgb; f0 = ox * ox; f0 = mix(f0, vec3(dot(f0, vec3(.21, .71, .08))), .13 + .30 * bevel + .45 * side) * (1. - .7 * side) + .006;      // the walls of the slot stand in their own shade
#endif
  vec3 P = (uToMove * vec4(vW, 1.)).xyz, nM = mat3(uToMove) * n; float open = seated(P, nM);
#ifdef BAKED
  open = min(open, vOcc);
#endif
  vec3 r; vec3 col = metal(n, tW, at, ab, f0, V, vW, P, open, r) * dark;
#if LEVEL > 0
  if (dustA > 0.) { vec3 dn = normalize(vM * dustN); vec3 E = roomDiffuse(uRoom * dn) * (1. - uDeep) + uDeep * vec3(.5, .42, .33) * max(dn.z, .05); col = mix(col, vec3(.33, .30, .26) * E * open + pow(1. - max(dot(dn, V), 0.), 3.) * E * .3, dustA); }
#endif
  col += oily * .036 * roofSpec(uRoom * vW, uRoom * reflect(-V, n), vec3(.01, 0., 0.), vec3(0., .01, 0.)) * uDeep;
  if (uPass == 1) { outColor = vec4(min(col, vec3(4.)), P.z); return; }
  if (uOut == 1) col = watchSRGB(watchTone(col * uExposure));
  outColor = vec4(col, 1.);
}`;

export function assemble(frag) {
  return frag.replace('/*STUDIO*/', STUDIO_GLSL).replace('/*NOISE*/', NOISE_GLSL).replace('/*SHADE*/', SHADE_GLSL).replace('/*LOOK*/', LOOK_GLSL)
    .replace('/*FMAX*/', FILM_MAX.toFixed(1)).replace(/uMM\(\)/g, 'uMM').replace('uniform vec3 cameraPosition;', 'uniform vec3 cameraPosition; uniform float uMM;');
}
const FRAG_DONE = assemble(FRAG);
const special = {};                       // ruby.js registers ruby, oil and shellac here
export const register = (name, make) => { special[name] = make; };

export function makeMaterial(finish, { part = finish, level = 1, centre = [0, 0], radius = 5, mm = 1, baked = false, instanced = false, override = {} } = {}) {
  if (special[finish]) return special[finish]({ part, level, centre, radius, mm, baked, instanced, override });
  const F = { ...(FINISHES[finish] || FINISHES.steel_ground), ...override }, seed = hash(part);
  const opt = F.top === T.geneva ? [F.stripe[0], F.stripe[1], 0, 0] : F.top === T.perlage ? [0.62, 0, 0, 0]
    : F.top === T.sunray ? [F.spiral[0], F.spiral[1], finish === 'snail' ? 0.99 : F.ring, finish === 'snail' ? F.ring : 9] : [0, F.angle ?? 0.6 + seed * 2, 0, 0];
  const defines = { LEVEL: level, TOP: F.top, WALL: F.wall };
  if (F.film) defines.FILM = 1; if (F.wet) defines.WET = 1; if (baked) defines.BAKED = 1; if (instanced) defines.INSTANCED = 1;
  const m = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VERT, fragmentShader: FRAG_DONE, defines, name: `${finish}:${part}` });
  m.uniforms = { ...SHARED, uMM: { value: mm }, uOffset: { value: new THREE.Vector3() }, uF0: { value: new THREE.Vector3(...F.f0) }, uMarks: { value: new THREE.Vector4(F.a, F.s, F.f[0], F.f[1]) },
    uGeo: { value: new THREE.Vector4(centre[0], centre[1], radius, seed) }, uOpt: { value: new THREE.Vector4(...opt) },
    uFilm: { value: new THREE.Vector4(F.film || 0, F.film ? 13 : 0, F.bevel, 0) }, uFilmTex: { value: F.film ? filmTexture() : null } };
  m.userData = { finish, part };
  return m;
}
