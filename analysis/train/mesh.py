"""Roll two real outlines from watch/gears.py against each other. numpy only.

    . ~/shop/env.sh; python -m analysis.train.mesh        prints the four meshes and writes analysis/train/mesh.json

How it works. Look from the pinion's centre. Every point of the wheel tooth stands at some radius r and some angle g from the line of
centres. The leaf in front of it is a wall whose half width at r is known, so the tooth has pushed the leaf at least to g + width(r).
The largest such push over all points and all teeth is where the pinion stands. No formula for cycloids is used, so a wrong tooth, a
wrong depth or a rounded point simply gives another answer. The smallest push from the other side is the free play; if the two cross,
the wheels jam.

Angles: the wheel (driver) turns by psi, the pinion by phi, both positive the way they run. g > 0 is after the line of centres.
"""
import json, math, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from watch import gears as G, layout as LAY                                       # noqa: E402

MESHES = [("barrel_teeth", "centre_pinion", "barrel", "centre"), ("centre_wheel", "third_pinion", "centre", "third"),
          ("third_wheel", "fourth_pinion", "third", "fourth"), ("fourth_wheel", "escape_pinion", "fourth", "escape")]


def arc(a, m, b):
    """Centre and radius through three points; None for a straight line."""
    (ax, ay), (mx, my), (bx, by) = a, m, b
    D = 2 * (ax * (my - by) + mx * (by - ay) + bx * (ay - my))
    if abs(D) < 1e-13:
        return None
    A, M, B = ax * ax + ay * ay, mx * mx + my * my, bx * bx + by * by
    cx = (A * (my - by) + M * (by - ay) + B * (ay - my)) / D; cy = (A * (bx - mx) + M * (ax - bx) + B * (mx - ax)) / D
    return cx, cy, math.hypot(ax - cx, ay - cy)


def segments(loop, i0, i1):
    """Pieces of a loop between two entries, each a function of 0..1 -> point, with its radius (inf for a line)."""
    out = []
    for i in range(i0, i1):
        a, q = loop[i][-2:], loop[i + 1]
        c = arc(a, q[:2], q[2:]) if len(q) == 4 else None
        b = q[-2:]
        if c is None:
            out.append((lambda t, a=a, b=b: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), math.inf))
        else:
            cx, cy, r = c; m = q[:2]
            t0, tm, t1 = (math.atan2(p[1] - cy, p[0] - cx) for p in (a, m, b))
            w = lambda x: (x + math.pi) % (2 * math.pi) - math.pi
            sweep = w(tm - t0) + w(t1 - tm)
            out.append((lambda t, cx=cx, cy=cy, r=r, t0=t0, s=sweep: (cx + r * np.cos(t0 + s * t), cy + r * np.sin(t0 + s * t)), r))
    return out


class Tooth:
    """Tooth 0 of a wheel, root to root, as dense points with tangent and radius of curvature."""
    def __init__(self, g, n):
        per = (len(g["loop"]) - 1) // g["z"]
        self.x, self.y, self.R, self.tx, self.ty = [], [], [], [], []
        self.edge = []
        for f, r in segments(g["loop"], 0, per - 1):                            # last entry of each tooth is the root arc to the next
            t = np.linspace(0, 1, n); x, y = f(t); x = np.broadcast_to(x, n); y = np.broadcast_to(y, n)
            d = 1e-6; x2, y2 = f(t + d); x1, y1 = f(t - d); h = np.hypot(np.asarray(x2) - x1, np.asarray(y2) - y1)
            self.x.append(x); self.y.append(y); self.R.append(np.full(n, r)); self.tx.append((x2 - x1) / h); self.ty.append((y2 - y1) / h)
            e = np.zeros(n, bool); e[[0, 1, -2, -1]] = True; self.edge.append(e)
        for k in ("x", "y", "R", "tx", "ty"):
            setattr(self, k, np.concatenate([np.broadcast_to(v, n) for v in getattr(self, k)]))
        self.edge = np.concatenate(self.edge)


class Leaf:
    """Half width of a pinion leaf, as an angle, at each radius from the root to the point."""
    def __init__(self, p, n=6000):
        per = (len(p["loop"]) - 1) // p["z"]
        L = p["loop"]; rs, es = [], []
        segs = segments(L, 0, per)                                               # flank, head (4 arcs), flank, root
        half = segs[: (per - 1) // 2 + 1]
        for f, _ in half:
            x, y = f(np.linspace(0, 1, n)); x = np.broadcast_to(x, n); y = np.broadcast_to(y, n)
            keep = y <= 1e-12; rs.append(np.hypot(x, y)[keep]); es.append(-np.arctan2(y, x)[keep])
        x, y = segs[-1][0](np.linspace(1, 0, n)); c = np.arctan2(y, x)           # the root arc, seen from the leaf before
        a = np.asarray(c); r = np.hypot(x, y); k = a >= math.pi / p["z"]
        rs.insert(0, r[~k][::-1][np.argsort(r[~k][::-1])]); es.insert(0, a[~k][::-1][np.argsort(r[~k][::-1])])
        r, e = np.concatenate(rs), np.concatenate(es); o = np.argsort(r, kind="stable")
        self.r, self.e = r[o], e[o]; self.root, self.tip = float(self.r[0]), float(self.r[-1])
        self.pitch = p["pitch_r"]
        self.head_R = [r for _, r in half if r < 1e6]

    def width(self, r):
        return np.interp(r, self.r, self.e)


def roll(wheel, pinion, C, steps=240, n=400, pitches=1.0):
    """Turn the wheel through one pitch (or more). Where it touches, which way it pushes and slides. Friction comes later."""
    t, leaf, z1, z2 = Tooth(wheel, n), Leaf(pinion), wheel["z"], pinion["z"]
    p1, p2 = 2 * math.pi / z1, 2 * math.pi / z2
    psi = p1 * pitches * ((np.arange(steps) + 0.5) / steps - 0.5)
    keys = ("psi", "phi", "x", "y", "tooth", "play", "ratio", "slide", "nx", "ny", "tx", "ty", "g", "Rw", "Rl", "r1", "r2")
    out = {k: np.empty(steps) for k in keys}
    for i, ps in enumerate(psi):
        lo, hi, best = -1e9, 1e9, None
        for j in range(-2, 3):
            c, s = math.cos(ps + j * p1), math.sin(ps + j * p1); x, y = c * t.x - s * t.y, s * t.x + c * t.y
            dx = C - x; r2 = np.hypot(dx, y); near = r2 <= leaf.tip
            if not near.any():
                continue
            g = np.arctan2(y, dx); w = leaf.width(r2)
            f = np.where(near, g + w, -1e9) - j * p2; b = np.where(near, g - w, 1e9) - (j - 1) * p2
            k = int(np.argmax(f))
            if f[k] > lo:
                lo, best = float(f[k]), (j, k, float(x[k]), float(y[k]), c, s)
            hi = min(hi, float(b.min()))
        j, k, x, y, c, s = best; dx = C - x; r2 = math.hypot(dx, y)
        tx, ty = c * t.tx[k] - s * t.ty[k], s * t.tx[k] + c * t.ty[k]             # along the tooth
        if t.edge[k]:                                                             # on a corner of the tooth the leaf's face decides
            d = 2e-6; dw = float(leaf.width(r2 + d) - leaf.width(r2 - d)) / (2 * d); ex, ey = -dx / r2, y / r2
            tx, ty = ex - dw * r2 * ey, ey + dw * r2 * ex; h = math.hypot(tx, ty); tx, ty = tx / h, ty / h
        nx, ny = -ty, tx
        if ny < 0: nx, ny = -nx, -ny                                              # the push goes the way the wheel runs
        P = x - y * nx / ny                                                       # where the push crosses the line of centres
        ratio = P / (C - P)                                                       # pinion speed over wheel speed
        slide = (-y - y * ratio) * tx + (x - (C - x) * ratio) * ty                # slide of tooth on leaf, mm per rad of the wheel
        vals = (ps, lo, x, y, j, hi - lo, ratio, slide, nx, ny, tx, ty, math.degrees(math.atan2(y, dx)), t.R[k], math.inf if r2 <= leaf.pitch else min(leaf.head_R), math.hypot(x, y), r2)
        for key, val in zip(keys, vals):
            out[key][i] = val
    return out


def rub(o, C, mu):
    """Friction on a rolled pitch: torque on the pinion, and the push on it (along the line of centres, across it), per unit torque on the wheel."""
    q = mu * np.sign(o["slide"]); fx, fy = o["nx"] + q * o["tx"], o["ny"] + q * o["ty"]
    T1 = o["x"] * fy - o["y"] * fx; T2 = (C - o["x"]) * fy + o["y"] * fx
    return {"moment": T2 / T1, "fx": fx / T1, "fy": fy / T1, "normal": 1 / T1, "eff": T2 / T1 * o["ratio"]}


def summary(w, p, C, mu=0.15, steps=240, n=400):
    o = roll(w, p, C, steps, n); f = rub(o, C, mu); z1, z2 = w["z"], p["z"]; p1 = 2 * math.pi / z1; ideal = z1 / z2
    phi = np.concatenate([o["phi"], [o["phi"][0] + 2 * math.pi / z2]]); m = f["moment"]
    work = float(np.sum(m * np.diff(phi)) / p1)                                    # work out over work in, taken from the turned angles alone
    same = np.diff(o["tooth"]) == 0; d = np.diff(o["phi"]) / np.diff(o["psi"]); mid = 0.5 * (o["ratio"][1:] + o["ratio"][:-1])
    return {"efficiency": float(f["eff"].mean()), "efficiency_by_work": work, "efficiency_low": float(f["eff"].min()), "torque_low": float(m.min() * ideal), "torque_high": float(m.max() * ideal),
            "torque_sd": float(m.std() / m.mean()), "speed_low": float(o["ratio"].min() / ideal), "speed_high": float(o["ratio"].max() / ideal), "speed_check": float(np.median(np.abs(d - mid)[same]) / ideal),
            "first_deg": float(o["g"].min()), "last_deg": float(o["g"].max()), "pinion_step_deg": 360 / z2, "before_line_share": float((o["y"] < 0).mean()),
            "contact_ratio": contact_ratio(w, p, C), "pressure_max_deg": float(np.degrees(np.arctan2(np.abs(o["nx"]), o["ny"])).max()), "play_mm": float(o["play"].min() * p["pitch_r"]),
            "slide_mm_per_tooth": float(np.abs(o["slide"]).mean() * p1), "slide_max_mm_per_rad": float(np.abs(o["slide"]).max())}, o, f


def contact_ratio(w, p, C, gap=0.002):
    """Pitches over which one pair stays within gap mm of its leaf while its neighbours carry. With 2 um: the teeth of a real watch."""
    t, leaf = Tooth(w, 200), Leaf(p, 2000); p1, p2 = 2 * math.pi / w["z"], 2 * math.pi / p["z"]; N = 120; pushes = np.full((N, 7), -9.0)
    for i in range(N):
        for j in range(-3, 4):
            c, s = math.cos(p1 * (i / N + j)), math.sin(p1 * (i / N + j)); x, y = c * t.x - s * t.y, s * t.x + c * t.y; r = np.hypot(C - x, y); near = r <= leaf.tip
            if near.any(): pushes[i, j + 3] = float((np.arctan2(y, C - x) + leaf.width(r))[near].max()) - j * p2
    return float((pushes > pushes.max(1, keepdims=True) - gap / p["pitch_r"]).sum(1).mean())


def four(overrides=None):
    P = LAY.WP.load(overrides); lay, g = LAY.solve(P)
    dist = {(m["wheel"], m["pinion"]): m["distance"] for m in lay["meshes"]}
    return P, lay, g, [(w, p, a, b, dist[(w, p)]) for w, p, a, b in MESHES]


def claims(readme, rows):
    """rows: (what, number now, number printed in the README, how far it may drift). Stops with an error when a README has gone stale."""
    old = [f"{w}: README says {said}, now {now:.4g}" for w, now, said, may in rows if abs(now - said) > may]
    if old: raise SystemExit(f"{readme} is out of date. " + "; ".join(old))
    print(f"{len(rows)} numbers in {readme} still hold")


if __name__ == "__main__":
    P, lay, g, M = four()
    for w, p, a, b, C in M:
        s, o, f = summary(g[w], g[p], C)
        print(f"{g[w]['z']}/{g[p]['z']}", {k: round(v, 5) for k, v in s.items()})
