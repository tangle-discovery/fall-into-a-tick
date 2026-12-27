// The last fathom. Below a tenth of a millimetre a mesh and a map of heights are no longer enough, so the place where you lie is traced ray by ray:
// the ruby you lie on, the teeth of the escape wheel cut from the same outline the engine computes with, the oil where they land, the round
// opening of the main plate under the stone and the lamp that shines through it. The poses come from the engine every frame, so the
// reflection that rises in the ruby, the closing gap and the light that goes out are not animated, they happen.
//   const F = createFathom({ geometry, level });                          // geometry.json; level 0: half size, fewer inner reflections
//   F.render(renderer, camera, { mix, phi, psi, landing, root });         // after the scene; mix 0..1 lays it over the picture. scale: size of the traced picture, .42 without a graphics card
// Frame of the shader, mm: s up the stone from the corner where its impulse face begins, h above the locking face, z from the escape plane towards the bridges.
// Taken from the drawing: tooth, rim, spokes, stone, openings, wheels. Assumed: size of the oil bead, ground side faces of the stone, the light guide over the wheel.
import * as THREE from 'three';
import { LIGHTS, describeLights, STUDIO_GLSL, LOOK_GLSL, SHARED } from './studio.js';
import { NOISE_GLSL } from './materials.js';
import { rubyTexture, PATH_MAX, N_RUBY, N_OIL } from './ruby.js';

const NE = 16, UNDER = ['well', 'glow', 'coal'];
// Fewer points, same shape: Douglas and Peucker.
function thin(P, e) { if (P.length < 3) return P; const a = P[0], b = P[P.length - 1], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; let m = 0, k = 0; P.forEach((p, i) => { const d = Math.abs((p[0] - a[0]) * (b[1] - a[1]) - (p[1] - a[1]) * (b[0] - a[0])) / l; if (d > m) { m = d; k = i; } }); return m < e ? [a, b] : [...thin(P.slice(0, k + 1), e).slice(0, -1), ...thin(P.slice(k), e)]; }
export function toothOutline(wheel) {
  const step = 360 / wheel.teeth, A = p => Math.atan2(p[1], p[0]) * 180 / Math.PI, O = wheel.outline, i0 = O.reduce((b, p, i) => Math.hypot(p[0] - wheel.toe[0], p[1] - wheel.toe[1]) < Math.hypot(O[b][0] - wheel.toe[0], O[b][1] - wheel.toe[1]) ? i : b, 0), at = i => O[(i + O.length) % O.length];
  const walk = s => { const L = []; for (let i = i0; L.length < 24; i += s) { const p = at(i); L.push(p); if (i !== i0 && Math.hypot(...p) < wheel.rim_outer + .004 && Math.abs(A(p) - 90) > 1) break; } return L; };
  const a = walk(1), b = walk(-1), heelFirst = Math.hypot(a[1][0] - wheel.heel[0], a[1][1] - wheel.heel[1]) < 1e-3, front = heelFirst ? b : a, back = heelFirst ? a : b; let P, e = .002; void step;
  do { P = [...thin(front.slice().reverse(), e).slice(0, -1), ...[wheel.toe], ...thin(back.slice(1), e)]; e *= 1.25; } while (P.length > NE - 2);
  const c = q => { const r = Math.hypot(...q), k = (wheel.rim_outer - .06) / r; return [q[0] * k, q[1] * k]; }; return [...P, c(P[P.length - 1]), c(P[0])];
}

const FRAG = /* glsl */`precision highp float; precision highp int; precision highp sampler2D;
in vec2 uv; layout(location = 0) out vec4 outColor;
uniform vec3 uEye; uniform mat3 uCam; uniform vec2 uJit; uniform float uMix, uPx, uGap;
uniform vec4 uPoly[${NE}]; uniform vec3 uBall; uniform vec2 uWc, uTurn, uSpoke, uOrg; uniform vec4 uRimR;       // rim inner, rim outer, half thickness, half spoke
uniform vec3 uHole[2]; uniform vec2 uPlate; uniform vec3 uLX[3], uLY[3], uLZ[3], uLC[3]; uniform vec4 uLA[3]; uniform mat3 uSky; uniform vec4 uStone; uniform vec3 uInSide, uInLow; uniform vec4 uW4, uW3; uniform vec2 uFlash;
uniform sampler2D uPath;
#ifndef LEVEL
#define LEVEL 1
#endif
#define NE ${NE}
#if LEVEL == 0
#define HI 300.
#define NV 1
#else
#define HI 2600.
#define NV 3
#endif
/*NOISE*/
/*LOOK*/
const float NR = ${N_RUBY.toFixed(3)}, NO = ${N_OIL.toFixed(3)}, PI = 3.14159265;
vec2 turn(vec2 v, vec2 cs) { return vec2(cs.x * v.x - cs.y * v.y, cs.y * v.x + cs.x * v.y); }
vec2 back(vec2 v, vec2 cs) { return vec2(cs.x * v.x + cs.y * v.y, -cs.y * v.x + cs.x * v.y); }
float half1(float x, float a2) { return x * inversesqrt(a2 + x * x); }
float slab(float p, float a, float a2) { return .5 * (half1(a - p, a2) + half1(a + p, a2)); }
vec3 redden(float mm) { vec3 c = texture(uPath, vec2(sqrt(clamp(mm / ${PATH_MAX.toFixed(1)}, 0., 1.)), .5)).rgb; return c * c; }
float fresnel(float ci, float n1, float n2) { float e = n1 / n2, s2 = e * e * (1. - ci * ci); if (s2 >= 1.) return 1.; float ct = sqrt(1. - s2), a = (n1 * ci - n2 * ct) / (n1 * ci + n2 * ct), b = (n1 * ct - n2 * ci) / (n1 * ct + n2 * ci); return .5 * (a * a + b * b); }

// ---- light. A lamp is a soft rectangle; dT, dB say how far the mirrored ray moves for one roughness of the surface along and across its grain
float card(vec3 r, vec3 dT, vec3 dB, vec3 X, vec3 Y, vec3 Z, vec2 a, float soft) {
  float dz = dot(r, Z), k = 1. / max(dz, .08); vec2 p = vec2(dot(r, X), dot(r, Y)) * k, jT = (vec2(dot(dT, X), dot(dT, Y)) - p * dot(dT, Z)) * k, jB = (vec2(dot(dB, X), dot(dB, Y)) - p * dot(dB, Z)) * k;
  float front = smoothstep(-.12, .12, dz + .5 * (abs(dot(dT, Z)) + abs(dot(dB, Z)))); if (front <= 0.) return 0.; vec2 v = jT * jT + jB * jB + soft * soft; return front * slab(p.x, a.x, v.x) * slab(p.y, a.y, v.y); }
vec3 lamps(vec3 p, vec3 r, vec3 dT, vec3 dB) { vec3 L = vec3(.004, .0035, .003), q = r + (p + vec3(uOrg, -.92)) / ${LIGHTS.reach.toFixed(1)}; for (int i = 0; i < 3; i++) L += uLC[i] * card(q, dT, dB, uLX[i], uLY[i], uLZ[i], uLA[i].xy, uLA[i].z); return L; }
float inside(vec2 p, vec3 H, float w) { return 1. - smoothstep(H.z - w, H.z + w, length(p - H.xy)); }
// the floor of the plate beside the opening: dabs of perlage, lit from the rim of the opening and otherwise dark
vec3 floorTone(vec2 q) { float d = length(q - uHole[0].xy) - uHole[0].z, e = length(q - uHole[1].xy) - uHole[1].z; return vec3(.0125, .0100, .0072) * (.8 + 4.2 * exp(-max(d, 0.) * 4.5) + 1.6 * exp(-max(e, 0.) * 5.)); }
vec3 cave(vec3 p, vec3 r, vec3 dT, vec3 dB) {
  float a = length(dT) + length(dB), up = smoothstep(-.05 - .35 * a, .05 + .35 * a, r.z); vec3 L = vec3(0.);
  if (up < 1.) { float rz = max(-r.z, .04), t1 = max(p.z - uPlate.x, 0.) / rz, t2 = max(p.z - uPlate.y, 0.) / rz, w1 = .004 + .42 * a * t1, w2 = .004 + .42 * a * t2; vec2 q1 = p.xy + r.xy * t1, q2 = p.xy + r.xy * t2;
    float a1 = inside(q1, uHole[0], w1), b1 = inside(q1, uHole[1], w1), o = max(a1 * inside(q2, uHole[0], w2), b1 * inside(q2, uHole[1], w2)), w = max(a1, b1), z = p.z + r.z * (t1 + t2) * .5;
    L += (1. - up) * (lamps(p, r, dT, dB) * o + max(w - o, 0.) * vec3(.24, .18, .105) * (.30 + .70 * smoothstep(uPlate.y, uPlate.x, z)) + (1. - w) * floorTone(q1)); }
  // overhead: undersides of bridges in the dark, the gilt rim, and the bench lamp through the gap beside it
  if (up > 0.) { float g = card(r, dT, dB, uSky[0], uSky[1], uSky[2], vec2(.50, .20), .10); L += up * (vec3(.020, .0165, .012) * (1. + .8 * r.y) + g * vec3(1.5, 1.32, 1.08) * .9); }
  // the light guide of the picture: a strip 2 mm long over the wheel (staging, assumed)
  { const vec3 G = vec3(-2.25, 3.4, .27), X = vec3(-.9973, 0., -.0735), Z = vec3(0., 1., 0.); vec3 Y = cross(Z, X), D = G - p; float d = D.y; if (d > .1) { vec3 s = D / d - Z; L += vec3(5.0, 4.0, 2.9) * card(r - s * r.y, dT, dB, X, Y, Z, vec2(.95, .16) / d, .03); } }
  // the ruby below glows red into everything that looks down at it
  if (r.y < 0. && p.y > .0002) { float t = -p.y / r.y, w = .002 + .45 * a * t; vec3 x = p + r * t; float s0 = smoothstep(-w, w, x.x) * (1. - smoothstep(uStone.x - w, uStone.x + w, abs(x.z))); L = mix(L, vec3(.085, .010, .014) * (1. + .9 * smoothstep(.17, -.17, x.z)), s0 * exp(-t * .9)); }
  return L; }
vec2 envBRDF(float a, float nv) { float r = sqrt(a); vec4 c = r * vec4(-1., -.0275, -.572, .022) + vec4(1., .0425, 1.04, -.04); float g = min(c.x * c.x, exp2(-9.28 * nv)) * c.x + c.y; return vec2(-1.04, 1.04) * g + c.zw; }
vec3 metal(vec3 p, vec3 n, vec3 t, float at, float ab, vec3 f0, vec3 V) {
  if (dot(n, V) < .03) n = normalize(n + V * (.04 - dot(n, V))); t = normalize(t - n * dot(t, n)); float nv = max(dot(n, V), .04); vec3 r = 2. * dot(n, V) * n - V, b = cross(n, t), dT = 2. * (dot(t, V) * n + nv * t) * at, dB = 2. * (dot(b, V) * n + nv * b) * ab;
  vec2 e = envBRDF(sqrt(at * ab), nv); return cave(p, r, dT, dB) * (f0 * e.x + e.y); }

// ---- the wheel. o, d in its own plane, turned so that the falling tooth points up the y axis
struct Hit { float t; vec3 n; int m; float j; };                            // m: 1 steel, 2 ruby, 3 oil, 4 floor, 5 wall of the opening, 6 brass, 7 pinion. j: which tooth, -1 rim and spokes
void tooth(vec2 o, vec2 d, float oz, float dz, float j, vec2 cs, inout Hit H, float tmin) {
  vec2 a = back(o, cs), e = back(d, cs), c = a - uBall.xy; float D = dot(e, e), b = dot(c, e); if (b * b < D * (dot(c, c) - uBall.z * uBall.z)) return;
  float zc = dz < 0. ? uRimR.z : -uRimR.z, tc = abs(dz) > 1e-6 ? (zc - oz) / dz : -1.; vec2 x = a + e * tc; bool in_ = false;
  for (int i = 0; i < NE; i++) { vec4 P = uPoly[i]; vec2 nn = vec2(P.w, -P.z); float dn = dot(nn, e);
    if (dn < 0.) { float s = dot(nn, P.xy - a) / dn; if (s > tmin && s < H.t && abs(oz + dz * s) < uRimR.z) { vec2 y = a + e * s - P.xy; float u = dot(y, P.zw); if (u >= 0. && u <= dot(P.zw, P.zw)) { H.t = s; H.n = vec3(turn(normalize(nn), cs), 0.); H.m = 1; H.j = j; } } }
    if ((P.y > x.y) != (P.y + P.w > x.y) && x.x < P.x + P.z * (x.y - P.y) / P.w) in_ = !in_; }
  if (in_ && tc > tmin && tc < H.t) { H.t = tc; H.n = vec3(0., 0., sign(zc)); H.m = 1; H.j = j; } }
void rim(vec2 o, vec2 d, float oz, float dz, inout Hit H, float tmin) {
  float D = dot(d, d), b = dot(o, d), zc = dz < 0. ? uRimR.z : -uRimR.z, c = dot(o, o), q;
  if (abs(dz) > 1e-6) { float t = (zc - oz) / dz; vec2 x = o + d * t; float r = length(x); vec2 s = abs(turn(x, uSpoke)); if (t > tmin && t < H.t && r < uRimR.y && (r > uRimR.x || r < .53 || min(s.x, s.y) < uRimR.w)) { H.t = t; H.n = vec3(0., 0., sign(zc)); H.m = 1; H.j = -1.; } }
  q = b * b - D * (c - uRimR.y * uRimR.y); if (q > 0.) { float t = (-b - sqrt(q)) / D; if (t > tmin && t < H.t && abs(oz + dz * t) < uRimR.z) { H.t = t; H.n = vec3((o + d * t) / uRimR.y, 0.); H.m = 1; H.j = -1.; } }
  q = b * b - D * (c - uRimR.x * uRimR.x); if (q > 0.) { float t = (-b + sqrt(q)) / D; vec2 x = o + d * t, s = abs(turn(x, uSpoke)); if (t > tmin && t < H.t && abs(oz + dz * t) < uRimR.z && min(s.x, s.y) > uRimR.w) { H.t = t; H.n = vec3(-x / uRimR.x, 0.); H.m = 1; H.j = -1.; } }
  vec2 so = turn(o, uSpoke), sd = turn(d, uSpoke); for (int i = 0; i < 4; i++) { float g = i < 2 ? 1. : -1.; bool h = (i & 1) == 0; float od = h ? so.x : so.y, dd = h ? sd.x : sd.y; if (dd * g < 0.) { float t = (g * uRimR.w - od) / dd; vec2 x = so + sd * t; float l = abs(h ? x.y : x.x); if (t > tmin && t < H.t && l > .5 && l < uRimR.x && abs(oz + dz * t) < uRimR.z) { H.t = t; H.n = vec3(back(h ? vec2(g, 0.) : vec2(0., g), uSpoke), 0.); H.m = 1; H.j = -1.; } } } }
vec2 teethAt(float j) { float a = j * .41887902; return vec2(cos(a), sin(a)); }
void wheel(vec3 o, vec3 d, int n, inout Hit H, float tmin) {
  vec2 a = turn(o.xy - uWc, uTurn), e = turn(d.xy, uTurn); vec3 keep = H.n; float t0 = H.t;
  if (abs(d.z) < 1e-6 || true) { for (int j = 0; j < n; j++) tooth(a, e, o.z, d.z, float(j), teethAt(float(j)), H, tmin); rim(a, e, o.z, d.z, H, tmin); }
  if (H.t < t0) H.n.xy = back(H.n.xy, uTurn); else H.n = keep; }

// ---- the oil bead: a paraboloid lying on the ruby, flattened by the tooth
vec4 beadShape() { float sq = 1. - smoothstep(0., .010, uGap); return vec4(.054, .030 * (1. + .28 * sq), .095 * (1. + .28 * sq), .009 * (1. - .35 * sq)); }
float bead(vec3 o, vec3 d, out vec3 n) {
  vec4 B = beadShape(); vec3 k = vec3(B.w / (B.y * B.y), 0., B.w / (B.z * B.z)), c = o - vec3(B.x, 0., 0.); float A = k.x * d.x * d.x + k.z * d.z * d.z, b = .5 * d.y + k.x * c.x * d.x + k.z * c.z * d.z, C = c.y - B.w + k.x * c.x * c.x + k.z * c.z * c.z, q = b * b - A * C; n = vec3(0., 1., 0.); if (q < 0.) return -1.;
  float t = A > 1e-9 ? (-b - sqrt(q)) / A : -C / (2. * b); vec3 x = c + d * t; if (t < 1e-5 || x.y < 0.) return -1.; n = normalize(vec3(2. * k.x * x.x, 1., 2. * k.z * x.z)); return t; }

// ---- the stone: a prism. x: half width across, y: depth, z: length, w: how far the impulse face runs back over its depth
float stone(vec3 o, vec3 d, out vec3 n) {           // from outside; the first face met
  float lo = 1e-6, hi = 1e3; n = vec3(0.); vec3 inn = normalize(vec3(-uStone.y, -uStone.w, 0.));      // outward normal of the impulse face
  for (int i = 0; i < 6; i++) { vec3 m = i == 0 ? vec3(0., 1., 0.) : i == 1 ? vec3(0., -1., 0.) : i == 2 ? vec3(0., 0., 1.) : i == 3 ? vec3(0., 0., -1.) : i == 4 ? inn : vec3(1., 0., 0.); float w = i == 0 || i == 4 ? 0. : i == 1 ? uStone.y : i < 4 ? uStone.x : uStone.z, dn = dot(m, d), on = w - dot(m, o);
    if (abs(dn) < 1e-9) { if (on < 0.) return -1.; continue; } float t = on / dn; if (dn < 0.) { if (t > lo) { lo = t; n = m; } } else hi = min(hi, t); }
  return lo < hi && dot(n, n) > .5 ? lo : -1.; }
vec3 ember(vec3 q) { float a = smoothstep(uStone.x, -uStone.x, q.z), c = smoothstep(.55, .0, q.x); return .20 * uInSide * exp(-max(uStone.x + q.z, 0.) / .10) + .17 * uInLow * exp(-max(uStone.y + q.y, 0.) / .12) * (.10 + .90 * a * a) * (.25 + .75 * c) + vec3(.004, .003, .0025); }

Hit world(vec3 o, vec3 d, int teeth, float tmin) {
  Hit H = Hit(1e3, vec3(0.), 0, -1.); wheel(o, d, teeth, H, tmin);
  if (d.z < 0.) { float t = (uPlate.x - o.z) / d.z; vec2 q = o.xy + d.xy * t; bool A = length(q - uHole[0].xy) < uHole[0].z, B = length(q - uHole[1].xy) < uHole[1].z;
    if (t > tmin && t < H.t && !A && !B) { H.t = t; H.n = vec3(0., 0., 1.); H.m = 4; }
    else if (t < H.t && (A || B)) { vec3 h = A ? uHole[0] : uHole[1]; vec2 c = o.xy - h.xy; float D = dot(d.xy, d.xy), b = dot(c, d.xy), s = (-b + sqrt(max(b * b - D * (dot(c, c) - h.z * h.z), 0.))) / D, z = o.z + d.z * s; if (s > tmin && s < H.t && z > uPlate.y && z < uPlate.x) { H.t = s; H.n = vec3(-(c + d.xy * s) / h.z, 0.); H.m = 5; } else if (z <= uPlate.y) H.m = H.t < 1e2 ? H.m : 0; } }
  // the brass behind: the fourth wheel over the plate, the third wheel edge on, and the two pinions
  if (d.z > 0.) { float t = (uW4.z - o.z) / d.z; vec2 q = o.xy + d.xy * t - uW4.xy; float r = length(q), a = atan(q.y, q.x); vec2 sp = abs(turn(q, vec2(.92, .39))); float edge = 3.84 + .33 * smoothstep(-.35, .35, cos(a * 70.)); if (t > tmin && t < H.t && r < edge && (r > 3.15 || min(sp.x, sp.y) < .28 || r < .9)) { H.t = t; H.n = vec3(0., 0., -1.); H.m = 6; H.j = r; } }
  for (int i = 0; i < 4; i++) { vec2 c = i == 0 ? uW4.xy : i == 1 ? uW3.xy : i == 2 ? uWc : uW4.xy; float R = i == 0 ? 4.17 : i == 1 ? 4.27 : i == 2 ? .46 : .61, z0 = i == 0 ? uW4.z : i == 1 ? uW3.z : -.90, z1 = i == 0 ? uW4.w : i == 1 ? uW3.w : 2.4; vec2 q = o.xy - c; float D = dot(d.xy, d.xy), b = dot(q, d.xy), k = b * b - D * (dot(q, q) - R * R); if (k <= 0.) continue;
    float t = (-b - sqrt(k)) / D, z = o.z + d.z * t; if (t > tmin && t < H.t && z > z0 && z < z1) { H.t = t; H.n = vec3((q + d.xy * t) / R, 0.); H.m = i < 2 ? 6 : 7; H.j = i == 0 ? 70. : i == 1 ? 60. : i == 2 ? 7. : 8.; } }
  return H; }

vec3 lookAt(Hit H, vec3 o, vec3 d, float fp, bool fine) {          // light that comes back along the ray from what it met
  vec3 p = o + d * H.t, V = -d; const vec3 STEEL = vec3(.56, .565, .575);
  if (H.m == 1) {
    vec2 w = turn(p.xy - uWc, uTurn), er = normalize(w); vec3 rad = vec3(back(er, uTurn), 0.), n = H.n; float var = 0., R = length(w), lit = 0., far = H.j > .5 ? .5 : 1.;
    if (abs(n.z) > .5) {
      vec2 sl = vec2(0.); vec3 b = cross(n, rad); 
      if (fine) { float th = atan(w.x, w.y) * R; sl.y = marks(vec2(th, R), 16., HI, .026, 60., fp, var); sl.x = vn(vec2(th * 30., R * 6.)) * .012;
        // the edge: a narrow polished bevel that carries one line of light
        float ed = H.j < 0. ? min(abs(R - uRimR.y), abs(R - uRimR.x)) : 1e3; vec2 en = H.j < 0. ? (abs(R - uRimR.y) < abs(R - uRimR.x) ? er : -er) : vec2(0.);
        if (H.j >= 0.) { vec2 cs = teethAt(H.j), q = back(w, cs); for (int i = 0; i < NE - 3; i++) { vec4 P = uPoly[i]; vec2 y = q - P.xy; float u = clamp(dot(y, P.zw) / dot(P.zw, P.zw), 0., 1.); y -= P.zw * u; float l = length(y); if (l < ed) { ed = l; en = turn(normalize(vec2(P.w, -P.z)), cs); } } }
        float bw = max(.0030, fp * .7); lit = 1. - smoothstep(bw * .5, bw, ed); }
      n = normalize(n - rad * sl.x - b * sl.y); vec3 c = metal(p, n, rad, .13, sqrt(.13 * .13 + 2. * var), STEEL, V); return far * (c + lit * (c * .55 + vec3(.030, .027, .022))); }
    vec3 t = vec3(0., 0., 1.), b = cross(n, t); if (fine) { float s = marks(vec2(dot(p, b), p.z), 30., HI, .016, 60., fp, var); float ez = uRimR.z - abs(p.z), k = 1. - smoothstep(.0018, .0032, ez); n = normalize(n - b * s); lit = k; }
    vec3 c = metal(p, n, t, .20, sqrt(.24 * .24 + 2. * var), STEEL, V); return far * (c + lit * (c * .5 + vec3(.022, .020, .016))); }
  if (H.m == 4) { vec3 L = floorTone(p.xy); if (fine) { vec2 c = p.xy / .62, g = floor(c); c.x += .5 * mod(g.y, 2.); vec2 f = fract(c) - .5; float r = length(f); L *= .86 + .10 * vn(vec2(r * 60., g.x * 7. + g.y)) + .20 * smoothstep(.55, .42, r) * f.y; } return L * 1.15; }
  if (H.m == 5) { vec3 n = H.n; float var = 0., th = atan(n.y, n.x) * uHole[0].z; float s = marks(vec2(th, p.z), 5., HI, .014, 60., fp, var); n = normalize(n + cross(n, vec3(0., 0., 1.)) * s); return metal(p, n, vec3(0., 0., 1.), .16, sqrt(.26 * .26 + 2. * var), vec3(.665, .64, .60), V) * 1.3 + vec3(.050, .042, .030); }
  if (H.m == 6) { if (H.j > 20.) { float a = atan(H.n.y, H.n.x) * H.j, k = smoothstep(-.4, .4, cos(a)); return vec3(.90, .60, .25) * (.006 + .016 * k + .030 * pow(.5 + .5 * sin(a), 8.)); }
    return vec3(.90, .62, .27) * (.012 + .014 * smoothstep(3.1, 4.1, H.j) + .010 * vn(p.xy * 2.)) ; }
  if (H.m == 7) { float a = atan(H.n.y, H.n.x) * H.j, c = cos(a); vec2 q = H.n.xy; float g = a / H.j - sin(a) * .22; vec3 n = normalize(vec3(cos(g), sin(g), 0.)); return metal(p, n, vec3(0., 0., 1.), .05, .16, STEEL, V) * (.25 + .75 * smoothstep(-.7, .4, c)); }
  return lamps(p, d, vec3(.004), vec3(.004)); }

vec3 beyond(vec3 o, vec3 d, float fp) { Hit H = world(o, d, 2, 2e-5); return lookAt(H, o, d, fp, false); }
vec3 within(vec3 p, vec3 d, float fp) {         // light from inside the stone, seen from p along d
  vec3 L = vec3(0.); float W = 1., path = 0., flare = 1. + uFlash.x; vec3 inn = normalize(vec3(-uStone.y, -uStone.w, 0.));
  for (int k = 0; k < (LEVEL == 0 ? 2 : 4); k++) {
    float t = 1e3; vec3 m = vec3(0.); int id = 0; for (int i = 0; i < 6; i++) { vec3 a = i == 0 ? vec3(0., 1., 0.) : i == 1 ? vec3(0., -1., 0.) : i == 2 ? vec3(0., 0., 1.) : i == 3 ? vec3(0., 0., -1.) : i == 4 ? inn : vec3(1., 0., 0.); float w = i == 0 || i == 4 ? 0. : i == 1 ? uStone.y : i < 4 ? uStone.x : uStone.z, dn = dot(a, d); if (dn > 1e-6) { float s = (w - dot(a, p)) / dn; if (s > 1e-6 && s < t) { t = s; m = a; id = i; } } } if (t > 50.) break;
    for (int j = 0; j < NV; j++) { float u = (float(j) + .5) / float(NV); vec3 q = p + d * t * u; float cloud = 1. + .45 * vn(q.xy * 11. + q.z * 6.) + .07 * sin(length(q.xy - vec2(5., 3.)) * 170.); L += W * flare * 2.25 / float(NV) * t * cloud * ember(q) * redden((path + t * u) * 1.7 + .10); }
    p += d * t; path += t; bool worked = id == 0 || id == 4;
    if (!worked) { vec2 g = id < 2 ? p.xz : p.xy; float gr = 1. + (.12 * vn(g * 120.) + .10 * vn(g * 330.)) * smoothstep(.02, .002, fp); L += W * flare * redden(path * 1.9 + .07) * ember(p) * gr * .62; break; }
    float F = fresnel(dot(d, m), NR, 1.); if (F < .999) L += W * (1. - F) * redden(path * 1.6) * floorTone(p.xy) * 1.5; W *= F; d = reflect(d, m); if (W < .03) break; }
  return L; }
vec3 ruby(vec3 p, vec3 n, vec3 d, float fp) {
  bool worked = n.y > .9 || n.x < -.5; vec3 V = -d;
  if (!worked) { float gr = 1. + (.25 * vn(p.xy * 90.) + .2 * vn(p.xy * 240. + p.z * 240.)); return redden(.16) * ember(p) * gr * (1. + uFlash.x) * .9 + .05 * cave(p + n * 1e-4, reflect(d, n), vec3(.5), vec3(.5)); }
  float var = 0.; vec2 q = n.y > .9 ? p.xz : p.yz; vec3 t = n.y > .9 ? vec3(1., 0., 0.) : vec3(0., 1., 0.); vec2 sl = vec2(marks(q * mat2(.94, .34, -.34, .94), 30., HI, .0024, 260., fp, var), 0.);   // strokes of the last lap
  float ed = n.y > .9 ? min(p.x, uStone.x - abs(p.z)) : 1.; vec3 en = p.x < uStone.x - abs(p.z) ? vec3(-1., 0., 0.) : vec3(0., 0., sign(p.z)); float rr = max(.0028, fp), rn = clamp(1. - ed / rr, 0., 1.);     // a hair of rounding on every edge
  vec3 N = normalize(n + t * sl.x + vec3(0., 0., 1.) * sl.x * .4 + en * rn * rn * .9); if (dot(N, V) < .01) N = normalize(N + V * (.02 - dot(N, V))); float F = fresnel(dot(N, V), 1., NR); vec3 r = reflect(d, N); if (dot(r, n) < .001) r = normalize(r + n * (.002 - dot(r, n)));
  return F * beyond(p + n * 2e-5, r, fp) + (1. - F) * within(p, refract(d, N, 1. / NR), fp); }
vec3 oil(vec3 p, vec3 n, vec3 d, float fp) {
  float F = fresnel(max(dot(n, -d), 0.), 1., NO); vec3 L = F * beyond(p, reflect(d, n), fp), e = refract(d, n, 1. / NO); float t = p.y / max(-e.y, .05); vec3 q = p + e * t; q.y = 0.; vec3 up = vec3(0., 1., 0.); float c = max(-e.y, 0.), F2 = fresnel(c, NO, NR); vec3 tint = exp(-vec3(.6, 1.6, 5.) * t * 2.);
  vec3 r = reflect(e, up), n2; float hb = max(beadShape().w - q.y, 0.); vec3 x = q + r * hb; vec4 B = beadShape(); n2 = normalize(vec3(2. * B.w / (B.y * B.y) * (x.x - B.x), 1., 2. * B.w / (B.z * B.z) * x.z)); vec3 o2 = refract(r, -n2, NO); if (dot(o2, o2) > .5) L += (1. - F) * F2 * tint * tint * cave(x, o2, vec3(.01), vec3(.01));
  return L + (1. - F) * (1. - F2) * tint * within(q, refract(e, up, NO / NR), fp); }

void main() {
  vec3 d = normalize(uCam * vec3(uv * 2. - 1. + uJit, 1.)), o = uEye, n, nb; Hit H = world(o, d, LEVEL == 0 ? 3 : 4, 1e-4); float ts = stone(o, d, n), tb = bead(o, d, nb); vec3 c;
  if (tb > 0. && tb < H.t && (ts < 0. || tb < ts + .02)) c = oil(o + d * tb, nb, d, tb * uPx);
  else if (ts > 0. && ts < H.t) c = ruby(o + d * ts, n, d, ts * uPx / sqrt(max(-dot(n, d), .06)));
  else c = lookAt(H, o, d, min(H.t, 50.) * uPx / sqrt(max(abs(dot(H.n, d)), .08)), true);
  outColor = vec4(c, 1.); }`;

const VERT = 'precision highp float; in vec3 position; out vec2 uv; void main() { uv = position.xy * .5 + .5; gl_Position = vec4(position.xy, 0., 1.); }';
const SHOW = `precision highp float; precision highp int; in vec2 uv; layout(location = 0) out vec4 o; uniform sampler2D uTex; uniform float uMix, uExp; ${LOOK_GLSL}
void main() { vec3 c = texture(uTex, uv).rgb * uExp; float p = max(c.r, max(c.g, c.b)); const float s = .70; if (p > s) { float n = 1. - (1. - s) * (1. - s) / (p + 1. - 2. * s); c *= n / p; c = mix(vec3(n), c, 1. / (.12 * (p - n) + 1.)); } o = vec4(watchSRGB(max(c, vec3(0.))), uMix); }`;
const BLEND = 'precision highp float; in vec2 uv; layout(location = 0) out vec4 o; uniform sampler2D uTex; uniform float uMix; void main() { o = vec4(texture(uTex, uv).rgb, uMix); }';

export function createFathom({ geometry, level = 1, scale = level === 0 ? .5 : 1 }) {
  const X = geometry.escapement, Y = geometry.layout, W = X.escape_wheel, S = X.stones.entry, at = Y.arbors, A0 = Y.escapement_frame.angle_rad, O = Y.escapement_frame.origin, zE = Y.escape_plane_z, step = 2 * Math.PI / W.teeth;
  const V2 = () => new THREE.Vector2(), V3 = () => new THREE.Vector3(), V4 = () => new THREE.Vector4(), P = toothOutline(W), area = P.reduce((s, p, i) => { const q = P[(i + 1) % P.length]; return s + p[0] * q[1] - p[1] * q[0]; }, 0); if (area < 0) P.reverse();       // walked anticlockwise, so (dy, -dx) points out
  // the bevel loop skips the last three edges: they must be the hidden ones inside the rim
  { let k = P.findIndex((p, i) => Math.hypot(...p) < W.rim_outer - .03 && Math.hypot(...P[(i + 1) % P.length]) < W.rim_outer - .03); if (k >= 0) { k = (k + 2) % P.length; P.push(...P.splice(0, k)); } }
  while (P.length < NE) P.push(P[P.length - 1].slice());
  const poly = P.map((p, i) => { const q = P[(i + 1) % NE]; return new THREE.Vector4(p[0], p[1], q[0] - p[0] || 1e-9, q[1] - p[1] || 1e-9); }), cx = P.reduce((s, p) => s + p[0], 0) / NE, cy = P.reduce((s, p) => s + p[1], 0) / NE;
  const K = S.locking_corner, T = S.locking_face[1], tl = Math.hypot(T[0] - K[0], T[1] - K[1]), td = [(T[0] - K[0]) / tl, (T[1] - K[1]) / tl], nd = S.normal_locking, D = S.letoff_corner, rel = [D[0] - K[0], D[1] - K[1]], low = -(rel[0] * nd[0] + rel[1] * nd[1]), run = -(rel[0] * td[0] + rel[1] * td[1]);
  const wr = W.windows ? Math.max(...W.windows[0].map(p => Math.hypot(...p))) : W.rim_outer - .19, spoke = W.windows ? Math.min(...W.windows[1].map(p => Math.min(Math.abs(p[0]), Math.abs(p[1])))) : .14, light = describeLights();
  const U = { uEye: { value: V3() }, uCam: { value: new THREE.Matrix3() }, uJit: { value: V2() }, uMix: { value: 1 }, uPx: { value: .001 }, uGap: { value: 1 }, uPoly: { value: poly }, uBall: { value: new THREE.Vector3(cx, cy, Math.max(...P.map(p => Math.hypot(p[0] - cx, p[1] - cy))) + .002) }, uWc: { value: V2() }, uTurn: { value: V2() }, uSpoke: { value: V2() }, uOrg: { value: V2() },
    uRimR: { value: new THREE.Vector4(wr, W.rim_outer, W.thickness / 2, spoke) }, uHole: { value: [V3(), V3()] }, uPlate: { value: new THREE.Vector2(-.42, Y.dial_z - zE) }, uLX: { value: [V3(), V3(), V3()] }, uLY: { value: [V3(), V3(), V3()] }, uLZ: { value: [V3(), V3(), V3()] }, uLC: { value: [V3(), V3(), V3()] }, uLA: { value: [V4(), V4(), V4()] }, uSky: { value: new THREE.Matrix3() },
    uStone: { value: new THREE.Vector4(S.thickness / 2, low, 1.22, run) }, uInSide: { value: V3() }, uInLow: { value: V3() }, uW4: { value: V4() }, uW3: { value: V4() }, uFlash: { value: V2() }, uPath: { value: rubyTexture() } };
  const raw = (f, u, o = {}) => new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VERT, fragmentShader: f, uniforms: u, depthTest: false, depthWrite: false, ...o });
  const trace = raw(FRAG.replace('/*NOISE*/', NOISE_GLSL).replace('/*LOOK*/', ''), U, { defines: { LEVEL: level } }), tri = new THREE.BufferGeometry(); tri.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
  const show = raw(SHOW, { uTex: { value: null }, uMix: { value: 1 }, uExp: { value: 3.2 } }, { transparent: true }), blend = raw(BLEND, { uTex: { value: null }, uMix: { value: 1 } }, { transparent: true });
  const mesh = new THREE.Mesh(tri, trace), scene = new THREE.Scene(), flat = new THREE.Camera(); mesh.frustumCulled = false; scene.add(mesh); let one = null, sum = null, n = 0, was = ''; const size = V2(), m = new THREE.Matrix4(), q = V3(), e = m.elements; void STUDIO_GLSL; void SHARED; void e;
  const target = (w, h) => new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false }), halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
  const F = { uniforms: U, exposure: show.uniforms.uExp, ms: 0,
    // the poses: everything is brought into the frame of the ruby
    pose({ phi = 0, psi = 0, landing } = {}) {
      const a = A0 + phi, c = Math.cos(a), s = Math.sin(a), R = v => [c * v[0] - s * v[1], s * v[0] + c * v[1]], t = R(td), u = R(nd), k = R(K); F.t = t; F.n = u; F.k = [k[0] + O[0], k[1] + O[1]]; const to = p => [(p[0] - F.k[0]) * t[0] + (p[1] - F.k[1]) * t[1], (p[0] - F.k[0]) * u[0] + (p[1] - F.k[1]) * u[1]], dir = v => [v[0] * t[0] + v[1] * t[1], v[0] * u[0] + v[1] * u[1], v[2] || 0];
      const wc = to(at.escape), beta = Math.atan2(t[1], t[0]); let best = null; for (let i = 0; i < W.teeth; i++) { const g = A0 + psi + i * step, x = to([at.escape[0] + Math.cos(g) * W.toe[0] - Math.sin(g) * W.toe[1], at.escape[1] + Math.sin(g) * W.toe[0] + Math.cos(g) * W.toe[1]]), d = Math.hypot(x[0] - .06, x[1]); if (!best || d < best.d) best = { d, i, x, g }; }
      F.toe = best.x; U.uWc.value.set(...wc); const r = beta - best.g; U.uTurn.value.set(Math.cos(r), Math.sin(r)); const sp = best.i * step; U.uSpoke.value.set(Math.cos(sp), Math.sin(sp)); U.uGap.value = Math.max(landing && landing.gap != null ? landing.gap : best.x[0] > -.005 ? best.x[1] : 1, 0);
      const on = landing && landing.since >= 0 ? landing.energy_J * 1e6 / .126 : 0; U.uFlash.value.set(on ? 1.8 * Math.min(on, 2) * Math.exp(-landing.since / .0009) : 0, 0);          // the flare is the sound of the landing made visible; no light is born there
      [[-7.619, -4.900, .8997], [-9.669, -7.300, .6996]].forEach((h, i) => { const x = to(h); U.uHole.value[i].set(x[0], x[1], h[2]); }); U.uOrg.value.set(F.k[0] * t[0] + F.k[1] * t[1], F.k[0] * u[0] + F.k[1] * u[1]);
      U.uInSide.value.set(0, 0, 0); U.uInLow.value.set(0, 0, 0); UNDER.forEach((name, i) => { const b = light.boxes.find(q => q.name === name); if (!b) return; U.uLX.value[i].set(...dir(b.X)); U.uLY.value[i].set(...dir(b.Y)); U.uLZ.value[i].set(...dir(b.Z)); U.uLC.value[i].set(...b.rgb); U.uLA.value[i].set(b.half[0], b.half[1], b.soft, 0); const sr = 4 * (b.half[0] + b.soft * .5) * (b.half[1] + b.soft * .5) / Math.PI, z = U.uLZ.value[i]; q.set(...b.rgb); U.uInSide.value.addScaledVector(q, sr * Math.max(-z.z, 0)); U.uInLow.value.addScaledVector(q, sr * Math.max(-z.y, 0)); });
      { const b = light.boxes.find(q => q.name === 'lamp'), x = dir(b.X), y = dir(b.Y), z = dir(b.Z); U.uSky.value.set(x[0], y[0], z[0], x[1], y[1], z[1], x[2], y[2], z[2]); }
      const f4 = to(at.fourth), f3 = to(at.third); U.uW4.value.set(f4[0], f4[1], -.123 - zE, .173 - zE); U.uW3.value.set(f3[0], f3[1], -1.222 - zE, -.927 - zE); },
    view(camera, h, root) { camera.updateMatrixWorld(); m.copy(camera.matrixWorld); if (root) m.premultiply(new THREE.Matrix4().copy(root.matrixWorld).invert()); const g = m.elements, y = Math.tan(camera.fov * Math.PI / 360) / (camera.zoom || 1), x = y * camera.aspect, L = i => { const v = [g[4 * i], g[4 * i + 1], g[4 * i + 2]]; return [v[0] * F.t[0] + v[1] * F.t[1], v[0] * F.n[0] + v[1] * F.n[1], v[2]]; }, r = L(0), u = L(1), b = L(2);
      const p = [g[12] - F.k[0], g[13] - F.k[1], g[14] - zE]; U.uEye.value.set(p[0] * F.t[0] + p[1] * F.t[1], p[0] * F.n[0] + p[1] * F.n[1], p[2]); U.uCam.value.set(r[0] * x, u[0] * y, -b[0], r[1] * x, u[1] * y, -b[1], r[2] * x, u[2] * y, -b[2]); U.uPx.value = 2 * y / h; },
    // One traced frame is laid into a running mean, each with its own small shift, so edges and fine strokes settle while time is slow.
    render(renderer, camera, { mix = 1, phi, psi, landing, root, keep = 8 } = {}) {
      if (mix <= 0) { n = 0; return; } const old = renderer.getRenderTarget(), auto = renderer.autoClear; renderer.getDrawingBufferSize(size); if (old) size.set(old.width, old.height); const w = Math.max(1, Math.round(size.x * scale)), h = Math.max(1, Math.round(size.y * scale));
      if (!one || one.width !== w || one.height !== h) { one?.dispose(); sum?.dispose(); one = target(w, h); sum = target(w, h); n = 0; } F.pose({ phi, psi, landing }); F.view(camera, h, root); const key = [...m.elements].map(v => v.toFixed(5)).join(); if (key !== was) { was = key; n = 0; } n++;
      U.uJit.value.set((halton(n % 16 + 1, 2) - .5) * 2 / w, (halton(n % 16 + 1, 3) - .5) * 2 / h); renderer.autoClear = false; const pass = (mat, to) => { mesh.material = mat; renderer.setRenderTarget(to); renderer.render(scene, flat); };
      pass(trace, one); blend.uniforms.uTex.value = one.texture; blend.uniforms.uMix.value = 1 / Math.min(n, keep); pass(blend, sum); show.uniforms.uTex.value = sum.texture; show.uniforms.uMix.value = Math.min(mix, 1); pass(show, old); renderer.autoClear = auto; },
    dispose() { one?.dispose(); sum?.dispose(); trace.dispose(); show.dispose(); blend.dispose(); tri.dispose(); } };
  return F;
}
