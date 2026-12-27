"""A tooth comes down on you: the locking face of the entry stone. blender -b --factory-startup -P render/landing.py -- out.png [key=value ...]
The camera is `stone` in page/src/cameras.json (tall=1 for the phone); u w h yaw pitch fov change it. ms: from the first touch, -0.81 is the drop (render/poses.mjs, landing).
W, H, n (samples), ev, f: aperture radius mm, fd: focus mm, film: height of the oil in um, dust, simple."""
import json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy, numpy as np, scene as S, finish as F
a = sys.argv[sys.argv.index("--") + 1:]; out = a[0]; opt = {k: float(v) for k, v in (x.split("=") for x in a[1:])}
C = json.loads((S.ROOT / "page/src/cameras.json").read_text())["stone"]["portrait" if opt.get("tall") else "landscape"]
K = dict(ms=-.15, W=270 if opt.get("tall") else 480, H=540 if opt.get("tall") else 312, n=24, ev=.3, f=.0025, fd=.2, sky=.25, scale=1.3, simple=0, guide=7, oil=1, glow=.18, frost=.34, deep=2.0, **{k: v for k, v in C.items() if k != "face"}); K.update(opt)


def bead(g, s0=.054, a=.030, b=.095, h=.009):
    """Oil where the teeth come down: a low bead, long across the stone. Size assumed; its edge meets the ruby at about 25 degrees."""
    N = 64; V = []; I = []
    for i in range(N + 1):
        r = i / N
        for j in range(2 * N): q = math.pi * j / N; k = 1 + .05 * math.sin(3 * q + 1) + .03 * math.sin(5 * q); x, y = r * a * k * math.cos(q), r * b * k * math.sin(q); z = h * (1 - r * r) + 2e-5; V.append([*(g["lock"] + g["t"] * (s0 + x) + g["n"] * z), g["z"] + y])
    for i in range(N):
        for j in range(2 * N): p, q = i * 2 * N + j, i * 2 * N + (j + 1) % (2 * N); I += [[p, q, p + 2 * N], [q, q + 2 * N, p + 2 * N]]
    o = S.add_mesh("oil", np.array(V), np.array(I), 80); m = bpy.data.materials.new("oil"); m.use_nodes = True; n = m.node_tree; n.nodes.clear(); gl = n.nodes.new("ShaderNodeBsdfGlass"); gl.inputs["IOR"].default_value = 1.47; gl.inputs["Roughness"].default_value = .001; gl.inputs["Color"].default_value = (1, .96, .86, 1); q = n.nodes.new("ShaderNodeOutputMaterial"); n.links.new(gl.outputs[0], q.inputs[0]); o.data.materials.append(m)
    import bmesh
    e = bmesh.new(); e.from_mesh(o.data); bmesh.ops.recalc_face_normals(e, faces=e.faces); u = np.array([*g["n"], 0]); f = max(e.faces, key=lambda f: abs(np.dot(f.normal, u)))
    if np.dot(f.normal, u) < 0: bmesh.ops.reverse_faces(e, faces=e.faces)
    e.to_mesh(o.data); e.free()


def main():
    s = S.clear(); obs = S.build(); (S.plain if K["simple"] else lambda o: F.dress(o, 2400))(obs); S.studio(K["scale"], K["sky"]); p = S.landing_at(K["ms"]); S.pose(obs, p["theta"], p["phi"], p["psi"]); g = S.lockground(p["phi"])
    if K["guide"]:      # a light guide 2 mm long over the wheel, out of the picture: the flat sides of the following teeth mirror this place (assumed, no real bench has it)
        P = lambda q, h, z: np.array([*(g["lock"] - g["t"] * q + g["n"] * h), g["z"] + z]); A, B = P(1.3, 3.4, .34), P(3.2, 3.4, .20); X = (B - A) / np.linalg.norm(B - A); N = np.array([*(-g["n"]), 0]); Y = np.cross(N, X); S.plate_light("guide", (A + B) / 2, X, Y, np.linalg.norm(B - A) / 2, .16, tuple(K["guide"] * v for v in (1, .80, .58)))
    if not K["simple"]: q = obs["pallet_stone_entry"].data.materials; q.clear(); q.append(F.stone(g, glow=K["glow"], frost=K["frost"], deep=K["deep"]))
    if K["oil"]: bead(g)
    eye, to = S.lie(g, K["u"] * g["width"], K["w"], K["h"], K["yaw"], K["pitch"]); c = S.camera(eye, to, up=(*g["n"], 0), fov=K["fov"], near=.002, fit="AUTO"); c.data.dof.use_dof = K["f"] > 0; c.data.dof.focus_distance = K["fd"]; c.data.dof.aperture_fstop = c.data.lens / 1000 / max(2 * K["f"], 1e-6)
    print("toe at", round(p["s"], 4), "mm from the cliff,", round(p["h"], 4), "over the ruby"); S.shot(out, int(K["W"]), int(K["H"]), int(K["n"]), K["ev"], bounces=12)


main()
