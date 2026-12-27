// Every finish of the machine in one shader, and the light tent they mirror. No picture files: the grain is slope, the light is painted.
//
// A metal is a mirror with marks. Marks that a pixel can hold tilt the mirror; marks too fine for it widen the highlight by the slope they no
// longer show, along the grain and across it apart. So a face looks the same metal from 250 mm and from 40 thousandths of one, and nothing crawls.
// The tent is the one of render/crew.py: a striped card behind the watch, one over the camera, low ones at the sides, black between them. It is
// painted into a small cube, each step of blur in closed form, and read five times along the grain.
// Everything is worked out in the movement's frame (mm, z up out of the back); uRoom turns that into the room the lamps stand in.
import * as THREE from 'three';

const f = x => { const s = (+x).toFixed(5); return s; }, v3 = a => `vec3(${a.map(f).join(',')})`;

// ------------------------------------------------------------------------------------------------ the light
// Room: x right, y away from the eye, z up. The room leans with the eye so that level faces always mirror the back card (level: how high their mirror line goes, degrees). at: middle of the card, mm; size: mm; rgb to rgb2: its colour from left to right.
export const TENT = { reach: 76, level: 37, dark: [.0125, .0125, .0140], floor: [.017, .0135, .010], cards: [
  { name: 'back', at: [-28, 73, 59], size: [128, 62], power: 3.7, rgb: [1, .94, .86], rgb2: [.90, .95, 1], soft: .45, bars: 3, gap: .34, low: .50, melt: .30, fade: .55, core: [-.25, .30] },
  { name: 'over', at: [-8, -52, 86], size: [80, 34], power: 5.0, rgb: [1, .97, .93], soft: .35, core: [-.25, .15] },
  { name: 'haze', at: [44, 74, 60], size: [80, 60], power: .55, rgb: [.86, .93, 1], soft: .5, core: [0, 0] },
  { name: 'eye', at: [22, -90, 58], size: [76, 40], power: .30, rgb: [.93, .96, 1], soft: .5, core: [.3, .2] },
  { name: 'left', at: [-92, 20, 24], size: [60, 46], power: 4.2, rgb: [.84, .92, 1], soft: .35, bars: 2, gap: .35, melt: .30, core: [-.25, .15] },
  { name: 'right', at: [96, 26, 28], size: [36, 60], power: 4.0, rgb: [1, .90, .78], soft: .4, core: [-.25, .15] },
  { name: 'low', at: [26, 104, 7], size: [80, 9], power: 3.0, rgb: [.90, .95, 1], soft: .5, core: [0, 0] },
  { name: 'front', at: [-30, -100, 10], size: [70, 9], power: .9, rgb: [1, .95, .88], soft: .5, core: [0, 0] },
] };
const CARD_GLSL = /* glsl */`
float h1(float x, float a) { return x * inversesqrt(a * a + x * x); }
float slab(float p, float w, float a) { return .5 * (h1(w - p, a) + h1(w + p, a)); }
vec3 card(vec3 r, float a, vec3 C, vec3 X, vec3 Y, vec3 Z, vec2 h, vec3 c0, vec3 c1, float soft, vec4 bars, vec3 m) {
  float dz = dot(r, Z), k = 1. / max(dz, .06), D = dot(C, Z); vec2 p = (vec2(dot(r, X), dot(r, Y)) * k * D - vec2(dot(C, X), dot(C, Y))) / h; float front = smoothstep(-.02 - .4 * a, .10 + .4 * a, dz); if (front <= 0.) return vec3(0.);
  vec2 s = a * k * D * 1.02 / h; float e = slab(p.x, 1. - .5 * soft, sqrt(s.x * s.x + soft * soft * .10)) * slab(p.y, 1. - .4 * soft, sqrt(s.y * s.y + soft * soft * .06));
  if (bars.x > 0.) { float w = 2. / bars.x, t = 0., o = (1. - bars.y) * w * .5, b = sqrt(s.x * s.x + .02 * bars.w * bars.w); for (float i = 0.; i < 4.; i++) if (i < bars.x) t += slab(p.x + 1. - (i + .5) * w, o, b); e *= bars.z + (1. - bars.z) * min(t, 1.); }
  vec2 d = (p - m.xy) / sqrt(1. + s * s); e *= .33 + .67 * exp(-(d.x * d.x + d.y * d.y * .8) * 1.7); e *= 1. - m.z * (.5 - .5 * clamp(p.y, -1., 1.)); return mix(c0, c1, clamp(p.x * .5 + .5, 0., 1.)) * e * front; }`;
function tentGLSL() {
  let s = ''; for (const c of TENT.cards) { const C = new THREE.Vector3(...c.at), Z = C.clone().normalize(), X = new THREE.Vector3().crossVectors(Z, new THREE.Vector3(0, 0, 1)).normalize(), Y = new THREE.Vector3().crossVectors(X, Z), p = q => q.map(v => v * c.power);
    s += `L += card(r, a, ${v3(c.at)}, ${v3(X.toArray())}, ${v3(Y.toArray())}, ${v3(Z.toArray())}, vec2(${f(c.size[0] / 2)}, ${f(c.size[1] / 2)}), ${v3(p(c.rgb))}, ${v3(p(c.rgb2 || c.rgb))}, ${f(c.soft)}, vec4(${f(c.bars || 0)}, ${f(c.gap || 0)}, ${f(c.low || 0)}, ${f(c.melt || .2)}), vec3(${c.core.map(f).join()}, ${f(c.fade || 0)}));\n`; }
  return `vec3 tentAt(vec3 r, float a) { vec3 L = mix(${v3(TENT.floor)}, ${v3(TENT.dark)}, .5 + .5 * h1(r.z, .05 + a));\n${s}return L; }`;
}
export const TENT_N = 256, TENT_A0 = .0055, TENT_LV = 8;
/** Paints the tent into a cube, once. Level k is the tent seen through a lobe of width A0 * 2^k. */
export function paintTent(renderer) {
  const half = renderer.extensions.has('EXT_color_buffer_float') || renderer.extensions.has('EXT_color_buffer_half_float');
  const rt = new THREE.WebGLCubeRenderTarget(TENT_N, { type: half ? THREE.HalfFloatType : THREE.UnsignedByteType, format: THREE.RGBAFormat, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: false, depthBuffer: false });
  rt.texture.mipmaps = Array.from({ length: TENT_LV }, () => ({})); rt.texture.generateMipmaps = false;
  const m = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false, uniforms: { uF: { value: 0 }, uA: { value: 0 } }, vertexShader: 'in vec3 position; out vec2 v; void main() { v = position.xy; gl_Position = vec4(position.xy, 0., 1.); }',
    fragmentShader: `precision highp float; in vec2 v; out vec4 o; uniform int uF; uniform float uA; ${CARD_GLSL}${tentGLSL()} void main() { vec3 r = uF == 0 ? vec3(1., -v.y, -v.x) : uF == 1 ? vec3(-1., -v.y, v.x) : uF == 2 ? vec3(v.x, 1., v.y) : uF == 3 ? vec3(v.x, -1., -v.y) : uF == 4 ? vec3(v.x, -v.y, 1.) : vec3(-v.x, -v.y, -1.); o = vec4(tentAt(normalize(r), uA)${half ? '' : ' / 5.'}, 1.); }` });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3)); const q = new THREE.Mesh(g, m), s = new THREE.Scene(), c = new THREE.Camera(); q.frustumCulled = false; s.add(q); const was = renderer.getRenderTarget(), face = renderer.getActiveCubeFace(), mip = renderer.getActiveMipmapLevel(), ac = renderer.autoClear; renderer.autoClear = false;
  for (let l = 0; l < TENT_LV; l++) for (let i = 0; i < 6; i++) { m.uniforms.uF.value = i; m.uniforms.uA.value = l ? TENT_A0 * 2 ** l : 0; m.uniformsNeedUpdate = true; rt.viewport.set(0, 0, TENT_N >> l, TENT_N >> l); rt.scissor.set(0, 0, TENT_N >> l, TENT_N >> l); renderer.setRenderTarget(rt, i, l); renderer.render(s, c); }
  renderer.setRenderTarget(was, face, mip); renderer.autoClear = ac; m.dispose(); g.dispose(); return { texture: rt.texture, scale: half ? 1 : 5, dispose: () => rt.dispose() };
}

// ------------------------------------------------------------------------------------------------ the finishes
// kind of marks; colour square on; a: roughness that is left when every mark is seen; s: slope of the marks; lo, hi: marks per mm, coarse to fine; more: see the shader
const T = { polish: 0, stripes: 1, perlage: 2, sunray: 3, round: 4, straight: 5, satin: 6, plain: 7, wood: 8, clear: 9, strip: 10 };
const NICKEL = [.66, .61, .53], STEEL = [.56, .555, .55], GOLD = [1, .72, .33], BRASS = [.89, .70, .37], BERYL = [.93, .71, .43];
export const FINISH = {
  nickel_striped: { t: T.stripes, c: NICKEL, a: .055, s: .017, lo: 9, hi: 700 }, nickel_perlage: { t: T.perlage, c: NICKEL, a: .080, s: .050, lo: 14, hi: 900 }, nickel_plain: { t: T.satin, c: NICKEL, a: .11, s: .022, lo: 20, hi: 700, wall: 1 }, nickel_grained: { t: T.straight, c: NICKEL, a: .10, s: .050, lo: 9, hi: 800 },
  bevel_nickel: { t: T.polish, c: NICKEL, a: .035, s: .006, lo: 2, hi: 1500 }, bevel_steel: { t: T.polish, c: STEEL, a: .030, s: .005, lo: 2, hi: 1500 }, bevel_brass: { t: T.polish, c: [.95, .71, .35], a: .035, s: .006, lo: 2, hi: 1500 }, bevel_glucydur: { t: T.polish, c: BERYL, a: .035, s: .006, lo: 2, hi: 1500 }, bevel_gold: { t: T.polish, c: GOLD, a: .035, s: .006, lo: 2, hi: 1500 },
  steel_blued: { t: T.polish, c: [.012, .030, .150], a: .030, s: .005, lo: 2, hi: 2000, film: 1, dome: .080, lap: .26 }, steel_black_polished: { t: T.polish, c: STEEL, a: .016, s: .0022, lo: 2, hi: 2500, dome: .040, lap: .04 }, steel_plain: { t: T.satin, c: STEEL, a: .11, s: .020, lo: 20, hi: 900 }, steel_grained: { t: T.straight, c: STEEL, a: .08, s: .050, lo: 9, hi: 900 }, steel_sunray: { t: T.sunray, c: STEEL, a: .060, s: .050, lo: 3, hi: 700 },
  steel_circular: { t: T.round, c: STEEL, a: .06, s: .032, lo: 8, hi: 1100 }, steel_thread: { t: T.satin, c: STEEL, a: .16, s: .020, lo: 20, hi: 700 }, brass_gilt: { t: T.round, c: GOLD, a: .070, s: .036, lo: 9, hi: 900 }, brass_circular: { t: T.round, c: [.95, .71, .35], a: .075, s: .042, lo: 8, hi: 900 }, brass_plain: { t: T.round, c: BRASS, a: .11, s: .040, lo: 8, hi: 700 }, glucydur: { t: T.round, c: BERYL, a: .050, s: .018, lo: 8, hi: 1000 },
  gold: { t: T.polish, c: GOLD, a: .035, s: .005, lo: 2, hi: 1500 }, rhodium: { t: T.satin, c: [.79, .76, .74], a: .09, s: .020, lo: 20, hi: 700 }, hairspring: { t: T.strip, c: [.50, .52, .56], a: .050, s: .014, lo: 12, hi: 1800 }, spring_steel: { t: T.straight, c: STEEL, a: .07, s: .036, lo: 9, hi: 1000 }, mainspring: { t: T.strip, c: [.47, .50, .54], a: .075, s: .020, lo: 8, hi: 1000 }, aluminium: { t: T.round, c: [.91, .92, .92], a: .16, s: .04, lo: 4, hi: 300 },
  bevel_polished: { t: T.polish, c: NICKEL, a: .035, s: .006, lo: 2, hi: 1500 }, steel_blackened: { t: T.satin, c: [.030, .031, .034], a: .16, s: .03, lo: 10, hi: 300, wall: 1 }, bench_brass: { t: T.round, c: [.20, .125, .050], a: .20, s: .03, lo: 6, hi: 300 },
  ruby: { t: T.clear, c: [.80, .022, .115], a: .008, s: .8, lo: 1.768, hi: 0 }, ruby_pallet: { t: T.clear, c: [.86, .025, .105], a: .006, s: .6, lo: 1.768, hi: 0 }, oil: { t: T.clear, c: [.985, .90, .55], a: .006, s: .3, lo: 1.48, hi: 0 }, grease: { t: T.clear, c: [.90, .72, .35], a: .12, s: .2, lo: 1.48, hi: .5 }, glass: { t: T.clear, c: [.985, .99, .985], a: .006, s: 2, lo: 1.52, hi: 0 },
  shellac: { t: T.plain, c: [.30, .105, .016], a: .06, s: .02, lo: 6, hi: 60, coat: .042 }, engraving_ink: { t: T.plain, c: [.010, .009, .008], a: .22, s: .05, lo: 20, hi: 200, coat: .040 }, engraving_gilt: { t: T.satin, c: GOLD, a: .22, s: .08, lo: 20, hi: 400 }, dial_enamel: { t: T.plain, c: [.87, .85, .80], a: .030, s: .003, lo: .4, hi: 6, coat: .045, dome: 1 }, dial_ink: { t: T.plain, c: [.012, .012, .014], a: .10, s: .01, lo: 4, hi: 60, coat: .040 },
  lume: { t: T.plain, c: [.70, .76, .60], a: .5, s: .1, lo: 10, hi: 90, coat: .03 }, rubber: { t: T.plain, c: [.018, .018, .019], a: .28, s: .06, lo: 6, hi: 60, coat: .035 }, leather: { t: T.plain, c: [.040, .020, .012], a: .20, s: .16, lo: 1.6, hi: 14, coat: .035 }, felt: { t: T.plain, c: [.020, .032, .028], a: .8, s: .3, lo: 6, hi: 40, coat: .02 }, wood: { t: T.wood, c: [.055, .027, .014], a: .17, s: .05, lo: 1, hi: 40, coat: .038 },
};
export function finishTable(names) {        // three rows of numbers a material, read by the shader
  const W = names.length, a = new Float32Array(W * 4 * 3); names.forEach((n, i) => { const F = FINISH[n] || (console.warn('no finish called', n), FINISH.steel_plain), p = (r, v) => a.set(v, (r * W + i) * 4); p(0, [...F.c, F.t]); p(1, [F.a, F.s, F.lo, F.hi]); p(2, [F.film || 0, F.dome || 0, F.coat || 0, F.wall || F.lap || 0]); });
  const t = new THREE.DataTexture(a, W, 3, THREE.RGBAFormat, THREE.FloatType); t.needsUpdate = true; return t;
}

const NOISE = /* glsl */`
uvec2 pcg(uvec2 v) { v = v * 1664525u + 1013904223u; v.x += v.y * 1664525u; v.y += v.x * 1664525u; v ^= v >> 16u; v.x += v.y * 1664525u; v.y += v.x * 1664525u; v ^= v >> 16u; return v; }
vec2 h22(vec2 p) { return vec2(pcg(uvec2(ivec2(floor(p)) + 2097152)) >> 8u) / 16777216.; }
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
float marks(vec2 q, float lo, float hi, float s, float stretch, float fp, inout float var) {      // lines along y, slope across x; what the pixel cannot hold goes to var
  float L = log2(hi / lo), kc = clamp(log2(.32 / (fp * lo)), -1., L), b = floor(kc), fr = kc - b, z = 0.;
  for (int i = 0; i < OCT; i++) { float k = b + 1. - float(i); if (k < 0. || k > L + 1.) continue; float w = i == 0 ? fr : i == OCT - 1 ? 1. - fr : 1., f = lo * exp2(k); float n = vn(vec2(q.x * f + k * 17.3, q.y * f / stretch + k * 5.1)); z += w * n * (.55 + 1.6 * n * n); }
  var += s * s * max(L - kc, 0.); return z * s * 1.7; }
vec2 grit(vec2 q, float lo, float hi, float s, float fp, inout float var) {
  float L = log2(hi / lo), kc = clamp(log2(.32 / (fp * lo)), -1., L), b = floor(kc), fr = kc - b; vec2 z = vec2(0.);
  for (int i = 0; i < OCT; i++) { float k = b + 1. - float(i); if (k < 0. || k > L + 1.) continue; float w = i == 0 ? fr : i == OCT - 1 ? 1. - fr : 1.; z += w * vn2(q * lo * exp2(k) + k * 17.3); }
  var += s * s * max(L - kc, 0.); return z * s * 1.7; }`;

export const TONE = /* glsl */`
vec3 tone(vec3 c) { c = max(c * uExposure, vec3(0.)); c = c * (c + .012) / (c + .030); float p = max(c.r, max(c.g, c.b)); const float s = .62, d = .13; if (p > s) { float n = 1. - (1. - s) * (1. - s) / (p + 1. - 2. * s); c *= n / p; float g = 1. - 1. / (d * (p - n) + 1.); c = mix(c, vec3(n), g); } return c; }
vec3 srgb(vec3 c) { return mix(12.92 * c, 1.055 * pow(max(c, vec3(1e-6)), vec3(1. / 2.4)) - .055, step(vec3(.0031308), c)); }`;

export const HEAD = /* glsl */`
precision highp float; precision highp int; precision highp sampler2D; precision highp samplerCube; precision highp sampler3D;
uniform sampler2D uPiece, uPatch, uMat; uniform mat3 uRoom; uniform vec3 uEye; uniform vec4 uBlade; uniform float uPix, uExposure, uTentScale; uniform int uOut;`;

// position: 16 bit steps from the corner of the kind's box, w = patch. aux: piece, two bytes of openness. uPiece rows: 0 to 2 the matrix (kind to movement), 3 the box corner and the step, 4 how far apart it stands, light round it, spare
export const VERT = `${HEAD}
uniform mat4 modelViewMatrix, projectionMatrix, uBend[3]; uniform int uRow;
// three springs of the keyless works give way: two like a strip held at one end, one like a coil (crew/keyless_moves.py)
vec2 bend(vec2 p, mat4 B, float d) { if (B[1].w < .5) { vec2 r = B[0].xy, a = B[2].xy, b = B[2].zw; float s = dot(p - r, B[0].zw), L = B[1].z, on = (b.x - a.x) * (p.y - a.y) - (b.y - a.y) * (p.x - a.x), e = min(s, L) / L; return s > 0. && on < 0. ? p + B[1].xy * d * (e * e * (3. - e) * .5 + 1.5 * max(0., s / L - 1.)) : p; }
  vec2 q = p - B[0].xy; float a = mod(atan(q.y, q.x) - B[0].z, 6.2831853), r = length(q), w = a > 5.2 ? 0. : min(1., a / B[0].w), k = sin(3.14159265 * w); float t = atan(q.y, q.x) + d * w; return B[0].xy + (r - k * k * 2. * B[1].x * d / (B[0].w + d)) * vec2(cos(t), sin(t)); }
in vec4 position; in vec2 normal; in vec2 aux; out vec3 vP, vN, vQ; flat out ivec2 vId; out vec2 vO; flat out vec4 vX; invariant gl_Position;
void main() { int i = int(aux.x + .5); vec4 A = texelFetch(uPiece, ivec2(i, 0), 0), B = texelFetch(uPiece, ivec2(i, 1), 0), C = texelFetch(uPiece, ivec2(i, 2), 0), D = texelFetch(uPiece, ivec2(i, uRow), 0); vX = texelFetch(uPiece, ivec2(i, 4), 0);
  vec4 p = vec4(position.xyz * D.w + D.xyz, 1.); vP = p.xyz; if (vX.w > 4.) { int k = int((vX.w + 4.) / 8.) - 1; p.xy = bend(p.xy, uBend[clamp(k, 0, 2)], vX.w - 8. * float(k + 1)); } vQ = vec3(dot(A, p), dot(B, p), dot(C, p)); vec2 e = normal; vec3 n = vec3(e, 1. - abs(e.x) - abs(e.y)); if (n.z < 0.) n.xy = (1. - abs(n.yx)) * vec2(n.x >= 0. ? 1. : -1., n.y >= 0. ? 1. : -1.); vN = normalize(n);
  float o = floor(aux.y / 256. + .001); vO = vec2(aux.y - o * 256., o) / 255.; vId = ivec2(i, int(position.w + .5)); gl_Position = projectionMatrix * (modelViewMatrix * vec4(vQ, 1.)); }`;
// The hairspring: a strip on edge along a line that a table gives for every angle of the balance. position: place along it (points of the table), offset across, offset up; normal: across, up.
export const SPRING = `${HEAD}
uniform mat4 modelViewMatrix, projectionMatrix; uniform sampler2D uShapes; uniform vec4 uSpring, uStrip; in vec3 position; in vec2 normal; out vec3 vP, vN, vQ; flat out ivec2 vId; out vec2 vO; flat out vec4 vX; invariant gl_Position;
vec2 row(int j, float f, int i) { return mix(texelFetch(uShapes, ivec2(j, i), 0).xy, texelFetch(uShapes, ivec2(j, i + 1), 0).xy, f); }
vec2 on(float u) { float m = uSpring.y, g = clamp((uSpring.x + uSpring.w) / (2. * uSpring.w), 0., .99999) * (uSpring.z - 1.); int i = int(g), j = int(clamp(floor(u), 0., m - 2.)), e = int(m) - 1; float f = u - float(j); vec2 a = row(max(j - 1, 0), g - float(i), i), b = row(j, g - float(i), i), c = row(j + 1, g - float(i), i), d = row(min(j + 2, e), g - float(i), i);
  if (j == 0) a = 2. * b - c; if (j + 1 == e) d = 2. * c - b; vec2 p = .5 * (2. * b + (c - a) * f + (2. * a - 5. * b + 4. * c - d) * f * f + (3. * b - a - 3. * c + d) * f * f * f); float t = uSpring.x * (1. - u / (m - 1.)), k = cos(t), s = sin(t); return vec2(p.x * k - p.y * s, p.x * s + p.y * k); }
void main() { int i = int(uStrip.x + .5); vec4 A = texelFetch(uPiece, ivec2(i, 0), 0), B = texelFetch(uPiece, ivec2(i, 1), 0), C = texelFetch(uPiece, ivec2(i, 2), 0); vX = texelFetch(uPiece, ivec2(i, 4), 0); vec2 t = normalize(on(position.x + .04) - on(position.x - .04)), n = vec2(-t.y, t.x), c = on(position.x);
  vec4 p = vec4(c + n * position.y, uStrip.z + position.z, 1.); vP = p.xyz; vQ = vec3(dot(A, p), dot(B, p), dot(C, p)); vN = vec3(n * normal.x, normal.y); vO = vec2(mix(.42, .85, abs(normal.y)), .8); vId = ivec2(i, int(uStrip.y + .5)); gl_Position = projectionMatrix * (modelViewMatrix * vec4(vQ, 1.)); }`;
export const DEPTH = `precision highp float; in vec3 vQ; flat in vec4 vX; uniform vec4 uBlade; void main() {
#ifdef CUT
  if (vX.z < .5 && dot(uBlade.xyz, vQ) > uBlade.w) discard;
#endif
}`;

export const LIGHT = /* glsl */`
uniform samplerCube uTent; uniform sampler3D uSky; uniform vec3 uSkyLo, uSkySize;
// how much of the light from direction r reaches the place q through the gaps of the watch, and (x) from all round
vec2 reach(vec3 q, vec3 n, vec3 r) { vec3 u = (q + n * .35 - uSkyLo) / uSkySize; vec3 o = max(abs(u - .5) - .47, 0.); vec4 s = texture(uSky, u); float outside = clamp(max(o.x, max(o.y, o.z)) * 30., 0., 1.); return mix(vec2(s.x, clamp(s.x + dot(s.yzw * 2. - 1., r) * 1.6, 0., 1.)), vec2(1.), outside); }
vec3 lamp(vec3 r, float a) { return textureLod(uTent, r, clamp(log2(max(a, 1e-4) * ${f(1 / TENT_A0)}), 0., ${f(TENT_LV - 1)})).rgb * uTentScale; }
// r: mirror direction, dT and dB: how far it moves for one width of the lobe along and across the grain (movement frame), q: the place, so that the picture of a card slides over a flat face
vec3 mirror(vec3 q, vec3 r, vec3 dT, vec3 dB) { vec3 R = uRoom * (r + q * vec3(1., 1., .3) * ${f(1 / TENT.reach)}), T = uRoom * dT, B = uRoom * dB; float t = dot(T, T), b = dot(B, B); if (b > t) { vec3 x = T; T = B; B = x; float y = t; t = b; b = y; } t = sqrt(t); b = sqrt(b);
#if LEVEL == 0
  if (t < b * 1.6) return lamp(R, sqrt(t * b)); float a = max(b, t * .5); return .5 * lamp(R + T * .62, a) + .5 * lamp(R - T * .62, a);
#else
  if (t < b * 1.4) return lamp(R, sqrt(t * b)); float a = max(b, t * .34); return .22 * (lamp(R + T * 1.25, a * 1.3) + lamp(R - T * 1.25, a * 1.3)) + .20 * (lamp(R + T * .42, a) + lamp(R - T * .42, a)) + .16 * lamp(R, a);
#endif
}
vec3 fill(vec3 n) { return lamp(uRoom * n, .60) * .85; }`;

const FRAG = `${HEAD}
in vec3 vP, vN, vQ; flat in ivec2 vId; in vec2 vO; flat in vec4 vX; layout(location = 0) out vec4 outColor;
const float PI = 3.14159265;
${NOISE}${LIGHT}${TONE}
void main() {
  bool cap = false;
#ifdef CUT
  float cutAt = dot(uBlade.xyz, vQ) - uBlade.w; if (vX.z < .5) { if (cutAt > 0.) discard; cap = !gl_FrontFacing; } else if (!gl_FrontFacing) discard;
#endif
  vec4 A = texelFetch(uPiece, ivec2(vId.x, 0), 0), B = texelFetch(uPiece, ivec2(vId.x, 1), 0), C = texelFetch(uPiece, ivec2(vId.x, 2), 0); mat3 K = mat3(A.xyz, B.xyz, C.xyz);      // rows: v * K turns from the movement into the kind, K * v is not used
  vec4 P0 = texelFetch(uPatch, ivec2(vId.y & 1023, (vId.y >> 10) * 2), 0), P1 = texelFetch(uPatch, ivec2(vId.y & 1023, (vId.y >> 10) * 2 + 1), 0); int mat = int(P0.x + .5);
  vec4 M0 = texelFetch(uMat, ivec2(mat, 0), 0), M1 = texelFetch(uMat, ivec2(mat, 1), 0), M2 = texelFetch(uMat, ivec2(mat, 2), 0); int typ = int(M0.w + .5); vec3 f0 = M0.rgb; float a0 = M1.x, s = M1.y, lo = M1.z, hi = M1.w;
  vec3 Q = vQ, V = uEye - vQ; float dist = length(V); V /= dist; vec3 N = normalize(vN), Vk = K * V; vec3 p = vP; float open = vO.x, alone = vO.y; open = mix(open, alone, vX.x);
  bool side_ = P0.w > .5; if (side_) { p = p.yzx; N = N.yzx; Vk = Vk.yzx; }
#ifdef CUT
  if (cap) { float t = -cutAt / dot(uBlade.xyz, V); Q = vQ + V * t; dist -= t; vec3 e = uBlade.xyz; N = e; Vk = V; p = Q; side_ = false; typ = 99; open = .85; vec3 bulk = texelFetch(uPiece, ivec2(vId.x, 5), 0).rgb; f0 = bulk; a0 = .13; }
#endif
  float nv0 = max(dot(N, Vk), .06), fp = dist * uPix / sqrt(nv0); vec2 q = p.xy - P0.yz; float R = length(q), up = abs(N.z); vec2 er = R > 1e-5 ? q / R : vec2(1, 0), et = vec2(-er.y, er.x); float th = atan(q.y, q.x), seed = P1.w;
  vec3 dn = fwidth(N); float vt = 0., vb = 0.; float curve = min(dot(dn, dn) * .18, .06); vec2 sl = vec2(0.); float dark = 1.; vec3 t = vec3(1, 0, 0);
  vec3 flat1 = up < .999 ? normalize(cross(vec3(0, 0, 1), N)) : vec3(1, 0, 0);
  if (typ == 99) { vec3 e = normalize(cross(N, abs(N.z) < .9 ? vec3(0, 0, 1) : vec3(1, 0, 0))); t = e; vec3 b = cross(N, e); sl.y = marks(vec2(dot(p, b), dot(p, e)), 9., 700., .035, 60., fp, vb); }
  else if (typ == 1) {       // stripes: a wheel dragged in parallel passes; each leaves a shallow hollow and a fan of curved cuts
    const float W = 4., ang = .42, pitch = .07; float ca = cos(ang), sa = sin(ang); vec2 g = vec2(ca * p.x + sa * p.y, -sa * p.x + ca * p.y); float x = g.x / W, i = floor(x), u = x - i - .5, Rw = W * 1.25, off = u * W + .42 * W, ry = sqrt(Rw * Rw - off * off); vec2 rad = vec2(off, ry) / Rw;
    float ac = g.y + h21(vec2(i, 3.)) * 5. - ry, ph = ac / pitch + vn(vec2(ac * 3., i * 7.)) * .30, j = floor(ph), w = ph - j, h = h21(vec2(j, i)), fa = clamp(length(vec2(dFdx(ac), dFdy(ac))), .4 * fp, 4. * fp) / pitch, k = clamp(.8 * fa, .02, .5), vis = 1. - smoothstep(.25, .9, fa);
    float lip = smoothstep(.80 - k, .92, w) * smoothstep(1. + k * .3, .96 - k * .5, w), ridge = (w - .5) * (.09 + .07 * h) - lip * (.09 + .13 * h); vec2 gt = vec2(-rad.y, rad.x); t = vec3(ca * gt.x - sa * gt.y, sa * gt.x + ca * gt.y, 0.);
    float al = atan(off, ry) * Rw; sl.y -= ridge * vis; vb += .0030 * (1. - vis); sl.y += marks(vec2(ac, al), lo * 2.5, hi, s, 26., max(fp, fa * pitch), vb); // one pass bites into the next: its cuts end in a row of small teeth, and the step throws a dark line. A pixel wider than the line keeps its share of the dark
    float tooth = mix(.5, w, vis) * .055, gap = (.5 - abs(u)) * W, line = .045, px = max(fp, 1e-4), band = u > 0. ? clamp((tooth + line - gap) / px + .5, 0., 1.) - clamp((tooth - gap) / px + .5, 0., 1.) : 0.; dark *= 1. - .80 * band; float seam = (u > 0. ? band : 0.) * .22; vec2 hs = vec2(u * .15 - seam, 0.); vec2 bb = -rad; sl += vec2(dot(hs, gt), dot(hs, bb)); dark *= 1. - .45 * lip * vis * (.4 + .6 * h); }
  else if (typ == 2) {       // overlapping turned spots, each lying on the last
    const vec2 D = vec2(.56, .47); const float Rr = .41; vec2 jj = floor(p.xy / D), e = vec2(1., 0.); float er_ = 9., id = 0.; for (float y = -1.; y <= 1.; y++) { float iy = jj.y + y, odd = mod(iy, 2.) * .5; for (float x = -1.; x <= 2.; x++) { float ix = jj.x + x; vec2 h = h22(vec2(ix, iy)); vec2 d = p.xy - (vec2(ix + odd, iy + .5) + (h - .5) * .06) * D; float l = length(d); if (l < Rr) { e = d; er_ = l; id = h.x; } } }
    float r1 = max(er_, .003); vec2 k = e / r1; t = vec3(-k.y, k.x, 0.); float pv = 1. - smoothstep(.03, .16, fp); sl.y += marks(vec2(r1, atan(e.y, e.x) * .3 + id * 90.), lo, hi, s, 30., fp, vb); sl.y -= pv * (r1 / Rr * .10 - .05 - smoothstep(.93, 1., r1 / Rr) * .20); vb += .0016 * (1. - pv); dark *= 1. - .25 * smoothstep(.95, 1., r1 / Rr) * pv; }
  else if (typ == 3) {       // rays from the middle, a little swept
    float sw = .10, tc = 1. / sqrt(1. + sw * sw); vec2 d = (er + et * sw) * tc; float a = th - log(max(R, .02)) * sw; t = vec3(d, 0.); float ar = P1.y * .7, fr = fp * ar / max(R, .2); sl.y += marks(vec2(a * ar, R), lo, hi, s, 34., fr, vb);
    for (float k = 0.; k < 3.; k++) { float n = 170. * exp2(k), c = a / 6.2831853 * n + k * .37, j = floor(c), h = h21(vec2(j, 31. + k)), g = h21(vec2(j, 57. + k)), wd = .10 + .30 * g, e = (c - j - .5) / wd, len = smoothstep(.0, .12, sin(R * (1.1 + 2.2 * g) + h * 40.) + .75), v = 1. - smoothstep(.12, .5, fp * n / (6.2831853 * max(R, .2))); if (h > .55 && abs(e) < 1.) { sl.y += e * (1. - e * e) * .42 * (h - .4) * len * v; dark *= 1. - .22 * (1. - e * e) * len * v * g; } vb += .0007 * (1. - v); } }
  else if (typ == 4) {       // turned about its own axis: rings on a face, lines round a wall
    vec3 T1 = vec3(et, 0.); t = normalize(T1 - N * dot(T1, N) + 1e-6); float radial = abs(dot(N.xy, er)); if (up < .5 && radial < .8) { t = flat1; sl.y += marks(vec2(p.z, dot(p, flat1)), 14., hi, s, 40., fp, vb); } else sl.y += marks(vec2(R * up + p.z * (1. - up), th * max(R, .1)), lo, hi, s, 60., fp, vb); }
  else if (typ == 5) {       // straight grain; level lines on a wall
    if (up > .6) { float ca = cos(.35 + seed), sa = sin(.35 + seed); t = vec3(ca, sa, 0.); sl.y += marks(vec2(-sa * p.x + ca * p.y, ca * p.x + sa * p.y), lo, hi, s, 50., fp, vb); } else { t = flat1; sl.y += marks(vec2(p.z, dot(p, flat1)), lo * 1.5, hi, s, 50., fp, vb); } }
  else if (typ == 6) {       // no direction on a face; a round floor keeps rings, a milled wall the upright lines of the cutter
    if (up > .5) { if (P1.z > .5) { t = vec3(et, 0.); sl.y += marks(vec2(R, th * R), 5., hi, .040, 70., fp, vb); } else sl += grit(p.xy, lo, hi, s, fp, vt); vb += vt; }
    else if (M2.w > .5) { t = vec3(0., 0., 1.); t = normalize(t - N * N.z); sl.y += marks(vec2(dot(p.xy, vec2(.83, .56)) + vn(p.xy * 2.) * .2, p.z), 8., 700., .050, 60., fp, vb); } else { t = flat1; sl.y += marks(vec2(p.z, dot(p, flat1)), 14., hi, s, 60., fp, vb); } }
  else if (typ == 10) { t = flat1; sl.y += marks(vec2(p.z, th * R), lo, hi, s, 400., fp, vb); }
  else if (typ == 0) {       // polished: almost nothing, never nothing; a lapped face is a very flat dome, so the edge of a card crosses it
    sl += grit(p.xy + p.z, lo, hi, s, fp, vt); vb += vt; if (up > .98) { vec2 d = min(R, 2.4) * er * M2.y + (h22(vec2(seed * 917., 3. + float(vId.x))) - .5) * M2.w; t = vec3(1, 0, 0); sl -= vec2(d.x, d.y * sign(N.z)); } else t = flat1; }
  t = normalize(t - N * dot(t, N)); vec3 b = cross(N, t), n = normalize(N - t * sl.x - b * sl.y); float nv = dot(n, Vk); if (nv < .04) { n = normalize(n + Vk * (.05 - nv)); nv = max(dot(n, Vk), .04); }
  float at = sqrt(a0 * a0 + 2. * vt + curve), ab = sqrt(a0 * a0 + 2. * vb + curve); vec3 rk = 2. * nv * n - Vk;
  // back to the movement
  vec3 bt = cross(n, t), dT = 2. * (dot(t, Vk) * n + nv * t) * at, dB = 2. * (dot(bt, Vk) * n + nv * bt) * ab, r = rk, nM = n, NM = N; if (side_) { r = r.zxy; nM = nM.zxy; NM = NM.zxy; dT = dT.zxy; dB = dB.zxy; } if (!cap) { r = r * K; nM = nM * K; NM = NM * K; dT = dT * K; dB = dB * K; }
  // what stands in the way: the open part of the sky is a cone about the normal, and the mirror ray is in it or not
  float rough = max(at, ab), cone = sqrt(max(1. - open, 0.)), wide = .16 + .55 * rough, see = smoothstep(cone - wide, cone + wide, dot(NM, r) + .06); see *= smoothstep(.0, .10, open); see = mix(see, open, .25); vec2 sky = cap ? vec2(1.) : mix(reach(Q, NM, r), vec2(1.), vX.x); see *= smoothstep(.10, .62, sky.y); open *= mix(.35, 1., smoothstep(.0, .5, sky.x));
  vec3 col; float F = pow(1. - nv, 5.);
  if (typ == 7 || typ == 8) {      // not a metal: a body colour under a clear skin
    vec3 c = f0; vec2 g = vec2(0.); float v = 0.; if (typ == 8) { float w = vn(vec2(p.x * .05, p.y * .7)) * .6 + vn(vec2(p.x * .2, p.y * 3.1)) * .4, pore = vn(vec2(p.x * .8, p.y * 14.)); c = mix(vec3(.020, .010, .006), vec3(.095, .047, .024), smoothstep(-.7, .7, w + pore * .25)); c *= 1. - .5 * smoothstep(.55, .8, pore) * (1. - smoothstep(.02, .3, fp)); g.y = pore * s * (1. - smoothstep(.02, .3, fp)); } else g = grit(p.xy * (up > .5 ? 1. : .5) + p.z, lo, hi, s, fp, v);
    n = normalize(n - vec3(g, 0.)); nv = max(dot(n, Vk), .05); rk = 2. * nv * n - Vk; r = side_ ? rk.zxy * K : rk * K; float a = sqrt(a0 * a0 + 2. * v); vec3 x = vec3(2. * a, 0., 0.), y = vec3(0., 2. * a, 0.); F = M2.z + (1. - M2.z) * pow(1. - nv, 5.); vec3 lit = fill(NM) * 1.7; if (vX.z > .5) { float d = dot(vP.xy, vP.xy); lit = lit * 1.3 + vec3(1., .90, .76) * .85 * max(NM.z, 0.) * (exp(-d / 5200.) + .22 * exp(-d / 40000.)); } if (M2.y > .5) { open = 1.; see = max(see, .75); } col = c * lit * open * open + F * mirror(Q, r, x, y) * see; }
  else {
    vec3 edge = vec3(1.); if (M2.x > .5 && !cap) { float wv = vn(p.xy * .8 + seed * 9.) * .5; f0 = mix(vec3(.020, .062, .235), vec3(.034, .030, .165), smoothstep(.0, .85, 1. - nv + wv * .3)); float rim = smoothstep(.45, .62, up) * smoothstep(.985, .90, up); f0 = mix(f0, vec3(.13, .21, .52), rim * .85); edge = vec3(.42, .40, .85); }
    vec3 E = f0 + (max(edge * (1. - rough), f0) - f0) * F; vec3 near = f0 * vec3(.115, .098, .080) * (.25 + open) * (.4 + .6 * see); col = (mirror(Q, r, dT, dB) * see + near * (1. - see)) * E * dark; if (cap) { vec3 L = mirror(Q, r, dT, dB), b = cross(N, t); float m = clamp(.5 + sl.y * 9., 0., 1.); col = f0 * (.50 + .16 * m + .30 * min(L, vec3(1.6))); } }
  col += vX.y * vec3(1., .86, .62) * (.012 + .16 * pow(1. - nv0, 3.));
  if (uOut == 1) col = srgb(tone(col)); outColor = vec4(col, 1.);
}`;

// Clear bodies: ruby, oil, grease, glass. Rubies and lenses are traced: the ray is bent in, goes from wall to wall of the true body (a turned one with its cup and hole, or up to
// twelve planes), loses its green on the way, and leaves for the lamps or for what already stands behind it in the picture. The seat it is pressed in throws light back.
const CLEAR = `${HEAD}
in vec3 vP, vN, vQ; flat in ivec2 vId; in vec2 vO; flat in vec4 vX; layout(location = 0) out vec4 outColor; uniform sampler2D uBehind, uBody; uniform mat4 uProj;
${NOISE}${LIGHT}${TONE}
vec3 linear(vec3 c) { return mix(c / 12.92, pow((max(c, 0.) + .055) / 1.055, vec3(2.4)), step(vec3(.04045), c)); }
vec4 B0; int bi;
void near(float t, vec3 m, float s, inout float best, inout vec3 n, inout float seat) { if (t > 1e-5 && t < best) { best = t; n = m; seat = s; } }
void bowl(vec3 o, vec3 d, vec4 S, float z, float side, inout float best, inout vec3 n, inout float seat) {      // one end of a turned body: a flat with a hollow or a dome in it
  float a = dot(d, d); if (S.y != 0.) { vec3 c = vec3(0., 0., S.x), q = o - c; float b = dot(q, d), e = dot(q, q) - S.y * S.y, D = b * b - e; if (D > 0.) { D = sqrt(D); float t = S.y > 0. ? -b - D : -b + D; vec3 x = o + d * t; if (t > 1e-5 && length(x.xy) < S.z && (x.z - c.z) * side * sign(S.y) < 0.) near(t, (S.y > 0. ? c - x : x - c) / abs(S.y), 0., best, n, seat); } }
  if (d.z * side > 0.) { float t = (z - o.z) / d.z; vec2 x = o.xy + d.xy * t; if (S.y == 0. || length(x) >= S.z) near(t, vec3(0., 0., side), 0., best, n, seat); } }
float leave(vec3 o, vec3 d, out vec3 n, out float seat) {
  float best = 1e3; n = -d; seat = 0.; if (B0.x > 1.5) { for (int i = 0; i < 12; i++) { if (i >= int(B0.y)) break; vec4 p = texelFetch(uBody, ivec2(bi, i + 1), 0); float k = dot(p.xyz, d); if (k > 1e-4) near(max(p.w - dot(p.xyz, o), 0.) / k + 2e-5, p.xyz, 0., best, n, seat); } return best; }
  vec4 r = texelFetch(uBody, ivec2(bi, 1), 0); o.xy -= B0.zw; float a = max(dot(d.xy, d.xy), 1e-9), b = dot(o.xy, d.xy), c = dot(o.xy, o.xy); float t = (-b + sqrt(max(b * b - a * (c - r.x * r.x), 0.))) / a; near(t, vec3((o.xy + d.xy * t) / r.x, 0.), 1., best, n, seat);
  if (r.w > 0.) { float D = b * b - a * (c - r.w * r.w); if (D > 0.) { t = (-b - sqrt(D)) / a; near(t, vec3(-(o.xy + d.xy * t) / r.w, 0.), 0., best, n, seat); } }
  bowl(o, d, texelFetch(uBody, ivec2(bi, 2), 0), r.z, 1., best, n, seat); bowl(o, d, texelFetch(uBody, ivec2(bi, 3), 0), r.y, -1., best, n, seat); return best; }
#if LEVEL == 0
#define TURNS 3
#elif LEVEL == 1
#define TURNS 5
#else
#define TURNS 8
#endif
void main() {
  bool cap = false;
#ifdef CUT
  float cutAt = dot(uBlade.xyz, vQ) - uBlade.w; if (vX.z < .5) { if (cutAt > 0.) discard; cap = !gl_FrontFacing; } else if (!gl_FrontFacing) discard;
#endif
  vec4 A = texelFetch(uPiece, ivec2(vId.x, 0), 0), B = texelFetch(uPiece, ivec2(vId.x, 1), 0), C = texelFetch(uPiece, ivec2(vId.x, 2), 0); mat3 K = mat3(A.xyz, B.xyz, C.xyz);
  vec4 P0 = texelFetch(uPatch, ivec2(vId.y & 1023, (vId.y >> 10) * 2), 0); int mat = int(P0.x + .5); vec4 M0 = texelFetch(uMat, ivec2(mat, 0), 0), M1 = texelFetch(uMat, ivec2(mat, 1), 0), E5 = texelFetch(uPiece, ivec2(vId.x, 5), 0); bi = int(texelFetch(uPiece, ivec2(vId.x, 8), 0).x + .5) - 1;
  vec3 Q = vQ, V = uEye - vQ, p = vP; float dist = length(V); V /= dist; vec3 N = normalize(vN) * K;
#ifdef CUT
  if (cap) { float t = -cutAt / dot(uBlade.xyz, V); Q += V * t; N = uBlade.xyz; p += K * (V * t); }
#endif
  float nv = max(dot(N, V), .03), ior = M1.z, eta = 1. / ior, f0 = (ior - 1.) / (ior + 1.); f0 *= f0; float F = f0 + (1. - f0) * pow(1. - nv, 5.), open = mix(vO.x, vO.y, vX.x), a = M1.x + .002; vec3 dn = fwidth(N); a = sqrt(a * a + min(dot(dn, dn) * .2, .05)); if (cap) open = .9;
  vec3 r = reflect(-V, N), x = normalize(cross(r, abs(r.z) < .9 ? vec3(0, 0, 1) : vec3(1, 0, 0))), y = cross(r, x); float cone = sqrt(max(1. - open, 0.)), see = mix(smoothstep(cone - .25, cone + .25, dot(N, r) + .06), open, .3); if (!cap) see *= mix(smoothstep(.10, .62, reach(Q, N, r).y), 1., vX.x);
  vec3 spec = F * mirror(Q, r, x * 2. * a, y * 2. * a) * see, d = refract(-V, N, eta), k = -log(M0.rgb) / M1.y, col = vec3(0.);
  if (bi >= 0) { B0 = texelFetch(uBody, ivec2(bi, 0), 0); vec3 o = p + (K * d) * 1e-4, e = K * d, w = vec3(1. - F), n; float seat, way = 0., fp = dist * uPix;
    for (int i = 0; i < TURNS; i++) { float t = leave(o, e, n, seat); if (t > 50.) break; w *= exp(-k * t); way += t; o += e * t; if (seat > .5) { w *= vec3(.62, .56, .48); e = reflect(e, n); o += e * 1e-4; continue; }      // the wall of the seat: bright metal behind the stone
      vec3 g = refract(e, -n, ior); if (dot(g, g) < .5) { e = reflect(e, n); o += e * 1e-4; continue; } float c = dot(g, n), f = f0 + (1. - f0) * pow(1. - c, 5.); vec3 G = g * K, X = vec3(dot(A, vec4(o, 1.)), dot(B, vec4(o, 1.)), dot(C, vec4(o, 1.))), L;
      if (dot(G, V) < -.05) { vec4 s = uProj * vec4(X + G * .30, 1.); L = texture(uBehind, clamp(s.xy / s.w * .5 + .5, .001, .999)).rgb; if (uOut == 1) L = linear(L) * 1.15; } else L = lamp(uRoom * (G + X * ${f(1 / TENT.reach)}), .05) * mix(open, 1., .25) * smoothstep(-.25, .25, G.z * sign(N.z + .001) + .15);
      col += w * (1. - f) * L; w *= f; e = reflect(e, n); o += e * 1e-4; }
    // chromium gives back red for the green it takes: the stone glows a little wherever light falls on it. From afar the stone is smaller than what is seen in it, and its mean colour stands in
    if (M0.g < .2) { vec3 glow = vec3(.34, .006, .040) * (fill(N) * .5 + .5 * lamp(uRoom * N, .9)).r * (1. - exp(-way * 3.)) * (.35 + .65 * open); float far = smoothstep(.02, .09, fp); col = mix(col, vec3(dot(col, vec3(.5, .3, .2))) * vec3(1.05, .045, .20), far * .8) + glow * mix(.55, 1.1, far) + vec3(.55, .03, .16) * pow(1. - nv, 2.5) * open * fill(N).g; } else col += w * M0.rgb * .05 * open; col += spec; }
  else { float run = E5.a / max(abs(dot(d, N)), .3); vec4 s = uProj * vec4(Q + d * run, 1.); vec3 L = texture(uBehind, clamp(s.xy / s.w * .5 + .5, .001, .999)).rgb; if (uOut == 1) L = linear(L); col = mix(L * exp(-k * run), M0.rgb * fill(N) * open * .5, M1.w) * (1. - F) + spec; }
  col += vX.y * vec3(1., .86, .62) * (.01 + .12 * pow(1. - nv, 3.)); if (uOut == 1) col = srgb(tone(col)); outColor = vec4(col, 1.);
}`;

/** One material a class of finish and a use: which = 'metal', 'clear' or 'depth'; cut: with the blade. All share the uniforms handed in. */
export function material(which, uniforms, { level = 1, cut = false, vertex = VERT, defines = {} } = {}) {
  const m = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: vertex, fragmentShader: which === 'depth' ? DEPTH : which === 'clear' ? CLEAR : FRAG, uniforms, defines: { LEVEL: level, ...(cut ? { CUT: 1 } : {}), ...defines }, name: `${which}${cut ? ' cut' : ''}` });
  m.side = cut ? THREE.DoubleSide : THREE.FrontSide; m.forceSinglePass = true; m.toneMapped = false; if (which === 'depth') m.colorWrite = false; else if (which !== 'clear') { m.depthWrite = false; m.depthFunc = THREE.LessEqualDepth; } else { m.transparent = true; } return m;
}

// The light round one part: its shape is drawn flat into a picture of its own, and a line of light runs where that picture ends.
const MASK = `precision highp float; in vec3 vQ; flat in vec4 vX; uniform vec4 uBlade; out vec4 o; void main() {
#ifdef CUT
  if (vX.z < .5 && dot(uBlade.xyz, vQ) > uBlade.w) discard;
#endif
  o = vec4(1.); }`;
export function maskMaterial(uniforms, { cut = false, vertex = VERT, level = 1 } = {}) { return Object.assign(new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: vertex, fragmentShader: MASK, uniforms, defines: { LEVEL: level, ...(cut ? { CUT: 1 } : {}) }, side: THREE.DoubleSide, name: 'mask' }), { depthTest: false, depthWrite: false, toneMapped: false }); }
export function rimMaterial() { return new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, transparent: true, depthTest: false, depthWrite: false, toneMapped: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, uniforms: { uMask: { value: null }, uStep: { value: new THREE.Vector2() }, uRim: { value: 1 } }, vertexShader: 'in vec3 position; out vec2 v; void main() { v = position.xy * .5 + .5; gl_Position = vec4(position.xy, 0., 1.); }',
  fragmentShader: `precision highp float; in vec2 v; out vec4 o; uniform sampler2D uMask; uniform vec2 uStep; uniform float uRim; void main() { float near = 0., far = 0., in_ = texture(uMask, v).r; for (int i = 0; i < 12; i++) { float a = float(i) * .5236; vec2 d = vec2(cos(a), sin(a)) * uStep; near += texture(uMask, v + d * 1.1).r; far += texture(uMask, v + d * 5.).r; } near /= 12.; far /= 12.;
    float line = 1. - abs(2. * near - 1.); line = smoothstep(.12, .75, line); float halo = (1. - in_) * smoothstep(0., .6, far) * .16; float k = clamp(line * .92 + halo, 0., 1.) * uRim; o = vec4(vec3(1., .86, .60) * k, line * .85 * uRim); }` }); }

// The faces the blade opens (page/src/section.js draws their outlines): freshly milled, each in the metal of its own part, and the brightest thing in the picture. A plated part keeps a thin bright skin at its edge.
const CUTFACE = `${HEAD}
in vec3 vQ; flat in int vId; out vec4 outColor;
${NOISE}${LIGHT}${TONE}
void main() { vec4 E = texelFetch(uPiece, ivec2(vId, 5), 0), W = texelFetch(uPiece, ivec2(vId, 9), 0), X = texelFetch(uPiece, ivec2(vId, 4), 0); vec3 N = uBlade.xyz, V = uEye - vQ; float dist = length(V); V /= dist;
#ifdef EDGE
  vec3 col = W.y > .5 ? vec3(.80, .78, .74) : E.rgb * .10; outColor = vec4(uOut == 1 ? srgb(tone(col)) : col, W.y > .5 ? .9 : .75);
#else
  vec3 t = normalize(cross(N, abs(N.z) < .9 ? vec3(0., 0., 1.) : vec3(1., 0., 0.))), b = cross(N, t); float nv = max(dot(N, V), .06), fp = dist * uPix / sqrt(nv), vb = 0.; vec2 q = vec2(dot(vQ, b), dot(vQ, t)); vec3 col, f0 = E.rgb;
  if (W.x < .5) { float sl = marks(q, 7., 500., .030, 70., fp, vb), a = sqrt(.017 + 2. * vb); vec3 n = normalize(N - b * sl), r = reflect(-V, n), L = min(mirror(vQ, r, t * a * 2., b * a * 2.), vec3(1.7)); float slope = .5 + .5 * dot(normalize(uRoom * N), normalize(vec3(-.45, -.6, .66))); col = f0 * (.40 + .22 * slope + .30 * L) * (1. + clamp(sl * 5., -.12, .12)); }
  else if (W.x < 1.5) { vec3 r = reflect(-V, N); col = f0 * (.30 + .45 * pow(1. - nv, 2.)) + .06 * lamp(uRoom * r, .03); }      // ruby, oil: a clear body opened, its own colour deep and a glint on the polished cut
  else col = f0 * (.9 * fill(N) + .35);
  col += X.y * vec3(1., .86, .62) * .08; outColor = vec4(uOut == 1 ? srgb(tone(col)) : col, 1.);
#endif
}`;
export function sectionMaterial(uniforms, edge = false, level = 1) { const m = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, uniforms, defines: { LEVEL: level, ...(edge ? { EDGE: 1 } : {}) }, vertexShader: 'precision highp float; uniform mat4 modelViewMatrix, projectionMatrix; in vec3 position; in float piece; out vec3 vQ; flat out int vId; void main() { vQ = position; vId = int(piece + .5); gl_Position = projectionMatrix * (modelViewMatrix * vec4(position, 1.)); }', fragmentShader: CUTFACE, side: THREE.DoubleSide, name: edge ? 'edge of the cut' : 'cut face' }); m.toneMapped = false; m.polygonOffset = true; m.polygonOffsetFactor = -1; m.polygonOffsetUnits = -4; m.transparent = edge; m.depthWrite = !edge; m.depthFunc = THREE.LessEqualDepth; m.forceSinglePass = true; return m; }
