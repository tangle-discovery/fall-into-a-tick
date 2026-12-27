// The live watch: the crew's machine (machine.js) in this page's room, at this page's moment. Built behind the first picture.
import { Raycaster, Scene, SRGBColorSpace, NoToneMapping, WebGLRenderer, WebGLRenderTarget, Quaternion, Vector3 } from 'three';
import { openMachine } from '#machine';
import * as deepest from '#fathom';

export const probe = () => { const g = document.createElement('canvas').getContext('webgl2'), x = g?.getExtension('WEBGL_debug_renderer_info'), n = x ? g.getParameter(x.UNMASKED_RENDERER_WEBGL) : ''; g?.getExtension('WEBGL_lose_context')?.loseContext(); return n; };
export const bytesOf = id => { const e = document.getElementById(id), s = e.textContent.trim(); e.textContent = ''; return Uint8Array.fromBase64 ? Uint8Array.fromBase64(s) : Uint8Array.from(atob(s), c => c.charCodeAt(0)); };

export async function createScene({ canvas, soft, still, layout: lay, sim, controls, view, blade, spin, springShapes, perf, breathe }) {
  const renderer = new WebGLRenderer({ canvas, antialias: !soft || still, powerPreference: 'high-performance', alpha: false, stencil: true, preserveDrawingBuffer: !!soft }); renderer.outputColorSpace = SRGBColorSpace; renderer.toneMapping = NoToneMapping; renderer.setClearColor(0x0d0c0b, 1); await breathe();
  const M = await openMachine(bytesOf('geo-coarse'), { renderer, fine: () => bytesOf("geo-fine"), level: still ? 2 : soft || Math.min(innerWidth, innerHeight) < 600 ? 0 : 1 }), scene = new Scene(), camera = view.camera, S = { renderer, scene, M, ready: false }, v = new Vector3(), turnZ = new Quaternion(), Z = new Vector3(0, 0, 1);
  scene.add(M.group, blade.mesh); for (const g of [M.bench, M.holder, M.lights]) if (g) scene.add(g); M.group.matrixAutoUpdate = false; if (springShapes()) M.springShapes?.(springShapes()); await breathe();
  let shapes = springShapes();
  S.place = d => {
    const s = sim.state, t = s.train || {}; if (shapes !== springShapes()) M.springShapes?.(shapes = springShapes());
    M.group.matrix.copy(view.group); M.group.matrixWorldNeedsUpdate = true; M.holderYaw = view.yaw; M.lift = view.lift; if (M.holder) M.holder.quaternion.copy(turnZ.setFromAxisAngle(Z, view.yaw)); for (const g of [M.bench, M.holder]) if (g) g.visible = view.L > 5; M.group.updateMatrixWorld(true);
    M.pose({ balance: s.theta, lever: s.phi, escape: s.psi, fourth: t.fourth || 0, third: t.third || 0, centre: t.centre || 0, barrel: t.barrel || 0, cannon: (t.centre || 0) + spin.hands, winding: spin.crown * 13 / 56, stem: -spin.crown, pull: spin.pull, index: controls.indexDeg });
    M.refine?.(view.L, view.target);
  };
  // where on the screen something moves while the eye rests: the balance, and on the dial side the seconds hand
  const ring = [[...lay.positions.balance, .9, 6.1], [...lay.positions.balance, -.4, 6.1]], small = [[...lay.positions.fourth, -2.7, 3.6]];
  S.movers = () => { if (view.L < 13) return { x: 0, y: 0, w: view.W, h: view.H }; const up = view.turned.x ** 2 + view.turned.y ** 2 < .5; let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (const [x, y, z, r] of up ? ring : small) for (let i = 0; i < 12; i++) { const q = view.project({ x: x + r * Math.cos(i * Math.PI / 6), y: y + r * Math.sin(i * Math.PI / 6), z }); x0 = Math.min(x0, q.x); x1 = Math.max(x1, q.x); y0 = Math.min(y0, q.y); y1 = Math.max(y1, q.y); } x0 = Math.max(0, Math.floor(x0)); y0 = Math.max(0, Math.floor(y0)); return { x: x0, y: y0, w: Math.max(2, Math.min(view.W, Math.ceil(x1)) - x0), h: Math.max(2, Math.min(view.H, Math.ceil(y1)) - y0) }; };
  // is there metal between the eye and this point? Asked once when the eye comes to rest, so a name never points at what cannot be seen
  const ray = new Raycaster(), to = new Vector3(); S.hides = p => { to.copy(p).applyMatrix4(view.group).sub(camera.position); const far = to.length(); ray.ray.set(camera.position, to.normalize()); const h = M.under(ray.ray); return !!h && v.copy(h.point).applyMatrix4(view.group).distanceTo(camera.position) < far - Math.max(.05 * view.L, .3); };
  S.size = (w, h, scale) => { renderer.setPixelRatio(scale); renderer.setSize(w, h, false); };
  // below 0.1 mm the light artist's ray tracer (fathom.js) draws the stone, the tooth and the light under them, over this picture and then
  // instead of it. Its shader takes long to compile, so that starts as soon as the watch is on the screen and never on arrival; without
  // a graphics card it is not used live at all, the pictures of deep.js stand in for it
  let fathom = null; S.deepest = deepest; const traced = () => ({ mix: Math.min(1, Math.max(0, (.1 - view.L) / .04)), phi: sim.state.phi, psi: sim.state.psi, theta: sim.state.theta, landing: view.landing || { energy_J: 0, since: 1, gap: 1 }, time: sim.state.t, root: M.group });
  S.fathom = () => fathom; S.wake = async (force = false) => { if (fathom || !deepest.createFathom || (soft && !force)) return; const small = Math.min(innerWidth, innerHeight) < 600, F = deepest.createFathom({ geometry: globalThis.WATCH.geometry, level: soft || small ? 0 : 1, scale: soft || small ? .5 : 1 });
    if (F.compile) await F.compile(renderer, camera); const t = new WebGLRenderTarget(2, 2); renderer.setRenderTarget(t); F.render(renderer, camera, { ...traced(), mix: .001 }); renderer.setRenderTarget(null); renderer.getContext().flush(); await breathe(); t.dispose(); F.render(renderer, camera, { mix: 0 }); fathom = F; perf.fathom = Math.round(performance.now()); };
  S.under100 = () => !!fathom && view.L < .1;
  // rect, in css pixels from the top left: only this part of the picture is drawn again, the rest stays as it was
  S.paint = rect => { renderer.setScissorTest(!!rect); if (rect) renderer.setScissor(rect.x, view.H - rect.y - rect.h, rect.w, rect.h); const o = S.under100() ? traced() : null; if (!o || o.mix < 1) M.render(renderer, scene, camera); if (o) fathom.render(renderer, camera, o); };
  // warm up in a picture of a few pixels, so that every program is ready before it is needed
  S.size(16, 16, 1); S.place(0); const t = new WebGLRenderTarget(16, 16, { stencilBuffer: true }); renderer.setRenderTarget(t); M.render(renderer, scene, camera); renderer.setRenderTarget(null); renderer.getContext().flush(); await breathe(); t.dispose(); S.ready = true; return S;
}
