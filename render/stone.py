"""Standing on the entry stone. blender -b -P render/stone.py -- out.png [key=value ...]
u, w, h: where you stand (scene.stand). yaw, pitch: degrees, 0/0 looks along +z, out past the tooth; +yaw turns towards the arriving tooth, +pitch looks up.
fov: long side, degrees. ms: instant, from build/poses.json. W, H, n (samples), ev, f: aperture radius mm, fd: focus mm, oil, dust, simple."""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy, numpy as np, scene as S, finish as F
a = sys.argv[sys.argv.index("--") + 1:]; out = a[0]
K = dict(u=.97, w=-.95, h=.07, yaw=30, pitch=0, fov=95, ms=3.0, W=480, H=320, n=24, ev=.3, f=.006, fd=.24, oil=1, dust=1, simple=0, sky=.25, scale=1.6); K.update({k: float(v) for k, v in (x.split("=") for x in a[1:])})
rng = np.random.default_rng(6497)


def vnoise(x, y, s=0):
    """Value noise, the same shape as in ruby.js."""
    def H(i, j): v = np.sin(i * 127.1 + j * 311.7 + s * 74.7) * 43758.5453; return v - np.floor(v)
    i, j = np.floor(x), np.floor(y); fx, fy = x - i, y - j; fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    return ((H(i, j) * (1 - fx) + H(i + 1, j) * fx) * (1 - fy) + (H(i, j + 1) * (1 - fx) + H(i + 1, j + 1) * fx) * fy) * 2 - 1


def oil_height(x, y, hx, hy, touch, pull):
    """Oil on the impulse face: a low lake held back from the edges by its own skin, drawn up to the steel where the tooth stands. mm."""
    n = vnoise(x * 9 + 3, y * 9) * .55 + vnoise(x * 31, y * 31) * .22 + vnoise(x * 90, y * 90) * .07; q = (np.abs(x / (hx * .84)) ** 3 + np.abs(y / (hy * .78)) ** 3) ** (1 / 3) + n * .16
    w = min(hx, hy); d = (1 - q) * w; h = .32 * w * .42 * (1 - np.exp(-np.maximum(d, 0) / (w * .38)))
    if touch is not None: h = h + (d > 0) * pull * np.exp(-np.abs(x - touch) / .016) * np.clip(1.25 - np.abs(y) / .065 * .55, 0, 1)
    return np.where(d > 0, h, -.0004)


def oil(g, pull=.035, touch=None):
    nx, ny = 420, 420; hx, hy = g["width"] / 2, g["half"]; x, y = np.meshgrid(np.linspace(-hx, hx, nx) * .995, np.linspace(-hy, hy, ny) * .995); z = oil_height(x, y, hx, hy, touch, pull)
    P = g["mid"][None, None] + g["t"] * x[..., None] + g["n"] * (z[..., None] + .00002); V = np.concatenate([P, (g["z"] + y)[..., None]], -1).reshape(-1, 3); idx = np.arange(nx * ny).reshape(ny, nx); wet = z > 0
    keep = wet[:-1, :-1] | wet[1:, :-1] | wet[:-1, 1:] | wet[1:, 1:]; q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1)[keep]; f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    o = S.add_mesh("oil", V, f, 80); m = bpy.data.materials.new("oil"); m.use_nodes = True; n = m.node_tree; n.nodes.clear(); b = n.nodes.new("ShaderNodeBsdfRefraction"); b.inputs["IOR"].default_value = 1.0; b.inputs["Roughness"].default_value = 0; b.inputs["Color"].default_value = (.99, .97, .90, 1)
    gl = n.nodes.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = .002; fr = n.nodes.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.47; rf = b; rf.inputs["IOR"].default_value = 1.47; mx = n.nodes.new("ShaderNodeMixShader"); q = n.nodes.new("ShaderNodeOutputMaterial")
    n.links.new(fr.outputs[0], mx.inputs[0]); n.links.new(rf.outputs[0], mx.inputs[1]); n.links.new(gl.outputs[0], mx.inputs[2]); n.links.new(mx.outputs[0], q.inputs[0]); o.data.materials.append(m); return o


def wet_ruby(m, g):
    """Under the oil the step in index is 1.762 / 1.47, not 1.762: the face all but vanishes there."""
    n = m.node_tree; gl = next(x for x in n.nodes if x.type == "BSDF_GLASS"); im = bpy.data.images.new("wet", 256, 256, float_buffer=True); im.colorspace_settings.name = "Non-Color"; hx, hy = g["width"] / 2, g["half"]
    x, y = np.meshgrid((np.arange(256) + .5) / 256 * 2 - 1, (np.arange(256) + .5) / 256 * 2 - 1); wet = (oil_height(x * hx, y * hy, hx, hy, None, 0) > 0).astype(np.float32); im.pixels = np.stack([wet] * 3 + [np.ones_like(wet)], -1).ravel().tolist()
    co = n.nodes.new("ShaderNodeNewGeometry"); s1 = n.nodes.new("ShaderNodeVectorMath"); s1.operation = "SUBTRACT"; s1.inputs[1].default_value = (*g["mid"], g["z"]); n.links.new(co.outputs["Position"], s1.inputs[0]); outs = []
    for v, h in ((np.array([*g["t"], 0]), hx), (np.array([0, 0, 1.]), hy)):
        d = n.nodes.new("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"; d.inputs[1].default_value = v / (2 * h); n.links.new(s1.outputs[0], d.inputs[0]); ad = n.nodes.new("ShaderNodeMath"); ad.inputs[1].default_value = .5; n.links.new(d.outputs["Value"], ad.inputs[0]); outs.append(ad)
    c = n.nodes.new("ShaderNodeCombineXYZ"); n.links.new(outs[0].outputs[0], c.inputs[0]); n.links.new(outs[1].outputs[0], c.inputs[1]); t = n.nodes.new("ShaderNodeTexImage"); t.image = im; t.extension = "CLIP"; n.links.new(c.outputs[0], t.inputs[0])
    dn = n.nodes.new("ShaderNodeVectorMath"); dn.operation = "DOT_PRODUCT"; dn.inputs[1].default_value = (*g["n"], 0); n.links.new(s1.outputs[0], dn.inputs[0]); near = n.nodes.new("ShaderNodeMath"); near.operation = "GREATER_THAN"; near.inputs[1].default_value = -.0015; n.links.new(dn.outputs["Value"], near.inputs[0])
    mu = n.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; n.links.new(near.outputs[0], mu.inputs[0]); n.links.new(t.outputs[0], mu.inputs[1]); mr = n.nodes.new("ShaderNodeMapRange"); mr.inputs[3].default_value = 1.762; mr.inputs[4].default_value = 1.762 / 1.47; n.links.new(mu.outputs[0], mr.inputs[0]); n.links.new(mr.outputs[0], gl.inputs["IOR"])
    # lap lines: a face polished on tin still carries the direction of the stroke
    wv = n.nodes.new("ShaderNodeTexNoise"); wv.inputs["Scale"].default_value = 1; wv.inputs["Detail"].default_value = 5; mp = n.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.atan2(g["t"][1], g["t"][0]) + .5); mp.inputs["Scale"].default_value = (9, 420, 420)
    n.links.new(co.outputs["Position"], mp.inputs[0]); n.links.new(mp.outputs[0], wv.inputs[0]); bp = n.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .35; bp.inputs["Distance"].default_value = .00006; n.links.new(wv.outputs[0], bp.inputs["Height"]); n.links.new(bp.outputs[0], gl.inputs["Normal"])


def dust(g, e):
    import bmesh
    m = bpy.data.materials.new("dust"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.42, .37, .30, 1); b.inputs["Roughness"].default_value = .8; b.inputs["Subsurface Weight"].default_value = .3; b.inputs["Subsurface Radius"].default_value = (.003, .002, .001)
    for i in range(34):
        u, w = rng.random(), rng.uniform(-1, 1); r = .0012 + .0048 * rng.random() ** 3; p = S.stand(g, u, w * .97, r * .6)
        if np.linalg.norm(p - e) < .035: continue
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1); s0 = rng.random() * 99
        for v in bm.verts: k = .72 + .42 * vnoise(v.co.x * 1.7 + s0, v.co.y * 1.7 + v.co.z * 1.3, i) + .16 * vnoise(v.co.x * 5 + s0, v.co.z * 5 + v.co.y * 3, i); v.co *= k * r
        me = bpy.data.meshes.new("grain"); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("grain", me); o.location = p; o.scale = rng.uniform(.7, 1.3, 3); o.rotation_euler = rng.uniform(0, 6, 3); me.materials.append(m); bpy.context.scene.collection.objects.link(o)
    # one cotton fibre, 11 um thick, flat and twisted as cotton is, lying over the let-off edge
    c = bpy.data.curves.new("fibre", "CURVE"); c.dimensions = "3D"; c.bevel_depth = .0052; c.bevel_resolution = 5; sp = c.splines.new("NURBS"); T = np.linspace(0, 1, 16); pts = [S.stand(g, .60 + .62 * t + .05 * math.sin(7 * t), .30 + .95 * t ** 1.3 - .12 * math.sin(5 * t), .0056 + .030 * math.sin(math.pi * min(t * 1.15, 1)) ** 2 - max(t - .75, 0) * .12) for t in T]
    sp.points.add(len(pts) - 1)
    for q, p in zip(sp.points, pts): q.co = (*p, 1); q.tilt = rng.uniform(-2, 2); q.radius = rng.uniform(.75, 1.15)
    sp.use_endpoint_u = True; sp.order_u = 4; o = bpy.data.objects.new("fibre", c); bpy.context.scene.collection.objects.link(o); mf = bpy.data.materials.new("fibre"); mf.use_nodes = True; b = mf.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.80, .77, .70, 1); b.inputs["Roughness"].default_value = .45; b.inputs["Transmission Weight"].default_value = .55; b.inputs["IOR"].default_value = 1.55; c.materials.append(mf)


s = S.clear(); obs = S.build(); (S.plain if K["simple"] else lambda o: F.dress(o, 400))(obs); S.studio(K["scale"], K["sky"]); p = S.pose_at(K["ms"]); S.pose(obs, p["theta"], p["phi"], p["psi"]); g = S.ground(p["phi"])
e = S.stand(g, K["u"], K["w"], K["h"]); n = np.array([*g["n"], 0]); t = np.array([*g["t"], 0]); z = np.array([0, 0, 1.]); y, q = math.radians(K["yaw"]), math.radians(K["pitch"]); d = (z * math.cos(y) - t * math.sin(y)) * math.cos(q) + n * math.sin(q)
touch = None
if p["phase"] == "impulse" and p["point"][0] is not None: c = S.inmove(p["point"], 0); touch = float((c - g["mid"]) @ g["t"]); print("tooth touches at", round(touch, 4), "mm from the middle of the face")
if K["oil"]:
    oil(g, .030 if touch is not None else 0, touch)
    if not K["simple"]: wet_ruby(obs["pallet_stone_entry"].data.materials[0].copy() if False else obs["pallet_stone_entry"].data.materials[0], g)
if K["dust"]: dust(g, e)
c = S.camera(e, e + d, up=n, fov=K["fov"], near=.002, fit="AUTO"); c.data.dof.use_dof = K["f"] > 0; c.data.dof.focus_distance = K["fd"]; c.data.dof.aperture_fstop = c.data.lens / 1000 / max(2 * K["f"], 1e-6) * 1.0
print("eye", e.round(4).tolist(), "aim", d.round(4).tolist(), "up", n.round(4).tolist(), "lens mm", c.data.lens, "fstop", c.data.dof.aperture_fstop)
S.shot(out, int(K["W"]), int(K["H"]), int(K["n"]), K["ev"], bounces=12)
