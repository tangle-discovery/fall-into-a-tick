// The watch, running. Plain ES module, no dependencies, the same file in node and in the page.
//
//   import { createEngine } from './engine.js';
//   const sim = createEngine(params, geometry, { amplitude: 270 });   // build/params.json, build/geometry.json
//   sim.step(1/60);  sim.state.theta;  for (const e of sim.events.splice(0)) ...
//
// Three rigid bodies turn on fixed axes: balance (theta), lever (phi), escape wheel with the train behind it (psi).
// They touch where their real outlines touch: tooth on stone, jewel on notch and horn, guard pin on roller, lever on banking.
// Nothing here says "unlock", "draw" or "44 degrees". Those come out of the outlines, the friction and the torques.
//
// How it is solved: between events the motion is smooth and a fixed fourth order Runge Kutta step carries it, with the
// forces of the closed contacts found from the condition that they stay closed. Events (a gap closes, a force falls to
// nothing, a corner is passed, a slide reverses) are located to about a picosecond and the step is cut there. An impact is
// solved for all closed contacts at once with restitution and Coulomb friction. While the lever and the wheel rest,
// only the balance moves and the steps are long. The inner grid does not depend on the caller's dt: slow motion and real time
// give the same run, to about 1e-9 rad after a second, which is the rounding of the caller's own clock. A set() that changes something, or a
// shock, cuts the inner step where it falls; that shifts later instants by about a microsecond.
//
// Frames, signs and names: CONTRIBUTING.md. Inside everything is SI. The wheel turns clockwise, so psi falls.

import { makeHairspring } from './hairspring.js';
import { makeMainspring } from './mainspring.js';
import { makePositions } from './positions.js';
import { makeTrain, oilAge } from './train.js';

const TAU = 2 * Math.PI, DEG = Math.PI / 180, G0 = 9.80665, DAY = 86400;

// What movement.yaml does not hold. Every line is ASSUMED unless it says otherwise; README.md says which ones are tuned.
export const ENGINE_DEFAULTS = {
  spring_loss_factor: 1 / 8000, // the wire's own friction, share of its energy lost per radian of swing. PUBLISHED for the sister alloy Ni-Span-C 902, cold
                                // worked, Q about 8000 (Special Metals bulletin); taken for Nivarox, so assumed here
  escapement: true,             // false: lever and wheel taken out, the balance swings alone. spring: noSpring(params) takes the wire out too
  machine_threshold: 0.01,      // a timing machine hears a knock when it carries this share of the beat's loudest (a tenth of its height). assumed
  machine_lift: 44,             // deg, the lift angle the machine is told. ETA prints 44
  mu_jewel: 0.12,               // impulse jewel on the notch, run dry. assumed
  mu_guard: 0.15,               // guard pin on the roller, dry steel on steel or brass. assumed
  bearing_torque: 0,            // N m, constant friction of the balance's bearings on top of positions.js, for ball bearings in a big model
  mu_stone_dry: 0.30,           // stone on tooth when the 9415 has gone. Steel on ruby dry: 0.46 measured (EP 2687580 B1), 0.15 in the CRC tables; the middle, assumed
  mu_lever_pivot: 0.12,         // lever pivots, run dry in ruby. assumed
  v_plastic: 1e-3,              // m/s, slower than this a blow does not bounce
  h_contact: 80e-6,             // s, inner step while lever or wheel move; tests/engine_basic.mjs halves it twice
  h_free: 2e-3,                 // s, inner step while only the balance moves
};
// Not listed because nothing is assumed about them here: air, balance pivots and their oil come from positions.js, the train from train.js,
// the mainspring from mainspring.js, the wire from hairspring.js. Left out: air on lever and wheel (under 0.1 nJ a beat), sound.

// The hardest blow sim.shock() takes. g x ms = 1600 is a stop from 10 m/s; beyond it real pivots, stones and screws have long gone and none of that is in here.
export const HARDEST = { g_ms: 1600, spin_ms: 1e6, why: 'No watch part survives this blow.' };

// ---- the hairspring, solved by hairspring.js and laid out as plain arrays so a worker can post it -------------------------
// spec: { bend: {at, mm}|null, index_deg, pinGap_mm, pinningShift_deg (turns the place where the wire leaves the collet, wire recut to the beat), lean_mm (where the wire rests between the pins), temperature, gravity: [gx, gy], freq }. About 30 ms once warm.
const springs = new Map();
export function buildSpring(params, spec) {
  const { gravity = [0, 0], ...shape } = spec, key = JSON.stringify([shape, params.hairspring, params.balance?.inertia, params.beat]);
  let s = springs.get(key);
  if (!s) {
    const P2 = shape.freq ? { ...params, beat: { ...params.beat, beats_per_hour: shape.freq * 7200 } } : params;
    s = makeHairspring(P2, { bend: shape.bend ?? undefined, index_deg: shape.index_deg ?? 0, pinGap_mm: shape.pinGap_mm, pin_offset: shape.lean_mm ?? 0, ...(shape.pinningShift_deg === undefined ? {} : { pinningShift_deg: shape.pinningShift_deg, recut: true }), temperature: shape.temperature ?? 20, elements: shape.elements ?? 140 });
    springs.set(key, s); if (springs.size > 8) springs.delete(springs.keys().next().value);
  }
  return compileSpring(s.table({ thetaMax: 350 * DEG, n: shape.knots ?? 81, gravity: [gravity[0], gravity[1], 0] }), s, spec);
}
export function compileSpring(tab, s = null, spec = null) {         // even grid, cubic between knots: torque depends on the angle alone, so it does no net work round a cycle
  const n = 1024, lo = tab.theta[0], hi = tab.theta[tab.theta.length - 1], h = (hi - lo) / n, A = () => new Float64Array(n + 1), tq = A(), k = A(), is = A(), di = A(), fx = A(), fy = A(), V = A();
  for (let i = 0; i <= n; i++) { const x = Math.min(hi, lo + i * h), f = tab.force(x); tq[i] = tab.torque(x); k[i] = -tab.stiffness(x); is[i] = tab.inertia(x); di[i] = tab.inertiaSlope(x); fx[i] = f[0]; fy[i] = f[1]; }
  for (let i = 1; i <= n; i++) V[i] = V[i - 1] - h * (tq[i - 1] + tq[i]) / 2 - h * h * (k[i - 1] - k[i]) / 12;
  const v0 = V[n >> 1]; for (let i = 0; i <= n; i++) V[i] -= v0;
  return { lo, h, n, tq, k, is, di, fx, fy, V, balanceInertia: tab.balance_inertia, spec, bend: s?.bend ?? null, touch: tab.touch ?? null, thickness_mm: s ? s.thickness_m * 1e3 : null };
}

// A spring no maker can buy: torque exactly proportional to the angle, no weight, no side push. Shows the escapement's error alone.
export function perfectSpring(params, freq = (params.beat.beats_per_hour) / 7200) {
  const n = 1024, hi = 350 * DEG, lo = -hi, h = (hi - lo) / n, A = f => Float64Array.from({ length: n + 1 }, (_, i) => f(lo + i * h)), I = params.balance.inertia * 1e-10, K = I * (TAU * freq) ** 2;
  return { lo, h, n, tq: A(x => -K * x), k: A(() => -K), is: A(() => 0), di: A(() => 0), fx: A(() => 0), fy: A(() => 0), V: A(x => K * x * x / 2), balanceInertia: I, spec: null, bend: null };
}

// No spring at all, for a balance spinning down.
export const noSpring = params => { const s = perfectSpring(params); for (const k of ['tq', 'k', 'V']) s[k] = new Float64Array(s.n + 1); return s; };

// contacts
const SE = 0, SX = 1, JR = 2, JL = 3, BL = 4, BR = 5, GP = 6, NC = 7;
const NAME = ['entry', 'exit', 'notch_right', 'notch_left', 'banking_left', 'banking_right', 'guard_pin'];

export function createEngine(params, geometry, options = {}) {
  const X = geometry.escapement ?? geometry, O = { ...ENGINE_DEFAULTS, ...options };
  const v = o => (o !== null && typeof o === 'object' && 'v' in o) ? o.v : o;
  const P = (g, k, d) => v(params[g]?.[k]) ?? d;
  const mm = 1e-3, m2 = p => [p[0] * mm, p[1] * mm];

  // ---- bodies and torques -----------------------------------------------------------------------------------------
  const Ez = X.C_ep[1] * mm, Bz = X.C_pb[1] * mm;                 // wheel centre (0,Ez), staff (0,Bz)
  const N = X.escape_wheel.teeth, pitch = TAU / N;
  const teeth = k => P('train', k, 1);
  const ratios = [teeth('escape_pinion') / teeth('fourth_wheel'), teeth('fourth_pinion') / teeth('third_wheel'),
    teeth('third_pinion') / teeth('centre_wheel'), teeth('centre_pinion') / teeth('barrel')];
  const trainRatio = ratios.reduce((a, b) => a * b, 1);           // barrel turns per escape wheel turn
  const set = {                                                    // everything sim.set() may change
    windTurns: null, gravity: [0, 0, G0], temperature: 20, pressure_hPa: 1013.25, pinGap_mm: P('hairspring', 'pin_gap', 0.015), oil: { balance: 0, pallet: 0, train: 0 },
    trainRipple: true,                                             // the push breathes as train teeth come and go. settle() works on the mean
    poise: { ug_cm: P('balance', 'poise_error', 0), angle: 0 }, beatErrorDeg: 0, indexDeg: 0, springBend_mm: 0, pinningShift_deg: P('hairspring', 'pinning_shift', 0), pinLean_mm: 0,
    stoneShift: { entry_mm: 0, exit_mm: 0 }, drawShift: { entry_deg: 0, exit_deg: 0 },   // stones pushed out of their slots; locking faces ground to another angle
    stoneFriction: null, springStrength: 1, guardPin: true, horns: true,                 // null: from movement.yaml with the oil's age; mainspring times this; safety parts taken away
    freq: P('beat', 'beats_per_hour') / 7200, inertia: P('balance', 'inertia'),
  };
  let airDay, Ib, Ie, Il, Iw, ownIw, w0, k0, mb, T0 = 0, etaTrain = 1, etaBack = 1, etaNow = 1, fAir1, fAir2, fOil, fWire, tEnd, endN, sideM, rLev, ml = 0, mlx = 0, mly = 0, gX = 0, gY = 0, train, muS, muJ, muG, eRest, poise = 0, gx = 0, gy = 0, thRest;
  let spring = null, coming = null;                                 // compiled hairspring in use, and the one that takes over at the next turn of the balance
  // the escapement frame as it stands in the movement: its +y runs from the escape wheel to the balance
  const frame = ((P('layout', 'line_of_centres', O.line_of_centres ?? 90)) - 90) * DEG, jewelDir = frame - Math.PI / 2;

  // The mainspring: the shape of the curve is computed by mainspring.js, its height is set by ONE published point, ETA's torque
  // half a turn down. The computed spring alone is stronger than that sheet; info.mainspringScale says by how much.
  const hPerTurn = teeth('barrel') / teeth('centre_pinion');
  const main = O.mainspring ?? makeMainspring(params), fullTurns = main.turns;
  const mainScale = P('mainspring', 'torque_half_turn_let_down_max') / main.torque(fullTurns - 0.5, -1);
  const barrelTorque = turns => turns <= 0 ? 0 : set.springStrength * mainScale * Math.max(0, main.torque(Math.min(turns, fullTurns), -1));   // N mm

  // ---- outlines, in metres, body frames ---------------------------------------------------------------------------
  const S = [X.stones.entry, X.stones.exit].map(s => ({
    L: m2(s.locking_corner), D: m2(s.letoff_corner), nL: s.normal_locking, nI: s.normal_impulse, nD: s.normal_letoff,
    u: s.slot_axis.direction, up: Math.hypot(s.locking_face[1][0] - s.locking_face[0][0], s.locking_face[1][1] - s.locking_face[0][1]) * mm, L0: m2(s.locking_corner), D0: m2(s.letoff_corner), kL: 0, kI: 0, kD: 0, angL: 0, nL0: s.normal_locking,
  }));
  const T = { toe: m2(X.escape_wheel.toe), heel: m2(X.escape_wheel.heel), nP: X.escape_wheel.normal_plane, nF: X.escape_wheel.normal_front, root: m2(X.escape_wheel.front_root) };
  T.kP = T.nP[0] * T.toe[0] + T.nP[1] * T.toe[1];
  T.kF = T.nF[0] * T.toe[0] + T.nF[1] * T.toe[1];
  { const a = Math.atan2(T.heel[1], T.heel[0]) - 0.35; T.nB = [-Math.sin(a), Math.cos(a)]; T.kB = T.nB[0] * T.heel[0] + T.nB[1] * T.heel[1]; }
  let size = Math.hypot(T.toe[0], T.toe[1]) / 3.05e-3; if (Math.abs(size - 1) < 0.05) size = 1;   // tolerances on lengths grow with the machine: 20 for a print twenty times size
  const toothAngle = Math.atan2(T.heel[1], T.heel[0]) - Math.PI / 2;
  const TV = [T.toe, T.heel, T.root];                              // tooth vertices
  function placeStones() {
    S.forEach((s, i) => {
      const d = (i ? set.stoneShift.exit_mm : set.stoneShift.entry_mm) * mm;    // plus = pushed out of the slot, deeper lock
      s.L = [s.L0[0] - d * s.u[0], s.L0[1] - d * s.u[1]]; s.D = [s.D0[0] - d * s.u[0], s.D0[1] - d * s.u[1]];
      const da = (i ? set.drawShift.exit_deg : set.drawShift.entry_deg) * DEG * (i ? 1 : -1) * Math.sign(s.L[0] * s.nL0[0] + s.L[1] * s.nL0[1]), ca = Math.cos(da), sa = Math.sin(da);   // plus = more draw
      s.nL = [s.nL0[0] * ca - s.nL0[1] * sa, s.nL0[0] * sa + s.nL0[1] * ca];
      s.kL = s.nL[0] * s.L[0] + s.nL[1] * s.L[1]; s.kI = s.nI[0] * s.L[0] + s.nI[1] * s.L[1]; s.kD = s.nD[0] * s.D[0] + s.nD[1] * s.D[1];
      s.LU = [s.L[0] + s.up * (s.u[0] * ca - s.u[1] * sa), s.L[1] + s.up * (s.u[0] * sa + s.u[1] * ca)]; s.DU = [s.D[0] + s.up * s.u[0], s.D[1] + s.up * s.u[1]];
      s.V = [s.L, s.D, s.LU, s.DU];
      const pl = s.L, pd = s.D;
      s.angL = Math.atan2(pl[1] - Ez, pl[0]);
      const toeAtLetoff = Math.atan2(pd[1] - Ez, pd[0]) - toothAngle;             // where the toe is when the heel lets go
      s.window = toeAtLetoff - 0.5 * X.angles_deg.drop * DEG;                       // the tooth in play has its toe between this and this + pitch
    });
  }
  const jw = X.impulse_jewel, J = { r: jw.centre_radius * mm, rho: jw.round_radius * mm, flat: jw.flat_offset * mm, hc: jw.half_chord * mm };
  // each prong of the fork as a convex outline: notch side, horn, tip, back
  const prongs = (() => {
    const f = X.fork, hw = f.notch.half_width, tip = f.horn.inner[f.horn.inner.length - 1], back = f.horn.outer[1];
    const outline = horns => [[hw, f.notch.bottom_y], [hw, f.notch.mouth_y], ...(horns ? [tip, f.horn.tip_outer, back] : [[Math.max(back[0], hw + 0.2), f.notch.mouth_y]]), [Math.max(back[0], hw + 0.2), f.notch.bottom_y]].map(m2);
    const make = pp => {                                            // outward normals, the last edge (steel behind) left out
      const E = [];
      for (let i = 0; i < pp.length - 1; i++) {
        const a = pp[i], b = pp[i + 1], l = Math.hypot(b[0] - a[0], b[1] - a[1]); if (l < 1e-9) continue;
        let n = [-(b[1] - a[1]) / l, (b[0] - a[0]) / l];
        const c = pp.reduce((s, q) => [s[0] + q[0] / pp.length, s[1] + q[1] / pp.length], [0, 0]);
        if (n[0] * (c[0] - a[0]) + n[1] * (c[1] - a[1]) > 0) n = [-n[0], -n[1]];
        E.push({ n, k: n[0] * a[0] + n[1] * a[1] });
      }
      return { V: pp, E, EX: Float64Array.from(E, e => e.n[0]), EY: Float64Array.from(E, e => e.n[1]), EK: Float64Array.from(E, e => e.k), VX: Float64Array.from(pp, q => q[0]), VY: Float64Array.from(pp, q => q[1]) };
    };
    return [true, false].map(h => { const pts = outline(h); return [make(pts), make(pts.map(p => [-p[0], p[1]]))]; });   // with and without horns: right, left
  })();
  let prong = prongs[0];
  const bank = X.angles_deg.bank * DEG, bankArm = Math.hypot(...X.bankings.left.contact) * mm;
  const pin = { L: X.fork.guard_pin.nose_centre[1] * mm, rho: X.fork.guard_pin.nose_radius * mm };
  const rol = { R: X.roller.safety_radius * mm, half: X.roller.crescent.half_angle_deg * DEG };
  rol.K = [[rol.R * Math.sin(rol.half), -rol.R * Math.cos(rol.half)], [-rol.R * Math.sin(rol.half), -rol.R * Math.cos(rol.half)]];

  function refresh() {
    kFor = null;
    const f = set.freq; w0 = TAU * f;
    if (!spring) spring = O.spring ?? buildSpring(params, springSpec());
    train = O.train_efficiency !== undefined && O.trainInertia !== undefined ? { efficiency: O.train_efficiency, inertia_mg_cm2: O.trainInertia, at: () => O.train_efficiency }   // a machine without our train: a drum on the arbor, a fork clock
      : makeTrain(params, { oilYears: set.oil.train }); etaTrain = O.train_efficiency ?? train.efficiency; etaBack = O.train_efficiency ?? train.efficiency_back ?? train.efficiency;
    Ib = set.inertia / P('balance', 'inertia') * spring.balanceInertia; Ie = Ib;
    Il = (O.leverInertia ?? X.fork.inertia_mg_cm2) * 1e-10;
    ownIw = (O.wheelInertia ?? X.escape_wheel.inertia_mg_cm2) * 1e-10; Iw = ownIw + (O.trainInertia ?? train.inertia_mg_cm2) * 1e-10;
    k0 = -(spring.tq[spring.n] - spring.tq[0]) / (spring.n * spring.h);  // mean stiffness, only used to quote energies
    mb = P('balance', 'mass') * 1e-6;
    const g = set.gravity, ax = Math.abs(g[2]), ra = Math.hypot(g[0], g[1]);
    const age = set.oil;                                            // years since oiling
    const pos = makePositions(params, { temperature: set.temperature, oilYears: age.balance, pressure: set.pressure_hPa * 100 }).fast;
    airDay ??= makePositions(params, { temperature: 20, oilYears: 0, pressure: 101325 }).fast.air_inertia_kgm2;
    Ib += pos.air_inertia_kgm2 - airDay; Ie = Ib;                     // air dragged along by the rim. The watch was regulated with it at 20 C and 1013 hPa, so only the change counts
    sideM = pos.side_m; endN = pos.end_Nm_per_N; tEnd = endN * mb * ax + O.bearing_torque; fOil = pos.viscous; fAir1 = pos.air_linear; fAir2 = pos.air_square; gx = g[0]; gy = g[1];
    fWire = (options.spring_loss_factor ?? P('balance_losses', 'wire_loss_factor') ?? O.spring_loss_factor) * k0 / w0;                          // loses 2 pi x factor x energy each swing there and back
    ml = X.fork.mass_mg * 1e-6; mlx = X.fork.centre_of_mass[0] * mm * ml; mly = X.fork.centre_of_mass[1] * mm * ml;
    gX = gx * Math.cos(frame) + gy * Math.sin(frame); gY = gy * Math.cos(frame) - gx * Math.sin(frame);   // gravity in the escapement frame
    rLev = O.mu_lever_pivot * P('escapement', 'pallet_pivot_diameter', 0.13) / 2 * mm;
    const wet = P('escapement', 'friction_ruby_steel');
    muS = set.stoneFriction ?? wet + Math.max(0, O.mu_stone_dry - wet) * oilAge(age.pallet).dry; prong = prongs[set.horns ? 0 : 1]; muJ = O.mu_jewel; muG = O.mu_guard;
    eRest = P('escapement', 'restitution');
    poise = set.poise.ug_cm * 1e-9 * 1e-2;                          // kg m, a weight at `angle` on the balance, from the jewel, anticlockwise
    thRest = set.beatErrorDeg * DEG;
    refreshTorque();
    muC[SE] = muC[SX] = muS; muC[JR] = muC[JL] = muJ; muC[GP] = muG;
    placeStones();
  }

  const springSpec = () => ({ bend: typeof set.springBend_mm === 'object' ? (set.springBend_mm?.mm ? set.springBend_mm : null) : set.springBend_mm ? { at: 0.93, mm: set.springBend_mm } : null,
    index_deg: set.indexDeg, pinGap_mm: set.pinGap_mm, pinningShift_deg: set.pinningShift_deg, lean_mm: set.pinLean_mm, temperature: set.temperature, gravity: [set.gravity[0], set.gravity[1]], freq: set.freq });
  let wanted = '';
  function askSpring() {                                            // the wire has changed: solve it here, or let the caller's worker do it
    if (O.spring) return;                                           // the caller brought a spring of their own
    const spec = springSpec(), key = JSON.stringify(spec); if (key === wanted) return; wanted = key;
    const take = c => { if (key === wanted) coming = c; };
    if (O.solveSpring) O.solveSpring(spec, take); else take(buildSpring(params, spec));
  }

  // ---- state ------------------------------------------------------------------------------------------------------
  let wind = fullTurns - 0.5;                                       // turns left in the barrel
  const muC = new Float64Array(NC);
  let q = new Float64Array(6);                                      // theta omega phi phidot psi psidot
  let t0 = 0, dropped = 0;                                          // psi is kept near zero, dropped counts whole teeth
  let frozen = true;                                                // lever and wheel at rest
  let act = [], feat = new Int32Array(NC), sgn = new Float64Array(NC); // closed contacts, what touches what, way of sliding
  let sWh = -1;                                                     // way the wheel goes: -1 forward, +1 recoiling
  let sOm = -1;                                                     // sign of omega for pivot friction
  let broken = null;
  const loss = { air: 0, pivot: 0, entry: 0, exit: 0, jewel: 0, guard: 0, pivot_oil: 0, wire: 0, lever_pivot: 0, train: 0, impact: 0, given: 0 };   // J since clearLog, at the last inner node
  const shown = { ...loss };                                        // the same at the instant the caller asked for
  // work arrays
  const JN = new Float64Array(NC * 3), JT = new Float64Array(NC * 3), GA = new Float64Array(NC), GG = new Float64Array(NC), FN = new Float64Array(NC);
  let sT = 0, cT = 1, sP = 0, cP = 1, sW = 0, cW = 1;
  const NX = new Float64Array(NC), NY = new Float64Array(NC);       // contact normals
  // which way the normal force acts on the lever: + along the stored normal. Set by the feature: the normal always points out of the first body
  const onLever = new Int8Array(NC), leverSide = c => onLever[c];
  let cnx = 0, cny = 0, cpx = 0, cpy = 0;                           // last evaluated contact normal and point

  function trig(y) { sT = Math.sin(y[0]); cT = Math.cos(y[0]); sP = Math.sin(y[2]); cP = Math.cos(y[2]); sW = Math.sin(y[4]); cW = Math.cos(y[4]); }

  // Line on body A, point (with radius rho) on body B. n: outward normal of A in the world; r: point from A's centre; b: from B's centre.
  function pair(c, nx, ny, rx, ry, bx, by, rho, iA, iB, y) {
    const nb = nx * bx + ny * by, nr = nx * rx + ny * ry, va = y[2 * iA + 1], vb = y[2 * iB + 1], o = 3 * c;
    JN[o] = JN[o + 1] = JN[o + 2] = JT[o] = JT[o + 1] = JT[o + 2] = 0;
    JN[o + iB] = bx * ny - by * nx; JN[o + iA] = nx * ry - ny * rx;
    JT[o + iB] = nb - rho; JT[o + iA] = rho - nr;
    GA[c] = -nb * vb * vb + 2 * nb * va * vb - nr * va * va;
    cnx = nx; cny = ny; NX[c] = nx; NY[c] = ny; onLever[c] = iA === 1 ? -1 : 1;
  }
  // Two rounds: centre a + radius r1 on the balance, centre b + radius r2 on the lever.
  function rounds(c, ax, ay, r1, bx, by, r2, y) {
    const dx = ax - bx, dy = Bz + ay - by, d = Math.hypot(dx, dy), nx = dx / d, ny = dy / d, o = 3 * c, vt = y[1], vp = y[3];
    JN[o] = ax * ny - ay * nx; JN[o + 1] = -(bx * ny - by * nx); JN[o + 2] = 0;
    JT[o] = nx * ax + ny * ay - r1; JT[o + 1] = -(nx * bx + ny * by + r2); JT[o + 2] = 0;
    const ux = -vt * ay + vp * by, uy = vt * ax - vp * bx, un = ux * nx + uy * ny;
    GA[c] = (ux * ux + uy * uy - un * un) / d + nx * (-vt * vt * ax + vp * vp * bx) + ny * (-vt * vt * ay + vp * vp * by);
    GG[c] = d - r1 - r2; cnx = nx; cny = ny; NX[c] = nx; NY[c] = ny; onLever[c] = -1; cpx = bx + r2 * nx; cpy = by + r2 * ny;
  }

  // ---- tooth on stone. features: 0..3 toe,heel,root on locking face(0) ; code = axis*4 + vertex -------------------------
  // axes 0 locking face, 1 impulse face, 2 let-off face (stone) ; 3 tooth plane, 4 tooth front, 5 tooth back (wheel)
  let tooth = [0, 0];
  const pickTooth = (i, y) => { // index k so the toe angle 90deg + psi + k pitch lies in (window, window + pitch)
    const base = Math.PI / 2 + y[4]; return Math.ceil((S[i].window - base + y[2] * 0) / pitch);
  };
  function stoneFeature(c, code, y) {                               // fills JN JT GA GG
    const s = S[c], ax = code >> 2, vi = code & 3, k = tooth[c] * pitch;
    const ck = Math.cos(k), sk = Math.sin(k), cw = cW * ck - sW * sk, sw = sW * ck + cW * sk;
    if (ax < 3) {
      const n = ax === 0 ? s.nL : ax === 1 ? s.nI : s.nD, kk = ax === 0 ? s.kL : ax === 1 ? s.kI : s.kD, p = TV[vi];
      const nx = cP * n[0] - sP * n[1], ny = sP * n[0] + cP * n[1], bx = cw * p[0] - sw * p[1], by = sw * p[0] + cw * p[1], ry = Ez + by;
      GG[c] = nx * bx + ny * ry - kk; cpx = bx; cpy = ry;
      pair(c, nx, ny, bx, ry, bx, by, 0, 1, 2, y);
    } else {
      const n = ax === 3 ? T.nP : ax === 4 ? T.nF : T.nB, kk = ax === 3 ? T.kP : ax === 4 ? T.kF : T.kB, p = s.V[vi];
      const nx = cw * n[0] - sw * n[1], ny = sw * n[0] + cw * n[1], bx = cP * p[0] - sP * p[1], by = sP * p[0] + cP * p[1], ry = by - Ez;
      GG[c] = nx * bx + ny * ry - kk; cpx = bx; cpy = by;
      pair(c, nx, ny, bx, ry, bx, by, 0, 2, 1, y);
    }
  }
  let bestCode = 0;
  function stoneGap(c, y) {                                         // signed gap of tooth and stone, bestCode says what is nearest
    const s = S[c]; tooth[c] = pickTooth(c, y);
    const k = tooth[c] * pitch, ck = Math.cos(k), sk = Math.sin(k), cw = cW * ck - sW * sk, sw = sW * ck + cW * sk;
    let best = -1; bestCode = 0;
    // tooth points in the lever frame
    const f0x = cw * T.toe[0] - sw * T.toe[1], f0y = Ez + sw * T.toe[0] + cw * T.toe[1], h0x = cw * T.heel[0] - sw * T.heel[1], h0y = Ez + sw * T.heel[0] + cw * T.heel[1], r0x = cw * T.root[0] - sw * T.root[1], r0y = Ez + sw * T.root[0] + cw * T.root[1];
    const tx = cP * f0x + sP * f0y, ty = cP * f0y - sP * f0x, hx = cP * h0x + sP * h0y, hy = cP * h0y - sP * h0x, rx = cP * r0x + sP * r0y, ry = cP * r0y - sP * r0x;
    for (let a = 0; a < 3; a++) {
      const n = a === 0 ? s.nL : a === 1 ? s.nI : s.nD, kk = a === 0 ? s.kL : a === 1 ? s.kI : s.kD;
      const g0 = n[0] * tx + n[1] * ty - kk, g1 = n[0] * hx + n[1] * hy - kk, g2 = n[0] * rx + n[1] * ry - kk;
      let g = g0, vi = 0; if (g1 < g) { g = g1; vi = 1; } if (g2 < g) { g = g2; vi = 2; }
      if (g > best) { best = g; bestCode = a * 4 + vi; }
    }
    for (let a = 3; a < 6; a++) {
      const n = a === 3 ? T.nP : a === 4 ? T.nF : T.nB, kk = a === 3 ? T.kP : a === 4 ? T.kF : T.kB;
      const nx = cw * n[0] - sw * n[1], ny = sw * n[0] + cw * n[1], lx = cP * nx + sP * ny, ly = cP * ny - sP * nx, off = ny * Ez + kk;
      let g = 1, vi = 0;
      for (let i = 0; i < 4; i++) { const p = s.V[i], gg = lx * p[0] + ly * p[1] - off; if (gg < g) { g = gg; vi = i; } }
      if (g > best) { best = g; bestCode = a * 4 + vi; }
    }
    return best;
  }

  // ---- jewel on a prong. code: edge i -> i*4 + (0 round, 1 right corner, 2 left corner) ; 100 + vertex: round on corner ; 200 + vertex: flat on corner
  const corner = [[0, 0], [J.hc, -J.r - J.flat], [-J.hc, -J.r - J.flat]];
  function jewelFeature(c, code, y) {
    const p = prong[c - JR];
    if (code < 100) {
      const e = p.E[code >> 2], w = code & 3, nx = cP * e.n[0] - sP * e.n[1], ny = sP * e.n[0] + cP * e.n[1];
      const px = w ? corner[w][0] : 0, py = w ? corner[w][1] : -J.r, rho = w ? 0 : J.rho;
      const bx = cT * px - sT * py, by = sT * px + cT * py, ry = Bz + by;
      GG[c] = nx * bx + ny * ry - e.k - rho; cpx = bx - rho * nx; cpy = ry - rho * ny;
      pair(c, nx, ny, bx, ry, bx, by, rho, 1, 0, y);
    } else if (code < 200) {
      const V = p.V[code - 100];
      rounds(c, sT * J.r, -cT * J.r, J.rho, cP * V[0] - sP * V[1], sP * V[0] + cP * V[1], 0, y);
    } else {
      const V = p.V[code - 200], bx = cP * V[0] - sP * V[1], by = sP * V[0] + cP * V[1], nx = sT, ny = -cT, ry = by - Bz;
      GG[c] = nx * bx + ny * ry - (J.r + J.flat); cpx = bx; cpy = by;
      pair(c, nx, ny, bx, ry, bx, by, 0, 0, 1, y);
    }
  }
  const FAR = 1;
  function jewelGap(c, y) {
    if (cT < 0.35) return FAR;                                      // jewel on the far side of the staff
    const p = prong[c - JR], EX = p.EX, EY = p.EY, EK = p.EK, VX = p.VX, VY = p.VY, ne = EX.length, nv = VX.length, rho = J.rho, flat = J.flat, face = J.r + flat;
    const x0 = J.r * sT, y0 = Bz - J.r * cT, lx = cP * x0 + sP * y0, ly = cP * y0 - sP * x0;   // round centre, world, then lever frame
    const sr = sT * cP - cT * sP, cr = cT * cP + sT * sP;           // jewel turned by theta - phi in the lever frame
    let best = -1; bestCode = 0;
    for (let i = 0; i < ne; i++) {
      const nx = EX[i], ny = EY[i], dy = sr * nx - cr * ny, base = nx * lx + ny * ly - EK[i];   // dx, dy: direction -n seen from the jewel
      let g, w = 0;
      if (dy * rho >= -flat) g = base - rho; else { const dx = -(cr * nx + sr * ny); w = dx > 0 ? 1 : 2; g = base - (dx > 0 ? dx : -dx) * J.hc + dy * flat; }
      if (g > best) { best = g; bestCode = i * 4 + w; }
    }
    let dm = 1, vi = 0, gf = 1, vf = 0; const bx = sP * Bz, by = cP * Bz;                      // staff in the lever frame
    for (let i = 0; i < nv; i++) {
      const ux = lx - VX[i], uy = ly - VY[i], d = ux * ux + uy * uy; if (d < dm) { dm = d; vi = i; }
      const g = sr * (VX[i] - bx) - cr * (VY[i] - by) - face; if (g < gf) { gf = g; vf = i; }
    }
    dm = Math.sqrt(dm);
    if (dm - rho > best) {
      const ex = (VX[vi] - lx) / dm, ey = (VY[vi] - ly) / dm, dy = cr * ey - sr * ex; let nearest = dy * rho >= -flat;
      for (let i = 0; i < nv && nearest; i++) if (ex * (VX[vi] - VX[i]) + ey * (VY[vi] - VY[i]) > 1e-12) nearest = false;   // the corner must be the near point, not the side
      if (nearest) { best = dm - rho; bestCode = 100 + vi; }
    }
    if (gf > best) { best = gf; bestCode = 200 + vf; }
    return best;
  }

  function guardFeature(code, y) {
    const bx = -sP * pin.L, by = cP * pin.L;
    if (code === 0) rounds(GP, 0, 0, rol.R, bx, by, pin.rho, y);
    else { const K = rol.K[code - 1]; rounds(GP, cT * K[0] - sT * K[1], sT * K[0] + cT * K[1], 0, bx, by, pin.rho, y); }
  }
  function guardGap(y) {
    const gx = -sP * pin.L, gy = cP * pin.L - Bz, lx = cT * gx + sT * gy, ly = cT * gy - sT * gx;   // nose in the balance frame
    if (Math.abs(Math.atan2(lx, -ly)) >= rol.half) { bestCode = 0; return Math.hypot(lx, ly) - rol.R - pin.rho; }
    const a = Math.hypot(lx - rol.K[0][0], ly - rol.K[0][1]), b = Math.hypot(lx - rol.K[1][0], ly - rol.K[1][1]);
    bestCode = a < b ? 1 : 2; return Math.min(a, b) - pin.rho;
  }

  function feature(c, code, y) {
    if (c <= SX) stoneFeature(c, code, y);
    else if (c <= JL) jewelFeature(c, code, y);
    else if (c === GP) guardFeature(code, y);
    else {
      const o = 3 * c, s = c === BL ? -1 : 1; JN[o] = JN[o + 2] = JT[o] = JT[o + 1] = JT[o + 2] = 0;
      JN[o + 1] = s * bankArm; GA[c] = 0; GG[c] = (bank + s * y[2]) * bankArm;
      const w = X.bankings[c === BL ? 'left' : 'right']; cpx = w.contact[0] * mm; cpy = w.contact[1] * mm; cnx = w.normal[0]; cny = w.normal[1]; NX[c] = cnx; NY[c] = cny; onLever[c] = -1;
    }
  }
  function gap(c, y) {
    if (c <= SX) return stoneGap(c, y);
    if (c <= JL) return jewelGap(c, y);
    bestCode = 0;
    if (c === BL) return (bank - y[2]) * bankArm;
    if (c === BR) return (bank + y[2]) * bankArm;
    return set.guardPin ? guardGap(y) : FAR;
  }
  // ---- a blow on the case: a half sine of acceleration. In the frame of the plate it is a change of gravity, and for a turning blow a push
  // on every body the other way round. Written into gx gy gX gY tEnd at the instant `at`, for as long as it lasts.
  let shock = null, spin = 0;                                       // { from, till, x, y, z (m/s2 at the peak), spin (rad/s2 at the peak) }
  function feel(at) {
    const s = at <= shock.from || at >= shock.till ? 0 : Math.sin(Math.PI * (at - shock.from) / (shock.till - shock.from)), g = set.gravity;
    gx = g[0] - s * shock.x; gy = g[1] - s * shock.y; spin = -s * shock.spin; tEnd = endN * mb * Math.abs(g[2] - s * shock.z) + O.bearing_torque;
    gX = gx * Math.cos(frame) + gy * Math.sin(frame); gY = gy * Math.cos(frame) - gx * Math.sin(frame);
  }
  const dotv = (A, c, y) => A[3 * c] * y[1] + A[3 * c + 1] * y[3] + A[3 * c + 2] * y[5];

  // ---- forces -----------------------------------------------------------------------------------------------------
  const a = new Float64Array(3);
  let pAir = 0, pPiv = 0, pOil = 0, pWire = 0;
  function balanceTorque(th, om) {                                  // everything on the balance but the contacts; also sets Ie, balance and moving wire together
    const S = spring, x = (th - thRest - S.lo) / S.h, i = x < 0 ? 0 : x >= S.n ? S.n - 1 : x | 0, u = x - i, w = 1 - u;
    const Ts = w * w * ((1 + 2 * u) * S.tq[i] + u * S.h * S.k[i]) + u * u * ((3 - 2 * u) * S.tq[i + 1] - w * S.h * S.k[i + 1]);
    Ie = Ib + w * w * ((1 + 2 * u) * S.is[i] + u * S.h * S.di[i]) + u * u * ((3 - 2 * u) * S.is[i + 1] - w * S.h * S.di[i + 1]);
    const dI = 6 * u * w * (S.is[i + 1] - S.is[i]) / S.h + w * (1 - 3 * u) * S.di[i] - u * (2 - 3 * u) * S.di[i + 1];
    const Nx = mb * gx + S.fx[i] * w + S.fx[i + 1] * u, Ny = mb * gy + S.fy[i] * w + S.fy[i + 1] * u;   // side load on the two pivots
    const Ta = -(fAir1 + fAir2 * Math.abs(om)) * om, Tp = -(tEnd + sideM * Math.sqrt(Nx * Nx + Ny * Ny)) * sOm;
    pAir = -Ta * om; pPiv = -Tp * om; pOil = fOil * om * om; pWire = fWire * om * om;
    let T = Ts + Ta + Tp - (fOil + fWire) * om - 0.5 * dI * om * om + Ie * spin;
    if (poise > 0 && (gx || gy)) { const b = jewelDir + th + set.poise.angle; T += poise * (Math.cos(b) * gy - Math.sin(b) * gx); }
    return T;
  }
  // small dense solve, up to 4 contacts
  const A4 = new Float64Array(20);
  function solveN(set_, n, rhs, out) {
    // A_ij = Jn_i M^-1 (Jn_j - mu s Jt_j)
    const W = 5;
    for (let i = 0; i < n; i++) {
      const oi = 3 * set_[i];
      for (let j = 0; j < n; j++) {
        const cj = set_[j], oj = 3 * cj, f = muC[cj] * sgn[cj];
        A4[i * W + j] = JN[oi] * (JN[oj] - f * JT[oj]) / Ie + JN[oi + 1] * (JN[oj + 1] - f * JT[oj + 1]) / Il + JN[oi + 2] * (JN[oj + 2] - f * JT[oj + 2]) / Iw;
      }
      A4[i * W + n] = rhs[i];
    }
    for (let k = 0; k < n; k++) {
      let p = k; for (let i = k + 1; i < n; i++) if (Math.abs(A4[i * W + k]) > Math.abs(A4[p * W + k])) p = i;
      if (Math.abs(A4[p * W + k]) < 1e-30) return false;
      if (p !== k) for (let j = k; j <= n; j++) { const z = A4[k * W + j]; A4[k * W + j] = A4[p * W + j]; A4[p * W + j] = z; }
      for (let i = k + 1; i < n; i++) { const f = A4[i * W + k] / A4[k * W + k]; if (f) for (let j = k; j <= n; j++) A4[i * W + j] -= f * A4[k * W + j]; }
    }
    for (let i = n - 1; i >= 0; i--) { let s = A4[i * W + n]; for (let j = i + 1; j < n; j++) s -= A4[i * W + j] * out[j]; out[i] = s / A4[i * W + i]; }
    return true;
  }
  const KV = 8e3, rhs = new Float64Array(5), sol = new Float64Array(5);
  // accelerations with the contacts in `set_` closed; fills FN. Returns friction power through pw
  let pwE = 0, pwX = 0, pwJ = 0, pwG = 0, pwL = 0, pwT = 0;
  function accel(y, set_, n) {
    const push = pushOn(), f0 = balanceTorque(y[0], y[1]) / Ie, f2 = (push + ownIw * spin) / Iw, Tg = (mlx * cP - mly * sP) * gY - (mlx * sP + mly * cP) * gX + Il * spin; let f1 = Tg / Il;   // the lever is not poised: its own weight turns it a little
    pwE = pwX = pwJ = pwG = pwL = 0; pwT = Math.abs(y[5]) * Math.abs(T0 + push);
    if (!n) { a[0] = f0; a[1] = f1; a[2] = f2; return; }
    const kv = KV, kg = KV * KV / 4;                                 // gentle pull back of drift, 1/s and 1/s2
    const lever = y[3] / Math.sqrt(y[3] * y[3] + 0.0025);            // sign of the lever's motion, smoothed over 0.05 rad/s
    for (let i = 0; i < n; i++) feature(set_[i], feat[set_[i]], y);
    let m00 = 0, m01 = 0, m10 = 0, m11 = 0;
    if (n < 3) {
      const o = 3 * set_[0], f = muC[set_[0]] * sgn[set_[0]], e0 = (JN[o] - f * JT[o]) / Ie, e1 = (JN[o + 1] - f * JT[o + 1]) / Il, e2 = (JN[o + 2] - f * JT[o + 2]) / Iw;
      m00 = JN[o] * e0 + JN[o + 1] * e1 + JN[o + 2] * e2;
      if (n === 2) { const p = 3 * set_[1], g = muC[set_[1]] * sgn[set_[1]], h0 = (JN[p] - g * JT[p]) / Ie, h1 = (JN[p + 1] - g * JT[p + 1]) / Il, h2 = (JN[p + 2] - g * JT[p + 2]) / Iw; m10 = JN[p] * e0 + JN[p + 1] * e1 + JN[p + 2] * e2; m01 = JN[o] * h0 + JN[o + 1] * h1 + JN[o + 2] * h2; m11 = JN[p] * h0 + JN[p + 1] * h1 + JN[p + 2] * h2; }
    }
    for (let pass = 0; ; pass++) {
      for (let i = 0; i < n; i++) {
        const c = set_[i], o = 3 * c, gd = JN[o] * y[1] + JN[o + 1] * y[3] + JN[o + 2] * y[5];
        rhs[i] = -GA[c] - kv * gd - kg * GG[c] - (JN[o] * f0 + JN[o + 1] * f1 + JN[o + 2] * f2);
      }
      if (n === 1) sol[0] = Math.abs(m00) > 1e-30 ? rhs[0] / m00 : 0;
      else if (n === 2) { const det = m00 * m11 - m01 * m10; if (Math.abs(det) > 1e-14 * Math.abs(m00 * m11)) { sol[0] = (rhs[0] * m11 - rhs[1] * m01) / det; sol[1] = (rhs[1] * m00 - rhs[0] * m10) / det; } else sol[0] = sol[1] = 0; }
      else if (!solveN(set_, n, rhs, sol)) for (let i = 0; i < n; i++) sol[i] = 0;
      if (pass) break;
      let Fx = 0, Fy = 0;                                            // load on the lever's pivots, then once more with their friction
      for (let i = 0; i < n; i++) { const c = set_[i], s = leverSide(c); Fx += s * sol[i] * NX[c]; Fy += s * sol[i] * NY[c]; }
      const Tl = -rLev * Math.sqrt(Fx * Fx + Fy * Fy) * lever; f1 = (Tg + Tl) / Il; pwL = -Tl * y[3];
    }
    a[0] = f0; a[1] = f1; a[2] = f2;
    for (let i = 0; i < n; i++) {
      const c = set_[i], o = 3 * c, f = muC[c] * sgn[c], Nf = sol[i]; FN[c] = Nf;
      a[0] += Nf * (JN[o] - f * JT[o]) / Ie; a[1] += Nf * (JN[o + 1] - f * JT[o + 1]) / Il; a[2] += Nf * (JN[o + 2] - f * JT[o + 2]) / Iw;
      const pw = Nf * f * dotv(JT, c, y);
      if (c === SE) pwE += pw; else if (c === SX) pwX += pw; else if (c <= JL) pwJ += pw; else if (c === GP) pwG += pw;
    }
  }

  // ---- one Runge Kutta step of size h from y into z, work of the losses into wk --------------------------------------
  const k1 = new Float64Array(6), k2 = new Float64Array(6), k3 = new Float64Array(6), k4 = new Float64Array(6), yt = new Float64Array(6), wk = new Float64Array(10);
  function deriv(y, k) {
    if (frozen) { k[0] = y[1]; k[1] = balanceTorque(y[0], y[1]) / Ie; k[2] = k[3] = k[4] = k[5] = 0; return; }
    trig(y); accel(y, act, act.length);
    k[0] = y[1]; k[1] = a[0]; k[2] = y[3]; k[3] = a[1]; k[4] = y[5]; k[5] = a[2];
  }
  function gather(f) { wk[0] += f * pAir; wk[1] += f * pPiv; wk[6] += f * pOil; wk[7] += f * pWire; if (!frozen) { wk[2] += f * pwE; wk[3] += f * pwX; wk[4] += f * pwJ; wk[5] += f * pwG; wk[8] += f * pwL; wk[9] += f * pwT; } }
  let kFor = null; const kq = new Float64Array(6), pq = new Float64Array(10);   // the slope at q and the losses there, while they hold
  function keepSlope(y) { kFor = y; kq.set(k1); pq[0] = pAir; pq[1] = pPiv; pq[2] = pOil; pq[3] = pWire; pq[4] = pwE; pq[5] = pwX; pq[6] = pwJ; pq[7] = pwG; pq[8] = pwL; pq[9] = pwT; }
  function rk(y, h, z) {
    wk.fill(0);
    if (shock) { rkShock(y, h, z); return; }
    // every step and every try of the root search starts at q, so its first slope is worked out once
    if (y !== kFor) { deriv(y, k1); keepSlope(y); } else { k1.set(kq); pAir = pq[0]; pPiv = pq[1]; pOil = pq[2]; pWire = pq[3]; pwE = pq[4]; pwX = pq[5]; pwJ = pq[6]; pwG = pq[7]; pwL = pq[8]; pwT = pq[9]; } gather(h / 6);
    for (let i = 0; i < 6; i++) yt[i] = y[i] + 0.5 * h * k1[i]; deriv(yt, k2); gather(h / 3);
    for (let i = 0; i < 6; i++) yt[i] = y[i] + 0.5 * h * k2[i]; deriv(yt, k3); gather(h / 3);
    for (let i = 0; i < 6; i++) yt[i] = y[i] + h * k3[i]; deriv(yt, k4); gather(h / 6);
    for (let i = 0; i < 6; i++) z[i] = y[i] + h / 6 * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]);
  }

  function rkShock(y, h, z) {                                       // the same with the blow's own clock
    feel(t0); deriv(y, k1); gather(h / 6);
    feel(t0 + h / 2); for (let i = 0; i < 6; i++) yt[i] = y[i] + 0.5 * h * k1[i]; deriv(yt, k2); gather(h / 3);
    for (let i = 0; i < 6; i++) yt[i] = y[i] + 0.5 * h * k2[i]; deriv(yt, k3); gather(h / 3);
    feel(t0 + h); for (let i = 0; i < 6; i++) yt[i] = y[i] + h * k3[i]; deriv(yt, k4); gather(h / 6);
    for (let i = 0; i < 6; i++) z[i] = y[i] + h / 6 * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]);
  }

  // ---- events -----------------------------------------------------------------------------------------------------
  const queue = [];                                                 // events not yet handed out, in time order
  const emit = (kind, e) => { queue.push({ t: t0, kind, ...e }); if (e.energy_J > 0) knocks.push({ t: t0, th: q[0], kind, stone: e.stone, energy_J: e.energy_J }); };
  // What a timing machine hears. It starts its clock at the first knock above its threshold, stops it at the loudest, and turns that time
  // into an amplitude as if the balance had turned the lift angle it was told between the two: lift / (2 pi f t).
  let knocks = []; const beats = [];                                // knocks of this beat; {first, loudest, side} of the beats before
  function closeBeat() {
    const n = knocks.length; if (!n) return;
    let top = knocks[0]; for (const k of knocks) if (k.energy_J > top.energy_J) top = k;
    const first = knocks.find(k => k.energy_J >= O.machine_threshold * top.energy_J);
    beats.push({ first: first.t, loudest: top.t, turned: Math.abs(top.th - first.th) / DEG, knocks }); if (beats.length > 4000) beats.shift(); if (beats.length > 4) beats[beats.length - 5].knocks = null;
    knocks = [];
  }
  function machine(lift = O.machine_lift) {
    const n = beats.length; if (n < 5) return { amplitude_deg: NaN, rate_s_per_day: NaN, beat_error_ms: NaN, first_to_loudest_ms: NaN, lift_angle_deg: lift, angle_between_noises_deg: NaN };
    const m = (n - 1) - ((n - 1) % 2), T2 = (beats[n - 1].first - beats[n - 1 - m].first) / (m / 2), k = Math.min(20, n - 2), w = beats.slice(-Math.min(20, n));
    let be = 0; for (let i = n - 1; i > n - 1 - k; i--) be += Math.abs(beats[i].first - 2 * beats[i - 1].first + beats[i - 2].first) / 2 / k;
    const each = w.map(b => lift / (TAU * set.freq * (b.loudest - b.first))), gap = w.reduce((a, b) => a + b.loudest - b.first, 0) / w.length;
    return { amplitude_deg: each.reduce((a, b) => a + b, 0) / each.length, rate_s_per_day: DAY * (1 / (T2 * set.freq) - 1), beat_error_ms: be * 1e3, first_to_loudest_ms: gap * 1e3, lift_angle_deg: lift,
      angle_between_noises_deg: w.reduce((a, b) => a + b.turned, 0) / w.length };   // what the balance really turned between the two noises. Told this in place of 44, the machine prints the true swing
  }
  const tolG = 2e-12 * size;                                               // m
  const safe = new Float64Array(NC), reachJ = J.r + J.rho + J.flat, reachW = Math.hypot(T.heel[0], T.heel[1]);   // safe[c]: until when contact c cannot close at twice today's speeds
  const closing = (c, z) => { feature(c, bestCode, z); return dotv(JN, c, z) < 0; };
  // What went wrong during a trial step ending at z: returns [kind, contact] with f(z) < 0, or null
  let zKnown = false; const kz = new Float64Array(3), pz = new Float64Array(10);   // the slope at the end of the step, kept for the start of the next
  function trouble(z, tz) {
    zKnown = false;
    if (z[1] * sOm < 0) return { w: 'turn', c: -1 };
    if (frozen && !O.escapement) return null;
    if (frozen) { trig(z); for (let c = JR; c <= JL; c++) if (gap(c, z) < 0 && closing(c, z)) return { w: 'close', c }; if (gap(GP, z) < 0 && !act.includes(GP)) return { w: 'close', c: GP }; return null; }
    trig(z); const vMax = 2 * (Math.abs(z[1]) * reachJ + Math.abs(z[3]) * Bz + Math.abs(z[5]) * reachW) + 0.1 * size;
    for (let c = 0; c < NC; c++) {
      if (act.includes(c) || tz < safe[c]) continue;
      const g = gap(c, z); if (g > 1e-5) safe[c] = tz + g / vMax; else if (g < -tolG && closing(c, z)) return { w: 'close', c };
    }
    if (z[5] * sWh < -1e-7) return { w: 'wheel', c: -1 };
    if (!act.length) return null;
    accel(z, act, act.length);
    if (!shock) { zKnown = true; kz[0] = a[0]; kz[1] = a[1]; kz[2] = a[2]; pz[0] = pAir; pz[1] = pPiv; pz[2] = pOil; pz[3] = pWire; pz[4] = pwE; pz[5] = pwX; pz[6] = pwJ; pz[7] = pwG; pz[8] = pwL; pz[9] = pwT; }
    for (const c of act) {
      if (FN[c] < 0) return { w: 'pull', c };
      const g = gap(c, z);
      if (bestCode !== feat[c]) { if (g > 50 * tolG) return { w: 'corner', c }; if (g < -50 * tolG) return { w: 'swap', c }; }
      if (c !== BL && c !== BR && dotv(JT, c, z) * sgn[c] < -1e-9) return { w: 'slip', c };
    }
    return null;
  }
  // The same quantity as a number, for the root search. Positive before the event.
  function measureEvent(e, z) {
    if (e.w === 'turn') return z[1] * sOm;
    if (e.w === 'wheel') return z[5] * sWh + 0.5e-7;
    trig(z);
    if (e.w === 'close') return gap(e.c, z);
    if (e.w === 'corner') return 25 * tolG - gap(e.c, z);
    if (e.w === 'swap') return 25 * tolG + gap(e.c, z);
    accel(z, act, act.length);
    if (e.w === 'pull') return FN[e.c];
    return dotv(JT, e.c, z) * sgn[e.c];
  }
  let z = new Float64Array(6); const zb = new Float64Array(6), zh = new Float64Array(6), wh = new Float64Array(10), ke = new Float64Array(6);
  const FINE = { close: 1e-13 * size, corner: 1e-13 * size, swap: 1e-13 * size, turn: 1e-9, wheel: 1e-8, pull: 1e-12, slip: 1e-10 };   // near enough past the event, in its own unit
  // Time in (0,h] where the event quantity reaches zero, a hair past it. z holds the full step on entry and the state at that time on return,
  // wk its losses. A cubic through both ends finds the place, two or three true steps confirm it.
  function locate(e, y, h) {
    if (shock) feel(t0);
    for (let i = 0; i < 6; i++) ke[i] = k4[i];
    const fine = FINE[e.w]; let lo = 0, hi = h, flo = measureEvent(e, y); if (shock) feel(t0 + h);
    let fhi = measureEvent(e, z), side = 0;
    const hop = flo <= 0 && e.w === 'close';                         // just left this contact and back within the step: halve until in the air
    zh.set(z); wh.set(wk);
    const take = m => { hi = m; zh.set(zb); wh.set(wk); }, done = () => { z.set(zh); wk.set(wh); return hi; };
    if (flo <= 0 && !hop) { const m = Math.min(h, 1e-12); rk(y, m, z); return m; }
    if (hop && flo < -tolG) {                                        // still a hair inside and on its way out: it meets again when it turns round
      const opening = w => { trig(w); gap(e.c, w); feature(e.c, bestCode, w); return dotv(JN, e.c, w); };
      if (opening(y) <= 0) { const m = Math.min(h, 1e-12); rk(y, m, z); return m; }
      for (let i = 0; i < 40 && hi - lo > 1e-12; i++) { const m = 0.5 * (lo + hi); rk(y, m, zb); if (opening(zb) > 0) lo = m; else take(m); }
      return done();
    }
    if (hop) flo = 0;
    let first = 0;
    if (!hop && !shock && e.w !== 'pull' && e.w !== 'slip' && fhi < 0) {   // the cheap search, on the cubic
      let a0 = 0, a1 = 1, f0 = flo, f1 = fhi, sd = 0;
      for (let i = 0; i < 30 && a1 - a0 > 1e-7 && f1 < -fine; i++) {
        let u = a1 - f1 * (a1 - a0) / (f1 - f0); if (!(u > a0 && u < a1) || i > 15) u = 0.5 * (a0 + a1);
        const u2 = u * u, u3 = u2 * u, c0 = 2 * u3 - 3 * u2 + 1, c1 = (u3 - 2 * u2 + u) * h, c2 = 3 * u2 - 2 * u3, c3 = (u3 - u2) * h;
        for (let n = 0; n < 6; n++) zb[n] = c0 * y[n] + c1 * kq[n] + c2 * z[n] + c3 * ke[n];
        const f = measureEvent(e, zb);
        if (f > 0) { a0 = u; f0 = f; if (sd === 1) f1 *= 0.5; sd = 1; } else { a1 = u; f1 = f; if (sd === -1) f0 *= 0.5; sd = -1; }
      }
      first = a1 * h;
    }
    const slope0 = first > 0 ? (fhi - flo) / h : 0;
    for (let i = 0; i < 60 && hi - lo > 1e-13; i++) {
      let m;
      if (first > 0) { m = Math.min(first, 0.5 * (lo + hi) + 0.5 * (hi - lo) * 0.999999); first = 0; }
      else if (slope0 && i === 1 && Math.abs(fhi) < 1e-3 * Math.abs(slope0 * h)) m = hi - Math.max(2e-13, 3 * Math.abs((fhi + fine) / slope0));   // a hair further back, to close the bracket
      else if (slope0 && i === 1 && Math.abs(flo) < 1e-3 * Math.abs(slope0 * h)) m = lo + Math.max(2e-13, 3 * Math.abs((flo + fine) / slope0));
      else m = hi - fhi * (hi - lo) / (fhi - flo);
      if (!(m > lo && m < hi) || i > 25 || (hop && lo === 0)) m = 0.5 * (lo + hi);
      rk(y, m, zb); const f = measureEvent(e, zb);
      if (f > 0) { lo = m; flo = f; if (side === 1) fhi *= 0.5; side = 1; } else { take(m); fhi = f; if (side === -1) flo *= 0.5; side = -1; if (f > -fine && e.w !== 'pull') break; }
    }
    return done();
  }

  // ---- impact: all closed contacts at once, restitution with the ones that are hit, sliding friction ------------------------
  const kinetic = y => 0.5 * (Ie * y[1] * y[1] + Il * y[3] * y[3] + Iw * y[5] * y[5]);
  const oldSgn = new Float64Array(NC), un = new Float64Array(NC), ut = new Float64Array(NC), imp = new Float64Array(NC), sEff = new Float64Array(NC);
  function impact(y, hits) {                                        // y: state at the blow, hits: contacts closed. Changes velocities. Returns lost energy
    const before = kinetic(y), n = hits.length;
    for (const c of hits) { feature(c, feat[c], y); un[c] = dotv(JN, c, y); ut[c] = dotv(JT, c, y); sEff[c] = Math.abs(ut[c]) < 1e-7 ? 0 : Math.sign(ut[c]); imp[c] = 0; }
    const keep0 = y[1], keep1 = y[3], keep2 = y[5]; oldSgn.set(sgn);
    for (let pass = 0; pass < 3; pass++) {
      for (const c of hits) sgn[c] = sEff[c];
      let found = false;
      for (let mask = (1 << n) - 1; mask > 0 && !found; mask--) {     // every choice of pushing contacts, the full set first
        const s = []; for (let i = 0; i < n; i++) if (mask >> i & 1) s.push(hits[i]);
        if (s.length > 3) continue;
        for (let i = 0; i < s.length; i++) { const u = un[s[i]]; rhs[i] = u < -O.v_plastic ? -(1 + eRest) * u : -u; }
        if (!solveN(s, s.length, rhs, sol)) continue;
        let ok = true; for (let i = 0; i < s.length; i++) if (sol[i] < -1e-18) ok = false;
        if (!ok) continue;
        y[1] = keep0; y[3] = keep1; y[5] = keep2;
        for (let i = 0; i < s.length; i++) { const c = s[i], o = 3 * c, f = muC[c] * sgn[c]; y[1] += sol[i] * (JN[o] - f * JT[o]) / Ie; y[3] += sol[i] * (JN[o + 1] - f * JT[o + 1]) / Il; y[5] += sol[i] * (JN[o + 2] - f * JT[o + 2]) / Iw; }
        for (const c of hits) if (!s.includes(c)) { const u = dotv(JN, c, y), want = un[c] < -O.v_plastic ? -eRest * un[c] : 0; if (u < want - 1e-9) ok = false; }
        if (ok) { found = true; for (const c of hits) imp[c] = 0; for (let i = 0; i < s.length; i++) imp[s[i]] = sol[i]; }
      }
      if (!found) { y[1] = keep0; y[3] = keep1; y[5] = keep2; break; }
      // friction may stop a slide during the blow, never reverse it
      let again = false;
      for (const c of hits) if (imp[c] > 0 && sEff[c]) { const u = dotv(JT, c, y); if (u * ut[c] < -1e-12) { sEff[c] *= Math.max(0, ut[c] / (ut[c] - u)); again = true; } }
      if (!again) break;
    }
    sgn.set(oldSgn);
    return before - kinetic(y);
  }

  // Which of the touching contacts carry load from here on, and which way they slide.
  function settle(y, cand) {
    kFor = null;
    if (Math.abs(y[5]) > 1e-6) { sWh = y[5] > 0 ? 1 : -1; settleWith(y, cand); return; }
    for (const s of [-1, 1]) {                                      // the wheel stands still: which way will it start?
      sWh = s; const keep = [y[3], y[5]]; settleWith(y, cand); if (frozen) return;
      accel(y, act, act.length); if (a[2] * s >= 0) return;
      y[3] = keep[0]; y[5] = keep[1];
    }
    sWh = -1; settleWith(y, cand);
    if (Math.abs(y[3]) < 1e-3) { frozen = true; act = cand; y[3] = 0; y[5] = 0; }   // the train's own friction holds it
  }
  function settleWith(y, cand) {
    kFor = null; trig(y); act = []; frozen = false;
    cand = cand.filter(c => {                                       // a parting slower than a fifth of the smallest bounce is no parting: the lighter body is brought to rest on the other
      feature(c, feat[c], y); const u = dotv(JN, c, y); if (u < 1e-7 * size) return true; if (u > 0.2 * O.v_plastic) return false;
      const i = c <= SX ? 2 : 1, e0 = kinetic(y); y[2 * i + 1] -= u / JN[3 * c + i]; loss.impact += e0 - kinetic(y); return true;
    });
    for (const c of cand) { const u = dotv(JT, c, y); sgn[c] = Math.abs(u) > 1e-8 ? Math.sign(u) : 0; }
    const free = cand.filter(c => sgn[c] === 0 && c !== BL && c !== BR), n = cand.length;
    const tries = 1 << free.length;
    let best = null;
    for (let tr = 0; tr < tries && !best; tr++) {
      free.forEach((c, i) => { sgn[c] = tr >> i & 1 ? -1 : 1; });
      for (let mask = (1 << n) - 1; mask >= 0; mask--) {
        const s = []; for (let i = 0; i < n; i++) if (mask >> i & 1) s.push(cand[i]);
        if (s.length > 3) continue;
        accel(y, s, s.length);
        if (s.some(c => FN[c] < 0)) continue;
        let ok = true;
        for (const c of cand) {
          const o = 3 * c, dd = GA[c] + JN[o] * a[0] + JN[o + 1] * a[1] + JN[o + 2] * a[2];
          if (!s.includes(c) && dd < -1e-6) ok = false;
          if (s.includes(c) && free.includes(c) && (JT[o] * a[0] + JT[o + 1] * a[1] + JT[o + 2] * a[2]) * sgn[c] < -1e-9) ok = false;
        }
        if (ok) { best = s; break; }
      }
    }
    if (!best) {                                                    // friction holds: nothing slides either way
      act = cand; frozen = Math.abs(y[3]) < 1e-3 && Math.abs(y[5]) < 1e-2;
      if (frozen) { y[3] = 0; y[5] = 0; } else act = cand.filter(c => c <= SX || c >= BL).slice(0, 2);
      return;
    }
    act = best;
    const stone = act.includes(SE) || act.includes(SX), atBank = act.includes(BL) || act.includes(BR);
    frozen = stone && atBank && !shock;
    if (frozen) { y[3] = 0; y[5] = 0; }
  }

  // ---- bookkeeping: beats, amplitude, rate --------------------------------------------------------------------------------
  const log = { strikes: [], extremes: [], unlock: null, letoff: null, lift: [], drops: [], given: 0 };
  let lastDrop = null, dropsThisSwing = 0, struck = false;             // struck: the jewel has met the fork in this swing
  const stoneName = c => c === SE ? 'entry' : c === SX ? 'exit' : null;
  function describe(c, code) {
    if (c <= SX) return ['locking_face', 'impulse_face', 'letoff_face', 'tooth_plane', 'tooth_front', 'tooth_back'][code >> 2];
    if (c <= JL) { if (code < 100) return ['notch', 'horn', 'horn_tip', 'horn_back', 'horn_back'][code >> 2]; return ['notch', 'mouth', 'horn_tip', 'horn_back', 'horn_back', 'notch'][code % 100] ?? 'horn'; }
    return NAME[c];
  }
  function whichPhase() {
    const c = act.includes(SE) ? SE : act.includes(SX) ? SX : -1;
    if (c >= 0) { const x = feat[c] >> 2; if (x === 0 || x === 4) return frozen || act.includes(BL) || act.includes(BR) ? 'locked' : (log.unlock ? 'unlocking' : 'locked'); return 'impulse'; }
    return falling ? 'drop' : 'free';
  }
  let falling = false, watchUnlocked = false;

  // ---- the inner step: from node (t0, q) to the next node -------------------------------------------------------------------
  const node = { h: 0, e: null, wk: new Float64Array(10) };
  let crowd = 0, still = false;
  const NO_LOCK = 'The tooth misses the locking face and lands on the slope beside it. There it pushes the lever back off its banking, the guard pin or the horn is pressed against the balance, and that brakes it to a standstill.';
  let mislocks = 0, moved = 0;                                     // teeth that landed beside the locking face; when the balance last moved
  // Jewel, lever and tooth leaning on each other with nothing left to move them: friction holds the lot.
  function comeToRest(sure = false) {
    trig(q); balanceTorque(q[0], q[1]);
    if (!sure && (kinetic(q) > 3e-11 || Math.abs(q[0] - thRest) > 40 * DEG)) return false;
    kFor = null; still = true; q[1] = q[3] = q[5] = 0; closeBeat(); log.extremes.push({ t: t0, th: q[0] }, { t: t0, th: q[0] });
    if (!broken && mislocks) broken = { kind: 'no_lock', why: NO_LOCK };
    if (!broken && !act.includes(JR) && !act.includes(JL)) broken = { kind: 'stopped', why: 'The balance has come to rest. Nothing moves.' };
    if (!broken) broken = { kind: 'stopped', why: 'The balance ran out of swing with the jewel leaning on the lever. The tooth is still held, nothing moves. Wind it, or give it a twist.' };
    return true;
  }
  function advance() {
    const y = q; let h = frozen ? O.h_free : O.h_contact, e = null;
    if (shock) { safe.fill(0); h = Math.min(O.h_contact, (shock.till - shock.from) / 40, shock.till - t0); }
    else if (frozen && !broken) {                                        // do not jump over the notch: shorten when the jewel is near
      const c = Math.cos(y[0]); if (c > 0.35) h = Math.min(h, O.h_free * 0.5);
    }
    else if (act.length > 1 && Math.abs(y[3]) < 1e-6 && Math.abs(y[5]) < 1e-6) h = Math.max(h, Math.min(O.h_free, 2 / KV));   // lever and wheel rest on each other, only the roller slides under the pin
    rk(y, h, z);
    if (still) { node.h = 0.01; node.e = null; node.wk.fill(0); z.set(y); return; }   // stopped: nothing moves until somebody touches the watch
    crowd = node.h < 1e-8 ? crowd + 1 : 0;                           // many events inside a nanosecond: numbers chasing their own rounding
    if (crowd > 400) { crowd = 0; if (!comeToRest()) info.nudges++; }                   // step over them once and count it
    else for (let i = 0; i < 6; i++) { const f = trouble(z, t0 + h); if (!f) break; const hh = locate(f, y, h); e = f; const same = hh >= h; h = hh; if (same) break; }
    node.h = h; node.e = e; node.wk.set(wk);
  }
  function account(w, dpsi) {
    loss.air += w[0]; loss.pivot += w[1]; loss.entry += w[2]; loss.exit += w[3]; loss.jewel += w[4]; loss.guard += w[5];
    loss.pivot_oil += w[6]; loss.wire += w[7]; loss.lever_pivot += w[8]; loss.train += w[9]; loss.given -= T0 * dpsi; wind += dpsi / TAU * trainRatio;
  }
  function commit() {                                               // accept the step found by advance(), handle its event
    const h = node.h, e = node.e, y = z, w = node.wk;
    t0 += h; if (shock) feel(t0); account(w, y[4] - q[4]);
    z = q; q = y; kFor = null;
    if (!e && zKnown) { k1[0] = q[1]; k1[1] = kz[0]; k1[2] = q[3]; k1[3] = kz[1]; k1[4] = q[5]; k1[5] = kz[2]; pAir = pz[0]; pPiv = pz[1]; pOil = pz[2]; pWire = pz[3]; pwE = pz[4]; pwX = pz[5]; pwJ = pz[6]; pwG = pz[7]; pwL = pz[8]; pwT = pz[9]; keepSlope(q); }
    if (e) { handle(e); safe.fill(0); }
    if (shock && frozen) settle(q, touching(q, -1));                 // the push changes from step to step, so ask again whether friction still holds
    if (Math.abs(q[1]) > 0.01) moved = t0; else if (t0 - moved > 0.05 && !shock && comeToRest(true)) return;
    if (shock && t0 >= shock.till - 1e-12) { shock = null; spin = 0; safe.fill(0); refresh(); trig(q); settle(q, touching(q, -1)); }
    if (q[4] < -pitch) { q[4] += pitch; dropped++; tooth[0]--; tooth[1]--; refreshTorque(); kFor = null; }   // same tooth, new count
  }
  function refreshTorque() {                                        // T0: torque at the escape wheel if the train took nothing
    T0 = barrelTorque(wind) * 1e-3 * trainRatio;
    etaNow = set.trainRipple && O.train_efficiency === undefined ? train.at(dropped / N) : etaTrain;   // the teeth rolling through, one value a tooth
    if (wind <= 0 && !broken) broken = { kind: 'run_down', why: 'The mainspring is spent. The balance swings on what it has left and stops.' };
  }
  // The train's friction always opposes: the wheel gets less than T0 going forward and pushes back harder than T0 when the lever makes it recoil.
  const pushOn = () => -T0 * (sWh < 0 ? etaNow : etaTrain / (etaNow * etaBack));

  function touching(y, extra) {                                     // contacts closed at y, with their features brought up to date
    const out = [];
    for (let c = 0; c < NC; c++) {
      const g = gap(c, y);
      if (act.includes(c)) { out.push(c); continue; }
      if (c === extra || g < 5e-11 * size) { feat[c] = bestCode; out.push(c); }
    }
    return out;
  }
  function handle(e) {
    const y = q; trig(y);
    if (e.w === 'turn') {                                           // end of a swing
      sOm = -sOm; if (coming) { takeSpring(); }
      closeBeat(); log.extremes.push({ t: t0, th: y[0] }); if (log.extremes.length > 40) log.extremes.shift();
      dropsThisSwing = 0; struck = false; watchStopped(); if (O.escapement && act.some(c => c === JR || c === JL) && comeToRest()) return;
      if (!frozen) settle(y, touching(y, -1));
      return;
    }
    if (e.w === 'wheel') { settle(y, touching(y, -1)); return; }       // the wheel stops recoiling, or starts to
    if (e.w === 'corner') {                                         // the touching point has run off an edge
      const c = e.c, was = feat[c] >> 2; gap(c, y); const now = bestCode >> 2;
      feature(c, feat[c], y); const pt = [cpx / mm, cpy / mm];
      act = act.filter(x => x !== c);
      if (c <= SX) {
        if (was === 0) { watchUnlocked = true; emit('unlock', { stone: stoneName(c), point: pt, speed: Math.abs(dotv(JT, c, y)), energy_J: 0 }); }
        else if (now === 2 || now === 5) { falling = true; lastDrop = t0; dropsThisSwing++; log.letoff = { t: t0, th: y[0], ph: y[2] }; closeLift(); emit('drop', { stone: stoneName(c), point: pt, speed: Math.abs(y[5]) * T.toe[1], energy_J: 0 }); }
      }
      settle(y, touching(y, -1)); return;
    }
    if (e.w === 'swap') { gap(e.c, y); feat[e.c] = bestCode; const hits = touching(y, -1); loss.impact += impact(y, hits); settle(y, hits); return; }
    if (e.w === 'pull') { const c = e.c; const keep = act.filter(x => x !== c); act = keep; settle(y, touching(y, -1)); return; }
    if (e.w === 'slip') { settle(y, touching(y, -1)); return; }
    // a gap has closed
    const c = e.c, hits = touching(y, c); frozen = false;
    feature(c, feat[c], y); const v_n = -dotv(JN, c, y), pt = [cpx / mm, cpy / mm], part = describe(c, feat[c]);
    const E = impact(y, hits); loss.impact += E;
    if (c <= SX) {
      const onLock = (feat[c] >> 2) === 0 || (feat[c] >> 2) === 4;
      if (falling && onLock) { falling = false; emit('lock', { stone: stoneName(c), part, point: pt, speed: v_n, energy_J: E }); }
      else if (watchUnlocked && !onLock) { watchUnlocked = false; falling = false; emit('impulse_starts', { stone: stoneName(c), part, point: pt, speed: v_n, energy_J: E }); }
      else { if (falling) { falling = false; mislocks++; } emit('tooth_strikes', { stone: stoneName(c), part, point: pt, speed: v_n, energy_J: E }); }
    } else if (c <= JL) {
      const stone = q[2] > 0 ? 'entry' : 'exit', away = Math.abs(y[0]) > 150 * DEG;
      if (!away && Math.abs(y[0]) > 12 * DEG && y[0] * y[2] > 0) {      // the lever leans to the side the jewel is coming from
        emit('overbank', { stone, part, point: pt, speed: v_n, energy_J: E });
        if (!broken) broken = { kind: 'overbanked', why: 'The lever went over to the wrong side while the balance was away, and nothing stopped it. The jewel comes back to the outside of the fork instead of the notch. The balance is shut out. Only a watchmaker can put the lever back.' };
      }
      else if (away || part === 'horn_back') { emit('rebank', { stone, part, point: pt, speed: v_n, energy_J: E }); rebanks++; lastRebank = t0; }
      else if (!struck) { struck = true; log.unlock = { t: t0, th: y[0] }; log.strikes.push({ t: t0, dir: Math.sign(y[1]) }); if (log.strikes.length > 4000) log.strikes.shift(); emit('jewel_strikes_notch', { stone, part, point: pt, speed: v_n, energy_J: E }); }
      else if (c === (sOm > 0 ? JL : JR)) emit('jewel_impulse', { stone, part, point: pt, speed: v_n, energy_J: E });
      else emit('jewel_touch', { stone, part, point: pt, speed: v_n, energy_J: E });
    } else if (c === GP) emit('guard_pin', { stone: null, point: pt, speed: v_n, energy_J: E });
    else emit('bank', { stone: c === BL ? 'entry' : 'exit', point: pt, speed: v_n, energy_J: E });
    settle(y, hits);
  }
  let rebanks = 0, lastRebank = 0;
  function takeSpring() { spring = coming; coming = null; if (broken?.kind === 'coils_touch') broken = null; refresh(); }
  function closeLift() { if (log.unlock && t0 - log.unlock.t < 0.125 / set.freq) { log.lift.push(Math.abs(log.letoff.th - log.unlock.th) / DEG); if (log.lift.length > 40) log.lift.shift(); } log.unlock = null; }
  function watchStopped() {
    if (t0 - lastRebank > 3 / set.freq) { rebanks = 0; if (broken?.kind === 'rebanking') broken = null; }   // a gallop ends when the swing comes down
    const n = log.extremes.length; if (n < 3 || broken) return;
    if (spring.touch && Math.abs(log.extremes[n - 1].th - thRest) > Math.abs(spring.touch.theta)) broken = { kind: 'coils_touch', why: spring.touch.why, coil: spring.touch.turn, from_deg: Math.abs(spring.touch.theta) / DEG };
    if (dropsThisSwing > 1) broken = { kind: 'runs', why: 'More than one tooth went by in one swing: the stones do not hold the wheel.' };
    const A = Math.abs(log.extremes[n - 1].th - log.extremes[n - 2].th) / 2;
    if (rebanks > 2) broken = { kind: 'rebanking', why: 'The balance swings so far that the impulse jewel strikes the back of the fork. The watch gallops and gains wildly.' };
    if (A < 25 * DEG && lastDrop !== null && t0 - lastDrop > 2 / set.freq) broken = { kind: 'stopped', why: 'The balance no longer reaches the notch hard enough to unlock the wheel. The watch has stopped.' };
  }

  // ---- outside ------------------------------------------------------------------------------------------------------------
  let now = 0;
  const state = { t: 0 };
  const events = [];
  function fill() {                                                 // state at `now`, inside the current inner step
    const y = zb2, d = now - t0; keepWk.set(wk);
    if (d > 0) rk(q, d, y); else { y.set(q); wk.fill(0); }
    shown.air = loss.air + wk[0]; shown.pivot = loss.pivot + wk[1]; shown.entry = loss.entry + wk[2]; shown.exit = loss.exit + wk[3]; shown.jewel = loss.jewel + wk[4]; shown.guard = loss.guard + wk[5];
    shown.pivot_oil = loss.pivot_oil + wk[6]; shown.wire = loss.wire + wk[7]; shown.lever_pivot = loss.lever_pivot + wk[8]; shown.train = loss.train + wk[9];
    shown.impact = loss.impact; shown.given = loss.given - T0 * (y[4] - q[4]); wk.set(keepWk);
    trig(y);
    state.t = now; state.theta = y[0]; state.omega = y[1]; state.phi = y[2]; state.phiDot = y[3]; state.psi = y[4] - dropped * pitch; state.psiDot = y[5];
    const e = state.psi, f = -e * ratios[0], th = -f * ratios[1], ce = -th * ratios[2], ba = -ce * ratios[3];
    state.train = { escape: e, fourth: f, third: th, centre: ce, barrel: ba };
    state.wind_turns = wind + (y[4] - q[4]) / TAU * trainRatio;
    let ci = null, ji = null;
    for (const c of act) {
      if (c > JL && c !== GP) continue;
      if (frozen) { feature(c, feat[c], y); const o = 3 * c; FN[c] = c <= SX ? Math.abs(T0 * etaNow / JN[o + 2]) : 0; } else { accel(y, act, act.length); feature(c, feat[c], y); }
      const r = { stone: stoneName(c), part: describe(c, feat[c]), point: [cpx / mm, cpy / mm], normal: [cnx, cny], normalForce_mN: FN[c] * 1e3, slide_mm_s: dotv(JT, c, y) * 1e3, friction_mN: muC[c] * FN[c] * 1e3 };
      if (c <= SX) ci = r; else if (c <= JL) ji = { ...r, side: c === JR ? 'right' : 'left' }; else state.guard = r;
    }
    if (!act.includes(GP)) state.guard = null;
    state.contact = ci ?? { stone: null, part: null, point: null, normal: null, normalForce_mN: 0, slide_mm_s: 0, friction_mN: 0 };
    state.contact.phase = whichPhase();
    state.jewelContact = ji ?? { side: null, part: null, point: null, normal: null, normalForce_mN: 0, slide_mm_s: 0, friction_mN: 0 };
    state.banked = act.includes(BL) ? 'left' : act.includes(BR) ? 'right' : null;
    state.amplitude_deg = amplitude(); state.broken = broken;
  }
  const zb2 = new Float64Array(6), keepWk = new Float64Array(10);
  const amplitude = () => { const n = log.extremes.length; return n > 1 ? Math.abs(log.extremes[n - 1].th - log.extremes[n - 2].th) / 2 / DEG : Math.abs(q[0]) / DEG; };
  let ready = false;

  // A stone was moved or ground while the watch stands: if it now cuts into the tooth, turn the wheel back until they just touch.
  function reseat() {
    trig(q); const y = Float64Array.from(q);
    for (const c of [SE, SX]) if (gap(c, q) < 0) { let lo = q[4], hi = lo + 0.1; for (let i = 0; i < 60; i++) { y[4] = 0.5 * (lo + hi); trig(y); if (gap(c, y) < 0) lo = y[4]; else hi = y[4]; } q[4] = hi; q[5] = 0; }
    trig(q); if (O.escapement) settle(q, touching(q, -1));
  }
  // End the inner step here and now, so that a change starts at this instant.
  function cut() {
    if (ready && now > t0) { const y = new Float64Array(6), d = now - t0; rk(q, d, y); account(wk, y[4] - q[4]); q = y; t0 = now; kFor = null; }
    ready = false; safe.fill(0); wake();
  }
  function wake() { moved = lastDrop = t0; if (broken?.kind === 'stopped') broken = null; if (still) { still = false; crowd = 0; frozen = false; trig(q); settle(q, touching(q, -1)); } }
  const info = { mainspringScale: mainScale, fullTurns, hoursPerTurn: hPerTurn, trainRatio, contacts: NAME, nudges: 0 };
  const sim = {
    state, events, settings: set, loss: shown,
    step(dt) {
      const target = now + dt;
      for (;;) { if (!ready) { advance(); ready = true; } if (t0 + node.h > target) break; commit(); ready = false; }
      now = target; while (queue.length && queue[0].t <= now) events.push(queue.shift());
      if (events.length > 5000) events.splice(0, events.length - 5000);
      fill(); return state;
    },
    set(s = {}) {
      if (Object.keys(s).every(k => k === 'oilYears' ? Object.values(set.oil).every(o => o === s.oilYears) : k !== 'windTurns' && k in set && JSON.stringify(set[k]) === JSON.stringify(typeof s[k] === 'object' && !Array.isArray(s[k]) && s[k] !== null ? { ...set[k], ...s[k] } : s[k]))) return sim;   // nothing new
      cut();
      if (s.oilYears !== undefined) set.oil = { balance: s.oilYears, pallet: s.oilYears, train: s.oilYears };
      for (const k of Object.keys(s)) {
        if (k === 'oilYears') continue;
        if (k === 'windTurns') { wind = set.windTurns = Math.max(0, Math.min(fullTurns, s.windTurns)); if (broken?.kind === 'run_down') broken = null; continue; }
        if (!(k in set) && k !== 'rateTrim') throw new Error(`engine.set: no such setting '${k}'. There are: ${Object.keys(set).join(', ')}`);
        set[k] = (typeof s[k] === 'object' && !Array.isArray(s[k]) && s[k] !== null) ? { ...set[k], ...s[k] } : s[k];
      }
      if (['springBend_mm', 'indexDeg', 'pinGap_mm', 'pinningShift_deg', 'pinLean_mm', 'temperature', 'gravity', 'freq'].some(k => k in s)) askSpring();
      refresh(); if ('stoneShift' in s || 'drawShift' in s) { mislocks = 0; if (broken?.kind === 'no_lock') broken = null; reseat(); }
      return sim;
    },
    // a twist of the wrist: adds speed to the balance (rad/s), as when a stopped watch is given a turn. 10 is gentle
    twist(speed) { cut(); kFor = null; q[1] += speed; if (Math.abs(q[1]) > 1e-9) sOm = Math.sign(q[1]); safe.fill(0); if (!frozen) settle(q, touching(q, -1)); fill(); return sim; },
    // A blow on the case: g at the peak, ms long, the way the case is pushed (movement frame), and for a turning blow the peak of the case's
    // own angular acceleration, rad/s2, anticlockwise positive. Dropped on wood from a table: about 1000 g. A golf stroke: some hundred g.
    shock({ g = 100, ms = 1, direction = [1, 0, 0], spin: turn = 0 } = {}) {
      cut();
      if (!(ms > 0 && Math.abs(g) * ms <= HARDEST.g_ms && Math.abs(turn) * ms <= HARDEST.spin_ms)) { emit('blow_refused', { stone: null, why: HARDEST.why, g, ms, direction: [...direction], spin: turn, energy_J: 0 }); return sim; }   // the watch runs on untouched
      const l = Math.hypot(...direction) || 1, k = g * G0 / l;
      if (still) wake();
      shock = { from: t0, till: t0 + ms * 1e-3, x: direction[0] * k, y: direction[1] * k, z: direction[2] * k, spin: turn }; feel(t0); trig(q); settle(q, touching(q, -1));
      emit('shock', { stone: null, g, ms, direction: [...direction], spin: turn, energy_J: 0 }); return sim;
    },
    // potential plus kinetic energy of the three bodies, J (gravity on the wire is in the spring's part)
    energy() {
      const S = spring, x = (state.theta - thRest - S.lo) / S.h, i = Math.min(S.n - 1, Math.max(0, x | 0)), d = (x - i) * S.h, u = x - i, y = [state.theta, state.omega, 0, state.phiDot, 0, state.psiDot];
      const b = jewelDir + state.theta + set.poise.angle; balanceTorque(y[0], y[1]);
      const c0 = S.tq[i], c1 = S.k[i] * S.h, c2 = 3 * (S.tq[i + 1] - c0) - 2 * c1 - S.k[i + 1] * S.h, c3 = -2 * (S.tq[i + 1] - c0) + c1 + S.k[i + 1] * S.h;
      return S.V[i] - S.h * u * (c0 + u * (c1 / 2 + u * (c2 / 3 + u * c3 / 4))) + kinetic(y) - ((mlx * Math.cos(state.phi) - mly * Math.sin(state.phi)) * gX + (mlx * Math.sin(state.phi) + mly * Math.cos(state.phi)) * gY) - poise * (Math.cos(b) * gx + Math.sin(b) * gy);
    },
    // start again: amplitude in degrees, balance released from the end of a swing
    reset(amp = O.amplitude ?? 270) {
      if (coming) takeSpring();
      kFor = null; q = new Float64Array(6); q[0] = amp * DEG; sOm = -1; q[2] = -bank; t0 = now = 0; dropped = 0; broken = null; still = false; crowd = 0; rebanks = mislocks = moved = lastRebank = 0; if (shock) { shock = null; spin = 0; refresh(); }
      Object.keys(loss).forEach(k => { loss[k] = 0; }); log.strikes.length = log.extremes.length = log.lift.length = 0; log.unlock = null; lastDrop = 0; beats.length = 0; knocks = []; queue.length = events.length = 0;
      falling = watchUnlocked = struck = false; act = []; sWh = -1; safe.fill(0);
      // lay a tooth on the exit stone with the lever on its banking
      q[4] = X.stones.exit.psi_rest_bank; while (q[4] > 0) q[4] -= pitch; while (q[4] <= -pitch) q[4] += pitch;
      trig(q); let lo = q[4] + 0.02, hi = q[4] - 0.01; const y = Float64Array.from(q);
      for (let i = 0; i < 60; i++) { y[4] = 0.5 * (lo + hi); trig(y); if (stoneGap(SX, y) > 0) lo = y[4]; else hi = y[4]; }
      q[4] = lo; trig(q); stoneGap(SX, q); feat[SX] = bestCode; feat[BR] = 0; act = O.escapement ? [SX, BR] : []; frozen = true; if (O.escapement) settle(q, touching(q, -1)); ready = false; fill(); return sim;
    },
    // knocks of the last whole beats, newest last: [{stone, knocks: [{kind, t_ms from the first, energy_nJ}]}]
    noises() { return beats.slice(-2).map(b => ({ stone: b.knocks[0].stone, knocks: b.knocks.map(k => ({ kind: k.kind, t_ms: (k.t - b.first) * 1e3, energy_nJ: k.energy_J * 1e9 })) })); },
    // The true figures, and under `machine` what a timing machine would print for the same watch. ETA's limits and every bench reading are machine figures.
    readout({ lift } = {}) {
      const st = log.strikes, n = st.length; let rate = NaN, be = NaN;
      if (n > 4) { const m = (n - 1) - ((n - 1) % 2), T2 = (st[n - 1].t - st[n - 1 - m].t) / (m / 2); rate = DAY * (1 / (T2 * set.freq) - 1); let s = 0, k = 0; for (let i = n - 1; i >= 2 && k < 20; i -= 1, k++) s += Math.abs((st[i].t - st[i - 1].t) - (st[i - 1].t - st[i - 2].t)) / 2; be = s / k * 1e3; }
      const E = 0.5 * k0 * (amplitude() * DEG) ** 2;
      return { rate_s_per_day: rate, amplitude_deg: amplitude(), beat_error_ms: be, lift_angle_deg: log.lift.length ? log.lift.reduce((p, c) => p + c, 0) / log.lift.length : NaN,
        balance_energy_J: E, energy_per_beat_J: T0 * etaTrain * pitch / 2, escape_torque_Nm: T0 * etaTrain, escape_torque_now_Nm: T0 * etaNow, train_efficiency: etaTrain, barrel_torque_Nmm: barrelTorque(wind), machine: machine(lift) };
    },
    // Go straight to the amplitude where a beat gives back what it costs, instead of waiting two minutes for it.
    // Secant search on the change of amplitude per swing. Leaves the watch running there and returns readout().
    settle({ seconds = 4, tol = 0.02, start = amplitude() || 270 } = {}) {
      const w = wind, ripple = set.trainRipple; set.trainRipple = false; refreshTorque(); const drift = A => { wind = w; sim.reset(A); sim.step(2.6 / set.freq); const x = log.extremes, n = x.length, am = i => Math.abs(x[i].th - x[i - 1].th) / 2 / DEG; return broken ? NaN : (am(n - 1) - am(n - 3)) / 2; };
      let A0 = Math.min(300, Math.max(120, start)), f0 = drift(A0), A1 = A0 + (f0 > 0 ? 12 : -12), tries = 0;
      while (Number.isNaN(f0) && tries++ < 8) { A0 *= 0.9; f0 = drift(A0); A1 = A0 + 8; }
      for (let i = 0; i < 14; i++) {
        const f1 = drift(A1); if (Number.isNaN(f1)) { A1 = 0.5 * (A0 + A1); if (Math.abs(A1 - A0) < 0.2) break; continue; }
        const slope = (f1 - f0) / (A1 - A0); let A2 = slope < 0 ? A1 - f1 / slope : A1 + (f1 > 0 ? 25 : -25);
        A2 = Math.max(60, Math.min(A1 + 40, Math.max(A1 - 40, A2))); A0 = A1; f0 = f1; A1 = A2; if (Math.abs(A1 - A0) < tol) break;
      }
      wind = w; sim.reset(A1); sim.step(1); sim.clearLog(); sim.step(seconds); const out = sim.readout(); set.trainRipple = ripple; refreshTorque(); return out;
    },
    clearLog() { log.strikes.length = 0; beats.length = 0; log.lift.length = 0; const part = Object.keys(loss).map(k => shown[k] - loss[k]); Object.keys(loss).forEach((k, i) => { loss[k] = -part[i]; shown[k] = 0; }); return sim; },
    get spring() { return spring; }, springSpec, get train() { return train; },
    info,
  };
  refresh(); sim.reset(); if (options.set) { sim.set(options.set); sim.reset(); }
  return sim;
}
