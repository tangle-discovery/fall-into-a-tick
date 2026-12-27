// The mainspring in its barrel, computed. Plain ES module, no dependencies.
//
// Model: a strip of length L, width b, thickness h. In the barrel it is a set of coils around the arbor. A coil at radius r has
// curvature 1/r. Coils cannot lie closer than one thickness, so r^2 grows along the strip at least as fast as h/pi per unit
// length. Between those limits the strip takes the shape of least bending energy for the number of turns wound in. That is
// the whole problem: a packed bundle on the arbor, a packed bundle on the wall, free coils between, and the two borders move
// ("develop") as the barrel turns. The torque on the barrel without friction is dU/d(angle).
//
// The strip's natural shape is not its shape in the barrel. It is made from a reverse curved ("S") strip and then, on the first full
// wind, the inner coils yield. Both are in kappa0(s): the free curvature is what elastic-plastic bending leaves behind.
//
// Tuned: the bending strength of the strip, to ETA's torque half a turn down. Predicted: the torque after 24 h, the turns, the hours, the
// energy. Assumed: the friction share, Young's modulus, that the strip keeps all the reverse curve it can.
//
// Units: mm, N, N mm outside; params are movement.yaml values.
const val = (x, d) => { const r = (x !== null && typeof x === 'object' && 'v' in x) ? x.v : x; return r === undefined || r === null ? d : r; };
export const MAINSPRING_DEFAULTS = {
  yield_MPa: 2550,        // ASSUMED, cobalt-nickel strip (Nivaflex type) cold rolled and aged, 0.2 % bending yield. A strip maker's sheet would settle it.
  reverse_radius: 0,      // mm, radius of the reverse curve given before winding, 0 = "as much as the strip can keep"
  friction: 0.05,         // ASSUMED, coil on coil and strip on barrel, Moebius 8200 grease or dry film
  bridle_slip: 0.0,       // turns lost to a slipping bridle (hand wound: the outer end is hooked)
};

export function makeMainspring(params = {}, opts = {}) {
  const M = params.mainspring ?? params, D = MAINSPRING_DEFAULTS, get = (k, d) => opts[k] ?? val(M[k], d ?? D[k]);
  const L = get('length', 440), h = get('thickness', 0.175), b = get('width', 1.5), R = get('barrel_bore', 14.5) / 2, ra = get('arbor_core_diameter', 4.2) / 2;
  const E = get('young', 210) * 1e3, I = b * h ** 3 / 12, EI = E * I, sy = get('yield_MPa'), mu = get('friction');
  const n = opts.elements ?? 220, ds = L / n, step = h * ds / Math.PI;       // r^2 must grow by at least this per element
  const Lh = L * h / Math.PI, out2 = (R - h / 2) ** 2, in2 = (ra + h / 2) ** 2;
  if (in2 + Lh >= out2) throw new Error('mainspring: the strip does not fit in the barrel');
  // wound solid on the arbor and lying on the wall
  const rw = i => Math.sqrt(in2 + (i + 0.5) * step), ru = i => Math.sqrt(out2 - (n - i - 0.5) * step);
  // natural curvature: straight-line elastic, flat-topped plastic bending. Reverse coil first, then the first full wind.
  const ky = 2 * sy / (E * h);                                              // curvature at first yield
  const moment = k => { const q = Math.abs(k) / ky, my = EI * ky; return Math.sign(k) * (q <= 1 ? my * q : my * (1.5 - 0.5 / (q * q))); };
  // The most a strip can hold against winding is its plastic moment, whatever reverse curve it was given before.
  const k0 = new Float64Array(n), rev = get('reverse_radius');
  for (let i = 0; i < n; i++) {
    const kw = 1 / rw(i), kr = rev > 0 ? -1 / rev : -Infinity;              // tightest state this piece ever sees
    const kFree = rev > 0 ? kr : -Infinity;
    const Mw = Math.min(moment(1e9), isFinite(kFree) ? moment(kw - kFree) : moment(1e9));
    k0[i] = kw - Mw / EI;
  }
  // equilibrium at a given torque: every free coil has 1/r = kappa0 + M/EI, then the packing limits are enforced.
  // Least energy with a one sided spacing rule is a pool-adjacent problem: solved by projecting onto growing sequences.
  const u = new Float64Array(n);
  const shape = m => { // m = moment, N mm. Returns u = r^2
    const tgt = new Float64Array(n), wt = new Float64Array(n), st = [];
    for (let i = 0; i < n; i++) { const k = Math.max(1e-6, k0[i] + m / EI), r = Math.min(R, Math.max(ra * 0.5, 1 / k)); tgt[i] = r * r - i * step; wt[i] = 1 / r ** 6; }
    for (let i = 0; i < n; i++) { let a = tgt[i], w = wt[i], c = 1; while (st.length && st.at(-1)[0] >= a) { const q = st.pop(); a = (a * w + q[0] * q[1]) / (w + q[1]); w += q[1]; c += q[2]; } st.push([a, w, c]); }
    let j = 0; for (const [a, , c] of st) for (let q = 0; q < c; q++, j++) u[j] = Math.min(out2 - (n - j - 0.5) * step, Math.max(in2 + (j + 0.5) * step, a + j * step));
    let ang = 0, U = 0; for (let i = 0; i < n; i++) { const k = 1 / Math.sqrt(u[i]); ang += k * ds; U += EI / 2 * (k - k0[i]) ** 2 * ds; }
    return { turns: ang / (2 * Math.PI), U };
  };
  let tU = 0, tW = 0; for (let i = 0; i < n; i++) { tU += ds / ru(i); tW += ds / rw(i); } tU /= 2 * Math.PI; tW /= 2 * Math.PI;
  const total = tW - tU;
  const lossAt = t => { const f = Math.min(1, Math.max(0, t / total)); return mu * (0.6 + 0.8 * Math.abs(2 * f - 1)); };
  // table of ideal torque against turns of winding
  const K = opts.points ?? 64, wind = new Float64Array(K + 1), tq = new Float64Array(K + 1);
  let lo = 0, hi = EI * 3 / ra;
  for (let j = 0; j <= K; j++) {
    const want = tU + total * Math.min(0.9995, Math.max(0.0005, j / K)); let a = 0, c = hi;
    for (let q = 0; q < 44; q++) { const m = (a + c) / 2; if (shape(m).turns < want) a = m; else c = m; }
    wind[j] = total * j / K; tq[j] = (a + c) / 2;
  }
  // TUNED, one number: the bending strength of the strip, so that half a turn down gives the published maximum. In this model the
  // strength only shifts the curve up or down (the natural shape moves by the same moment everywhere), so no search is needed.
  // Give yield_MPa to switch the tuning off and predict the height as well.
  const target = val(M.torque_half_turn_let_down_max), free = opts.yield_MPa ?? val(M.yield_MPa); let plastic = 1.5 * EI * ky, tuned = false;
  if (target !== undefined && free === undefined && !(rev > 0)) {
    const x = (total - 0.5) / total * K, i = Math.floor(x), now = tq[i] + (x - i) * (tq[i + 1] - tq[i]), shift = target / (1 - lossAt(total - 0.5)) - now;
    for (let j = 0; j <= K; j++) tq[j] = Math.max(0, tq[j] + shift); for (let j = 0; j < n; j++) k0[j] -= shift / EI; plastic += shift; tuned = true;
  }
  const ideal = t => { const x = Math.min(K, Math.max(0, t / total * K)), i = Math.min(K - 1, Math.floor(x)), f = x - i; return tq[i] + f * (tq[i + 1] - tq[i]); };
  // friction between sliding coils: lost torque proportional to the torque, a share that grows with how many coils slide.
  // Winding carries it on top, running down takes it off. The share is ASSUMED, mu times the mean number of contacts.
  const loss = lossAt;
  const torque = (turns, dir = -1) => ideal(turns) * (dir < 0 ? 1 - loss(turns) : 1 + loss(turns));
  return {
    turns: total, length: L, EI, k0, yield_moment: plastic / 1.5, plastic_moment: plastic, yield_MPa: plastic / (b * h * h / 4), tuned_to_half_turn: tuned, wound_outer_radius: Math.sqrt(in2 + Lh), unwound_inner_radius: Math.sqrt(out2 - Lh),
    ideal, torque, loss,
    // energy the train receives between two windings, J
    energy(t0 = 0, t1 = total) { let e = 0; const m = 400; for (let i = 0; i < m; i++) e += torque(t0 + (t1 - t0) * (i + 0.5) / m); return e * (t1 - t0) / m * 2 * Math.PI * 1e-3; },
    // coil radii at a winding, for drawing: r(s) at n places
    coils(turns) { const want = tU + total * Math.min(0.9995, Math.max(0.0005, turns / total)); let a = 0, c = hi; for (let q = 0; q < 44; q++) { const m = (a + c) / 2; if (shape(m).turns < want) a = m; else c = m; } return Float64Array.from(u, Math.sqrt); },
  };
}
// Hours of running per barrel turn from the tooth counts.
export function hoursPerBarrelTurn(train) { const t = k => val(train[k]); return t('barrel') / t('centre_pinion'); }
