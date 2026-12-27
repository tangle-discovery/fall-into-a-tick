#!/usr/bin/env python3
"""assembly.png: the printed escapement as it hangs on the wall, drawn from the same solids that build.py exports. No graphics card needed.

    . ~/shop/env.sh ; python remix/print20/picture.py
"""
import argparse, math, pickle, sys
from pathlib import Path
import numpy as np, numba
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
COLOUR = dict(frame_plate="#d9d4c8", escape_wheel="#d9ae2b", click="#7a5c1e", ratchet_cup="#9a7a35", drum="#9a7a35", lever="#3f6ea5", stone_entry="#c0392b", stone_exit="#c0392b", guard_finger="#274566",
              roller="#d98a3d", safety_roller="#a85a1c", balance_hub="#a9743f", balance_third="#cf9a63", balance_splice="#8a5a2e", spring_washer="#8a5a2e", hairspring="#2e9b87",
              pallet_bridge="#efece4", escape_bridge="#efece4", balance_cock="#efece4", pillar_long="#bdb7a8", pillar_short="#bdb7a8", cord="#333333", weight="#6b7076")
OFF = {"balance_third", "balance_splice", "hairspring", "balance_cock", "balance_hub", "spring_washer", "pillar_short", "escape_bridge", "pallet_bridge", "spacer_staff_front", "nut_m6", "bolt_m6x16", "drum", "ratchet_cup",
       "spacer_escape_front", "spacer_lever_front", "cord", "weight", "bolt_m5x80", "pillar_long"}


def meshes():
    import build as Q
    D = Q.load()
    P = Q.parts()
    X, N = Q.X, Q.N
    st = X["stones"]["entry"]["psi_rest_bank"] / Q.D2R
    A = [(n, m, s) for n, m, s, _ in Q.assembly(P, st, X["angles_deg"]["bank"], -150.0)]
    E, r = X["C_ep"], N["drive"]["drum_radius"]
    down = lambda R, y0, y1: Q.Solid.make_cylinder(R, y0 - y1, Q.Plane(origin=(E[0] + r, y0, 38), z_dir=(0, -1, 0)))
    A += [("cord", "", down(0.8, E[1], E[1] - 62)), ("weight", "steel", down(20, E[1] - 62, E[1] - 104))]
    out = []
    for n, m, s in A:
        v, t = s.tessellate(0.03, 0.1)
        out.append((n, m, np.array([(q.X, q.Y, q.Z) for q in v]), np.array(t)))
    return out


@numba.njit(cache=False)
def raster(P, T, who, Z, W, NX):
    H, L = Z.shape
    for k in range(len(T)):
        a, b, c = P[T[k, 0]], P[T[k, 1]], P[T[k, 2]]
        d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(d) < 1e-12:
            continue
        x0, x1 = max(0, int(min(a[0], b[0], c[0]))), min(L - 1, int(max(a[0], b[0], c[0])) + 1)
        y0, y1 = max(0, int(min(a[1], b[1], c[1]))), min(H - 1, int(max(a[1], b[1], c[1])) + 1)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                u = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / d
                v = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / d
                if u >= -1e-9 and v >= -1e-9 and u + v <= 1 + 1e-9:
                    z = a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2])
                    if z > Z[y, x]:
                        Z[y, x] = z; W[y, x] = who[k]; NX[y, x] = k


def view(M, eye, centre, half, size, ss=2):
    """Straight view (no perspective) from direction eye; half = mm from the middle to the top edge."""
    w, h = size[0] * ss, size[1] * ss
    f = np.array(eye, float); f /= np.linalg.norm(f)
    r = np.cross((0, 1, 0), f); r /= np.linalg.norm(r)
    u = np.cross(f, r)
    k = h / 2 / half
    V, T, who, col, n0 = [], [], [], [], 0
    for i, (n, m, v, t) in enumerate(M):
        q = v - np.array(centre)
        V.append(np.c_[w / 2 + k * q @ r, h / 2 - k * q @ u, k * q @ f]); T.append(t + n0); who.append(np.full(len(t), i)); n0 += len(v)
        c = COLOUR.get(n, "#a3a9b0"); col.append([int(c[j:j + 2], 16) / 255 for j in (1, 3, 5)])
    world = np.concatenate([v for _, _, v, _ in M]); V, T, who, col = np.concatenate(V), np.concatenate(T), np.concatenate(who), np.array(col)
    nrm = np.cross(world[T[:, 1]] - world[T[:, 0]], world[T[:, 2]] - world[T[:, 0]]); nrm /= np.linalg.norm(nrm, axis=1)[:, None] + 1e-12
    nrm *= np.sign(nrm @ f + 1e-12)[:, None]
    Z, W, K = np.full((h, w), -1e9), np.full((h, w), -1), np.full((h, w), -1)
    raster(V, T, who, Z, W, K)
    hit = W >= 0
    light = np.array((-0.45, 0.6, 1.0)); light /= np.linalg.norm(light)
    n = nrm[K]
    shade = 0.42 + 0.58 * np.clip(n @ light, 0, 1)
    depth = np.where(hit, Z, np.nan)
    z0 = np.where(hit, Z, Z[hit].min() - 40 * k)
    for s, g in ((3 * ss, 0.35), (10 * ss, 0.45)):                              # darker in hollows and beside higher parts
        shade *= 1 - g * np.clip((gaussian_filter(z0, s) - z0) / (9 * k), 0, 0.8)
    img = np.where(hit[..., None], col[W] * shade[..., None], 1.0)
    edge = np.zeros_like(hit)
    for ax in (0, 1):
        dz, dn = np.abs(np.roll(z0, 1, ax) - z0) > 1.2 * k, (np.roll(n, 1, ax) * n).sum(-1) < 0.8
        edge |= (dz | (dn & hit) | (np.roll(W, 1, ax) != W))
    img[edge] *= 0.35
    a = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).resize(size, Image.LANCZOS)
    at = lambda p: ((w / 2 + k * (np.array(p) - centre) @ r) / ss, (h / 2 - k * (np.array(p) - centre) @ u) / ss)
    return a, at


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", default=""); ap.add_argument("--out", default=str(HERE / "assembly.png")); a = ap.parse_args()
    if a.cache and Path(a.cache).exists():
        M = pickle.load(open(a.cache, "rb"))
    else:
        M = meshes()
        if a.cache:
            pickle.dump(M, open(a.cache, "wb"))
    left, at1 = view(M, (-0.42, 0.30, 1.0), (0, 32, 25), 212, (1000, 1360))
    right, at2 = view([q for q in M if q[0] not in OFF], (-0.10, 0.08, 1.0), (0, 0, 15), 137, (1000, 1360))
    pic = Image.new("RGB", (2000, 1360), "white"); pic.paste(left, (0, 0)); pic.paste(right, (1000, 0))
    pic.save(a.out, optimize=True); print("wrote", a.out)
