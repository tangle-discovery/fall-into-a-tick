#!/usr/bin/env node
// The watch run in node. Prints tables and writes build/run_<table>.json.
//   node engine/run.mjs --table positions|winding|isochronism|efficiency|tick|failures|all [--amplitude 270]
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createEngine, perfectSpring } from './engine.js';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), BUILD = path.join(ROOT, 'build');
const read = f => JSON.parse(fs.readFileSync(path.join(BUILD, f)));
const params = read('params.json'), geometry = read('geometry.json');
const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i < 0 ? d : process.argv[i + 1]; };
const g = 9.80665;
// CONTRIBUTING.md: dial up is gravity along +z
export const POSITIONS = { CH: ['dial up', [0, 0, g]], FH: ['dial down', [0, 0, -g]], '3H': ['crown up', [-g, 0, 0]], '6H': ['6 up', [0, -g, 0]], '9H': ['crown down', [g, 0, 0]], '12H': ['12 up', [0, g, 0]] };
const make = (set = {}, opt = {}) => createEngine(params, geometry, { ...opt, set: { trainRipple: false, ...set } });   // tables on the mean push of the train
const out = (name, rows) => { fs.writeFileSync(path.join(BUILD, `run_${name}.json`), JSON.stringify(rows, null, 1) + '\n'); return rows; };
const r1 = (x, n = 1) => Number.isFinite(x) ? x.toFixed(n) : '-';
const table = (title, head, rows) => { console.log('\n' + title); const w = head.map((h, i) => Math.max(h.length, ...rows.map(r => String(r[i]).length))); const line = r => r.map((c, i) => String(c).padStart(w[i])).join('  '); console.log(line(head)); rows.forEach(r => console.log(line(r))); };
const turnsAt = (sim, hours) => sim.info.fullTurns - Math.max(0.5, hours / sim.info.hoursPerTurn);      // hours run since a full wind; ETA reads the first torque half a turn down
const run = (set, opt) => { const s = make(set, opt), r = s.settle(); return { ...r, broken: s.state.broken, sim: s }; };
const slim = ({ sim, ...r }) => r;

const jobs = {
  positions() {
    const rows = [];
    for (const [h, tag] of [[0, 'full (half a turn down)'], [24, 'after 24 h']]) for (const [k, [name, grav]] of Object.entries(POSITIONS)) {
      const s0 = make(); rows.push({ position: k, name, wind: tag, hours: h, ...slim(run({ gravity: grav, windTurns: turnsAt(s0, h) })) });
    }
    table('Six positions. A timing machine cannot see the balance, only hear it, so it prints another amplitude: hold THAT one against a bench', ['wind', 'position', '', 'rate s/day', 'true amplitude', 'machine prints', 'beat error ms', ''], rows.map(r => [r.wind, r.position, r.name, r1(r.rate_s_per_day), r1(r.amplitude_deg, 0), r1(r.machine.amplitude_deg, 0), r1(r.machine.beat_error_ms, 2), r.broken?.kind ?? '']));
    const at = (h, k) => rows.find(r => r.hours === h && r.position === k).machine.amplitude_deg;
    console.log(`ETA's limits, as its machine reads them: at most 320 dial up at full wind, here ${r1(at(0, 'CH'), 0)}; at least 180 with 6 up after 24 h, here ${r1(at(24, '6H'), 0)}`);
    return rows;
  },
  winding() {
    const rows = [], s0 = make();
    for (const h of [0, 6, 12, 18, 24, 30, 36, 42, 46]) for (const k of ['CH', '6H']) rows.push({ hours: h, position: k, ...slim(run({ gravity: POSITIONS[k][1], windTurns: turnsAt(s0, h) })) });
    table('Amplitude against winding', ['hours', 'position', 'barrel N mm', 'true amplitude', 'machine prints', 'rate s/day'], rows.map(r => [r.hours, r.position, r1(r.barrel_torque_Nmm, 2), r1(r.amplitude_deg, 0), r1(r.machine.amplitude_deg, 0), r1(r.rate_s_per_day)]));
    return rows;
  },
  isochronism() {                                                   // same watch, dial up, the train given more or less
    const rows = [], perfect = perfectSpring(params);
    for (const e of [0.3, 0.38, 0.47, 0.58, 0.72]) {
      const a = run({ gravity: POSITIONS.CH[1] }, { train_efficiency: e, spring: perfect }), b = run({ gravity: POSITIONS.CH[1] }, { train_efficiency: e });
      rows.push({ train_efficiency: e, amplitude_deg: b.amplitude_deg, rate_escapement_alone: a.rate_s_per_day, rate_real_spring: b.rate_s_per_day, rate_spring_alone: b.rate_s_per_day - a.rate_s_per_day });
    }
    table('Rate against amplitude, dial up, s/day', ['amplitude deg', 'escapement alone', 'with the real spring', 'difference: the spring'], rows.map(r => [r1(r.amplitude_deg, 0), r1(r.rate_escapement_alone, 2), r1(r.rate_real_spring, 2), r1(r.rate_spring_alone, 2)]));
    return rows;
  },
  efficiency() {
    const rows = [], beats = 20;
    for (const k of ['CH', '6H']) {
      const { sim } = run({ gravity: POSITIONS[k][1] }); sim.clearLog(); sim.step(beats * 0.5 / sim.settings.freq);   // whole swings, lying and hanging
      const L = sim.loss, nJ = x => x / beats * 1e9, useful = L.air + L.pivot + L.pivot_oil + L.wire, atWheel = L.given - L.train;
      rows.push({ position: k, amplitude_deg: sim.readout().amplitude_deg, barrel_gives: nJ(L.given), train: nJ(L.train), blows: nJ(L.impact), slide_entry: nJ(L.entry), slide_exit: nJ(L.exit), jewel: nJ(L.jewel), lever_pivots: nJ(L.lever_pivot), balance_air: nJ(L.air), balance_pivots: nJ(L.pivot), pivot_oil: nJ(L.pivot_oil), wire: nJ(L.wire),
        train_efficiency: atWheel / L.given, lever_efficiency: useful / atWheel, whole_efficiency: useful / L.given });
    }
    table('Where one beat\'s energy goes, nJ', ['', ...rows.map(r => r.position)], Object.keys(rows[0]).slice(1).map(k => [k, ...rows.map(r => r1(r[k], k.includes('efficiency') ? 3 : 1))]));
    return rows;
  },
  failures() {                                                      // what goes wrong, and what the machine says about it
    const both = (k, d) => ({ [k === 'mm' ? 'stoneShift' : 'drawShift']: { ['entry_' + k]: d, ['exit_' + k]: d } }), CH = POSITIONS.CH[1], knock = (gs, ms) => s => {
      // the worst way for this lever: towards the middle, while the balance is away
      s.step(0.35); while (Math.abs(s.state.theta) < 2.2) s.step(0.002); s.shock({ g: gs, ms, direction: [s.state.phi > 0 ? 1 : -1, 0, 0] });
    }, rows = [];
    const cases = [
      ['as it should be', {}], ['stones 0.03 mm too far in', both('mm', -0.03)], ['stones 0.05 mm too far in', both('mm', -0.05)], ['stones 0.06 mm too far in', both('mm', -0.06)],
      ['mainspring a third stronger', { springStrength: 1.33 }, null, 335], ['mainspring half again as strong', { springStrength: 1.5 }, null, 335],
      ['no draw', both('deg', -13)], ['no draw, a knock of 100 g for 2 ms', both('deg', -13), knock(100, 2)], ['locking faces lean the wrong way by 9 deg', both('deg', -22)],
      ['stones dry, friction 0.30', { stoneFriction: 0.30 }], ['stones dry, friction 0.46', { stoneFriction: 0.46 }], ['45 h run, 46 to go down', { windTurns: 0.25 }, null, 150],
      ['hairspring bent 0.25 mm in the middle', { springBend_mm: { at: 0.7, mm: 0.25 } }], ['hairspring bent 0.3 mm in the middle', { springBend_mm: { at: 0.7, mm: 0.3 } }],
      ['a knock of 20 g for 2 ms', {}, knock(20, 2)], ['a knock of 100 g for 2 ms', {}, knock(100, 2)], ['the same, guard pin gone', { guardPin: false }, knock(100, 2)], ['the same, horns gone', { horns: false }, knock(100, 2)],
      ['dropped on wood, 3000 g for 0.3 ms', {}, knock(3000, 0.3)],
    ];
    for (const [what, set, act, start = 312] of cases) {
      const s = make({ gravity: CH, ...set }, { amplitude: start }); let first = null; if (act) act(s);
      for (let i = 0; i < 100; i++) { s.step(0.1); if (s.state.broken && !first) first = { ...s.state.broken, after_s: s.state.t }; if (first && first.kind !== 'coils_touch' && first.kind !== 'rebanking') break; }
      const stays = !first || first.kind === 'coils_touch', r = stays && !act ? s.settle({ start: s.state.amplitude_deg, seconds: 3 }) : s.readout(), n = k => s.events.filter(e => e.kind === k).length;
      rows.push({ what, set, amplitude_deg: r.amplitude_deg, rate_s_per_day: first && ['no_lock', 'overbanked', 'stopped'].includes(first.kind) ? null : r.rate_s_per_day, broken: first, guard_pin: n('guard_pin'), rebank: n('rebank'), overbank: n('overbank'), nudges: s.info.nudges });
      console.error(what, r1(r.amplitude_deg, 0), first?.kind ?? 'runs');
    }
    table('What goes wrong. Dial up, full wind, ten seconds', ['', 'swing deg', 'rate s/day', 'state.broken', 'after s'], rows.map(r => [r.what, r1(r.amplitude_deg, 0), r1(r.rate_s_per_day, 0), r.broken?.kind ?? (r.rebank ? 'strikes the fork now and then' : 'runs'), r.broken ? r1(r.broken.after_s) : '']));
    const said = new Map(rows.filter(r => r.broken).map(r => [r.broken.kind, r.broken.why])); for (const [k, w] of said) console.log(`${k}: ${w}`);
    return rows;
  },
  tick() {                                                          // one full tick, every contact, one row a microsecond
    const { sim } = run({ gravity: POSITIONS.CH[1] }), dt = 1e-6; sim.events.length = 0;
    let guard = 0; while (sim.state.contact.phase === 'locked' && guard++ < 1e4 && sim.state.jewelContact.side === null) sim.step(1e-4);
    // that was a tick to find the time; wait for the next one and start 1 ms before it
    const strike = sim.events.filter(e => e.kind === 'jewel_strikes_notch').pop().t; sim.step(0.03); sim.events.length = 0;
    const next = strike + 0.5 / sim.settings.freq; sim.step(next - 0.001 - sim.state.t);
    const rows = [], cols = ['t_us', 'theta', 'omega', 'phi', 'phiDot', 'psi', 'psiDot', 'phase', 'stone', 'part', 'x', 'y', 'N_mN', 'slide_mm_s', 'jewel_side', 'jx', 'jy', 'jewel_N_mN'], t0 = sim.state.t;
    const n = Math.round(0.014 / dt), e6 = x => x === null ? null : +x.toPrecision(7);
    for (let i = 0; i <= n; i++) { const s = sim.state, c = s.contact, j = s.jewelContact; rows.push([Math.round((s.t - t0) * 1e6), ...[s.theta, s.omega, s.phi, s.phiDot, s.psi, s.psiDot].map(e6), c.phase, c.stone, c.part, ...(c.point ?? [null, null]).map(e6), e6(c.normalForce_mN), e6(c.slide_mm_s), j.side, ...(j.point ?? [null, null]).map(e6), e6(j.normalForce_mN)]); sim.step(dt); }
    const ev = sim.events.map(e => ({ ...e, t_us: (e.t - t0) * 1e6 }));
    table('One tick', ['us', 'what', 'stone', 'part', 'speed mm/s', 'nJ'], ev.filter(e => e.energy_J > 2e-10 || e.kind === 'unlock' || e.kind === 'drop').map(e => [r1(e.t_us, 1), e.kind, e.stone, e.part ?? '', r1(e.speed * 1e3, 1), r1(e.energy_J * 1e9, 1)]));
    return { columns: cols, events: ev, rows };
  },
};
const want = arg('table', 'all'), names = want === 'all' ? Object.keys(jobs) : want.split(',');
for (const n of names) {
  if (!jobs[n]) { console.error(`no table '${n}'. There are: ${Object.keys(jobs).join(', ')}, all`); process.exit(1); }
  const d = jobs[n](); if (n === 'tick') fs.writeFileSync(path.join(BUILD, 'run_tick.json'), JSON.stringify(d) + '\n'); else out(n, d);
}
