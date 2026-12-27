"""Twelve cameras standing on the entry stone. blender -b -P render/contact12.py -- outdir [width]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, scene as S
a = sys.argv[sys.argv.index("--") + 1:]; out = Path(a[0]); out.mkdir(exist_ok=True, parents=True); W = int(a[1]) if len(a) > 1 else 300
s = S.clear(); obs = S.build(); S.plain(obs); S.studio(1.6)
# u along the face (0 locking corner, 1 let-off), w across (-1 dial side, +1 balance side), h over it; aim: mix of +z, tooth, up; lens deg; instant ms
CAMS = [
    dict(u=.95, w=-.90, h=.060, aim="tooth", dz=.10, fov=80, ms=2.6), dict(u=.95, w=-.90, h=.120, aim="tooth", dz=.35, fov=90, ms=2.6), dict(u=.80, w=-.95, h=.050, aim="z", dz=0, fov=90, ms=2.6), dict(u=.95, w=-.60, h=.080, aim="mid", dz=0, fov=95, ms=2.6),
    dict(u=.98, w=-.98, h=.100, aim="mid", dz=.2, fov=95, ms=3.6), dict(u=.98, w=-.98, h=.045, aim="mid", dz=.3, fov=95, ms=3.6), dict(u=1.0, w=-1.0, h=.080, aim="mid", dz=.1, fov=75, ms=1.0), dict(u=.6, w=-.98, h=.070, aim="z", dz=.4, fov=95, ms=1.0),
    dict(u=.4, w=.80, h=.110, aim="over", dz=0, fov=95, ms=2.6), dict(u=.95, w=.5, h=.09, aim="over", dz=0, fov=95, ms=2.6), dict(u=.95, w=-.90, h=.080, aim="z", dz=.15, fov=95, ms=6.0), dict(u=.99, w=-.80, h=.040, aim="tooth", dz=.5, fov=95, ms=1.9)]
for i, c in enumerate(CAMS):
    p = S.pose_at(c["ms"]); S.pose(obs, p["theta"], p["phi"], p["psi"], spring=False); g = S.ground(p["phi"]); e = S.stand(g, c["u"], c["w"], c["h"]); n = np.array([*g["n"], 0]); t = np.array([*g["t"], 0]); z = np.array([0, 0, 1.])
    toe = np.array([*g["lock"], g["z"]]) + n * .03; to = (toe - e) / np.linalg.norm(toe - e); d = {"tooth": to, "z": z, "mid": to * .55 + z * .6, "over": z * .7 - n * .7}[c["aim"]] + n * c["dz"]
    S.camera(e, e + d, up=n, fov=c["fov"], near=.002, fit="AUTO"); S.shot(out / f"c{i:02d}.png", W, int(W * .72), samples=24, exposure=.5)
