#!/usr/bin/env python3
"""A quick look at crew files, a second or two, no Blender.
    python crew/peek.py /tmp/x.png train_bridge barrel_bridge --view 35,40 --at -6,2,1 --span 12 --cut y=2.374 --hide dial
view: top, under, or turn,height in degrees. at: middle of the picture. span: width of the picture in mm. cut: drops everything on the far side of a plane, x<3 or y>2 or z>1; cut faces show orange. No names: everything there is."""
import argparse, glob, json, os, struct, sys
import numpy as np
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.expanduser("~/.cache/numba-crew")); from numba import njit
from PIL import Image
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build", "crew")
COL = dict(nickel=(.80, .77, .72), bevel=(.93, .92, .90), steel=(.70, .71, .73), brass=(.86, .66, .33), glucydur=(.85, .62, .30), gold=(.95, .72, .35), hairspring=(.12, .18, .42), spring=(.62, .63, .66), mainspring=(.6, .61, .64), ruby=(.62, .03, .10), shellac=(.55, .26, .05), engraving=(.03, .03, .03), oil=(.8, .7, .4), grease=(.8, .75, .6), dial=(.92, .92, .9), wood=(.35, .2, .1), leather=(.2, .12, .08), rhodium=(.85, .85, .86))
def colour(m): return (.05, .10, .55) if m == "steel_blued" else (.45, .46, .48) if m in ("steel_thread", "nickel_perlage") else next((c for k, c in COL.items() if m.startswith(k)), (.5, .5, .5))


def load(names=None, hide=()):
    P, N, C, I, L = [], [], [], [], []
    for f in ([f"{OUT}/{n}.glb" for n in names] if names else sorted(glob.glob(f"{OUT}/*.glb"))):
        b = open(f, "rb").read(); n = struct.unpack_from("<I", b, 12)[0]; g = json.loads(b[20:20 + n]); B = b[28 + n:]
        def get(i): a = g["accessors"][i]; v = g["bufferViews"][a["bufferView"]]; return np.frombuffer(B, "<f4" if a["componentType"] == 5126 else "<u4", a["count"] * (3 if a["type"] == "VEC3" else 1), v["byteOffset"]).reshape((-1, 3) if a["type"] == "VEC3" else -1)
        for nd in g["nodes"]:
            if any(h in nd["name"] for h in hide): continue
            t = nd["translation"]; a = 2 * np.arctan2(nd["rotation"][1], nd["rotation"][3]); c, s = np.cos(a), np.sin(a); R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
            for p in g["meshes"][nd["mesh"]]["primitives"]:
                q = lambda k: (lambda u: np.c_[u[:, 0], -u[:, 2], u[:, 1]])(get(p["attributes"][k])).astype(float) @ R.T
                i = get(p["indices"]).reshape(-1, 3); P.append((q("POSITION") + [t[0], -t[2], t[1]])[i]); N.append(q("NORMAL")[i]); C.append(np.tile(colour(g["materials"][p["material"]]["name"]), (len(i), 1))); I.append(np.full(len(i), len(L)))
            L.append(nd["name"])
    return np.concatenate(P), np.concatenate(N), np.concatenate(C), np.concatenate(I), L


@njit(cache=True)
def raster(X, NN, C, W, H, cut, img, zb, V, wp):
    for k in range(len(X)):
        x0, y0, z0 = X[k, 0]; x1, y1, z1 = X[k, 1]; x2, y2, z2 = X[k, 2]; d = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(d) < 1e-9: continue
        a, b = max(0, int(min(x0, x1, x2))), min(W - 1, int(max(x0, x1, x2)) + 1); c, e = max(0, int(min(y0, y1, y2))), min(H - 1, int(max(y0, y1, y2)) + 1)
        for j in range(c, e + 1):
            for i in range(a, b + 1):
                px, py = i + .5, j + .5; w1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / d; w2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / d; w0 = 1 - w1 - w2
                if w0 < 0 or w1 < 0 or w2 < 0: continue
                z = w0 * z0 + w1 * z1 + w2 * z2
                if z <= zb[j, i]: continue
                if cut[3] != 0:
                    q = w0 * wp[k, 0] + w1 * wp[k, 1] + w2 * wp[k, 2]; s = q[0] * cut[0] + q[1] * cut[1] + q[2] * cut[2]
                    if s > cut[4]: continue
                zb[j, i] = z; n = w0 * NN[k, 0] + w1 * NN[k, 1] + w2 * NN[k, 2]; n = n / max(1e-9, np.sqrt((n * n).sum())); f = (n * V[2]).sum()
                if f < -.02 and cut[3] != 0: img[j, i, 0] = .95; img[j, i, 1] = .45; img[j, i, 2] = .08; continue
                if f < 0: f = -f; n = -n
                r = 2 * f * n - V[2]; u = (r * V[0]).sum(); v = r[2]; g = .16 + .30 * max(0., v)
                g += 1.05 / (1 + np.exp(-(((r * V[1]).sum() * .75 - u * .65) - .28) * 14)) * (1 if v > -.2 else .2); g += .35 / (1 + np.exp(-((u) - .86) * 22))
                for m in range(3): img[j, i, m] = C[k, m] * (g * .85 + .22 * f)


def shot(out, names=None, view="35,45", at=(0, 0, 0), span=40, cut=None, hide=(), size=900):
    P, N, C, I, L = load(names, hide); el, az = {"top": (90, 0), "under": (-90, 0)}.get(view) or (float(view.split(",")[1]), float(view.split(",")[0])); a, e = np.radians(az), np.radians(el)
    d = np.array([-np.sin(a) * np.cos(e) , -np.cos(a) * np.cos(e), np.sin(e)]); r = np.array([np.cos(a), -np.sin(a), 0]) * (1 if el > -90 else 1); u = np.cross(d, r); V = np.array([r, u, d]); S = 2; W = size * S; k = W / span
    Q = (P - np.array(at)) @ V.T; X = np.stack([W / 2 + Q[..., 0] * k, W / 2 - Q[..., 1] * k, Q[..., 2]], -1); c = np.zeros(5)
    if cut: ax, op, val = cut[0], cut[1], float(cut[2:]); s = 1 if op in ">=" else -1; c["xyz".index(ax)] = s; c[3] = 1; c[4] = s * val
    img = np.full((W, W, 3), .055); zb = np.full((W, W), -1e9); raster(X, N, C, W, W, c, img, zb, V, P)
    img = np.clip(img, 0, 1.4); img = (img / (1 + img * .25)) ** (1 / 2.2); img = img.reshape(size, S, size, S, 3).mean((1, 3)); Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(out); print(out, len(P), "triangles", len(L), "pieces")


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("out"); p.add_argument("names", nargs="*"); p.add_argument("--view", default="35,45"); p.add_argument("--at", default="0,0,0"); p.add_argument("--span", type=float, default=40); p.add_argument("--cut"); p.add_argument("--hide", default=""); p.add_argument("--size", type=int, default=900); a = p.parse_args()
    shot(a.out, a.names or None, a.view, [float(x) for x in a.at.split(",")], a.span, a.cut, [h for h in a.hide.split(",") if h], a.size)
