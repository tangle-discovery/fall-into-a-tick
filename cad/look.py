#!/usr/bin/env python3
"""Look at build/movement.glb without a graphics card: decode it and draw it with a small software rasteriser.

    python cad/look.py OUT_DIR [view ...]        views: top dial iso escapement balance section
"""
import json, math, struct, sys
from pathlib import Path
import numpy as np
from numba import njit
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent


def load(path=ROOT / "build" / "movement.glb"):
    b = Path(path).read_bytes(); n = struct.unpack("<I", b[12:16])[0]; d = json.loads(b[20:20 + n]); B = b[20 + n + 8:]; out = {}
    for nd in d["nodes"]:
        pr = d["meshes"][nd["mesh"]]["primitives"][0]; A, V = d["accessors"], d["bufferViews"]; p = A[pr["attributes"]["POSITION"]]; v = V[p["bufferView"]]
        raw = np.frombuffer(B, np.dtype([("p", "<i2", 3), ("a", "<i2"), ("n", "i1", 3), ("b", "i1")]), p["count"], v["byteOffset"]); i = A[pr["indices"]]; w = V[i["bufferView"]]
        idx = np.frombuffer(B, "<u2" if i["componentType"] == 5123 else "<u4", i["count"], w["byteOffset"]).reshape(-1, 3).astype(np.int64)
        m = d["materials"][pr["material"]]
        out[nd["name"]] = dict(P=raw["p"] / 32767 * nd["scale"][0] + np.array(nd["translation"]), N=raw["n"] / 127.0, T=idx, c=np.array(m["pbrMetallicRoughness"]["baseColorFactor"][:3]), extras=nd["extras"])
    return out


@njit(cache=True)
def raster(X, N, T, C, zb, img, nb, H, W):
    for t in range(T.shape[0]):
        a, b, c = T[t]; x0, y0, z0 = X[a]; x1, y1, z1 = X[b]; x2, y2, z2 = X[c]
        A = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(A) < 1e-12: continue
        for y in range(max(0, int(math.ceil(min(y0, y1, y2)))), min(H - 1, int(math.floor(max(y0, y1, y2)))) + 1):
            for x in range(max(0, int(math.ceil(min(x0, x1, x2)))), min(W - 1, int(math.floor(max(x0, x1, x2)))) + 1):
                u = ((x - x0) * (y2 - y0) - (x2 - x0) * (y - y0)) / A; v = ((x1 - x0) * (y - y0) - (x - x0) * (y1 - y0)) / A; w = 1 - u - v
                if u < -1e-9 or v < -1e-9 or w < -1e-9: continue
                z = w * z0 + u * z1 + v * z2
                if z > zb[y, x]:
                    zb[y, x] = z
                    for k in range(3): nb[y, x, k] = w * N[a, k] + u * N[b, k] + v * N[c, k]; img[y, x, k] = C[k]


def draw(parts, out, eye, focal, up=(1, 0, 0), half=19.5, size=1300, ss=2, show=None, clip=None, ghost=()):
    f = np.asarray(focal, float); d = np.asarray(eye, float) - f; d /= np.linalg.norm(d); r = np.cross(up, d); r /= np.linalg.norm(r); u = np.cross(d, r); W = H = size * ss; s = W / 2 / half
    zb = np.full((H, W), -1e9); img = np.zeros((H, W, 3)); nb = np.zeros((H, W, 3)); R = np.stack([r, u, d], 1)
    for n, p in parts.items():
        if show and not show(n): continue
        X = (p["P"] - f) @ R; X[:, 0] = W / 2 + s * X[:, 0]; X[:, 1] = H / 2 - s * X[:, 1]; T = p["T"]
        if clip is not None: T = T[clip(p["P"][T].mean(1))]
        raster(X, p["N"] @ R, T, p["c"], zb, img, nb, H, W)
    hit = zb > -1e8; n = nb / np.maximum(np.linalg.norm(nb, axis=2, keepdims=True), 1e-9); back = n[..., 2] < 0; n[back] *= -1
    ref = np.stack([2 * n[..., 2] * n[..., 0], 2 * n[..., 2] * n[..., 1], 2 * n[..., 2] ** 2 - 1], 2)      # a studio: big soft box above left, strip right, dark floor
    box = np.exp(-(((ref[..., 0] + .45) / .38) ** 2 + ((ref[..., 1] - .5) / .45) ** 2)); strip = np.exp(-((ref[..., 0] - .75) / .12) ** 2) * (ref[..., 1] > -.6)
    e = .30 + .28 * ref[..., 1] + 1.0 * box + .5 * strip; e = np.where(ref[..., 2] > .985, e + .10, e); L = np.clip(e, .03, 2)[..., None]
    col = img * L * 1.1 + .05 * L; col = np.where(back[..., None], col * .35, col); col = np.where(hit[..., None], col, .82)
    # contact shade: darker where the neighbours stand in front
    from scipy.ndimage import gaussian_filter
    zz = np.where(hit, zb, np.nan); m = np.nan_to_num(zz, nan=np.nanmin(zz)); ao = np.clip((gaussian_filter(m, 6 * ss) - m) / .9, 0, .55); col *= np.where(hit, 1 - ao, 1)[..., None]
    g = np.clip(col, 0, 1) ** (1 / 2.2); g = g.reshape(size, ss, size, ss, 3).mean((1, 3)); Image.fromarray((g * 255).astype(np.uint8)).save(out)


def views(P, D, which=()):
    D = Path(D); D.mkdir(parents=True, exist_ok=True); arb = json.loads((ROOT / "build" / "geometry.json").read_text())["layout"]["arbors"]; pal, bal = arb["pallet"], arb["balance"]
    small = lambda n: not n.startswith(("balance_cock", "barrel_bridge", "train_bridge", "regulator", "stud", "shock_block_upper", "shock_setting_upper", "incabloc_spring_upper", "jewel_balance_cap_upper", "jewel_balance_hole_upper", "hairspring_stud", "screw_balance"))
    V = {"top": lambda o: draw(P, o, (0, 0, 100), (0, 0, 0)), "dial": lambda o: draw(P, o, (0, 0, -100), (0, 0, 0)), "iso": lambda o: draw(P, o, (-60, 0, 42), (-1, 0, 0), (0, 0, 1), 18.5),
         "open": lambda o: draw(P, o, (0, 0, 100), (0, 0, 0), show=lambda n: small(n)),
         "escapement": lambda o: draw(P, o, (pal[0] - 30, pal[1] + 6, 32), (pal[0] - .3, pal[1] + .2, -.8), (0, 0, 1), 5.2, show=lambda n: small(n) and not n.startswith(("pallet_bridge", "screw_pallet", "pin_pallet", "jewel_pallet_upper", "hairspring", "collet", "balance_wheel"))),
         "balance": lambda o: draw(P, o, (bal[0] - 40, bal[1] - 25, 38), (bal[0], bal[1], .5), (0, 0, 1), 7.8),
         "section": lambda o: draw(P, o, (0, 0, 0) + np.array([-pal[1] + bal[1], pal[0] - bal[0], 0]) * 20 + np.array([*bal, 0]), (bal[0] - 1.5 * (bal[0] - pal[0]) / 4.95 * 1.5, bal[1] - 1.5 * (bal[1] - pal[1]) / 4.95 * 1.5, 0), (0, 0, 1), 9.5,
                                   clip=lambda c, q=np.array([-(bal[1] - pal[1]), bal[0] - pal[0]]) / 4.95: (c[:, :2] - np.array(bal)) @ -q < 0.0)}
    for k in (which or V): V[k](D / f"{k}.png"); print(D / f"{k}.png")


if __name__ == "__main__":
    views(load(), sys.argv[1] if len(sys.argv) > 1 else "look", sys.argv[2:])
