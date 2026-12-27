"""Small things every sheet uses: names of views, zoom circles, cutting planes, turned parts seen from outside."""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from sheet import DIM, H, HEAD, MID, SMALL, Sheet, THICK, THIN, View, W, width
import measure as M

deg = math.degrees; rad = math.radians
pol = lambda r, a: (r * math.cos(rad(a)), r * math.sin(rad(a)))
GEN = "±{up('general'):.2f} mm, ±{up('general_angle'):.0f}° where nothing is said (assumed)"


def label(s, x, y, t, sub=""):
    """Name of a view, its scale under it."""
    s.text(x, y, t, HEAD, "middle")
    if sub: s.text(x, y + 4.6, sub, 3.0, "middle")


def otherwise(d, L):
    """What the factory sheet of 1981 prints and we do not have: (its row, our size, words). Empty when all agree."""
    bad = [(k, x, w_) for k, x, w_ in L if not d.agrees(k, float(d.fill("{%s}" % x)))]
    return ["The 1981 sheet (UT 6.1) prints " + "; ".join("%s {old('%s'):.%df}, ours is {%s:.3f}" % (w_, k, len(d.printed[k].split(".")[1]), x) for k, x, w_ in bad) + "."] if bad else []


def zoom(s, v, c, r, letter, at):
    """Circle round a detail on the parent view."""
    s.circle(v.p(c), r * v.k, MID, watch=False); s.text(*at, letter, 3.8, "middle", free=True)


def cutmark(s, a, b, letter, u):
    """Ends of a cutting plane with arrows in direction u (paper)."""
    for p, q in ((a, b), (b, a)):
        d = math.dist(p, q); e = ((q[0] - p[0]) / d * 5, (q[1] - p[1]) / d * 5); s.line(p, (p[0] + e[0], p[1] + e[1]), THICK, watch=False)
        t = (p[0] + u[0] * 5, p[1] + u[1] * 5); s.line(p, t, MID, watch=False); s.arrow(t, math.atan2(u[1], u[0])); s.text(p[0] + u[0] * 2.5 - e[0] * .55, p[1] + u[1] * 2.5 - e[1] * .55 + 1.2, letter, 3.6, "middle")


def point(s, tip, frm):
    s.line(frm, tip, MID, layer="dim"); s.arrow(tip, math.atan2(tip[1] - frm[1], tip[0] - frm[0]))


def frame_box(s, x0, y0, x1, y1):
    """Thin frame round a detail. Returns the shape to clip with."""
    s.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], THIN, watch=False); return box(x0, y0, x1, y1)


def lying(ps):
    """Profile (r, z) laid down: z to the right, r up."""
    return [Polygon([(z, r) for r, z in q.exterior.coords]) for q in ps]


def turned_view(s, v, ps, clip=None):
    """A turned part from outside, axis across the sheet: outline and every shoulder line."""
    u = unary_union(lying(ps)); u = u if u.geom_type == "Polygon" else max(u.geoms, key=lambda g: g.area); c = list(u.exterior.coords); v.poly(c[:-1], THICK, clip=clip)
    for z, r in c:
        if r > 1e-6: v.poly([(z, r), (z, -r)], MID, close=False, clip=clip)


def whole(ps):
    """The right half of a cut and its mirror: a turned part whose two sides differ, such as a pinion with an odd number of leaves."""
    u = M.right(ps); return [unary_union([u, Polygon([(-r, z) for r, z in u.exterior.coords])]).buffer(1e-7)]


def cloop(loop, n):
    """Outline out of true arcs as close points."""
    from watch.gears import polyline
    return [tuple(q) for q in polyline(loop, n)][:-1]


def turned(pts, a, at=(0, 0)):
    c, s_ = math.cos(a), math.sin(a); return [(c * x - s_ * y + at[0], s_ * x + c * y + at[1]) for x, y in pts]


def beside(s, x, y, r, t, size=2.3):
    """A small number beside a hole, in the first free place round it."""
    w = width(s.d.fill(t), size); here = box(x - 16, y - 12, x + 16, y + 12); L = [q for q in (LineString([a, b]) for a, b, _, l in s.solid_lines if a is not None and l != "ghost") if q.intersects(here)]; T = [q[0] for q in s.texts if abs(q[0].centroid.x - x) < 25 and abs(q[0].centroid.y - y) < 10]
    for k in (.7, 1.6, 2.6, 3.8, 5.2):
        for a in (0, 180, 90, 270, 45, 135, 315, 225, 20, 160, 200, 340):
            cx, cy = x + math.cos(rad(a)) * (r + k + w / 2), y - math.sin(rad(a)) * (r + k + size * .37); b = box(cx - w / 2 - .15, cy - size * .4, cx + w / 2 + .15, cy + size * .4)
            if not any(b.intersects(l) for l in L) and not any(b.intersects(q) for q in T): s.text(cx, cy + size * .36, t, size, "middle"); return
    s.text(x + r + .7, y + size * .36, t, size, free=True)


def rings(v, fs, w=THICK, clip=None):
    """Outlines of the flat faces of a milled part. A line shared by two faces is drawn once."""
    seen = set()
    for f in fs:
        for q in f["rings"]:
            run = [q[0]]
            for a, b in zip(q[:-1], q[1:]):
                k = tuple(sorted(((round(a[0], 2), round(a[1], 2)), (round(b[0], 2), round(b[1], 2)))))
                if k in seen or math.dist(a, b) < 1e-6:
                    if len(run) > 1: v.smooth(run, w, close=False, clip=clip, corner=25)
                    run = [b]; continue
                seen.add(k); run.append(b)
            if len(run) > 1: v.smooth(run, w, close=False, clip=clip, corner=25)
