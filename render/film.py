"""The film: the balance and the escapement at a fifteenth of their speed, one swing in 6 seconds, on top of render/crew.py.
    node render/film.mjs                                                          the angles and the hairspring, render/film.json
    blender -b --factory-startup -P render/film.py -- step=pack                   the scene, once, into build/tmp/film/film.blend: later changes in build/crew do not touch a film half done
    blender -b --factory-startup -P render/film.py -- step=frames                 all frames that are not there yet, every fourth first, build/tmp/film/frames; stop it and start it again as you like
    blender -b --factory-startup -P render/film.py -- step=frames from=40 to=60 device=OPTIX W=1920 H=1080 out=DIR
    blender -b --factory-startup -P render/film.py -- step=join                   renders/film.mp4, H.264, and a poster, renders/film.jpg, out of the largest even set that is whole: all frames, every second or every fourth. Fewer frames play slower; none is made up
    ... step=frames only=46 W=320 H=180 out=/tmp/x                                one frame to judge
Settings are key=value: W H n (samples) noise (where a pixel stops) ev shutter threads device from to only out; while packing az el wide ap d (camera), sharp=x,y,z (what is in focus).
Every group turns about its own arbor with keys four to a frame. The hairspring is bent again for the opening and the closing of the shutter of every frame."""
import json, math, os, resource, sys, time
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parent)); import crew as R
A, num, ROOT = R.A, R.num, R.ROOT; HOME = ROOT / "build/tmp/film"; BLEND = Path(A.get("blend", HOME / "film.blend")); OUT = Path(A.get("out", HOME / "frames"))
COLD = BLEND.with_suffix(".json")      # what the scene was packed with: the run reads this and not the repository, which goes on changing
if A.get("step", "frames") == "pack": sys.path.insert(0, str(ROOT / "crew")); from pose import POSE; SET = dict(film=json.loads((ROOT / "render/film.json").read_text()), pose=POSE, wire=json.loads((ROOT / "build/geometry.json").read_text())["hairspring"]["centreline"], arbors=R.LAY["arbors"])
else: SET = json.loads(COLD.read_text())
FILM, POSE, ARB = SET["film"], SET["pose"], SET["arbors"]; N, SUB, SH = FILM["frames"], FILM["samples_per_frame"], FILM["spring"]["per_frame"]
FOLLOW = dict(mainspring="barrel", motion_cannon="centre"); ARBOR = dict(lever="pallet")      # what turns with what; whose arbor
BAL = np.array(ARB["balance"][:2])
# The camera goes once round a small loop, so the last frame runs into the first. az, el: degrees; wide: mm across; ap: radius of the lens opening, mm.
# From the crown's side and steep: from there the rim leaves both pallet stones free (counted over 48 directions).
SHOT = dict(to=(-7.65, -7.1, -.3), az=98, el=62, d=140, wide=9.6, ap=3.2, sharp=(-8.4, -6.8, -.6), daz=5.0, del_=2.0, dwide=.4)
SHOT |= {k: num(k, 0) for k in ("az", "el", "d", "wide", "ap", "daz", "del_", "dwide") if k in A} | {k: tuple(float(v) for v in A[k].split(",")) for k in ("to", "sharp") if k in A}


def angle(group, i):
    """Radians at sample i, also before the first and after the last: one swing further on, the wheels one tooth further."""
    a = FILM["angles"][group]; n = N * SUB; k, r = divmod(i, n); return a[r] + k * (a[n] - a[0])


# ---------------------------------------------------------------- the hairspring
def rest_curve(sag=.00015):
    """The solved wire at rest as dense points and the length up to each, as crew/parts/hairspring.py lays it."""
    C = np.array(SET["wire"], float); P, S = [C[0]], [0.0]
    for i in range(0, len(C) - 2, 2):
        a, b, c = C[i:i + 3]; u, v = b - a, c - a; d = 2 * (u[0] * v[1] - u[1] * v[0]); lc = np.hypot(*v)
        if abs(d) < 1e-9 * lc: n = max(1, int(lc / .05)); q = a + np.outer(np.arange(1, n + 1) / n, v); ds = lc / n
        else:
            uu, vv = u @ u, v @ v; o = a + np.array([v[1] * uu - u[1] * vv, u[0] * vv - v[0] * uu]) / d; r = np.hypot(*(a - o)); t0, t1 = math.atan2(*(a - o)[::-1]), math.atan2(*(c - o)[::-1]); sg = 1 if d > 0 else -1; dt = (sg * (t1 - t0)) % (2 * math.pi)
            n = max(2, int(math.ceil(dt * r / min(.07, math.sqrt(8 * r * sag))))); t = t0 + sg * dt * np.arange(1, n + 1) / n; q = o + r * np.c_[np.cos(t), np.sin(t)]; ds = dt * r / n
        P += list(q); S += list(S[-1] + ds * np.arange(1, n + 1))
    return np.array(P), np.array(S)


def bent(P, S, th, off=None):
    a = th * (1 - S / S[-1]); c, s = np.cos(a), np.sin(a); Q = P if off is None else P + off; X = np.c_[c * Q[:, 0] - s * Q[:, 1], s * Q[:, 0] + c * Q[:, 1]]; T = np.gradient(X, S, axis=0, edge_order=2); return X, T / np.linalg.norm(T, axis=1)[:, None]


def spline(x, y, q):
    """Cubic through y at x, read at q."""
    n = len(x); h = np.diff(x); M = np.zeros((n, n)); b = np.zeros((n, y.shape[1])); M[0, 0] = M[-1, -1] = 1; k = np.arange(1, n - 1); M[k, k - 1], M[k, k], M[k, k + 1] = h[:-1], 2 * (h[:-1] + h[1:]), h[1:]; b[1:-1] = 6 * (np.diff(y[1:], axis=0) / h[1:, None] - np.diff(y[:-1], axis=0) / h[:-1, None])
    M = np.linalg.solve(M, b); k = np.clip(np.searchsorted(x, q) - 1, 0, n - 2); w = h[k][:, None]; u, v = (x[k + 1] - q)[:, None], (q - x[k])[:, None]; return (M[k] * u ** 3 + M[k + 1] * v ** 3) / (6 * w) + (y[k] / w - M[k] * w / 6) * u + (y[k + 1] / w - M[k + 1] * w / 6) * v


class Spring:
    """Knows for every point of the mesh how far along the wire it lies and how far off its middle line, and sets it anew for any angle."""
    def __init__(s, ob):
        s.ob = ob; s.P, s.S = rest_curve(); m = ob.data; v = np.empty(3 * len(m.vertices), np.float32); m.attributes["home"].data.foreach_get("vector", v); V = v.reshape(-1, 3).astype(float); s.z = V[:, 2]; s.org = np.array(ob["home"][:2]); W = V[:, :2] - BAL
        X, T = bent(s.P, s.S, POSE["balance"]); D = np.diff(X, axis=0); l2 = (D * D).sum(1); s.k = np.empty(len(W), int); s.t = np.empty(len(W))
        for a in range(0, len(W), 2000):
            w = W[a:a + 2000]; near = ((w[:, None] - X[None]) ** 2).sum(2).argmin(1); best = np.full(len(w), 1e9)
            for k in (np.clip(near - 1, 0, len(D) - 1), np.clip(near, 0, len(D) - 1)): t = np.clip(((w - X[k]) * D[k]).sum(1) / l2[k], 0, 1); d = np.linalg.norm(w - X[k] - t[:, None] * D[k], axis=1); b = d < best - 1e-12; best[b] = d[b]; s.k[a:a + 2000][b] = k[b]; s.t[a:a + 2000][b] = t[b]
        p, u = s.on(X, T); w = W - p; s.along, s.side = (w * u).sum(1), w[:, 1] * u[:, 0] - w[:, 0] * u[:, 1]; print("hairspring: widest point", round(float(np.abs(s.side).max()), 4), "mm off its middle line, past its ends", round(float(np.abs(s.along).max()), 4), flush=True)
        s.s = np.array(FILM["spring"]["s_mm"]); s.D = np.array(FILM["spring"]["rows"], float).reshape(len(FILM["spring"]["rows"]), -1, 2) * 1e-4
        if m.shape_keys is None: ob.shape_key_add(name="opens"); ob.shape_key_add(name="closes")
    def on(s, X, T): t = s.t[:, None]; u = T[s.k] * (1 - t) + T[s.k + 1] * t; return X[s.k] * (1 - t) + X[s.k + 1] * t, u / np.linalg.norm(u, axis=1)[:, None]
    def at(s, frame):
        """Points at a moment, in frames from the start of the swing."""
        i = frame * SUB; k = math.floor(i + 1e-9); f = i - k; th = angle("balance", k) * (1 - f) + (angle("balance", k + 1) * f if f > 1e-9 else 0); j = (frame % N) * SH; q = int(j); g = j - q; off = s.D[q] * (1 - g) + s.D[min(q + 1, len(s.D) - 1)] * g
        p, u = s.on(*bent(s.P, s.S, th, spline(s.s, off, s.S))); V = p + u * s.along[:, None] + np.c_[-u[:, 1], u[:, 0]] * s.side[:, None]; return np.c_[V + BAL - s.org, s.z].astype(np.float32).ravel()
    def set(s, f, shutter):
        """For picture f (from 1): the bend when the shutter opens and when it closes, and a straight way between."""
        k = s.ob.data.shape_keys; a, b = s.at(f - 1 - shutter / 2), s.at(f - 1 + shutter / 2); k.key_blocks["opens"].data.foreach_set("co", a); k.key_blocks["closes"].data.foreach_set("co", b); s.ob.data.vertices.foreach_set("co", a); k.animation_data_clear(); c = k.key_blocks["closes"]
        for t, v in ((f - shutter / 2, 0.0), (f + shutter / 2, 1.0)): c.value = v; c.keyframe_insert("value", frame=t)
        for q in k.animation_data.action.fcurves[0].keyframe_points: q.interpolation = "LINEAR"
        s.ob.data.update(); s.ob.data.update_tag()


# ---------------------------------------------------------------- the scene
def view(t):
    """Place of the camera at t, 0 to 1 round the loop: eye, target, width, way back."""
    c, s = math.cos(2 * math.pi * t), math.sin(2 * math.pi * t); az, el = math.radians(SHOT["az"] + SHOT["daz"] * c), math.radians(SHOT["el"] + SHOT["del_"] * s); to = Vector(SHOT["to"]); b = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))); return to + b * SHOT["d"], to, SHOT["wide"] - SHOT["dwide"] * s, b


def keys(ob, path, index, F, V):
    if not ob.animation_data: ob.animation_data_create(); ob.animation_data.action = bpy.data.actions.new(ob.name)
    c = ob.animation_data.action.fcurves.new(path, index=index); c.keyframe_points.add(len(F)); c.keyframe_points.foreach_set("co", np.c_[F, V].astype(np.float32).ravel()); c.keyframe_points.foreach_set("interpolation", [1] * len(F)); c.update()      # 1: straight from key to key


def pack():
    t0 = time.time(); s = R.begin(); HOME.mkdir(parents=True, exist_ok=True); s.frame_start, s.frame_end, s.render.fps = 1, N, FILM["fps"]
    if num("edges", 0) == 0:      # the finishes round every edge while shading, six rays a hit, to a hundredth of a millimetre: here that is under a pixel, and the parts have their bevels
        R.F.G.base = lambda g, r=.012: R.F.S(g, g.n("ShaderNodeNewGeometry").outputs["Normal"])
    f, g = num("grain", 20), num("grain_s", .12)
    if f: R.F.FINISH["nickel_grained"] = lambda n: R.F.grained(n, R.F.NICKEL, f=f, s=g, rough=.15, aniso=.75, ang=.35)      # the straight grain of the pallet bridge, 0.05 mm a line: the finer one of the stills is under a pixel here (numbers from the picture maker)
    want = A.get("parts", "plate,fixings,balance,hairspring,escapement,shock,train,train_bridges,barrel_bridge,jewels,barrel,winding").split(","); obs = R.bring([ROOT / f"build/crew/{n}.glb" for n in want], ("oil_tooth",)); moves = {}      # the oil on five of the fifteen teeth would jump where the film joins
    for n in want: moves |= {f"{n}.{k}": p["moves"] for k, p in json.loads((ROOT / f"build/crew/{n}.json").read_text())["parts"].items()}
    # out goes what the lens never sees: boxes that stay outside the picture on the whole way round
    W, H = 16, 9; frames = []
    for t in np.linspace(0, 1, 13): eye, to, wide, b = view(t); r = Vector((0, 0, 1)).cross(b).normalized(); frames.append((eye, r, b.cross(r), b, wide / SHOT["d"] / 2))
    kept = []
    for o in obs:
        C = [o.matrix_world @ Vector(c) for c in o.bound_box] if o.matrix_world.translation.length > 0 else [Vector(o["home"]) + Vector(c) for c in o.bound_box]; seen = False
        if moves.get(o["id"].rsplit(".", 1)[0]) in ("balance", "hairspring"): seen = True
        for eye, r, u, b, k in frames:
            q = [((c - eye).dot(r) / -(c - eye).dot(b) / k, (c - eye).dot(u) / -(c - eye).dot(b) / k * W / H) for c in C]; x, y = zip(*q); seen |= min(x) < 1.25 and max(x) > -1.25 and min(y) < 1.4 and max(y) > -1.4
        if seen: kept.append(o)
        else: bpy.data.objects.remove(o)
    F = 1 + np.arange(-SUB * 2, (N + 2) * SUB + 1) / SUB; hubs = {}; count = {}
    for o in kept:
        g = moves.get(o["id"].rsplit(".", 1)[0], "fixed"); g = FOLLOW.get(g, g); count[g] = count.get(g, 0) + 1
        if g == "hairspring": o.name = "THE_HAIRSPRING"; continue
        if g not in FILM["angles"]: continue
        if g not in hubs:
            e = hubs[g] = bpy.data.objects.new("hub_" + g, None); s.collection.objects.link(e); e.location = (*ARB[ARBOR.get(g, g)][:2], 0); keys(e, "rotation_euler", 2, F, [angle(g, round((f - 1) * SUB)) - POSE[g] for f in F])      # the pieces stand at the pose already
        o.parent = hubs[g]; o.location = Vector(o["home"]) - hubs[g].location
    eye, to, wide, b = view(0); cam = R.camera(eye, to, wide, 16, 9, SHOT["ap"], SHOT["sharp"]); cam.rotation_mode = "QUATERNION"; ts = np.arange(-1, N + 2); K = []; last = None
    for f in ts:
        eye, to, wide, b = view(f / N); r = Vector((0, 0, 1)).cross(b).normalized(); m = R.Matrix((r, b.cross(r), b)).transposed().to_quaternion(); m = -m if last and m.dot(last) < 0 else m; last = m; K.append([*eye, *m, 36 * SHOT["d"] / wide, (Vector(SHOT["sharp"]) - eye).dot(-b)])
    K = np.array(K); fr = ts + 1.0
    for i in range(3): keys(cam, "location", i, fr, K[:, i])
    for i in range(4): keys(cam, "rotation_quaternion", i, fr, K[:, 3 + i])
    keys(cam.data, "lens", 0, fr, K[:, 7]); keys(cam.data, "dof.focus_distance", 0, fr, K[:, 8]); cam.data.dof.aperture_fstop = cam.data.lens / 1000 / (2 * SHOT["ap"])
    az = math.radians(SHOT["az"]); N_ = Vector((-math.sin(az), math.cos(az), 0)); R.tent(SHOT["to"], 1.0, N_[:2], 1.0, False); e = math.radians(num("sky_el", SHOT["el"]))
    R.card("sky", Vector(SHOT["to"]) + (N_ * math.cos(e) + Vector((0, 0, math.sin(e)))) * 105, SHOT["to"], num("sky_w", 120), num("sky_h", 62), num("sky", 1.3), (1, .94, .86), .30, int(num("bars", 5)), num("gap", .5), 0, num("melt", .5), (.86, .93, 1), (.20, .15), .10)      # the camera looks down steeper than in the stills: this is what level faces mirror from here
    # two black flags, out of the lens's sight but not out of the light's: over the arms of the escape wheel and over the fourth wheel. The escape wheel comes back to itself tooth for tooth, but it has four arms, and the fourth wheel
    # goes on by 2.4 degrees in a swing: both would be seen to jump where the film joins. Their corner falls black instead.
    for n, r, z in (("escape", num("flag", 2.3), -.80), ("fourth", num("flag4", 4.25), .22)):
        if r: m = bpy.data.meshes.new("flag_" + n); q = np.linspace(0, 2 * math.pi, 97)[:-1]; x, y = ARB[n][:2]; m.from_pydata([(x + r * math.cos(v), y + r * math.sin(v), z) for v in q], [], [tuple(range(96))]); o = bpy.data.objects.new("flag_" + n, m); s.collection.objects.link(o); o.visible_camera = False; m.materials.append(R.F.get("rubber"))
    print("groups", count, "| pieces kept", len(kept), "of", len(obs), "| triangles", sum(len(o.data.polygons) for o in kept), flush=True); bpy.ops.wm.save_as_mainfile(filepath=str(BLEND), compress=False); COLD.write_text(json.dumps(SET)); print("PACKED", BLEND, round(BLEND.stat().st_size / 1e6), "MB,", round(time.time() - t0), "s", flush=True)


def ready(W, H, n):
    """The cheapest settings that still look like a photograph."""
    s = bpy.context.scene; r = s.render; c = s.cycles; r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100; r.use_motion_blur = num("shutter", .5) > 0; r.motion_blur_shutter = num("shutter", .5); r.motion_blur_position = "CENTER"; r.use_persistent_data = True
    c.samples = n; c.use_adaptive_sampling = True; c.adaptive_threshold = num("noise", .06); c.adaptive_min_samples = min(n, 8); c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"; c.denoising_prefilter = A.get("prefilter", "ACCURATE")
    c.max_bounces, c.glossy_bounces, c.transmission_bounces, c.diffuse_bounces, c.volume_bounces, c.transparent_max_bounces = int(num("bounces", 8)), 4, 8, 1, 0, 4; c.caustics_reflective = c.caustics_refractive = False; c.blur_glossy = .5; c.sample_clamp_indirect = 4
    if "threads" in A: r.threads_mode = "FIXED"; r.threads = int(A["threads"])
    dev = A.get("device", "CPU"); c.device = "CPU" if dev == "CPU" else "GPU"
    if dev != "CPU":
        p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = dev; p.get_devices()
        for d in p.devices: d.use = d.type == dev
        c.denoising_use_gpu = True; print("cards", [d.name for d in p.devices if d.use], flush=True)
    s.view_settings.exposure = num("ev", -.5); r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"; r.use_overwrite = True; return s


def frames():
    W, H, n = int(num("W", 768)), int(num("H", 432)), int(num("n", 9)); shutter = num("shutter", .5); bpy.ops.wm.open_mainfile(filepath=str(BLEND)); s = ready(W, H, n); sp = Spring(bpy.data.objects["THE_HAIRSPRING"]) if "THE_HAIRSPRING" in bpy.data.objects else None; OUT.mkdir(parents=True, exist_ok=True)
    todo = [int(v) for v in A["only"].split(",")] if "only" in A else [f for k in (1, 3, 2, 4) for f in range(k, N + 1, 4) if num("from", 1) <= f <= num("to", N)]; used = lambda: (lambda u: u.ru_utime + u.ru_stime)(resource.getrusage(resource.RUSAGE_SELF))
    for f in todo:
        out = OUT / f"{f:04d}.png"
        if out.exists() and "only" not in A: continue
        t, u = time.time(), used()
        if sp: sp.set(f, max(shutter, .01))
        s.frame_set(f); s.render.filepath = str(OUT / f"part_{f:04d}.png"); bpy.ops.render.render(write_still=True); os.replace(s.render.filepath, out); print(f"FRAME {f} {W}x{H} n={n}: {time.time() - t:.0f} s on the clock, {used() - u:.0f} s of processor", flush=True)


def join():
    """The frames as H.264, sizes as they are, colours as they are."""
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; P = []
    for step in (1, 2, 4):
        P = [OUT / f"{f:04d}.png" for f in range(1, N + 1, step)]
        if all(p.exists() for p in P): break
    else: sys.exit(f"every fourth frame is not whole yet: {sum(p.exists() for p in P)} of {len(P)}")
    im = bpy.data.images.load(str(P[0])); e = s.sequence_editor_create(); q = e.sequences.new_image("film", str(P[0]), 1, 1); [q.elements.append(p.name) for p in P[1:]]; q.frame_final_duration = len(P); r = s.render; r.resolution_x, r.resolution_y, r.resolution_percentage = *im.size, 100; r.fps = FILM["fps"] // step; s.frame_start, s.frame_end = 1, len(P); s.view_settings.view_transform = "Standard"
    r.image_settings.file_format = "FFMPEG"; m = r.ffmpeg; m.format, m.codec, m.audio_codec = "MPEG4", "H264", "NONE"; m.constant_rate_factor = "NONE"; m.video_bitrate = int(num("kbit", 5000)); m.maxrate, m.minrate, m.buffersize = int(num("kbit", 5000) * 1.15), 0, 8000; m.gopsize = 24 // step; m.ffmpeg_preset = "BEST"; mp4 = Path(A.get("film", ROOT / "renders/film.mp4")); r.use_file_extension = False; r.filepath = str(mp4); bpy.ops.render.render(animation=True); j = bpy.data.images.load(str(OUT / f"{int(num('poster', 49)):04d}.png")); r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.quality = "JPEG", "RGB", 90; i = bpy.data.images.new("poster", *j.size); i.pixels.foreach_set(np.array(j.pixels[:], np.float32)); i.save_render(str(mp4.with_suffix(".jpg")), scene=s)      # a new picture, so that the paths of this machine do not go along
    print("FILM", mp4, round(mp4.stat().st_size / 1e6, 2), "MB,", len(P), "frames,", FILM["fps"] // step, "a second", flush=True)


if __name__ == "__main__": dict(pack=pack, frames=frames, join=join)[A.get("step", "frames")]()
