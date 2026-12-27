// Taking apart: where every piece is for a slider x from 0 (whole) to 1 (quite apart). No three.js here, so that page/tools/apart.mjs can check the same ways.
// ev: events in the order of taking apart; a piece has ways w = [event, from, to, dx, dy, dz, turn, (point, axis)], times in the time of that event.
export const EACH = .42, SOON = .10, ease = x => x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x);
export function starts(about, x, only) {       // the clock of every event; those that have no part in it stand at minus a million
  const E = about.ev || [], L = only === null || only === undefined ? E.map((e, i) => i) : [...new Set([...(E[only]?.deps || []), only])].sort((a, b) => a - b), at = new Float32Array(E.length).fill(-1e6); let T = 0;
L.forEach((e, i) => { if (i) T += Math.min(E[e].t - E[L[i - 1]].t, about.last); at[e] = T; });      // the same beat as in the whole, without the waits
  const t = Math.max(0, Math.min(1, x)) * (T + about.last); for (const e of L) at[e] = t - at[e]; return { at, list: L };
}
export function shift(w, at, off, turns) {     // off: [x, y, z] is added to; turns: triples of angle, point, axis
  for (const [e, a, b, dx, dy, dz, turn, c, axis] of w) { const s = at[e]; if (s <= a) continue; const u = turn || b - a < .3 ? Math.min(1, (s - a) / (b - a)) : ease((s - a) / (b - a)); off[0] += dx * u; off[1] += dy * u; off[2] += dz * u; if (turn && turns) turns.push(turn * u, c, axis); }
}
export function shifts(about, pieces, x, only) { const { at } = starts(about, x, only); return pieces.map(p => { const o = [0, 0, 0]; if (p.w) shift(p.w, at, o); return o; }); }
