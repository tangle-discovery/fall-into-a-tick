"""Pictures of the whole machine from whatever the crew has handed over in build/crew/*.glb.
    blender -b --factory-startup -P render/crew.py --                      all seven, 900 px, into renders/
    blender -b --factory-startup -P render/crew.py -- views=hero,balance W=2400 n=256 device=OPTIX
    python render/cut.py                                                   first, for the cutaway: opens the parts along a plane
    blender -b --factory-startup -P render/crew.py -- views=pieces         the finishes on test pieces (python render/pieces.py first)
One GLB a subsystem, millimetres, y up in the file as glTF wants, objects named subsystem.part.n, materials named as in render/finishes.py.
Settings are key=value: W H n (samples) ev ap (radius of the lens opening, mm) wide (mm across the picture) az el (where the camera stands) out= skip= (words in object names) dark (light of the room)."""
import json, math, struct, sys, tempfile, time
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Quaternion, Vector
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path.insert(0, str(HERE)); import finishes as F
A = dict(x.split("=", 1) for x in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])); num = lambda k, d: float(A.get(k, d))
KIND = {5120: ("i1", 127), 5121: ("u1", 255), 5122: ("<i2", 32767), 5123: ("<u2", 65535), 5125: ("<u4", 1), 5126: ("<f4", 1)}; WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def read(path):
    """[(name, [(material, V, N, T)], extras)] in the watch's frame, z up. The files follow glTF, y up: watch (x, y, z) is file (x, z, -y)."""
    raw = Path(path).read_bytes(); n = struct.unpack("<I", raw[12:16])[0]; doc = json.loads(raw[20:20 + n]); bin_ = raw[28 + n:]; out = []; up = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
    def arr(i):
        a = doc["accessors"][i]; v = doc["bufferViews"][a["bufferView"]]; k, full = KIND[a["componentType"]]; w = WIDE[a["type"]]; size = np.dtype(k).itemsize * w; step = v.get("byteStride") or size; at = v.get("byteOffset", 0) + a.get("byteOffset", 0); b = np.frombuffer(bin_, np.uint8, (a["count"] - 1) * step + size, at)
        x = np.lib.stride_tricks.as_strided(b, (a["count"], size), (step, 1)).copy().view(k).reshape(a["count"], w); return x / full if a.get("normalized") else x
    def walk(i, M, was):
        o = doc["nodes"][i]; q = o.get("rotation", (0, 0, 0, 1))
        L = np.array(o["matrix"], float).reshape(4, 4).T if "matrix" in o else np.array(Matrix.LocRotScale(Vector(o.get("translation", (0, 0, 0))), Quaternion((q[3], q[0], q[1], q[2])), Vector(o.get("scale", (1, 1, 1)))))
        M = M @ L; name = o.get("name") or was
        if "mesh" in o:
            me = doc["meshes"][o["mesh"]]; S = []; R = up @ M[:3, :3]; t = up @ M[:3, 3]; Q = np.linalg.inv(R)
            for p in me["primitives"]:
                if p.get("mode", 4) != 4: continue
                V = arr(p["attributes"]["POSITION"]).astype(float); T = (arr(p["indices"]).reshape(-1) if "indices" in p else np.arange(len(V))).reshape(-1, 3).astype(np.int64); Nn = arr(p["attributes"]["NORMAL"]).astype(float) @ Q if "NORMAL" in p["attributes"] else None
                S.append((doc["materials"][p["material"]].get("name", "steel_plain") if "material" in p else "steel_plain", V @ R.T + t, Nn, T[:, ::-1] if np.linalg.det(R) < 0 else T))
            if S: out.append((name, S, {**me.get("extras", {}), **o.get("extras", {})}))
        for c in o.get("children", []): walk(c, M, name)
    for r in doc["scenes"][doc.get("scene", 0)]["nodes"]: walk(r, np.eye(4), Path(path).stem)
    return out


def middle(P):
    """Centre of the smallest circle round these points: the axis of a wheel, whatever its number of teeth or arms."""
    P = P[:: max(1, len(P) // 4000), :2]; c = (P.min(0) + P.max(0)) / 2
    for i in range(1, 300): d = P - c; k = np.argmax((d * d).sum(1)); c = c + d[k] / (i + 1)
    return c


ROUND = ("steel_circular", "brass_circular", "steel_sunray", "brass_gilt", "brass_plain", "glucydur"); LAY = json.loads((ROOT / "crew/layout.json").read_text()) if (ROOT / "crew/layout.json").exists() else dict(arbors={}, blow={}); ARB = np.array([v[:2] for v in LAY["arbors"].values()] or [[1e9, 1e9]], float)
def snap(c): d = np.linalg.norm(ARB - c, axis=1); i = int(np.argmin(d)); return ARB[i] if d[i] < .12 else np.asarray(c, float)


def islands(V, T):
    """A number for every point: which patch of touching triangles it belongs to. Each turned recess of a plate has its own middle."""
    _, w = np.unique(np.round(V, 4), axis=0, return_inverse=True); w = w.reshape(-1); E = w[T]; L = np.arange(w.max() + 1)
    while True:
        m = L[E].min(1); K = L.copy(); np.minimum.at(K, E.ravel(), np.repeat(m, 3)); K = K[K]
        if (K == L).all(): return L[w]
        L = K


ORDER = json.loads((ROOT / "build/crew/order.json").read_text())["pieces"] if (ROOT / "build/crew/order.json").exists() else {}      # crew/order.py: how far every piece goes when the watch is taken apart, the whole way
CACHE = Path(tempfile.gettempdir()) / "watch-crew"; FORM = "3"      # raise FORM when bring() stores something else


def make(f):
    """The objects of one file, without their finishes: those are given afterwards, so a change of finish needs no new reading."""
    obs = []
    for name, sets, X in read(f):
        V = np.concatenate([s[1] for s in sets]); o = np.cumsum([0] + [len(s[1]) for s in sets]); T = np.concatenate([s[3] + o[i] for i, s in enumerate(sets)]); m = bpy.data.meshes.new(name); idx = np.concatenate([np.full(len(s[3]), i) for i, s in enumerate(sets)])
        c = snap(np.array(X["axis"][:2], float) if "axis" in X else middle(V)); org = np.array([c[0], c[1], 0.0]); own = V - org
        if X.get("moves", "fixed") == "fixed" and len(sets) > 1:      # a plate or a bridge: every round patch turns about its own middle
            for i, s in enumerate(sets):
                if s[0] not in ROUND: continue
                L = islands(s[1], s[3]); order = np.argsort(L, kind="stable")
                for w in np.split(order, np.flatnonzero(np.diff(L[order])) + 1): own[o[i] + w, :2] = s[1][w, :2] - snap(middle(s[1][w]))
        m.vertices.add(len(V)); m.vertices.foreach_set("co", (V - org).astype(np.float32).ravel()); m.loops.add(3 * len(T)); m.loops.foreach_set("vertex_index", T.astype(np.int32).ravel()); m.polygons.add(len(T)); m.polygons.foreach_set("loop_start", np.arange(0, 3 * len(T), 3, dtype=np.int32)); m.polygons.foreach_set("material_index", idx.astype(np.int32)); m.polygons.foreach_set("use_smooth", np.ones(len(T), bool))
        for a, w in (("home", V), ("own", own)): m.attributes.new(a, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", w.astype(np.float32).ravel())
        m.update(calc_edges=True)
        if all(s[2] is not None for s in sets): N = np.concatenate([s[2] for s in sets]); N = N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]; m.normals_split_custom_set_from_vertices(N.tolist())
        X_ = V[T]; area = np.linalg.norm(np.cross(X_[:, 1] - X_[:, 0], X_[:, 2] - X_[:, 0]), axis=1)
        ob = bpy.data.objects.new(name, m); ob.location = org; ob["id"] = name; ob["sub"] = Path(f).stem; ob["home"] = org.tolist(); ob["blow"] = [float(x) for x in X.get("blow", (0, 0, 0))]; ob["mats"] = json.dumps([(s[0], float(area[idx == i].sum())) for i, s in enumerate(sets)]); obs.append(ob)
    return obs


def bring(paths, skip=()):
    """Every part as an object with its finishes. Each file is kept as a .blend outside the repository and read again only when it has changed."""
    out = []; CACHE.mkdir(exist_ok=True)
    for f in map(Path, paths):
        k = CACHE / f"{f.parent.name}-{f.stem}-{FORM}.blend"
        if k.exists() and k.stat().st_mtime > f.stat().st_mtime:
            with bpy.data.libraries.load(str(k)) as (a, b): b.objects = a.objects
            obs = [o for o in b.objects if o]
        else: t = time.time(); obs = make(f); bpy.data.libraries.write(str(k), set(obs), fake_user=True); print("read", f.name, len(obs), "pieces", round(time.time() - t), "s", flush=True)
        for o in obs:
            if any(w in o["id"] for w in skip): bpy.data.objects.remove(o); continue
            names = json.loads(o["mats"]); bev = F.bevel_of([(m, a) for m, a in names if not m.startswith(("bevel", "cut_"))]); bench = o["sub"] == "bench"      # never materials.clear() here: it sets every face back to the first finish
            ring = any(w in o["id"] for w in ("shock_block", "stud_holder", "regulator_index"))      # these rings are turned, not lapped
            for m, _ in names: o.data.materials.append(F.get("steel_circular" if ring and m in ("steel_black_polished", "steel_plain") else "steel_blackened" if bench and m.startswith(("nickel", "bevel", "engraving", "steel", "rhodium", "aluminium")) else "bench_brass" if bench and m.startswith(("brass", "gold")) else bev if m == "bevel_polished" else m))
            bpy.context.scene.collection.objects.link(o); out.append(o)
    return out


def card(name, c, to, w, h, power, rgb=(1, 1, 1), soft=.25, bars=0, gap=.3, fade=0.0, melt=.22, rgb2=None, core=(-.25, .15), low=0.0, seen=0.0):
    """A lit card facing `to`. No card is even: it is brightest at `core` and falls to a third at its corners, one side ends softly (`soft`) and the other sharply, so a flat mirror shows a slope of tone and an edge to end it.
    bars: cut into so many strips, `low` is what is left between them; melt: how softly a strip ends; fade: weaker towards the lower edge; rgb2: colour at the right end; seen: how much of it the lens itself sees (0: nothing)."""
    m = bpy.data.meshes.new(name); m.from_pydata([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); d = Vector(to) - Vector(c); o.matrix_world = Matrix.Translation(c) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    g = F.G(name); q = g.n("ShaderNodeTexCoord"); x, y, z = g.xyz(F.S(g, q.outputs["Object"])); u, v = x / (w / 2), y / (h / 2); e = g.step(1.0, 1.0 - 2 * soft, u) * g.step(-1.0, -1.0 + max(.06, soft * .3), u) * g.step(1.0, 1.0 - soft, g.m("ABSOLUTE", v)); s = max(1e-3, melt * .5)
    du, dv = u - core[0], v - core[1]; e = e * (.33 + .67 * g.m("EXPONENT", (du * du + dv * dv * .8) * -1.7))
    if bars: t = g.m("ABSOLUTE", g.m("FRACT", (u + 1.0) * (bars / 2)) - .5) * 2.0; e = e * (low + (1.0 - low) * g.step(1.0 - gap + s, 1.0 - gap - s, t))
    if fade: e = e * (1.0 - fade * (.5 - v * .5))
    n = g.n("ShaderNodeEmission"); g.put(n.inputs[0], g.color(u * .5 + .5, rgb, rgb2 or rgb)); back = g.n("ShaderNodeNewGeometry"); g.put(n.inputs[1], e * (1.0 - F.S(g, back.outputs["Backfacing"])) * power * (g.mix(F.S(g, g.n("ShaderNodeLightPath").outputs["Is Camera Ray"]), 1.0, seen) if seen else 1.0)); o.data.materials.append(g.done(n.outputs[0])); o.visible_camera = seen > 0; return o


def tent(at=(0, 0, 0), size=1.0, north=(0, 1), power=1.0, bench=False, el=36.0):
    """The light tent. The camera looks along `north`. Level faces mirror the high card behind the watch, which stands as high as the camera does (el) and is cut into strips: that is what makes stripes change over. Edges that slope to us mirror the card over the camera, edges to the sides
    the low ones, and between the cards it is black, so an edge is a white line with a dark one beside it. The cloth in front gives upright walls something to mirror."""
    n = Vector((*north, 0)).normalized(); e = Vector((n.y, -n.x, 0)); u = Vector((0, 0, 1)); c = Vector(at); p = lambda a, b, h: c + (e * a + n * b + u * h) * size; k = size
    h = math.radians(min(max(el + 2, 16), 52)); card("back", p(0, 97 * math.cos(h), 97 * math.sin(h)), c, 200 * k, 66 * k, 2.9 * power, (1, .93, .84), .20, 4, .50, .35, .55, (.86, .93, 1), (.30, .25), .08); card("over", p(-8, -52, 86), c, 80 * k, 34 * k, 5.0 * power, (1, .97, .93), .35)
    card("left", p(-92, 20, 24), c, 60 * k, 46 * k, 4.2 * power, (.84, .92, 1), .35, 2, .35, 0, .3); card("right", p(96, 26, 28), c, 36 * k, 60 * k, 4.0 * power, (1, .90, .78), .4); card("low", p(26, 104, 7), c, 80 * k, 9 * k, 3.0 * power, (.90, .95, 1), .5)
    if not bench: card("sweep", p(0, -34, -13), c + (u * 200 - n * 34) * k, 150 * k, 56 * k, .9 * power, (1, .96, .92), .5)


def tower(at, north, tall, power=1.0):
    """Light for the watch taken apart: a column some 110 mm high. Tall strips on both sides and behind, so every level finds the same light, and a card over each shoulder for the level faces."""
    n = Vector((*north, 0)).normalized(); e = Vector((n.y, -n.x, 0)); u = Vector((0, 0, 1)); c = Vector(at); p = lambda a, b, h: c + e * a + n * b + u * h; T = tall + 90
    for name, x, y, w, k, rgb, core in (("left", -95, 5, 44, 6.0, (1, .95, .88), (.3, .1)), ("right", 105, 25, 26, 5.0, (.84, .92, 1), (-.3, .2)), ("low", -50, 95, 22, 4.0, (.88, .94, 1), (0, 0))): card(name, p(x, y, 10), c + u * 10, w, T, k * power, rgb, .4, core=core)
    card("back", p(12, 120, 58), p(0, 0, 0), 190, T, 1.9 * power, (1, .94, .86), .25, 5, .45, .2, .55, (.88, .94, 1), (.25, .1), .10); card("over", p(-20, -70, tall * .5 + 80), c, 120, 70, 6.0 * power, (1, .97, .93), .35); card("sweep", p(0, -60, -tall * .5 - 60), c, 150, 80, 1.6 * power, (1, .96, .92), .5)


def ground(z=-3.0, dark=.012):
    m = bpy.data.meshes.new("table"); r = 600; m.from_pydata([(-r, -r, z), (r, -r, z), (r, r, z), (-r, r, z)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new("table", m); bpy.context.scene.collection.objects.link(o); g = F.G("table"); b = g.n("ShaderNodeBsdfPrincipled"); b.inputs["Base Color"].default_value = (dark, dark, dark * 1.08, 1); b.inputs["Roughness"].default_value = .55; b.inputs["Specular IOR Level"].default_value = .25; m.materials.append(g.done(b.outputs[0])); return o


def pool(at, z, r=70):
    """Dark polished ground with one soft pool of light in the middle, for the watch taken apart. The falling off is in the ground itself, the lamps are those of tower()."""
    o = ground(z); o.name = "pool"; g = F.G("pool"); q = g.n("ShaderNodeNewGeometry"); x, y, _ = g.xyz(F.S(g, q.outputs["Position"])); x, y = x - at[0], y - at[1]; d = g.m("SQRT", x * x + y * y) / r; e = g.m("EXPONENT", d * d * -1.0)
    b = g.n("ShaderNodeBsdfPrincipled"); g.put(b.inputs["Base Color"], g.color(e, (.002, .002, .0022), (.16, .148, .135))); b.inputs["Roughness"].default_value = .30; g.put(b.inputs["Specular IOR Level"], e * .35 + .01); o.data.materials.clear(); o.data.materials.append(g.done(b.outputs[0])); return o


def camera(eye, to, wide, W, H, ap=0.0, sharp=None, up=(0, 0, 1)):
    """wide: millimetres across the picture at the target. ap: radius of the opening in mm, what blurs near and far as a macro lens does."""
    for o in [o for o in bpy.data.objects if o.type == "CAMERA"]: bpy.data.objects.remove(o)
    c = bpy.data.cameras.new("cam"); o = bpy.data.objects.new("cam", c); bpy.context.scene.collection.objects.link(o); eye, to = Vector(eye), Vector(to); d = to - eye; b = -d.normalized(); r = Vector(up).cross(b).normalized(); o.matrix_world = Matrix.Translation(eye) @ Matrix((r, b.cross(r), b)).transposed().to_4x4()
    c.sensor_fit = "HORIZONTAL"; c.sensor_width = 36; c.lens = 36 * d.length / wide; c.clip_start = .5; c.clip_end = 3000; c.dof.use_dof = ap > 0; c.dof.focus_distance = (Vector(sharp or to) - eye).dot(d.normalized()); c.dof.aperture_fstop = max(c.lens / 1000 / (2 * max(ap, 1e-6)), 1e-4) * 1.0; bpy.context.scene.camera = o; return o


def begin():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = "CYCLES"; c = s.cycles; dev = A.get("device", "CPU")
    if dev != "CPU":
        p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = dev; p.get_devices()
        for d in p.devices: d.use = d.type == dev
        c.device = "GPU"; print("cards", [d.name for d in p.devices if d.use], flush=True)
    s.world = bpy.data.worlds.new("w"); s.world.use_nodes = True; b = s.world.node_tree.nodes["Background"]; v = num("dark", .02); b.inputs[0].default_value = (v, v, v * 1.1, 1); s.unit_settings.scale_length = .001
    s.view_settings.view_transform = "AgX"; s.view_settings.look = A.get("look", "AgX - Medium High Contrast"); s.render.use_persistent_data = True; return s


def shoot(path, W, H, n, ev=0.0):
    s = bpy.context.scene; r = s.render; b = [float(x) for x in A["box"].split(",")] if "box" in A else None; r.use_border = r.use_crop_to_border = bool(b)      # box=x0,y0,x1,y1 in parts of the picture, from the top left: only that piece, at its true size
    if b: r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = b[0], b[2], 1 - b[3], 1 - b[1]
    r.resolution_x, r.resolution_y, r.resolution_percentage = int(W), int(H), 100; c = s.cycles; c.samples = int(n); c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_denoising = n < 2000; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_prefilter = "ACCURATE"
    c.max_bounces = 14; c.glossy_bounces = 8; c.transmission_bounces = 14; c.volume_bounces = 1; c.diffuse_bounces = 3; c.sample_clamp_indirect = 8; c.blur_glossy = .3; s.view_settings.exposure = ev; r.image_settings.file_format = "JPEG" if str(path).endswith("jpg") else "PNG"; r.image_settings.quality = 88; r.image_settings.color_mode = "RGB"; r.filepath = str(path); Path(path).parent.mkdir(parents=True, exist_ok=True); t = time.time(); bpy.ops.render.render(write_still=True); print("PICTURE", path, round(time.time() - t), "s", flush=True)


def pieces():
    begin(); bring([ROOT / "build/tmp/pieces/pieces.glb"]); ground(-16); tent((0, 0, 1)); card("under", (6, 22, -9), (4.8, .5, .6), 26, 12, 2.2, (1, .97, .94), .5); W, H = num("W", 900), num("H", 600)
    v = {"all": ((0, -150, 128), (-.6, -.3, .8), 36.0, .9), "bridge": ((-9, -95, 80), (-8.4, 5.2, 1.4), 13.0, .7), "perlage": ((8, -90, 90), (8.2, 6, 1.2), 9.0, .6), "ratchet": ((-12, -95, 85), (-11.8, -6, 1.8), 12.0, .7), "balance": ((9, -100, 78), (9.2, -5.6, 1.8), 12.5, .7), "ruby": ((6, -60, 42), (4.6, .55, .8), 5.0, .4), "jewel": ((-4, -60, 60), (-4.6, 7.4, 1.4), 4.6, .4), "screw": ((-14, -60, 60), (-14.4, 4.4, 1.5), 5.0, .4)}
    for k in A.get("at", "all").split(","): e, t, wide, ap = v[k]; camera(e, t, num("wide", wide), W, H, num("ap", ap)); shoot(Path(A.get("out", ROOT / "build/tmp/pieces")) / f"{k}.png", W, H, num("n", 32), num("ev", -.6))


# az: from where the camera looks, degrees, 0 from 12 o'clock's side (-y), 90 from the crown (+x). el: height over the plate. wide: mm across. ap: lens opening. lift: subsystems taken off so that the lens can see in.
VIEWS = {
    "hero":       dict(to=(-1.0, -3.6, .6), az=-24, el=33, d=230, wide=41, ap=2.0, H=.70, sharp=(-5.2, -12.4, 1.6)),
    "cutaway":    dict(to=(1.0, 1.2, -.5), az=None, el=27, d=200, wide=36.5, ap=1.6, H=.56, cut=True, turn=30, sharp=(4.6, 8.0, .5)),
    "exploded":   dict(to=(0, 0, 0), az=-28, el=21, d=520, wide=None, ap=0, H=1.55, blow=True),
    "balance":    dict(to=(-4.6, -9.4, 1.6), az=-22, el=34, d=140, wide=15.5, ap=2.2, H=.70, sharp=(-4.3, -11.2, 2.4)),
    "escapement": dict(to=(-9.2, -5.7, -1.0), az=-32, el=50, d=120, wide=8.2, ap=1.5, H=.70, lift=("balance.", "hairspring.", "shock.", "train_bridges.", "upper", "fixings.", "motion."), sharp=(-8.9, -5.9, -.8)),
    "winding":    dict(to=(5.4, 7.6, 2.0), az=28, el=42, d=150, wide=20, ap=1.9, H=.70, sharp=(5.6, 5.0, 2.2)),
    "shock":      dict(to=(-4.29, -10.1, 3.6), az=-15, el=40, d=90, wide=6.6, ap=1.1, H=.70, sharp=(-4.29, -10.5, 3.7)),
}


def views():
    s = begin(); want = A.get("views", ",".join(VIEWS)).split(","); skip = [w for w in A.get("skip", "").split(",") if w]; W = num("W", 900); out = Path(A.get("out", ROOT / "renders")); src = sorted((ROOT / "build/crew").glob("*.glb")); print("subsystems", [f.stem for f in src], flush=True); t = time.time(); whole = bring(src, skip); print(len(whole), "pieces", round(time.time() - t), "s", flush=True)
    cut = bring(sorted((ROOT / "build/tmp/cut").glob("*.glb")), skip) if "cutaway" in want else []; bench = any(o["sub"] == "bench" for o in whole); floor = None if bench else ground(-9)
    for k in want:
        v = {**VIEWS[k], **{q: float(A[q]) for q in ("az", "el", "wide", "ap", "d") if q in A}}; on = cut if v.get("cut") else whole; off = whole if v.get("cut") else cut; blow = v.get("blow")
        for o in off: o.hide_render = True
        for o in on:
            o.hide_render = any(w in o["id"] for w in v.get("lift", ())) or bool(blow and o["sub"] == "bench"); b = Vector(o["blow"]) + Vector((0, 0, LAY["blow"].get(o["sub"], 0))) if blow else Vector((0, 0, 0)); o.location = Vector(o["home"]) + b
        if blow and ORDER:
            for o in on:
                if o["id"] in ORDER: o.location = Vector(o["home"]) + Vector(ORDER[o["id"]]["blow"])
        if floor: floor.hide_render = bool(blow)
        to = Vector(v["to"]); az = v["az"]
        if az is None: a, b = np.array(LAY["arbors"]["barrel"][:2]), np.array(LAY["arbors"]["balance"][:2]); q = (a - b) / np.linalg.norm(a - b); az = math.degrees(math.atan2(q[1], q[0])) + num("turn", v["turn"])      # square to the cut, then turned so that the barrel comes nearest
        H = round(num("H", W * v["H"])); bpy.context.view_layer.update()
        if blow:
            P = np.concatenate([np.array([o.matrix_world @ Vector(c) for c in o.bound_box]) for o in on if not o.hide_render]); lo, hi = P.min(0), P.max(0); to = Vector((lo + hi) / 2); e = math.radians(v["el"]); tall = (hi[2] - lo[2]) * math.cos(e) + 38 * math.sin(e); v["wide"] = v["wide"] or max(46, tall * .94 * W / H)
        r, e = math.radians(az), math.radians(v["el"]); back = Vector((math.sin(r) * math.cos(e), -math.cos(r) * math.cos(e), math.sin(e))); eye = to + back * v["d"]; camera(eye, to, v["wide"], W, H, v["ap"], v.get("sharp"))
        for o in [o for o in bpy.data.objects if o.name.split(".")[0] in ("back", "over", "left", "right", "low", "sweep", "under", "front", "rake", "pool", "coil")]: bpy.data.objects.remove(o)
        if blow: pool(to, float(lo[2]) - 12); s.world.node_tree.nodes["Background"].inputs[1].default_value = .12
        else: s.world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
        if blow: tower(to, (-back.x, -back.y), float(hi[2] - lo[2]))
        else: tent(to, 1.0, (-back.x, -back.y), 1.0, bench and not blow and "bench." not in v.get("lift", ()), v["el"])
        if v.get("cut"):      # the cut face stands upright: a low card beside the camera, where the face mirrors it, and a strip that rakes along the face
            q = Vector((q[1], -q[0], 0)).normalized(); m = Vector((-back.x, -back.y, 0)); m = m - 2 * m.dot(q) * q; m = m.normalized(); side = Vector((-q.y, q.x, 0)); card("front", to + m * 62 + Vector((0, 0, 4)), to, 90, 34, 7.0, (1, .96, .90), .35, core=(.2, 0)); card("rake", to + q * 26 + side * 46 + Vector((0, 0, 12)), to + side * 6, 20, 40, 8.0, (1, .97, .92), .4)
        if k in ("balance", "hero"): card("coil", to + Vector((back.x, back.y, 0)).normalized() * 62 + Vector((-24, 0, 17)), to, 46, 9, 9.0, (1, .95, .88), .4)      # one low strip on our side: it runs along every turn of the hairspring
        if k == "escapement": card("under", (to.x, to.y, -3.6), (to.x, to.y, 5), 13, 13, 1.1, (1, .90, .78), .3, seen=.05)      # the lamp in the hollow of the holder: it shines through the two openings of the plate below the stones (dial taken off)
        shoot(out / f"{k}.jpg", W, H, num("n", 64), num("ev", -.5))


if __name__ == "__main__": pieces() if A.get("views") == "pieces" else views()
