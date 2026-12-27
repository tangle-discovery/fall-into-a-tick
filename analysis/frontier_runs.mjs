// Every row of frontier.jsonl that the model can reach, put to the model. One command: node analysis/frontier_runs.mjs
// Writes build/frontier_runs.json. Options: --only poise,pins (some jobs, merged into the file), --root DIR (another copy of the repo).
//
// Each job answers one question that a source raised. It returns numbers and one plain sentence, never a verdict: the verdict is
// written by hand in the row's `model` field, beside the claim. Nothing here is tuned to a source.
//
// Holding a swing: the barrel torque is a free knob (`steady`), stepped until the balance keeps the wanted swing. Mainspring, train and
// torque are then out of the way and two runs can be compared at the same swing.
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i < 0 ? d : process.argv[i + 1]; };
const ROOT = isMainThread ? path.resolve(arg('root', path.join(path.dirname(fileURLToPath(import.meta.url)), '..'))) : workerData.root;
const at = f => path.join(ROOT, f), json = f => JSON.parse(readFileSync(at(f)));
const { createEngine, compileSpring, perfectSpring } = await import(at('engine/engine.js'));
const { makeHairspring, freePeriod, rateSecondsPerDay } = await import(at('engine/hairspring.js'));
const P = json('build/params.json'), X = json('build/geometry.json'), esc = X.escapement ?? X;
const D = Math.PI / 180, G = 9.80665, DAY = 86400, F0 = P.beat.beats_per_hour / 7200, W0 = 2 * Math.PI * F0, I0 = P.balance.inertia * 1e-10;
const UP = [-G, 0, 0], DOWN = [G, 0, 0], TWELVE = [0, G, 0], SIX = [0, -G, 0], DIAL = [0, 0, G];      // CONTRIBUTING.md: which way gravity pulls
const HANG = { crown_up: UP, twelve_up: TWELVE, six_up: SIX, crown_down: DOWN };
const r = (x, n = 3) => Number.isFinite(x) ? +x.toFixed(n) : null;
const clone = f => { const p = structuredClone(P); f(p); return p; };
const J1 = x => { let s = 0, t = x / 2; for (let k = 0; k < 40; k++) { s += t; t *= -(x * x / 4) / ((k + 1) * (k + 2)); } return s; };
const oneUg = A => DAY * 1e-11 * G / (I0 * W0 * W0) * J1(A * D) / (A * D);     // s/day for 1 ug cm hanging straight down, first order. 1e-11 kg m
const cross = (xs, ys) => { const z = []; for (let i = 1; i < xs.length; i++) if (ys[i - 1] * ys[i] < 0) z.push(xs[i - 1] + (xs[i] - xs[i - 1]) * ys[i - 1] / (ys[i - 1] - ys[i])); return z; };
const jewel = ((P.layout?.line_of_centres ?? 90) - 180) * D;                       // where the impulse jewel stands at rest, movement frame

// ---- a watch whose barrel torque is a knob: windTurns 20 gives the sheet's torque half a turn down ------------------------
const steady = { turns: 60, torque: t => t < 59 ? t : 20 }, NOMINAL = 20;
const watch = ({ params = P, spring, set = {}, opt = {} } = {}) => { const s = createEngine(params, X, { mainspring: steady, ...(spring ? { spring } : {}), ...opt }); s.set({ poise: { ug_cm: 0, angle: 0 }, windTurns: NOMINAL, trainRipple: false, ...set }); return s; };   // the train's breathing is left out: it would hide small effects
function hold(sim, A, guess = NOMINAL * (A / 300) ** 2) {                         // torque that keeps swing A; leaves the watch running there
  const run = t => { sim.set({ windTurns: t }); sim.reset(A); sim.step(1); const a = sim.state.amplitude_deg; sim.step(1.2); return sim.state.amplitude_deg - a; };
  let t0 = guess, f0 = run(t0), t1 = t0 * (f0 > 0 ? 0.88 : 1.14), f1 = run(t1);
  for (let k = 0; k < 4 && Math.abs(f1) > 0.02; k++) { const t2 = Math.max(0.3, Math.min(58, t1 - f1 * (t1 - t0) / (f1 - f0 || 1e-9))); t0 = t1; f0 = f1; t1 = t2; f1 = run(t1); }
  return t1;
}
const read = (sim, seconds = 4) => { sim.step(0.8); sim.clearLog(); sim.step(seconds); return sim.readout(); };
const again = (sim, A, turns, seconds) => { sim.set({ windTurns: turns }); sim.reset(A); return read(sim, seconds); };
const wire = (opt, g) => { const s = makeHairspring(P, opt); return { s, tab: s.table({ thetaMax: 350 * D, n: 81, gravity: g }) }; };
const free = (tab, A) => rateSecondsPerDay(freePeriod(tab, A * D).period, 1 / F0);
const lock = i => { const s = i ? esc.stones.exit : esc.stones.entry; return { L: s.locking_corner, D: s.letoff_corner, u: s.slot_axis.direction, side: i ? 'exit' : 'entry' }; };

// ---- the jobs. cost: seconds of watch time, only used to share the work out ----------------------------------------------
const jobs = {
  poise: { cost: 170, rows: ['poise-zero-220', 'poise-rule-upside-down'], run() {
    // a spring without weight or error, so that only the heavy spot and the escapement are left
    const ug = 8, sim = watch({ spring: perfectSpring(P), set: { gravity: UP } }), S = [150, 180, 200, 210, 220, 230, 240, 270, 300], rows = [];
    let t = 6;
    for (const A of S) {
      sim.set({ poise: { ug_cm: ug, angle: Math.PI - jewel } }); t = hold(sim, A, t); const low = read(sim);
      sim.set({ poise: { ug_cm: ug, angle: -jewel } }); const top = again(sim, A, t);
      rows.push({ swing: r(low.amplitude_deg, 2), low_spot: r(low.rate_s_per_day), high_spot: r(top.rate_s_per_day), per_ug_cm: r((low.rate_s_per_day - top.rate_s_per_day) / 2 / ug, 4), by_formula: r(oneUg(low.amplitude_deg), 4) }); t *= 1.15;
    }
    const zero = cross(rows.map(q => q.swing), rows.map(q => q.per_ug_cm))[0], ideal = 219.543, k = n => rows.reduce((p, q) => Math.abs(q.swing - n) < Math.abs(p.swing - n) ? q : p).per_ug_cm;
    return { rows, zero_with_escapement: r(zero, 2), zero_by_formula: ideal, ratio_300_to_150: r(k(300) / k(150)), says: `With the escapement running, a heavy spot stops mattering at ${zero.toFixed(1)} degrees; the sum on paper gives 219.5. A low spot is worth ${k(150)} s/day per ug cm at 150 degrees and ${k(300)} at 300.` };
  } },
  false_good: { cost: 150, rows: ['false-good-watch'], run() {
    const out = [], S = [180, 220, 260], pos = Object.entries(HANG), torque = {};
    for (const [id, ug, opt] of [['spot_only', 8, 'perfect'], ['spring_only', 0, {}], ['spot_and_spring', 8, {}]]) for (const [name, g] of pos) {
      const sim = watch({ spring: opt === 'perfect' ? perfectSpring(P) : undefined, set: { gravity: g, poise: { ug_cm: ug, angle: 0.6 } } });
      for (const A of S) { torque[A] ??= hold(sim, A); const q = again(sim, A, torque[A], 3); out.push({ id, name, A, swing: r(q.amplitude_deg, 1), rate: r(q.rate_s_per_day, 2) }); }
    }
    const spread = {}; for (const id of ['spot_only', 'spring_only', 'spot_and_spring']) { spread[id] = {}; for (const A of S) { const v = out.filter(q => q.id === id && q.A === A).map(q => q.rate); spread[id][A] = r(Math.max(...v) - Math.min(...v), 2); } }
    return { ug_cm: 8, rows: out, spread_of_four_hanging_positions: spread, says: `8 ug cm on the rim spreads four hanging positions by ${spread.spot_only[180]} s/day at 180 degrees and ${spread.spot_only[220]} at 220. With the real spring in, ${spread.spot_and_spring[180]} and ${spread.spot_and_spring[220]}.` };
  } },
  knock: { cost: 90, rows: ['knock'], run() {
    const sim = watch({ set: { gravity: DIAL } }), rows = []; let t = NOMINAL, first = null;
    const hits = () => sim.events.splice(0).filter(e => e.kind === 'rebank');
    for (const A of [318, 324, 328, 332, 336, 340, 344]) {
      t = hold(sim, A, t); sim.events.length = 0; const q = read(sim, 3), h = hits(); rows.push({ swing: r(q.amplitude_deg, 1), torque_of_sheet: r(t / NOMINAL), rate: r(q.rate_s_per_day, 1), blows_on_the_back: h.length });
      if (h.length) { first = rows.at(-1); break; }
    }
    const last = rows.filter(q => !q.blows_on_the_back).at(-1), over = [];
    for (const k of [1.05, 1.15, 1.3, 1.5]) { sim.set({ windTurns: last.torque_of_sheet * NOMINAL * k }); sim.reset(last.swing); sim.step(14); sim.events.length = 0; sim.clearLog(); sim.step(6); const q = sim.readout(), h = hits(); over.push({ torque_of_sheet: r(last.torque_of_sheet * k), swing: r(q.amplitude_deg, 1), rate: r(q.rate_s_per_day, 1), blows_per_beat: r(h.length / (6 * 2 * F0), 2), blow_nJ: r(h.reduce((s, e) => s + e.energy_J, 0) / (h.length || 1) * 1e9, 1) }); }
    return { rows, over, says: `The jewel first meets the back of the fork between ${last.swing} and ${first?.swing ?? 'beyond 344'} degrees. With ${over.map(q => `${q.torque_of_sheet} times the sheet's torque the watch gains ${q.rate} s/day`).join('; ')}.` };
  } },
  dry_stone: { cost: 190, rows: ['loudest-is-last'], run() {
    // Friction per stone and per tooth: the two stones never carry a tooth together, so the one friction number is changed in the drop.
    const sim = watch({ set: { gravity: DIAL } }), t = hold(sim, 270); let seed = 1; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
    const rms = v => Math.sqrt(v.reduce((p, c) => p + c * c, 0) / v.length);
    function lines(sm, entry, exit, seconds) {
      const mu = m => sm.set({ stoneFriction: m }); mu(exit()); sm.set({ windTurns: t }); sm.reset(270); sm.events.length = 0; const tick = [], second = []; let now = 0, phi = 0;
      while (now < seconds) { phi = sm.state.phi / D; sm.step(1e-3); now += 1e-3; for (const e of sm.events.splice(0)) { if (e.kind === 'drop') mu(e.stone === 'exit' ? entry() : exit()); if (e.kind === 'impulse_starts' && tick.at(-1)?.stone === e.stone) second.push((e.t - tick.at(-1).t) * 1e6); if (e.kind === 'jewel_strikes_notch' && now > 1) tick.push({ ...e, off: bankDeg - Math.abs(phi) }); } }
      const T = tick.map(e => e.t), n = T.length, one = s => { const v = tick.filter(e => e.stone === s), d = v.slice(1).map((e, i) => e.t - v[i].t); return { dots: v.length, dot_to_dot_us: r(rms(d.slice(1).map((x, i) => x - d[i])) / Math.sqrt(6) * 1e6, 1), fork_stands_off_its_pin_deg: r(v.reduce((p, e) => p + e.off, 0) / v.length) }; };
      return { entry: one('entry'), exit: one('exit'), swing: r(sm.state.amplitude_deg, 1), second_sound_after_us: r(second.reduce((p, c) => p + c, 0) / second.length, 0), beat_error_ms: r(Math.abs(T[n - 1] - 2 * T[n - 2] + T[n - 3]) / 2 * 1e3, 3), broken: sm.state.broken?.kind ?? null, trace_us: T.slice(0, 80).map((v, i) => r((v - T[0] - i * (T[n - 1] - T[0]) / (n - 1)) * 1e6, 1)) };
    }
    const bankDeg = esc.angles_deg.bank, c = v => () => v, wet = lines(sim, c(0.12), c(0.12), 8), even = {}; for (const m of [0.16, 0.2, 0.24, 0.28, 0.35]) even[m] = lines(sim, c(m), c(0.12), 8);
    const patchy = lines(sim, () => 0.10 + 0.25 * rnd(), c(0.12), 41), mild = lines(sim, () => 0.10 + 0.10 * rnd(), c(0.12), 25), light = watch({ opt: { leverInertia: 0.34 }, set: { gravity: DIAL } }), old = lines(light, () => 0.10 + 0.25 * rnd(), c(0.12), 25);
    return { tangent_of_the_draw: r(Math.tan(P.escapement.draw_entry * D)), fork_inertia_mg_cm2: esc.fork.inertia_mg_cm2, wet, evenly_dry_entry: even, patchy_entry_010_to_035: patchy, patchy_entry_010_to_020: mild, patchy_010_to_035_with_the_first_too_light_fork_034: old, a_missed_first_sound_moves_the_dot_us: wet.second_sound_after_us,
      says: `Entry stone patchy, 0.10 to 0.35 from tooth to tooth: dots scatter by ${patchy.entry.dot_to_dot_us} us on its own line, ${patchy.exit.dot_to_dot_us} on the other. Patchy but below the draw, 0.10 to 0.20: ${mild.entry.dot_to_dot_us} and ${mild.exit.dot_to_dot_us}. A missed first sound moves a dot by ${wet.second_sound_after_us} us.` };
  } },
  coincidence: { cost: 70, rows: ['two-ticks-fall-together'], run() {
    const sim = watch({ set: { gravity: DIAL, inertia: P.balance.inertia * 0.9847 } }); const t = hold(sim, 270); sim.set({ windTurns: t }); sim.reset(270); sim.step(1); sim.clearLog(); sim.events.length = 0; const T = []; for (let k = 0; k < 29; k++) { sim.step(2); for (const e of sim.events.splice(0)) if (e.kind === 'jewel_strikes_notch') T.push(e.t); }
    const rate = sim.readout().rate_s_per_day, beat = 1 / (2 * F0), together = []; const off = v => { const q = (v / beat) % 1; return q > 0.5 ? q - 1 : q; };
    for (let i = 1; i < T.length; i++) { const a = off(T[i - 1] - T[0] + 0.05), b = off(T[i] - T[0] + 0.05); if (a * b < 0 && Math.abs(a - b) < 0.4) together.push(T[i]); }
    const apart = together.slice(1).map((v, i) => v - together[i]);
    return { rate_s_per_day: r(rate, 1), minutes_a_day: r(rate / 60, 2), seconds_between_meetings: apart.map(v => r(v, 1)), rule_288: r(288 / apart[0], 2), says: `A watch gaining ${(rate / 60).toFixed(2)} minutes a day meets a true one every ${apart[0].toFixed(1)} s. 288 divided by that is ${(288 / apart[0]).toFixed(2)}.` };
  } },
  torque_2010: { cost: 60, rows: ['the-2010-spring', 'twenty-one-turns'], run() {
    const rows = []; for (const [sheet, full, day] of [['2010', 21.08, 17.06], ['2012', 19.13, 15.40]]) { const sim = watch({ set: { gravity: DIAL } }); for (const [when, q] of [['half a turn down', full], ['after a day', day]]) for (const [name, g] of [['dial up', DIAL], ['six up', SIX]]) { sim.set({ gravity: g, windTurns: q / P.mainspring.torque_half_turn_let_down_max * NOMINAL }); const v = sim.settle({ seconds: 3 }); rows.push({ sheet, when, position: name, N_mm: q, swing: r(v.amplitude_deg, 1), rate: r(v.rate_s_per_day, 1), knock: sim.state.broken?.kind ?? null }); } }
    const f = (s, w, p) => rows.find(q => q.sheet === s && q.when === w && q.position === p).swing;
    return { rows, maker_limits: { most_dial_up_at_full_wind: 320, least_six_up_after_a_day: 180 }, says: `One engine, two sheets, dial up at full wind: ${f('2010', 'half a turn down', 'dial up')} degrees with 21.08 N mm, ${f('2012', 'half a turn down', 'dial up')} with 19.13. ETA allows 320.` };
  } },
  turns_21: { cost: 40, rows: ['twenty-one-turns'], run() {
    const sim = createEngine(P, X, { set: { gravity: DIAL } }), info = sim.info, T = P.train, per = info.hoursPerTurn * (T.crown_pinion ?? T.winding_pinion ?? 13) / (T.ratchet_wheel ?? T.ratchet ?? 56), full = info.fullTurns, crown = full * info.hoursPerTurn / per, some = 21 * per / info.hoursPerTurn;
    const rows = []; for (const [n, w] of [['wound to the stop', full], ['21 turns of the crown', some]]) for (const h of n[0] === 'w' ? [0, 24, 46] : [0, 24]) { const left = w - Math.max(n[0] === 'w' ? 0.5 : 0, h / info.hoursPerTurn); sim.set({ windTurns: left }); const v = sim.settle({ seconds: 2 }); rows.push({ wound: n, hours_later: h, N_mm: r(v.barrel_torque_Nmm, 2), swing: r(v.amplitude_deg, 1), rate: r(v.rate_s_per_day, 1) }); }
    return { barrel_turns: r(full, 2), hours_per_crown_turn: r(per, 3), crown_turns_to_the_stop: r(crown, 1), hours_from_21_turns: r(21 * per, 1), hours_from_the_stop: r(full * info.hoursPerTurn, 1), rows, says: `The computed mainspring takes ${full.toFixed(2)} barrel turns, ${crown.toFixed(1)} turns of the crown. 21 turns are ${(21 * per).toFixed(1)} hours and leave the swing at ${rows[3].swing} degrees.` };
  } },
  tick: { cost: 75, rows: ['loudest-is-last', 'what-the-44-means', 'fence-on-the-stone', 'the-wheel-wipes-itself-dry', 'brown-is-iron'], run() {
    // two whole beats at four swings, read every 5 millionths of a second: sounds, where the tooth rubs, how hard and how far
    const sim = watch({ set: { gravity: DIAL } }), out = [], stones = [lock(0), lock(1)], thick = P.escapement.escape_wheel_thickness; let t = 7;
    for (const A of [180, 200, 250, 300]) {
      t = hold(sim, A, t); while (sim.state.contact.phase !== 'locked') sim.step(1e-3); while (sim.state.contact.phase === 'locked') sim.step(2e-4); sim.step(0.05); sim.events.length = 0;
      const dt = 5e-6, n = Math.round(1 / F0 / dt), S = {}; for (const s of stones) S[s.side] = { locking: [9, -9], slope: [9, -9], slide_lock: 0, slide_slope: 0, slide_plane: 0, work_nJ: 0, peak_mN: 0 };
      for (let i = 0; i < n; i++) {
        const c = sim.step(dt).contact; if (!c.stone || !c.slide_mm_s && !c.normalForce_mN) continue;
        const q = S[c.stone], g = stones[c.stone === 'exit' ? 1 : 0], f = sim.state.phi, p = [Math.cos(f) * c.point[0] + Math.sin(f) * c.point[1], Math.cos(f) * c.point[1] - Math.sin(f) * c.point[0]], d = [p[0] - g.L[0], p[1] - g.L[1]], w = [g.D[0] - g.L[0], g.D[1] - g.L[1]], ds = Math.abs(c.slide_mm_s) * dt;
        q.work_nJ += c.friction_mN * ds * 1e3; q.peak_mN = Math.max(q.peak_mN, c.normalForce_mN);
        if (c.part === 'locking_face') { const s = d[0] * g.u[0] + d[1] * g.u[1]; q.locking = [Math.min(q.locking[0], s), Math.max(q.locking[1], s)]; q.slide_lock += ds; }
        else if (c.part === 'impulse_face') { const s = (d[0] * w[0] + d[1] * w[1]) / Math.hypot(...w); q.slope = [Math.min(q.slope[0], s), Math.max(q.slope[1], s)]; q.slide_slope += ds; } else q.slide_plane += ds;
      }
      const ev = sim.events.splice(0), beats = []; for (const e of ev) { if (e.kind === 'jewel_strikes_notch') beats.push({ stone: e.stone, first: e }); const b = beats.at(-1); if (!b) continue; if (e.kind === 'unlock') b.unlock ??= e; if (e.kind === 'drop') b.drop ??= e; if (e.kind === 'lock') b.lock ??= e; if (e.kind === 'impulse_starts') b.impulse ??= e; if (e.kind === 'bank') b.pin ??= e; }
      const a = sim.state.amplitude_deg; out.push({ swing: r(a, 1), beats: beats.filter(b => b.lock).map(b => { const ms = (b.lock.t - b.first.t) * 1e3, dr = (b.drop.t - b.first.t) * 1e3, M = v => P.beat.lift_angle / 2 / Math.sin(W0 * v / 2e3), eff = 2 * a * Math.sin(W0 * ms / 2e3); return { leaves: b.stone, first_to_last_ms: r(ms), first_to_letting_go_ms: r(dr), first_to_fork_on_its_pin_ms: b.pin ? r((b.pin.t - b.first.t) * 1e3) : null, turned_until_fork_on_its_pin_deg: b.pin ? r(2 * a * Math.sin(W0 * (b.pin.t - b.first.t) / 2), 1) : null, rule_ms: r(2e3 / W0 * Math.asin(P.beat.lift_angle / 2 / a)), machine_would_print: r(M(ms), 1), lift_that_would_read_true: r(eff, 1), first_nJ: r(b.first.energy_J * 1e9, 1), middle_nJ: r((b.impulse?.energy_J ?? 0) * 1e9, 1), last_nJ: r(b.lock.energy_J * 1e9, 1) }; }),
        stones: Object.fromEntries(Object.entries(S).map(([k, q]) => { const len = Math.max(0, q.locking[1] - q.locking[0]) + Math.max(0, q.slope[1] - q.slope[0]), slide = q.slide_lock + q.slide_slope + q.slide_plane; return [k, { locking_face_mm: q.locking.map(v => r(v, 4)), slope_mm: q.slope.map(v => r(v, 4)), strip_mm2: r(len * thick, 4), slide_mm: { lock: r(q.slide_lock), slope: r(q.slide_slope), on_the_tooth: r(q.slide_plane), all: r(slide) }, metres_a_day: r(slide * DAY * F0 / 1e3, 1), rubbed_away_nJ_per_beat: r(q.work_nJ, 1), J_per_mm2_per_day: r(q.work_nJ * 1e-9 * DAY * F0 / (len * thick), 2), peak_mN: r(q.peak_mN, 1) }]; })) });
    }
    const m = o => o.beats[0], turn = 15 * (out.at(-1).stones.entry.slide_mm.all + out.at(-1).stones.exit.slide_mm.all);
    return { rows: out, slide_per_turn_of_the_wheel_mm: r(turn, 1), says: `First sound to last: ${out.map(o => `${m(o).first_to_last_ms} ms at ${o.swing}`).join(', ')}. A timing machine set to 44 would print ${out.map(o => m(o).machine_would_print).join(', ')}.` };
  } },
  one_tooth: { cost: 8, rows: ['which-stone-gets-the-drop'], run() {
    const sim = watch({ set: { gravity: DIAL } }); sim.reset(290); sim.events.length = 0; const log = []; let beat = 0; const N = esc.escape_wheel.teeth, pitch = 2 * Math.PI / N, ang = stones => stones.map(s => Math.atan2(s.L[1] - esc.C_ep[1], s.L[0]) - Math.PI / 2), aS = ang([lock(0), lock(1)]);
    for (let i = 0; i < 9000; i++) { sim.step(1e-3); for (const e of sim.events.splice(0)) if (e.kind === 'lock') { beat++; const k = Math.round((aS[e.stone === 'exit' ? 1 : 0] - sim.state.psi) / pitch); log.push({ beat, stone: e.stone, tooth: ((k % N) + N) % N }); } }
    const mark = log[2].tooth, own = log.filter(q => q.tooth === mark), gaps = own.slice(1).map((q, i) => ({ from: own[i].stone, to: q.stone, beats: q.beat - own[i].beat }));
    return { marked_tooth: mark, stops: own, gaps, says: `One marked tooth: ${gaps.map(g => `${g.from} to ${g.to} ${g.beats} beats`).join(', ')}.` };
  } },
  friction: { cost: 45, rows: ['brown-is-iron'], run() {
    const rows = [0.05, 0.12, 0.2].map(mu => { const sim = watch({ params: clone(p => { p.escapement.friction_ruby_steel = mu; }), set: { gravity: DIAL } }), v = sim.settle({ seconds: 3 }); return { friction: mu, swing: r(v.amplitude_deg, 1), rate: r(v.rate_s_per_day, 1), state: sim.state.broken?.kind ?? null }; });
    return { rows, says: `Swing dial up at full wind: ${rows.map(q => `${q.swing} degrees at friction ${q.friction}`).join(', ')}.` };
  } },
  pins: { cost: 170, rows: ['loose-pins'], run() {
    const now = P.hairspring.pin_gap, gaps = [0, now, 0.03, 0.06], S = [200, 240, 270, 300], base = {}, out = [];
    const table = gaps.map(g => { const { s, tab } = wire({ pinGap_mm: g }, [0, 0, 0]); let a1 = NaN; if (g) for (let th = 0.2; th < 90; th += 0.2) if (s.solve(th * D).pin_side) { a1 = th; break; } let a2 = NaN; if (g) for (let th = -0.2; th > -90; th -= 0.2) if (s.solve(th * D).pin_side) { a2 = -th; break; } return { g, s, tab, a1, a2, l: s.pins.length_to_stud_m, L: s.length_m }; });
    const torque = {};
    for (const q of table) { const sim = watch({ spring: compileSpring(q.tab, q.s), set: { gravity: DIAL } }); for (const A of S) { torque[A] ??= hold(sim, A); const v = again(sim, A, torque[A], 3); const f = free(q.tab, A); base[A] ??= [v.rate_s_per_day, f];
      out.push({ gap_mm: q.g, swing: A, loss_running_watch: r(base[A][0] - v.rate_s_per_day, 1), loss_spring_alone: r(base[A][1] - f, 1), one_over_swing_rule: q.g ? r(DAY * 2 / Math.PI * (q.a1 + q.a2) / 2 * (q.l / q.L) / A, 1) : 0 }); } }
    const f = (g, A) => out.find(q => q.gap_mm === g && q.swing === A);
    // Where does the spring end? Closed pins against no pins, same wire: the length that would have to be cut off to gain as much.
    const wireMm = table[0].s.thickness_m * 1e3, open = wire({ freeSprung: true, thickness_mm: wireMm }, [0, 0, 0]), ends = [15, 30, table[0].l / table[0].s.stud.reduce((p, c) => Math.hypot(p, c)) / D, 90].map(deg => { const { s, tab } = wire({ pinGap_mm: 0, stud_past_pins: deg, thickness_mm: wireMm }, [0, 0, 0]), a = free(open.tab, 270), b = free(tab, 270), T = (1 + a / DAY) / (1 + b / DAY), l = s.pins.length_to_stud_m; return { pins_to_stud_deg: r(deg, 1), pins_to_stud_mm: r(l * 1e3, 2), gain_s_per_day: r(b - a, 1), spring_goes_on_past_the_pins_by: r(1 - s.length_m * (1 - T * T) / l) }; });
    const turn = d => free(wire({ pinGap_mm: 0, index_deg: d }, [0, 0, 0]).tab, 270), index = { model: r((turn(1) - turn(-1)) / 2, 1), if_the_spring_ended_at_the_pins: r(DAY / 2 * esc_arc() / (table[0].L * 1e3), 1) };
    return { pins_to_stud_mm: r(table[1].l * 1e3, 2), spring_mm: r(table[1].L * 1e3, 1), touches_at_deg: table.slice(1).map(q => ({ gap_mm: q.g, one_way: r(q.a1, 1), other_way: r(q.a2, 1) })), rows: out, where_the_spring_ends: ends, one_degree_of_index_s_per_day: index, says: `Play of ${now} mm, as the watch has it, costs ${S.map(A => `${f(now, A).loss_running_watch} s/day at ${A}`).join(', ')}. Play of 0.03 mm costs ${S.map(A => `${f(0.03, A).loss_running_watch} s/day at ${A}`).join(', ')}. One over the swing would turn the first into ${r(f(0.03, 200).loss_running_watch * 200 / 300, 1)} at 300.` };
  } },
  book_sum: { cost: 1, rows: ['loose-pins'], run() {
    // One example in three books: 226 mm of spring to the pins, 7 mm more to the stud, the wire meets a pin at 20 degrees, swing 300. Loss in s/day against pins closed.
    const L = 226, l = 7, a1 = 20, c = L / (L + l), T0 = 2 * Math.PI, loss = T => DAY * (T / T0 - 1) / (T / T0);
    const motion = A => { const off = a1 * (1 - c), R = A - off, t2 = Math.acos((a1 - off) / R), v = Math.sqrt(R * R - (a1 - off) ** 2); return loss(4 * (Math.atan2(a1 * Math.sqrt(c), v) / Math.sqrt(c) + t2)); };   // the push has no step in it: soft up to 20 degrees, then stiffer from where it is
    const step = A => { const v = Math.sqrt(c * (A * A - a1 * a1)), R = Math.hypot(a1, v); return DAY * (4 * (Math.asin(a1 / A) / Math.sqrt(c) + Math.acos(a1 / R)) / T0 - 1); };   // Defossez's first way: the push jumps to that of the short spring when the wire meets the pin
    const x = a1 / 300, first = DAY * ((1 - l / L / 2 * (1 - 2 / Math.PI * (Math.asin(x) + x * Math.sqrt(1 - x * x)))) / Math.sqrt(c) - 1);
    return { printed: { Grossmann_1912: 159.63, Keelhoff_as_Defossez_quotes_him: 86, Defossez_1952: 0.2 }, equation_of_motion: [180, 240, 270, 300].map(A => ({ swing: A, loss: r(motion(A), 1) })), push_that_jumps_at_the_pin: r(step(300), 2), first_order_from_the_long_spring: r(first, 1), says: `The same example, printed answers 159.63, 86 and 0.2 s/day. The equation of motion gives ${r(motion(300), 1)}. A push that jumps at the pin gives ${r(step(300), 2)}, first order from the long spring ${r(first, 1)}.` };
  } },
  collet: { cost: 60, rows: ['hidden-in-pendant-down', 'spring-undoes-poise', 'poise-it-running'], run() {
    // the spring alone (no pins, no escapement), its own weight, four hanging positions; the inner end moved round the collet
    const S = [140, 150, 160, 164, 170, 180, 200, 220, 250, 270, 300], sets = [];
    for (const [id, base] of [['free', { freeSprung: true }], ['no_pins', { freeSprung: true }], ['pins', {}]]) for (let f = 0; f < 360; f += id === 'free' ? 15 : 360) {
      const s = makeHairspring(P, id === 'free' ? { ...base, pinningAngle_deg: f, recut: true } : base), g0 = s.table({ thetaMax: 350 * D, n: 81 }), tabs = Object.fromEntries(Object.entries(HANG).map(([k, g]) => [k, s.table({ thetaMax: 350 * D, n: 81, gravity: g })]));
      sets.push({ id, between_ends_deg: id === 'free' ? f : null, rows: S.map(A => { const z = free(g0, A), v = Object.fromEntries(Object.entries(tabs).map(([k, tb]) => [k, r(free(tb, A) - z)])), three = [v.crown_up, v.twelve_up, v.six_up], four = [...three, v.crown_down], sp = q => Math.max(...q) - Math.min(...q); return { swing: A, ...v, spread_of_the_judged_three: r(sp(three)), spread_of_all_four: r(sp(four)) }; }) });
    }
    const pick = A => { const q = sets.filter(s => s.id === 'free').map(s => ({ f: s.between_ends_deg, ...s.rows.find(o => o.swing === A) })).sort((a, b) => a.spread_of_the_judged_three - b.spread_of_the_judged_three); return { swing: A, best: q[0], worst: q.at(-1) }; };
    // what a heavy spot would have to weigh to do the same: first harmonic of the four rates over the heavy spot's own effect
    const looks = id => { const s = sets.find(q => q.id === id); return s.rows.map(o => ({ swing: o.swing, spring_looks_like_ug_cm: Math.abs(oneUg(o.swing)) < 0.02 ? null : r(Math.hypot((o.crown_up - o.crown_down) / 2, (o.twelve_up - o.six_up) / 2) / Math.abs(oneUg(o.swing)), 2) })); };
    const least = (id, lo, hi) => { const s = sets.find(q => q.id === id); let a = 0, b = 0, n = 0; for (const o of s.rows) if (o.swing >= lo && o.swing <= hi) { const j = oneUg(o.swing); a += j * (o.crown_up - o.crown_down) / 2; b += j * (o.twelve_up - o.six_up) / 2; n += j * j; } return Math.hypot(a / n, b / n); };
    // a man poises by rates: he takes the first harmonic at one swing, or its change between two, for a heavy spot and files it away
    const harm = (id, A) => { const o = sets.find(q => q.id === id).rows.find(q => q.swing === A); return [(o.crown_up - o.crown_down) / 2, (o.twelve_up - o.six_up) / 2]; };
    const files = id => ({ at_one_swing: S.filter(A => Math.abs(oneUg(A)) > 0.02).map(A => ({ swing: A, false_spot_ug_cm: r(Math.hypot(...harm(id, A)) / Math.abs(oneUg(A)), 1) })), from_160_and_220: r(Math.hypot(harm(id, 160)[0] - harm(id, 220)[0], harm(id, 160)[1] - harm(id, 220)[1]) / Math.abs(oneUg(160) - oneUg(220)), 1), from_150_and_300: r(Math.hypot(harm(id, 150)[0] - harm(id, 300)[0], harm(id, 150)[1] - harm(id, 300)[1]) / Math.abs(oneUg(150) - oneUg(300)), 1) });
    const mark = least('no_pins', 150, 300), chance = b => mark >= 2 * b ? 1 : 0.5 + Math.asin(mark / (2 * b)) / Math.PI;
    return { sets, judged: [200, 270].map(pick), one_ug_cm_is: S.map(A => ({ swing: A, s_per_day: r(oneUg(A), 4) })), spring_as_a_heavy_spot: { no_pins: looks('no_pins'), pins: looks('pins'), least_squares_150_to_300: { no_pins: r(mark, 2), pins: r(least('pins', 150, 300), 2) } }, poised_by_rates: { no_pins: files('no_pins'), pins: files('pins') }, mark_that_would_give_80_in_100: { over_the_balance: 1.62, with_1_5_ug_cm: 2.43 }, chance_that_the_spring_makes_it_worse: { poised_to_1_5_ug_cm: r(chance(1.5), 2), poised_to_1: r(chance(1), 2), poised_to_3: r(chance(3), 2) },
      says: `Read like a heavy spot, the spring's own weight looks like ${mark.toFixed(2)} ug cm. A balance poised to 1.5 ug cm then ends up worse ${(100 * chance(1.5)).toFixed(0)} times in a hundred.` };
  } },
  split: { cost: 65, rows: ['spring-weight-zero', 'flat-spring-never-solved'], run() {
    // Whose weight is it? Move the inner end round the collet in eight steps, outer end and pins where they are. What stays put is the stud's part, what turns along is the collet's.
    const S = [20, 100, 150, 156, 160, 164, 168, 174, 200, 220, 270, 300, 322, 328, 334, 340], out = [];
    for (const [id, o] of [['as the watch has it', {}], ['play 0.03 mm', { pinGap_mm: 0.03 }], ['no pins', { freeSprung: true }]]) {
      const v = [0, 1, 2, 3, 4, 5, 6, 7].map(k => { const f = k * 45, s = makeHairspring(P, { ...o, pinningAngle_deg: f, recut: true }), t = g => s.table({ thetaMax: 350 * D, n: 81, gravity: g }), T = [UP, DOWN, TWELVE, SIX].map(t); return { f, xy: S.map(A => { const [u, d, w, x] = T.map(q => free(q, A)); return [(d - u) / 2, (w - x) / 2]; }) }; });
      const parts = S.map((A, i) => { const st = [0, 1].map(c => v.reduce((p, q) => p + q.xy[i][c], 0) / 8), U = v.reduce((p, q) => { const a = -q.f * D, x = q.xy[i][0] - st[0], y = q.xy[i][1] - st[1]; return [p[0] + (x * Math.cos(a) + y * Math.sin(a)) / 8, p[1] + (y * Math.cos(a) - x * Math.sin(a)) / 8]; }, [0, 0]); return { swing: A, stud: Math.hypot(...st), U }; });
      const ref = parts.find(q => q.swing === 220).U, n = Math.hypot(...ref), along = parts.map(q => (q.U[0] * ref[0] + q.U[1] * ref[1]) / n);
      out.push({ spring: id, stud_part: parts.map(q => ({ swing: q.swing, s_per_day: r(q.stud, 2) })), collet_part: parts.map((q, i) => ({ swing: q.swing, along: r(along[i], 2), across: r(Math.sqrt(Math.max(0, q.U[0] ** 2 + q.U[1] ** 2 - along[i] ** 2)), 2) })), collet_part_is_zero_at: cross(S, along).map(q => r(q, 1)) });
    }
    const t = q => { const w = q.stud_part.filter(o => o.swing >= 100).map(o => o.s_per_day); return `${q.spring}: the collet's part is zero at ${q.collet_part_is_zero_at.join(' and ')}, the stud's part is ${Math.min(...w)} to ${Math.max(...w)} s/day from 100 to 340 degrees`; };
    return { cases: out, says: out.map(t).join('; ') + '.' };
  } },
  phillips: { cost: 1, rows: ['phillips-misfit'], run() {
    // Phillips 1866, p. 331: largest difference between hanging positions (s/day) at a total arc (degrees). The poise curve is scaled on each clock's first row.
    const clocks = { I: [[270, 234], [440, 3], [480, 32.2]], II: [[270, 361], [440, 12], [455, 73]], III: [[260, 532.8], [440, 42], [470, 165]], IV: [[360, 138.1], [440, 6.3], [475, 57.3]], V: [[195, 122.7], [440, 3.3], [530, 122.4]] }, f = arc => J1(arc / 2 * D) / (arc / 2 * D); let deep = 0; for (let a = 440; a <= 720; a += 1) deep = Math.max(deep, Math.abs(f(a)));
    const rows = Object.entries(clocks).map(([k, [a, , c]]) => { const need = c[1] / a[1], most = deep / Math.abs(f(a[0])); let arc = null; for (let x = 440; x < 620 && arc === null; x += 1) if (Math.abs(f(x)) / Math.abs(f(a[0])) >= need) arc = x; let slip = null; for (let d = 0; d < 260 && slip === null; d += 1) { let hi = 0; for (let y = Math.max(440, c[0] - d); y <= c[0] + d; y++) hi = Math.max(hi, Math.abs(f(y))); if (hi / Math.abs(f(Math.min(439, a[0] + d))) >= need) slip = d; }   // both arcs may be misread, each by up to d
      return { clock: k, arc: c[0], both_arcs_would_have_to_be_misread_by: slip, measured: c[1], poise_says: r(a[1] * Math.abs(f(c[0]) / f(a[0])), 1), most_poise_can_do_at_any_arc: r(a[1] * most, 1), arc_that_would_fit: arc }; });
    return { rows, says: rows.map(q => `${q.clock}: measured ${q.measured}, a heavy spot can give at most ${q.most_poise_can_do_at_any_arc} at any large arc, or both arcs were misread by ${q.both_arcs_would_have_to_be_misread_by} degrees`).join('; ') };
  } },
  stops: { cost: 40, rows: ['stopped-on-the-finger'], run() {
    // Where does a dying watch stand? The balance is damped so heavily that it creeps, let go just outside the notch with a tooth on its lock,
    // and followed until it rests. Then only pushes count, not swing. Push of the barrel and stiffness of the hairspring are stepped.
    const rows = [], start = Math.abs(esc.angles_deg.theta_first_touch ?? 23) + 0.7;
    for (const [k, list] of [[1, [0.1, 0.3, 0.5, 0.7, 0.8, 0.9, 1, 1.1, 1.2, 1.5, 2, 3]], [2, [0.6, 1.2, 1.8, 2.4, 4]], [0.5, [0.15, 0.3, 0.45, 0.6, 1]]]) for (const q of list) {
      const sim = watch({ params: clone(o => { o.mainspring.torque_half_turn_let_down_max *= q; }), spring: stiff(k), opt: { spring_loss_factor: 3 }, set: { gravity: DIAL } }); sim.reset(start); sim.events.length = 0;
      let drops = 0, last = 0, still = 0, n = 0; while (n < 4000 && still < 150) { sim.step(1e-3); n++; for (const e of sim.events.splice(0)) if (e.kind === 'drop') { drops++; last = n; } still = n > 1000 && n - last > 300 && Math.abs(sim.state.omega) < 2e-3 ? still + 1 : 0; }
      const c = sim.state.contact; rows.push({ push_of_sheet: q, hairspring_stiffness: k, push_over_stiffness: r(q / k, 2), stands_on: c.part === 'locking_face' ? 'lock' : 'slope', face: c.part, stone: c.stone, teeth_let_go: drops, balance_deg: r(sim.state.theta / D, 1), lever_deg: r(sim.state.phi / D, 2) });
    }
    const by = rows.slice().sort((x, y) => x.push_over_stiffness - y.push_over_stiffness), slope = by.filter(o => o.stands_on === 'slope').at(-1).push_over_stiffness, on = by.find(o => o.stands_on === 'lock').push_over_stiffness;
    return { released_from_deg: r(start, 1), rows: by, says: `Only push over stiffness counts. Up to ${slope} of the healthy ratio the tooth stands on the slope, from ${on} on it stands on the lock. The healthy watch, fully wound, is 1.` };
  } },
  bent_and_back: { cost: 30, rows: ['bent-spring-keeps-gaining'], run() {
    // Bend the outer coil as a visitor does, put it back, and see whether this wire remembers. Then: how little would the wire have to change?
    const rows = []; for (const [name, g] of [['dial up', DIAL], ['crown up', UP]]) { const sim = watch({ set: { gravity: g } }), t = hold(sim, 270), at270 = () => r(again(sim, 270, t, 3).rate_s_per_day, 3), q = { position: name, before: at270() }; for (const mm of [0.05, 0.15]) { sim.set({ springBend_mm: mm }); q[`bent_${mm}_mm`] = at270(); } sim.set({ springBend_mm: 0 }); q.put_back = at270(); rows.push(q); }
    const h = P.hairspring.thickness * 1e6, need = s => { const k = 2 * s / DAY; return { s_per_day: s, stiffer_percent: r(k * 100, 4), thicker_nm: r(h * k / 3, 2) }; };
    return { swing: 270, rows, gain_needs: [1, 2.3, 10, 12].map(need), says: `Put back, the watch is within ${r(Math.max(...rows.map(q => Math.abs(q.put_back - q.before))), 3)} s/day of where it was: this wire does not remember. To gain 10 s/day a wire must grow ${need(10).stiffer_percent} percent stiffer, as much as ${need(10).thicker_nm} millionths of a millimetre of thickness.` };
  } },
  backwards: { cost: 12, rows: ['back-turned-hands-steal-oil'], run() {
    const sim = watch({ params: clone(p => { p.mainspring.torque_half_turn_let_down_max *= -0.1; }), opt: { train_efficiency: 1 }, set: { gravity: DIAL } }), met = {}; sim.reset(270); sim.events.length = 0;
    for (let i = 0; i < 20000; i++) { const c = sim.step(2e-4).contact; if (c.stone) { const k = `${c.stone} ${c.part}`; met[k] = (met[k] ?? 0) + 1; } }
    const fwd = watch({ set: { gravity: DIAL } }), usual = {}; fwd.reset(290); for (let i = 0; i < 20000; i++) { const c = fwd.step(2e-4).contact; if (c.stone) { const k = `${c.stone} ${c.part}`; usual[k] = (usual[k] ?? 0) + 1; } }
    return { pushed_backwards: met, running: usual, events: sim.events.slice(0, 12).map(e => ({ t: r(e.t, 4), kind: e.kind, stone: e.stone, part: e.part })), swing: r(sim.state.amplitude_deg, 1), broken: sim.state.broken?.kind ?? null, says: `Pushed backwards the tooth rests on ${Object.entries(met).sort((a, b) => b[1] - a[1])[0][0]}, a face it touches ${usual[Object.entries(met).sort((a, b) => b[1] - a[1])[0][0]] ?? 0} times in the same time when running.` };
  } },
};
const esc_arc = () => (P.hairspring.outer_arc_radius?.v ?? P.hairspring.outer_arc_radius) * D;       // mm of wire for one degree of index
function stiff(k) { const s = perfectSpring(P); if (k !== 1) for (const a of ['tq', 'k', 'V']) s[a] = s[a].map(v => v * k); return s; }

// ---- share the jobs over four threads -----------------------------------------------------------------------------------------
if (!isMainThread) parentPort.on('message', id => { const t0 = performance.now(); let out; try { out = jobs[id].run(); } catch (e) { out = { failed: String(e.stack ?? e) }; } parentPort.postMessage({ id, out: { rows_of_frontier: jobs[id].rows, seconds: r((performance.now() - t0) / 1e3, 1), ...out } }); });
else {
  const t0 = performance.now(), only = arg('only', null)?.split(','), queue = Object.keys(jobs).filter(k => !only || only.includes(k)).sort((a, b) => jobs[b].cost - jobs[a].cost), got = {};
  const hash = f => createHash('sha256').update(readFileSync(at(f))).digest('hex').slice(0, 12), file = at('build/frontier_runs.json');
  const LIMIT = 100e3;                                               // ms a job may take before it is given up and said to have failed
  await Promise.all(Array.from({ length: Math.min(4, queue.length) }, () => new Promise(ok => {
    let w, id, clock; const next = () => { id = queue.shift(); if (!id) { w.terminate(); return ok(); } clock = setTimeout(() => done({ rows_of_frontier: jobs[id].rows, failed: `not finished in ${LIMIT / 1e3} s` }, true), LIMIT); w.postMessage(id); };
    const done = (out, dead) => { clearTimeout(clock); got[id] = out; console.log(`${id} (${out.seconds ?? '-'} s): ${out.failed ?? out.says}`); if (dead) { w.removeAllListeners(); w.terminate(); start(); } next(); };
    const start = () => { w = new Worker(fileURLToPath(import.meta.url), { workerData: { root: ROOT } }); w.on('message', m => done(m.out, false)); w.on('error', e => done({ rows_of_frontier: jobs[id].rows, failed: String(e) }, true)); };
    start(); next();
  })));
  const old = only && existsSync(file) ? JSON.parse(readFileSync(file)).jobs : {};
  const made_with = { 'engine/engine.js': hash('engine/engine.js'), 'engine/hairspring.js': hash('engine/hairspring.js'), 'build/params.json': hash('build/params.json'), 'build/geometry.json': hash('build/geometry.json') };
  for (const k in got) got[k].made_with = made_with;
  writeFileSync(file, JSON.stringify({ about: 'node analysis/frontier_runs.mjs. What the model says to the claims in frontier.jsonl. Everything here is computed, no watch was measured. made_with: first 12 signs of the SHA-256 of the files used.', jobs: Object.fromEntries(Object.keys(jobs).filter(k => got[k] ?? old[k]).map(k => [k, got[k] ?? old[k]])) }, null, 1) + '\n');
  console.log(`${((performance.now() - t0) / 1e3).toFixed(0)} s`);
}
