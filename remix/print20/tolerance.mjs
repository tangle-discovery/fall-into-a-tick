// What a printer's error does to the escapement. No engine here: only where corners and faces stand.
//   margins(X)            lock, drop, run, guard and notch room of an escapement geometry, in degrees and in mm at the place where they are measured
//   perturb(X, e)         the same escapement printed wrong: e names errors in mm, see ERRORS
//   worst(X, size)        for each margin the signs of all errors that make it smallest, and how small it gets
// X is geometry.escapement as written by shape.py (or by the watch, in watch millimetres).
const D = Math.PI / 180, hyp = Math.hypot;
const rot = (a, p) => [Math.cos(a) * p[0] - Math.sin(a) * p[1], Math.sin(a) * p[0] + Math.cos(a) * p[1]];
const root = (f, a, b) => { let fa = f(a), fb = f(b); if (fa * fb > 0) return NaN; for (let i = 0; i < 70; i++) { const m = (a + b) / 2, fm = f(m); if (fa * fm <= 0) { b = m; } else { a = m; fa = fm; } } return (a + b) / 2; };

export const ERRORS = {
  centre_ep: 'escape arbor to pallet arbor too far apart',
  centre_pb: 'pallet arbor to balance staff too far apart',
  wheel_radius: 'tooth tips stand too far out (size of the wheel and its run-out together)',
  tooth_width: 'tooth too wide across the club',
  stone_in: 'entry stone stands too far out of its slot',
  stone_out: 'exit stone stands too far out of its slot',
  stone_width: 'both stones too wide',
  stone_span: 'the two stones too far apart',
  notch: 'notch too wide',
  pin: 'impulse pin too thick',
  pin_radius: 'impulse pin too far from the staff',
  guard: 'guard finger too long',
  roller: 'safety roller radius too large',
  bank_left: 'left banking lets the lever go too far',
  bank_right: 'right banking lets the lever go too far',
};

export function perturb(X0, e = {}) {
  const X = structuredClone(X0), v = k => e[k] ?? 0; for (const k of Object.keys(e)) if (!(k in ERRORS)) throw new Error(`no such error: ${k}`);
  X.C_ep[1] -= v('centre_ep'); X.C_pb[1] += v('centre_pb');
  const W = X.escape_wheel, out = (p, d) => { const r = hyp(...p); return p.map(q => q * (r + d) / r); };
  W.toe = out(W.toe, v('wheel_radius')); W.heel = out(W.heel, v('wheel_radius')); W.front_root = out(W.front_root, 0);
  { const t = v('tooth_width') / 2, a = Math.atan2(W.heel[1], W.heel[0]), b = Math.atan2(W.toe[1], W.toe[0]); W.heel = rot(t / hyp(...W.heel) * Math.sign(a - b), W.heel); W.toe = rot(-t / hyp(...W.toe) * Math.sign(a - b), W.toe); W.front_root = rot(-t / hyp(...W.toe) * Math.sign(a - b), W.front_root); }
  for (const [k, s] of Object.entries(X.stones)) {
    const u = s.slot_axis.direction, f = s.push_direction, d = v(k === 'entry' ? 'stone_in' : 'stone_out'), w = v('stone_width') / 2, sp = v('stone_span') / 2 * (k === 'entry' ? -1 : 1);
    const mv = (p, a, b) => [p[0] + a * u[0] + b * f[0] + sp, p[1] + a * u[1] + b * f[1]];
    s.locking_corner = mv(s.locking_corner, -d, -w); s.letoff_corner = mv(s.letoff_corner, -d, w);
    s.locking_face = [s.locking_corner, mv(s.locking_face[1], -d, -w)]; s.letoff_face = [s.letoff_corner, mv(s.letoff_face[1], -d, w)]; s.impulse_face = [s.locking_corner, s.letoff_corner];
    s.outline = s.outline.map((p, i) => mv(p, -d, i < 2 ? -w : w));
  }
  const F = X.fork, n = v('notch') / 2; F.notch.half_width += n; F.horn.inner = F.horn.inner.map((p, i) => i ? p : [p[0] + n, p[1]]);
  const J = X.impulse_jewel, g = v('pin') / 2; J.round_radius += g; J.half_chord = Math.sqrt(J.round_radius ** 2 - J.flat_offset ** 2); J.centre_radius += v('pin_radius');
  F.guard_pin.nose_centre[1] += v('guard'); X.roller.safety_radius += v('roller');
  // The engine knows one banking angle for both sides. Walls that do not stand evenly are the same as even walls and a lever whose parts
  // are all turned the other way round its arbor. The stones are turned here; the engine draws notch and guard upright, so their lean
  // comes back as the turn of the balance it stands for, X.beat_shift_deg, to be given to the engine as beat error.
  const arm = hyp(...X.bankings.left.contact), dl = v('bank_left') / arm / D, dr = v('bank_right') / arm / D;
  X.angles_deg.bank += (dl + dr) / 2; X.bank_offset_deg = (dl - dr) / 2;
  if (X.bank_offset_deg) turnLever(X, X.bank_offset_deg * D);
  for (const [k, s] of [['left', 1], ['right', -1]]) { const a = s * X.angles_deg.bank * D, c0 = X0.bankings[k]; const half = Math.atan2(Math.abs(c0.contact[0]), c0.contact[1]) - X0.angles_deg.bank * D; X.bankings[k].contact = [-Math.sin(a + s * half) * arm, Math.cos(a + s * half) * arm]; X.bankings[k].phi = a; }
  return X;
}
// turn everything fixed on the lever by a (rad): used when the bankings do not stand evenly about the line of centres
function turnLever(X, a) {
  for (const s of Object.values(X.stones)) {
    for (const k of ['locking_corner', 'letoff_corner', 'push_direction', 'normal_locking', 'normal_impulse', 'normal_letoff']) s[k] = rot(a, s[k]);
    for (const k of ['locking_face', 'impulse_face', 'letoff_face', 'outline']) s[k] = s[k].map(p => rot(a, p)); s.slot_axis.direction = rot(a, s.slot_axis.direction); s.slot_axis.origin = rot(a, s.slot_axis.origin);
  }
  X.beat_shift_deg = a / D * (X.C_pb[1] - X.impulse_jewel.centre_radius) / X.impulse_jewel.centre_radius;
}

export function margins(X) {
  const E = [0, X.C_ep[1]], B = [0, X.C_pb[1]], W = X.escape_wheel, Rt = hyp(...W.toe), Rh = hyp(...W.heel), pitch = 2 * Math.PI / W.teeth, bank = X.angles_deg.bank * D;
  const from = (p, q) => [p[0] - q[0], p[1] - q[1]], tau = Math.atan2(W.heel[1], W.heel[0]) - Math.atan2(W.toe[1], W.toe[0]);
  const S = X.stones, sg = { entry: 1, exit: -1 }, other = { entry: 'exit', exit: 'entry' }, m = {};
  const unlock = {}, letoff = {};
  for (const k of ['entry', 'exit']) {
    const s = sg[k]; unlock[k] = root(a => hyp(...from(rot(s * a, S[k].locking_corner), E)) - Rt, -2 * D, bank + 6 * D);     // lever angle, counted toward that stone's banking
    letoff[k] = root(a => hyp(...from(rot(-s * a, S[k].letoff_corner), E)) - Rh, -2 * D, bank + 6 * D);                       // lever angle, counted toward the far banking
  }
  const toeOnFace = (k, phi) => { const L = from(rot(phi, S[k].locking_corner), E), u = rot(phi, S[k].slot_axis.direction), b = L[0] * u[0] + L[1] * u[1], q = b * b - (L[0] ** 2 + L[1] ** 2 - Rt * Rt); const t = -b + Math.sqrt(q); return { a: Math.atan2(L[1] + t * u[1], L[0] + t * u[0]), t }; };
  const nose = X.fork.guard_pin.nose_centre[1], reach = X.roller.safety_radius + X.fork.guard_pin.nose_radius;
  const guard = root(a => hyp(nose * Math.sin(a), nose * Math.cos(a) - B[1]) - reach, 0, bank + 10 * D);
  for (const k of ['entry', 'exit']) {
    const o = other[k], s = sg[k], Lr = hyp(...S[k].locking_corner);
    const lk = letoff[o] - unlock[k]; m[`lock_${k}`] = { deg: lk / D, mm: lk * Lr };
    const heel = Math.atan2(...from(rot(-s * letoff[k], S[k].letoff_corner), E).reverse()) - tau, land = toeOnFace(o, -s * letoff[k]).a;
    let d = heel - land; d -= Math.floor(d / pitch) * pitch; m[`drop_${k}`] = { deg: d / D, mm: d * Rt };
    m[`run_${o}`] = { deg: (bank - letoff[k]) / D, mm: (bank - letoff[k]) * hyp(...X.bankings.left.contact) };
    m[`safe_${k}`] = { deg: (guard - unlock[k]) / D, mm: (guard - unlock[k]) * nose };               // the guard finger stops a knock while the tooth is still locked
  }
  m.guard_free = { deg: (bank - guard) / D, mm: (bank - guard) * nose };                                // and does not rub when the lever lies on its banking
  const J = X.impulse_jewel, N = X.fork.notch; m.notch_room = { mm: 2 * (N.half_width - J.round_radius) };
  // first touch: lever on its banking, pin coming in, touches the far wall of the notch. How far past the mouth?
  const C = B[1], r = J.centre_radius, y = th => r * Math.sin(th) * Math.cos(bank) + (C - r * Math.cos(th)) * Math.sin(bank), th = root(t => y(t) - (N.half_width - J.round_radius), -1.3, 1.0);
  const touch = [r * Math.sin(th), C - r * Math.cos(th)], ty = -touch[0] * Math.sin(bank) + touch[1] * Math.cos(bank); m.pin_past_mouth = { mm: N.mouth_y - ty };
  // horn: air between the pin's outermost corner and the horn, lever leaning `lean` off its banking. The horn is a straight edge from mouth to tip
  const outR = hyp(J.centre_radius + J.flat_offset, J.half_chord), h0 = [N.half_width, N.mouth_y], h1 = X.fork.horn.inner.at(-1);
  const air = lean => { const c = rot(bank - lean, B); let a = 1e9; for (let i = 0; i <= 40; i++) a = Math.min(a, hyp(h0[0] + (h1[0] - h0[0]) * i / 40 - c[0], h0[1] + (h1[1] - h0[1]) * i / 40 - c[1])); return a - outR; };
  m.horn_air = { mm: air(0) }; const lean = root(air, 0, 8 * D);
  m.guard_before_horn = { deg: (lean - (bank - guard)) / D, mm: (lean - (bank - guard)) * nose };        // a knock must find the guard finger before the pin finds the horn
  m.info = { horn_lean: lean / D, unlock: { entry: unlock.entry / D, exit: unlock.exit / D }, letoff: { entry: letoff.entry / D, exit: letoff.exit / D }, guard: guard / D, bank: bank / D };
  return m;
}

// Every margin against every error, one at a time, then all errors together with the signs that hurt most, solved again without any straight line.
export function worst(X, size = 0.2, names = Object.keys(ERRORS)) {
  const m0 = margins(X), out = {}, tab = {};
  for (const k of names) tab[k] = [margins(perturb(X, { [k]: size })), margins(perturb(X, { [k]: -size }))];
  for (const q of Object.keys(m0)) {
    if (q === 'info') continue; const e = {}; let rss = 0;
    for (const k of names) { const s = (tab[k][0][q].mm - tab[k][1][q].mm) / 2; rss += s * s; if (Math.abs(s) > 1e-6) e[k] = s > 0 ? -size : size; }
    const w = margins(perturb(X, e))[q]; out[q] = { nominal_mm: m0[q].mm, nominal_deg: m0[q].deg, worst_mm: w.mm, worst_deg: w.deg, rss_mm: m0[q].mm - Math.sqrt(rss), errors: e };
  }
  return out;
}
