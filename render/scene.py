"""The watch as a Blender scene, straight from build/movement.glb, build/geometry.json and build/poses.json. Used by every picture.

Blender's own python has numpy, nothing else is needed. All lengths are mm (one Blender unit = 1 mm).
"""
import json, math, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Vector
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "render"))
from glb import load, normals
GEO = json.loads((ROOT / "build/geometry.json").read_text()); LAY = GEO["layout"]; ESC = GEO["escapement"]
AT = {k: np.array(v) for k, v in LAY["arbors"].items()}; ANG = LAY["escapement_frame"]["angle_rad"]; ZE = LAY["escape_plane_z"]
POSES = json.loads((ROOT / "build/poses.json").read_text()) if (ROOT / "build/poses.json").exists() else None


def inmove(p, phi=0.0):
    """Escapement frame (mm) to movement frame, on a lever turned by phi."""
    a = ANG + phi; c, s = math.cos(a), math.sin(a); o = AT["pallet"]; return np.array([c * p[0] - s * p[1] + o[0], s * p[0] + c * p[1] + o[1]])


def pose_at(ms):
    R = POSES["rows"]; i = min(range(len(R)), key=lambda k: abs(R[k][0] - ms)); r = R[i]; return dict(theta=r[1], phi=r[2], psi=r[3], phase=r[4], point=(r[6], r[7]))


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.device = "CPU"; s.cycles.shading_system = True; s.render.threads_mode = "FIXED"; s.render.threads = 4
    s.view_settings.view_transform = "Standard"; s.unit_settings.scale_length = 0.001; s.world = bpy.data.worlds.new("w"); return s


def add_mesh(name, V, I, smooth=35, origin=(0, 0, 0), N=None):
    """N: a normal for every vertex, used as it is. Without N the corners are welded and every edge under `smooth` degrees is rounded, which bends flat faces."""
    m = bpy.data.meshes.new(name); m.from_pydata((V - np.array(origin)).tolist(), [], I.tolist()); m.update()
    o = bpy.data.objects.new(name, m); o.location = origin; bpy.context.scene.collection.objects.link(o)
    m.polygons.foreach_set("use_smooth", [True] * len(m.polygons)); m.normals_split_custom_set(N[I].reshape(-1, 3).tolist()) if N is not None else bm_weld(m, smooth); return o


def bm_weld(m, deg):
    import bmesh
    b = bmesh.new(); b.from_mesh(m); bmesh.ops.remove_doubles(b, verts=b.verts, dist=2e-5)
    for e in b.edges:
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0) < math.radians(deg)
    b.to_mesh(m); b.free()


ROT = {"balance": ("theta", "balance"), "lever": ("phi", "pallet"), "escape": ("psi", "escape")}


def build(only=None, skip=()):
    """Every part as an object with its origin on its own axis. Returns {id: object}."""
    out = {}; own = normals()
    for k, (V, I, t, e) in load().items():
        if (only and k not in only) or k in skip: continue
        g = e.get("group", ""); ax = ROT.get(g); o = (AT[ax[1]][0], AT[ax[1]][1], 0.0) if ax else (0.0, 0.0, 0.0)
        ob = add_mesh(k, V, I, 35, o, own[k]); ob["group"] = g; out[k] = ob
    return out


def pose(obs, theta=0.0, phi=0.0, psi=0.0, spring=True):
    q = dict(theta=theta, phi=phi, psi=psi)
    for o in obs.values():
        r = ROT.get(o.get("group", ""))
        if r: o.rotation_euler = (0, 0, q[r[0]])
    if spring and "hairspring" in obs: breathe(obs["hairspring"], theta)


def breathe(o, theta):
    """The spring wound by theta: every point turns by its share of the length. A picture, the engine solves the real curve."""
    m = o.data; n = len(m.vertices)
    if "rest" not in o: o["rest"] = 1; REST[o.name] = np.array([v.co[:] for v in m.vertices])
    P = REST[o.name]; c = np.array([*AT["balance"], 0]) - np.array(o.location); d = P - c; r = np.hypot(d[:, 0], d[:, 1]); r0, r1 = r.min(), r.max()
    u = np.clip((r - r0) / (r1 - r0), 0, 1); s = (r * r - r0 * r0) / (r1 * r1 - r0 * r0); a = theta * (1 - np.clip(s, 0, 1)); N = 13.5
    k = 1 - (theta / (2 * math.pi)) / N * (r * r - r0 * r0) / (r1 * r1 - r0 * r0) * (1 - u ** 8) * .5
    X = d.copy(); X[:, 0] = k * (d[:, 0] * np.cos(a) - d[:, 1] * np.sin(a)); X[:, 1] = k * (d[:, 0] * np.sin(a) + d[:, 1] * np.cos(a)); m.vertices.foreach_set("co", (X + c).ravel()); m.update()


REST = {}


def camera(eye, target, up=(0, 0, 1), fov=40.0, near=1e-3, far=1000.0, name="cam", fit="VERTICAL"):
    c = bpy.data.cameras.new(name); o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); bpy.context.scene.camera = o
    f = (Vector(target) - Vector(eye)).normalized(); r = f.cross(Vector(up)).normalized(); u = r.cross(f)
    o.matrix_world = Matrix(((r.x, u.x, -f.x, eye[0]), (r.y, u.y, -f.y, eye[1]), (r.z, u.z, -f.z, eye[2]), (0, 0, 0, 1)))
    c.sensor_fit = fit; c.angle = math.radians(fov); c.clip_start = near; c.clip_end = far; return o


# ---- the ground you stand on: the impulse face of the entry stone
def ground(phi=0.0, stone="entry"):
    s = ESC["stones"][stone]; a, b = (np.array(p) for p in s["impulse_face"]); L, E = inmove(a, phi), inmove(b, phi); mid = (L + E) / 2
    n2 = np.array(s["normal_impulse"]); n = inmove(n2, phi) - inmove((0, 0), phi)
    return dict(lock=L, letoff=E, mid=mid, n=n, t=(E - L) / np.linalg.norm(E - L), width=float(np.linalg.norm(E - L)), half=s["thickness"] / 2, z=ZE)


def landing_at(ms, part="rows"):
    """The other half beat: a tooth coming down on the locking face. ms from the first touch; part="unlocking" for the drag back over the corner."""
    L = POSES["landing"]; R = L["rows"] if part == "rows" else L["unlocking"]["rows"]; r = min(R, key=lambda q: abs(q[0] - ms)); return dict(theta=r[1], phi=r[2], psi=r[3], phase=r[4], s=r[6] / 1e3, h=r[7] / 1e3)


def lockground(phi=0.0, stone="entry"):
    """The locking face as ground: a tooth comes down here. t runs from the corner (the cliff) up the stone into its slot, n is up."""
    s = ESC["stones"][stone]; a, b = (np.array(p) for p in s["locking_face"]); L, U = inmove(a, phi), inmove(b, phi); n2 = np.array(s["normal_locking"]); n = inmove(n2, phi) - inmove((0, 0), phi); im = inmove(np.array(s["normal_impulse"]), phi) - inmove((0, 0), phi)
    return dict(lock=L, n=n, impulse=im, t=(U - L) / np.linalg.norm(U - L), width=float(np.linalg.norm(U - L)), half=s["thickness"] / 2, z=ZE)


def lie(g, s, w, h, yaw=0.0, pitch=0.0):
    """Eye and target on the locking face: s mm from the corner, w across along z (-1..1), h above, mm. yaw 0 looks at the cliff, +yaw towards the balance (+z), +pitch up."""
    p = g["lock"] + g["t"] * s + g["n"] * h; eye = np.array([p[0], p[1], g["z"] + w * g["half"]]); y, q = math.radians(yaw), math.radians(pitch)
    f = np.array([-g["t"][0] * math.cos(y) * math.cos(q) + g["n"][0] * math.sin(q), -g["t"][1] * math.cos(y) * math.cos(q) + g["n"][1] * math.sin(q), math.sin(y) * math.cos(q)]); return eye, eye + f


def stand(g, u, w, h):
    """A point over the face: u along it from the locking corner to the let-off corner (0..1), w across it along z (-1..1), h above it, mm."""
    p = g["lock"] + (g["letoff"] - g["lock"]) * u + g["n"] * h; return np.array([p[0], p[1], g["z"] + w * g["half"]])


CARD = """// a softbox: the same soft edge as boxLight() in page/src/studio.js
shader card(color C = 1, float Hx = 1, float Hy = 1, float Soft = .01, float Grad = 0, float Reach = 85, output closure color E = 0) {
  point p = transform("object", P); float x = p[0], y = p[1];
  float ex = .5 * ((x + Hx) / hypot(x + Hx, Soft) - (x - Hx) / hypot(x - Hx, Soft)), ey = .5 * ((y + Hy) / hypot(y + Hy, Soft) - (y - Hy) / hypot(y - Hy, Soft));
  E = C * max(ex, 0) * max(ey, 0) * (1 - Grad * (.5 - .5 * (y / Reach) / sqrt(y * y / Reach / Reach + Soft * Soft / Reach / Reach + .05))) * emission() + transparent(); }
"""


# ---- light: the lamps of page/src/studio.js as real emitting cards, the same places and colours
def plate_light(name, c, X, Y, hx, hy, rgb):
    """A small glowing card that the camera does not see."""
    Z = np.cross(X, Y); m = bpy.data.meshes.new(name); m.from_pydata([(-hx, -hy, 0), (hx, -hy, 0), (hx, hy, 0), (-hx, hy, 0)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); o.matrix_world = Matrix([[X[i], Y[i], Z[i], c[i]] for i in range(3)] + [[0, 0, 0, 1]])
    t = bpy.data.materials.new(name); t.use_nodes = True; n = t.node_tree; n.nodes.clear(); e = n.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*rgb, 1); q = n.nodes.new("ShaderNodeOutputMaterial"); n.links.new(e.outputs[0], q.inputs[0]); m.materials.append(t); o.visible_camera = False; return o


def studio(scale=1.0, sky=1.0):
    d = json.loads((ROOT / "build/studio.json").read_text()); w = bpy.context.scene.world; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes.get("Background") or nt.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value = (*[v * sky for v in d["sky"]], 1); bg.inputs[1].default_value = 1; D = d["reach"]
    if not nt.links: nt.links.new(bg.outputs[0], (nt.nodes.get("World Output") or nt.nodes.new("ShaderNodeOutputWorld")).inputs[0])
    src = bpy.data.texts.new("card.osl"); src.from_string(CARD)
    def card(name, c, X, Y, hx, hy, rgb, grad=0.0, soft=0.0):
        k = 1 + 4 * soft / max(min(hx, hy), 1e-6); fx, fy = hx + 4 * soft, hy + 4 * soft      # the falling edge needs room
        m = bpy.data.meshes.new(name); m.from_pydata([(-fx, -fy, 0), (fx, -fy, 0), (fx, fy, 0), (-fx, fy, 0)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o)
        Z = np.cross(X, Y); o.matrix_world = Matrix([[X[i], Y[i], Z[i], c[i]] for i in range(3)] + [[0, 0, 0, 1]]); mt = bpy.data.materials.new(name); mt.use_nodes = True; n = mt.node_tree; n.nodes.clear()
        e = n.nodes.new("ShaderNodeScript"); e.mode = "INTERNAL"; e.script = src; q = n.nodes.new("ShaderNodeOutputMaterial"); n.links.new(e.outputs[0], q.inputs[0])
        for w, v in dict(C=(*[scale * v for v in rgb], 1), Hx=hx, Hy=hy, Soft=max(soft, 1e-4), Grad=grad).items(): e.inputs[w].default_value = v
        o.data.materials.append(mt); o.visible_shadow = False; return o
    for b in d["boxes"]:
        X, Y, Z = (np.array(b[k]) for k in "XYZ"); hx, hy = (h * D for h in b["half"]); fo, fw = b["flag"]
        if abs(fo) - fw > b["half"][0]: card(b["name"], Z * D, X, Y, hx, hy, b["rgb"], b["grad"], b["soft"] * D); continue
        for s, (x0, x1) in enumerate(((-b["half"][0], fo - fw), (fo + fw, b["half"][0]))):       # the black card cuts the lamp in two
            card(f"{b['name']}{s}", Z * D + X * D * (x0 + x1) / 2, X, Y, D * (x1 - x0) / 2, hy, b["rgb"], b["grad"])
    for i, p in enumerate(d["points"]):
        Z = np.array(p["Z"]); X = np.cross(Z, (0, 0, 1)); X /= np.linalg.norm(X); r = p["size"] * D; card(f"point{i}", Z * D, X, np.cross(Z, X), r, r, [v / (4 * p["size"] ** 2) for v in p["rgb"]])
    return d


METAL = {"nickel_brass": ((.665, .64, .60), .28), "brass": ((.90, .69, .37), .25), "gilt_brass": ((.94, .68, .40), .16), "steel": ((.56, .565, .575), .18), "steel_bright": ((.56, .565, .575), .08), "nivarox": ((.60, .585, .565), .15), "spring_steel": ((.55, .55, .56), .2), "gilt_spring": ((1, .71, .29), .16)}


def plain(obs):
    """Quick metal by part name, for choosing cameras."""
    for k, o in obs.items():
        m = bpy.data.materials.new(k); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
        if any(w in k for w in ("stone", "jewel")): b.inputs["Base Color"].default_value = (.75, .02, .06, 1); b.inputs["Roughness"].default_value = .02; b.inputs["IOR"].default_value = 1.762; b.inputs["Transmission Weight"].default_value = .85
        else:
            q = "gilt_brass" if "balance_wheel" in k else "steel_bright" if k.startswith(("screw", "escape_w", "balance_staff", "roller")) else "brass" if "wheel" in k and not k.startswith(("escape", "ratchet", "crown")) or k == "barrel" else "nivarox" if k == "hairspring" else "nickel_brass" if "bridge" in k or "cock" in k or "plate" in k else "steel"
            c, r = METAL[q]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Metallic"].default_value = 1; b.inputs["Roughness"].default_value = r
        o.data.materials.clear(); o.data.materials.append(m)


def shot(path, w, h, samples=32, exposure=0.0, denoise=True, bounces=8, film=False):
    s = bpy.context.scene; s.render.resolution_x, s.render.resolution_y = w, h; s.render.resolution_percentage = 100; c = s.cycles; c.samples = samples; c.use_denoising = denoise; c.denoiser = "OPENIMAGEDENOISE"; c.max_bounces = bounces; c.transmission_bounces = 12; c.glossy_bounces = bounces
    c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.sample_clamp_indirect = 6; c.caustics_reflective = True; c.caustics_refractive = True; s.render.film_transparent = film; s.view_settings.exposure = exposure; s.view_settings.look = "None"
    s.render.image_settings.file_format = "OPEN_EXR" if str(path).endswith("exr") else "PNG"; s.render.image_settings.color_mode = "RGBA" if film else "RGB"; s.render.filepath = str(path); bpy.ops.render.render(write_still=True)
