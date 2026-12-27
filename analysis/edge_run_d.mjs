// Edge question, run D (edge.md): an outer end that silences the stud, or uses it. One command: node analysis/edge_run_d.mjs
// 1. Haag's formula 43 (first order, one integral along the unbent wire) proposes shapes. 2. The bent rod of engine/hairspring.js corrects them until
// its own stud part is what was asked for, and gives every number printed here. The rod is unloaded: its torque from weight is the slope of its centre of gravity. Each
// final curve is then bent under real gravity, up, down, left and right, and the exact free period compared ("under real gravity").
// Two springs. `node analysis/edge_run_d.mjs` takes the one the predictions were written for, as in runs A and B: 13.5 turns, 0.65 to 3.4 mm, 0.15 high.
// `node analysis/edge_run_d.mjs own` takes the coils of the watch's own: 13.3 turns, 0.7 to 3.73 mm, 0.20 high, and writes edge_d_own.json. No pins, no escapement.
import { writeFileSync } from 'node:fs';
import { makeHairspring, freePeriod, rateSecondsPerDay } from '../engine/hairspring.js';
const D = Math.PI / 180, G = 9.80665, TAU = 2 * Math.PI, OWN = process.argv[2] === 'own', [R1, R, N, HIGH, THICK] = OWN ? [0.7, 3.73, 13.3, 0.2, 0.044] : [0.65, 3.4, 13.5, 0.15, 0.048], t00 = performance.now();
const P = { beat: { beats_per_hour: 18000 }, balance: { inertia: 63 }, hairspring: { young: 190, density: 8.0, height: HIGH, thickness: THICK, turns: N, collet_radius: R1, outer_radius: R } };
const K = 63e-10 * (TAU * 2.5) ** 2, J = (n, x) => { let s = 0; for (let i = 0; i < 24; i++) { const t = Math.PI * (i + 0.5) / 24; s += Math.cos(n * t - x * Math.sin(t)); } return s / 24; };

// ---- small tools
const gauss = (A, b) => { const n = b.length, M = A.map((r, i) => [...r, b[i]]); for (let i = 0; i < n; i++) { let p = i; for (let k = i + 1; k < n; k++) if (Math.abs(M[k][i]) > Math.abs(M[p][i])) p = k; if (Math.abs(M[p][i]) < 1e-14) return null; [M[i], M[p]] = [M[p], M[i]]; for (let k = i + 1; k < n; k++) { const f = M[k][i] / M[i][i]; for (let j = i; j <= n; j++) M[k][j] -= f * M[i][j]; } } const x = Array(n); for (let i = n - 1; i >= 0; i--) { let t = M[i][n]; for (let j = i + 1; j < n; j++) t -= M[i][j] * x[j]; x[i] = t / M[i][i]; } return x; };
function newton(f, v, { tol = 1e-7, it = 25, h = 1e-5, most = 0.5 } = {}) {
  let r = f(v), n = Math.hypot(...r);
  for (let i = 0; i < it && n > tol; i++) {
    const M = r.map(() => []); v.forEach((_, j) => { const w = v.slice(); w[j] += h; f(w).forEach((x, k) => M[k][j] = (x - r[k]) / h); });
    const d = gauss(M, r.map(x => -x)); if (!d) return null; let t = Math.min(1, most / Math.max(...d.map(Math.abs))), ok = false;
    for (let k = 0; k < 7; k++, t /= 2) { const w = v.map((x, j) => x + t * d[j]); let q; try { q = f(w); } catch { continue; } const m = Math.hypot(...q); if (m < n) { v = w; r = q; n = m; ok = true; break; } }
    if (!ok) return null;
  }
  return n <= tol ? v : null;
}
// ---- 1. first order. Points [s, x, y] from collet to stud: body, then arcs v = [k1 R, l1/R, k2 R, l2/R]
function geom(v) {
  const a = (R - R1) / (TAU * N), M = Math.round(N * 72), q = []; let s = 0; for (let i = 0; i <= M; i++) { const f = TAU * N * i / M; if (i) s += TAU * N / M * Math.hypot(R1 + a * TAU * N * (i - 0.5) / M, a); q.push([s, (R1 + a * f) * Math.cos(f), (R1 + a * f) * Math.sin(f)]); }
  let psi = TAU * N + Math.PI / 2 - Math.atan2(a, R), [, x, y] = q.at(-1); const c0 = q.length - 1;
  for (let j = 0; j < v.length; j += 2) { const k = v[j] / R, d = v[j + 1] * R / 60; for (let i = 0; i < 60; i++) { const S = Math.sin(k * d / 2) / (k * d / 2 || 1e-12); x += d * S * Math.cos(psi + k * d / 2); y += d * S * Math.sin(psi + k * d / 2); psi += k * d; s += d; q.push([s, x, y]); } }
  return { q, c0, L: s };
}
const moment = (q, w) => { let X = 0, Y = 0; for (let i = 1; i < q.length; i++) { const d = (q[i][0] - q[i - 1][0]) / 2; X += d * (q[i][1] * w[i] + q[i - 1][1] * w[i - 1]); Y += d * (q[i][2] * w[i] + q[i - 1][2] * w[i - 1]); } return [X, Y]; };
function pencilStud({ q, L }, A = 220 * D) { // s/day along and square to the stud. The weight is faded out in the middle of the wire, so the collet end drops out
  let a = 0, b = 0; for (let i = 1; i < q.length; i++) { const d = q[i][0] - q[i - 1][0], s = L - (q[i][0] + q[i - 1][0]) / 2, r = q[i][1] ** 2 + q[i][2] ** 2 + q[i - 1][1] ** 2 + q[i - 1][2] ** 2; a += d * r; b += d * r * s; }
  const j = b / L / a, w = q.map(p => { const u = (L - p[0]) / L, g = u < 0.2 ? 1 : u > 0.7 ? 0 : 0.5 * (1 + Math.cos(Math.PI * (u - 0.2) / 0.5)); return g ? g * u * ((j - u) * J(0, A * u) - J(1, A * u) / A) / L : 0; });
  const [X, Y] = moment(q, w), e = q.at(-1), h = Math.hypot(e[1], e[2]), c = -86400 * mass(L) * G * 1e-3 / K; return [c * (X * e[1] + Y * e[2]) / h, c * (Y * e[1] - X * e[2]) / h];
}
const mass = L => 8000 * HIGH * 1e-3 * L * 1e-3 * Math.cbrt(12 * K * L * 1e-3 / (190e9 * HIGH * 1e-3));                 // kg, thickness from the beat
const phillips = ({ q, c0 }) => { const c = q.slice(c0), [X, Y] = moment(c, c.map(() => 1)), h = Math.hypot(c[0][1], c[0][2]); return [(X * c[0][1] + Y * c[0][2]) / h ** 3, (Y * c[0][1] - X * c[0][2]) / h ** 3 - 1]; };

// ---- 2. the bent rod. Rate from the weight, as a vector: along the stud and square to it. Torque = weight times the slope of the centre of gravity's height
// thickness from E I / L = I w^2, within 1 percent of the exact closure
function rod(opts, turns = N, n = 61) { const p = { ...P, hairspring: { ...P.hairspring, turns } }, o = { freeSprung: true, ...opts }, L = makeHairspring(p, { ...o, thickness_mm: THICK }).length_m, s = makeHairspring(p, { ...o, thickness_mm: 1e3 * Math.cbrt(12 * K * L / (190e9 * HIGH * 1e-3)) }); return { s, t: s.table({ thetaMax: 346 * D, n }), dir: Math.atan2(s.stud[1], s.stud[0]) }; }
function vec({ s, t, dir }, A) {
  let X = 0, Y = 0; const n = 180, h = 1e-4; for (let i = 0; i < n; i++) { const u = TAU * (i + 0.5) / n, x = A * Math.sin(u), a = t.com(x + h), b = t.com(x - h); X += (a[0] - b[0]) / 2 / h * Math.sin(u); Y += (a[1] - b[1]) / 2 / h * Math.sin(u); }
  const c = -86400 / (TAU * K * A) * TAU / n * s.mass_kg * G; return [c * (X * Math.cos(dir) + Y * Math.sin(dir)), c * (Y * Math.cos(dir) - X * Math.sin(dir))];
}
const rot = ([x, y], a) => [x * Math.cos(a) - y * Math.sin(a), x * Math.sin(a) + y * Math.cos(a)], add = (a, b) => [a[0] + b[0], a[1] + b[1]], sc = (a, k) => [a[0] * k, a[1] * k], len = a => Math.hypot(...a);
// the same vector from the loaded wire: half the difference of the exact rates with gravity one way and the other
function loaded({ s, dir }, A) { const t = a => s.table({ thetaMax: 346 * D, n: 81, gravity: [G * Math.cos(a), G * Math.sin(a), 0] }), v = [[], []]; [0, Math.PI / 2].forEach((q, c) => { const a = t(dir + q), b = t(dir + q + Math.PI); A.forEach((x, i) => v[c][i] = (rateSecondsPerDay(freePeriod(a, x * D).period, 0.4) - rateSecondsPerDay(freePeriod(b, x * D).period, 0.4)) / 2); }); return A.map((x, i) => [v[0][i], v[1][i]]); }
const real = (q, extra = () => [0, 0], A = [150, 180, 220, 270, 300]) => { const l = loaded(q, A), e = Math.max(...A.map((a, i) => len(add(l[i], sc(vec(q, a * D), -1))))); return { swings: A, size: l.map((v, i) => len(add(v, extra(A[i] * D)))), farthest_from_unloaded: e }; };
const say = q => `  under real gravity, worst direction s/day at ` + q.swings.map((a, i) => `${a}: ${F(q.size[i])}`).join('  ') + `; farthest from the unloaded sum ${F(q.farthest_from_unloaded, 3)}`;
// stud part and collet part by turning the pinning point through a whole turn in m steps
function split(opts, swings = [220], m = 4) { const T = Array.from({ length: m }, (_, i) => N + (i - (m - 1) / 2) / m), all = T.map(t => rod(opts, t)); return swings.map(A => { let S = [0, 0], C = [0, 0]; all.forEach((r, i) => { const v = vec(r, A * D); S = add(S, sc(v, 1 / m)); C = add(C, sc(rot(v, TAU * T[i]), 1 / m)); }); return { A, S, C }; }); }
// swings where the vector is shortest, and the swing where each of eight directions crosses
const DIRS = [0, 45, 90, 135, 180, 225, 270, 315];
function lines(f, lo = 100, hi = 340) { const V = []; for (let a = lo; a <= hi; a += 2) V.push([a, f(a * D)]); const cross = DIRS.slice(0, 4).map(d => { const g = V.map(([a, v]) => [a, v[0] * Math.cos(d * D) + v[1] * Math.sin(d * D)]), z = []; for (let i = 1; i < g.length; i++) if (g[i][1] * g[i - 1][1] < 0) z.push(g[i - 1][0] + 2 * g[i - 1][1] / (g[i - 1][1] - g[i][1])); return z; }); const low = V.reduce((p, q) => len(q[1]) < len(p[1]) ? q : p); return { cross, quietest: low[0], left: len(low[1]), size: Object.fromEntries(V.filter(([a]) => [150, 180, 200, 220, 230, 250, 270, 290, 310].includes(a)).map(([a, v]) => [a, len(v)])) }; }
const F = (x, n = 2) => x.toFixed(n), show = q => `crossings by direction ${q.cross.map(z => z.map(v => F(v, 0)).join('/') || 'none').join(', ')}; worst direction s/day at ` + Object.entries(q.size).map(([a, v]) => `${a}: ${F(v)}`).join('  ');
const arcs = v => ({ terminalCurve: { type: 'arcs', k: [v[0], v[2]], l: [v[1], v[3]] } }), out = { about: 'node analysis/edge_run_d.mjs', src: 'computed' };
const touching = o => { const t = rod(o).s.table({ thetaMax: 330 * D, n: 61 }); return { touch_deg: t.touch ? t.touch.theta / D : null, least_gap_um: Math.min(...t.coil_gap.map(g => g.gap_m)) * 1e6 }; };

// plain spring, for reference
const plain = split({ terminalCurve: 'spiral' }, [100, 160, 220, 300], 8), p220 = plain[2]; out.plain = plain; console.log(`plain spiral: stud part ${plain.map(q => F(len(q.S))).join(', ')} s/day at 100, 160, 220, 300; collet part at 220 ${F(len(p220.C))}; pencil says ${F(len(pencilStud(geom([]))))}`);

// ---- point 1 and 4: an overcoil that meets Phillips AND has no stud part
const seed = newton(v => { const g = geom(v), p = phillips(g), s = pencilStud(g); return [...p, s[0] / 5, s[1] / 5]; }, [1.0712, 3.3788, 1.4922, 2.9065], { tol: 1e-6 });
const silent = target => v => { const p = phillips(geom(v)), S = split(arcs(v), [220])[0].S; return [...p, (S[0] - target[0]) / 5, (S[1] - target[1]) / 5]; };
const v1 = newton(silent([0, 0]), seed, { tol: 2e-3, it: 6, h: 2e-3 }); if (!v1) throw new Error('run D: the bent rod finds no overcoil without a stud part');
{ const before = split(arcs(seed), [160, 220, 300]), after = split(arcs(v1), [100, 160, 220, 300], 8), r = rod(arcs(v1)), q = lines(a => vec(r, a)), g = geom(v1), c = g.q.slice(g.c0).map(p => Math.hypot(p[1], p[2]) / R);
  out.overcoil = { pencil: seed, rod: v1, turned_deg: (v1[0] * v1[1] + v1[2] * v1[3]) / D, end_radius: c.at(-1), before, after, lines: q, points: r.s.points(0, null, 2) };
  console.log(`\novercoil, two arcs: curvature ${F(v1[0], 3)} and ${F(v1[2], 3)} per R, lengths ${F(v1[1], 3)} and ${F(v1[3], 3)} R, turns through ${F(out.overcoil.turned_deg, 0)} deg, ends at ${F(c.at(-1), 3)} R`);
  console.log(`  stud part: pencil shape ${before.map(b => F(len(b.S))).join(', ')}, corrected shape ${after.map(b => F(len(b.S), 3)).join(', ')} s/day\n  ${show(q)}`); out.overcoil.real = real(r); console.log(say(out.overcoil.real)); }

// ---- point 2: flat. The dogleg moved back, then an arc that climbs a little. Two unknowns: length of the arc, its first radius
out.flat = []; for (const climb of [0.12, 0.2, 0.28]) {
  const o = v => ({ terminalCurve: 'flat', regulator_radius: v[0] * R, outer_arc: v[1] * 360, outer_bend: 14, outer_climb: climb }), f = v => { const S = split(o(v), [220])[0].S; return [S[0] / 5, S[1] / 5]; };
  let v = null; for (const st of [[1.07, 1.2], [1.05, 1.1], [1.1, 1.3], [1.04, 0.9], [1.12, 1.45]]) { v = newton(f, st, { tol: 4e-3, it: 7, h: 2e-3, most: 0.12 }); if (v) break; }
  if (!v) { console.log(`\nflat, arc climbing ${climb} mm a turn: no shape found`); out.flat.push({ climb, found: false }); continue; }
  const r = rod(o(v)), q = lines(a => vec(r, a)), a = split(o(v), [100, 160, 220, 300], 8), c = touching(o(v)); out.flat.push({ climb, found: true, radius_over_R: v[0], arc_turns: v[1], after: a, lines: q, ...c, points: r.s.points(0, null, 2) });
  console.log(`\nflat, arc climbing ${climb} mm a turn: starts at ${F(v[0], 3)} R, ${F(v[1], 2)} turns long; stud part ${a.map(b => F(len(b.S), 3)).join(', ')} s/day; coils ${c.touch_deg === null ? `stay ${F(c.least_gap_um, 0)} um apart to 330 deg` : `touch at ${F(c.touch_deg, 0)} deg`}\n  ${show(q)}`); out.flat.at(-1).real = real(r); console.log(say(out.flat.at(-1).real));
}

// ---- point 3 and Haag's idea: the angle alone, plain spiral
{ const g = (t, A) => vec(rod({ terminalCurve: 'spiral' }, t), A * D), sizes = [], f = v => sc(g(v[0], v[1] * 100), 0.2); for (const st of [[13.5, 1.86], [13.75, 1.86], [13.25, 1.86], [14, 1.86]]) { const v = newton(f, st, { tol: 1e-3, it: 10, h: 2e-3, most: 0.3 }); if (v && !sizes.some(q => Math.abs(q.turns - v[0]) < 0.02)) { const r = rod({ terminalCurve: 'spiral' }, v[0]), q = lines(a => vec(r, a)); sizes.push({ turns: v[0], between_ends_deg: ((v[0] % 1) * 360), swing: v[1] * 100, lines: q }); console.log(`\nangle alone: ${F(v[0], 3)} turns, ends ${F((v[0] % 1) * 360, 0)} deg apart: all directions cross at ${F(v[1] * 100, 1)}\n  ${show(q)}`); sizes.at(-1).real = real(r); console.log(say(sizes.at(-1).real)); } }
  out.angle = sizes; }

// ---- second prediction: a stud part of the right size along the collet part, and a heavy spot, so that the lines touch and stay together
const selfCross = q => { const c = (o, a, b) => (a[1] - o[1]) * (b[2] - o[2]) - (a[2] - o[2]) * (b[1] - o[1]); for (let i = 1; i < q.length; i++) for (let j = i + 3; j < q.length; j++) if (c(q[i - 1], q[i], q[j - 1]) * c(q[i - 1], q[i], q[j]) < 0 && c(q[j - 1], q[j], q[i - 1]) * c(q[j - 1], q[j], q[i]) < 0) return true; return false; };
const STARTS = { 220: [[1.0387, 5.5997, 1.1634, 4.0439], [1.2751, 2.4382, 2.0570, 4.0345], [1.0394, 7.9572, 1.2095, 2.9047], [1.0659, 9.2259, 1.8114, 1.9536]], 270: [[0.866, 8.057, 3.865, 0.909], [5.485, 1.233, 0.874, 3.318], [1.139, 7.973, 0.264, 1.443]] };
const spotRate = (ug, A) => 86400 * ug * 1e-11 * G * J(1, A) / A / K; out.hold = [];
const scale = len(p220.C) / 3.53;                                 // the predicted sizes belong to a collet part of 3.53 s/day at 220
for (const [A0, want, ug0] of [[220, 3.6 * scale, -2.4 * scale], [270, 7.2 * scale, 12.3 * scale]]) {
  // The curve gives the size, the pinning angle the direction, the spot the last freedom. STARTS come from some 150 random starts each in formula 43 (two arcs,
  // Phillips's conditions met). Unknown: turns (direction of the collet part), spot, and a trim of the last arc (size of the stud part). Conditions at A0: the vector
  // is zero (two) and its part along the common line does not change with the swing (one). A mere crossing would fail the third.
  const tried = [];
  for (const st of STARTS[A0]) {
    const s0 = pencilStud(geom(st)), g0 = sc(s0, want / len(s0)), v = newton(q => { const g = geom(q), p = pencilStud(g); return [...phillips(g), (p[0] - g0[0]) / 5, (p[1] - g0[1]) / 5]; }, st, { tol: 1e-6, it: 40 });
    if (!v) { tried.push({ st, why: 'pencil' }); continue; }
    const first = split(arcs(v), [100, 220]), c = first[0].C, S = first[1].S, trim = x => v.map((y, k) => k === 3 ? y * x : y);
    let t = (Math.atan2(c[1], c[0]) - Math.atan2(S[1], S[0])) / TAU; t += Math.round(N - t);
    const at = (vv, tt, ug) => { const r = rod(arcs(vv), tt), e = sc(rot(c, -TAU * tt), 1 / len(c)); return Object.assign(A => add(vec(r, A), sc(e, spotRate(ug, A))), { e, r }); };
    let sol = null;
    for (const [half, u] of [[0, ug0], [0.5, ug0], [0, -ug0], [0.5, -ug0]]) {
      sol = newton(q => { const g = at(trim(q[2]), q[0], q[1] * 10), a = g(A0 * D), b = g((A0 + 5) * D), z = g((A0 - 5) * D); return [a[0] / 5, a[1] / 5, ((b[0] - z[0]) * g.e[0] + (b[1] - z[1]) * g.e[1]) / 5]; }, [t + half, u / 10, 1], { tol: 3e-3, it: 12, h: 2e-3, most: 0.2 });
      if (sol) break;
    }
    if (!sol) { tried.push({ st, curve: v, rod_stud_part: S, why: 'the bent rod did not close on it' }); continue; }
    const vv = trim(sol[2]), g = at(vv, sol[0], sol[1] * 10), G2 = geom(vv), w = G2.q.slice(G2.c0), rad = w.map(p => Math.hypot(p[1], p[2]) / R);
    const res = { curve: vv, turned_deg: (vv[0] * vv[1] + vv[2] * vv[3]) / D, radius_over_R: [Math.min(...rad), Math.max(...rad)], crosses_itself: selfCross(w), stud_part: len(S), turns: sol[0], ug_cm: sol[1] * 10, lines: lines(g), points: g.r.s.points(0, null, 2) };
    res.real = real(g.r, A => sc(g.e, spotRate(sol[1] * 10, A)), [180, 200, 220, 240, 250, 270, 290, 310]); tried.push(res);
    console.log(`\nhold together at ${A0}: curve ${vv.map(x => F(x, 3)).join(', ')}, ${F(res.turned_deg, 0)} deg, ${F(res.radius_over_R[0])} to ${F(res.radius_over_R[1])} R, ${res.crosses_itself ? 'CROSSES ITSELF in its own plane' : 'does not cross itself'}; stud part ${F(len(S))}, ${F(sol[0], 3)} turns, spot ${F(sol[1] * 10, 1)} ug cm\n  ${show(res.lines)}\n${say(res.real)}`);
  }
  out.hold.push({ swing: A0, want, tried }); const no = tried.filter(q => q.why);
  if (no.length) console.log(`\nhold together at ${A0}: ${no.length} of ${tried.length} starts came to nothing (${no.map(q => q.why).join('; ')})`);
}
out.seconds = (performance.now() - t00) / 1e3; writeFileSync(new URL(OWN ? '../build/edge_d_own.json' : '../build/edge_d.json', import.meta.url), JSON.stringify(out, (k, v) => typeof v === 'number' ? +v.toPrecision(6) : v, 1) + '\n'); console.log(`\n${F(out.seconds, 0)} s`);
