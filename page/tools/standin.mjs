// Stand-in shapes in the right places, used only until build/movement.glb and build/geometry.json exist.
// Arbor positions are the measured ones (validation/outside/arbor_positions.csv); the rest is a sketch.
import * as T from 'three';

export const rot = (a, [x, y]) => [x * Math.cos(a) - y * Math.sin(a), x * Math.sin(a) + y * Math.cos(a)];
export const POS = { centre: [0, 0], barrel: [4.491, 8.363], third: [-6.286, 2.374], fourth: [-10.249, 0], escape: [-10.679, -4.398], pallet: [-7.981, -6.812], balance: [-4.29, -10.111], crown_wheel: [11.142, 0] };

export function escapement(C) {
  const N = 15, half = Math.PI / 6, R = C * Math.cos(half), W = [0, -C];
  // club tooth wheel turning anticlockwise, tip locked on the entry stone when psi = 0
  const a0 = Math.PI / 2 - half, pitch = 2 * Math.PI / N, outer = [];
  const P = (r, a) => [r * Math.cos(a), r * Math.sin(a)];
  for (let i = 0; i < N; i++) {
    const a = a0 + i * pitch, w = .062;                                   // toe at a (leading), heel behind it
    outer.push(P(R * .80, a - .195), P(R * .845, a - .15), P(R * .93, a - .118), P(R * 1.028, a - w), P(R, a), P(R * .985, a - .006), P(R * .90, a - .045), P(R * .82, a - .075), P(R * .797, a - .115));
  }
  outer.reverse();
  // stones: o lock corner, t towards the let-off corner, n outward from the impulse face
  const stone = (sgn) => {
    const ang = Math.PI / 2 - sgn * half, o = [W[0] + R * Math.cos(ang), W[1] + R * Math.sin(ang)];
    const move = [-Math.sin(ang), Math.cos(ang)], rad = [Math.cos(ang), Math.sin(ang)];
    const lift = sgn > 0 ? -.13 : .13, wdt = .42;                          // face leans so the tooth pushes it
    const t = rot(sgn > 0 ? -.2 : -.32, move), n = rot(Math.PI / 2 * 1, t).map(v => v);
    const nn = (n[0] * rad[0] + n[1] * rad[1]) > 0 ? n.map(v => -v) : n;
    const body = rot(.22 * (sgn > 0 ? -1 : 1) * 0 + (sgn > 0 ? -.23 : .0), rad);
    const e = [o[0] + t[0] * wdt, o[1] + t[1] * wdt];
    const L = 1.5; void lift;
    return { o, t, n: nn, poly: [o, e, [e[0] + body[0] * L, e[1] + body[1] * L], [o[0] + body[0] * L, o[1] + body[1] * L]] };
  };
  return { C, R, W, outer, entry: stone(1), exit: stone(-1), pitch };
}

const shape = pts => { const s = new T.Shape(); pts.forEach((p, i) => i ? s.lineTo(...p) : s.moveTo(...p)); s.closePath(); return s; };
const hole = (s, x, y, r) => { const h = new T.Path(); h.absarc(x, y, r, 0, Math.PI * 2, true); s.holes.push(h); };
const ext = (s, z0, z1, bevel = .04, seg = 32, bs = 1) => { const g = new T.ExtrudeGeometry(s, { depth: z1 - z0 - 2 * bevel, bevelEnabled: bevel > 0, bevelThickness: bevel, bevelSize: bevel, bevelOffset: -bevel, bevelSegments: bs, curveSegments: seg }); g.translate(0, 0, z0 + bevel); return g; };
const disc = (r, z0, z1, x = 0, y = 0, b = .04, seg = 64) => { const s = new T.Shape(); s.absarc(x, y, r, 0, Math.PI * 2); return ext(s, z0, z1, b, seg); };
const ring = (r, ri, z0, z1, x = 0, y = 0, b = .03, seg = 64) => { const s = new T.Shape(); s.absarc(x, y, r, 0, Math.PI * 2); hole(s, x, y, ri); return ext(s, z0, z1, b, seg); };
const merge = gs => { const pos = [], nor = []; for (let g of gs) { g = g.index ? g.toNonIndexed() : g; pos.push(...g.attributes.position.array); nor.push(...g.attributes.normal.array); } const m = new T.BufferGeometry(); m.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); m.setAttribute('normal', new T.Float32BufferAttribute(nor, 3)); return m; };

function gear(n, ro, ri, spokes, z0, z1, hub) {
  const pts = [], m = 2 * ro / (n + 2), rf = ro - 2.3 * m;
  for (let i = 0; i < n; i++) { const a = i / n * 2 * Math.PI, p = 2 * Math.PI / n; for (const [f, r] of [[-.27, rf], [-.235, ro - m], [-.1, ro - .12 * m], [0, ro], [.1, ro - .12 * m], [.235, ro - m], [.27, rf]]) pts.push([r * Math.cos(a + f * p), r * Math.sin(a + f * p)]); }
  const s = shape(pts);
  if (spokes) for (let k = 0; k < spokes; k++) {
    const h = new T.Path(), a = k / spokes * 2 * Math.PI, w = .32;
    const a1 = a + w / ri, a2 = a + 2 * Math.PI / spokes - w / ri, b1 = a + w / hub * .8, b2 = a + 2 * Math.PI / spokes - w / hub * .8;
    h.absarc(0, 0, ri, a1, a2, false); h.absarc(0, 0, hub, b2, b1, true); h.closePath(); s.holes.push(h);
  }
  return ext(s, z0, z1, .015, 24);
}

export function build(geo) {
  const G = geo?.escapement, parts = [], C = Math.hypot(POS.escape[0] - POS.pallet[0], POS.escape[1] - POS.pallet[1]), E = escapement(C);
  const wb = [POS.balance[0] - POS.escape[0], POS.balance[1] - POS.escape[1]], ang = Math.atan2(wb[1], wb[0]) - Math.PI / 2;
  const add = (id, g, material, finish, at = [0, 0, 0], rotor = null) => parts.push({ id, geometry: g, material, finish, at, rotor });
  const mp = new T.Shape(); mp.absarc(0, 0, 18.6, 0, 2 * Math.PI);
  add('main_plate', ext(mp, -1.6, 0, .12, 160), 'brass', 'perlage nickel');
  // bridges
  const arcShape = (pts, r = .8) => { const s = new T.Shape(); const n = pts.length; for (let i = 0; i < n; i++) { const a = pts[(i + n - 1) % n], b = pts[i], c = pts[(i + 1) % n]; const u = [a[0] - b[0], a[1] - b[1]], v = [c[0] - b[0], c[1] - b[1]], lu = Math.hypot(...u), lv = Math.hypot(...v), q = Math.min(r, lu / 2.1, lv / 2.1); const p1 = [b[0] + u[0] / lu * q, b[1] + u[1] / lu * q], p2 = [b[0] + v[0] / lv * q, b[1] + v[1] / lv * q]; i ? s.lineTo(...p1) : s.moveTo(...p1); s.quadraticCurveTo(...b, ...p2); } s.closePath(); return s; };
  const polar = (r, a) => [r * Math.cos(a * Math.PI / 180), r * Math.sin(a * Math.PI / 180)];
  const arc = (r, a, b, n = 24) => Array.from({ length: n + 1 }, (_, i) => polar(r, a + (b - a) * i / n));
  const bb = arcShape([...arc(18, -38, 112, 40), [-3.6, 9], [-1.8, 3.2], [2.2, 1.8], [2.6, -2.6], [6, -6]], .5); hole(bb, ...POS.barrel, .7);
  add('barrel_bridge', ext(bb, 1.0, 2.55, .14, 40, 2), 'brass', 'geneva nickel');
  const tb = arcShape([...arc(18, 122, 192, 26), [-14.6, -1.6], [-12.9, -5.6], [-9.6, -5.2], [-7.6, -1.6], [-1.2, -2.3], [1.9, -1.4], [1.6, 1.3], [-2.4, 2.6], [-4.2, 9.2]], .5);
  for (const k of ['centre', 'third', 'fourth', 'escape']) hole(tb, ...POS[k], .62);
  add('train_wheel_bridge', ext(tb, 1.0, 2.55, .14, 40, 2), 'brass', 'geneva nickel');
  for (const k of ['centre', 'third', 'fourth', 'escape']) add('jewel_' + k + '_upper', (() => { const pts = [[.09, -.12], [.6, -.12], [.6, .1], [.35, .12], [.12, 0], [.09, -.12]].map(p => new T.Vector2(...p)); const g = new T.LatheGeometry(pts, 40); g.rotateX(Math.PI / 2); return g; })(), 'ruby', 'polished', [...POS[k], 2.42]);
  // keyless and winding
  add('ratchet_wheel', gear(48, 5.6, 0, 0, 2.6, 3.05, 0), 'steel', 'sunburst', [...POS.barrel, 0], 'ratchet');
  add('crown_wheel', gear(30, 3.45, 0, 0, 2.6, 3.0, 0), 'steel', 'sunburst', [...POS.crown_wheel, 0], 'crown_wheel');
  const cr = []; for (let i = 0; i < 36; i++) { const a = i / 36 * 2 * Math.PI; cr.push([3.1 * Math.cos(a), 3.1 * Math.sin(a)], [3.35 * Math.cos(a + .06), 3.35 * Math.sin(a + .06)], [3.35 * Math.cos(a + .12), 3.35 * Math.sin(a + .12)]); }
  const cg = ext(shape(cr), 0, 3.2, .3, 12, 3); cg.rotateY(Math.PI / 2);
  add('winding_crown', cg, 'steel', 'polished', [22.4, 0, -.6], 'stem');
  const stem = new T.CylinderGeometry(.7, .7, 8, 24); stem.rotateZ(Math.PI / 2); add('winding_stem', stem, 'steel', 'polished', [19, 0, -.6], 'stem');
  // screws
  const screws = [[15.4, 4.8], [9.2, 14.2], [-1.6, 15.5], [-13.6, 9.6], [-15.8, .8], [14.4, -7.4], [1.6, -16.6]];
  const sg = (r) => { const a = new T.Shape(); a.absarc(0, 0, r, .09, Math.PI - .09); a.closePath(); const b = new T.Shape(); b.absarc(0, 0, r, Math.PI + .09, 2 * Math.PI - .09); b.closePath(); return merge([ext(a, 0, .3, .05, 24), ext(b, 0, .3, .05, 24), disc(r * .95, 0, .12)]); };
  screws.forEach((p, i) => { const g = sg(.95); g.rotateZ(i * 1.7 + .4); add('screw_' + (i + 1), g, 'steel', 'blued', [...p, i > 5 ? 3.1 : 2.55]); });
  const s2 = sg(1.0); add('screw_ratchet', s2, 'steel', 'polished', [...POS.barrel, 3.05], 'ratchet');
  // train
  add('barrel', gear(78, 8.1, 0, 0, .05, .5, 0), 'brass', 'gilt', [...POS.barrel, 0], 'barrel'); add('barrel_cover', disc(7.4, .5, .95), 'brass', 'gilt', [...POS.barrel, 0], 'barrel');
  add('centre_wheel', gear(80, 5.3, 4.5, 4, .55, .78, 1), 'brass', 'gilt', [0, 0, 0], 'centre');
  add('third_wheel', gear(75, 3.75, 3.1, 4, .22, .42, .8), 'brass', 'gilt', [...POS.third, 0], 'third');
  add('fourth_wheel', gear(80, 3.95, 3.3, 4, .72, .9, .8), 'brass', 'gilt', [...POS.fourth, 0], 'fourth');
  // escapement: real profiles from build/geometry.json when they are there
  const zW = .62, hw = G ? G.escape_wheel.thickness / 2 : .07, hf = G ? G.fork.thickness / 2 : .1, hs = G ? G.stones.entry.thickness / 2 : .17, zL = zW, at = (g, id) => { g.rotateZ(ang); return g; };
  if (G) for (const k of ['entry', 'exit']) { const s = G.stones[k], o = s.locking_corner, e = s.letoff_corner, l = Math.hypot(e[0] - o[0], e[1] - o[1]); E[k] = { o, t: [(e[0] - o[0]) / l, (e[1] - o[1]) / l], n: s.normal_impulse, w: l, poly: s.outline }; }
  let ews;
  if (G) { ews = shape(G.escape_wheel.outline); for (const w of G.escape_wheel.windows) { const h = new T.Path(); w.forEach((p, i) => i ? h.lineTo(...p) : h.moveTo(...p)); h.closePath(); ews.holes.push(h); } hole(ews, 0, 0, G.escape_wheel.bore / 2); }
  else { ews = shape(E.outer); for (let k = 0; k < 4; k++) { const h = new T.Path(), a = k * Math.PI / 2, r1 = E.R * .68, r0 = .62; h.absarc(0, 0, r1, a + .13, a + Math.PI / 2 - .13, false); h.absarc(0, 0, r0, a + Math.PI / 2 - .4, a + .4, true); h.closePath(); ews.holes.push(h); } hole(ews, 0, 0, .2); }
  add('escape_wheel', at(ext(ews, zW - hw, zW + hw, .004, 48, 3)), 'steel', 'black polished', [...POS.escape, 0], 'escape');
  add('escape_pinion', gear(8, .5, 0, 0, .7, 1.6, 0), 'steel', 'polished', [...POS.escape, 0], 'escape');
  // lever: one outline, stones
  const nl = Math.hypot(POS.balance[0] - POS.pallet[0], POS.balance[1] - POS.pallet[1]) - .8;
  let lev = shape([[-.24, nl - .5], [-.42, nl - .28], [-.40, nl + .12], [-.22, nl], [-.22, nl - .36], [.22, nl - .36], [.22, nl], [.40, nl + .12], [.42, nl - .28], [.24, nl - .5], [.16, .8], [.5, .42],
    [1.25, .3], [2.35, .12], [2.5, -.1], [2.0, -.42], [1.45, -.5], [.7, -.32], [0, -.42], [-.7, -.32], [-1.45, -.5], [-2.0, -.42], [-2.5, -.1], [-2.35, .12], [-1.25, .3], [-.5, .42], [-.16, .8]]);
  hole(lev, 0, 0, .15);
  if (G) { lev = shape(G.fork.outline); hole(lev, 0, 0, .17); }
  add('pallet_fork', at(ext(lev, zL - hf, zL + hf, .012, 32, 3)), 'steel', 'black polished', [...POS.pallet, 0], 'lever');
  if (G) add('guard_pin', at(ext(shape(G.fork.guard_pin.outline), zL + .16, zL + .28, .01, 8)), 'brass', 'gilt', [...POS.pallet, 0], 'lever');
  const stg = (s) => { const g = ext(shape(s.poly), zL - hs, zL + hs, .005, 8, 3); g.rotateZ(ang); return g; };
  add('pallet_stone_entry', stg(E.entry), 'ruby', 'polished', [...POS.pallet, 0], 'lever'); add('pallet_stone_exit', stg(E.exit), 'ruby', 'polished', [...POS.pallet, 0], 'lever');
  const pa = new T.CylinderGeometry(.14, .14, 1.5, 24); pa.rotateX(Math.PI / 2); pa.translate(0, 0, .75); add('pallet_arbor', pa, 'steel', 'polished', [...POS.pallet, 0], 'lever');
  // balance
  const rr = 7, zr = 1.75; const parts2 = [ring(rr, rr - .62, zr - .25, zr + .25, 0, 0, .05, 160)];
  for (const s of [0, Math.PI]) { const a = new T.BoxGeometry(6.4, .62, .22); a.translate(3.2, 0, zr); a.rotateZ(s); parts2.push(a); }
  parts2.push(ring(.95, .3, zr - .12, zr + .12)); add('balance_wheel', merge(parts2), 'glucydur', 'polished gilt', [...POS.balance, 0], 'balance');
  const st = new T.LatheGeometry([[.05, -.1], [.055, .15], [.2, .22], [.28, .4], [.28, 1.5], [.55, 1.52], [.55, 1.62], [.3, 1.64], [.3, 2.2], [.2, 2.25], [.055, 2.7], [.05, 2.95]].map(p => new T.Vector2(...p)), 40); st.rotateX(Math.PI / 2); add('balance_staff', st, 'steel', 'black polished', [...POS.balance, 0], 'balance');
  const rol = G ? merge([ext((() => { const q = shape(G.roller.table_outline); hole(q, 0, 0, .27); return q; })(), 1.0, 1.16, .02), ext((() => { const q = shape(G.roller.safety_outline); hole(q, 0, 0, .27); return q; })(), .74, .98, .01)]) : ring(1.25, .27, .84, 1.0); if (G) rol.rotateZ(ang); add('roller_table', rol, 'steel', 'black polished', [...POS.balance, 0], 'balance');
  const ij = G ? at(ext(shape(G.impulse_jewel.outline), .48, 1.02, .008, 12, 2)) : disc(.2, .45, .86, 0, 0, .01, 20); if (!G) ij.translate(...rot(ang, [0, -.8]), 0); add('impulse_jewel', ij, 'ruby', 'polished', [...POS.balance, 0], 'balance');
  // cock
  const u = [Math.cos(Math.atan2(POS.balance[1], POS.balance[0])), Math.sin(Math.atan2(POS.balance[1], POS.balance[0]))];
  const ck = [[2.6, -17.6], [6.4, -16.6], [6.9, -14.4], [3, -11.6], [-2.4, -8.6], [-4.3, -8.3], [-6.1, -9.6], [-6.0, -11.4], [-3.6, -12.4], [.6, -15.2]];
  const cks = arcShape(ck, 1.1); hole(cks, ...POS.balance, .85); add('balance_cock', ext(cks, 3.0, 4.1, .14, 40, 2), 'brass', 'geneva nickel'); void u;
  add('jewel_cap_balance_upper', (() => { const g = new T.SphereGeometry(1.0, 40, 12, 0, Math.PI * 2, 0, .8); g.rotateX(Math.PI / 2); g.scale(.95, .95, .5); g.translate(0, 0, -.33); return g; })(), 'ruby', 'polished', [...POS.balance, 4.0]);
  const idx = arcShape([[-.4, .9], [-.35, 5.2], [0, 5.7], [.35, 5.2], [.4, .9]], .2); const ig = merge([ring(1.5, .95, 4.12, 4.4), ext(idx, 4.12, 4.36, .04, 12)]); add('regulator_index', ig, 'steel', 'polished', [...POS.balance, 0], 'index');
  return { parts, layout: { positions: POS, angle: ang, zWheel: zW, halfWheel: hw, zLever: zL, stoneHalf: hs, zRim: zr, rimR: rr, hairspring: { z: 2.45, ri: .65, ro: 3.4, turns: 13.5, h: .15, t: .035, stud: 1.2 } }, escapement: E, standin: true };
}
