// What answers to a finger. Each part is touched at the scale where a hand that size could reach it, says its name and one
// line beside itself, and changes the engine through sim.set(). No other controls exist.
import { Vector3 } from 'three';

const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), sgn = (x, n = 0) => (x > 0 ? '+' : x < 0 ? '\u2212' : '') + Math.abs(x).toFixed(n);

// near/far: the eye distances (mm) between which the part answers. at(w): anchor in the movement frame. px: reach of a finger.
export function makeParts({ layout, watch, view }) {
  const L = layout, p = L.positions, B = p.balance, V = (x, y, z) => new Vector3(x, y, z), c = watch.controls, deg = Math.PI / 180;
  const away = Math.atan2(B[1] - p.pallet[1], B[0] - p.pallet[0]);
  return [
    { id: 'crown', name: 'Crown', first: 1, near: 30, far: 260, px: 40, at: () => V(24.5 + watch.spin.pull * .78, 0, -.4), line: () => watch.spin.pull ? 'I set the hands now.' : `${c.windTurns.toFixed(1)} turns wound. Turn me, or pull me out.`,
      down: () => { watch.crownAt = watch.spin.pull; }, drag: (dx, dy, tx, ty) => { const a = view.project(V(20, 0, -.4)), b = view.project(V(26, 0, -.4)), l = Math.hypot(b.x - a.x, b.y - a.y) || 1, ox = (b.x - a.x) / l, oy = (b.y - a.y) / l; watch.crown(tx * ox + ty * oy, dx * oy - dy * ox); } },
    { id: 'regulator_index', name: 'Index', first: 2, near: 6, far: 260, px: 30, at: () => { const a = L.indexTip + c.indexDeg * deg; return V(B[0] + L.indexR * .96 * Math.cos(a), B[1] + L.indexR * .96 * Math.sin(a), L.zIndex); }, line: () => c.indexDeg ? `${sgn(c.indexDeg, 1)}\u00b0 toward ${c.indexDeg > 0 ? 'fast' : 'slow'}.` : 'Push me. I shorten the spring.',
      drag: (dx) => { c.indexDeg = clamp(c.indexDeg + dx / 40, -12, 12); watch.changed('index ' + sgn(c.indexDeg, 1) + '\u00b0'); } },
    { id: 'balance_wheel', name: 'Rim', first: 3, near: 1.2, far: 60, px: 34, at: () => { const a = away + .5, r = L.rimR - .3; return V(B[0] + r * Math.cos(a), B[1] + r * Math.sin(a), L.zRim + .3); }, line: () => watch.sim.state.broken?.kind === 'stopped' ? 'Give me a twist.' : c.poise.ug_cm ? `${c.poise.ug_cm.toFixed(0)} \u00b5g cm heavy here.` : 'Put a grain of weight on me.',
      hold: (dt, first) => { if (first) { c.poise.angle = away + .5 - watch.sim.state.theta; if (c.poise.ug_cm > 4) { c.poise.ug_cm = 0; watch.changed('rim clean'); return false; } } c.poise.ug_cm = clamp(c.poise.ug_cm + dt * 9, 0, 120); watch.changed('weight on the rim, ' + c.poise.ug_cm.toFixed(0) + ' \u00b5g cm'); }, tap: () => { if (watch.sim.state.broken?.kind !== 'stopped') return false; watch.sim.twist(14); watch.tape.type('a twist'); return true; } },
    { id: 'regulator_pin_1', name: 'Pins', first: 4, near: 1.2, far: 40, px: 24, at: () => { const a = L.pinAt[1] + c.indexDeg * deg, r = L.pinAt[0]; return V(B[0] + r * Math.cos(a), B[1] + r * Math.sin(a), L.hairspring.z + .1); }, line: () => c.pinGap_mm < .0005 ? 'Closed. The spring cannot move between us.' : `The spring has ${(c.pinGap_mm * 1000).toFixed(0)} \u00b5m to play between us.`,
      drag: (dx, dy) => { c.pinGap_mm = clamp(c.pinGap_mm + (dx - dy) / 9000, 0, .03); watch.changed('pins ' + (c.pinGap_mm * 1000).toFixed(0) + ' \u00b5m apart'); } },
    { id: 'collet', name: 'Collet', first: 5, near: 1.2, far: 30, px: 24, at: () => V(B[0] + .7 * Math.cos(away + 1.6), B[1] + .7 * Math.sin(away + 1.6), .56), line: () => c.pinningShift_deg ? `The spring leaves me ${sgn(c.pinningShift_deg, 0)}\u00b0 from its place.` : 'Turn the place where the spring leaves me.',
      drag: (dx, dy) => { c.pinningShift_deg = clamp(c.pinningShift_deg + (dx - dy) / 1.6, -90, 180); watch.changed('spring pinned ' + sgn(c.pinningShift_deg, 0) + '\u00b0'); } },
    { id: 'train_bridge', name: 'Bridge', first: 5, near: 24, far: 260, px: 34, at: () => V(-10.6, 3.2, 1.95), line: () => c.temperature > 20.5 ? `${c.temperature.toFixed(0)}\u00b0 warm.` : 'Hold me. Your hand is warm.', hold: dt => { c.temperature = clamp(c.temperature + dt * 2.5, 20, 38); watch.changed(c.temperature.toFixed(0) + ' \u00b0C'); } },
    { id: 'hairspring', name: 'Hairspring', first: 1, near: 1.2, far: 45, px: 34, at: () => { const h = L.hairspring, a = away - .9; return V(B[0] + h.ro * Math.cos(a), B[1] + h.ro * Math.sin(a), h.z + .1); }, line: () => c.springBend_mm ? `Bent ${sgn(c.springBend_mm * 100, 0)} hundredths.` : 'Bend me by a hundredth of a millimetre.',
      drag: (dx, dy) => { c.springBend_mm = clamp(c.springBend_mm + (dx - dy) / 4000, -.15, .15); watch.changed('hairspring bent ' + sgn(c.springBend_mm, 2) + ' mm'); } },
    { id: 'jewel_balance_cap_upper', name: 'Oil', first: 4, near: 3, far: 60, px: 26, at: () => V(B[0], B[1], 1.2), line: () => c.oilYears ? `${c.oilYears.toFixed(0)} years old.` : 'Hold me. I age.', hold: (dt, first) => { if (first && c.oilYears > 1) { c.oilYears = 0; watch.changed('fresh oil'); return false; } c.oilYears = clamp(c.oilYears + dt * 3, 0, 40); watch.changed('oil ' + c.oilYears.toFixed(0) + ' years old'); } },
    ...['entry', 'exit'].map(k => ({ id: 'pallet_stone_' + k, name: k === 'entry' ? 'Entry stone' : 'Exit stone', first: k === 'entry' ? 1 : 2, near: .12, far: 6, px: 40, at: () => view.stonePoint(k, .18, -.5), line: () => c.stoneShift[k + '_mm'] ? `${sgn(c.stoneShift[k + '_mm'] * 1000, 0)} \u00b5m in my slot.` : 'Slide me in my slot.',
      drag: (dx, dy) => { c.stoneShift[k + '_mm'] = clamp(c.stoneShift[k + '_mm'] - dy / 12000, -.08, .08); watch.changed(k + ' stone ' + sgn(c.stoneShift[k + '_mm'] * 1000, 0) + ' \u00b5m'); } })),
    { id: 'escape_wheel', name: 'Tooth', first: 0, near: .02, far: .6, px: 0, at: () => { const q = view.tooth(); return q ? V(q.at[0] + view.lock.n[0] * .05, q.at[1] + view.lock.n[1] * .05, q.at[2]) : view.stonePoint('entry', -.05, .3); }, line: () => watch.phaseLine() },
  ].filter(q => q);
}

// One finger, four things, told apart by what it does first. A short touch: the part answers. A drag: the watch turns, or the handle under the
// finger moves (crown, index, blade, ...). A longer press takes hold of a part: then a drag pulls it out of the watch, and staying still
// does what a hand does by staying (its warmth, a grain of weight, years on the oil, the push of the mainspring). Two fingers or the wheel: nearer.
const GRIP = 340, STAY = 950;        // ms
export function createTouch({ stage, fall, parts, watch, view, free, blade, onFirst }) {
  const lines = document.getElementById('lines'), els = parts.map(p => { const e = document.createElement('div'); e.className = 'name'; e.innerHTML = '<b></b><i></i>'; e.firstChild.textContent = p.name; stage.append(e); const l = document.createElementNS('http://www.w3.org/2000/svg', 'path'); l.style.opacity = 0; lines.append(l); return { p, e, l, i: e.lastChild, text: '', w: 0, h: 0, at: null, spot: null, show: false }; });
  const T = { active: null, still: 0, pointers: new Map(), finger: null, get mode() { return mode; } }; let mode = null, t0 = 0, moved = 0, last = null, start = null, lastT = 0, t1 = 0, pinch = 0, grip = null;
  const answers = p => view.L >= p.near && view.L <= p.far;
  T.hit = (x, y) => { let best = null, bd = 1e9; for (const p of parts) { if (!answers(p) || !p.px || !p.drag) continue; const q = view.project(p.at()); if (q.z > 1) continue; const d = Math.hypot(q.x - x, q.y - y) / p.px; if (d < 1 && d < bd) { bd = d; best = p; } } return best; };
  // a press long enough takes hold, even when the picture is too slow to have noticed in time
  const take = at => { grip = watch.grip(...at); mode = grip ? 'grip' : 'none'; if (grip) T.active = null; };
  const letGo = () => { if (mode === 'drag') watch.letGo(); if (mode === 'blade') blade.drop(); if (mode === 'pull' || mode === 'grip' || mode === 'stay') watch.release(grip); grip = null; };
  stage.addEventListener('pointerdown', e => {
    onFirst(); stage.setPointerCapture?.(e.pointerId); T.pointers.set(e.pointerId, [e.clientX, e.clientY]); e.preventDefault(); stage.focus({ preventScroll: true });
    if (T.pointers.size === 2) { const [a, b] = [...T.pointers.values()]; pinch = Math.hypot(a[0] - b[0], a[1] - b[1]); letGo(); mode = 'pinch'; T.finger = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; fall.holding = false; T.active = null; return; } if (T.pointers.size > 2) return;
    t0 = lastT = performance.now(); t1 = e.timeStamp; moved = 0; T.finger = last = start = [e.clientX, e.clientY]; const p = T.hit(e.clientX, e.clientY); T.active = null; mode = 'wait'; if (p) { T.active = p; p.down?.(); } else if (blade.near(e.clientX, e.clientY)) { mode = 'blade'; blade.take(e.clientX, e.clientY); }
  });
  stage.addEventListener('pointermove', e => {
    if (!T.pointers.has(e.pointerId)) { if (e.pointerType === 'mouse') { T.finger = [e.clientX, e.clientY]; T.over = T.hit(e.clientX, e.clientY); stage.classList.toggle('on-part', !!T.over || blade.near(e.clientX, e.clientY)); } return; }
    T.pointers.set(e.pointerId, [e.clientX, e.clientY]);
    if (mode === 'pinch') { if (T.pointers.size !== 2) return; const [a, b] = [...T.pointers.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pinch > 0 && d > 0) fall.nudge(Math.log(d / pinch) * 1.1); pinch = d; return; }
    if (!last) return; const dx = e.clientX - last[0], dy = e.clientY - last[1]; last = [e.clientX, e.clientY]; moved += Math.abs(dx) + Math.abs(dy); const far = Math.hypot(e.clientX - start[0], e.clientY - start[1]);
    if (mode === 'blade') { blade.move(e.clientX, e.clientY); return; }
    if (mode === 'grip' && far > 9) { mode = 'pull'; start = last; } if (mode === 'pull') { grip.x = clamp((Math.hypot(last[0] - start[0], last[1] - start[1]) - 4) / (.42 * Math.min(view.W, view.H)), 0, 1); watch.pull(grip); return; }
    if (mode === 'stay') return;
    if (mode === 'wait' && far > 7 && moved - Math.abs(dx) - Math.abs(dy) < 7 && e.timeStamp - t1 > GRIP) take(start);
    if (mode === 'grip' && far > 9) { mode = 'pull'; watch.pull(grip); return; }
    if (mode === 'wait' && moved > 7) { mode = T.active ? 'part' : 'drag'; lastT = performance.now(); }
    if (mode === 'part') { T.active.drag(dx, dy, e.clientX - start[0], e.clientY - start[1]); return; }
    if (mode === 'drag') { const now = performance.now(), dt = Math.max(.004, (now - lastT) / 1000); lastT = now; watch.turn(dx, dy, dt); }
  });
  const up = e => { T.pointers.delete(e.pointerId); if (mode === 'wait' && e.type === 'pointerup') watch.touch(e.clientX, e.clientY); letGo(); if (T.pointers.size === 0) { mode = null; T.active = null; last = null; } else if (mode !== 'pinch') mode = 'none'; fall.holding = false; };
  stage.addEventListener('pointerup', up); stage.addEventListener('pointercancel', up);
  stage.addEventListener('wheel', e => { e.preventDefault(); onFirst(); T.finger = [e.clientX, e.clientY]; fall.nudge(clamp(e.deltaY * (e.deltaMode ? 30 : 1), -160, 160) / 900 * (e.ctrlKey ? -6 : 1)); }, { passive: false });
  stage.addEventListener('contextmenu', e => e.preventDefault());
  addEventListener('keydown', e => { const k = e.key; if (k === 'ArrowDown' || k === ' ' || k === 'PageDown') { onFirst(); fall.holding = true; fall.goal = null; e.preventDefault(); } if (k === 'ArrowUp' || k === 'PageUp') { onFirst(); fall.nudge(.12); fall.push = -.25; e.preventDefault(); } if (k === 'ArrowLeft') watch.click(-1); if (k === 'ArrowRight') watch.click(1); if (k === 't') watch.roll(1); });
  addEventListener('keyup', e => { if (e.key === 'ArrowDown' || e.key === ' ' || e.key === 'PageDown') fall.holding = false; });
  let shown = null, shownFor = 0, round = 1; const met = new Map();
  function turn(want, dt) { shownFor += dt; const over = T.over && want.find(w => w.o.p === T.over); if (over) { shown = over.o; shownFor = 0; return [over]; }
    const now = want.find(w => w.o === shown); if (now && shownFor < 4.5) return [now]; if (now) met.set(shown, (met.get(shown) || 0) + 1);
    if (shown === 'invite') { if (shownFor < 6) return []; watch.invite(false); shown = null; } else if (want.length && want.every(w => (met.get(w.o) || 0) >= round) && watch.invite(true)) { round++; shown = 'invite'; shownFor = 0; return []; }
    const next = want.filter(w => w.o !== shown || want.length === 1).sort((a, b) => (met.get(a.o) || 0) - (met.get(b.o) || 0) || (a.o.p.first ?? 9) - (b.o.p.first ?? 9))[0]; shown = next?.o || null; shownFor = 0; if (next) next.o.spot = null; return next ? [next] : []; }
  // each frame: long press, then the names
  T.step = dt => {
        const held = performance.now() - t0; if (mode === 'wait' && held > GRIP && last && moved < 7) take(last);
    if (mode === 'grip' && held > STAY) mode = 'stay'; if (mode === 'stay' && grip) watch.stay(grip, dt);
    const W = view.W, H = view.H, moving = Math.abs(fall.v) > .012 || mode === 'drag' || mode === 'pull' || mode === 'blade' || watch.busy(); const before = T.still; T.still = moving ? 0 : T.still + dt;
    if (before <= .35 && T.still > .35) { watch.look(free); for (const o of els) { o.spot = null; o.hidden = answers(o.p) && watch.hidden(o.p.at()); } }
    // one name at a time: the part in the hand, or the one under the finger, or else the parts of this scale one after the other as
    // the eye reaches them, those not met before first
    const f = T.finger, want = els.map(o => { if (!answers(o.p) || (o.hidden && T.active !== o.p)) return null; const q = view.project(o.p.at()); if (q.z > 1 || q.x < 2 || q.x > W - 2 || q.y < 2 || q.y > H - 2) return null; return { o, q, near: f ? Math.hypot(q.x - f[0], q.y - f[1]) : o.p.first ?? 9 }; }).filter(Boolean).sort((a, b) => a.near - b.near);
    const pick = T.active ? want.filter(w => w.o.p === T.active) : T.still > .5 && watch.introduced() ? turn(want, dt) : [], taken = watch.reserved();
    for (const w of pick) { const { o, q } = w, text = o.p.line(); if (text !== o.text) { o.i.textContent = o.text = text; o.e.style.width = ''; const nw = o.e.offsetWidth, nh = o.e.offsetHeight; if (Math.abs(nw - o.w) > 24 || nh !== o.h) o.spot = null; o.w = Math.max(nw, o.spot ? o.w : 0); o.h = nh; } if (o.spot && Math.hypot(q.x - o.at[0], q.y - o.at[1]) > 60) o.spot = null; if (o.spot) taken.push(o.spot); }
    for (const w of pick) { const { o, q } = w; if (o.spot) continue; o.spot = free.place(q.x, q.y, o.w, o.h, W, H, (o.p.px || 30) + 8, taken.concat(want.filter(z => z !== w).map(z => ({ x: z.q.x - 16, y: z.q.y - 16, w: 32, h: 32 })))); o.at = [q.x, q.y]; if (o.spot) taken.push(o.spot); }
    for (const o of els) { const w = pick.find(z => z.o === o), on = !!(w && o.spot); if (on) { const s = o.spot, q = w.q, left = s.x + s.w / 2 < q.x; o.e.classList.toggle('left', left); o.e.style.transform = `translate(${s.x}px,${s.y}px)`; o.e.style.width = Math.ceil(o.w) + 'px'; const ax = left ? s.x + s.w + 6 : s.x - 6, ay = s.y + 12, dx = q.x - ax, dy = q.y - ay, l = Math.hypot(dx, dy) || 1, r = Math.min(9, l / 3); o.l.setAttribute('d', `M${ax.toFixed(1)} ${ay.toFixed(1)}L${(q.x - dx / l * r).toFixed(1)} ${(q.y - dy / l * r).toFixed(1)}`); } if (on !== o.show) { o.show = on; o.e.classList.toggle('show', on); o.l.style.opacity = on ? .8 : 0; } }
  };
  return T;
}
