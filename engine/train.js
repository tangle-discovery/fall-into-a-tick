// The train between barrel and escape wheel, computed. Plain ES module, no dependencies, same file in node and in the page.
//
//   import { makeTrain, oilAge } from './train.js';
//   const t = makeTrain(params, { oilYears, temperature });     // movement.yaml values
//   t.trainTorque(barrelTorque, wheelAngles, { oilYears, temperature })   // torque at the escape wheel now, in the unit you put in
//   t.at(turnsOfEscapeWheel)      // the same as a share of barrel torque / ratio: it breathes as teeth come and go
//   t.efficiency                  // its mean over the teeth, wheels running true; the long mean of at() is 0.3 percent under it
//   t.efficiency_back             // the same when the lever makes the wheel recoil: it then needs T / ratio / efficiency_back
//   t.stages                      // what each mesh and each pair of pivots takes, where its teeth first and last touch
//   t.contacts(wheelAngles, barrelTorque)   // where the four meshes touch right now, movement frame, with push and slide
//
// wheelAngles: { barrel, centre, third, fourth, escape } in rad, anticlockwise positive seen from the bridge side, as in the engine's
// state.train. Any one of them is enough: the last one given down the train is used and the rest follow from the tooth counts.
//
// Teeth. The outlines are those of watch/gears.py: an epicycloid head in two arcs on a radial flank, against a leaf with a radial flank and
// a rounded head. They are rolled, not looked up: seen from the pinion's centre each point of the wheel tooth has pushed the leaf at
// least as far as its own angle plus the leaf's half width at that radius, and the largest push wins. So a leaf that meets its tooth
// before the line of centres, a wrong depth or a jam comes out by itself. analysis/train/mesh.py does the same from the CAD outlines and
// the last step of analysis/train/train.py stops if the two differ by more than half a percent. Change a tooth shape there and change it here: this is the one copied thing.
// Pivots. Each arbor carries two pushes at their real heights and directions, shared between its two bearings.
// Out of round. Every wheel and pinion sits a little off its arbor. That moves the depth and the lever once a turn: the periods a
// timing machine shows. The size of it is ASSUMED (train_pivots.runout if the yaml has it).
//
// Friction numbers come from movement.yaml, train_pivots. Their sources and spread are in analysis/train/README.md.
const v = (x, d) => { const r = (x !== null && typeof x === 'object' && 'v' in x) ? x.v : x; return r === undefined || r === null ? d : r; };
const TAU = 2 * Math.PI, NOMINAL_CASE = 36.60;
const NAMES = ['barrel', 'centre', 'third', 'fourth', 'escape'], TURN = [-1, 1, -1, 1, -1];   // seen from the bridge side; the seconds hand decides
const DEPTHS = [-0.02, -0.01, -0.005, 0, 0.005, 0.01, 0.02], PHASES = 72;       // mm of centre distance error; places over one pitch

// ---- oil -----------------------------------------------------------------------------------------------------------------------------
// Viscosity against temperature: Walther's straight line through the maker's points (validation/outside/oils.csv), mm2/s.
const OILS = { 9010: { t: [0, 20, 40], cSt: [625, 150, 52], rho: 0.907 }, HP1300: { t: [0, 20, 40], cSt: [5900, 1250, 380], rho: 0.925 } };
export function viscosity(oil, temperature = 20) {                     // Pa s, fresh
  const o = OILS[oil], X = o.t.map(t => Math.log10(t + 273.15)), Y = o.cSt.map(c => Math.log10(Math.log10(c + 0.7)));
  const mx = X.reduce((a, b) => a + b) / 3, my = Y.reduce((a, b) => a + b) / 3;
  const B = X.reduce((s, x, i) => s + (x - mx) * (Y[i] - my), 0) / X.reduce((s, x) => s + (x - mx) ** 2, 0);
  return (10 ** 10 ** (my + B * (Math.log10(temperature + 273.15) - mx)) - 0.7) * o.rho * 1e-3;
}
// What years do to a synthetic watch oil. thicker: Tillwich's oven test, +250 percent after 32 days at 120 C on brass and steel, brought to
// the watch by their own rule (half as fast for every 10 C less). dry: the share of bearings that have lost their oil. Sources: analysis/wear/README.md
export function oilAge(years = 0, temperature = 30) {
  const atOven = 32 * 2 ** ((120 - temperature) / 10) / 365.25;        // years here that equal the 32 days there
  return { thicker: 3.5 ** (Math.max(0, years) / atOven), dry: 1 - Math.exp(-Math.LN2 * (Math.max(0, years) / 15) ** 2.5) };   // dry ASSUMED: half of them after 15 years
}

// ---- outlines, a tooth and a leaf, as in watch/gears.py --------------------------------------------------------------------------------
const epi = (R, q, t) => { const k = (R + q) / q, x = (R + q) * Math.cos(t) - q * Math.cos(k * t), y = (R + q) * Math.sin(t) - q * Math.sin(k * t); return [Math.hypot(x, y), Math.atan2(y, x)]; };
const bisect = (f, a, b) => { let fa = f(a); for (let i = 0; i < 70; i++) { const c = (a + b) / 2, fc = f(c); if (fa * fc <= 0) b = c; else { a = c; fa = fc; } } return (a + b) / 2; };
const pol = (r, a) => [r * Math.cos(a), r * Math.sin(a)];
function arcOf([ax, ay], [mx, my], [bx, by]) {
  const D = 2 * (ax * (my - by) + mx * (by - ay) + bx * (ay - my)), A = ax * ax + ay * ay, M = mx * mx + my * my, B = bx * bx + by * by;
  const cx = (A * (my - by) + M * (by - ay) + B * (ay - my)) / D, cy = (A * (bx - mx) + M * (ax - bx) + B * (mx - ax)) / D, w = a => ((a + Math.PI) % TAU + TAU) % TAU - Math.PI;
  const t0 = Math.atan2(ay - cy, ax - cx), tm = Math.atan2(my - cy, mx - cx), t1 = Math.atan2(by - cy, bx - cx);
  return { cx, cy, r: Math.hypot(ax - cx, ay - cy), t0, sweep: w(tm - t0) + w(t1 - tm) };
}
// Driving side of a wheel tooth from flank to point, then the round over the point. Points with tangent and radius of curvature.
function toothSide(z, m, zMate, n) {
  const R = m * z / 2, q = m * zMate / 4, h = Math.PI / 4 * m / R, land = 0.28 * m / 2, end = Math.PI * q / (R + q);
  const full = bisect(t => epi(R, q, t)[1] - h, 1e-9, end), tip = bisect(t => { const [r, a] = epi(R, q, t); return (h - a) * r - land; }, 1e-9, full);
  const [rt, at] = epi(R, q, tip), pts = [], put = (x, y, tx, ty, rc, edge) => pts.push([Math.hypot(x, y), Math.atan2(y, x), Math.atan2(ty, tx), rc, edge, x, y]);
  const line = R - 1.3 * m; for (let i = 0; i < n; i++) { const r = line + (R - line) * i / (n - 1), c = Math.cos(h), s = Math.sin(h); put(r * c, r * s, c, s, Infinity, i === n - 1); }
  const P = t => { const [r, a] = epi(R, q, t); return pol(r, h - a); };
  const arcs = [arcOf(pol(R, h), P(tip / 4), P(tip / 2)), arcOf(P(tip / 2), P(tip * 3 / 4), P(tip)), arcOf(pol(rt, h - at), [rt + 0.03 * m, 0], pol(rt, at - h))];
  for (const a of arcs) for (let i = 0; i < n; i++) { const t = a.t0 + a.sweep * i / (n - 1), s = Math.sign(a.sweep); put(a.cx + a.r * Math.cos(t), a.cy + a.r * Math.sin(t), -s * Math.sin(t), s * Math.cos(t), a.r, i < 1 || i > n - 2); }
  return { pts, R, half: h, tip: rt + 0.03 * m };
}
// Half width of a leaf, as an angle, against radius.
function leafWidth(z, m, thick, head) {
  const R = m * z / 2, h = thick * m / 2 / R, w = R * Math.sin(h), x0 = R * Math.cos(h), H = R + head * m - x0, a45 = Math.PI / 4;
  const el = (t, s) => [x0 + H * Math.sin(t), s * w * Math.cos(t)], a = arcOf(el(0, 1), el(a45 * 0.62, 1), el(a45 * 1.24, 1)), b = arcOf(el(a45 * 1.24, 1), [x0 + H, 0], el(a45 * 1.24, -1));
  const r = [], e = []; for (const [c, part] of [[a, 1], [b, 0.5]]) for (let i = 0; i <= 500; i++) { const t = c.t0 + c.sweep * part * i / 500, x = c.cx + c.r * Math.cos(t), y = c.cy + c.r * Math.sin(t); r.push(Math.hypot(x, y)); e.push(Math.max(0, Math.atan2(y, x))); }
  const top = r.at(-1), r0 = r[0], N = 4000, T = new Float64Array(N + 1); let j = 0;          // even steps in radius, for speed
  for (let i = 0; i <= N; i++) { const x = r0 + (top - r0) * i / N; while (j < r.length - 2 && r[j + 1] < x) j++; T[i] = r[j + 1] === r[j] ? e[j] : e[j] + (e[j + 1] - e[j]) * Math.min(1, Math.max(0, (x - r[j]) / (r[j + 1] - r[j]))); }
  return { R, half: h, top, r0, headR: Math.min(a.r, b.r), at: x => { if (x <= r0) return h; const u = (x - r0) / (top - r0) * N, i = Math.min(N - 1, u | 0); return T[i] + (T[i + 1] - T[i]) * (u - i); } };
}
// One pitch of one mesh at one centre distance: where it touches, which way it pushes, which way it slides. No friction in here.
function rollPitch(tooth, leaf, z1, z2, C, N = PHASES) {
  const p1 = TAU / z1, p2 = TAU / z2, out = [], pts = tooth.pts, top2 = leaf.top * leaf.top;
  for (let i = 0; i < N; i++) {
    const psi = p1 * ((i + 0.5) / N - 0.5); let hi = -Infinity, best = null, bj = 0;
    for (let j = -2; j <= 2; j++) {                                    // every sixth point first, then all of them round the best
      const c = Math.cos(psi + j * p1), s = Math.sin(psi + j * p1), push = p => { const x = p[5] * c - p[6] * s, y = p[5] * s + p[6] * c, dx = C - x, r2 = dx * dx + y * y; return r2 > top2 ? -Infinity : Math.atan2(y, dx) + leaf.at(Math.sqrt(r2)) - j * p2; };
      let k0 = -1, f0 = -Infinity; for (let k = 0; k < pts.length; k += 6) { const f = push(pts[k]); if (f > f0) { f0 = f; k0 = k; } }
      if (k0 >= 0 && f0 > hi - 0.02) for (let k = Math.max(0, k0 - 6); k < Math.min(pts.length, k0 + 7); k++) { const f = push(pts[k]); if (f > hi) { hi = f; best = pts[k]; bj = j; } }
    }
    const a = best[1] + psi + bj * p1, x = best[0] * Math.cos(a), y = best[0] * Math.sin(a), dx = C - x, r2 = Math.hypot(dx, y);
    let tx = Math.cos(best[2] + psi + bj * p1), ty = Math.sin(best[2] + psi + bj * p1);
    if (best[4]) { const d = 2e-6, dw = (leaf.at(r2 + d) - leaf.at(r2 - d)) / (2 * d), ex = -dx / r2, ey = y / r2; tx = ex - dw * r2 * ey; ty = ey + dw * r2 * ex; const h = Math.hypot(tx, ty); tx /= h; ty /= h; }  // on a corner the leaf's face decides
    let nx = -ty, ny = tx; if (ny < 0) { nx = -nx; ny = -ny; }
    const P = x - y * nx / ny, ratio = P / (C - P), slide = (-y - y * ratio) * tx + (x - (C - x) * ratio) * ty;
    out.push({ psi, phi: hi, x, y, nx, ny, tx, ty, ratio, slide, before: y < 0, g: Math.atan2(y, dx), Rw: best[3], Rl: r2 <= leaf.R ? Infinity : leaf.headR });
  }
  return out;
}
// With friction: torque on the pinion and the push on it, both per unit of torque on the wheel.
const withFriction = (o, C, mu) => { const q = mu * Math.sign(o.slide), fx = o.nx + q * o.tx, fy = o.ny + q * o.ty, T1 = o.x * fy - o.y * fx; return [((C - o.x) * fy + o.y * fx) / T1, fx / T1, fy / T1]; };

const rolled = new Map();                                               // the rolling is slow (about 10 ms a depth), friction is not: keep it
function rolls(z1, z2, C, depth) {
  const key = [z1, z2, C.toFixed(6), depth].join(); if (rolled.has(key)) return rolled.get(key);
  const m = 2 * C / (z1 + z2), t = toothSide(z1, m, z2, 90), l = leafWidth(z2, m, z2 <= 10 ? 1.05 : 1.25, z2 <= 10 ? 0.525 : 0.625), r = rollPitch(t, l, z1, z2, C + depth);
  if (rolled.size > 400) rolled.clear(); rolled.set(key, r); return r;
}

const made = new Map();                                                 // the same watch asked for again costs nothing
export function makeTrain(params = {}, opts = {}) {
  const key = JSON.stringify([params.train, params.layout, params.train_pivots, params.size?.casing_diameter, params.escapement?.escape_wheel_diameter, params.mainspring?.torque_half_turn_let_down_max, opts]);
  let t = made.get(key); if (!t) { t = build(params, opts); if (made.size > 60) made.clear(); made.set(key, t); } return t;
}
function build(params, opts) {
  const T = params.train, Y = params.layout ?? {}, D = params.train_pivots ?? {}, k = v(params.size?.casing_diameter, NOMINAL_CASE) / NOMINAL_CASE;
  const zw = [v(T.barrel), v(T.centre_wheel), v(T.third_wheel), v(T.fourth_wheel)], zp = [v(T.centre_pinion), v(T.third_pinion), v(T.fourth_pinion), v(T.escape_pinion)];
  const at = { centre: [0, 0] }; for (const n of ['barrel', 'third', 'fourth', 'escape']) at[n] = v(Y[n]).map(x => x * k);
  const ratio = zw.reduce((p, z, i) => p * z / zp[i], 1), error = opts.depth_error_mm ?? [0, 0, 0, 0];     // one per mesh, plus is too shallow
  const mesh = zw.map((z, i) => { const a = at[NAMES[i]], b = at[NAMES[i + 1]], C = Math.hypot(b[0] - a[0], b[1] - a[1]), line = Math.atan2(b[1] - a[1], b[0] - a[0]); return { a, C, line, R: C * z / (z + zp[i]), r: C * zp[i] / (z + zp[i]), pitch: TAU / z, s: TURN[i], ux: Math.cos(line), uy: Math.sin(line) }; });
  // turns of each arbor for one turn of the escape wheel, with its sense
  const per = [1]; for (let i = 3; i >= 0; i--) per.unshift(-per[0] * zp[i] / zw[i]);
  const bearing = NAMES.map((n, i) => { const d = v(D[n]); if (!d) return null; if (i === 0) return { r: [d[0] / 2 * k] }; const [dl, du, zl, zu, zW, zP] = d; return { r: [dl / 2 * k, du / 2 * k], in: (zP - zl) / (zu - zl), out: (zW - zl) / (zu - zl) }; });
  const Rs = v(params.escapement?.escape_wheel_diameter, 6.3) / 2, lc = v(Y.line_of_centres, -41.8) * Math.PI / 180;
  // the stones hold a tooth about 30 degrees each side of the line to the pallet arbor: push on the wheel per unit torque, against its turning
  const stone = [-1, 1].map(q => { const a = lc + q * Math.PI / 6; return [-Math.sin(a) / Rs, Math.cos(a) / Rs]; });
  // ASSUMED, mm off centre: 0.010 for a wheel, 0.005 for a pinion, each starting at its own angle
  const [offW, offP] = opts.runout_mm ?? v(D.runout, [0.010, 0.005]), start = i => i * 2.4;

  function friction(o = {}) {
    const years = o.oilYears ?? opts.oilYears ?? 0, temperature = o.temperature ?? opts.temperature ?? 20, age = oilAge(years);
    const wet = o.friction_pivots ?? opts.friction_pivots ?? v(D.friction_pivots, 0.11), dry = v(D.friction_pivots_dry, 0.30);
    return { teeth: o.friction_teeth ?? opts.friction_teeth ?? v(D.friction_teeth, 0.20), pivots: wet + (dry - wet) * age.dry, years, temperature, thicker: age.thicker, dry: age.dry };
  }
  const table = (i, d, mu) => { const C = mesh[i].C + d; return rolls(zw[i], zp[i], mesh[i].C, d).map(q => withFriction(q, C, mu)); };
  const world = (m, f) => [f[1] * m.ux - m.s * f[2] * m.uy, f[1] * m.uy + m.s * f[2] * m.ux];                // push on the pinion in the movement frame
  // Torque out of the last arbor for 1 at the barrel, given each mesh's [torque, push, push]. note: called with each arbor's losses.
  function down(q, mu, half, note) {
    let t = 1, F = world(mesh[0], q[0]); { const l = mu * bearing[0].r[0] * Math.hypot(F[0], F[1]); note?.(0, l, [Math.hypot(F[0], F[1])], 1); t -= l; }
    for (let i = 1; i < 5; i++) {
      const tin = t * q[i - 1][0], b = bearing[i], fx = F[0] * t, fy = F[1] * t; let gx, gy, G;
      if (i < 4) { G = world(mesh[i], q[i]); gx = -G[0] * tin; gy = -G[1] * tin; } else { gx = half[0] * tin; gy = half[1] * tin; }
      const ux = fx * b.in + gx * b.out, uy = fy * b.in + gy * b.out, lo = Math.hypot(fx + gx - ux, fy + gy - uy), up = Math.hypot(ux, uy), l = mu * (b.r[0] * lo + b.r[1] * up);
      note?.(i, l, [lo, up], tin); t = tin - l; F = G;
    }
    return t;
  }
  const f0 = friction(), same = (a, b) => a.teeth === b.teeth && a.pivots === b.pivots;

  // --- means, wheels running true at the asked depth
  const flat = mesh.map((m, i) => table(i, error[i], f0.teeth)), geo = mesh.map((m, i) => rolls(zw[i], zp[i], m.C, error[i]));
  const stages = NAMES.slice(0, 4).map((n, i) => {
    const g = geo[i], want = zw[i] / zp[i], share = flat[i].map((q, j) => q[0] * g[j].ratio), rel = flat[i].map(q => q[0] * want), deg = 360 / TAU;
    return { name: `${n} to ${NAMES[i + 1]}`, wheel: zw[i], pinion: zp[i], teeth: 1 - share.reduce((a, b) => a + b) / PHASES, torque_low: Math.min(...rel), torque_high: Math.max(...rel), pivots: 0, first_contact_deg: Math.min(...g.map(q => q.g)) * deg, last_contact_deg: Math.max(...g.map(q => q.g)) * deg, before_line_share: g.filter(q => q.before).length / PHASES, pitch_radius: [mesh[i].R, mesh[i].r], push_N_per_Nmm: flat[i].reduce((a, q) => a + Math.hypot(q[1], q[2]), 0) / PHASES };
  });
  let sum = 0, count = 0, barrelPivot = 0; const J = 4, load = NAMES.map(() => [0, 0]);
  for (let a = 0; a < J ** 4; a++) {                                    // every mesh at four places, all together: 256 states
    const q = flat.map((f, i) => f[Math.floor(((Math.floor(a / J ** i) % J) + 0.5) * PHASES / J)]);
    sum += down(q, f0.pivots, stone[a & 1], (i, l, N, t) => { if (i) { stages[i - 1].pivots += l / t; load[i][0] += N[0]; load[i][1] += N[1]; } else { barrelPivot += l; load[0][0] += N[0]; } }) ; count++;
  }
  stages.forEach((s, i) => { s.pivots /= count; s.pivot_loads_per_Nmm = load[i + 1].map(x => x / count); });
  const efficiency = sum / count * ratio;
  // The lever pushes the wheel back a little at every unlocking. Then all slides turn round and friction works against the escapement:
  // it must push with (barrel torque / ratio) / efficiency_back.
  const rev = mesh.map((m, i) => geo[i].map(q => withFriction(q, m.C + error[i], -f0.teeth))); let back = 0;
  for (let a = 0; a < J ** 4; a++) back += down(rev.map((f, i) => f[Math.floor(((Math.floor(a / J ** i) % J) + 0.5) * PHASES / J)]), -f0.pivots, stone[a & 1], null);
  const efficiency_back = 1 / (back / count * ratio);

  // --- this instant, wheels a little out of round: tables over depth and phase
  let tab = null, tabFor = null;
  const tables = f => { if (!tab || !same(f, tabFor)) { tab = mesh.map((m, i) => DEPTHS.map(d => table(i, d + error[i], f.teeth))); tabFor = f; } return tab; };
  const q4 = [0, 1, 2, 3].map(() => [0, 0, 0]);
  function share(escapeAngle, f) {                                      // escapeAngle in rad, anticlockwise positive
    const t = tables(f);
    for (let i = 0; i < 4; i++) {
      const m = mesh[i], aw = escapeAngle * per[i], ap = escapeAngle * per[i + 1];
      const eW = offW * Math.cos(aw + start(2 * i) - m.line), eP = -offP * Math.cos(ap + start(2 * i + 1) - m.line);       // each centre moved toward the other
      const depth = -(eW + eP); let j = 0; while (j < DEPTHS.length - 2 && depth > DEPTHS[j + 1]) j++;
      const g = Math.min(1, Math.max(0, (depth - DEPTHS[j]) / (DEPTHS[j + 1] - DEPTHS[j])));
      let x = m.s * (aw - m.line) / m.pitch + 0.5; x = (x - Math.floor(x)) * PHASES - 0.5; const a = Math.floor(x), h = x - a, a0 = (a + PHASES) % PHASES, a1 = (a + 1) % PHASES;
      const A = t[i][j], B = t[i][j + 1], o = q4[i];
      for (let c = 0; c < 3; c++) o[c] = (A[a0][c] * (1 - h) + A[a1][c] * h) * (1 - g) + (B[a0][c] * (1 - h) + B[a1][c] * h) * g;
      const lw = 1 / (1 + eW / m.R); o[0] *= (1 + eP / m.r) * lw; o[1] *= lw; o[2] *= lw;
    }
    return down(q4, f.pivots, stone[0], null) * ratio;
  }
  const escapeOf = w => { if (typeof w === 'number') return w; for (let i = 4; i >= 0; i--) if (w[NAMES[i]] !== undefined) return w[NAMES[i]] / per[i]; throw new Error('train: give at least one wheel angle'); };
  // inertia of the fourth and third wheels as the escape wheel feels it: brass discs 0.3 mm thick, 45 percent of the metal left. ASSUMED
  const disc = R => 0.45 * Math.PI * R ** 4 / 2 * 0.3 * 8.5 * 1.5 / 100;    // mg cm2, metal gathered at the rim adds half
  const inertia_mg_cm2 = disc(mesh[3].R) * (zp[3] / zw[3]) ** 2 + disc(mesh[2].R) * (zp[3] / zw[3] * zp[2] / zw[2]) ** 2 + 0.012;
  const period = 60 * zp[3] / zw[3];                                    // s for one turn of the escape wheel: the fourth wheel turns once a minute
  return {
    efficiency, efficiency_back, ratio, stages, barrel_pivot: barrelPivot / count, barrel_push_N_per_Nmm: load[0][0] / count, inertia_mg_cm2, friction: f0,
    periods_s: { escape_leaf: period / zp[3], escape: period, fourth_leaf: 60 / zp[2], fourth: 60, third_leaf: Math.abs(period / per[2]) / zp[1], third: Math.abs(period / per[2]), centre_leaf: Math.abs(period / per[1]) / zp[0], centre: Math.abs(period / per[1]), barrel: Math.abs(period / per[0]) },
    at(turns, o) { return share(TURN[4] * TAU * turns, o ? friction(o) : f0); },
    trainTorque(barrelTorque, wheelAngles, o) { return barrelTorque / ratio * share(escapeOf(wheelAngles), o ? friction(o) : f0); },
    contacts(wheelAngles, barrelTorque = v(params.mainspring?.torque_half_turn_let_down_max, 19)) {
      const e = escapeOf(wheelAngles); let Tq = barrelTorque; return mesh.map((m, i) => {
        const aw = e * per[i]; let x = m.s * (aw - m.line) / m.pitch + 0.5; x -= Math.floor(x); const j = Math.min(PHASES - 1, Math.floor(x * PHASES)), g = geo[i][j], f = flat[i][j], w = TAU / Math.abs(period / per[i]);
        const out = { mesh: stages[i].name, point: [m.a[0] + g.x * m.ux - m.s * g.y * m.uy, m.a[1] + g.x * m.uy + m.s * g.y * m.ux], before_line: g.before, push_N: Tq * Math.hypot(f[1], f[2]), slide_mm_s: Math.abs(g.slide) * w, flank_radius_mm: g.Rw }; Tq *= f[0]; return out; });
    },
  };
}
