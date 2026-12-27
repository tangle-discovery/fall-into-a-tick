"""Watch teeth. Standard library and numpy only.

    python -m watch.gears        prints every mesh and checks the shapes against ETA's drawing

Watch trains do not use involutes. The wheel drives the pinion from the line of centres outward, so that the teeth are always
parting and never butting: that needs a wheel tooth whose head is an epicycloid and a pinion leaf whose flank is a straight
radius. Both are drawn by one circle of half the pinion's pitch radius: rolled outside the wheel it draws the head of the
tooth, rolled inside the pinion it draws a hypocycloid that is a straight line through the pinion's centre. The pair is
conjugate, so the ratio is exact in the head. (NIHS 20-02 and 20-25 replace the epicycloid by an arc of a circle that a
cutter grinder can make; the difference here is printed by the check and is under a micron or two.)

Proportions in modules m, as in BS 978-2 and NIHS 20-25:
  wheel tooth pi/2 thick on the pitch circle, leaf 1.05 thick up to 10 leaves and 1.25 from 11 up. The rest is backlash,
  about half a module, which is what lets a train run with dust in it.
  leaf head rounded, 0.525 or 0.625 high plus a little.

A loop is a list of points in mm: [x, y] is a straight step, [xm, ym, x, y] an arc through the middle point. Same form as
cad/measured/outlines.json, so CAD makes true arcs and not facets. Tooth number 0 is centred on angle 0.
"""
import math
import numpy as np


class CannotMesh(Exception):
    pass


def _pol(r, a):
    return [r * math.cos(a), r * math.sin(a)]


def epicycloid(r1, rho, t):
    """Point after the rolling circle has gone round by t: (radius, angle from the start on the pitch circle)."""
    k = (r1 + rho) / rho
    x = (r1 + rho) * math.cos(t) - rho * math.cos(k * t)
    y = (r1 + rho) * math.sin(t) - rho * math.sin(k * t)
    return math.hypot(x, y), math.atan2(y, x)


def _bisect(f, a, b, n=80):
    fa = f(a)
    if fa * f(b) > 0:
        raise CannotMesh("no root: the tooth does not close")
    for _ in range(n):
        c = (a + b) / 2
        if fa * f(c) <= 0:
            b = c
        else:
            a, fa = c, f(c)
    return (a + b) / 2


def _t_at_angle(r1, rho, h):
    return _bisect(lambda t: epicycloid(r1, rho, t)[1] - h, 1e-9, math.pi * rho / (r1 + rho) * 1.0)


def _t_at_radius(r1, rho, r):
    return _bisect(lambda t: epicycloid(r1, rho, t)[0] - r, 1e-9, math.pi * rho / (r1 + rho))


def wheel(z, m, z_mate, thickness=math.pi / 2, tip_land=0.28, dedendum=None, addendum=None, pieces=2):
    """Wheel tooth: epicycloid head, radial flank, round root. Lengths in modules except m (mm).
    z_mate leaves draw the epicycloid. tip_land: width left at the point, so a cutter and a finger survive it."""
    r1, rho = m * z / 2, m * z_mate / 4
    h = thickness * m / 2 / r1                                  # half tooth as an angle
    def half_at(t):
        r, a = epicycloid(r1, rho, t); return (h - a) * r - tip_land * m / 2
    t_tip = _bisect(half_at, 1e-9, _t_at_angle(r1, rho, h))
    if addendum is not None and epicycloid(r1, rho, t_tip)[0] > r1 + addendum * m:
        t_tip = _t_at_radius(r1, rho, r1 + addendum * m)
    r_tip, a_tip = epicycloid(r1, rho, t_tip)
    ded = 1.57 if dedendum is None else dedendum                # BS 978-2 wheel dedendum, modules
    gap = 2 * math.pi / z - 2 * h                               # space at the pitch circle
    # round root: a full radius tangent to both radial flanks
    r_root = r1 - ded * m
    rc = r_root / (1 - math.sin(gap / 2)); rf = rc * math.sin(gap / 2)          # centre and radius of the root arc
    rt = rc * math.cos(gap / 2)                                  # where the flank meets it
    if rt >= r1:
        raise CannotMesh(f"wheel z={z}: root radius reaches the pitch circle")
    loop = []
    for i in range(z):
        c = 2 * math.pi * i / z
        if i == 0:
            loop.append(_pol(rt, c - h))
        loop.append(_pol(r1, c - h))
        for sgn, order in ((-1, range(pieces)), (1, range(pieces - 1, -1, -1))):
            for k in order:
                a0, a1 = t_tip * k / pieces, t_tip * (k + 1) / pieces
                rm, am = epicycloid(r1, rho, (a0 + a1) / 2)
                r2, a2 = epicycloid(r1, rho, a1 if sgn < 0 else a0)
                loop.append(_pol(rm, c + sgn * (h - am)) + _pol(r2, c + sgn * (h - a2)))
            if sgn < 0:                                         # small round at the point
                loop.append(_pol(r_tip + 0.03 * m, c) + _pol(r_tip, c + (h - a_tip)))
        loop.append(_pol(rt, c + h))
        n = 2 * math.pi * (i + 1) / z
        loop.append(_pol(r_root, c + math.pi / z) + _pol(rt, n - h))
    return {"kind": "wheel", "z": z, "m": m, "loop": loop, "pitch_r": r1, "tip_r": r_tip + 0.03 * m, "root_r": r_root,
            "head": (r_tip - r1) / m, "half_angle": h, "rho": rho}


def winding_wheel(z, m, tip, root, shoulder, thickness, head_radius, nose):
    """Tooth of the crown wheel and the ratchet wheel as ETA draws it: round root, radial flank up to the shoulder, where it is thickest, then two arcs
    that meet in a point like a pointed arch. The point is rounded by `nose`, and the round reaches the tip circle. All in modules; tip above the pitch circle, root and shoulder below it."""
    r1 = m * z / 2; r_tip, r_root, rs = r1 + tip * m, r1 - root * m, r1 - shoulder * m; w = thickness * m / 2; q, n = head_radius * m, nose * m
    h = math.asin(w / rs); xs = rs * math.cos(h); yn = r_tip - n                    # shoulder at (xs, w) on a tooth that points along x; middle of the nose at (yn, 0)
    dx, dy = yn - xs, -w; L = math.hypot(dx, dy); a = (q * q - (q - n) ** 2 + L * L) / (2 * L)
    if q < a: raise CannotMesh(f"winding wheel z={z}: a head radius of {q:.3f} mm does not reach from the shoulder to the nose")
    b = math.sqrt(q * q - a * a); cx, cy = min(((xs + a * dx / L - g * b * dy / L, w + a * dy / L + g * b * dx / L) for g in (1, -1)), key=lambda c: c[1])      # middle of the head arc, on the far side of the tooth
    tx, ty = (cx + (yn - cx) * q / (q - n), cy - cy * q / (q - n)); t0, t1 = math.atan2(w - cy, xs - cx), math.atan2(ty - cy, tx - cx); mx, my = cx + q * math.cos((t0 + t1) / 2), cy + q * math.sin((t0 + t1) / 2)
    gap = 2 * math.pi / z - 2 * h; rc = r_root / (1 - math.sin(gap / 2)); rt = rc * math.cos(gap / 2)
    if rt >= rs: raise CannotMesh(f"winding wheel z={z}: the root is rounder than the flank is long")
    loop = []; at = lambda x, y, c: [x * math.cos(c) - y * math.sin(c), x * math.sin(c) + y * math.cos(c)]
    for i in range(z):
        c = 2 * math.pi * i / z; e = 2 * math.pi * (i + 1) / z
        if i == 0: loop.append(_pol(rt, c - h))
        loop += [at(xs, -w, c), at(mx, -my, c) + at(tx, -ty, c), at(r_tip, 0, c) + at(tx, ty, c), at(mx, my, c) + at(xs, w, c), _pol(rt, c + h), _pol(r_root, c + math.pi / z) + _pol(rt, e - h)]
    x1 = r1                                                      # half its width where the pitch circle crosses the head
    for _ in range(20): y1 = cy + math.sqrt(q * q - (x1 - cx) ** 2); x1 = math.sqrt(r1 * r1 - y1 * y1)
    return {"kind": "winding", "z": z, "m": m, "loop": loop, "pitch_r": r1, "tip_r": r_tip, "root_r": r_root, "head": tip, "half_angle": math.atan2(y1, x1)}


def pinion(z, m, wheel_head, thickness=None, clearance=0.40, head=None, bore_r=0.0):
    """Pinion leaf: radial flank (the hypocycloid of a circle half its size), rounded head, round root.
    wheel_head: height of the driving tooth above its pitch circle, in modules; the root must clear it."""
    r2 = m * z / 2
    tk = (1.05 if z <= 10 else 1.25) if thickness is None else thickness
    hp = tk * m / 2 / r2
    hd = (0.525 if z <= 10 else 0.625) if head is None else head  # BS 978-2, circular top
    gap = 2 * math.pi / z - 2 * hp
    r_root = r2 - (wheel_head + clearance) * m
    rc = r_root / (1 - math.sin(gap / 2)) if r_root > 0 else -1
    rt = rc * math.cos(gap / 2)
    if r_root <= max(bore_r, 0.02):
        raise CannotMesh(f"pinion z={z}, m={m:.4f}: root radius {r_root:.3f} mm leaves no core. Fewer teeth on the wheel, or more leaves")
    flat = rt >= r2                                              # leaves far apart: a straight floor with round corners would be needed
    if flat:
        rt = r_root * 1.02
    loop = []
    a45 = math.pi / 4
    for i in range(z):
        c = 2 * math.pi * i / z
        if i == 0:
            loop.append(_pol(rt, c - hp))
        # head: half ellipse of half width tk/2 and height hd standing on the pitch circle, as two arcs
        w = r2 * math.sin(hp); x0 = r2 * math.cos(hp)
        def el(t, s):
            x, y = x0 + (r2 + hd * m - x0) * math.sin(t), s * w * math.cos(t)
            return [x * math.cos(c) - y * math.sin(c), x * math.sin(c) + y * math.cos(c)]
        loop.append(el(0, -1))
        loop.append(el(a45 * 0.62, -1) + el(a45 * 1.24, -1))
        loop.append(el(2 * a45, -1) + el(a45 * 1.24, 1))
        loop.append(el(a45 * 0.62, 1) + el(0, 1))
        loop.append(_pol(rt, c + hp))
        n = 2 * math.pi * (i + 1) / z
        loop.append(_pol(r_root, c + math.pi / z) + _pol(rt, n - hp))
    return {"kind": "pinion", "z": z, "m": m, "loop": loop, "pitch_r": r2, "tip_r": r2 + hd * m, "root_r": r_root, "half_angle": hp, "head": hd}


def saw(z, r_tip, r_root, lean=0.12):
    """Breguet teeth: one face straight along the axis, the other a ramp. As an unrolled outline: (angle, height 0..1)."""
    out = []
    for i in range(z):
        a = 2 * math.pi * i / z; p = 2 * math.pi / z
        out += [(a, 0.0), (a + lean * p * 0.1, 1.0), (a + p * 0.12, 1.0), (a + p * 0.98, 0.0)]
    return out


def turn(loop, a, at=(0.0, 0.0), mirror=False, scale=1.0):
    c, s = math.cos(a), math.sin(a); sy = -1.0 if mirror else 1.0
    def f(x, y):
        x, y = x * scale, y * scale * sy
        return [c * x - s * y + at[0], s * x + c * y + at[1]]
    return [f(*q) if len(q) == 2 else f(*q[:2]) + f(*q[2:]) for q in loop]


def polyline(loop, n=5):
    """Dense points for plots, clearance checks and the physicist."""
    out = [list(loop[0][-2:])]
    for q in loop[1:]:
        if len(q) == 2:
            out.append(list(q)); continue
        (ax, ay), (mx, my), (bx, by) = out[-1], q[:2], q[2:]
        D = 2 * (ax * (my - by) + mx * (by - ay) + bx * (ay - my))
        if abs(D) < 1e-14:
            out.append([bx, by]); continue
        ux = ((ax * ax + ay * ay) * (my - by) + (mx * mx + my * my) * (by - ay) + (bx * bx + by * by) * (ay - my)) / D
        uy = ((ax * ax + ay * ay) * (bx - mx) + (mx * mx + my * my) * (ax - bx) + (bx * bx + by * by) * (mx - ax)) / D
        r = math.hypot(ax - ux, ay - uy); a0 = math.atan2(ay - uy, ax - ux); am = math.atan2(my - uy, mx - ux); a1 = math.atan2(by - uy, bx - ux)
        d1 = (am - a0 + math.pi) % (2 * math.pi) - math.pi; d2 = (a1 - am + math.pi) % (2 * math.pi) - math.pi
        for k in range(1, n + 1):
            a = a0 + (d1 + d2) * k / n; out.append([ux + r * math.cos(a), uy + r * math.sin(a)])
        out[-1] = [bx, by]
    return np.array(out)


def pair(z_wheel, z_pinion, distance, **kw):
    """The mesh that fits a measured centre distance: the module follows from the teeth, never the other way round."""
    m = 2 * distance / (z_wheel + z_pinion)
    w = wheel(z_wheel, m, z_pinion, **{k: v for k, v in kw.items() if k in ("tip_land", "dedendum", "addendum")})
    p = pinion(z_pinion, m, w["tip_r"] / m - z_wheel / 2, **{k: v for k, v in kw.items() if k in ("clearance", "bore_r", "head")})
    return m, w, p


def mesh_phase(z1, half1, z2, half2, line_angle, turns1, phase1):
    """Angle to give gear 2 so that its leaf rests on the flank that drives it. line_angle: from gear 1 to gear 2.
    turns1: +1 if gear 1 turns anticlockwise. Contact is put on the line of centres."""
    # nearest tooth of 1 whose driving flank sits at the line of centres; report how far gear 1 must be from there
    p1 = 2 * math.pi / z1; p2 = 2 * math.pi / z2
    flank = phase1 + turns1 * half1                              # driving flank of tooth 0
    k = round((line_angle - flank) / p1); off1 = flank + k * p1 - line_angle   # + means anticlockwise of the line, as seen on gear 1
    # gear 2 turns by -off1*z1/z2; its driven flank would sit at line_angle + pi when off1 = 0
    leaf_centre = line_angle + math.pi - turns1 * half2          # gear 2 turns the other way: leaf centre lies ahead of the flank
    return (leaf_centre - off1 * z1 / z2) % p2


def rest_phase(g1, g2, distance, line_angle, turns1, steps=12):
    """Phase of gear 2, with gear 1 at phase 0, so that gear 1 drives it and the two never cut, wherever they stand. For teeth that are not conjugate, as those of the
    winding wheels: the pair is walked over one tooth, and the place where they come closest decides. line_angle: from gear 1 to gear 2; turns1: +1 anticlockwise."""
    z1, z2 = g1["z"], g2["z"]; p1, p2 = 2 * math.pi / z1, 2 * math.pi / z2
    def dense(g):
        P = np.array(polyline(g["loop"], 12)); s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; u = np.arange(0, s[-1], 0.004); return np.interp(u, s, P[:, 0]), np.interp(u, s, P[:, 1])
    def width(g, z):                                              # half a tooth as an angle, at every radius
        x, y = dense(g); r = np.hypot(x, y); a = np.abs((np.arctan2(y, x) + math.pi / z) % (2 * math.pi / z) - math.pi / z); R = np.linspace(g["root_r"] + 1e-4, g["tip_r"], 500); k = np.digitize(r, R); w = np.array([a[k == i].max() if (k == i).any() else np.nan for i in range(len(R))]); f = np.isfinite(w); return R, np.interp(R, R[f], w[f])
    R2, W2 = width(g2, z2); R1, W1 = width(g1, z1); c = np.array([math.cos(line_angle), math.sin(line_angle)]) * distance
    def near(g, at_, p):                                          # only the teeth that can reach the other gear
        x, y = dense(g); k = np.abs((np.arctan2(y, x) - at_ + math.pi) % (2 * math.pi) - math.pi) < 5 * p; return x[k], y[k]
    (x1, y1), (x2, y2) = near(g1, line_angle, p1), near(g2, line_angle + math.pi, p2)
    def room(t, f):                                               # least angle, seen from gear 2, between the outlines: gear 1 at t, gear 2 at f
        def one(x, y, a, ctr, R, W, z, b):
            X, Y = x * math.cos(a) - y * math.sin(a) - ctr[0], x * math.sin(a) + y * math.cos(a) - ctr[1]; r = np.hypot(X, Y); k = r < R[-1]
            if not k.any(): return 1.0
            v = np.abs((np.arctan2(Y[k], X[k]) - b + math.pi / z) % (2 * math.pi / z) - math.pi / z); return float((v - np.interp(r[k], R, W)).min())
        return min(one(x1, y1, t, c, R2, W2, z2, f), one(x2, y2, f, -c, R1, W1, z1, t) * z1 / z2)
    lag = []
    for i in range(steps):
        t = p1 * i / steps; F = np.linspace(0, p2, 24, endpoint=False) - t * z1 / z2; free = max(F, key=lambda f: room(t, f)); lo, hi = 0.0, p2 / 2      # gear 2 turns against gear 1; from the middle of its play go back until it touches
        if room(t, free) <= 0: raise CannotMesh("no room between the teeth of the two winding wheels")
        for _ in range(24): mid = (lo + hi) / 2; lo, hi = (mid, hi) if room(t, free + turns1 * mid) > 0 else (lo, mid)
        lag.append(free + turns1 * lo + t * z1 / z2)
    ref = lag[0]; lag = [ref + (v - ref + p2 / 2) % p2 - p2 / 2 for v in lag]; return (min(lag) if turns1 > 0 else max(lag)) % p2


if __name__ == "__main__":
    from . import layout
    layout.report_gears()
