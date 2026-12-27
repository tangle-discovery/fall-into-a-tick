// The hairspring, computed. Plain ES module, no dependencies, runs in node and in the page.
//
// Model: a planar, inextensible, geometrically exact elastic rod (Kirchhoff rod in the plane, Euler elastica) whose
// unstressed shape is the real spiral. It is a chain of N arcs of constant curvature. Each arc is an exact piece of a
// circle, so 200 of them hold a 13 turn spiral to far better than a micrometre. Unknowns: the tangent angle at every node
// and the force at the stud. The collet end is clamped to the staff and turns by theta. The stud end is clamped. On the
// way the spring passes between two regulator pins that touch it on one side, on the other, or not at all.
// Weight of the wire is in the energy, so its torque on the balance comes out of the same solve.
//
// Frame: origin on the staff axis, axes parallel to the movement frame (CONTRIBUTING.md), seen from +z, theta anticlockwise.
// SI inside (m, N, N m, J, kg, rad). params are movement.yaml values (mm, deg, GPa, g/cm3, mg cm2), plain or {v:..} rows.
//
//   import { makeHairspring } from './hairspring.js';
//   const s = makeHairspring(params, { bend:{at:0.93, mm:0.01}, pinGap_mm:0.015 });
//   s.solve(1.2, [0,-9.81,0])  -> { torque_Nm, force_on_staff:[Fx,Fy], com:[x,y], energy_J, shape:[[x,y]...], ... }
//   s.solve(...).touch, s.table(...).touch say whether and where two coils meet; { stuck:{ turn, count } } glues coils together
//   s.table({ thetaMax: 5.6, n: 81, gravity:[0,-9.81,0] }) -> { torque(th), stiffness(th), com(th), force(th), energy(th), inertia(th) }
//
// Sign: torque_Nm is what the spring does TO the balance, -dV/dtheta. It is negative for theta > 0.
//
// What is left out: friction of the pins and of the air on the spring, the push of coils that touch (it is reported, not solved), out of plane sag, and the
// height of an overcoil (a Breguet or Phillips curve is solved as its plan view).
//
// bend: { at, mm } or { at, kink_deg }. A pair of tweezers has left a permanent even bend over half a millimetre of wire at the
// fraction `at` of its length (0 collet, 1 stud). mm is how far the wire then stands from its healthy place at the worst spot,
// watch assembled, balance at rest. mm > 0 opens the curve there, mm < 0 (kink_deg > 0) closes it.

const TAU = Math.PI * 2, DEG = Math.PI / 180;
const val = (x, d) => { const r = (x !== null && typeof x === 'object' && 'v' in x) ? x.v : x; return r === undefined || r === null ? d : r; };

// Fallbacks for things a parameter set may not hold. All ASSUMED, listed so nobody mistakes them for data. movement.yaml's measured
// rows (outer_arc_radius, pins_angle, stud_angle) win over regulator_radius, stud_past_pins and stud_angle here.
export const HAIRSPRING_DEFAULTS = {
  regulator_radius: 3.75,       // mm, circle the pins travel on. assumed
  stud_past_pins: 28,           // deg of arc between the pins (index at 0) and the stud. assumed
  outer_arc: 99.5,              // deg of the outer end that lie on the pin circle. measured: ETA's drawing puts the dogleg at 90 to 97 deg and the stud at 203.5
  outer_bend: 14,               // deg over which the last coil steps out. The drawing shows 7 with sharp corners; a wire needs a radius. assumed
  outer_climb: 0,               // mm a turn, how fast the outer arc moves outward after the dogleg: 0 for ETA's arc about the staff
  stud_angle: 60,               // deg, direction of the stud from the staff in the movement frame. assumed until layout.py says
  hand: 1,                      // +1: the spiral runs anticlockwise from collet to stud seen from +z. assumed, read a photograph
  pin_offset: 0,                // mm, where the wire rests between the pins, 0 = middle, + = nearer the outer pin
  alpha_spring: 8.0e-6,         // 1/K, assumed for Nivarox type Fe-Ni-Cr-Be
  alpha_plate: 18.5e-6,         // 1/K, brass
  alpha_balance: 17.0e-6,       // 1/K, CuBe (Glucydur) or brass is 18.5
  thermoelastic: 9.0e-6,        // 1/K, relative change of E, set for near compensation. assumed
  reference_amplitude: 270,     // deg, the amplitude at which the free period is closed to the beat
};

// ---- small helpers -------------------------------------------------------------------------------------------------
function sincs(a) { // S = sin a / a, Q = (S - cos a)/(2a) and their first two derivatives
  const a2 = a * a;
  if (a2 < 1e-3) {
    return [1 - a2 / 6 * (1 - a2 / 20), -a / 3 * (1 - a2 / 10), -1 / 3 + a2 / 10,
      a / 6 * (1 - a2 / 10), 1 / 6 - a2 / 20, -a / 10];
  }
  const s = Math.sin(a), c = Math.cos(a), S = s / a;
  const S1 = (c - S) / a, S2 = -S - 2 * S1 / a;
  const Q = (S - c) / (2 * a), Q1 = (S1 + s) / (2 * a) - Q / a, Q2 = (S2 + c) / (2 * a) - (S1 + s) / (2 * a2) - Q1 / a + Q / a2;
  return [S, S1, S2, Q, Q1, Q2];
}
const softplus = x => x > 30 ? x : x < -30 ? 0 : Math.log1p(Math.exp(x));
const logistic = x => x > 30 ? 1 : x < -30 ? 0 : 1 / (1 + Math.exp(-x));
const softplusInt = x => { // integral of softplus, -Li2(-e^x)
  if (x < -30) return 0; if (x > 30) return x * x / 2 + Math.PI * Math.PI / 6;
  if (x > 0) return x * x / 2 + Math.PI * Math.PI / 6 - softplusInt(-x);
  let z = Math.exp(x), t = 0, p = z, sg = 1;
  if (z > 0.7) { // Simpson from a point where the series is quick
    const x0 = Math.log(0.5); let I = softplusInt(x0); const n = 20, h = (x - x0) / n;
    for (let i = 0; i <= n; i++) I += h / 3 * (i === 0 || i === n ? 1 : i % 2 ? 4 : 2) * softplus(x0 + i * h);
    return I;
  }
  for (let n = 1; n < 80; n++) { const d = sg * p / (n * n); t += d; if (Math.abs(d) < 1e-17) break; p *= z; sg = -sg; }
  return t;
};
const smooth = u => u <= 0 ? 0 : u >= 1 ? 1 : u * u * u * (10 + u * (-15 + 6 * u));
const smooth1 = u => u <= 0 || u >= 1 ? 0 : 30 * u * u * (1 - u) * (1 - u);

// ---- the unstressed shape ------------------------------------------------------------------------------------------
// Returns a fine table of [s, tangent angle] in a frame where the collet pinning point is at angle 0, spiral anticlockwise.
function restCurve(g) {
  if (g.curve.inner) return withInnerCurve(g);
  const { Rc, Ro, turns, Rreg, arc, bendArc, curve, climb } = g, s = [0], psi = [], xs = [], ys = [];
  const total = turns * TAU;
  if (curve.type === 'flat' || curve.type === 'spiral') {
    const plain = curve.type === 'spiral';
    const phi2 = plain ? total : total - arc, phi1 = plain ? total : phi2 - bendArc;
    const a = (Ro - Rc) / (plain ? total : phi1);           // the body reaches Ro where the outward step begins
    const M = Math.round(total / (0.5 * DEG)), h = total / M; let L = 0;
    const r = f => { const b = Rc + a * Math.min(f, phi1); return f <= phi1 ? b : Ro + (Rreg - Ro) * smooth((f - phi1) / bendArc) + climb * Math.max(0, f - phi2); };
    const rp = f => f < phi1 ? a : f >= phi2 ? climb : (Rreg - Ro) * smooth1((f - phi1) / bendArc) / bendArc;
    const sp = f => Math.hypot(r(f), rp(f));
    for (let i = 0; i <= M; i++) {
      const f = i * h;
      if (i) { L += h / 6 * (sp(f - h) + 4 * sp(f - h / 2) + sp(f - 1e-12)); s.push(L); }
      psi.push(f + Math.PI / 2 - Math.atan2(rp(f), r(f)));
      xs.push(r(f) * Math.cos(f)); ys.push(r(f) * Math.sin(f));
    }
    const sAt = f => { const q = Math.min(M - 1e-9, f / h), i = Math.floor(q); return s[i] + (q - i) * (s[i + 1] - s[i]); };
    return { s, psi, L, xs, ys, joints: plain ? [] : [[sAt(phi1), 6], [sAt((phi1 + phi2) / 2), 6], [sAt(phi2), 1]] };
  }
  // overcoil: Archimedean body, then a terminal curve of two arcs given by curvature
  const M = Math.round(total / (0.5 * DEG)), h = total / M, a = (Ro - Rc) / total; let L = 0;
  const sp = f => Math.hypot(Rc + a * f, a);
  for (let i = 0; i <= M; i++) {
    const f = i * h, r = Rc + a * f;
    if (i) { L += h / 6 * (sp(f - h) + 4 * sp(f - h / 2) + sp(f)); s.push(L); }
    psi.push(f + Math.PI / 2 - Math.atan2(a, r)); xs.push(r * Math.cos(f)); ys.push(r * Math.sin(f));
  }
  const { k, l } = terminalArcs(curve, Ro, psi[M], xs[M], ys[M], g, { s, xs, ys, L });
  let p = psi[M], x = xs[M], y = ys[M]; const joints = [L]; for (let j = 0; j < l.length - 1; j++) joints.push(joints[j] + l[j]);
  for (let j = 0; j < k.length; j++) {
    const m = Math.max(4, Math.ceil(l[j] / 0.02e-3)), d = l[j] / m;
    for (let i = 0; i < m; i++) {
      const pm = p + k[j] * d / 2, S = sincs(k[j] * d / 2)[0];
      x += d * S * Math.cos(pm); y += d * S * Math.sin(pm); p += k[j] * d; L += d; s.push(L); psi.push(p); xs.push(x); ys.push(y);
    }
  }
  return { s, psi, L, xs, ys, joints, terminal: { k, l } };
}

// An inner curve that meets Phillips's condition: the outer one of a coil of radius R1, drawn backwards and shrunk so that it
// ends on the collet. The body then starts at R1 = collet radius / endRadius instead of at the collet.
function withInnerCurve(g) {
  const er = g.curve.innerEndRadius ?? 0.55, R1 = g.Rc / er, body = restCurve({ ...g, Rc: R1, curve: { ...g.curve, inner: null } });
  const a = Math.PI / 2 - (body.psi[0] - Math.atan2(body.ys[0], body.xs[0]));     // slope of the spiral at its start
  // mirror the plane so that walking inward from the body turns the same way as an outer curve does
  const { k, l } = terminalArcs({ type: 'phillips', endRadius: er }, R1, Math.PI / 2 + a, R1, 0, g, { s: [0], xs: [R1], ys: [0], L: 0 });
  let p = Math.PI / 2 + a, x = R1, y = 0, L = 0; const s = [0], psi = [p], xs = [x], ys = [y];
  for (let j = 0; j < k.length; j++) { const m = Math.max(4, Math.ceil(l[j] / 0.01e-3)), d = l[j] / m; for (let i = 0; i < m; i++) { const pm = p + k[j] * d / 2, S = sincs(k[j] * d / 2)[0]; x += d * S * Math.cos(pm); y += d * S * Math.sin(pm); p += k[j] * d; L += d; s.push(L); psi.push(p); xs.push(x); ys.push(y); } }
  const n = s.length, o = { s: [], psi: [], xs: [], ys: [] };                     // back through the mirror, collet first
  for (let i = n - 1; i > 0; i--) { o.s.push(L - s[i]); o.psi.push(Math.PI - psi[i]); o.xs.push(xs[i]); o.ys.push(-ys[i]); }
  const j0 = body.psi[0] - (Math.PI - psi[0]);                                    // zero up to rounding
  for (let i = 0; i < body.s.length; i++) { o.s.push(L + body.s[i]); o.psi.push(body.psi[i] - j0); o.xs.push(body.xs[i]); o.ys.push(body.ys[i]); }
  return { ...o, L: L + body.L, joints: [...l.slice(1).reverse().reduce((q, v) => [...q, (q.at(-1) ?? 0) + v], []), L, ...(body.joints ?? []).map(q => Array.isArray(q) ? [q[0] + L, q[1]] : q + L)], terminal: body.terminal, innerCurve: { k, l, R1 } };
}

// Terminal curves. Two arcs, four unknowns (curvature and length of each), four conditions:
//  end radius = endRadius * Ro, end tangent square to its radius, and two on the centre of mass:
//  'phillips': G of the curve lies on the line through the staff square to the radius at its start, at R^2/l (Phillips 1861)
//  'centred' : the centre of mass of the WHOLE spring at rest lies on the staff axis. To first order that is the condition for
//              no side force on the pivots (see analysis/hairspring_theory in hand_checks.md), and it corrects the inner end too.
//  'breguet' : a plain overcoil by eye, no condition: 'phillips' with its arcs mis-set by curve.miss (default 6 %).
function terminalArcs(curve, R, psi0, x0, y0, g, body) {
  if (curve.k) return { k: curve.k.map(q => q / R), l: curve.l.map(q => q * R) };
  const rho = (curve.endRadius ?? 0.55) * R, end = v => {
    let p = psi0, x = x0, y = y0, X = 0, Y = 0, W = 0;
    for (const [kk, ll] of [[v[0] / R, v[1] * R], [v[2] / R, v[3] * R]]) {
      const n = 60, d = ll / n;
      for (let i = 0; i < n; i++) {
        const al = kk * d / 2, [S, , , Q] = sincs(al), c = Math.cos(p + al), q = Math.sin(p + al);
        X += d * (x + d * (S / 2 * c + Q * q)); Y += d * (y + d * (S / 2 * q - Q * c)); W += d;
        x += d * S * c; y += d * S * q; p += kk * d;
      }
    }
    return { p, x, y, X, Y, W };
  };
  let bx = 0, by = 0;
  for (let i = 1; i < body.s.length; i++) { const d = body.s[i] - body.s[i - 1]; bx += d * (body.xs[i] + body.xs[i - 1]) / 2; by += d * (body.ys[i] + body.ys[i - 1]) / 2; }
  const type = curve.type === 'breguet' ? 'phillips' : curve.type;
  const er = [x0 / Math.hypot(x0, y0), y0 / Math.hypot(x0, y0)], et = [-er[1], er[0]];
  const res = v => {
    const e = end(v), re = Math.hypot(e.x, e.y);
    const o = [(re - rho) / R, (e.x * Math.cos(e.p) + e.y * Math.sin(e.p)) / R];
    if (type === 'centred') o.push((e.X + bx) / R / R, (e.Y + by) / R / R);
    else { const gr = (e.X * er[0] + e.Y * er[1]) / e.W, gt = (e.X * et[0] + e.Y * et[1]) / e.W; o.push(gr / R, (gt - R * R / e.W) / R); }
    return o;
  };
  const v = newtonSmall(res, curve.guess ?? [0.55, 1.6, 1.9, 1.7], curve);
  if (curve.type === 'breguet') { const m = 1 + (curve.miss ?? 0.06); v[0] *= m; v[2] /= m; }
  return { k: [v[0] / R, v[2] / R], l: [v[1] * R, v[3] * R] };
}
function newtonSmall(f, v0) {
  let best = null;
  const tries = [v0, [0.8, 1.2, 1.6, 2], [0.3, 1.2, 1.7, 2.2], [0.6, 2, 2, 1.5], [0.5, 1, 1.5, 2.6], [1, 2, 1.8, 1.2], [0.2, 1.5, 2.2, 1.6], [0.7, 2.6, 2.4, 1.2]];
  for (const t of tries) {
    let v = t.slice(), r = f(v), n0 = Math.hypot(...r);
    for (let it = 0; it < 80 && n0 > 1e-13; it++) {
      const J = [], n = v.length;
      for (let j = 0; j < n; j++) { const w = v.slice(); w[j] += 1e-6; const q = f(w); for (let i = 0; i < n; i++) (J[i] ??= [])[j] = (q[i] - r[i]) / 1e-6; }
      const d = gauss(J, r.map(q => -q)); if (!d) break;
      let lam = Math.min(1, 0.6 / Math.max(...d.map(Math.abs))), ok = false;
      for (let k = 0; k < 14; k++, lam /= 2) { const w = v.map((q, i) => q + lam * d[i]), q = f(w), m = Math.hypot(...q); if (m < n0) { v = w; r = q; n0 = m; ok = true; break; } }
      if (!ok) break;
    }
    if (v[1] > 0.1 && v[3] > 0.1 && (!best || n0 < best.n0)) best = { v, n0 };
    if (best && best.n0 < 1e-10) break;
  }
  if (!best || best.n0 > 1e-8) throw new Error('terminal curve: no pair of arcs meets the conditions for this end radius');
  return best.v;
}
function gauss(A, b) {
  const n = b.length, M = A.map((r, i) => [...r, b[i]]);
  for (let i = 0; i < n; i++) {
    let p = i; for (let k = i + 1; k < n; k++) if (Math.abs(M[k][i]) > Math.abs(M[p][i])) p = k;
    if (Math.abs(M[p][i]) < 1e-300) return null;
    [M[i], M[p]] = [M[p], M[i]];
    for (let k = i + 1; k < n; k++) { const f = M[k][i] / M[i][i]; for (let j = i; j <= n; j++) M[k][j] -= f * M[i][j]; }
  }
  const x = Array(n);
  for (let i = n - 1; i >= 0; i--) { let t = M[i][n]; for (let j = i + 1; j < n; j++) t -= M[i][j] * x[j]; x[i] = t / M[i][i]; }
  return x;
}

// ---- the spring ----------------------------------------------------------------------------------------------------
const calibrated = new Map();

export function makeHairspring(params = {}, opts = {}) {
  const H = params.hairspring ?? params, B = params.balance ?? {}, D = HAIRSPRING_DEFAULTS;
  const get = (k, d) => opts[k] ?? val(H[k], d ?? D[k]);
  const dT = (opts.temperature ?? 20) - 20;
  const mm = 1e-3, sL = 1 + get('alpha_spring') * dT, sP = 1 + get('alpha_plate') * dT;
  const curve = typeof opts.terminalCurve === 'object' ? opts.terminalCurve : { type: opts.terminalCurve ?? val(H.terminal_curve, 'flat'), inner: opts.innerCurve ?? null };
  const g = {
    Rc: get('collet_radius', 0.65) * mm, Ro: get('outer_radius', 3.4) * mm, turns: get('turns', 13.5),
    Rreg: (opts.regulator_radius ?? val(H.outer_arc_radius, get('regulator_radius'))) * mm, arc: get('outer_arc') * DEG, bendArc: get('outer_bend') * DEG, climb: get('outer_climb') * mm / TAU, curve,
  };
  // Where the wire leaves the collet. pinning_shift (movement.yaml, or the option pinningShift_deg) turns that place from where `turns` has it: + is more
  // wire. The row recuts the wire to the beat, the option only with { recut: true }. pinningAngle_deg sets the whole fraction of a turn between the two ends instead.
  g.turns += (opts.pinningShift_deg ?? (opts.turns === undefined ? val(H.pinning_shift, 0) : 0)) / 360;
  if (opts.pinningAngle_deg !== undefined) {
    const f = opts.pinningAngle_deg / 360, w = Math.round(g.turns - f); g.turns = w + f;
  }
  const E0 = get('young', 190) * 1e9, rhoM = get('density', 8.0) * 1e3, b = get('height', 0.15) * mm;
  const hand = get('hand') >= 0 ? 1 : -1;
  const Ib = val(B.inertia, 16) * 1e-6 * 1e-4;                          // mg cm2 -> kg m2
  const f0 = val(params.beat?.beats_per_hour, 18000) / 7200;            // Hz
  const thick = (opts.thickness_mm ?? calibratedThickness(params, opts)) * mm;

  // fine rest curve, then nodes: one group of arcs from collet to pins, one from pins to stud
  const rc = restCurve(g), L = rc.L * sL;
  const freeSprung = opts.pinGap_mm === null || opts.freeSprung === true || (opts.pinGap_mm === undefined && curve.type !== 'flat');
  const lerp = (X, Y, q) => { let lo = 0, hi = X.length - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (X[m] <= q) lo = m; else hi = m; } const t = (q - X[lo]) / (X[hi] - X[lo]); return Y[lo] + t * (Y[hi] - Y[lo]); };
  const endR = Math.hypot(rc.xs.at(-1), rc.ys.at(-1));
  const pinned = opts.stud_past_pins ?? (val(H.pins_angle) !== undefined && val(H.stud_angle) !== undefined ? Math.abs(val(H.stud_angle) - val(H.pins_angle)) : get('stud_past_pins'));
  const pinBack = (pinned + (opts.index_deg ?? 0)) * DEG * endR;    // m of wire between pins and stud
  const sPin = rc.L - Math.max(0.05e-3, pinBack);
  // mesh: arcs of equal turning angle (so the small inner coils are drawn as finely as the outer ones), with nodes forced at
  // the pins and round a bend
  const bendW = 0.25 * mm, bendAt = opts.bend ? Math.min(0.985, Math.max(0.015, opts.bend.at ?? 0.9)) * rc.L : 0;
  const marks = [[0, 1], [rc.L, 1]];                                       // [s, least number of arcs up to the next mark]
  if (!freeSprung) marks.push([sPin, 4]);
  if (opts.bend) marks.push([bendAt - bendW, 2], [bendAt, 2], [bendAt + bendW, 1]);
  for (const q of rc.joints ?? []) marks.push(Array.isArray(q) ? [...q, q[1] > 1] : [q, 1]);
  marks.sort((a, b2) => a[0] - b2[0]);
  const turnTotal = rc.psi.at(-1) - rc.psi[0], dPsi = turnTotal / (opts.elements ?? 200), nodes = [0];
  for (let q = 1; q < marks.length; q++) {
    const [sa, na, even] = marks[q - 1], sb = marks[q][0]; if (sb - sa < 1e-9) continue;
    const pa = lerp(rc.s, rc.psi, sa), pb = lerp(rc.s, rc.psi, Math.min(sb, rc.L * (1 - 1e-15))), m = Math.max(na, Math.ceil(Math.abs(pb - pa) / dPsi - 1e-6), Math.ceil((sb - sa) / (2.2 * mm)));
    for (let i = 1; i < m; i++) nodes.push(!even && pb - pa > 0.2 * (sb - sa) / (4 * mm) ? lerp(rc.psi, rc.s, pa + (pb - pa) * i / m) : sa + (sb - sa) * i / m);
    nodes.push(sb);
  }
  const N = nodes.length - 1, jp = freeSprung ? 0 : nodes.indexOf(sPin);
  const ds = new Float64Array(N), p0 = new Float64Array(N + 1), sn = Float64Array.from(nodes);
  for (let i = 0; i <= N; i++) p0[i] = hand * lerp(rc.s, rc.psi, Math.min(sn[i], rc.L * (1 - 1e-15)));
  for (let i = 0; i < N; i++) ds[i] = (sn[i + 1] - sn[i]) * sL;
  // Chord defect. Inside one arc the true spiral does not have constant curvature, so an arc through the two end angles misses the
  // true end point by a little (a micrometre at 200 arcs). Left alone, that shoves the whole body of the spring sideways and
  // looks like a false weight. The miss is stored in the arc's own frame and carried along, so at rest every node is exact.
  const onCurve = q => { let lo = 0, hi = rc.s.length - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (rc.s[m] <= q) lo = m; else hi = m; }
    const h = rc.s[hi] - rc.s[lo], u = (q - rc.s[lo]) / h, w = 1 - u, a = w * w * (1 + 2 * u), b2 = u * u * (3 - 2 * u), c = h * u * w * w, d = -h * u * u * w;
    return [a * rc.xs[lo] + b2 * rc.xs[hi] + c * Math.cos(rc.psi[lo]) + d * Math.cos(rc.psi[hi]), hand * (a * rc.ys[lo] + b2 * rc.ys[hi] + c * Math.sin(rc.psi[lo]) + d * Math.sin(rc.psi[hi]))]; };
  const xi = new Float64Array(N), eta = new Float64Array(N); { let a = onCurve(0);
    for (let i = 0; i < N; i++) { const q = onCurve(Math.min(sn[i + 1], rc.L * (1 - 1e-15))), m = (p0[i] + p0[i + 1]) / 2, l = sn[i + 1] - sn[i], S = sincs((p0[i + 1] - p0[i]) / 2)[0], c = Math.cos(m), z = Math.sin(m), ex = q[0] - a[0] - l * S * c, ey = q[1] - a[1] - l * S * z;
      xi[i] = (ex * c + ey * z) * sL; eta[i] = (-ex * z + ey * c) * sL; a = q; } }
  // turn the whole figure so that the stud sits where the movement has it
  const xe = rc.xs.at(-1), ye = hand * rc.ys.at(-1), turn = get('stud_angle') * DEG - Math.atan2(ye, xe);
  for (let i = 0; i <= N; i++) p0[i] += turn;
  const colletAngle = turn + hand * Math.atan2(rc.ys[0], rc.xs[0]), Rc = Math.hypot(rc.xs[0], rc.ys[0]) * sL;

  const E = E0 * (1 + get('thermoelastic') * dT), EI = E * b * thick ** 3 / 12 * sL ** 4;
  const lam = rhoM * b * thick / sL * 1, mass = lam * L;                 // kg/m (expansion leaves the mass alone)
  const mu = new Float64Array(N), Mafter = new Float64Array(N + 1);
  for (let i = 0; i < N; i++) mu[i] = lam * ds[i];
  for (let i = N - 1; i >= 0; i--) Mafter[i] = Mafter[i + 1] + mu[i];     // Mafter[i+1] = mass beyond arc i
  // `stuck`: { turn, count } glues coil number `turn` (1 = next to the collet) to the one outside it, as oil, dirt or magnetism does. The
  // loop between the two glued points then rides along as one stiff piece and stops being a spring.
  const EIr = new Float64Array(N).fill(1), share = new Float64Array(N);
  if (opts.stuck) { const a = (opts.stuck.turn - 1) * TAU, z = a + (opts.stuck.count ?? 1) * TAU, q0 = p0[0]; for (let i = 0; i < N; i++) { const m = Math.abs((p0[i] + p0[i + 1]) / 2 - q0); if (m >= a && m < z) EIr[i] = 1e3; } }
  { let t = 0; for (let i = 0; i < N; i++) t += share[i] = ds[i] / EIr[i]; for (let i = 0; i < N; i++) share[i] /= t; }
  const d0 = new Float64Array(N); for (let i = 0; i < N; i++) d0[i] = p0[i + 1] - p0[i];

  // natural end position, pin position and pin normal, all from the unbent spring in its place
  const X = new Float64Array(N + 1), Y = new Float64Array(N + 1);
  const p = Float64Array.from(p0);
  const place = (th) => {
    X[0] = Rc * Math.cos(colletAngle + th); Y[0] = Rc * Math.sin(colletAngle + th);
    for (let i = 0; i < N; i++) { const al = (p[i + 1] - p[i]) / 2, m = (p[i + 1] + p[i]) / 2, S = al * al < 1e-3 ? 1 - al * al / 6 * (1 - al * al / 20) : Math.sin(al) / al; const c = Math.cos(m), z = Math.sin(m), g1 = ds[i] * S + xi[i]; X[i + 1] = X[i] + g1 * c - eta[i] * z; Y[i + 1] = Y[i] + g1 * z + eta[i] * c; }
  };
  place(0);
  const plate = sP / sL;                                                   // the stud and the pins ride on brass
  const stud = [X[N] * plate, Y[N] * plate];
  let pin = null;
  if (!freeSprung) {
    const nx0 = Math.sin(p0[jp]) * hand, ny0 = -Math.cos(p0[jp]) * hand;    // outward normal of the wire at the pins
    pin = { x: X[jp] * plate, y: Y[jp] * plate, nx: nx0, ny: ny0, gap: Math.max(0, opts.pinGap_mm ?? val(H.pin_gap, 0.015)) * mm, off: get('pin_offset') * mm };
  }
  const kc = 1e3 * EI / 1e-9, wc = 0.02e-6;                                // contact: a thousand times stiffer than the wire, rounded over 20 nm

  // --- bend: a permanent kink in the wire, added to the natural curvature
  let bendInfo = null;
  const applyKink = (s0, ang) => {
    for (let i = 0; i < N; i++) d0[i] = p0[i + 1] - p0[i];
    const lo = s0 - bendW, hi = s0 + bendW;                                // an even bend over half a millimetre of wire
    for (let i = 0; i < N; i++) d0[i] += hand * ang * Math.max(0, Math.min(hi, sn[i + 1]) - Math.max(lo, sn[i])) / (2 * bendW);
  };

  // --- Newton on the chain
  const Hd = new Float64Array(N + 1), Ho = new Float64Array(N + 1), G = new Float64Array(N + 1);
  const Jx = new Float64Array(N + 1), Jy = new Float64Array(N + 1), Jp = new Float64Array(N + 1);
  const D1 = new Float64Array(N + 1), r1 = new Float64Array(N + 1), r2 = new Float64Array(N + 1), r3 = new Float64Array(N + 1), r4 = new Float64Array(N + 1);
  const F = [0, 0]; let lastTheta = 0, R = 0;                              // stud force, last angle, pin force (inward positive)
  const wall = d => { const hg = pin.gap / 2; return kc * wc * (softplus((d - hg) / wc) - softplus((-d - hg) / wc)); };
  const wall1 = d => { const hg = pin.gap / 2; return kc * (logistic((d - hg) / wc) + logistic((-d - hg) / wc)); };
  const wall0 = d => { const hg = pin.gap / 2; return kc * wc * wc * (softplusInt((d - hg) / wc) + softplusInt((-d - hg) / wc)); };
  const across = () => (X[jp] - pin.x) * pin.nx + (Y[jp] - pin.y) * pin.ny + pin.off;
  function assemble(wx, wy, wantH) {
    Hd.fill(0); Ho.fill(0); G.fill(0); if (wantH) { Jx.fill(0); Jy.fill(0); Jp.fill(0); }
    const px = pin ? pin.nx : 0, py = pin ? pin.ny : 0; let V = pin ? wall0(across()) : 0;
    for (let i = 0; i < N; i++) {
      const l = ds[i], de = p[i + 1] - p[i], al = de / 2, m = (p[i + 1] + p[i]) / 2, c = Math.cos(m), s = Math.sin(m);
      const [S, S1, S2, Q, Q1, Q2] = sincs(al), kb = EI * EIr[i] / l, e = de - d0[i];
      const Wx = mu[i] * wx, Wy = mu[i] * wy, near = i < jp ? 1 : 0;
      const Bx = Mafter[i + 1] * wx + F[0] - near * R * px + Wx / 2, By = Mafter[i + 1] * wy + F[1] - near * R * py + Wy / 2;
      const Bt = Bx * c + By * s, Bn = -Bx * s + By * c, Wt = Wx * c + Wy * s, Wn = -Wx * s + Wy * c;
      const fm = l * (S * Bn + Q * Wt) + xi[i] * Bn - eta[i] * Bt, fa = l * (S1 * Bt - Q1 * Wn);
      V += kb * e * e / 2 - (mu[i] * (wx * X[i] + wy * Y[i]) + l * (S / 2 * Wt - Q * Wn) + (xi[i] * Wt + eta[i] * Wn) / 2);
      const M = kb * e;
      G[i] += -M - (fm - fa) / 2; G[i + 1] += M - (fm + fa) / 2;
      if (wantH) {
        const fmm = -l * (S * Bt - Q * Wn) - xi[i] * Bt - eta[i] * Bn, fma = l * (S1 * Bn + Q1 * Wt), faa = l * (S2 * Bt - Q2 * Wn);
        Hd[i] += kb - (fmm / 4 - fma / 2 + faa / 4); Hd[i + 1] += kb - (fmm / 4 + fma / 2 + faa / 4);
        Ho[i] = -kb - (fmm - faa) / 4;                                     // couples i and i+1
        const xm = -(l * S + xi[i]) * s - eta[i] * c, xa = l * S1 * c, ym = (l * S + xi[i]) * c - eta[i] * s, ya = l * S1 * s;
        Jx[i] += (xm - xa) / 2; Jx[i + 1] += (xm + xa) / 2; Jy[i] += (ym - ya) / 2; Jy[i + 1] += (ym + ya) / 2;
        if (near) { const vm = px * xm + py * ym, va = px * xa + py * ya; Jp[i] += (vm - va) / 2; Jp[i + 1] += (vm + va) / 2; }
      }
    }
    return V;
  }
  const solveTri = (rhs, out) => { // interior nodes 1..N-1, factors in D1
    out[1] = rhs[1]; for (let i = 2; i < N; i++) out[i] = rhs[i] - Ho[i - 1] / D1[i - 1] * out[i - 1];
    out[N - 1] /= D1[N - 1]; for (let i = N - 2; i >= 1; i--) out[i] = (out[i] - Ho[i] * out[i + 1]) / D1[i];
  };
  const factor = () => { D1[1] = Hd[1]; for (let i = 2; i < N; i++) D1[i] = Hd[i] - Ho[i - 1] * Ho[i - 1] / D1[i - 1]; };
  const dot = (a, b2) => { let t = 0; for (let i = 1; i < N; i++) t += a[i] * b2[i]; return t; };
  // Solve  H dp - Jx dFx - Jy dFy = rhs - Jp dR,  J.dp = c. Returns the part for dR = 0 and the part per unit dR.
  const z0 = new Float64Array(N + 1), z1 = new Float64Array(N + 1);
  const bordered = (rhs, cx, cy) => {
    solveTri(rhs, r1); solveTri(Jx, r2); solveTri(Jy, r3);
    const a = dot(Jx, r2), b2 = dot(Jx, r3), d2 = dot(Jy, r3), det = a * d2 - b2 * b2;
    const pair = (u, v) => [(d2 * u - b2 * v) / det, (a * v - b2 * u) / det];
    const y0 = pair(cx - dot(Jx, r1), cy - dot(Jy, r1)); let y1 = [0, 0];
    for (let i = 1; i < N; i++) z0[i] = r1[i] + r2[i] * y0[0] + r3[i] * y0[1];
    if (pin) { solveTri(Jp, r4); y1 = pair(dot(Jx, r4), dot(Jy, r4)); for (let i = 1; i < N; i++) z1[i] = -r4[i] + r2[i] * y1[0] + r3[i] * y1[1]; }
    return [y0, y1];
  };
  // The wire near the pins is a plain spring for small moves: across = dA - c*R. Find the R that also satisfies the wall.
  // Doing this exactly in every Newton step is what makes hard contact converge like a smooth problem.
  const meetWall = (dA, c) => {
    const f = d => wall(d) - (dA - d) / c; let lo = -pin.gap / 2 - 60 * wc - Math.abs(dA) / (1 + c * kc), hi = -lo;
    if (dA < lo) lo = dA; if (dA > hi) hi = dA; let d = Math.max(lo, Math.min(hi, dA));
    for (let k = 0; k < 200; k++) {
      const v = f(d); if (v > 0) hi = d; else lo = d;
      let q = d - v / (wall1(d) + 1 / c); if (!(q > lo && q < hi)) q = (lo + hi) / 2; if (Math.abs(q - d) < 1e-19) { d = q; break; } d = q;
    }
    return (dA - d) / c;
  };
  const dp = new Float64Array(N + 1), rhs = new Float64Array(N + 1);
  let iterations = 0;
  function newton(th, wx, wy) {
    const tolM = 1e-10 * EI / L, tolX = 1e-13; let last = Infinity;
    p[0] = p0[0] + th; p[N] = p0[N]; if (!pin) R = 0;
    for (let it = 0; it < 80; it++) {
      iterations = it; place(th); assemble(wx, wy, true);
      let gm = 0; for (let i = 1; i < N; i++) gm = Math.max(gm, Math.abs(G[i]));
      const cx = stud[0] - X[N], cy = stud[1] - Y[N], gap = Math.hypot(cx, cy); if (!isFinite(gm + gap)) return false;
      if (gm < tolM && gap < tolX && last < 1e-9) return true;
      factor(); for (let i = 1; i < N; i++) rhs[i] = -G[i];
      const [y0, y1] = bordered(rhs, cx, cy); let dR = 0;
      if (pin) { const c = -dot(Jp, z1); if (!(c > 0)) return false; dR = meetWall(across() + dot(Jp, z0) + c * R, c) - R; }
      let mx = 0; for (let i = 1; i < N; i++) { dp[i] = z0[i] + dR * z1[i]; mx = Math.max(mx, Math.abs(dp[i])); }
      const step = Math.min(1, 0.4 / mx); last = mx;
      for (let i = 1; i < N; i++) p[i] += step * dp[i];
      F[0] += step * (y0[0] + dR * y1[0]); F[1] += step * (y0[1] + dR * y1[1]); R += step * dR;
    }
    return last < 1e-7;
  }
  const guess = th => { // uniform winding from the unloaded shape: close to the answer at any angle
    let s = 0; for (let i = 0; i <= N; i++) { p[i] = p0[i] + th * (1 - s); if (i < N) s += share[i]; } F[0] = F[1] = R = 0;
  };
  function solveCore(theta, wx, wy) {
    const d = theta - lastTheta; let s = 0;
    if (Math.abs(d) < 1.2) { for (let i = 0; i <= N; i++) { p[i] += d * (1 - s); if (i < N) s += share[i]; } } else guess(theta);
    if (!newton(theta, wx, wy)) {
      guess(theta);
      if (!newton(theta, wx, wy)) { // walk there
        guess(0); if (!newton(0, wx, wy)) throw new Error('hairspring: no rest shape');
        const n = Math.ceil(Math.abs(theta) / 0.05); for (let k = 1; k <= n; k++) { let q = 0; for (let i = 0; i <= N; i++) { p[i] += theta / n * (1 - q); if (i < N) q += share[i]; } if (!newton(theta * k / n, wx, wy)) throw new Error('hairspring: lost the solution at theta = ' + (theta * k / n)); }
      }
    }
    lastTheta = theta;
  }
  // Clear space between neighbouring coils, metal to metal, in m; below zero the solved coils overlap, which means that in the watch
  // they touch. The neighbour is looked for four arcs either way from the place one full turn on in the tangent angle, and the nearest
  // point there counts: on the outward step of the last coil the tangent swings back, so equal directions alone point at the wrong place.
  function coilGap() {
    let j = 0, best = Infinity, bi = 0; const dir = Math.sign(p[N] - p[0]) || 1;
    for (let h = 0; h < 2 * N; h++) {                                      // every node and the middle of every arc
      const i = h >> 1, mid = h & 1, pi = mid ? (p[i] + p[i + 1]) / 2 : p[i], bow = mid ? dir * (p[i + 1] - p[i]) * ds[i] / 8 : 0;
      const want = pi + dir * TAU; if (j < i) j = i; while (j < N && dir * (p[j + 1] - want) < 0) j++; if (j >= N) break;
      const nx = Math.sin(pi) * dir, ny = -Math.cos(pi) * dir, qx = (mid ? (X[i] + X[i + 1]) / 2 : X[i]) + bow * nx, qy = (mid ? (Y[i] + Y[i + 1]) / 2 : Y[i]) + bow * ny; let near = Infinity, g = Infinity;
      for (let k = Math.max(i + 6, j - 4); k < Math.min(N, j + 5); k++) {
        const ax = X[k] - qx, ay = Y[k] - qy, bx = X[k + 1] - X[k], by = Y[k + 1] - Y[k], u = Math.max(0, Math.min(1, -(ax * bx + ay * by) / (bx * bx + by * by))), x = ax + u * bx, y = ay + u * by, d = x * x + y * y;
        // the chord of a curved arc lies inside it by l^2 u(1-u) curvature / 2
        if (d < near) { near = d; g = Math.sign(x * nx + y * ny) * Math.sqrt(d) + dir * (p[k + 1] - p[k]) * ds[k] * u * (1 - u) / 2 - thick; }
      }
      if (g < best) { best = g; bi = i; }
    }
    return { gap_m: best, at: sn[bi] / rc.L, turn: 1 + Math.floor(Math.abs(p0[bi] - p0[0]) / TAU), x: X[bi], y: Y[bi] };
  }
  const dX = new Float64Array(N + 1), dY = new Float64Array(N + 1);
  function state(theta, wx, wy, wantShape) {
    solveCore(theta, wx, wy);
    const V = assemble(wx, wy, true), px = pin ? pin.nx : 0, py = pin ? pin.ny : 0;
    const Fs = [F[0] + mass * wx - R * px, F[1] + mass * wy - R * py];           // force of the spring on the staff
    const tx = -Y[0], ty = X[0];                                               // d r0 / d theta
    const T = G[0] - (Fs[0] * tx + Fs[1] * ty);                                // dV/dtheta
    // exact derivatives with respect to theta from the same factors
    factor(); rhs.fill(0); rhs[1] = -Ho[0]; let dR = 0;
    const [y0, y1] = bordered(rhs, -(Jx[0] + tx), -(Jy[0] + ty));
    if (pin) { const w1 = wall1(across()); dR = w1 * (dot(Jp, z0) + Jp[0] + px * tx + py * ty) / (1 - w1 * dot(Jp, z1)); }
    for (let i = 1; i < N; i++) dp[i] = z0[i] + dR * z1[i]; dp[0] = 1; dp[N] = 0;
    const dF = [y0[0] + dR * y1[0], y0[1] + dR * y1[1]], dFs = [dF[0] - dR * px, dF[1] - dR * py];
    const K = Hd[0] + Ho[0] * dp[1] - (Jx[0] * dF[0] + Jy[0] * dF[1]) + Jp[0] * dR - (dFs[0] * tx + dFs[1] * ty) + (Fs[0] * X[0] + Fs[1] * Y[0]);
    let cx = 0, cy = 0, dcx = 0, dcy = 0, Is = 0; dX[0] = tx; dY[0] = ty;
    for (let i = 0; i < N; i++) {
      const l = ds[i], al = (p[i + 1] - p[i]) / 2, m = (p[i + 1] + p[i]) / 2, c = Math.cos(m), s = Math.sin(m), [S, S1, , Q, Q1] = sincs(al);
      const dm = (dp[i + 1] + dp[i]) / 2, da = (dp[i + 1] - dp[i]) / 2;
      const hx = (xi[i] * c - eta[i] * s) / 2, hy = (xi[i] * s + eta[i] * c) / 2, ox = l * (S / 2 * c + Q * s) + hx, oy = l * (S / 2 * s - Q * c) + hy;
      const dox = l * (S1 / 2 * da * c - S / 2 * s * dm + Q1 * da * s + Q * c * dm) - hy * dm, doy = l * (S1 / 2 * da * s + S / 2 * c * dm - Q1 * da * c + Q * s * dm) + hx * dm;
      cx += mu[i] * (X[i] + ox); cy += mu[i] * (Y[i] + oy); dcx += mu[i] * (dX[i] + dox); dcy += mu[i] * (dY[i] + doy);
      dX[i + 1] = dX[i] + l * (S1 * da * c - S * s * dm) - 2 * hy * dm; dY[i + 1] = dY[i] + l * (S1 * da * s + S * c * dm) + 2 * hx * dm;
      Is += mu[i] / 3 * (dX[i] ** 2 + dX[i] * dX[i + 1] + dX[i + 1] ** 2 + dY[i] ** 2 + dY[i] * dY[i + 1] + dY[i + 1] ** 2);
    }
    const out = {
      torque_Nm: -T, stiffness_Nm: K, energy_J: V, force_on_staff: Fs, com: [cx / mass, cy / mass],
      dforce: dFs, dcom: [dcx / mass, dcy / mass], spring_inertia_kgm2: Is,
      pin_force_N: -R, pin_side: !pin || Math.abs(R) < 1e-9 ? 0 : Math.sign(R), iterations,
    };
    out.coil_gap = coilGap(); out.touch = out.coil_gap.gap_m <= 0 ? { turn: out.coil_gap.turn, at: out.coil_gap.at, x: out.coil_gap.x, y: out.coil_gap.y } : null;
    if (wantShape) { out.shape = Array.from(X, (x, i) => [x, Y[i]]); let q = 0; for (let i = 0; i < N; i++) q = Math.max(q, Math.abs(p[i + 1] - p[i] - d0[i]) / ds[i]); out.max_stress_Pa = E * thick / 2 * q; }
    return out;
  }
  const grav = gr => gr ? [gr[0] || 0, gr[1] || 0] : [0, 0];

  if (opts.bend && (opts.bend.mm || opts.bend.kink_deg)) {
    const bend = opts.bend, s0 = bendAt, at = s0 / rc.L;
    state(0, 0, 0); const X0 = X.slice(), Y0 = Y.slice(), j = nodes.indexOf(bendAt); let worst = 0;
    // how far the wire stands from its healthy place, at the worst spot, watch assembled and at rest
    const moved = ang => { applyKink(s0, ang); guess(0); lastTheta = 0; state(0, 0, 0); let m = 0; for (let i = 0; i <= N; i++) { const q = Math.hypot(X[i] - X0[i], Y[i] - Y0[i]); if (q > m) { m = q; worst = i; } } return -Math.sign(ang) * m; };
    let ang, got;
    if (bend.kink_deg !== undefined) { ang = bend.kink_deg * DEG; got = moved(ang); } else {
      const want = bend.mm * mm; let a0 = 0, m0 = 0; ang = -want / (3 * mm); got = moved(ang);
      for (let k = 0; k < 20 && Math.abs(got - want) > 1e-9 * 0.01; k++) { const a2 = ang + (want - got) * (ang - a0) / (got - m0); a0 = ang; m0 = got; ang = Math.sign(-want) * Math.min(1.5, Math.max(1e-7, Math.abs(a2))); got = moved(ang); }
    }
    bendInfo = { at, s_mm: s0 / mm, x_mm: X0[j] / mm, y_mm: Y0[j] / mm, moved_mm: got / mm, worst_mm: [X0[worst] / mm, Y0[worst] / mm], kink_deg: ang / DEG };
  }

  const spring = {
    N, length_m: L, thickness_m: thick, height_m: b, EI, mass_kg: mass, linear_density: lam, turns: g.turns, hand, stud, bend: bendInfo,
    pins: pin && { mid: [pin.x, pin.y], normal: [pin.nx, pin.ny], gap_m: pin.gap, node: jp, length_to_stud_m: L - sPin * sL },
    collet_radius_m: Rc, balance_inertia: Ib * (1 + 2 * get('alpha_balance') * dT), beat_hz: f0, linear_stiffness: EI / L,
    terminal: rc.terminal ?? null, rest_shape: null,
    // the solved curve with k points on every arc, for drawing (points lie on the arcs, not on chords)
    points(theta = 0, gravity = null, k = 4) {
      const [wx, wy] = grav(gravity); solveCore(theta, wx, wy); place(theta); const o = [[X[0], Y[0]]];
      for (let i = 0; i < N; i++) for (let j = 1; j <= k; j++) { const u = j / k, de = (p[i + 1] - p[i]) * u, S = sincs(de / 2)[0], m = p[i] + de / 2; const g1 = ds[i] * u * S + u * xi[i]; o.push([X[i] + g1 * Math.cos(m) - u * eta[i] * Math.sin(m), Y[i] + g1 * Math.sin(m) + u * eta[i] * Math.cos(m)]); }
      return o;
    },
    solve(theta, gravity) { const [wx, wy] = grav(gravity); return state(theta, wx, wy, true); },
    table({ thetaMax = 330 * DEG, n = 81, gravity = [0, 0, 0] } = {}) {
      const [wx, wy] = grav(gravity), th = new Float64Array(n), gaps = [], T = Array.from({ length: 12 }, () => new Float64Array(n));
      // knots crowd toward zero, where the wire crosses the pin gap
      const mid = (n - 1) / 2; for (let i = 0; i < n; i++) { const u = (i - mid) / mid; th[i] = thetaMax * u * (0.35 + 0.65 * u * u); }
      const put = (i, r) => { T[0][i] = r.energy_J; T[1][i] = -r.torque_Nm; T[2][i] = r.stiffness_Nm; T[3][i] = r.com[0]; T[4][i] = r.com[1]; T[5][i] = r.dcom[0]; T[6][i] = r.dcom[1]; T[7][i] = r.force_on_staff[0]; T[8][i] = r.force_on_staff[1]; T[9][i] = r.dforce[0]; T[10][i] = r.dforce[1]; T[11][i] = r.spring_inertia_kgm2; gaps[i] = r.coil_gap; };
      const c = Math.floor(mid); for (let i = c; i < n; i++) put(i, state(th[i], wx, wy)); for (let i = c - 1; i >= 0; i--) put(i, state(th[i], wx, wy));
      // the smallest swing, either way, at which two coils meet; the engine calls the spring "touching" once the balance goes past it
      let touch = null; for (let i = 0; i < n; i++) if (gaps[i].gap_m <= 0 && (!touch || Math.abs(th[i]) < Math.abs(touch.theta))) {
        const k = i < c ? i + 1 : i - 1, a = gaps[k]?.gap_m, z = gaps[i].gap_m, f = i !== c && a > 0 ? a / (a - z) : 1; touch = { theta: th[k] + f * (th[i] - th[k]) || 0, ...gaps[i], why: 'Two coils of the hairspring meet. While they touch, the loop between them no longer bends, the spring is shorter and stiffer, and the watch races.' }; }
      return makeTable(th, T, { touch, coil_gap: gaps, thetaMax, n, gravity: [...gravity], mass, balance_inertia: spring.balance_inertia });
    },
  };
  spring.rest_shape = state(0, 0, 0, true).shape;
  return spring;
}

// Interpolation: the energy is a quintic between knots that matches V, dV/dtheta and d2V/dtheta2, and the torque is its
// derivative. So the torque has a continuous slope and does no net work round a cycle, to rounding.
function makeTable(th, T, meta) {
  const n = th.length; let hint = n >> 1;
  const find = x => { let i = hint; if (x >= th[i] && x <= th[i + 1]) return i; if (x <= th[0]) return hint = 0; if (x >= th[n - 1]) return hint = n - 2; let lo = 0, hi = n - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (th[m] <= x) lo = m; else hi = m; } return hint = lo; };
  const V = (x, d) => {
    const i = find(x), h = th[i + 1] - th[i], u = (x - th[i]) / h;
    const v0 = T[0][i], v1 = T[0][i + 1], a = T[1][i] * h, b = T[1][i + 1] * h, c = T[2][i] * h * h / 2, e = T[2][i + 1] * h * h / 2;
    const D = v1 - v0 - a - c, Dp = b - a - 2 * c, Dq = 2 * e - 2 * c;
    const q3 = 10 * D - 4 * Dp + Dq / 2, q4 = -15 * D + 7 * Dp - Dq, q5 = 6 * D - 3 * Dp + Dq / 2;
    if (d === 0) return v0 + u * (a + u * (c + u * (q3 + u * (q4 + u * q5))));
    if (d === 1) return (a + u * (2 * c + u * (3 * q3 + u * (4 * q4 + u * 5 * q5)))) / h;
    return (2 * c + u * (6 * q3 + u * (12 * q4 + u * 20 * q5))) / (h * h);
  };
  const cub = (x, k, kd) => { const i = find(x), h = th[i + 1] - th[i], u = (x - th[i]) / h, w = 1 - u; return w * w * (1 + 2 * u) * T[k][i] + u * u * (3 - 2 * u) * T[k][i + 1] + h * u * w * (w * T[kd][i] - u * T[kd][i + 1]); };
  // inertia of the wire: slopes at the knots from the parabola through three neighbours, then cubic, so its derivative is continuous
  const Is = T[11], dI = new Float64Array(n);
  for (let i = 0; i < n; i++) { const m = Math.min(n - 2, Math.max(1, i)), a = th[m] - th[m - 1], b = th[m + 1] - th[m], p = (Is[m] - Is[m - 1]) / a, q = (Is[m + 1] - Is[m]) / b, c = (q - p) / (a + b); dI[i] = p + c * (2 * th[i] - th[m - 1] - th[m]); }
  const inert = (x, d) => { const i = find(x), h = th[i + 1] - th[i], u = (x - th[i]) / h, w = 1 - u; return d ? (6 * u * w * (Is[i + 1] - Is[i])) / h + w * (1 - 3 * u) * dI[i] + u * (3 * u - 2) * dI[i + 1] : w * w * (1 + 2 * u) * Is[i] + u * u * (3 - 2 * u) * Is[i + 1] + h * u * w * (w * dI[i] - u * dI[i + 1]); };
  return {
    ...meta, theta: th, raw: { energy: T[0], dV: T[1], stiffness: T[2], comx: T[3], comy: T[4], fx: T[7], fy: T[8], inertia: T[11] },
    energy: x => V(x, 0), torque: x => -V(x, 1), stiffness: x => V(x, 2),
    com: x => [cub(x, 3, 5), cub(x, 4, 6)], force: x => [cub(x, 7, 9), cub(x, 8, 10)], inertia: x => inert(x, 0), inertiaSlope: x => inert(x, 1),
  };
}

// Free period of (I + I_spring(theta)) theta'' = torque, no friction, exact quadrature. amplitude = half the total swing.
// extra(theta) may add another potential, for example the poise error of the balance.
export function freePeriod(table, amplitude, { inertia = table.balance_inertia, extra = null, springInertia = true, n = 1440 } = {}) {
  const V = extra ? x => table.energy(x) + extra(x) : table.energy;
  // turning points with the same energy, half swing = amplitude: slide the middle until the two energies agree
  let c = 0; for (let k = 0; k < 40; k++) { const f = V(c + amplitude) - V(c - amplitude), d = -(table.torque(c + amplitude) - table.torque(c - amplitude)); const s = f / d; c -= s; if (Math.abs(s) < 1e-14) break; }
  const E = (V(c + amplitude) + V(c - amplitude)) / 2; let t = 0;
  for (let i = 0; i < n; i++) { // midpoint rule in the phase, spectral for smooth V
    const u = -Math.PI / 2 + Math.PI * (i + 0.5) / n, x = c + amplitude * Math.sin(u), q = E - V(x);
    t += amplitude * Math.cos(u) * Math.sqrt((inertia + (springInertia ? table.inertia(x) : 0)) / (2 * q));
  }
  return { period: 2 * t * Math.PI / n, centre: c, energy: E };
}
export const rateSecondsPerDay = (period, nominal) => 86400 * (nominal / period - 1);

// Thickness that closes the beat: free period at the reference amplitude, lying flat, equals the nominal period.
// The unloaded problem scales with EI, so one table is enough. Cached per set of numbers. Options that a visitor changes
// (bend, index, temperature, pin gap, lean) do NOT recut the wire: they act on the spring cut for the healthy watch.
function calibratedThickness(params, opts) {
  const H = params.hairspring ?? params, clean = {};
  for (const k of ['terminalCurve', 'innerCurve', 'elements', 'freeSprung']) if (opts[k] !== undefined) clean[k] = opts[k];
  for (const k of Object.keys(HAIRSPRING_DEFAULTS)) if (opts[k] !== undefined && k !== 'pin_offset') clean[k] = opts[k];
  if (opts.recut && opts.pinningAngle_deg !== undefined) clean.pinningAngle_deg = opts.pinningAngle_deg;
  if (opts.recut && opts.pinningShift_deg !== undefined) clean.pinningShift_deg = opts.pinningShift_deg;
  if (opts.pinGap_mm === null) clean.pinGap_mm = null;
  const key = JSON.stringify([H, params.balance?.inertia, params.beat?.beats_per_hour, clean]);
  if (calibrated.has(key)) return calibrated.get(key);
  const t0 = val(H.thickness, 0.035), s = makeHairspring(params, { ...clean, thickness_mm: t0 });
  const amp = (clean.reference_amplitude ?? val(H.reference_amplitude, HAIRSPRING_DEFAULTS.reference_amplitude)) * DEG;
  const tb = s.table({ thetaMax: amp * 1.15, n: 61 }), T0 = 1 / s.beat_hz; let r = 1;
  for (let k = 0; k < 30; k++) { // the wire's own inertia grows with thickness
    const P = freePeriod(tb, amp, { inertia: s.balance_inertia / r }).period * Math.sqrt(r) / r ** 1.5, q = (P / T0) ** (2 / 3); r *= q; if (Math.abs(q - 1) < 1e-13) break;
  }
  const t = t0 * r; calibrated.set(key, t); return t;
}
