// The fall. One number, depth, from 0 (the watch in your hand) to 1 (on the entry pallet stone).
// Everything that changes on the way down is a function of it: where the eye is, how near it is to what it looks at,
// how fast time runs, and how far the pitch of the sound has dropped.
//
// The law: time runs at (distance of the eye) / (250 mm). 250 mm is the near point of the eye, the distance at which a
// watch is held to be read. With this law everything keeps crossing your view at the pace it had in the hand, however
// small you get. At 0.04 mm it gives 1/6250, and a tick of about ten milliseconds takes about a minute. Nothing was
// tuned to make that so.
import { Vector3 } from 'three';
import cameras from './cameras.json' with { type: 'json' };

export const NEAR_POINT = 250;      // mm, published convention for the eye's near point
export const BOTTOM = 0.04;         // mm, how tall you are on the stone
const RATIO = Math.log(BOTTOM / NEAR_POINT);

export const OPEN = { portrait: { turn: 25, height: 53, target: [1, -.5, -1], width: 45 }, landscape: { turn: 25, height: 40, target: [0, -1, -2], width: 47 } };

export const eyeDistance = d => NEAR_POINT * Math.exp(RATIO * d);      // mm
export const pace = d => Math.exp(RATIO * d);                          // seconds of watch per second of yours
export const depthOf = L => Math.log(L / NEAR_POINT) / RATIO;
export const pitch = d => Math.max(Math.exp(RATIO * d), PITCH_FLOOR) ** 0.62;
export const PITCH_FLOOR = 1 / 1200;

const smooth = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
export { smooth };

// Quiet passes, a tick does not. On the entry stone two things happen each 0.4 s: a tooth lands on it, and 190 ms later it is drawn
// from under that tooth. Between them the law would leave you standing for twenty minutes, so when nothing touches the stone, and
// you are deep, time runs as fast as it must to come to the next of them within a few seconds, and it is back on the law before
// first contact. The paper shows it: its time marks crowd together, then open out.
// On the way down only the landing is waited for, and the wait is timed so that the tooth starts its fall as you arrive.
export const EVENTS = { landing: [.00086, .0021], unlocking: [.0004, .0118] };   // seconds of watch kept on the law before and after
const EASE = .6;
export function paceNow(d, now, next) {       // next: { landing, unlocking, period, falling }: when each comes, or last came
  const k = pace(d); if (d < .3 || !next.period) return k; let gap = Infinity;
  for (const e of next.falling ? ['landing'] : ['landing', 'unlocking']) { let t = next[e]; if (t == null) continue; const b = EVENTS[e][1], a = EVENTS[e][0] + (next.falling ? 1.6 * (k - pace(1)) : 0); while (t + b < now) t += next.period; if (t - a <= now) return k; gap = Math.min(gap, t - a - now); }
  return gap === Infinity ? k : Math.max(k, gap / EASE);
}

// Stations of the path, in the movement frame, joined by a smooth curve in log distance so the fall feels even all the way.
// g: the layout build.mjs takes from the CAD and build/geometry.json, the entry stone's impulse face at rest {o, t, n}, its
// locking face {o, s, n, l} (s runs from the corner into the stone), and whether the screen is taller than wide.
export function stations(g) {
  const V = (x, y, z) => new Vector3(x, y, z), p = g.positions;
  const B = V(p.balance[0], p.balance[1], 0), P = V(p.pallet[0], p.pallet[1], 0);
  const toP = P.clone().sub(B).normalize(), side = V(-toP.y, toP.x, 0);             // staff to pallets, and square to it
  const s = g.stone, o = V(s.o[0], s.o[1], g.zLever), t = V(s.t[0], s.t[1], 0), n = V(s.n[0], s.n[1], 0);
  const list = [];
  // lens: ['short', deg] is what the short side of the screen sees, ['long', deg] the long side
  const add = (L, eye, target, up, lens) => list.push({ d: depthOf(L), eye, target, up: up.clone().normalize(), lens });
  // On the bench: the whole machine from where a watchmaker looks at it, a quarter metre away. OPEN is measured on the bench: turn and
  // height of the eye in degrees, and how many millimetres the short side of the screen takes in there.
  const o0 = OPEN[g.portrait ? 'portrait' : 'landscape'], az = o0.turn * Math.PI / 180, el = o0.height * Math.PI / 180, T0 = V(...o0.target), u0 = V(0, 0, 1), axis = V(-Math.sin(az) * Math.cos(el), -Math.cos(az) * Math.cos(el), Math.sin(el)), lens = (L, w) => ['short', 360 / Math.PI * Math.atan(w / 2 / L)], wide = o0.width;
  const Bt = B.clone().setZ(1), a17 = B.clone().addScaledVector(toP, 9).addScaledVector(side, 7).setZ(10.5), a46 = axis.clone().multiplyScalar(1.1).add(a17.clone().sub(Bt).normalize()).normalize();
  add(250, T0.clone().addScaledVector(axis, 250), T0, u0, lens(250, wide));
  add(120, T0.clone().lerp(Bt, .4).addScaledVector(axis, 120), T0.clone().lerp(Bt, .4), u0, lens(120, wide * .74));
  add(46, Bt.clone().addScaledVector(a46, 46), Bt, u0, lens(46, wide * .5));
  add(17, a17, B.clone().setZ(1.5), V(0, 0.3, 1), ['long', 62]);
  // Then the only way in from above that the CAD leaves open: the canyon between the edge of the train bridge and the rim of the
  // balance, down it, under the rim where the plate falls away, and up to the entry stone from the side of the wheel.
  // tools/path_check.mjs measures how far the eye stays from every part.
  const base = Math.atan2(toP.y, toP.x), pol = (r, da, z) => V(B.x + r * Math.cos(base + da * Math.PI / 180), B.y + r * Math.sin(base + da * Math.PI / 180), z), rim = g.rimR, zr = g.zRim, up = V(0, 0, 1);
  const face = (u, h, z) => o.clone().addScaledVector(t, s.w * u).addScaledVector(n, h).setZ(z);
  add(6.5, pol(rim + 2.7, -39, zr + 3.9), pol(rim - 3.6, -8, zr), up, ['long', 72]);
  add(2.6, pol(rim + .34, -33, 2.7), pol(rim - 1, -11, zr - .3), up, ['long', 74]);
  // past the rim, looking away from it at the teeth of the escape wheel
  const E = V(p.escape[0], p.escape[1], g.zWheel), S0 = pol(rim - .9, -16, g.zLever), teeth = k => S0.clone().lerp(E, k);
  add(1.75, pol(rim + .38, -32, 1.25), teeth(.42), up, ['long', 78]);
  add(1.32, pol(rim + .40, -28.5, .1), teeth(.40), up, ['long', 80]);
  // under the rim: the escape wheel edge on, a tooth of it held by the red stone in the fork
  add(1.02, pol(rim + .36, -22.8, -.36), pol(rim - 1, -15.5, g.zLever), up, ['long', 80]);
  add(.72, pol(rim - .22, -21, -.45), pol(rim - 1, -15.5, g.zLever), up, ['long', 82]);
  // The stone itself. You lie on its locking face, a hair's breadth behind the line where the tooth comes down.
  const k = g.lock, S = V(k.s[0], k.s[1], 0), N = V(k.n[0], k.n[1], 0), O = V(k.o[0], k.o[1], 0), on = (u, h, z) => O.clone().addScaledVector(S, u * k.l).addScaledVector(N, h).setZ(z);
  const c = cameras.stone[g.portrait ? 'portrait' : 'landscape'], y = c.yaw * Math.PI / 180, p2 = c.pitch * Math.PI / 180, zEye = g.zLever + c.w * g.stoneHalf;
  const aim = V(0, 0, Math.sin(y)).addScaledVector(S, -Math.cos(y)).multiplyScalar(Math.cos(p2)).addScaledVector(N, Math.sin(p2)), eye = on(c.u, c.h, zEye), toe = on(.11, .03, g.zWheel);
  add(.45, pol(rim - .62, -20.5, -.52), on(.12, .1, g.zLever), up.clone().addScaledVector(N, .35), ['long', 86]);
  add(.2, eye.clone().addScaledVector(aim, -.10).addScaledVector(N, .24), toe, up.clone().multiplyScalar(.35).addScaledVector(N, 1), ['long', 92]);
  add(.085, eye.clone().addScaledVector(aim, -.03).addScaledVector(N, .075), eye.clone().addScaledVector(aim, .16).addScaledVector(N, -.02), N, ['long', c.fov - 2]);
  add(BOTTOM, eye, eye.clone().add(aim.multiplyScalar(.2)), N, ['long', c.fov]);
  return list;
}

const cr = (a, b, c, e, t) => { const t2 = t * t, t3 = t2 * t; return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t2 + (3 * b - a - 3 * c + e) * t3); };
const crv = (A, B, C, D, t, out) => out.set(cr(A.x, B.x, C.x, D.x, t), cr(A.y, B.y, C.y, D.y, t), cr(A.z, B.z, C.z, D.z, t));

export function makePath(list, portrait) {
  const r = { eye: new Vector3(), target: new Vector3(), up: new Vector3(), fov: 0, near: 0, far: 0 };
  // tangent of half the vertical field, for a screen of this shape
  const tall = (s, aspect) => { const q = Math.tan(s.lens[1] * Math.PI / 360); return Math.log(s.lens[0] === 'short' ? (portrait ? q / aspect : q) : (aspect < 1 ? q : q / aspect)); };
  return function cameraAt(d, aspect = 1) {
    let i = 0; while (i < list.length - 2 && d > list[i + 1].d) i++;
    const a = list[Math.max(0, i - 1)], b = list[i], c = list[i + 1], e = list[Math.min(list.length - 1, i + 2)];
    const t = Math.min(1, Math.max(0, (d - b.d) / (c.d - b.d)));
    crv(a.eye, b.eye, c.eye, e.eye, t, r.eye); crv(a.target, b.target, c.target, e.target, t, r.target); crv(a.up, b.up, c.up, e.up, t, r.up).normalize();
    r.fov = 360 / Math.PI * Math.atan(Math.exp(cr(tall(a, aspect), tall(b, aspect), tall(c, aspect), tall(e, aspect), t)));
    const L = eyeDistance(d); r.near = Math.max(L * .05, .002); r.far = Math.max(90, L * 2.2); r.L = L;
    return r;
  };
}

// The hand on the fall: hold, scroll, pinch and drag all push the same number.
export function createFall(start = 0) {
  const f = { d: start, max: 1, v: 0, holding: false, push: 0, goal: null };
  f.step = dt => { let d = f.d; for (let left = Math.min(dt, .5); left > 1e-6; left -= .04) d = step(Math.min(left, .04)); return d; };        // the same fall at any number of frames a second
  const step = dt => {
    if (f.goal != null) { f.d += (f.goal - f.d) * (1 - Math.exp(-dt * 5)); if (Math.abs(f.goal - f.d) < 1e-4) { f.d = f.goal; f.goal = null; } f.v = 0; return f.d; }
    const want = (f.holding ? 1 / 13 : 0) + f.push;
    f.v += (want - f.v) * (1 - Math.exp(-dt * (f.holding ? 2.2 : 3.2)));
    f.push *= Math.exp(-dt * 6);
    // the ground comes up slowly
    const room = f.v > 0 ? f.max - f.d : f.d;
    const lim = room * 3 + .002;
    f.d = Math.min(Math.max(f.max, f.d), Math.max(0, f.d + Math.sign(f.v) * Math.min(Math.abs(f.v), lim) * dt));
    if (f.max - f.d < 2e-4 && f.v > 0) f.d = f.max;
    return f.d;
  };
  f.nudge = x => { f.goal = null; f.push += x; };
  return f;
}
