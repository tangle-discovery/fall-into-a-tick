// Ruby, oil and shellac.
//
// The pallet stone is traced, not painted. The mesh gives its planes; every pixel sends one ray into the convex prism,
// follows it through the inner reflections with the exact Fresnel split at each face, and counts the path. Colour comes
// from the path alone: the absorption of chromium in corundum (bands near 410 and 555 nm) summed over the spectrum.
// n = 1.762 at 589 nm (Malitson 1962, ordinary ray). The strength of the bands is assumed: watch ruby is dyed far
// deeper than laser ruby, and it is set so that a 0.34 mm stone has the colour it has in macro photographs.
//
// Importing this file teaches makeMaterial the finishes 'ruby', 'oil' and 'shellac'.
//   const m = makeMaterial('ruby', { part: 'pallet_stone_entry', level });
//   m.userData.oil({ amount: 1, age: 0, touch: [x, y], pull: 0..1 })   // touch: where steel meets the stone, mesh frame, mm
import * as THREE from 'three';
import { SHARED, cmf, xyz2rgb, describeLights } from './studio.js';
import { register, assemble, VERT, filmTexture } from './materials.js';

export const ready = true;
export const N_RUBY = 1.762, N_OIL = 1.47;      // 9415 and most watch oils: 1.45 to 1.49, assumed
const BAND = 5.2;                               // absorption at the peak of the green band, per mm, assumed (see above)

let pathTex = null;
export const PATH_MAX = 4;                      // mm
export function rubyColour(mm) {                // linear sRGB seen through mm of ruby in white light
  let X = 0, Y = 0, Z = 0, wx = 0, wy = 0, wz = 0;
  for (let l = 400; l <= 720; l += 10) {
    const g = (m, s, r = s) => Math.exp(-0.5 * ((l - m) / (l < m ? s : r)) ** 2), a = BAND * (1.10 * g(408, 26, 34) + 1.0 * g(554, 38, 26) + 0.012), T = Math.exp(-a * mm), c = cmf(l);
    X += T * c[0]; Y += T * c[1]; Z += T * c[2]; wx += c[0]; wy += c[1]; wz += c[2];
  }
  return xyz2rgb(X / wx * 0.9505, Y / wy, Z / wz * 1.0890).map(v => Math.max(v, 0));
}
export function rubyTexture() {
  if (pathTex) return pathTex; const W = 256, a = new Uint8Array(W * 4);
  for (let i = 0; i < W; i++) { const u = i / (W - 1), c = rubyColour(u * u * PATH_MAX); for (let k = 0; k < 3; k++) a[4 * i + k] = Math.round(255 * Math.sqrt(Math.min(c[k], 1))); a[4 * i + 3] = 255; }
  pathTex = new THREE.DataTexture(a, W, 1); pathTex.minFilter = pathTex.magFilter = THREE.LinearFilter; pathTex.needsUpdate = true; return pathTex;
}

// The planes of a convex mesh: triangles gathered by normal, largest first. Small chamfers are dropped; the shader rounds edges itself.
export function planesOf(geometry, max = 8) {
  const P = geometry.attributes.position, I = geometry.index, n = I ? I.count : P.count, L = [], a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), N = new THREE.Vector3();
  for (let k = 0; k < n; k += 3) {
    const g = j => I ? I.getX(k + j) : k + j; a.fromBufferAttribute(P, g(0)); b.fromBufferAttribute(P, g(1)).sub(a); c.fromBufferAttribute(P, g(2)).sub(a);
    N.crossVectors(b, c); const A = N.length() / 2; if (A < 1e-9) continue; N.divideScalar(2 * A); const d = N.dot(a);
    const hit = L.find(p => p.n.dot(N) > .9995 && Math.abs(p.d - d) < .004); if (hit) hit.A += A; else L.push({ n: N.clone(), d, A });
  }
  L.sort((p, q) => q.A - p.A); const top = L[0]?.A || 1; return L.filter(p => p.A > top * .02).slice(0, max);
}
// The impulse face: of the two short sides, the one that is not square to the length.
function impulseOf(L) {
  const s = L.filter(p => Math.abs(p.n.z) < .2); if (s.length < 4) return s[0] || L[0]; const len = s[0].n, dir = new THREE.Vector3(-len.y, len.x, 0);
  return s.slice().sort((p, q) => q.A - p.A).slice(2).sort((p, q) => Math.abs(p.n.dot(dir)) - Math.abs(q.n.dot(dir)))[0];
}

const HEAD = /* glsl */`
precision highp float; precision highp int; precision highp sampler2D;
uniform vec3 cameraPosition;
in vec3 vP, vN, vW; flat in mat3 vM;
layout(location = 0) out vec4 outColor;
/*STUDIO*/
/*NOISE*/
/*SHADE*/
/*LOOK*/
uniform sampler2D uPath; uniform vec4 uGeo; uniform vec4 uOil; uniform vec4 uTouch;   // uOil: amount, age 0..1, contact slope, fluorescence
const float NR = ${N_RUBY.toFixed(3)}, NO = ${N_OIL.toFixed(3)};
vec3 redden(float mm) { vec3 c = texture(uPath, vec2(sqrt(clamp(mm / ${PATH_MAX.toFixed(1)}, 0., 1.)), .5)).rgb; return c * c; }
float fresnel(float ci, float n1, float n2) {          // exact, mean of both polarisations; 1 beyond the critical angle
  float e = n1 / n2, s2 = e * e * (1. - ci * ci); if (s2 >= 1.) return 1.; float ct = sqrt(1. - s2);
  float a = (n1 * ci - n2 * ct) / (n1 * ci + n2 * ct), b = (n1 * ct - n2 * ci) / (n1 * ct + n2 * ci); return .5 * (a * a + b * b); }
vec3 around(vec3 wp, vec3 r, float a) {                // the room or the roof, world direction in
  vec3 L = vec3(0.), x = normalize(abs(r.z) < .9 ? cross(r, vec3(0, 0, 1)) : cross(r, vec3(1, 0, 0))), y = cross(r, x);
  if (uDeep < 1.) L += (1. - uDeep) * roomSpec(uRoom * wp, uRoom * r, uRoom * x * a * 2., uRoom * y * a * 2.);
  if (uDeep > 0.) L += uDeep * roofSpec(uRoom * wp, uRoom * r, uRoom * x * a * 2., uRoom * y * a * 2.); return L; }
vec3 around2(vec3 wp, vec3 r, float a, float open) {   // the same with the neighbours in it
  vec3 P = (uToMove * vec4(wp, 1.)).xyz, R = mat3(uToMove) * r; float close = uDeep * (1. - smoothstep(.25, .8, length(cameraPosition - wp)));
  if (close > 0.) { vec3 n; float t = toothHit(P, R, n); if (t > 0.) return toothLook(P + R * t, R, n); }
  vec4 N = neighbour(P + R * .004, R, a) * (1. - close); return around(wp, r, a) * (1. - N.a) * mix(open, 1., close) + N.rgb * .8; }
void finish(vec3 col) { if (uOut == 1) col = watchSRGB(watchTone(col * uExposure)); outColor = vec4(col, 1.); }
`;

const STONE = HEAD + /* glsl */`
#define NP 8
uniform vec4 uPl[NP]; uniform vec3 uIn[NP]; uniform int uN; uniform vec4 uFace, uLockF; uniform vec3 uCorner, uLockK; uniform float uSlot, uTop;
// uLockF: the plane of the locking face. uLockK: middle of its corner. uIn: light that reaches each face from outside, for the ground ones.
// uFace: impulse plane. uCorner: middle of the impulse face. uSlot: how far behind it the steel of the lever begins, mm.
#if LEVEL == 0
#define BOUNCES 3
#elif LEVEL == 1
#define BOUNCES 5
#else
#define BOUNCES 8
#endif
// Oil on the impulse face: a low lake held by its edge, drawn up where the tooth touches. Height in mm, gradient in face axes.
float oilH(vec2 u, vec2 half_) {
  float n = vn(u * 9. + 3.) * .55 + vn(u * 27.) * .16 + vn(u * 70.) * .03; vec2 q = u / (half_ * vec2(.86, .80));
  float r = pow(pow(abs(q.x), 3.) + pow(abs(q.y), 3.), 1. / 3.) + n * .17 * (1. + uOil.y);
  float w = min(half_.x, half_.y), x = (1. - r) * w, h = uOil.z * w * .42 * (1. - exp(-max(x, 0.) / (w * .38)));
  float d = length((u - uTouch.xy) * vec2(1., .25)); h += step(0., x) * uTouch.z * .030 * exp(-d / .022);
  return x > 0. ? h * uOil.x : x * .02; }
// Oil where the teeth land: a low bead, long across the stone (size assumed). The falling tooth flattens it and it climbs the toe.
float beadH(vec2 u) {
  float sq = 1. - smoothstep(0., .010, uLanding.z); vec2 q = (u - vec2(.054, 0.)) / (vec2(.030, .095) * (1. + .28 * sq)); float an = atan(q.y, q.x), k = 1. + .05 * sin(3. * an + 1.) + .03 * sin(5. * an), r2 = dot(q, q) / (k * k);
  float h = .009 * (1. - .35 * sq) * (1. - r2); return (r2 < 1. ? h + sq * .010 * exp(-abs(u.x - .0615) / .0045) * (1. - smoothstep(.060, .075, abs(u.y))) : h * .4) * min(uOil.x, 1.); }
// The faces that do no work are ground, not polished (assumed): light that enters through them fills the stone. Its strength at a point:
// each face counts less the deeper you are behind it, so the glow has no seams and dies towards the far end.
vec3 ember(vec3 q) { vec3 E = vec3(0.); for (int i = 0; i < uN; i++) E += uIn[i] * exp(-max(uPl[i].w - dot(uPl[i].xyz, q), 0.) / .085); return E * .19; }
void main() {
  if (uPass == 1) { vec3 n = normalize(vM * vN); outColor = vec4(vec3(.16, .012, .025) * (.4 + n.z), (uToMove * vec4(vW, 1.)).z); return; }
  vec3 V = normalize(cameraPosition - vW), p = vP, v = V * vM, N = normalize(vN); if (dot(N, v) < 0. && !gl_FrontFacing) N = -N;
  float dist = length(cameraPosition - vW), fp = dist * uPix * uMM() / sqrt(max(dot(N, v), .06));
  // which plane is this, and how far is the nearest edge
  int me = 0; float best = -2.; for (int i = 0; i < uN; i++) { float k = dot(uPl[i].xyz, N); if (k > best) { best = k; me = i; } }
  vec3 F = uPl[me].xyz, e = F; float ed = 1e3; vec3 en = F;
  for (int i = 0; i < uN; i++) { if (i == me) continue; float c = dot(uPl[i].xyz, F), d = (uPl[i].w - dot(uPl[i].xyz, p)) / sqrt(max(1. - c * c, .01)); if (d < ed) { ed = d; en = uPl[i].xyz; } }
  float rr = max(.0035, fp * .9), rn = clamp(1. - ed / rr, 0., 1.); N = F;
  // the lap: fine parallel strokes, one direction for each face, and a rare deeper one
  vec3 t = normalize(cross(F, abs(F.z) > .7 ? vec3(.9, .43, 0) : vec3(.12, .2, 1.))), b = cross(F, t); float var = 0.; vec2 sl;
  vec2 uv = vec2(dot(p, t), dot(p, b)); sl.y = marks(uv, 24., 2400., .0021, 260., fp, var); sl.x = marks(uv.yx * vec2(1., .9) + 4., 9., 900., .0010, 400., fp, var);
  float chip = smoothstep(.55, .9, vn(uv * 60.) * .6 + vn(uv * 170.) * .4) * smoothstep(.014, .0, ed);
  vec3 Nr = normalize(N + t * sl.x + b * sl.y + en * rn * rn * 1.1 + (chip > 0. ? (t * vn(uv * 210.) + b * vn(uv.yx * 190.)) * chip * .8 : vec3(0.)));
  // oil
  bool imp = dot(F, uFace.xyz) > .999; float oil = 0., oh = 0.; vec3 No = Nr;
  if (imp && uOil.x > 0.) {
    vec3 ax = normalize(cross(vec3(0, 0, 1), F)); vec2 u = vec2(dot(p - uCorner, ax), p.z - uCorner.z); vec2 hf = uGeo.xy;
    float h = oilH(u, hf), q = max(fp, .0006); oh = h; oil = smoothstep(-.4 * fp - .0001, .4 * fp + .0001, h);
    vec2 g = vec2(oilH(u + vec2(q, 0.), hf) - h, oilH(u + vec2(0., q), hf) - h) / q; g = clamp(g, -2., 2.);
    g += .0010 * vn2(u * 40. + uTime * .05); No = normalize(F - ax * g.x - vec3(0, 0, 1) * g.y);
  }
  bool lock = dot(F, uLockF.xyz) > .999;
  if (lock && uOil.x > 0.) {
    vec3 ax = normalize(cross(vec3(0, 0, 1), F)); if (dot(ax, uFace.xyz) > 0.) ax = -ax; vec2 u = vec2(dot(p - uLockK, ax), p.z - uLockK.z); float h = beadH(u), q = max(fp * .7, .0004); oh = max(h, 0.); oil = smoothstep(-.3 * fp - .00005, .3 * fp + .00005, h);
    vec2 g = clamp(vec2(beadH(u + vec2(q, 0.)) - h, beadH(u + vec2(0., q)) - h) / q, -1.6, 1.6); No = normalize(F - ax * g.x - vec3(0, 0, 1) * g.y); }
  vec3 wp = vW; float a0 = sqrt(.004 * .004 + 2. * var);
  vec3 P = (uToMove * vec4(vW, 1.)).xyz; float open = mix(seated(P, mat3(uToMove) * (vM * F)), 1., .3);
  // first surface
  vec3 top = mix(Nr, No, oil); if (dot(top, v) < .02) top = normalize(top + v * (.03 - dot(top, v)));
  float ci = dot(top, v), n1 = mix(NR, NO, oil), Fr = fresnel(ci, 1., n1);
  vec3 r = reflect(-v, top), col = Fr * around2(wp, vM * r, mix(a0, .002, oil), open);
  vec3 d = refract(-v, top, 1. / n1); float T = 1. - Fr; vec3 dirt = vec3(1.);
  if (oil > .5) { float c2 = -dot(d, Nr), F2 = fresnel(max(c2, .01), NO, NR); vec3 r2 = reflect(d, Nr), o2 = refract(r2, -top, NO); if (dot(o2, o2) > .5) col += T * F2 * (1. - Fr) * around(wp, vM * o2, .006);
    T *= 1. - F2; dirt = exp(-(vec3(.6, 1.6, 5.) + uOil.y * vec3(30., 60., 130.)) * max(oh, 0.) / max(c2, .2)); vec3 d2 = refract(d, Nr, NO / NR); d = dot(d2, d2) > .5 ? d2 : d; }
  // inside: one ray, split by Fresnel at every wall. Behind the slot's mouth the walls are steel under a film of shellac, a dull
  // amber mirror; before it they are free, and most rays are turned back whole.
  vec3 q = p, W = vec3(T), L = vec3(0.); float path = 0., glow = 0., flare = 1. + 2.2 * min(uLanding.x / .126, 2.) * step(0., uLanding.y) * exp(-max(uLanding.y, 0.) / .0009);    // the flare: the sound of the landing made visible, no light is born there
  for (int k = 0; k < BOUNCES; k++) {
    float tm = 1e3; int hi = 0; for (int i = 0; i < uN; i++) { float dn = dot(uPl[i].xyz, d); if (dn > 1e-4) { float s = (uPl[i].w - dot(uPl[i].xyz, q)) / dn; if (s > 1e-5 && s < tm) { tm = s; hi = i; } } }
    if (tm > 50.) break; vec3 qm = q + d * tm * .5; q += d * tm;
    float st = sin(length(qm.xy - vec2(7., 3.)) * 190.) * .02 + vn(qm.xy * 5.) * .05;             // curved growth lines of flame grown ruby, faint
    for (int j = 0; j < 2; j++) { vec3 qs = q - d * tm * (j == 0 ? .75 : .25); L += W * uDeep * flare * .9 * tm * ember(qs) * redden((path + tm * (j == 0 ? .25 : .75)) * 1.6 + .10); }     // light scattered on the way, by the fine clouds of the melt
    path += tm * (1. + st); glow += W.r * tm * exp(-path * 1.2);
    if (uDeep > .5 && dot(uPl[hi].xyz, uFace.xyz) < .999 && dot(uPl[hi].xyz, uLockF.xyz) < .999) {        // a ground face: a lit frosted window, seen through red
      vec2 gv = abs(uPl[hi].z) > .5 ? q.xy : vec2(dot(q.xy, vec2(-uPl[hi].y, uPl[hi].x)), q.z); float gr = 1. + (.30 * vn(gv * 95.) + .22 * vn(gv * 260.)) * smoothstep(.012, .002, fp);
      L += W * flare * redden(path * 1.8 + .06) * ember(q) * gr * .8; W *= .10; }
    vec3 pn = uPl[hi].xyz, sn = pn; float back = dot(uFace.xyz, q - uCorner), line = 0.;            // negative behind the impulse face
#if LEVEL > 0
    float e2 = 1e3; vec3 n2 = pn; for (int i = 0; i < uN; i++) { if (i == hi) continue; float cc = dot(uPl[i].xyz, pn), dd = (uPl[i].w - dot(uPl[i].xyz, q)) / sqrt(max(1. - cc * cc, .01)); if (dd < e2) { e2 = dd; n2 = uPl[i].xyz; } }
    float ew = .011 + fp * 2.; line = smoothstep(ew, ew * .2, e2); sn = normalize(pn + n2 * line * .8  );      // the small flat the lapper leaves on every edge
#endif
    float c = max(dot(d, sn), 0.); vec3 rd = reflect(d, sn); if (dot(rd, pn) > -.01) rd = reflect(d, pn); vec3 tint = redden(path);
    bool bedded = back < -uSlot - .05 * vn(q.xy * 14. + q.z * 9.) && abs(pn.z) < .5;
    if (bedded) { float Rs = fresnel(c, NR, 1.52), down = max(uTop - q.z, 0.); vec3 lit = redden(down * 1.15) * mix(vec3(.9, .82, .7), roomDiffuse(vec3(0., 0., 1.)) * 1.4, 1. - uDeep) * exp(back * 1.6);
      float g = .75 + .25 * vn(q.xy * 21. + q.z * 13.); L += W * (1. - Rs) * tint * vec3(.36, .22, .12) * lit * g * open * .55; W *= Rs + (1. - Rs) * vec3(.50, .38, .24) * g; }
    else { float R = fresnel(c, NR, 1.); if (R < .999) { vec3 od = refract(d, -sn, NR); vec3 hw = vW + vM * (q - p); L += W * (1. - R) * tint * around2(hw, vM * od, .012, mix(.45, 1., exp(back * 2.))); W *= R; }
      if (line > .0) { L += W * line * tint * vec3(1.0, .72, .62) * (.05 + .30 * max(sn.z, 0.)) * open; } }
    d = rd; if (max(W.r, W.g) < .012) break;
  }
  L += W * redden(path) * vec3(.10, .03, .02);
  // red fluorescence of chromium at 694 nm, fed by the green and blue the stone has swallowed. Faint in lamplight.
  vec3 feed = uDeep * vec3(.55) + (1. - uDeep) * roomDiffuse(uRoom * (vM * F)); L += uOil.w * glow * vec3(1., .018, .05) * (feed.g + feed.b);
  col += L * dirt;
  col *= 1. - .5 * oil * smoothstep(.0030, .0, oh) * smoothstep(.02, .004, fp);          // the shore of the oil
  finish(col);
}`;

// Hole jewels and cap stones: a short round rod of ruby with an oil cup and a hole, held in nickel.
const JEWEL = HEAD + /* glsl */`
uniform vec4 uJ;     // height, cup radius, hole radius (share of R), flat top (cap stone) 1
void main() {
  if (uPass == 1) { outColor = vec4(vec3(.10, .008, .03), (uToMove * vec4(vW, 1.)).z); return; }
  vec3 V = normalize(cameraPosition - vW), v = V * vM, N = normalize(vN); if (dot(N, v) < 0. && !gl_FrontFacing) N = -N;
  vec2 q = vP.xy - uGeo.xy; float R = uGeo.z, r = length(q) / R; vec2 er = q / max(length(q), 1e-5); float fp = length(cameraPosition - vW) * uPix * uMM(), w = fp / R + .004;
  vec3 P = (uToMove * vec4(vW, 1.)).xyz; float up = smoothstep(.7, .95, N.z), open = mix(seated(P, mat3(uToMove) * (vM * N)), 1., .25), hole = (1. - smoothstep(uJ.z - w, uJ.z + w, r)) * (1. - uJ.w) * up;
  vec3 n = N; float var = 0.;
  if (up > .5) {
    float cup = smoothstep(uJ.y + w, uJ.y - w, r) * (1. - uJ.w), dome = uJ.w * .55 * r;
    n = normalize(vec3(er * (dome - cup * 1.15 * r / uJ.y + .9 * smoothstep(.90 - w, .96, r)), 1.)); n.xy += .0016 * vn2(q * 90.);
    n = normalize(n);
  }
  if (dot(n, v) < .02) n = normalize(n + v * (.03 - dot(n, v)));
  float F = fresnel(dot(n, v), 1., NR); vec3 col = F * around2(vW, vM * reflect(-v, n), .006, open);
  vec3 d = refract(-v, n, 1. / NR), p = vec3(q, 0.); float path = 0., W = 1. - F, H = uJ.x; vec3 L = vec3(0.);
  const int B = LEVEL == 0 ? 2 : LEVEL == 1 ? 4 : 6;
  for (int k = 0; k < B; k++) {
    float A = dot(d.xy, d.xy), Bq = dot(p.xy, d.xy), C = dot(p.xy, p.xy) - R * R, s1 = A > 1e-6 ? (-Bq + sqrt(max(Bq * Bq - A * C, 0.))) / A : 1e3;
    float s2 = d.z < 0. ? (-H - p.z) / d.z : d.z > 0. ? -p.z / d.z : 1e3; bool wall = s1 < s2; float s = max(wall ? s1 : s2, 1e-4);
    // the wall of the hole: seen as a dark core with a bright line
    float hh = uJ.z * R, Ch = dot(p.xy, p.xy) - hh * hh, disc = Bq * Bq - A * Ch; float hs = (uJ.w < .5 && disc > 0. && A > 1e-6) ? (-Bq - sqrt(disc)) / A : -1.;
    if (hs > 1e-3 && hs < s) { path += hs; p += d * hs; vec3 hn = vec3(p.xy / hh, 0.); L += W * redden(path) * .05 * vec3(1., .8, .7); d = reflect(d, hn); W *= .8; continue; }
    path += s; p += d * s; vec3 pn = wall ? vec3(-p.xy / R, 0.) : vec3(0., 0., d.z < 0. ? 1. : -1.);
    if (!wall && d.z < 0.) { float rb = length(p.xy) / R; pn = normalize(vec3(-p.xy / R * 1.1 * smoothstep(.80, .84, rb) + p.xy / R * .55 * smoothstep(.5, .1, rb), 1.)); }
    vec3 tint = redden(path); float c = max(-dot(d, pn), 0.), Rf = fresnel(c, NR, wall ? 1.0 : 1.0);
    if (wall) { L += W * tint * vec3(.030, .028, .026); W *= mix(Rf, 1., .72); }                                  // pressed in polished nickel
    else if (Rf < .999) { vec3 od = refract(d, pn, NR); L += W * (1. - Rf) * tint * (d.z > 0. ? around(vW, vM * od, .03) * .8 : vec3(.045, .036, .022) * (.6 + open)); W *= Rf; }
    d = reflect(d, pn); if (W < .02) break;
  }
  vec3 feed = roomDiffuse(uRoom * vec3(0, 0, 1)) * (1. - uDeep) + uDeep * .3; L += uOil.w * min(path, 1.2) * .5 * vec3(1., .02, .16) * (feed.g + feed.b) * open;
  col += L; 
  // the pivot in its hole, with oil round it
  if (hole > 0.) { float a = r / uJ.z; vec3 pn = normalize(vec3(er * a * .9, 1.)); vec3 piv = vec3(.56) * around(vW, vM * reflect(-v, pn), .03) * step(a, .8) * open; vec3 dr = vec3(.004); col = mix(col, a < .8 ? piv : dr, hole); }
  finish(col);
}`;

// Oil by itself: a sphere cap or a drop on metal, drawn over what is behind it. Shellac: cooked amber with a bubble in it.
const CLEAR = HEAD + /* glsl */`
uniform vec4 uTintA; uniform vec4 uKind;     // absorption per mm; index, haze, thickness, bubbles
void main() {
  if (uPass == 1) discard;
  vec3 V = normalize(cameraPosition - vW), N = normalize(vN), n = normalize(vM * N); if (dot(n, V) < 0.) n = -n; float fp = length(cameraPosition - vW) * uPix * uMM();
  float var = 0.; vec2 g = vn2(vP.xy * 14. + vP.z * 9.) * .06 * uKind.y + vn2(vP.xy * 47.) * .03 * uKind.y; n = normalize(n + vec3(g, 0.)); if (dot(n, V) < .02) n = normalize(n + V * (.03 - dot(n, V)));
  float c = dot(n, V), F = fresnel(c, 1., uKind.x); vec3 P = (uToMove * vec4(vW, 1.)).xyz; float open = mix(seated(P, mat3(uToMove) * n), 1., .4);
  vec3 col = F * around2(vW, reflect(-V, n), .004 + .02 * uKind.y, open); vec3 d = refract(-V, n, 1. / uKind.x);
  float th = uKind.z * (.35 + .65 * c) / max(-dot(d, n), .3); vec3 T = exp(-uTintA.rgb * th);
  // light that went in, met the steel below and came back; and the lens side opposite the lamp glows
  vec3 back = around(vW, reflect(d, n), .25) * .45 + around(vW, refract(d, -n, 1.) + vec3(0., 0., .001), .15) * .25; vec3 body = T * back * open;
  vec2 cell = floor(vP.xy / .12); vec2 h = h22(cell + 5.); if (uKind.w > 0. && h.x > .55) { vec2 cc = (cell + .5 + (h - .5) * .3) * .12; float br = .012 + .022 * h.y, k = length(vP.xy - cc) / br;
    float ring = smoothstep(1.05, .92, k); body *= 1. - .75 * ring * smoothstep(.55, .95, k); body += ring * smoothstep(.35, .0, length((vP.xy - cc) / br + vec2(.35, -.4))) * vec3(1.5, 1.1, .6) * .5; }
  col += (1. - F) * body; if (uOut == 1) col = watchSRGB(watchTone(col * uExposure));
  float solid = uKind.w > 0. ? 1. : clamp(F + 1. - T.b * .75 + .25, 0., 1.); outColor = vec4(col, solid);
}`;

function base(frag, o, extra, defines = {}) {
  const m = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VERT, fragmentShader: assemble(frag), defines: { LEVEL: o.level, ...(o.instanced ? { INSTANCED: 1 } : {}), ...defines }, name: o.part });
  m.uniforms = { ...SHARED, uMM: { value: o.mm }, uOffset: { value: new THREE.Vector3() }, uPath: { value: rubyTexture() }, uGeo: { value: new THREE.Vector4(o.centre[0], o.centre[1], o.radius, 0) },
    uOil: { value: new THREE.Vector4(1, 0, .32, .09) }, uTouch: { value: new THREE.Vector4(0, 0, 0, 0) }, ...extra };
  m.userData = { part: o.part }; return m;
}
// Dust: skin, lint and brass, a few hundredths of the width of a hair, and one cotton fibre. They are the ruler of this place.
const DUST = HEAD + /* glsl */`
uniform vec4 uDust;
void main() {
  if (uPass == 1) discard; vec3 V = normalize(cameraPosition - vW), n = normalize(vM * vN); if (dot(n, V) < 0.) n = -n; float s = h21(floor(vec2(vP.z * 700. + uDust.x, uDust.y)));
  n = normalize(n + .5 * vec3(vn2(vP.xy * 900. + vP.z * 500.), vn(vP.yz * 800.)) * uDust.z); vec3 T = normalize(vec3(.12, .30, .95)); float open = roofOpen((uRoom * vW).xy + T.xy / T.z * max(uRoofC.z - vW.z, 0.) - uRoofC.xy, .3);
  float nv = max(dot(n, V), 0.), through = pow(max(dot(-V, T), 0.), 3.); vec3 E = roomDiffuse(uRoom * n) * 1.2 + uDeep * open * (vec3(1.5, 1.25, .95) * (.55 * max(dot(n, T), 0.) + .10 + .9 * through * uDust.w)) + vec3(.16, .012, .02) * max(-dot(n, normalize(vec3(uRoofC.xy, vW.z) - vW)) , 0.);
  E *= mix(1., .30 + .70 * pow(1. - nv, 1.5) + .35 * through, uDust.w); vec3 c = vec3(.47, .41, .33) * mix(vec3(1.), vec3(1.15, 1.12, 1.05), uDust.w) * E + pow(1. - nv, 4.) * (.05 + through) * vec3(.9, .8, .65) * open * (.3 + uDeep); finish(c); }`;
function dustMat(level, seed, rough, clear) { const m = base(DUST, { part: 'dust', level: Math.min(level, 1), mm: 1, centre: [0, 0], radius: 1 }, { uDust: { value: new THREE.Vector4(seed, seed * 7.1, rough, clear) } }); return m; }
// Lays dust on the impulse face of a stone mesh as its children, so they ride with it. Call once when the visitor gets near.
export function dustStone(mesh, { level = 1, grains = 30 } = {}) {
  const U = mesh.material.uniforms; if (!U?.uPl) return null; mesh.material.onBeforeRender(null, null, null, mesh.geometry); const n = new THREE.Vector3(U.uFace.value.x, U.uFace.value.y, 0), t = new THREE.Vector3().crossVectors(new THREE.Vector3(0, 0, 1), n).normalize(), c = U.uCorner.value, hx = U.uGeo.value.x, hy = U.uGeo.value.y;
  let k = 6497; const rnd = () => (k = (k * 16807) % 2147483647) / 2147483647, out = [], G = new THREE.Group(), at = (x, w, h) => c.clone().addScaledVector(t, x * hx).addScaledVector(n, h).setZ(c.z + w * hy); G.name = 'dust';
  const P = [], N = [], v = new THREE.Vector3(), a = new THREE.Vector3(), b = new THREE.Vector3(), d = new THREE.Vector3();
  for (let i = 0; i < grains; i++) { const r = .0010 + .0040 * rnd() ** 3, w = (rnd() < .5 ? -1 : 1) * (.42 + .54 * rnd()), x = rnd() * 1.9 - .95, o = at(x, w, r * .55), g = new THREE.IcosahedronGeometry(1, level > 0 ? 2 : 1).attributes.position, q = new THREE.Quaternion().setFromEuler(new THREE.Euler(rnd() * 6, rnd() * 6, rnd() * 6)), s = [rnd() * 9, rnd() * 9, rnd() * 9], f = new THREE.Vector3(.6 + rnd() * .8, .6 + rnd() * .8, .45 + rnd() * .5);
    const bump = p => 1 + .30 * Math.sin(p.x * 2.3 + s[0]) * Math.sin(p.y * 2.9 + s[1]) + .16 * Math.sin(p.z * 5.3 + s[2]) * Math.sin(p.x * 4.7 + s[1]);
    for (let j = 0; j < g.count; j += 3) { const tri = [0, 1, 2].map(m => { v.fromBufferAttribute(g, j + m); return v.multiplyScalar(bump(v)).multiply(f).applyQuaternion(q).multiplyScalar(r).add(o).clone(); }); a.subVectors(tri[1], tri[0]); b.subVectors(tri[2], tri[0]); d.crossVectors(a, b).normalize(); for (const z of tri) { P.push(z.x, z.y, z.z); const e = z.clone().sub(o).normalize().multiplyScalar(.7).addScaledVector(d, .5).normalize(); N.push(e.x, e.y, e.z); } } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); G.add(new THREE.Mesh(g, dustMat(level, 3.1, .6, .15)));
  const L = []; for (let i = 0; i <= 22; i++) { const u = i / 22; L.push(at((.20 + 1.24 * u + .10 * Math.sin(7 * u)) * Math.sign(-1) * -1, .30 + .95 * u ** 1.3 - .12 * Math.sin(5 * u), .0052 + .030 * Math.sin(Math.PI * Math.min(u * 1.15, 1)) ** 2 - Math.max(u - .75, 0) * .12)); }
  const tube = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(L), level > 0 ? 120 : 60, .0036, 8), p = tube.attributes.position, m = tube.attributes.normal;     // cotton is a flat ribbon that has twisted as it dried
  const S = new THREE.CatmullRomCurve3(L); for (let i = 0; i < p.count; i++) { const row = Math.floor(i / 9), u = row / (tube.parameters.tubularSegments), o = S.getPointAt(Math.min(u, 1)), e = v.fromBufferAttribute(p, i).sub(o), A = u * 26 + 2 * Math.sin(u * 9), tw = Math.cos(2 * (i % 9) / 8 * Math.PI - A), kf = .62 + .5 * tw * tw; e.multiplyScalar(kf * (1 + .08 * Math.sin(u * 60))); p.setXYZ(i, o.x + e.x, o.y + e.y, o.z + e.z); } void m; tube.computeVertexNormals(); G.add(new THREE.Mesh(tube, dustMat(level, 8.7, .25, 1)));
  for (const o of G.children) { o.frustumCulled = false; o.updateMatrix(); } mesh.add(G); void out; return G;
}
register('ruby', o => {
  if (!/pallet_stone|impulse|roller_jewel|pin/.test(o.part)) return base(JEWEL, o, { uJ: { value: new THREE.Vector4(.36, .46, .10, /cap|incabloc/.test(o.part) ? 1 : 0) } });
  const V4 = () => new THREE.Vector4(), pl = Array.from({ length: 8 }, V4), m = base(STONE, o, { uPl: { value: pl }, uN: { value: 6 }, uFace: { value: V4() }, uLockF: { value: V4() }, uLockK: { value: new THREE.Vector3() }, uIn: { value: Array.from({ length: 8 }, () => new THREE.Vector3()) }, uCorner: { value: new THREE.Vector3() }, uTop: { value: 0 }, uSlot: { value: /pallet/.test(o.part) ? .42 : 9 } });
  let seen = null; const ax = new THREE.Vector3(), v = new THREE.Vector3(), z = new THREE.Vector3(0, 0, 1);
  const n4 = new THREE.Matrix4(), entry = /pallet_stone_entry/.test(o.part);
  // every frame: tell the other materials where the ground is
  const ground = object => { if (!entry || !object) return; n4.copy(SHARED.uToMove.value).multiply(object.matrixWorld); v.copy(m.uniforms.uLockK.value).divideScalar(o.mm).applyMatrix4(n4); SHARED.uGround.value.set(v.x, v.y, v.z, 1);
    const F = m.uniforms.uLockF.value, I = m.uniforms.uFace.value; v.set(F.x, F.y, 0).transformDirection(n4); ax.set(-F.y, F.x, 0); if (ax.x * I.x + ax.y * I.y > 0) ax.negate(); ax.transformDirection(n4); SHARED.uGroundN.value.set(v.x, v.y, ax.x, ax.y); };
  m.onBeforeRender = (_r, _s, _c, geometry, object) => {
    if (seen === geometry) return ground(object); seen = geometry; const L = planesOf(geometry); if (!L.length) return; m.uniforms.uN.value = L.length; const k = o.mm;
    L.forEach((p, i) => pl[i].set(p.n.x, p.n.y, p.n.z, p.d * k)); for (let i = L.length; i < 8; i++) pl[i].copy(pl[0]);
    const f = o.face ? L.slice().sort((p, q) => q.n.dot(o.face) - p.n.dot(o.face))[0] : impulseOf(L); m.uniforms.uFace.value.set(f.n.x, f.n.y, f.n.z, f.d * k); ax.crossVectors(z, f.n).normalize();
    let lo = 1e9, hi = -1e9, zl = 1e9, zh = -1e9; const P = geometry.attributes.position;
    for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i); if (Math.abs(v.dot(f.n) - f.d) > .006) continue; const s = v.dot(ax); lo = Math.min(lo, s); hi = Math.max(hi, s); zl = Math.min(zl, v.z); zh = Math.max(zh, v.z); }
    m.uniforms.uCorner.value.copy(f.n).multiplyScalar(f.d * k).addScaledVector(ax, (lo + hi) / 2 * k).setZ((zl + zh) / 2 * k); m.uniforms.uTop.value = zh * k; m.uniforms.uGeo.value.set((hi - lo) / 2 * k, (zh - zl) / 2 * k, 1, 0);
    // the locking face: of the two long sides the one that leans with the impulse face. Its corner is where the two meet
    const long = L.filter(p => Math.abs(p.n.z) < .2 && Math.abs(p.n.dot(f.n)) < .8 && p !== f).sort((p, q) => q.n.dot(f.n) - p.n.dot(f.n))[0];
    if (long) { const det = f.n.x * long.n.y - f.n.y * long.n.x; m.uniforms.uLockF.value.set(long.n.x, long.n.y, long.n.z, long.d * k); m.uniforms.uLockK.value.set((f.d * long.n.y - f.n.y * long.d) / det, (f.n.x * long.d - f.d * long.n.x) / det, (zl + zh) / 2).multiplyScalar(k); }
    // what the lamps give each face, straight on. Only those under the plate reach the stone at the bottom of the fall
    const D = describeLights(); L.forEach((p, i) => { const e = [.010, .007, .005]; for (const b of D.boxes) { if (b.dir[2] > 0) continue; const c = Math.max(p.n.x * b.Z[0] + p.n.y * b.Z[1] + p.n.z * b.Z[2], 0) * 4 * b.half[0] * b.half[1] / Math.PI; for (let j = 0; j < 3; j++) e[j] += c * b.rgb[j]; } m.uniforms.uIn.value[i].set(...e); });
    m.uniformsNeedUpdate = true; ground(object);
  };
  // mesh: the stone itself; when given, the foot of the tooth is wetted too
  m.userData.oil = ({ amount = 1, age = 0, touch, pull = 0, mesh } = {}) => { if (mesh) { const w = SHARED.uWet.value; if (touch && amount > 0) { v.set(touch[0], touch[1], m.uniforms.uCorner.value.z).applyMatrix4(mesh.matrixWorld); w.set(v.x, v.y, v.z, .034 * pull * Math.min(amount, 1)); SHARED.uWetN.value.set(m.uniforms.uFace.value.x, m.uniforms.uFace.value.y, 0).transformDirection(mesh.matrixWorld); } else w.w = 0; } const U = m.uniforms; U.uOil.value.x = amount; U.uOil.value.y = age; if (touch) { ax.crossVectors(z, v.set(U.uFace.value.x, U.uFace.value.y, 0)).normalize(); v.set(touch[0], touch[1], 0).sub(U.uCorner.value); U.uTouch.value.set(v.x * ax.x + v.y * ax.y, 0, pull, 0); } };
  return m;
});
register('oil', o => { const m = base(CLEAR, o, { uTintA: { value: new THREE.Vector4(.6, 1.6, 5, 0) }, uKind: { value: new THREE.Vector4(N_OIL, .1, .12, 0) } }); m.transparent = true; m.depthWrite = false; return m; });
register('shellac', o => base(CLEAR, o, { uTintA: { value: new THREE.Vector4(1.8, 7.5, 26, 0) }, uKind: { value: new THREE.Vector4(1.52, 1, .16, 1) } }));
void filmTexture;
