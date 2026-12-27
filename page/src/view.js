// Where the eye is. Pure geometry, no graphics card needed, so names and touch work from the first second.
import { Matrix4, PerspectiveCamera, Quaternion, Ray, Vector3 } from 'three';
import { eyeDistance, makePath, smooth, stations } from './fall.js';

export const rot2 = (a, x, y) => [x * Math.cos(a) - y * Math.sin(a), x * Math.sin(a) + y * Math.cos(a)];

// The six positions of the trade: which way is down in the movement frame (CONTRIBUTING.md). On the bench the dial is down.
const SIX = [['dial down', 0, 0, -1], ['crown up', -1, 0, 0], ['12 up', 0, 1, 0], ['crown down', 1, 0, 0], ['6 up', 0, -1, 0], ['dial up', 0, 0, 1]];
const G0 = 9.80665, TAU = 2 * Math.PI, wrap = a => a - TAU * Math.round(a / TAU);

export function createView({ layout, stones, geometry, sim }) {
  const P = layout.positions, cam = new PerspectiveCamera(30, 1, .1, 1000), eye = new Vector3(), tgt = new Vector3(), up = new Vector3(), q = new Quaternion(), one = new Quaternion(), m4 = new Matrix4(), Z = new Vector3(0, 0, 1);
  const inMove = (x, y) => { const [a, b] = rot2(layout.angle, x, y); return [a + P.pallet[0], b + P.pallet[1]]; };
  const rest = { o: inMove(...stones.entry.o), t: rot2(layout.angle, ...stones.entry.t), n: rot2(layout.angle, ...stones.entry.n) };
  // the locking face: corner o, s along it into the stone, n out of it, length l. The tooth's toe seen from there: s and h in mm.
  const E = geometry.escapement, F = E.stones.entry, [f0, f1] = F.locking_face, l = Math.hypot(f1[0] - f0[0], f1[1] - f0[1]), fs = [(f1[0] - f0[0]) / l, (f1[1] - f0[1]) / l], fn = F.normal_locking, lock = { o: inMove(...f0), s: rot2(layout.angle, ...fs), n: rot2(layout.angle, ...fn), l };
  const V = { lock, camera: cam, L: 250, look: 0, yaw: 0, tilt: 0, turnV: 0, tiltV: 0, held: false, rest: true, turned: new Quaternion(), group: new Matrix4(), lift: 0, raise: 0, aim: null, target: new Vector3(), stoneRest: rest, W: 1, H: 1, portrait: false, path: null };
  V.shape = (w, h, portrait) => { V.W = w; V.H = h; if (portrait !== V.portrait || !V.path) { V.portrait = portrait; V.path = stations({ ...layout, stone: { ...rest, w: stones.entry.w }, lock, portrait }); V.at = makePath(V.path, portrait); } };
  // The watch in the room. yaw turns it on the bench with its holder, tilt lifts it out and rolls it over the axis that lies across the
  // picture, as two hands would. The room is the movement frame of a watch lying in its holder with yaw 0; down is -z in it.
  const across = new Vector3(), qa = new Quaternion(), at = new Vector3(), size1 = new Vector3(1, 1, 1);
  const orient = () => { const e = V.path[0].eye, t = V.path[0].target; across.set(-(e.y - t.y), e.x - t.x, 0).normalize(); V.turned.setFromAxisAngle(across, V.tilt).multiply(qa.setFromAxisAngle(Z, V.yaw)); const a = Math.abs(wrap(V.tilt)); V.lift = Math.max(27 * smooth(0, .55, a), 30 * V.raise); V.group.compose(at.set(0, 0, V.lift), V.turned, size1); };
  V.gravity = () => { const v = at.set(0, 0, -G0).applyQuaternion(q.copy(V.turned).invert()); return [v.x, v.y, v.z]; };
  // the trade's name for how it lies, if it lies in one of the six positions
  V.stopName = () => { const g = V.gravity(); let best = null, bd = .9; for (const [n, ...d] of SIX) { const c = (g[0] * d[0] + g[1] * d[1] + g[2] * d[2]) / G0; if (c > bd) { bd = c; best = n; } } return best || 'leaning'; };
  V.turnBy = (dx, dy, dt) => { const k = 3.3 / Math.min(V.W, V.H), face = Math.cos(V.tilt) < -.2 ? -1 : 1, a = dx * k * face, b = dy * k; V.yaw += a; V.tilt += b; if (dt > 0) { const e = 1 - Math.exp(-dt / .05); V.turnV += (a / dt - V.turnV) * e; V.tiltV += (b / dt - V.tiltV) * e; } V.home = null; };
  // let go: it swings on a little; near one of the six positions it settles into it
  V.release = () => { V.held = false; V.home = null; const t = wrap(V.tilt + V.tiltV * .12), y = V.yaw + V.turnV * .12, near = (a, b, w) => Math.abs(wrap(a - b)) < w, R = Math.PI / 2;
    if (near(t, 0, .3)) V.home = { tilt: 0 }; else if (near(t, Math.PI, .34)) V.home = { tilt: Math.PI }; else for (const s of [R, -R]) if (near(t, s, .3)) { const q0 = Math.atan2(across.y, across.x), y0 = R * Math.round((y - q0) / R) + q0; V.home = { tilt: s, ...(near(y, y0, .3) ? { yaw: y0 } : {}) }; } };
  V.goTo = (tilt, yaw) => { V.held = false; V.turnV = V.tiltV = 0; V.home = { tilt, yaw }; };
  // returns true while it moves
  V.stepTurn = dt => { if (V.held) return true; const h = V.home, s = 1 - Math.exp(-dt * 5.5); let on = false; if (h) { if (h.tilt != null) { const e = wrap(h.tilt - V.tilt); V.tilt += e * s; on ||= Math.abs(e) > 8e-4; if (Math.abs(e) <= 8e-4) V.tilt = h.tilt; V.tiltV = 0; } if (h.yaw != null) { const e = wrap(h.yaw - V.yaw); V.yaw += e * s; on ||= Math.abs(e) > 8e-4; V.turnV = 0; } }
    V.yaw += V.turnV * dt; V.tilt += V.tiltV * dt; const f = Math.exp(-dt * 3.4); V.turnV *= f; V.tiltV *= f; if (Math.abs(V.turnV) + Math.abs(V.tiltV) > .004) on = true; else V.turnV = V.tiltV = 0; return on; };
  V.stonePoint = (k, u, w) => { const s = stones[k], x = s.o[0] + s.t[0] * u + s.n[0] * w, y = s.o[1] + s.t[1] * u + s.n[1] * w, [a, b] = rot2(sim.state.phi, x, y), [c, d] = inMove(a, b); return new Vector3(c, d, layout.zLever); };
  // the tooth that is over the stone now: { s, h } in mm on the locking face, and where its toe is in the movement
  V.tooth = () => { const S = sim.state; let best = null; for (let k = 0; k < E.escape_wheel.teeth; k++) { const at = S.psi + k * 2 * Math.PI / E.escape_wheel.teeth; let [x, y] = rot2(at, ...E.escape_wheel.toe); x += E.C_ep[0]; y += E.C_ep[1]; const [a, b] = rot2(-S.phi, x, y), u = a - f0[0], v = b - f0[1], s = u * fs[0] + v * fs[1], h = u * fn[0] + v * fn[1]; if (h > -.02 && s < .3 && s > -1 && (!best || h < best.h)) { const [X, Y] = inMove(x, y); best = { s, h, turn: at + layout.angle, at: [X, Y, layout.zWheel] }; } } return best; };
  // the tooth nearest to the place of landing, wherever it is: { s, h }
  V.toe = () => { const S = sim.state; let best = null, bd = 1e9; for (let k = 0; k < E.escape_wheel.teeth; k++) { let [x, y] = rot2(S.psi + k * 2 * Math.PI / E.escape_wheel.teeth, ...E.escape_wheel.toe); [x, y] = rot2(-S.phi, x + E.C_ep[0], y + E.C_ep[1]); const u = x - f0[0], v = y - f0[1], s = u * fs[0] + v * fs[1], h = u * fn[0] + v * fn[1], d = Math.hypot(s - .06, h); if (d < bd) { bd = d; best = { s, h }; } } return best; };
  V.toothPlanes = q => [...rot2(q.turn, ...E.escape_wheel.normal_plane), ...rot2(q.turn, ...E.escape_wheel.normal_front)];
  V.place = d => {
    const c = V.at(d, V.W / V.H), ride = smooth(.72, .9, d); cam.fov = c.fov; cam.near = c.near; cam.far = c.far; cam.aspect = V.W / V.H; cam.updateProjectionMatrix(); eye.copy(c.eye); tgt.copy(c.target); up.copy(c.up);
    if (ride > 0) { const a = sim.state.phi * ride; for (const p of [eye, tgt]) { const [x, y] = rot2(a, p.x - P.pallet[0], p.y - P.pallet[1]); p.x = x + P.pallet[0]; p.y = y + P.pallet[1]; } const [x, y] = rot2(a, up.x, up.y); up.x = x; up.y = y; }
    if (V.jolt) { const n = lock.n; eye.x += n[0] * V.jolt; eye.y += n[1] * V.jolt; tgt.x += n[0] * V.jolt * .6; tgt.y += n[1] * V.jolt * .6; }
    if (V.look) tgt.sub(eye).applyQuaternion(q.setFromAxisAngle(up, V.look)).add(eye);
    // far off the eye stays where it is in the room and the watch turns before it; coming near, it goes with the watch
    orient(); const w = 1 - smooth(.14, .42, d); q.copy(one).slerp(V.turned, 1 - w); for (const p of [eye, tgt, up]) p.applyQuaternion(q); const rise = V.lift * (.8 * w + 1 - w); eye.z += rise; tgt.z += rise;
    // The great fall leads to the ruby. With the blade in the watch, or its dial turned up, you come nearer to what lies under your fingers instead
    if (V.aim) { const A = V.aim, k = smooth(0, .22, d); c0.copy(A.at).applyMatrix4(V.group); d1.copy(A.dir).applyQuaternion(V.turned); u1.copy(A.up).applyQuaternion(V.turned); r1.crossVectors(u1, d1).normalize(); d1.applyQuaternion(q.setFromAxisAngle(r1, A.nod)).applyQuaternion(q.setFromAxisAngle(u1, A.swing));
      d0.copy(eye).sub(tgt).normalize().multiplyScalar(1 - k).addScaledVector(d1, k).normalize(); tgt.lerp(c0, k); eye.copy(tgt).addScaledVector(d0, eyeDistance(d)); up.multiplyScalar(1 - k).addScaledVector(u1, k).normalize(); const at0 = V.at(0, V.W / V.H).fov, f = Math.exp(Math.log(at0) * (1 - k) + Math.log(V.portrait ? 46 : 34) * k); cam.fov = f; cam.updateProjectionMatrix(); }
    m4.lookAt(eye, tgt, up); cam.quaternion.setFromRotationMatrix(m4); cam.position.copy(eye); cam.updateMatrixWorld(); V.L = eyeDistance(d); V.depth = d; if (V.aim) V.target.copy(V.aim.at); else V.target.copy(c.target); return cam;
  };
  const c0 = new Vector3(), d0 = new Vector3(), d1 = new Vector3(), u1 = new Vector3(), r1 = new Vector3();
  V.ray = (x, y) => { const o = new Vector3().setFromMatrixPosition(cam.matrixWorld), t = new Vector3(x / V.W * 2 - 1, 1 - y / V.H * 2, .5).unproject(cam); return new Ray(o, t.sub(o).normalize()); };
  const v = new Vector3(); V.project = p => { v.copy(p).applyMatrix4(V.group).project(cam); return { x: (v.x + 1) / 2 * V.W, y: (1 - v.y) / 2 * V.H, z: v.z }; };
  return V;
}
