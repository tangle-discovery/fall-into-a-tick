"""The first picture: low over the balance, the watch in its microphone stand. blender -b --factory-startup -P render/open.py -- out [key=value ...]
The camera is `open` in page/src/cameras.json, moved back to 250 mm on its own axis with a longer lens, as the page does (the eye is 250 mm away at the start).
tall=1 the phone. H: picture height, W: width. n: samples. ev: exposure. ap: aperture radius mm (what blurs the far side).
layers=0  one still with everything, out is a png
layers=1  the clean plate and the moving parts for page/src/plate/: out is a folder. only=plate|lever|rim|spring to do a part of it."""
import json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy, numpy as np, scene as S, finish as F
from stand import add_stand
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; out = a[0]; kv = dict(x.split("=") for x in a[1:]); only = kv.pop("only", "plate,lever,rim,spring").split(","); opt = {k: float(v) for k, v in kv.items()}; tall = bool(opt.get("tall")); view = "portrait" if tall else "landscape"
C = json.loads((S.ROOT / "page/src/cameras.json").read_text())["open"][view]
K = dict(W=390 if tall else 1100, H=800 if tall else 466, n=24, ev=0.0, ap=2.6, scale=1.0, sky=1.0, layers=0, stand=1, simple=0); K.update(opt); W, H = int(K["W"]), int(K["H"])
s = S.clear(); obs = S.build(); (S.plain if K["simple"] else lambda o: F.dress(o, 60))(obs); S.studio(K["scale"], K["sky"])
if K["stand"]: add_stand()
eye, to = np.array(C["eye"], float), np.array(C["target"], float); d0 = np.linalg.norm(eye - to); f = 2 * math.atan(math.tan(math.radians(C["fov"]) / 2) * d0 / 250); eye = to + (eye - to) / d0 * 250
if C["side"] == "long": f = 2 * math.atan(math.tan(f / 2) * min(W, H) / max(W, H))
c = S.camera(eye, to, up=C["up"], fov=math.degrees(f if W >= H else 2 * math.atan(math.tan(f / 2) * H / W)), near=20, far=900, fit="VERTICAL")
sharp = np.array(json.loads((S.ROOT / "page/src/cameras.json").read_text())["open"]["sharp_at"], float); c.data.dof.use_dof = K["ap"] > 0; c.data.dof.focus_distance = float((sharp - eye) @ (to - eye) / 250); c.data.dof.aperture_fstop = c.data.lens / 1000 / (2 * max(K["ap"], 1e-6)) * 1.0
print("eye", eye.round(3).tolist(), "vertical field", round(math.degrees(c.data.angle_y), 3), "focus", round(c.data.dof.focus_distance, 2), "f/", round(c.data.dof.aperture_fstop, 3))
RIM = [k for k in ("balance_wheel", "balance_staff", "roller_table", "impulse_jewel") if k in obs]; COIL = [k for k in ("hairspring", "collet") if k in obs]; LEV = [k for k, o in obs.items() if o.get("group") in ("lever", "escape")]
p = S.landing_at(-.6)


def frame(path, n): S.shot(path, W, H, samples=n, exposure=K["ev"], bounces=6)


if not K["layers"]:
    S.pose(obs, p["theta"], p["phi"], p["psi"]); frame(out, int(K["n"])); sys.exit(0)
out = Path(out); out.mkdir(parents=True, exist_ok=True); move = RIM + COIL + LEV; r = s.render
if "plate" in only:
    for k in move: obs[k].hide_render = True
    frame(out / f"{view}.png", int(K["n"]) * 3)


def box(at, rad, z):
    P = [world_to_camera_view(s, c, Vector((at[0] + rad * math.cos(t), at[1] + rad * math.sin(t), h))) for t in np.linspace(0, 6.28, 40) for h in z]; x = [q.x * W for q in P]; y = [(1 - q.y) * H for q in P]
    x0, y0, x1, y1 = max(0, math.floor(min(x)) - 3), max(0, math.floor(min(y)) - 3), min(W, math.ceil(max(x)) + 3), min(H, math.ceil(max(y)) + 3); return [x0, y0, x1 - x0, y1 - y0]


def layer(name, parts, b, values, set_):
    """The parts alone over nothing, cut out behind whatever stands in front of them; only the box is computed."""
    for k, o in obs.items(): o.hide_render = k in move and k not in parts; o.is_holdout = k not in parts
    for o in bpy.data.objects:
        if o.name.startswith("stand_"): o.is_holdout = True
    r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x = b[0] / W, (b[0] + b[2]) / W; r.border_min_y, r.border_max_y = 1 - (b[1] + b[3]) / H, 1 - b[1] / H
    for i, v in enumerate(values):
        f = out / f"{view}-{name}-{i:02d}.png"
        if f.exists(): continue
        set_(v); S.shot(f, W, H, samples=int(K["n"]), exposure=K["ev"], bounces=5, film=True); print("made", f.name, flush=True)
    r.use_border = False


B = S.AT["balance"]; E = S.AT["escape"]; boxes = dict(rim=box(B, 7.15, (-.3, .2)), spring=box(B, 3.95, (.25, .6)), lever=box((E + S.AT["pallet"]) / 2, 4.6, (-1.0, -.6))); (out / f"{view}.json").write_text(json.dumps(dict(size=[W, H], boxes=boxes)))
bank = S.ESC["bankings"]["left"]["phi"]; L = S.POSES["landing"]; rest = [S.landing_at(1.5), S.POSES["rows"][-1]]
if "lever" in only: layer("lever", LEV, boxes["lever"], [0, 1], lambda i: S.pose(obs, 0, bank if i == 0 else -bank, rest[0]["psi"] if i == 0 else rest[1][3]))
if "rim" in only: layer("rim", RIM, boxes["rim"], [i / 30 * 2 * math.pi / 3 for i in range(30)], lambda t: S.pose(obs, t, 0, p["psi"], spring=False))
if "spring" in only: layer("spring", COIL, boxes["spring"], [-5.1 + 10.2 * i / 40 for i in range(41)], lambda t: S.pose(obs, t, 0, p["psi"]))
