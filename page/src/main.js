// Fall into a tick. The visitor falls into a running watch; size and time are the same number.
// Order of arrival: the still picture (html), then engine, paper and the picture's own balance frames, then the live watch behind it.
import { createEngine } from '#engine';
import { createFall, depthOf, pace, paceNow, smooth } from './fall.js';
import { createView } from './view.js';
import { createPlate } from './plate.js';
import { createDeep } from './deep.js';
import { createTape } from './tape.js';
import { createSound, mic } from './sound.js';
import { createFree } from './free.js';
import { createTouch, makeParts } from './touch.js';
import { createScene, probe } from './scene.js';
import { printRoll } from './roll.js';
import { createLines } from './lines.js';
import { createBlade } from './blade.js';
import { createVoice, plain } from './voice.js';
import { createForce } from './force.js';
import { createMoments } from './moments.js';
import evidence from './evidence.json';

const $ = id => document.getElementById(id), hash = Object.fromEntries(new URLSearchParams(location.hash.slice(1))), clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const { params, geometry, spring, past, layout, stones, plate: plateMeta, sheets, deep: deepMeta } = globalThis.WATCH, perf = globalThis.PERF = { boot: Math.round(performance.now()) };
const frozen = 't' in hash || 'land' in hash, beat = 3600 / params.beat.beats_per_hour, stage = $('stage');

// ---- the watch, running
// core.e is the engine; with the fork taken out another one runs in its place, a balance alone, and the clock goes on from where it was
const core = { e: createEngine(params, geometry, { amplitude: past.amplitude }), base: 0, state: null }, sim = { get state() { return core.state || core.e.state; }, get events() { return core.e.events; }, get train() { return core.e.train; }, get info() { return core.e.info; }, step: dt => core.e.step(dt), set: s => core.e.set(s), shock: o => core.e.shock(o), twist: v => core.e.twist(v), readout: o => core.e.readout(o) };
const swap = escapement => { const s = sim.state, t = s.t, held = { train: { ...s.train }, psi: s.psi, phi: s.phi }; core.e = createEngine(params, geometry, { amplitude: Math.max(2, s.amplitude_deg), escapement, set: structuredClone(controls) }); core.base = t; const q = core.e.state; core.state = Object.create(q, { t: { get: () => q.t + core.base }, ...(escapement ? {} : { train: { value: held.train }, psi: { value: held.psi }, phi: { value: held.phi } }) }); };
const spin = { crown: 0, hands: (() => { const n = new Date(), h = n.getHours() % 12 + n.getMinutes() / 60 + n.getSeconds() / 3600; return (h - 10 - 9.6 / 60) * 2 * Math.PI; })(), pull: 0 };
const controls = { ...past.start, gravity: [0, 0, -9.80665], oilYears: 0, springBend_mm: 0, poise: { ug_cm: 0, angle: 0 }, indexDeg: 0, stoneShift: { entry_mm: 0, exit_mm: 0 }, temperature: 20, guardPin: true, horns: true, springStrength: 1, pressure_hPa: 1013.25, pinGap_mm: .011, pinningShift_deg: 0 };
let shapes = (() => { const b = Uint8Array.from(atob(spring.q), c => c.charCodeAt(0)); return { ...spring, data: Float32Array.from(new Int16Array(b.buffer), v => v / 6000) }; })();
let lastEntry = null, lastLanding = null, lastBeat = -1; const drained = [];
function advance(dt) { let left = Math.min(dt, .25); while (left > 1e-12) { const h = Math.min(left, 1 / 60); sim.step(Math.max(h, 1e-7)); left -= h; } }
function drain() { drained.length = 0; for (const e of sim.events) drained.push(e); sim.events.length = 0; for (const e of drained) { e.t += core.base;
    if (e.kind === 'lock' && e.stone === 'entry' && !(e.t - lastLanding < beat)) { lastLanding = e.t; e.landing = true; }
    if (e.kind !== 'jewel_strikes_notch' || e.t - lastBeat < beat * .4) continue; lastBeat = e.t; e.beat = true; if (e.stone === 'entry') lastEntry = e.t; } return drained; }
let landed = false;                                    // on the stone the tooth lands first; only then does its unlocking count
const next = d => { if (d < .9) landed = false; else if (d > .985 && lastLanding != null && sim.state.t - lastLanding < .002 && sim.state.t - lastLanding > .0005) landed = true; return { landing: lastLanding, unlocking: lastEntry, period: 2 * beat, falling: d > .45 && !landed }; };
if (hash.set) Object.assign(controls, JSON.parse(hash.set)); sim.set(structuredClone(controls)); 
const early = [], keep = () => { for (const e of drain()) early.push(e); };
while (lastBeat < 0 && sim.state.t < 2) { advance(1 / 60); keep(); }

const view = createView({ layout, stones, geometry, sim }), fall = createFall(+(hash.depth || 0)), tape = createTape($('tape'), { beat, soft: true }), sound = createSound(), free = createFree();
const plate = createPlate({ canvas: $('beat'), img: document.querySelector('#poster img'), meta: plateMeta, sheets });
const deep = createDeep({ canvas: $('deep'), meta: deepMeta, sheets });

// ---- the watch that runs ahead, and what it prints
const signed = (x, n = 0) => (x > 0 ? '+' : x < 0 ? '\u2212' : '') + Math.abs(x).toFixed(n);
let worker = null; try { worker = new Worker(URL.createObjectURL(new Blob([__WORKER__], { type: 'text/javascript' }))); } catch { /* the main engine still answers, only slower */ }
let job = 0, dirty = 0, told = '', was = null, now3 = null;
// what a timing machine prints: rate, swing, beat error. Its swing is worked out from the noises and is not the true one
let lift = 44; const told_ = M => M.amplitude_deg * lift / M.lift_angle_deg;
const result = (r, p) => { const f = (x, q, n) => signed(x, n) + (q === undefined || signed(q, n) === signed(x, n) ? '' : `, was ${signed(q, n)}`), M = r.machine, P = p?.machine, d = told_(M).toFixed(0), e = P && told_(P).toFixed(0); return `${f(M.rate_s_per_day, P?.rate_s_per_day)} s/day   ${d}\u00b0${e && e !== d ? `, was ${e}\u00b0` : ''}   ${M.beat_error_ms.toFixed(1)} ms`; };
if (worker) worker.onmessage = e => { const r = e.data; if (r.shape) { if (r.n === job) shapes = r.shape; return; } if (r.id !== job) return; if (!r.broken && !r.weak) { tape.type((told ? told + '   ' : '') + result(r, was), true); now3 = r; } else if (r.weak) tape.type((told ? told + '   ' : '') + 'too weak, I shall stop', true); };
const ask = () => { job++; was = now3; if (job > 1) worker?.postMessage({ shape: { bend: controls.springBend_mm, index: controls.indexDeg, gap: controls.pinGap_mm, pinning: controls.pinningShift_deg, temperature: controls.temperature, gravity: controls.gravity }, n: job, params }); worker?.postMessage({ id: job, params, geometry, set: structuredClone(controls), amplitude: sim.state.amplitude_deg }); };

// ---- what a hand can do
const PHASE = { unlocking: 'The stone draws back. I wait.', impulse: 'I push.', drop: 'Nothing holds me.', free: 'Nothing holds me.', locked: 'I lean on the stone.' };
const watch = globalThis.ONE_TICK = {
  sim, controls, tape, lines: () => lines, view, fall, spin, perf, free, layout, rest: [geometry.escapement.stones.entry.psi_rest_bank, geometry.escapement.stones.exit.psi_rest_bank], get live() { return live; }, turning: false,
  changed(text) { sim.set(structuredClone(controls)); dirty = performance.now(); told = text; tape.type(text); },
  turn(dx, dy, dt) { if (view.aim && view.L < 110) { view.aim.swing = clamp(view.aim.swing - dx / 160, -1.4, 1.4); view.aim.nod = clamp(view.aim.nod - dy / 200, -.9, .9); return; } if (view.L < 14) { view.look = clamp(view.look - dx / 300, -1.2, 1.2); return; } view.held = watch.turning = true; view.turnBy(dx, dy, dt); if (Math.abs(view.tilt) > 1.2) guide.did('turn'); },
  letGo() { if (view.held) view.release(); },
  click(n) { first(); if (view.L < 14) return void (view.look = clamp(view.look + n * .12, -1.2, 1.2)); view.goTo(view.home?.tilt ?? view.tilt, (view.home?.yaw ?? view.yaw) + n * Math.PI / 4); },
  roll(n) { first(); view.goTo((view.home?.tilt ?? Math.round(view.tilt / (Math.PI / 2)) * Math.PI / 2) + n * Math.PI / 2, view.home?.yaw); },
  look(f) { f.look(view.W, view.H, x => { if (deep.on && deep.alpha > .9) x.drawImage($('deep'), 0, 0, view.W, view.H); else if (shown === 'live') x.drawImage($('gl'), 0, 0, view.W, view.H); else if (plate.meta) { const q = plate.frame(view.W, view.H); x.drawImage(document.querySelector('#poster img'), q.x, q.y, q.w, q.h); } }); },
  invite: () => false,
  introduced: () => (touched && fall.d > .03) || (frozen && fall.d > .02),
  reserved() { const e = $('say'); return e.textContent ? [{ x: e.offsetLeft - 6, y: e.offsetTop - 6, w: e.offsetWidth + 12, h: e.offsetHeight + 12 }] : []; },
  hidden: p => shown === 'live' && live.hides(p),
  phaseLine: () => { const l = view.landing; return l && l.since < 0 && l.since > -.0012 ? 'I am coming down.' : l && l.since >= 0 && l.since < .0009 ? 'Here.' : PHASE[sim.state.contact?.phase] || ''; },
};
// ---- taken apart, cut, and asked. A watch in pieces is let down first, so it stands still until everything is home
const blade = createBlade({ view }), voice = createVoice({ say: (t, s) => tape.say(t, s, true) }), apart = { id: null, x: 0, n: 0, held: false, left: 0 }; let asking = null;
const under = (x, y) => shown === 'live' ? live.M.under(view.ray(x, y)) : null, kindOf = id => live.M.parts.get(id)?.kind || id;
Object.assign(watch, {
  busy: () => watch.turning || apart.x > 0 || view.held, blade, apart, voice,
  touch(x, y) { const h = under(x, y); if (!h) return; if (live.M.parts.get(h.id)?.sub === 'bench') return void (/holder|bench|mat/.test(h.id) && watch.knock()); if (handles.find(p => p.id === kindOf(h.id))?.tap?.()) return; guide.did('touch'); const v = voice.speak(kindOf(h.id)); live.M.show(h.id); asking = { id: h.id, point: h.point, t: 0, spoke: !!v }; },
  grip(x, y) { const h = under(x, y); if (!h || live.M.parts.get(h.id)?.sub === 'bench') return null; live.M.show(h.id); asking = null; const kind = kindOf(h.id); if (LOOSE[kind] && view.L < 30) { const l = loose[kind] ||= { x: 0, goal: 0 }; tape.type(l.x > .5 ? 'put it back' : plain(kind), true); return { id: h.id, x: 0, loose: l, kind, was: l.x }; } const n = Math.max(0, live.M.need(h.id).length - 1); navigator.vibrate?.(8); if (apart.x === 0) { apart.id = h.id; apart.n = n; } tape.type(`${plain(kindOf(h.id))}   ${n ? n + ' must leave first' : 'nothing holds me'}`, true); return { id: h.id, x: 0, from: apart.x }; },
  pull(g) { if (g.loose) { g.loose.x = g.loose.goal = g.was > .5 ? 1 - g.x : g.x; return; } apart.held = true; apart.want = Math.max(g.x, 0); },
  stay(g, dt) { if (g.done) return; if (STAYS[kindOf(g.id)]?.(dt, !g.on) === false) g.done = true; g.on = true; staying = true; },
  release(g) { staying = false; if (g?.loose) { const l = g.loose, out = l.x > .5; l.goal = out ? 1 : 0; live.M.show(null); if (out !== !!l.out) { l.out = out; LOOSE[g.kind](out); } return; } force.held = false; apart.held = false; apart.want = 0; if (!apart.x) live.M.show(null); },
});
// two pieces that a fingertip can lift out alone, once you are close enough: the guard pin, and the fork with all that rides on it
let staying = false; const loose = {}, LOOSE = { guard_pin: out => { controls.guardPin = !out; watch.changed(out ? 'guard pin out' : 'guard pin in'); }, pallet_fork: out => { swap(!out); tape.type(out ? 'the balance swings alone' : 'the fork is in'); moments.did(out ? 'forkOut' : 'forkIn'); if (!out) dirty = performance.now(); } };
const LEVER = () => [...live.M.parts].filter(([, p]) => p.moves === 'lever').map(([id]) => id), loosen = dt => { for (const k in loose) { const l = loose[k]; if (l.x !== l.goal) { l.x += (l.goal - l.x) * (1 - Math.exp(-dt * 8)); if (Math.abs(l.x - l.goal) < 1e-3) l.x = l.goal; } if (l.x !== l.was) { l.was = l.x; for (const id of k === 'guard_pin' ? [k] : LEVER()) live.M.pull?.(id, l.x, k === 'guard_pin' ? [2.2, 1.2, 0] : [-1.5, 1, 9]); } } };
// the crown: across the stem winds it or sets the hands, along the stem pulls it out and pushes it in
let slip = 0; watch.crown = (along, across) => { guide.did('crown'); const out = watch.crownAt ? along > -24 : along > 24; if (out !== !!spin.pull) { spin.pull = out ? 1 : 0; tape.type(out ? 'crown out' : 'crown in', true); } if (Math.abs(across) < .01) return; const a = across / 34; if (spin.pull) { spin.hands -= a * .9167; const m = ((spin.hands / (2 * Math.PI) + 10.16) % 12 + 12) % 12; tape.type(`${Math.floor(m) || 12}:${String(Math.floor(m % 1 * 60)).padStart(2, '0')}`, true); return; }
  if (a < 0) { if (Math.floor(slip / .5236) !== Math.floor((slip -= a) / .5236)) sound.play('other', .12, 1); return; } const o = controls.windTurns, full = sim.info.fullTurns || 9, tooth = Math.floor(spin.crown * 13 / 6.2832); spin.crown += a; if (Math.floor(spin.crown * 13 / 6.2832) !== tooth) sound.play('bank', .3, .8); controls.windTurns = clamp(o + a * 13 / 56 / (2 * Math.PI) * 6, 0, full); watch.changed(controls.windTurns >= full ? 'wound full' : 'wound to ' + controls.windTurns.toFixed(1) + ' turns'); };
// a knock on the holder is a knock on the watch
watch.knock = () => { sim.shock({ g: 100, ms: 2, direction: [sim.state.phi > 0 ? 1 : -1, 0, 0] }); moments.did('knock'); sound.play('other', .9, .25); tape.type('a knock, 100 g'); };
const moments = createMoments({ controls, sim, say: (t, s) => tape.say(t, s), watch });
const force = createForce({ stage, svg: $('lines'), sim, view, layout, geometry }), STAYS = {}; for (const k of ['mainspring', 'barrel', 'barrel_cover', 'barrel_arbor', 'bridle', 'ratchet_wheel', 'screw_ratchet_wheel']) STAYS[k] = () => { force.held = true; guide.did('force'); };
const lifted = { apart: 0, cut: 0 }, takeApart = dt => { if (!live?.ready || (!apart.held && !apart.x)) return; const w = apart.held ? apart.want : 0, was = apart.x; apart.x = apart.held ? w + (was - w) * Math.exp(-dt * 14) : Math.max(0, was - dt / (1.1 + apart.n * .035)); if (apart.x === was) return; const gone = live.M.apart(apart.x, apart.id) || []; lifted.apart = smooth(0, .16, apart.x);
  if (apart.x > .5) guide.did('pull'); if (gone.length !== apart.left) { apart.left = gone.length; tape.type(apart.x > 0 ? (gone.length > apart.n ? `${plain(kindOf(apart.id))} is free` : `${gone.length} of ${apart.n + 1} out`) : 'all home', true); } if (gone.some?.(g => kindOf(g) === 'mainspring')) apart.springOut = true; if (apart.x === 0) { if (apart.springOut) { apart.springOut = false; const n = controls.springStrength = controls.springStrength === 1 ? 1.102 : controls.springStrength > 1 ? .55 : 1; watch.changed(n > 1 ? 'the spring of June 2010 is in' : n < 1 ? 'a tired spring is in' : 'the spring of 2012 is in'); moments.did('fitted'); } apart.id = null; live.M.show(null); } };
// one fine line from the part that speaks to its first word on the paper
const thread = document.createElementNS('http://www.w3.org/2000/svg', 'path'); thread.style.opacity = 0; $('lines').append(thread); const ring = document.createElementNS('http://www.w3.org/2000/svg', 'circle'); ring.setAttribute('class', 'spark'); ring.setAttribute('r', 3); $('lines').append(ring);
const answer = dt => { if (!asking || !live?.ready) { if (thread.style.opacity !== '0') thread.style.opacity = 0; ring.style.opacity = 0; return; } asking.t += dt; const a = asking.spoke ? tape.anchor() : null, p = view.project(asking.point);
  if (asking.t > 14 || (asking.t > 2.5 && !a) || Math.abs(fall.v) > .02 || view.held || apart.x > 0) { asking = null; live.M.show(null); return; } ring.setAttribute('cx', p.x); ring.setAttribute('cy', p.y); ring.style.opacity = .9; if (!a) return; thread.setAttribute('d', `M${p.x.toFixed(1)} ${p.y.toFixed(1)}L${a.x.toFixed(1)} ${(stage.clientHeight + $('where').offsetHeight + a.y).toFixed(1)}`); thread.style.opacity = asking.t > 11 ? 0 : .85; };
// where nearer leads: down to the ruby, unless the blade is in or the watch lies on its back; then to what is under the fingers
function aim(d) { if (d < .012 && fall.v <= 0) { if (view.aim && !blade.held) { view.aim = null; fall.max = 1; } } if (d > .03 || fall.v <= .004 || view.aim || !live?.ready) return; const cut = blade.s !== null && live.cut, over = view.turned.w, z = 1 - 2 * (view.turned.x ** 2 + view.turned.y ** 2); void over; if (!cut && z > .3) return;
  const f = touch.finger || [view.W / 2, view.H / 2], h = live.M.under(view.ray(...f)), bench = h && live.M.parts.get(h.id)?.sub === 'bench', inv = view.group.clone().invert(), at = h && !bench ? h.point.clone() : cut ? blade.n.clone().multiplyScalar(blade.s) : view.camera.position.clone().set(0, 0, -3), up = view.camera.up.clone().set(0, 0, 1).transformDirection(inv); if (cut) at.addScaledVector(blade.n, blade.s - at.dot(blade.n));
  view.aim = { at, dir: cut ? blade.n.clone().multiplyScalar(.9).addScaledVector(blade.up, .42).normalize() : view.camera.position.clone().applyMatrix4(inv).sub(at).normalize(), up, swing: 0, nod: 0 }; fall.max = depthOf(1.6); }
watch.aim = aim;
let stood = 'dial down', settled = true, asked = 0;
function stand(dt, now) { const on = view.stepTurn(dt); watch.turning = on; if (!on && settled) return; controls.gravity = view.gravity(); if (on) { settled = false; if (now - asked > 90) { asked = now; sim.set({ gravity: controls.gravity }); } return; } settled = true; const n = view.stopName(); if (n !== stood || n === 'leaning') { stood = n; watch.changed(n); } else sim.set({ gravity: controls.gravity }); }
// One line in the dark above the bench says what a hand can do here, one thing at a time, and never again once it has been done
const coarse = matchMedia('(pointer:coarse)').matches, INVITE = coarse ? 'Pinch, and fall.' : 'Scroll, and fall.', ASK = [['fall', INVITE], ['touch', 'Touch a part. It answers.'], ['turn', 'Drag, and turn me over.'], ['pull', 'Hold a part until it lights, then pull.'], ['blade', 'Draw the blade across me.'], ['crown', 'Wind me by the crown, or pull it out.'], ['force', 'Keep a finger on the big steel wheel.']];
const done = new Set(), guide = { t: 0, quiet: 0, next: 0, did(k) { done.add(k); guide.quiet = 0; }, step(dt, d) { if (frozen) return; if (touched || d > .01) say(''); const idle = d < .03 && !touch.mode && !watch.busy() && !force.on && !asking; guide.quiet = idle ? guide.quiet + dt : 0; guide.t += dt; if (guide.quiet < (done.size ? 4 : 10) || guide.t < 13) return;
  const left = ASK.filter(a => a[0] !== 'fall' && !done.has(a[0])).concat(done.has('fall') ? [] : [ASK[0]]); if (!left.length) return; guide.t = 0; tape.say(left[guide.next++ % left.length][1]); } };
// the invitation stands in the dark above the bench
const say = (() => { let is = '', e = $('say'); return t => { if (t === is) return; is = t; e.style.opacity = 0; setTimeout(() => { if (is !== t) return; e.textContent = t; e.style.opacity = t ? 1 : 0; }, e.textContent ? 500 : 0); }; })();
let touched = false, fell = !!+(hash.depth || 0); const first = () => { sound.start(); if (!touched) say(''); touched = true; guide.quiet = 0; };
const handles = makeParts({ layout, watch, view }); for (const p of handles) if (p.hold) STAYS[p.id] = p.hold;
const touch = createTouch({ stage, fall, parts: handles, watch, view, free, blade, onFirst: first });
// the machine must be told how far the balance turns between two noises, the lift angle. Slide the paper sideways to tell it another
const setLift = dx => { lift = clamp(lift + dx / 16, 34, 60); tape.type(`lift ${lift.toFixed(0)}\u00b0` + (now3 ? `   printed ${told_(now3.machine).toFixed(0)}\u00b0, true ${now3.true_deg.toFixed(0)}\u00b0` : ''), true); };
printRoll({ setLift, machine: $('machine'), tape: $('tape'), roll: $('roll'), evidence, onFirst: first });

// what the ground does under you when the tooth lands: the stone shakes with the sound of that one knock, as strong as the engine says
const felt = []; function knock(ev, d) {
  for (const e of ev) if (e.landing) felt.push(e); while (felt.length > 4) felt.shift(); view.jolt = d > .7 ? .0021 * smooth(.7, .95, d) * clamp(mic(felt, sim.state.t), -1.6, 1.6) : 0;
  const l = felt[felt.length - 1], q = d > .55 ? view.tooth() : null, s = sim.state.contact; view.landing = l ? { energy_J: l.energy_J, since: sim.state.t - l.t < .3 ? sim.state.t - l.t : sim.state.t - l.t - 2 * beat, gap: q ? q.h : 1, tooth: q && [...q.at, layout.halfWheel], planes: q && view.toothPlanes(q), lies: s?.stone === 'entry' && s.part === 'locking_face' } : null; }

// ---- what the paper says in words: the fourteen lines, and what broke, in the engine's own sentence
const lines = createLines({ controls, sim, say: tape.say, swing: () => now3 ? `Printed ${told_(now3.machine).toFixed(0)}\u00b0, true ${now3.true_deg.toFixed(0)}\u00b0. Slide the paper: I count with ${lift.toFixed(0)}` : '' }); let broke = null, glow = false;
function speak(dt, d, ev) { if (!touched) return; const b = sim.state.broken; if (b?.kind !== broke) { broke = b?.kind || null; if (b?.why) tape.say(b.why.split('. ').slice(0, 2).join('. ').replace(/\.?$/, '.')); } if (!glow && d > .985 && view.landing?.since >= 0 && view.landing.since < .0006) { glow = true; tape.say('No light is born here. The glow is my sound.'); }
  lines.step(dt, d, view.landing, ev); moments.step(dt, d, watch.k || 1, staying); }

// ---- the one line on the machine's front: where you are and what a second is worth there
const dur = s => { const w = (n, u) => `${n} ${u}`; return s < 1.05 ? 'a second' : s < 90 ? w(s.toFixed(s < 9.95 ? 1 : 0), 's') : s < 5400 ? w((s / 60).toFixed(0), 'min') : w((s / 3600).toFixed(1), 'h'); };
let line = ''; const where = d => { const L = view.L, s = `Your eye is ${L >= 1 ? L.toFixed(L < 9.95 ? 1 : 0) + ' mm' : (L * 1000).toFixed(0) + ' \u00b5m'} away. A second takes ${dur(1 / pace(d))}.`; if (s !== line) $('where').textContent = line = s; };

// ---- the live watch, made behind the picture
const canvas = $('gl'); let live = null, soft = false, shown = 'plate', scale = 0, maxScale = 1, fit = true;
const breathe = () => new Promise(r => requestAnimationFrame(() => setTimeout(r, soft ? 30 : 0)));
const load = async () => { const gpu = probe(); perf.gpu = gpu; soft = 'soft' in hash ? hash.soft === '1' : /swiftshader|llvmpipe|software/i.test(gpu) || !gpu; await breathe(); if (!gpu) return; live = await createScene({ canvas, soft, still: frozen, layout, sim, controls, view, blade, spin, springShapes: () => shapes, perf, breathe }); perf.ready = Math.round(performance.now()); fit = true; if (frozen) { if (+(hash.depth || 0) > .85 && hash.fathom !== '0') await live.wake(true); } else setTimeout(() => live.wake(), 1500); };
function size() {
  const w = stage.clientWidth, h = stage.clientHeight, tall = innerWidth <= innerHeight; view.shape(w, h, tall); plate.pick(tall); plate.size(w, h); deep.pick(tall); deep.size(w, h); tape.resize(); maxScale = Math.min(2, devicePixelRatio || 1); if (!scale) scale = Math.min(maxScale, Math.sqrt((soft ? 9e4 : 7e5) / (w * h)));
  if (live) live.size(w, h, hash.px ? +hash.px : scale);
}
let last = 0, frames = 0, ema = 0, lastScale = 0;
function frame(now) {
  requestAnimationFrame(frame); if (fit) { fit = false; size(); } const real = Math.min(.5, (now - last) / 1000 || .016); last = now;
  if (!live?.ready && fall.d > .035 && fall.d < .93) { if (fell && fall.d > .5) fall.v = 0; else { fall.d = .035; fall.v = 0; } }                                       // wait at the edge until there is somewhere to fall
  const d = fall.step(real), k = paceNow(d, sim.state.t, next(d)) * (1 - smooth(.02, .14, apart.x)); watch.k = k; stand(Math.min(real, .1), now); takeApart(Math.min(real, .1)); if (live?.ready) loosen(Math.min(real, .1)); if (controls.temperature > 20 && !staying) { const t = controls.temperature = Math.max(20, controls.temperature - real * (moments.said.has('warm') ? 1.2 : .05)); if (t === 20) watch.changed('20 \u00b0C'); }
  advance(real * k); const ev = drain(); tape.feed(ev); sound.feed(ev, sim.state.t, k, d, sim.state.contact); knock(ev, d); speak(real, d, ev); tape.step(Math.min(real, .25), sim.state.t, k, d); tape.draw();
  aim(d); view.place(d); const useLive = !!live?.ready, stand_in = view.L < .1 && deep.ready() && !(live?.under100() && live.fathom()) ? smooth(.074, .05, view.L) : 0;
  deep.draw(stand_in, view.L < .1 ? view.toe() : null, view.landing, view.jolt);
  if (stand_in >= 1) { if (live) live.still = true; }
  else if (useLive) { live.place(d); live.cut = blade.step(real, live.M); lifted.cut += ((live.cut ? .36 : 0) - lifted.cut) * (1 - Math.exp(-real * 6)); if (Math.abs(lifted.cut) < 1e-4) lifted.cut = 0; view.raise = Math.max(lifted.apart, lifted.cut); if (live.cut) guide.did('blade'); draw(now); if (shown !== 'live' && (soft && !touched ? rest.seen > 1 : ++useLiveFor > 1)) { shown = 'live'; canvas.classList.add('live'); perf.live ??= Math.round(now); } }
  else if (shown === 'live') { shown = 'plate'; useLiveFor = 0; canvas.classList.remove('live'); }
  if (shown !== 'live' || now - (perf.live || 0) < 900) { plate.draw(sim.state); const z = `scale(${(1 + d * 5).toFixed(4)})`; if (!live?.ready && z !== zoom) $('zoom').style.transform = zoom = z; }
  if (live?.ready && zoom) $('zoom').style.transform = zoom = '';
  touch.step(real); answer(real); force.step(real); guide.step(real, d); where(d);
  if (dirty && now - dirty > 350) { dirty = 0; ask(); }
  if (!frames) { perf.first = Math.round(now); if (!hash.depth) say(INVITE); setTimeout(ask, 2500); if (!hash.plate) setTimeout(load, 250); }
  if (d > .06 && !fell) { fell = true; guide.did('fall'); } frames++; perf.frames = frames; if (frames > 3) { ema = ema ? ema * .85 + real * 1000 * .15 : real * 1000; perf.ms = Math.round(ema); if (useLive && stand_in < 1) tune(now); }
}
let useLiveFor = 0, zoom = '';
// Without a graphics card: while anything but the balance moves the picture is coarse; as soon as the eye rests it is drawn once, sharp, and
// from then on only the patch in which the balance swings is drawn again.
const rest = { key: '', n: 0, on: false, full: true, seen: 0, fast: 0, budget: 5e4, lit: null };
function draw(now) {
  if (!soft || hash.px) return void live.paint(); rest.fast ||= scale; const c = view.camera, k = [...c.matrixWorld.elements, ...view.group.elements, c.fov, apart.x, blade.s, spin.crown, spin.pull, spin.hands, controls.indexDeg, view.yaw, ...Object.values(loose).map(l => l.x)].map(x => +(+x).toPrecision(5)).join(); rest.n = k === rest.key ? rest.n + 1 : 0; rest.key = k;
  const on = rest.n >= 2; if (on !== rest.on) { rest.on = on; rest.full = true; rest.seen = 0; } const lit = asking?.id || apart.id || null; if (lit !== rest.lit) { rest.lit = lit; rest.full = true; }
  const r = live.movers(), s = on ? clamp(Math.sqrt(rest.budget / (r.w * r.h)), rest.fast, Math.min(1.25, maxScale)) : rest.fast; if (Math.abs(s - scale) > (on && scale > rest.fast * 1.05 ? .12 : .01)) { scale = s; rest.full = true; live.size(view.W, view.H, s); }
  live.paint(on && !rest.full ? r : null); rest.seen++; if (rest.full) { rest.full = false; rest.skip = 3; } perf.scale = scale; perf.rest = on; void now;
}
// a graphics card aims at 60 a second, software at six or so while falling
function tune(now) {
  if (hash.px || now - lastScale < (soft ? 1300 : 700)) return; if (soft) { if (rest.skip > 0) { rest.skip--; ema = 0; return; } if (rest.on) { if (ema > 260) rest.budget = Math.max(1e4, rest.budget * .7); else if (ema < 110) rest.budget = Math.min(4e5, rest.budget * 1.4); } else rest.fast = ema > 240 ? Math.max(.24, rest.fast * .8) : ema < 90 ? Math.min(1, rest.fast * 1.25) : rest.fast; lastScale = now; ema = 0; return; }
  let s = scale; if (ema > 40) s = Math.max(.5, scale * clamp(Math.sqrt(28 / ema), .6, .92)); else if (ema < 19) s = Math.min(maxScale, scale * 1.2); lastScale = now; perf.scale = s; if (Math.abs(s - scale) > .01) { scale = s; fit = true; ema = 0; }
}
addEventListener('resize', () => { fit = true; });

// ---- a still that can be repeated: the watch brought to t seconds after an entry stone starts to unlock, with the paper as it would
// have printed on the way. #depth=1&t=0.004, and #set={...} for the engine, #tilt=90&yaw=0 in degrees for the turn in the hand.
watch.still = async (D, t, o = {}) => {
  const k = pace(D); while (lastEntry == null || lastLanding == null || sim.state.t < 1.2) { advance(1 / 240); tape.feed(drain()); }
  let go = ('land' in hash ? lastLanding : lastEntry) + t; while (go - Math.min(60 * k, 8) < sim.state.t) go += 2 * beat; const lead = Math.min(60 * k, go - sim.state.t);
  while (sim.state.t < go - lead - 1e-9) { advance(Math.min(1 / 240, go - lead - sim.state.t)); tape.feed(drain()); }
  tape.step(0, sim.state.t, k); if (!o.noTape) { const n = 900; for (let i = 0; i < n; i++) { advance(lead / n); { const e = drain(); tape.feed(e); knock(e, D); } tape.step(60 / n, sim.state.t, k, D); tape.draw(); } } else { for (let i = 0; i < 40; i++) { advance(lead / 40); const e = drain(); knock(e, D); } } knock([], D);
  if (o.path) view.at = (await import('./fall.js')).makePath(o.path(view.path), view.portrait); fall.d = D; if (o.tilt) view.tilt = o.tilt; if (o.yaw) view.yaw = o.yaw; controls.gravity = view.gravity(); view.shape(view.W, view.H, view.portrait);
  view.place(D); live.place(D); if (o.cut != null) blade.s = o.cut; if (o.apart) { const [x, id] = String(o.apart).split(','); apart.id = id || null; apart.x = +x; apart.n = id ? live.M.need(id).length - 1 : live.M.parts.size; live.M.apart(+x, id || null); if (id) live.M.show(id); }
  for (let i = 0; i < 6; i++) live.cut = blade.step(.5, live.M); if (live.cut || apart.x) { view.raise = apart.x ? 1 : .36; view.place(D); live.place(D); live.cut = blade.step(.5, live.M); } for (let i = 0; i < (live.under100() ? o.keep || 8 : 1); i++) live.paint(); shown = 'live'; canvas.classList.add('live'); watch.look(free); where(D); for (let i = 0; i < 4; i++) touch.step(.4); if (D < .02 && !o.touch && !o.apart && o.cut == null) say(INVITE); if (o.touch) { const p = live.M.where(o.touch); asking = { id: o.touch, point: view.camera.position.clone().set(p.x ?? p[0], p.y ?? p[1], p.z ?? p[2]), t: 1, spoke: true }; live.M.show(o.touch); live.paint(); voice.speak(kindOf(o.touch)); for (let i = 0; i < 150; i++) tape.step(.03, sim.state.t, k, D); tape.draw(); answer(.1); } if (o.force) { force.held = true; for (let i = 0; i < 60; i++) force.step(.1); } tape.draw();
  Object.assign(perf, { calls: live.renderer.info.render.calls, triangles: live.renderer.info.render.triangles }); document.documentElement.dataset.ready = '1';
};
document.fonts.load('12px Routed').catch(() => {}).then(() => { size(); fit = false; if (!frozen || !(+hash.depth)) tape.past(past.beats.map(b => b + lastBeat - sim.state.t), sim.state.t);
  if (frozen) load().then(() => { scale = +(hash.px || Math.min(1.5, maxScale)); size(); return watch.still(+(hash.depth || 0), +(hash.land ?? hash.t), { tilt: +(hash.tilt || 0) * Math.PI / 180, yaw: +(hash.yaw || 0) * Math.PI / 180, ...(hash.cut ? { cut: +hash.cut } : {}), apart: hash.apart, touch: hash.touch, force: hash.force }); }); else requestAnimationFrame(frame); });
