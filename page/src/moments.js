// Things done to the watch itself, and the sentence that belongs to each, printed only after it has happened (crew/voice/moments.json; the
// old hand ran every one of them in the engine first). This file knows when a thing has been seen; the words are not its own.
import MOMENTS from '../../crew/voice/moments.json' with { type: 'json' };
import { sourceLine } from './voice.js';

const by = v => MOMENTS.find(m => m.verb === v);
export function createMoments({ controls: c, sim, say, watch }) {
  const said = new Set(), hangs = () => Math.abs(c.gravity[2]) < 4, seen = {}; let bent = 0, hungFor = 0, lay = 0, oil = 0, warm = 0, heavy = [false, false], away = 0, mine = 0, deepest = 0, fit = 0, cold = false;
  const M = { said, did(k) { seen[k] = 0; } };
  const tell = (m, id = m?.verb) => { if (!m || said.has(id)) return; said.add(id); say(m.say, m.src ? sourceLine({ src: m.src, tag: 'calculated' }) : 'calculated'); };
  // dt: your seconds; held: a hand is still at it
  M.step = (dt, d, k, held) => {
    for (const q in seen) seen[q] += dt; const s = sim.state, b = s.broken?.kind, a = s.amplitude_deg;
    if (!c.guardPin && seen.knock > 2.4 && b) tell(by('pull')); if (!c.horns && seen.knock > 3 && !b) tell(by('cut'));
    if (seen.fitted > 6 && c.springStrength > 1.05) tell(by('fit')); if (c.pressure_hPa < 50 && (fit += dt) > 8) tell(by('pump'));
    const h = hangs(); if (h) { hungFor += dt; lay = 0; if (c.poise.ug_cm > 30) heavy[a > 220 ? 0 : 1] = true; } else if (hungFor > 6) { lay += dt; if (lay > 6 && c.gravity[2] < 0) { hungFor = 0; tell(by('lay')); } } if (heavy[0] && heavy[1]) tell(by('hang'));
    if (c.oilYears > 17 && !held) { if ((oil += dt) > 5) tell(by('age')); } else oil = 0;
    if (Math.abs(c.springBend_mm) > .09) bent = Math.max(bent, 1); if (bent && Math.abs(c.springBend_mm) < .006 && !held && (bent += dt) > 5) tell(by('bend'));
    if (seen.forkOut > 24) tell(by('take out')); if (c.temperature > 35 && (warm += dt) > 5) tell(by('warm'));
    // you were away, down where a second is long. Both clocks are only added up here: yours, and the watch's own
    if (d > .1) { away += dt; mine += dt * k; deepest = Math.max(deepest, d); } else if (d < .03 && away) { if (deepest > .85 && away > 40) say(`You were gone ${span(away)}. Here it was ${span(mine)}.`, 'measured'); away = mine = deepest = 0; }
  };
  void watch; void cold; return M;
}
const span = s => s < 1 ? `${(s * 1000).toFixed(0)} thousandths of a second` : s < 90 ? `${s.toFixed(s < 10 ? 1 : 0)} seconds` : `${Math.floor(s / 60)} minutes ${Math.round(s % 60)}`;
