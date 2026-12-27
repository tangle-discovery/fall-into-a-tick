// A tiny oscillator behind the same API as repo/engine/engine.js, used only until that file exists.
export function createEngine(params) {
  const N = params.beat.beats_per_hour / 3600, f = N / 2, w = 2 * Math.PI * f, R = Math.PI / 180;
  const bank = 5.5 * R, half = (params.beat.lift_angle || 44) / 2 * R, pitch = 2 * Math.PI / 15;
  const c = { windTurns: 6, gravity: [0, 0, -9.81], oilYears: 0, temperature: 23, springBend_mm: 0, poise: { ug_cm: 0, angle: 0 }, beatErrorDeg: .3, indexDeg: 0, stoneShift: { entry_mm: 0, exit_mm: 0 } };
  const s = { t: 0, theta: 0, phi: bank, psi: 0, train: {}, wind_turns: 6, contact: {}, amplitude_deg: 285, broken: null };
  let ph = 0, amp = 285 * R, beats = 0, lastU = null; const ev = [];
  const target = () => { const flat = Math.abs(c.gravity[2]) / 9.81; return (285 - 6 * (6 - c.windTurns) ** 1.4 - (1 - flat) * 34 - c.oilYears * 7 - Math.abs(c.poise.ug_cm) * .2) * R; };
  const rate = () => { const flat = Math.abs(c.gravity[2]) / 9.81; return 6 + c.indexDeg * 25 + c.springBend_mm * 900 - (1 - flat) * 9 - (285 - amp / R) * .12 + c.poise.ug_cm * 3 * (1 - flat) * Math.cos(c.poise.angle - Math.atan2(c.gravity[1], c.gravity[0])); };
  const sm = x => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };
  // lever and wheel over the lift, x = -1 .. 1 across it
  const prog = (th, dir) => dir * th / half;
  function pose() {
    const dir = Math.cos(ph) >= 0 ? 1 : -1, x = prog(s.theta - c.beatErrorDeg * R, dir);     // dir > 0: anticlockwise swing
    // lever turns against the balance. entry stone leaves the wheel when phi rises (balance clockwise)
    const p = x < -1 ? 0 : x > 1 ? 1 : (x + 1) / 2, side = dir > 0 ? 1 : -1;
    s.phi = side * bank * (1 - 2 * (p < .17 ? sm(p / .17) * .22 : .22 + (p - .17) / .83 * .78));
    const n = Math.floor(ph / Math.PI + .5);
    const q = p < .17 ? -.012 * sm(p / .17) : p < .86 ? -.012 + (p - .17) / .69 * .86 : .848 + sm((p - .86) / .05) * .152;
    { const m = n + q, f = m - Math.floor(m / 2) * 2, w0 = .0993, w1 = -.1093; s.psi = -Math.floor(m / 2) * pitch + (f < 1 ? w0 + (w1 - w0) * f : w1 + (w0 - pitch - w1) * (f - 1)); }
    const st = dir > 0 ? 'entry' : 'exit';
    s.contact = { stone: x > .8 ? (dir > 0 ? 'exit' : 'entry') : st, phase: x < -1 ? 'locked' : p < .17 ? 'unlock' : p < .86 ? 'impulse' : p < .91 ? 'drop' : 'locked', normalForce_mN: p > 0 && p < .86 ? 8 : 5, slide_mm_s: p > 0 && p < .86 ? Math.abs(Math.cos(ph)) * amp * w * .35 : 0, point: null };
    s._x = x; s._dir = dir; return x;
  }
  let px = pose();
  const at = [[-1, 'unlock', 2.2e-7], [-.62, 'impulse', 1.3e-7], [.74, 'drop', 5.5e-7]];
  const sim = {
    state: s, events: ev, params,
    set(o) { Object.assign(c, o); s.wind_turns = c.windTurns; },
    step(dt) {
      const a = target(); amp += (a - amp) * (1 - Math.exp(-dt / 6)); const wr = w * (1 + rate() / 86400);
      let left = dt; while (left > 0) {
        const h = Math.min(left, 5e-4), d0 = s._dir; ph += wr * h; s.t += h; left -= h; s.theta = amp * Math.sin(ph); const x = pose();
        if (s._dir === d0) for (const [xe, kind, e] of at) if (px < xe && x >= xe) { ev.push({ t: s.t - h * (x - xe) / (x - px), kind, stone: kind === 'drop' ? (s._dir > 0 ? 'exit' : 'entry') : s._dir > 0 ? 'entry' : 'exit', energy_J: e * (.93 + .14 * Math.random()), speed: 80, point: null }); if (kind === 'unlock') beats++; }
        px = s._dir === d0 ? x : -99;
      }
      s.amplitude_deg = amp / R; const e = s.psi; s.train = { escape: e, fourth: -e * 7 / 70, third: e * .1 * 8 / 60, centre: -e * .1 * 8 / 60 * 10 / 80, barrel: e * .1 * 8 / 60 * .125 * 12 / 88 };
      if (ev.length > 4000) ev.splice(0, 2000); return s;
    },
    readout: () => ({ rate_s_per_day: rate(), amplitude_deg: amp / R, beat_error_ms: Math.abs(c.beatErrorDeg) * R / (amp * w) * 2000 }),
  };
  void lastU; return sim;
}
