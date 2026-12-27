// Where there is no graphics card the picture is made in two layers. While the eye rests, everything that stands still is drawn
// once, tile by tile, into a picture with depth; each frame then lays that picture down and draws only what moves. The balance
// keeps its beat and the bridges get sharp meanwhile. With a graphics card this file does nothing.
import { DepthTexture, GLSL3, HalfFloatType, Mesh, NearestFilter, OrthographicCamera, PlaneGeometry, RawShaderMaterial, Scene, UnsignedIntType, WebGLRenderTarget } from 'three';
void HalfFloatType;
export function createLayers(renderer, scene, camera, still, moving) {
  for (const o of still) o.layers.set(0); for (const o of moving) o.layers.set(1);
  const mat = new RawShaderMaterial({ glslVersion: GLSL3, depthTest: true, depthWrite: true, uniforms: { c: { value: null }, z: { value: null } }, vertexShader: 'in vec3 position; void main(){ gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: 'precision highp float; uniform sampler2D c; uniform highp sampler2D z; out vec4 o; void main(){ ivec2 p = ivec2(gl_FragCoord.xy); o = texelFetch(c, p, 0); gl_FragDepth = texelFetch(z, p, 0).r; }' });
  const quad = new Scene(), flat = new OrthographicCamera(-1, 1, 1, -1, 0, 1), m = new Mesh(new PlaneGeometry(2, 2), mat); m.frustumCulled = false; quad.add(m);
  const make = (w, h) => { const t = new WebGLRenderTarget(w, h, { minFilter: NearestFilter, magFilter: NearestFilter, generateMipmaps: false, depthTexture: new DepthTexture(w, h, UnsignedIntType) }); return t; };
  let front = null, back = null, key = '', backKey = '', tile = 0; const TILES = 10;
  const L = {}, canvas = renderer.domElement;
  const tileInto = (t, i, n) => { const y0 = Math.floor(t.height * i / n), y1 = Math.floor(t.height * (i + 1) / n); t.scissorTest = true; t.scissor.set(0, y0, t.width, y1 - y0); renderer.setRenderTarget(t); renderer.autoClear = true; camera.layers.set(0); renderer.render(scene, camera); camera.layers.enableAll(); renderer.setRenderTarget(null); };
  L.all = () => { camera.layers.enableAll(); renderer.autoClear = true; renderer.render(scene, camera); };
  const show = t => { mat.uniforms.c.value = t.texture; mat.uniforms.z.value = t.depthTexture; renderer.autoClear = true; renderer.render(quad, flat); renderer.autoClear = false; camera.layers.set(1); renderer.render(scene, camera); camera.layers.enableAll(); renderer.autoClear = true; };
  // k: a string that changes when the still layer must be drawn again; w, h: the size wanted. A new size is drawn behind the
  // old picture and swapped in when it is whole (resize() then sets the canvas). Returns true when the still layer was used.
  L.frame = (k, w, h, resize) => {
    const good = key === k && front && front.width === canvas.width && front.height === canvas.height;
    if (good && front.width === w && front.height === h) { show(front); return true; }
    const bk = `${k}|${w}|${h}`; if (backKey !== bk) { backKey = bk; tile = 0; if (back && (back.width !== w || back.height !== h)) { back.dispose(); back = null; } back ||= make(w, h); }
    tileInto(back, tile++, TILES);
    if (tile >= TILES) { const t = front; front = back; back = t; key = k; backKey = ''; if (w !== canvas.width || h !== canvas.height) resize(); show(front); return true; }
    if (good) show(front); else L.all(); return good;
  };
  // the same in one go, for the very first frame
  L.now = (k, w, h) => { if (front) front.dispose(); front = make(w, h); tileInto(front, 0, 1); key = k; show(front); };
  return L;
}
