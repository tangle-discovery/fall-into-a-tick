// The fourteen sentences of lines.json, each printed once, by the paper's own head, at the moment it is about. The words and their
// sources are the archivist's; this file only knows when. Never two within a quarter of a minute.
import LINES from './lines.json' with { type: 'json' };

const APART = 15;                    // seconds of yours between two sentences
export function createLines({ controls: c, sim, say, swing }) {
  const said = new Set(), hangs = () => Math.abs(c.gravity[2]) < 5; let since = 9, flat = 0, amp = null, wind = c.windTurns, bent = false, moved = false, hung = false, winding = 0, knocked = false, wasHanging = hangs();
  const WHEN = {
    'the-landing': (d, l) => d > .985 && l && l.since > .0013 && l.since < .006,
    'untouched-tenth': d => d > .97 && sim.state.contact?.stone === 'entry' && /tooth_plane|impulse_face/.test(sim.state.contact.part),
    'brown-and-black': d => d > .8 && c.oilYears > 20,
    'stopped-on-the-slope': () => sim.state.broken?.kind === 'stopped' && sim.state.contact && sim.state.contact.part && sim.state.contact.part !== 'locking_face',
    knock: () => knocked,
    'past-the-pins': () => moved,
    'rim-at-220': (d, l, a) => c.poise.ug_cm > 0 && hangs() && amp !== null && (amp - 220) * (a - 220) < 0,
    'rim-upside-down': (d, l, a) => c.poise.ug_cm > 0 && hangs() && a > 240,
    'where-no-judge-looked': () => c.gravity[0] > 8,
    'spring-has-weight': () => hung,
    sunday: () => winding > 0 && wind < 2.5,
    'twenty-first-turn': () => winding > 0 && wind > 4.88 && wind < 7.3,
    robbed: d => d < .1 && flat > 20 && !!swing(),
  };
  // dt: your seconds. Called each frame once a hand has touched the watch
  return { said, step(dt, d, landing, events) {
    since += dt; winding = Math.max(0, winding - dt); if (c.windTurns > wind + .02) winding = 3; wind = c.windTurns; if (0) bent = true; if (Math.abs(c.indexDeg) > .3) moved = true;
    const h = hangs(); if (h && !wasHanging) hung = true; wasHanging = h; flat = h ? 0 : flat + dt; for (const e of events) if (e.kind === 'rebank') knocked = true; const a = sim.state.amplitude_deg;
    if (since > APART) for (const l of LINES) { if (said.has(l.id) || !WHEN[l.id]?.(d, landing, a)) continue; said.add(l.id); since = 0; say(l.line, l.source_short + (l.id === 'robbed' ? `. ${swing()}` : '')); break; }
    if (Math.abs((amp ?? a) - 220) > .5 || Math.abs(a - 220) > .5) amp = a;
  } };
}
