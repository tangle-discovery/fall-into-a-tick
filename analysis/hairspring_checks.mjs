// Two checks on the spring that is in the watch. node analysis/hairspring_checks.mjs, writes build/hairspring_checks.json. All computed.
// 1. How the weight's effect splits between collet and stud for our own spring, with and without index pins (edge.md froze an earlier spring).
//    The pinning point is turned through eight eighths: what turns with it is the collet's, what stays is the stud's.
// 2. Kleinlein 1920, Rules and Practice for Adjusting Watches, p. 72 to 75: he opened or closed the index pins of two watches and gives dial up, dial down and pendant up.
//    The change of lying minus standing over the change of the mean of the three is 0.33 and 0.27. The size of his play and the swings are not given, the ratio needs neither the first.
import { readFileSync, writeFileSync } from 'node:fs'; import { makeHairspring, freePeriod, rateSecondsPerDay } from '../engine/hairspring.js';
const U = new URL('../build/', import.meta.url), P = JSON.parse(readFileSync(new URL('params.json', U))), D = Math.PI / 180, G = 9.80665, out = { src: 'computed' };
const make = (turns, o) => makeHairspring({ ...P, hairspring: { ...P.hairspring, turns } }, o), rate = (s, g, A) => A.map(a => rateSecondsPerDay(freePeriod(s.tab(g), a * D).period, 0.4));
const SW = [20, 100, 130, 150, 164, 180, 220, 270, 300, 330];
for (const [name, o] of [['no pins', { freeSprung: true }], ['pins as in movement.yaml', {}], ['pins closed', { pinGap_mm: 0 }]]) {
  const Z = []; for (let i = 0; i < 8; i++) { const t = P.hairspring.turns + (i - 4) / 8, s = make(t, o); s.tab = g => s.table({ thetaMax: 350 * D, n: 81, gravity: g });
    const r = [0, 90, 180, 270].map(d => rate(s, [G * Math.cos(d * D), G * Math.sin(d * D), 0], SW)); Z.push({ f: t * 2 * Math.PI, v: SW.map((_, k) => [(r[0][k] - r[2][k]) / 2, (r[1][k] - r[3][k]) / 2]) }); }   // half the difference of opposite directions: the part that changes sign with gravity
  const rows = SW.map((A, k) => { const stud = [0, 1].map(c => Z.reduce((q, z) => q + z.v[k][c], 0) / 8); const turned = s => Z.map(z => { const c = Math.cos(z.f), n = s * Math.sin(z.f), x = z.v[k][0], y = z.v[k][1]; return [x * c - y * n, x * n + y * c]; });
    const first = s => { const t = turned(s), m = [0, 1].map(c => t.reduce((q, v) => q + v[c], 0) / 8); return m; }, a = first(1), b = first(-1), m = Math.hypot(...a) > Math.hypot(...b) ? a : b; return { swing: A, stud: Math.hypot(...stud), collet: Math.hypot(...m), dir: Math.atan2(m[1], m[0]) / D }; });
  out[name] = rows; console.log(name + '\n  swing  ' + SW.map(a => String(a).padStart(7)).join('') + '\n  stud   ' + rows.map(r => r.stud.toFixed(2).padStart(7)).join('') + '\n  collet ' + rows.map(r => r.collet.toFixed(2).padStart(7)).join('') + '\n  its dir' + rows.map(r => r.dir.toFixed(0).padStart(7)).join(''));
}
const L = [0, 0, G], pu = [-G, 0, 0], lie = 297, hang = 255.5, at = g => { const s = make(P.hairspring.turns, { pinGap_mm: g }); s.tab = q => s.table({ thetaMax: 350 * D, n: 81, gravity: q }); return [rate(s, L, [lie])[0], rate(s, pu, [hang])[0]]; }, c = at(0);
out.kleinlein = [0.01, 0.02, 0.03].map(g => { const v = at(g), gap = (v[0] - v[1]) - (c[0] - c[1]), mean = (2 * (v[0] - c[0]) + v[1] - c[1]) / 3; return { play_um: g * 1e3, mean_loss: -mean, gap_change: gap, ratio: gap / -mean }; });
console.log('\nOpening the pins from closed: ' + out.kleinlein.map(k => `${k.play_um} um: mean loses ${k.mean_loss.toFixed(1)}, lying minus standing +${k.gap_change.toFixed(1)}, ratio ${k.ratio.toFixed(2)}`).join('; ') + '. Kleinlein 0.33 and 0.27');
writeFileSync(new URL('hairspring_checks.json', U), JSON.stringify(out, (k, v) => typeof v === 'number' ? +v.toPrecision(5) : v, 1) + '\n');
