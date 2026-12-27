// Joins the light artist's files (studio.js, materials.js, ruby.js) to the live scene.
import { Color, Matrix3, Matrix4, MeshBasicMaterial } from 'three';
import { makeStudio, SHARED } from './studio.js';
import { makeMaterial, finishFor, register } from './materials.js';
import * as ruby from '#ruby';

export function createLook(renderer, scene, { soft, level = soft ? 0 : 1 } = {}) {
  const studio = makeStudio({ level }), made = new Map(), m4 = new Matrix4(); studio.install(renderer);
  if (!ruby.ready) for (const [n, c] of [['ruby', '#7d0a22'], ['oil', '#c8a24a'], ['shellac', '#6b3a10']]) register(n, () => new MeshBasicMaterial({ color: c }));
  let mapped = 0; void Matrix3; void Color;
  return {
    studio, level,
    materialFor(id, { radius = 5, centre = [0, 0], finish } = {}) { const f = finish && finish.startsWith('=') ? finish.slice(1) : finishFor(id), k = id; if (!made.has(k)) made.set(k, makeMaterial(f, { part: id, level, radius, centre })); return made.get(k); },
    update({ camera, renderer, root, deep, roof, time, hand, fineAt, fineWidth, first, landing, wire }) {
      if (landing && SHARED.uLanding) SHARED.uLanding.value.set(landing.energy_J * 1e6, landing.since, landing.gap, landing.lies ? 1 : 0);
      if (landing?.tooth && SHARED.uToe) { SHARED.uToe.value.set(...landing.tooth); SHARED.uToothN.value.set(...landing.planes); }
      if (hand) SHARED.uRoom.value.setFromMatrix4(m4.makeRotationFromQuaternion(hand));
      if (first || (!soft && mapped++ % 6 === 0)) { const v = wire?.visible; if (wire) wire.visible = false; studio.look(renderer, root, { width: 48, fineAt, fineWidth }); if (wire) wire.visible = v; }
      studio.update({ camera, renderer, root, deep, roof, time });
    },
  };
}
