// What stops the balance: its two pivots and the air. By position, temperature and age of the oil. Plain ES module, no dependencies.
//
//   import { pivotFriction, airDrag, makePositions, POSITIONS } from './positions.js';
//   const m = makePositions(params, { temperature: 20, oilYears: 0 });     // do this when a setting changes
//   m.pivot([gx, gy, gz], [Fx, Fy])  -> { torque_Nm, side_N, end_N, share_side, share_end, share_spring }   friction, always against the motion
//   m.fast  -> { side_m, end_Nm_per_N, viscous, air_linear, air_square, air_inertia_kgm2, roll_rad }   constants for a hot loop:
//        torque = -(end_Nm_per_N * |axial N| + side_m * |side N|) * sign(omega) - (viscous + air_linear + air_square*|omega|) * omega
//   airDrag(omega, params) and pivotFriction({ position | gravity, sideForce, oil }, params) do the same in one call.
//
// Gravity and side force are in the movement frame (CONTRIBUTING.md), SI units. sideForce is what the spring does to the staff.
//
// WHAT IS WHAT
// published: pivot 0.11 and hole 0.12 mm (1981 Unitas sheet); viscosity of Moebius 9010, 625 / 150 / 52 mm2/s at 0 / 20 / 40 C, 0.907 g/ml
//            (maker's data sheet, tinf_9010_en, https://www.moebius-lubricants.ch/sites/default/files/security_sheet/tinf_9010_en_1.pdf)
// computed:  the oil film (far thinner than the finish of the parts, so the pivots rub), the roll before the slide, the contact under a
//            domed pivot end, the drag of the oil in the clearance, the air on the rim and the arms
// age:       one law for the whole watch, oilAge in train.js: thickening from an oven test, the share of bearings gone dry assumed (analysis/wear)
// ASSUMED:   see ASSUMED below, each with what would settle it
import { oilAge } from './train.js';
const val = (x, d) => { const r = (x !== null && typeof x === 'object' && 'v' in x) ? x.v : x; return r === undefined || r === null ? d : r; };
const G = 9.80665;

export const POSITIONS = { // direction of gravity in the movement frame
  dial_up: [0, 0, G], dial_down: [0, 0, -G], crown_up: [-G, 0, 0], crown_down: [G, 0, 0], twelve_up: [0, G, 0], six_up: [0, -G, 0],
};

const ROW = { mu_oiled: 'friction_pivots_oiled' };   // rows of movement.yaml, group balance_losses, that have another name here; end_flat_radius and end_dome_radius have the same
export const ASSUMED = {   // mu_oiled, end_flat_radius and end_dome_radius: used only if the parameter set has no balance_losses
  mu_oiled: { v: 0.10, why: 'hardened steel on ruby, boundary film of 9010. Steel on corundum in oil was measured at 0.05 to 0.10 (Wear 2013, S0043164813000525), a different bearing; handbooks print 0.10 to 0.15. A pendulum decay test of this balance would settle it.' },
  mu_dry: { v: 0.30, why: 'steel on ruby when the oil has gone: the middle between 0.46 measured (EP 2687580 B1) and 0.15 in the CRC tables, the same number as for the stones in engine.js' },
  end_dome_radius: { v: 0.10, unit: 'mm', why: 'a burnished pivot end is a shallow dome, about one pivot diameter' },
  end_flat_radius: { v: 0.012, unit: 'mm', why: 'the flat that wear and burnishing leave on the dome. It rules the lying positions. A microscope on one used staff would settle it.' },
  olive_radius: { v: 0.25, unit: 'mm', why: 'curve of the olived hole along the staff' },
  roughness: { v: 0.03, unit: 'um', why: 'burnished pivot and polished hole together' },
  hole_length: { v: 0.12, unit: 'mm', why: 'length of oil round the pivot in the hole jewel' },
  rim_width: { v: 0.62, unit: 'mm', why: 'used only if the parameter set has no balance_rim_width' },
  rim_height: { v: 0.45, unit: 'mm', why: 'used only if the parameter set does not hold the measured balance_rim_height' },
  rim_gap: { v: 0.42, unit: 'mm', why: 'NOT a gap you can measure, and no longer what sets the drag: only how the solved drag of the rim changes with warmth, pressure, beat and size, as for a round bar in a tube this much wider' },
  arm_height: { v: 0.17, unit: 'mm', why: 'the face an arm shows to the air; used only if the parameter set has no balance_arm_thickness' },
  arms: { v: 3, why: 'photograph' },
};

// Walther (ASTM D341) through the maker's 0 and 40 C points, checked against his 20 C point in tests/hairspring_positions.mjs
export function oilViscosity(T = 20, years = 0, o = {}) { // Pa s
  const W = nu => Math.log10(Math.log10(nu + 0.7)), x0 = Math.log10(273.15), x1 = Math.log10(313.15), B = (W(625) - W(52)) / (x1 - x0), A = W(625) + B * x0;
  const nu = 10 ** (10 ** (A - B * Math.log10(T + 273.15))) - 0.7;
  return nu * 1e-6 * 907 * (1 - 7e-4 * (T - 20)) * (o.thickening_per_year === undefined ? oilAge(years).thicker : 1 + o.thickening_per_year * years);   // a rate given by the caller wins
}

// Drag of still air on a long round bar moving to and fro along itself inside a wider tube, per metre and per m/s. Exact for the swinging
// (Stokes) layer with a wall at distance `gap`, by a shooting solution of (r u')'/r = (i w/nu) u. Returns [in step with speed, extra mass per metre].
function barInAir(a, gap, w, mu, rho) {
  const n = 400, b = a + gap, h = (b - a) / n, k = w * rho / mu; // u'' = -u'/r + i k u, two real pairs, wall u = 0
  const run = (sr, si) => { let r = b, y = [0, 0, sr, si]; const f = (r2, q) => [q[2], q[3], -q[2] / r2 - k * q[1], -q[3] / r2 + k * q[0]];
    for (let i = 0; i < n; i++) { const H = -h, k1 = f(r, y), k2 = f(r + H / 2, y.map((v, j) => v + H / 2 * k1[j])), k3 = f(r + H / 2, y.map((v, j) => v + H / 2 * k2[j])), k4 = f(r + H, y.map((v, j) => v + H * k3[j])); y = y.map((v, j) => v + H / 6 * (k1[j] + 2 * k2[j] + 2 * k3[j] + k4[j])); r += H; } return y; };
  const y = run(1, 0), d = y[0] ** 2 + y[1] ** 2, gr = (y[2] * y[0] + y[3] * y[1]) / d, gi = (y[3] * y[0] - y[2] * y[1]) / d; // u'(a)/u(a)
  return [-2 * Math.PI * a * mu * gr, -2 * Math.PI * a * mu * gi / w];
}

// Drag per rad/s of rim and arms, the arms' growth with speed and the air carried along, by hand. The arm law is cut into two constants that lose the same at full and at half speed
function handAir({ Ro, w, h, arm, arms, gap, w0, amp, mu, rho }) {
  const Rm = (Ro - w / 2) * 1e-3, Ri = (Ro - w) * 1e-3, ha = arm * 1e-3, [f, m] = barInAir((w + h) / Math.PI * 1e-3, gap * 1e-3, w0, mu, rho), round = 2 * Math.PI * Rm ** 3;
  const push = o => { let t = 0; const n = 24; for (let i = 0; i < n; i++) { const x = Ri * (i + 0.5) / n, u = o * x, Re = Math.max(1e-6, rho * u * ha / mu); t += arms * 0.5 * rho * u * u * ha * (1 + 10 * Re ** (-2 / 3)) * x * Ri / n; } return t; };
  const o1 = amp * w0, o2 = o1 / 2, sq = (push(o1) / o1 - push(o2) / o2) / (o1 - o2);
  return { rim: f * round, carried: m * round, li: push(o1) / o1 - sq * o1, sq };
}
// The solved numbers, used if the parameter set has no group `air`, and what they were solved for
const SOLVED = { rim_drag: 2.34e-10, arm_drag: 1.82e-11, drag_square: 2.40e-13, carried: 0.0186 };   // N m s, N m s, N m s2, mg cm2
const AT_SOLVED = handAir({ Ro: 7, w: 0.534, h: 0.68, arm: 0.30, arms: 3, gap: ASSUMED.rim_gap.v, w0: 5 * Math.PI, amp: 1.5 * Math.PI, mu: 1.813e-5, rho: 1.204 });

export function makePositions(params = {}, opts = {}) {
  const B = params.balance ?? {}, L = params.balance_losses ?? {}, mm = 1e-3;
  const a = (k, u = 1) => (opts[k] ?? val(B[k], val(L[ROW[k] ?? k], ASSUMED[k].v))) * u;   // the caller, then movement.yaml, then the list above
  const T = opts.temperature ?? 20, years = opts.oilYears ?? 0, amp = (opts.amplitude ?? 270) * Math.PI / 180;
  const r = val(B.pivot_diameter, 0.11) / 2 * mm, c = Math.max(0.5e-6, val(B.jewel_hole_clearance, 0.01) / 2 * mm), R = r + c;
  const mass = val(B.mass, 199) * 1e-6, w0 = 2 * Math.PI * val(params.beat?.beats_per_hour, 18000) / 7200, om = amp * w0;
  const eta = oilViscosity(T, years, opts);

  // --- does the oil carry the pivot? Film under a pivot in an olive hole, rigid parts, oil of fixed viscosity (Brewe and Hamrock 1979)
  const load = mass * G / 2, Rx = r * R / c, Ry = a('olive_radius', mm), al = Ry / Rx, lb = 1 / (1 + 2 / (3 * al));
  const film = 128 * Rx * al * lb * lb * (0.131 * Math.atan(al / 2) + 1.683) ** 2 * (eta * om * r / 2 * Rx / load) ** 2;
  const lambda = film / a('roughness', 1e-6), rub = 1 / (1 + (lambda / 1.5) ** 2);   // share of the load on the high spots, assumed blend
  const dry = opts.oil_life_years === undefined ? oilAge(years).dry : 1 - Math.exp(-((years / opts.oil_life_years) ** 2)), mu = (a('mu_oiled') + (a('mu_dry') - a('mu_oiled')) * dry) * rub + 0.01 * (1 - rub);

  // --- hanging: the pivot first rolls up the side of its hole, then slides. Lever arm of the friction, m
  const side = r * mu / Math.sqrt(1 + mu * mu), roll = 2 * Math.atan(mu) * c / r;
  // --- lying: a dome with a small flat on a flat stone. Mean radius of the rubbing, larger of the flat and the pressed spot
  const Es = 1 / ((1 - 0.29 ** 2) / 206e9 + (1 - 0.27 ** 2) / 400e9), spot = N => Math.cbrt(3 * N * a('end_dome_radius', mm) / (4 * Es));
  const flat = a('end_flat_radius', mm), end = N => N > 0 ? mu * Math.max(2 / 3 * flat, 3 * Math.PI / 16 * spot(N)) : 0;   // m
  // --- oil sheared in the clearance of two holes
  const viscous = 2 * eta * 2 * Math.PI * r ** 3 * a('hole_length', mm) / c;

  // --- air. How much: solved round our balance between our own plate and cock (group `air` in movement.yaml, analysis/air). How it changes with warmth,
  // pressure, beat and size: two hand laws, a round bar of the rim's girth sliding inside a tube and arms pushed broadside (White), each set to the solved numbers
  const Tk = T + 273.15, muA = 1.716e-5 * (Tk / 273.15) ** 1.5 * 383.55 / (Tk + 110.4), rho = (opts.pressure ?? 101325) / (287.05 * Tk);
  const shape = { Ro: val(B.outer_diameter, 14) / 2, w: opts.rim_width ?? find(params, 'balance_rim_width') ?? ASSUMED.rim_width.v, h: opts.rim_height ?? find(params, 'balance_rim_height') ?? ASSUMED.rim_height.v,
    arm: opts.arm_height ?? find(params, 'balance_arm_thickness') ?? ASSUMED.arm_height.v, arms: a('arms'), gap: a('rim_gap'), w0, amp, mu: muA, rho };
  const now = handAir(shape), then = AT_SOLVED, S = { ...SOLVED, ...Object.fromEntries(Object.keys(SOLVED).map(k => [k, val(params.air?.[k], SOLVED[k])])) };
  const rim = S.rim_drag * now.rim / then.rim, li = S.arm_drag * now.li / then.li, sq = S.drag_square * now.sq / then.sq, air_inertia_kgm2 = S.carried * 1e-10 * now.carried / then.carried;

  const fast = { side_m: side, end_m: end, end_Nm_per_N: end(mass * G), viscous, air_linear: rim + li, air_square: sq, air_inertia_kgm2, roll_rad: roll };
  return {
    fast, info: { mu, film_nm: film * 1e9, lambda, viscosity_Pas: eta, roll_deg: roll * 180 / Math.PI, end_radius_um: end(mass * G) / mu * 1e6, rim_linear: rim, arms_linear: li, pivot_side_um: r * 1e6 },
    pivot(g = [0, 0, G], F = [0, 0]) {
      const fx = mass * g[0] + F[0], fy = mass * g[1] + F[1], N = Math.hypot(fx, fy), Nz = mass * Math.abs(g[2]), tEnd = end(Nz) * Nz, tSide = side * N, alone = side * mass * Math.hypot(g[0], g[1]), t = tEnd + tSide;
      return { torque_Nm: t, side_N: N, end_N: Nz, share_side: t ? tSide / t : 0, share_end: t ? tEnd / t : 0, share_spring: t ? (tSide - alone) / t : 0 };
    },
    air: o => -(rim + li + sq * Math.abs(o)) * o,
  };
}

// the drawn balance: one row in movement.yaml each, read by the CAD and here
function find(P, row) { for (const q of Object.values(P)) if (q && typeof q === 'object' && row in q) return val(q[row]); }
const kept = new Map();
const cached = (p, o) => { const k = JSON.stringify([p.balance, p.balance_losses, p.air, p.beat?.beats_per_hour, ['balance_rim_height', 'balance_rim_width', 'balance_arm_thickness'].map(k => find(p, k)), o]); if (!kept.has(k)) { if (kept.size > 50) kept.clear(); kept.set(k, makePositions(p, o)); } return kept.get(k); };
// One call each, for readers who do not run a hot loop. The torque of pivotFriction is a size: it always acts against the motion.
export function pivotFriction({ position, gravity, sideForce = [0, 0], oil = {} } = {}, params = {}) {
  return cached(params, { temperature: oil.temperature ?? 20, oilYears: oil.years ?? 0 }).pivot(gravity ?? POSITIONS[position ?? 'dial_up'], sideForce);
}
export const airDrag = (omega, params = {}, temperature = 20) => cached(params, { temperature }).air(omega);
