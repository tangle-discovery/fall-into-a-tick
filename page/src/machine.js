// The machine: unpacks build/page/*.bin, sets every piece in its place, turns, cuts and takes it apart, and draws it with finish.js.
//
//   const M = await openMachine(coarse, { renderer, fine: () => Uint8Array, level });   // level 0 phone or software, 1 normal, 2 large
//   scene.add(M.group); each frame: M.pose({...}); M.refine(eye_mm, target); M.render(renderer, scene, camera)
//
// All pieces of one level lie in one buffer; a class of finish is one draw with a list of runs. Every point knows its piece, and a small table
// says where each piece stands. So 300 pieces are a dozen calls, and a piece can move, vanish or change its fineness at no cost.
import * as THREE from 'three';
import { MeshoptDecoder } from 'meshoptimizer/decoder';
import { shift, starts } from './apart.js'; import { sectioner, weld } from './section.js';
import { FINISH, SPRING, TENT, finishTable, maskMaterial, material, paintTent, rimMaterial, sectionMaterial } from './finish.js';

const ROWS = 10, CLEAR = c => c >= 3, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const inflate = async u8 => new Uint8Array(await new Response(new Blob([u8]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
const ease = x => x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x), nap = () => new Promise(r => setTimeout(r));

class Runs extends THREE.Mesh {          // one draw call out of a list of runs; three.js draws it as it draws its own BatchedMesh
  constructor(g, m, order) { super(g, m); this.isBatchedMesh = true; this.frustumCulled = false; this.matrixAutoUpdate = false; this.renderOrder = order; this._multiDrawStarts = new Int32Array(1024); this._multiDrawCounts = new Int32Array(1024); this._multiDrawCount = 0; this._multiDrawInstances = null; this._colorsTexture = null; this._matricesTexture = null; this._indirectTexture = null; this.raycast = () => { }; }
  clear() { this._multiDrawCount = 0; this.tris = 0; }
  add(start, count) { const i = this._multiDrawCount; if (i && this._multiDrawStarts[i - 1] + this._multiDrawCounts[i - 1] * 4 === start * 4) { this._multiDrawCounts[i - 1] += count; this.tris += count / 3; return; } this._multiDrawStarts[i] = start * 4; this._multiDrawCounts[i] = count; this._multiDrawCount = i + 1; this.tris += count / 3; }
  seal() { this.visible = this._multiDrawCount > 0; }
}

export async function openMachine(bytes, { renderer, fine, level = 1, out = 1, exposure = 1 } = {}) {
  await MeshoptDecoder.ready; const raw = await inflate(bytes), read = raw => { const n = new DataView(raw.buffer, raw.byteOffset).getUint32(0, true); return { head: JSON.parse(new TextDecoder().decode(raw.subarray(4, 4 + n))), base: 4 + n, raw }; };
  const F0 = read(raw), H = F0.head, NP = H.pieces.length, group = new THREE.Group(); group.name = 'machine'; group.matrixAutoUpdate = true;
  const nameOf = i => { const p = H.pieces[i], k = H.kinds[p.k].name; return p.i || H.pieces.some((q, j) => j !== i && q.k === p.k) ? `${k}.${p.i}` : k; };

  // ---- tables the shader reads
  const pieceData = new Float32Array(NP * 4 * ROWS), pieceTex = new THREE.DataTexture(pieceData, NP, ROWS, THREE.RGBAFormat, THREE.FloatType); pieceTex.needsUpdate = true; const row = (i, r) => 4 * (r * NP + i);
  const NQ = H.patches.length, qh = Math.ceil(NQ / 1024) * 2, patchData = new Float32Array(1024 * qh * 4); H.patches.forEach((p, i) => { const x = i & 1023, y = (i >> 10) * 2; patchData.set([p[0], p[1], p[2], p[5]], 4 * (y * 1024 + x)); patchData.set([p[3], p[4], p[6], (Math.imul(i + 1, 2654435761) >>> 0) / 4294967296], 4 * ((y + 1) * 1024 + x)); });
  const patchTex = new THREE.DataTexture(patchData, 1024, qh, THREE.RGBAFormat, THREE.FloatType); patchTex.needsUpdate = true; const tent = paintTent(renderer);
  const U = { uPiece: { value: pieceTex }, uPatch: { value: patchTex }, uMat: { value: finishTable(H.mats) }, uTent: { value: tent.texture }, uTentScale: { value: tent.scale }, uRoom: { value: new THREE.Matrix3() }, uEye: { value: V() }, uBlade: { value: new THREE.Vector4(0, 0, 1, 1e6) }, uPix: { value: .001 }, uExposure: { value: exposure }, uOut: { value: out }, uBend: { value: [new THREE.Matrix4(), new THREE.Matrix4(), new THREE.Matrix4()] }, uSky: { value: null }, uSkyLo: { value: V() }, uSkySize: { value: V(1, 1, 1) }, uBehind: { value: null }, uBody: { value: null }, uProj: { value: new THREE.Matrix4() } };

  const bodies = H.kinds.map((k, i) => k.body ? i : -1).filter(i => i >= 0), bodyData = new Float32Array(Math.max(1, bodies.length) * 13 * 4); bodies.forEach((k, x) => { const b = H.kinds[k].body, c = H.kinds[k].c, set = (r, v) => bodyData.set(v, 4 * (r * bodies.length + x)); if (b.t === 2) { set(0, [2, b.p.length, 0, 0]); b.p.forEach((p, i) => set(i + 1, p)); } else { const end = q => q[2] > .35 * b.r && isFinite(q[1]) ? q.slice(0, 3) : [0, 0, 0]; set(0, [1, 0, c[0], c[1]]); set(1, [b.r, b.z0, b.z1, b.h]); set(2, end(b.top)); set(3, end(b.low)); } });
  const bodyTex = new THREE.DataTexture(bodyData, Math.max(1, bodies.length), 13, THREE.RGBAFormat, THREE.FloatType); bodyTex.needsUpdate = true; U.uBody.value = bodyTex; H.pieces.forEach((p, i) => { pieceData[row(i, 8)] = bodies.indexOf(p.k) + 1; });

  // the light inside the watch: 64 x 64 x 18 places, each with a mean and a slope. Older packs have none: then it is open everywhere
  { const S = H.sky, [a, b, c] = S ? S.n : [1, 1, 1], d = new Uint8Array(a * b * c * 4).fill(255); if (S) { const s = raw.subarray(F0.base + S.at[0], F0.base + S.at[0] + S.at[1]), m = a * b * c; for (let k = 0; k < 4; k++) { let v = 0; for (let i = 0; i < m; i++) { v = v + s[k * m + i] & 255; if (!i) v = s[k * m]; d[4 * i + k] = Math.min(255, v * 4 + 2); } } U.uSkyLo.value.set(...S.lo); U.uSkySize.value.set(a * S.step[0], b * S.step[1], c * S.step[2]); } else for (let k = 1; k < 4; k++) d[k] = 128;
    const t = U.uSky.value = new THREE.Data3DTexture(d, a, b, c); t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = t.wrapR = THREE.ClampToEdgeWrapping; t.unpackAlignment = 1; t.needsUpdate = true; }

  // ---- one level into the graphics card. Every piece has its own copy of its points: 16 bytes each
  const levels = [], stats = { triangles: 0, calls: 0, levels: 0 }; let far = null;
  async function load(src, e, polite) {
    const at = r => src.raw.subarray(src.base + r[0], src.base + r[0] + r[1]), pos = new Uint8Array(e.nv * 8), nor = new Uint8Array(e.nv * 4), ao = new Uint8Array(e.nv * 4), idx = new Uint8Array(e.ni * 4);
    MeshoptDecoder.decodeGltfBuffer(pos, e.nv, 8, at(e.pos), 'ATTRIBUTES'); if (polite) await nap(); MeshoptDecoder.decodeGltfBuffer(nor, e.nv, 4, at(e.nor), 'ATTRIBUTES'); MeshoptDecoder.decodeGltfBuffer(ao, e.nv, 4, at(e.ao), 'ATTRIBUTES'); if (polite) await nap(); MeshoptDecoder.decodeGltfBuffer(idx, e.ni, 4, at(e.idx), 'TRIANGLES'); if (polite) await nap();
    const byKind = new Map(e.runs.map((r, i) => [r[0], [r, e.box[i]]])); let nv = 0, ni = 0; H.pieces.forEach(p => { const k = byKind.get(p.k); if (k) { nv += k[0][2]; for (let c = 5; c < k[0].length; c += 2) ni += k[0][c]; } });
    const P = new Uint16Array(nv * 4), N = new Int16Array(nv * 2), X = new Uint16Array(nv * 2), I = new Uint32Array(ni), sp = new Uint16Array(pos.buffer), sn = new Int16Array(nor.buffer), si = new Uint32Array(idx.buffer), runs = []; let v = 0, i = 0; const nm = 32767 / ((1 << (e.l ? 9 : 8)) - 1);
    for (let p = 0; p < NP; p++) { const k = byKind.get(H.pieces[p].k); if (!k) { runs.push(null); continue; } const [r, box] = k, v0 = r[1], n = r[2]; P.set(sp.subarray(4 * v0, 4 * (v0 + n)), 4 * v); for (let q = 0; q < n; q++) { N[2 * (v + q)] = Math.round(sn[2 * (v0 + q)] * nm); N[2 * (v + q) + 1] = Math.round(sn[2 * (v0 + q) + 1] * nm); X[2 * (v + q)] = p; X[2 * (v + q) + 1] = Math.min(255, ao[4 * (v0 + q)] * (e.q || 7)) | Math.min(255, ao[4 * (v0 + q) + 1] * (e.q || 7)) << 8; }
      const R = []; let s = r[3]; for (let c = 4; c < r.length; c += 2) { const m = r[c + 1]; R.push([r[c], i, m]); for (let q = 0; q < m; q++) I[i + q] = si[s + q] - v0 + v; i += m; s += m; } runs.push(R); pieceData.set(box, row(p, [3, 6, 7][e.l])); v += n; if (polite && p % 40 === 39) await nap(); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 4)); g.setAttribute('normal', new THREE.BufferAttribute(N, 2, true)); g.setAttribute('aux', new THREE.BufferAttribute(X, 2)); g.setIndex(new THREE.BufferAttribute(I, 1)); g.boundingSphere = new THREE.Sphere(V(), 60);
    const L = { l: e.l, err: e.err, errs: runs.map((r, p) => { const k = byKind.get(H.pieces[p].k); return k && e.errs ? e.errs[e.runs.indexOf(k[0])] : e.err; }), runs, g, U: { ...U, uRow: { value: [3, 6, 7][e.l] } }, draws: [] }; L.mats = mats(L.U); L.depth = new Runs(g, L.mats.depth, -2); L.draws = [0, 1, 2].map(c => new Runs(g, L.mats.metal, 0)); const clear = new Runs(g, L.mats.clear, 5); L.draws.push(clear, clear); clear.onBeforeRender = behind; group.add(L.depth, ...L.draws.slice(0, 4)); levels[e.l] = L; stats.levels = levels.filter(Boolean).length; L.P = P; L.I = I; return { P, I, runs };
  }
  const mats = u => ({ depth: material('depth', u, { level }), metal: material('metal', u, { level }), clear: material('clear', u, { level }) }), cutMats = u => ({ depth: material('depth', u, { level, cut: true }), metal: material('metal', u, { level, cut: true }), clear: material('clear', u, { level, cut: true }) });
  far = await load(F0, H.levels[0]);

  // ---- what each piece is
  const parts = new Map(), P = H.pieces.map((p, i) => {
    const k = H.kinds[p.k], q = { ...p, i, id: nameOf(i), kind: k.name, sub: k.sub, clear: k.clear, home: p.at, whole: k.sub === 'bench', off: V(), turns: [], out: V(), pop: 0, hide: false, tri: far.runs[i] || [], m: new Float32Array(12) }; const box = pieceData.subarray(row(i, 3), row(i, 3) + 4), lo = V(1e9, 1e9, 1e9), hi = V(-1e9, -1e9, -1e9), ll = V(1e9, 1e9, 1e9), lh = V(-1e9, -1e9, -1e9), c = Math.cos(p.at[3]), s = Math.sin(p.at[3]);
    if (k.name === 'hairspring') { ll.set(-4.4, -4.4, .35); lh.set(4.4, 4.4, .55); lo.set(p.at[0] - 4.4, p.at[1] - 4.4, .35); hi.set(p.at[0] + 4.4, p.at[1] + 4.4, .55); q.spring = true; }
    for (const [, a, n] of q.tri) for (let j = a; j < a + n; j++) { const v = far.I[j], x = far.P[4 * v] * box[3] + box[0], y = far.P[4 * v + 1] * box[3] + box[1], z = far.P[4 * v + 2] * box[3] + box[2]; ll.min(tmp.set(x, y, z)); lh.max(tmp); tmp.set(c * x - s * y + p.at[0], s * x + c * y + p.at[1], z + p.at[2]); lo.min(tmp); hi.max(tmp); }
    q.box = new THREE.Box3(lo, hi); q.own = new THREE.Box3(ll, lh); q.mid = ll.clone().add(lh).multiplyScalar(.5); q.rad = lh.distanceTo(ll) / 2; q.centre = lo.clone().add(hi).multiplyScalar(.5);
    const e = lh.clone().sub(ll), main = q.spring ? 'hairspring' : mainOf(k, H.mats, H.patches, far, q), bulk = q.spring ? FINISH.hairspring.c : bulkOf(k, main); pieceData.set([...bulk, Math.max(.02, Math.min(e.x, e.y, e.z))], row(i, 5)); pieceData.set([/^(ruby|oil|grease|glass|shellac)/.test(main) ? 1 : /^(dial|engraving|lume|wood|leather|felt|rubber)/.test(main) ? 2 : 0, /plated/.test(k.mat || '') ? 1 : 0, 0, 0], row(i, 9));
    parts.set(q.id, { sub: k.sub, kind: k.name, index: p.i, moves: p.m, box: q.box, centre: q.centre, order: p.n ?? 0, material: k.mat, bench: k.sub === 'bench' }); return q; });
  const byId = new Map(P.map(p => [p.id, p])), find = id => byId.get(id) || byId.get(id + '.0'), ofKind = id => { const p = find(id); return p ? P.filter(q => q.kind === p.kind && (p.id === id || q.i === p.i)) : []; };
  for (const p of P) if (p.id.endsWith('.0')) parts.set(p.kind, parts.get(p.id));

  // ---- pose: every group turns about its arbor, from its drawn zero
  const A = H.arbors, POSE = H.pose, now = { escape: 0, lever: 0, balance: 0, fourth: 0, third: 0, centre: 0, barrel: 0, cannon: null, winding: 0, stem: 0, click: 0, pull: 0, index: 0 }; Object.assign(now, POSE, { mainspring: undefined });
  const turnOf = m => { switch (m) {
    case 'escape': case 'lever': case 'balance': case 'fourth': case 'third': case 'centre': case 'barrel': return [A[m === 'lever' ? 'pallet' : m], now[m] - (POSE[m] || 0)];
    case 'mainspring': return [A.barrel, now.barrel - (POSE.barrel || 0)]; case 'regulator': return [A.balance, 0]; } return null; };
  // crown, stem, keyless works, winding and hands: tables and factors of build/crew/keyless_moves.json (crew/keyless_moves.py found them from contact)
  const KL = H.keyless, hands = KL ? Object.entries(KL.groups).map(([k, g]) => Object.assign(g, { k, a: 0, s: 0, b: 0, no: 1 + Object.keys(KL.bends).indexOf(k) })) : []; for (const g of hands) for (const i of g.p) P[i].hand = g;
  if (KL) U.uBend.value = Object.values(KL.bends).map(q => new THREE.Matrix4().fromArray(q.kind === 'beam' ? [...q.root, ...q.along, ...q.push, q.length, 0, ...q.side[0], ...q.side[1], 0, 0, 0, 0] : [...q.centre, q.start, q.sweep, q.radius, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0]));
  const read1 = (x, xs, v) => { if (x <= xs[0]) return v[0]; for (let i = 1; i < xs.length; i++) if (x <= xs[i]) return v[i - 1] + (v[i] - v[i - 1]) * (x - xs[i - 1]) / Math.max(xs[i] - xs[i - 1], 1e-9); return v[v.length - 1]; };
  function works() { if (!KL) return; const by = KL.groups, { pull: p, wind: w, set: t } = KL, add = (T, x, xs) => { for (const [n, q] of [['shift', 's'], ['angle', 'a'], ['bend', 'b']]) for (const k in T[n] || {}) by[k][q] += read1(x, xs, T[n][k]); }; for (const g of hands) g.a = g.s = g.b = 0;
    const wound = now.winding / w.per_stem.ratchet_wheel, out = Math.max(0, Math.min(1, now.pull)); add(p, out, p.out); if (out < .02) { const f = ((now.stem - wound) / w.tooth % 1 + 1) % 1; if (f > 1e-4 && f < 1 - 1e-4) add(w.slip, f, w.slip.rel); } if (now.click > 0) add(w.click, now.click, w.click.e);
    for (const k in w.per_stem) by[k].a += k === 'stem' || k === 'sliding_pinion' ? now.stem : wound * w.per_stem[k]; const h = cannon() / t.per_stem.cannon_pinion; for (const k in t.per_stem) if (k !== 'stem' && k !== 'sliding_pinion') by[k].a += h * t.per_stem[k]; }
  const cannon = () => now.cannon ?? now.centre - (POSE.centre || 0);
  const M4 = new THREE.Matrix4(), G4 = new THREE.Matrix4(), was4 = new THREE.Matrix4(), T4 = new THREE.Matrix4(), R4 = new THREE.Matrix4();
  function place(p) {
    M4.makeRotationZ(p.home[3]); M4.setPosition(p.home[0], p.home[1], p.home[2]); const t = turnOf(p.m);
    if (t && t[1]) about(t[0], t[1]);
    if (p.m === 'regulator' && now.index && /index|pin_holder|key|regulator_pin/.test(p.kind)) about(A.balance, now.index * Math.PI / 180);
    const g = p.hand; let bent = 0; if (g) { if (g.axis) { const { point: c, dir: u } = g.axis; T4.makeTranslation(-c[0], -c[1], -c[2]); M4.premultiply(T4); R4.makeRotationAxis(tmp.set(...u), g.a); M4.premultiply(R4); T4.makeTranslation(c[0] + u[0] * g.s, c[1] + u[1] * g.s, c[2] + u[2] * g.s); M4.premultiply(T4); } else if (Math.abs(g.b) > 1e-5) bent = 8 * g.no + g.b; }
    for (let k = 0; k < p.turns.length; k += 3) { const c = p.turns[k + 1], u = p.turns[k + 2]; T4.makeTranslation(-c[0], -c[1], -c[2]); M4.premultiply(T4); R4.makeRotationAxis(tmp.set(...u), p.turns[k]); M4.premultiply(R4); T4.makeTranslation(...c); M4.premultiply(T4); }
    const e = M4.elements; e[12] += p.off.x + p.out.x; e[13] += p.off.y + p.out.y; e[14] += p.off.z + p.out.z; if (p.sub === 'bench') { if (/^(movement_holder|holder_)/.test(p.kind) && M.holderYaw) M4.premultiply(R4.makeRotationZ(M.holderYaw)); M4.premultiply(G4); p.pop = Math.min(1, M.lift / 24); }      // the bench stays in the room while the watch is lifted and turned
    for (let r = 0; r < 3; r++) pieceData.set([e[r], e[r + 4], e[r + 8], e[r + 12]], row(p.i, r)); pieceData[row(p.i, 4)] = p.pop; pieceData[row(p.i, 4) + 2] = p.whole ? 1 : 0; pieceData[row(p.i, 4) + 3] = bent;
    p.now = (p.now || V()).copy(p.mid).applyMatrix4(M4);
  }
  function about(c, a) { T4.makeTranslation(-c[0], -c[1], 0); M4.premultiply(T4); R4.makeRotationZ(a); M4.premultiply(R4); T4.makeTranslation(c[0], c[1], 0); M4.premultiply(T4); }
  const moved = new Set(P); let stale = true; const placeAll = () => { if (group.matrixAutoUpdate) group.updateMatrix(); G4.copy(group.matrix).invert(); works(); for (const p of P) place(p); stale = false; pieceTex.needsUpdate = true; };
  // ---- apart: every way is a list [event, from, to, dx, dy, dz, turn]; the events that count are set one after another, each beginning before the last has ended
  const EV = H.apart.ev || []; let apartKey = ''; const kindEvent = id => find(id)?.n ?? -1;
  function apart(x, id = null) {
    const only = id ? kindEvent(id) : null, key = `${x} ${id}`; if (only === -1) return M.left; if (key === apartKey) return M.left; apartKey = key; const { at, list } = starts(H.apart, x, only), left = [], o = [0, 0, 0];
    for (const p of P) { p.turns.length = 0; o[0] = o[1] = o[2] = 0; if (p.w) shift(p.w, at, o, p.turns); p.off.set(...o); p.pop = Math.min(1, p.off.length() / 4); }
    for (const p of P) if (!p.w || p.off.lengthSq() < 1e-6) { let b = 0; const O = above(p); for (const q of O) b += P[q].pop; p.pop = O.length ? b / O.length : 0; }      // what stays behind is lit when its neighbours have gone
    list.forEach(e => { if (at[e] > .02) for (const p of P) if (p.n === e && p.w && !p.r) left.push(p.id); }); M.left = left; stale = true; return left;
  }
  const near = new Map(); function above(p) { let O = near.get(p.i); if (!O) { O = P.filter(q => q !== p && q.w && !q.clear && q.sub !== 'bench' && q.box.min.x < p.box.max.x && q.box.max.x > p.box.min.x && q.box.min.y < p.box.max.y && q.box.max.y > p.box.min.y && q.rad > .15 * p.rad).map(q => q.i); near.set(p.i, O); } return O; }
  function need(id) { const n = kindEvent(id), out = []; if (n < 0) return out; const me = find(id).id; for (const e of starts(H.apart, 1, n).list) for (const p of P) if (!p.r && p.id !== me && !out.includes(p.id) && (p.n === e || p.w?.some(w => w[0] === e))) out.push(p.id); return out; }

  // ---- the hairspring, bent in the vertex shader from a table of shapes
  const coil = P.find(p => p.spring), SPAN = 5.9, SP = { uShapes: { value: null }, uSpring: { value: new THREE.Vector4(0, 2, 2, SPAN) }, uStrip: { value: new THREE.Vector4(coil?.i || 0, H.patches.findIndex(p => H.mats[p[0]] === 'hairspring'), .45, 0) } }; let strip = null, table = null;
  function springShapes(S) { const { n, m, data, height: h = .2, thickness: w = .045 } = S; if (!coil) return; const a = new Float32Array(n * m * 2); a.set(data); table = { n, m, data: a }; SP.uShapes.value?.dispose(); const t = SP.uShapes.value = new THREE.DataTexture(a, m, n, THREE.RGFormat, THREE.FloatType); t.needsUpdate = true; SP.uSpring.value.set(now.balance, m, n, SPAN); if (strip?.m === m) return; if (strip) { group.remove(strip.depth, strip.mesh); strip.g.dispose(); }
    const b = .016, sec = [], per = level ? 6 : 3, rings = (m - 1) * per + 1; for (const [x, z, s] of [[1, 1, 0], [-1, 1, 1], [-1, -1, 2], [1, -1, 3]]) for (const q of [0, 1, 2]) { const a = (s + q / 2) * Math.PI / 2; sec.push([x * w / 2 * (q === 1 ? .82 : Math.abs(Math.cos(a)) > .5 ? 1 : .35), z * (h / 2 - b) + b * Math.sin(a), Math.cos(a), Math.sin(a)]); }
    const K = sec.length, V_ = new Float32Array(rings * K * 3), N = new Float32Array(rings * K * 2), I = []; for (let r = 0; r < rings; r++) for (let k = 0; k < K; k++) { V_.set([r / per, sec[k][0], sec[k][1]], 3 * (r * K + k)); N.set([sec[k][2], sec[k][3]], 2 * (r * K + k)); if (r + 1 < rings) { const o = r * K, e = (k + 1) % K; I.push(o + k, o + K + k, o + K + e, o + k, o + K + e, o + e); } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(V_, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 2)); g.setIndex(new THREE.BufferAttribute(new Uint32Array(I), 1)); g.boundingSphere = new THREE.Sphere(V(), 60); const u = { ...U, ...SP }, mk = cut => ({ depth: material('depth', u, { level, cut, vertex: SPRING }), metal: material('metal', u, { level, cut, vertex: SPRING }) });
    strip = { m, g, mk, mats: mk(false), tris: I.length / 3 }; strip.depth = new THREE.Mesh(g, strip.mats.depth); strip.mesh = new THREE.Mesh(g, strip.mats.metal); strip.depth.renderOrder = -2; for (const q of [strip.depth, strip.mesh]) { q.frustumCulled = false; q.matrixAutoUpdate = false; q.raycast = () => { }; } group.add(strip.depth, strip.mesh); }
  function coilAt(th) { const { n, m, data } = table, f = Math.min(n - 1.0001, Math.max(0, (th + SPAN) / (2 * SPAN) * (n - 1))), i = f | 0, t = f - i, o = []; for (let j = 0; j < m; j++) { const x = data[2 * (i * m + j)] * (1 - t) + data[2 * ((i + 1) * m + j)] * t, y = data[2 * (i * m + j) + 1] * (1 - t) + data[2 * ((i + 1) * m + j) + 1] * t, a = th * (1 - j / (m - 1)), c = Math.cos(a), s = Math.sin(a); o.push([x * c - y * s, x * s + y * c]); } return o; }
  if (H.spring) { const at = H.spring.at, q = new Int16Array(raw.slice(F0.base + at[0], F0.base + at[0] + at[1]).buffer), d = new Float32Array(q.length); for (let i = 0; i < q.length; i++) d[i] = q[i] / 6000; springShapes({ ...H.spring, data: d }); }

  // ---- light: the lamps go round with the eye and lean so that level faces mirror the back card at any height of the eye; the watch turns and tilts under them, unless the page says otherwise
  const tilt = new THREE.Matrix4(), Rm = new THREE.Matrix4(); let roomQ = null; const eye = V(), inv = new THREE.Matrix4(), size = new THREE.Vector2(), frustum = new THREE.Frustum(), pv = new THREE.Matrix4(), ball = new THREE.Sphere();
  let yaw0 = 0, lift0 = 0, blade = null, copy = null, minLevel = 0, want = 0;
  function behind(r) { r.getDrawingBufferSize(size); if (!copy || copy.image.width !== size.x || copy.image.height !== size.y) { copy?.dispose(); copy = new THREE.FramebufferTexture(size.x, size.y); copy.minFilter = copy.magFilter = THREE.LinearFilter; copy.generateMipmaps = false; } r.copyFramebufferToTexture(copy); U.uBehind.value = copy; }
  function prepare(renderer, camera) {
    if (!was4.equals(group.matrix) || M.holderYaw !== yaw0 || M.lift !== lift0) { was4.copy(group.matrix); yaw0 = M.holderYaw; lift0 = M.lift; stale = true; } if (stale) placeAll(); group.updateWorldMatrix(true, false); camera.updateMatrixWorld(); inv.copy(group.matrixWorld).invert(); eye.setFromMatrixPosition(camera.matrixWorld); U.uEye.value.copy(eye).applyMatrix4(inv); renderer.getDrawingBufferSize(size); U.uPix.value = 2 / camera.projectionMatrix.elements[5] / size.y;
    if (roomQ) Rm.makeRotationFromQuaternion(roomQ); else { const up = Math.asin(Math.max(.14, Math.min(.996, camera.matrixWorld.elements[10]))); Rm.extractRotation(camera.matrixWorldInverse); Rm.premultiply(tilt.makeRotationX(Math.PI / 2 - (2 * up - TENT.level * Math.PI / 180))); } Rm.multiply(R4.extractRotation(group.matrixWorld)); U.uRoom.value.setFromMatrix4(Rm); pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse).multiply(group.matrixWorld); U.uProj.value.copy(pv); frustum.setFromProjectionMatrix(pv);
    for (const L of levels) if (L) { L.depth.clear(); for (const d of L.draws) d.clear(); } let tris = 0;
    if (strip) strip.depth.visible = strip.mesh.visible = !coil.hide && frustum.intersectsSphere(ball.set(coil.now, 4.4));
    for (const p of P) { p.cutNow = false; if (p.hide || p.spring) continue; ball.center.copy(p.now); ball.radius = p.rad; if (!frustum.intersectsSphere(ball)) continue; p.cutNow = false; if (blade && !p.whole && blade.normal.dot(p.now) - p.rad > U.uBlade.value.w) continue;
      const cut = blade && !p.whole && Math.abs(blade.normal.dot(p.now) - U.uBlade.value.w) < p.rad, d = Math.max(U.uEye.value.distanceTo(p.now) - p.rad, .02), half = U.uPix.value * d * .5; let l = 0; while (l < 2 && levels[l + 1]?.runs[p.i] && (levels[l].errs[p.i] > half || (cut && l === 0))) l++; if (l < 2 && levels[l].errs[p.i] > half && !p.whole) want = Math.max(want, l + 1);
      p.lv = l; p.cutNow = cut; const L = levels[l]; for (const [c, s, n] of L.runs[p.i]) { L.draws[c].add(s, n); if (c < 3) L.depth.add(s, n); tris += n / 3; } }
    let calls = 0; for (const L of levels) if (L) { L.depth.seal(); for (const d of new Set(L.draws)) d.seal(); calls += (L.depth.visible ? 1 : 0) + [...new Set(L.draws)].filter(d => d.visible).length; } section(); if (open_?.face.visible) { calls += 2; tris += open_.face.geometry.index.count / 3; } if (strip?.mesh.visible) { calls += 2; tris += strip.tris; } stats.triangles = Math.round(tris); stats.calls = calls;
  }

  // ---- the opened faces: true sections, cut again only where something moved
  const knife = sectioner(), solids = new Map(); let open_ = null; function section() {
    if (!blade) { if (open_) open_.face.visible = open_.edge.visible = false; return; } const n = blade.normal, w = U.uBlade.value.w, list = []; for (const p of P) { if (p.hide || p.spring || p.whole || !p.cutNow || !(p.lv >= 0)) continue; const L = levels[p.lv], key = `${p.k} ${p.lv}`, m = p.rows ||= new Float32Array(12); for (let r = 0; r < 3; r++) m.set(pieceData.subarray(row(p.i, r), row(p.i, r) + 4), 4 * r); const at = pieceData.subarray(row(p.i, [3, 6, 7][p.lv]), row(p.i, [3, 6, 7][p.lv]) + 4), runs = L.runs[p.i].map(q => [q[1], q[2]]); list.push({ id: p.i, key: p.lv, m, size: p.bulk ||= Math.max(1e-6, (p.own.max.x - p.own.min.x) * (p.own.max.y - p.own.min.y) * (p.own.max.z - p.own.min.z)), solid: () => { let q = solids.get(key); if (!q) solids.set(key, q = weld(L.P, L.I, runs, at)); return q; } }); }
    const S = knife.cut(list, { n: [n.x, n.y, n.z], w }); if (!open_) { const mk = (C, m, o) => { const x = new C(new THREE.BufferGeometry(), m); x.frustumCulled = false; x.matrixAutoUpdate = false; x.renderOrder = o; x.raycast = () => { }; group.add(x); return x; }; open_ = { face: mk(THREE.Mesh, sectionMaterial(U, false, level), 3), edge: mk(THREE.LineSegments, sectionMaterial(U, true, level), 4) }; S.changed = true; } open_.face.visible = open_.edge.visible = S.idx.length > 0; if (!S.changed) return;
    const A = (g, k, a, c) => g.setAttribute(k, new THREE.BufferAttribute(a, c)); for (const [o, x, i, d] of [[open_.face, S.pos, S.id, S.idx], [open_.edge, S.line, S.lineId, null]]) { o.geometry.dispose(); const g = o.geometry = new THREE.BufferGeometry(); A(g, 'position', x, 3); A(g, 'piece', i, 1); if (d) g.setIndex(new THREE.BufferAttribute(d, 1)); } }

  // ---- finger
  const ray2 = new THREE.Ray(), a3 = V(), b3 = V(), c3 = V(), hit3 = V(), tmp2 = V(); const im = new THREE.Matrix4();
  function under(ray) {
    const R = (ray.ray || ray).clone().applyMatrix4(inv.copy(group.matrixWorld).invert()), scale = 1; void scale; let best = 1e9, who = null, at = null;
    for (const p of P) { if (p.hide) continue; ball.center.copy(p.now); ball.radius = p.rad + .02; if (!R.intersectsSphere(ball) || R.origin.distanceTo(p.now) - p.rad > best) continue; const m = row(p.i, 0), d = pieceData; im.set(d[m], d[m + 1], d[m + 2], d[m + 3], d[row(p.i, 1)], d[row(p.i, 1) + 1], d[row(p.i, 1) + 2], d[row(p.i, 1) + 3], d[row(p.i, 2)], d[row(p.i, 2) + 1], d[row(p.i, 2) + 2], d[row(p.i, 2) + 3], 0, 0, 0, 1);
      ray2.copy(R).applyMatrix4(tmp4.copy(im).invert()); if (!ray2.intersectsBox(p.own)) continue; const b = pieceData.subarray(row(p.i, 3), row(p.i, 3) + 4), get = (v, o) => o.set(far.P[4 * v] * b[3] + b[0], far.P[4 * v + 1] * b[3] + b[1], far.P[4 * v + 2] * b[3] + b[2]);
      for (const [, s, n] of p.tri) for (let j = s; j < s + n; j += 3) if (ray2.intersectTriangle(get(far.I[j], a3), get(far.I[j + 1], b3), get(far.I[j + 2], c3), !blade, hit3)) { tmp2.copy(hit3).applyMatrix4(im); if (blade && !p.whole && blade.normal.dot(tmp2) > U.uBlade.value.w) continue; const d = tmp2.distanceTo(R.origin); if (d < best) { best = d; who = p; at = tmp2.clone(); } } }
    if (coil && !coil.hide && table) { const e = pieceData, o = row(coil.i, 0), z = .45 + e[row(coil.i, 2) + 3], cx = e[o + 3], cy = e[row(coil.i, 1) + 3], t = (z - R.origin.z) / R.direction.z; if (t > 0 && t < best + .3) { const x = R.origin.x + R.direction.x * t - cx, y = R.origin.y + R.direction.y * t - cy, h = Math.hypot(x, y); if (h > .6 && h < 4.5) { const C = coilAt(now.balance); let d = 1; for (let j = 0; j + 1 < C.length; j++) { const [a, b] = C[j], ux = C[j + 1][0] - a, uy = C[j + 1][1] - b, f = Math.max(0, Math.min(1, ((x - a) * ux + (y - b) * uy) / (ux * ux + uy * uy))); d = Math.min(d, Math.hypot(x - a - ux * f, y - b - uy * f)); } if (d < Math.max(.05, U.uPix.value * t * 5)) { who = coil; at = V(x + cx, y + cy, z); } } } }
    if (blade) { const n = blade.normal, k = n.dot(R.direction), t = k < 0 ? (U.uBlade.value.w - n.dot(R.origin)) / k : -1; if (t > 0 && t < best + 1e-4) { tmp2.copy(R.direction).multiplyScalar(t).add(R.origin); const i = knife.at([tmp2.x, tmp2.y, tmp2.z]); if (i >= 0) { who = P[i]; at = tmp2.clone(); } } }
    return who ? { id: who.id, point: at } : null;
  }

  // ---- finer levels, in the background and in small bites
  let coming = null; const refine = () => { if (coming || !fine || want < 1) return coming; coming = (async () => { const S = read(await inflate(await fine())); for (const e of S.head.levels) { await load(S, e, true); stale = true; if (blade) recut(); } })().catch(e => { console.error('finer levels', e); }); return coming; };
  const recut = () => { for (const L of levels) if (L) { const on = !!blade; if (on && !L.cut) L.cut = cutMats(L.U); const m = on ? L.cut : L.mats; L.depth.material = m.depth; L.draws[0].material = L.draws[1].material = L.draws[2].material = m.metal; L.draws[3].material = m.clear; } if (strip) { if (blade && !strip.cut) strip.cut = strip.mk(true); const m = blade ? strip.cut : strip.mats; strip.depth.material = m.depth; strip.mesh.material = m.metal; } };

  // ---- the line of light round one part (one more draw, and one over the whole picture, only while something is shown)
  let shown = [], rimOf = null; function rim(r, camera) {
    const T = rimOf ||= { scene: new THREE.Scene(), flat: new THREE.Scene(), cam: new THREE.Camera(), rt: null, m: [], quad: new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3)), rimMaterial()) }; if (!T.quad.parent) { T.quad.frustumCulled = false; T.flat.add(T.quad); T.scene.matrixWorldAutoUpdate = false; }
    r.getDrawingBufferSize(size); const w = Math.ceil(size.x), h = Math.ceil(size.y); if (!T.rt || T.rt.width !== w || T.rt.height !== h) { T.rt?.dispose(); T.rt = new THREE.WebGLRenderTarget(w, h, { depthBuffer: false, format: THREE.RedFormat, type: THREE.UnsignedByteType }); } for (const m of T.m) if (m) m.visible = false;
    for (const L of levels) if (L) { const cut = blade ? 1 : 0, id = L.l * 2 + cut; let m = T.m[id]; if (!m) { m = T.m[id] = new Runs(L.g, maskMaterial(L.U, { cut: !!cut, level }), 0); T.scene.add(m); } m.clear(); for (const p of shown) if (!p.hide && !p.spring && p.lv === L.l && L.runs[p.i]) for (const [, s, n] of L.runs[p.i]) m.add(s, n); m.seal(); m.matrixWorld.copy(group.matrixWorld); }
    if (strip) { const id = 6 + (blade ? 1 : 0); let m = T.m[id]; if (!m || m.geometry !== strip.g) { if (m) T.scene.remove(m); m = T.m[id] = new THREE.Mesh(strip.g, maskMaterial({ ...U, ...SP }, { cut: !!blade, vertex: SPRING, level })); m.frustumCulled = false; T.scene.add(m); } m.visible = shown.some(p => p.spring && !p.hide); m.matrixWorld.copy(group.matrixWorld); }
    const to = r.getRenderTarget(), auto = r.autoClear, c = r.getClearColor(new THREE.Color()), a = r.getClearAlpha(); r.setRenderTarget(T.rt); r.setClearColor(0, 0); r.autoClear = true; r.render(T.scene, camera); r.setRenderTarget(to); r.setClearColor(c, a); r.autoClear = false; const q = T.quad.material.uniforms, px = Math.max(1, r.getPixelRatio()); q.uMask.value = T.rt.texture; q.uStep.value.set(px / w, px / h); r.render(T.flat, T.cam); r.autoClear = auto; }

  const M = {
    holderYaw: 0, lift: 0, group, parts, stats, uniforms: U, pieces: P,
    pose(o = {}) { for (const k in o) if (k in now && o[k] !== undefined) now[k] = o[k]; if (o.spring) springShapes(o.spring); SP.uSpring.value.x = now.balance; stale = true; },
    refine, springShapes,
    blade(b) { if (!b) { const had = blade; blade = null; if (had) recut(); return; } const had = blade; blade = { normal: V().copy(b.normal).normalize(), point: V().copy(b.point) }; U.uBlade.value.set(blade.normal.x, blade.normal.y, blade.normal.z, blade.normal.dot(blade.point)); if (!had) recut(); want = Math.max(want, 1); },
    left: [], apart, need, under,
    pull(id, x, way) { for (const p of ofKind(id)) { const b = way || p.blow || [0, 0, 6], u = ease(x); p.out.set(b[0] * u, b[1] * u, b[2] * u); } stale = true; },
    show(id) { shown = id ? ofKind(id) : []; for (const p of P) pieceData[row(p.i, 4) + 1] = 0; for (const p of id ? ofKind(id) : []) pieceData[row(p.i, 4) + 1] = 1; pieceTex.needsUpdate = true; },
    hide(ids = []) { const s = new Set(ids); for (const p of P) p.hide = s.has(p.id) || s.has(p.kind) || s.has(p.sub); }, where(id) { if (stale) placeAll(); return find(id)?.now.clone(); },
    reach() { if (stale) placeAll(); const b = new THREE.Box3(); for (const p of P) if (!p.hide && p.sub !== 'bench') b.union(new THREE.Box3(p.now.clone().addScalar(-p.rad), p.now.clone().addScalar(p.rad)).intersect(new THREE.Box3(p.box.min.clone().add(p.off).add(p.out).addScalar(-.5), p.box.max.clone().add(p.off).add(p.out).addScalar(.5)))); return b; },
    rim(r, camera) { if (shown.length) rim(r, camera); },
    tent(q) { roomQ = q ? q.clone() : null; }, prepare, render(r, scene, camera) { prepare(r, camera); if (want >= 1) refine(); r.render(scene, camera); if (shown.length) rim(r, camera); },
    dispose() { for (const L of levels) L?.g.dispose(); pieceTex.dispose(); patchTex.dispose(); tent.dispose(); copy?.dispose(); rimOf?.rt?.dispose(); },
  };
  placeAll(); return M;
}
const tmp = new THREE.Vector3(), tmp4 = new THREE.Matrix4();
function mainOf(kind, names, patches, far, q) { const w = {}; for (const [, a, n] of q.tri) for (let j = a; j < a + n; j += 3) { const m = names[patches[far.P[4 * far.I[j] + 3]][0]]; w[m] = (w[m] || 0) + 1; } return Object.keys(w).filter(k => !k.startsWith('bevel')).sort((a, b) => w[b] - w[a])[0] || Object.keys(w)[0] || 'steel_plain'; }
function bulkOf(kind, m) {        // the metal under the finish: what the blade shows. The part says itself what it is made of
  const s = (kind.mat || '').toLowerCase();
  if (kind.sub === 'bench') return /brass|gold/.test(m) ? [.55, .37, .14] : /^(leather|wood|felt|rubber|glass|lume)/.test(m) ? FINISH[m].c : [.16, .165, .175]; if (/^(gold|glucydur|aluminium|ruby|oil|grease|glass|shellac|dial|lume)/.test(m)) return FINISH[m].c;
  return /nickel silver/.test(s) ? [.66, .66, .67] : /brass|copp|bronze|gilt/.test(s) || /^(brass|gold)/.test(m) ? [.93, .64, .26] : /^(steel|spring|mainspring|hairspring)/.test(m) || /steel|nivaflex|alloy/.test(s) ? [.36, .37, .40] : [.93, .64, .26];
}
void CLEAR;
