// What a contact microphone clamped to the crown hears. Off until the first touch.
// Every sound is an impact the engine reports (energy, which bodies) ringing a few modes that die away.
// The same sum of modes is what the paper strip draws, so ear and eye get one signal.
import { pitch } from './fall.js';

// Modes per pair of bodies: frequency Hz, decay s, share. ASSUMED, to be set against a real recording: watch ticks on a
// timing microphone carry most of their energy between about 4 and 20 kHz and each knock is gone within a millisecond or two.
export const KNOCK = {
  notch:   [[5200, .00050, .8], [9100, .00032, .5], [13800, .00020, .25]],     // ruby jewel on the steel fork
  impulse: [[4300, .00055, .9], [7600, .00036, .45], [16400, .00016, .2]],     // tooth on the impulse face
  lock:    [[3600, .00085, 1.0], [6100, .00060, .8], [10300, .00040, .5], [17900, .00018, .3]], // tooth on the locking face, lever and all
  bank:    [[2900, .00080, .8], [5300, .00050, .4]],                           // lever on the wall of the brass plate
  other:   [[2400, .00100, .8], [4700, .00070, .5]],
};
export const knockOf = kind => /^jewel/.test(kind) ? KNOCK.notch : /^lock|locking/.test(kind) ? KNOCK.lock : /impulse|tooth/.test(kind) ? KNOCK.impulse : /bank/.test(kind) ? KNOCK.bank : KNOCK.other;
export const loud = e => Math.sqrt(Math.max(0, e) / 5e-8);          // pressure goes as the root of energy

// microphone signal at watch time t from recent events
export function mic(events, t, from = 0) {
  let y = 0;
  for (let i = events.length - 1; i >= from; i--) {
    const e = events[i], u = t - e.t; if (u < 0) continue; if (u > .012) { if (u > .05) break; continue; }
    const a = e.a ?? (e.a = loud(e.energy_J)); const m = e.m ?? (e.m = knockOf(e.kind));
    for (const [f, tau, g] of m) y += a * g * Math.sin(2 * Math.PI * f * u) * Math.exp(-u / tau) * (1 - Math.exp(-u / 2e-5));
  }
  return y;
}
export function micEnvelope(events, t0, t1) {
  let y = 0;
  for (let i = events.length - 1; i >= 0; i--) {
    const e = events[i]; if (e.t > t1) continue; const u = Math.max(0, t0 - e.t); if (u > .05) break;
    const a = e.a ?? (e.a = loud(e.energy_J)); const m = e.m ?? (e.m = knockOf(e.kind)); let s = 0; for (const [, tau, g] of m) s += g * Math.exp(-u / tau); y = Math.max(y, a * s);
  }
  return y;
}

export function createSound() {
  let ac = null, out, slide, slideGain, slideFilter, muted = false, last = 0;
  const s = { on: false };
  s.start = () => {
    if (ac) { ac.resume?.(); return; }
    const AC = globalThis.AudioContext || globalThis.webkitAudioContext; if (!AC) return;
    ac = new AC(); const comp = ac.createDynamicsCompressor(); comp.threshold.value = -14; comp.ratio.value = 5; comp.attack.value = .002;
    out = ac.createGain(); out.gain.value = .55; out.connect(comp); comp.connect(ac.destination);
    // tooth dragging on ruby: rough noise whose pitch and level follow the computed sliding speed and load
    const n = ac.createBuffer(1, ac.sampleRate * 2, ac.sampleRate), d = n.getChannelData(0); let q = 0; for (let i = 0; i < d.length; i++) { q = .86 * q + .14 * (Math.random() * 2 - 1); d[i] = q * 3 * (.75 + .25 * Math.sin(i * .021) * Math.sin(i * .0043)); }
    slide = ac.createBufferSource(); slide.buffer = n; slide.loop = true; slideFilter = ac.createBiquadFilter(); slideFilter.type = 'bandpass'; slideFilter.Q.value = .8; slideGain = ac.createGain(); slideGain.gain.value = 0;
    slide.connect(slideFilter); slideFilter.connect(slideGain); slideGain.connect(out); slide.start(); s.on = true;
  };
  s.mute = v => { muted = v; if (out) out.gain.value = v ? 0 : .55; };
  const cache = new Map();
  function buffer(kind, p) {
    const key = kind + '|' + p.toFixed(4); if (cache.has(key)) return cache.get(key);
    const m = knockOf(kind), len = Math.min(2.2, Math.max(...m.map(x => x[1])) * 7 / p), n = Math.max(64, len * ac.sampleRate | 0), b = ac.createBuffer(1, n, ac.sampleRate), d = b.getChannelData(0), dt = p / ac.sampleRate;
    for (const [f, tau, g] of m) { const w = 2 * Math.PI * f * dt, r = Math.exp(-dt / tau); let e = g * .5, c = Math.cos(w), sn = Math.sin(w), x = 0, y = 1; for (let i = 0; i < n; i++) { const u = i * dt; d[i] += e * x * (1 - Math.exp(-u / 2e-5)); e *= r; const nx = x * c + y * sn; y = y * c - x * sn; x = nx; } }
    if (cache.size > 60) cache.delete(cache.keys().next().value); cache.set(key, b); return b;
  }
  // events of this frame, the watch time now, watch seconds per real second, depth
  s.feed = (events, now, k, depth, contact) => {
    if (!ac || ac.state !== 'running' || muted) return;
    const p = Math.round(Math.log2(pitch(depth)) * 12) / 12, pr = 2 ** p, t0 = ac.currentTime + .03;
    for (const e of events) {
      const at = Math.max(t0, t0 + .05 - (now - e.t) / k); if (at - ac.currentTime > .5) continue;
      const src = ac.createBufferSource(); src.buffer = buffer(e.kind, pr); const g = ac.createGain(); g.gain.value = Math.min(1.6, loud(e.energy_J)) * .5; src.connect(g); g.connect(out); src.start(at);
    }
    const v = Math.abs(contact?.slide_mm_s || 0), F = contact?.normalForce_mN || 0, deep = Math.min(1, Math.max(0, (depth - .55) / .3));
    slideGain.gain.setTargetAtTime(deep * Math.min(.5, Math.sqrt(v * F) * .012), ac.currentTime, .04);
    slideFilter.frequency.setTargetAtTime(Math.min(4000, 90 + v * 40 * pr * 8), ac.currentTime, .05); last = now;
  };
  // a noise a hand makes at the bench: the click falling into the next tooth of the ratchet, a knuckle on the holder
  s.play = (kind, loudness, low = 1) => { if (!ac || ac.state !== 'running' || muted) return; const src = ac.createBufferSource(); src.buffer = buffer(kind, low); const g = ac.createGain(); g.gain.value = loudness; src.connect(g); g.connect(out); src.start(); };
  void last; return s;
}
