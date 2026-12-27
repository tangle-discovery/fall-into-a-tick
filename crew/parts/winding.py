#!/usr/bin/env python3
"""Winding work on top of the barrel bridge: ratchet wheel, crown wheel and its core, click, click spring, two films of oil. python crew/parts/winding.py
Heights and radii are read from the measured parts. The click spring stands where page 1 of ETA CT 6497-1 (2016) draws it: one end bent down into the bridge, the other bent up into the notch of the click."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from crew.kit import *
from watch.gears import polyline, winding_wheel
from scipy.interpolate import CubicSpline
from scipy.optimize import fsolve

ST, SP, BP, SUN, SPR = "steel_plain", "steel_black_polished", "bevel_polished", "steel_sunray", "spring_steel"
lo = lambda id: REF[id]["lo"][2]; hi = lambda id: REF[id]["hi"][2]; BA, CW, CL = AT["barrel"], AT["crown_wheel"], AT["click"]
BEV = .045; BRK = .015; STEP = .04                                                     # polished bevel on the teeth; broken edge below; height of the turned step inside the teeth
N = 720; n = 288


def radii(id, z, c, near):
    """Radius of the measured round about c, at height z, that lies nearest to `near`."""
    p = section(id, z, 0); r = [np.hypot(*(np.array(q.coords) - c).T).max() for g in ([p] if p.geom_type == "Polygon" else p.geoms) for q in [g.exterior, *g.interiors]]; return round(min(r, key=lambda v: abs(v - near)), 3)


def fine(name, step=5.):
    """The tooth outline of watch/gears.py with its true arcs, in steps of 5 degrees: round enough for a lens."""
    g = GEARS[name]; w = PAR["winding_teeth"]; i = ("crown_wheel", "ratchet_wheel").index(name); L = winding_wheel(g["z"], g["m"], *(w[k][i] for k in ("tip", "root", "shoulder", "thickness", "head_radius")), w["nose"])["loop"]; out = [L[0]]
    for q in L[1:]:
        if len(q) == 2: out.append(q); continue
        a, m, b = np.array(out[-1]), np.array(q[:2]), np.array(q[2:]); u, v = m - a, b - m; t = 2 * abs(math.atan2(u[0] * v[1] - u[1] * v[0], u @ v)); out += np.asarray(polyline([list(a), q], max(2, math.ceil(math.degrees(t) / step))))[1:].tolist()
    return Polygon(out).buffer(0)


def toothed(name, c):
    """True teeth about (0, 0), turned as the measured wheel stands: the beak of the click against a tooth, both wheels still in mesh."""
    z = GEARS[name]["z"]; g = fine(name)
    def lean(p): q = np.array(p.segmentize(.01).exterior.coords); m = (q[1:] + q[:-1]) / 2; d = np.diff(q, axis=0); return np.sum((m[:, 0] * d[:, 1] - m[:, 1] * d[:, 0]) * np.exp(1j * z * np.arctan2(m[:, 1], m[:, 0])))      # the z-fold swing of the outline
    return turn2(g, float(np.angle(lean(move2(outline(name, (lo(name) + hi(name)) / 2), -c[0], -c[1])) / lean(g))) / z)


def wheel(name, c):
    """Teeth with a polished bevel on a flat polished ring, a turned step, and the grained face inside it."""
    g = toothed(name, c); z0, z1 = lo(name), hi(name); zr = z1 - STEP; rp = GEARS[name]["root_r"] - .30
    s = prism(g, z0, zr, top=BEV, bottom=BRK, mat=SP, side=ST, bot=ST, rounded=3)
    face = lathe([(0, zr - .1), (rp - .05, zr - .1), (rp, zr - .05), (rp, zr + .005), (rp - .035, z1), (0, z1)], mats=[ST, ST, BP, BP, SUN, ST], n=N); return s + face


# ---------------------------------------------------------------- ratchet wheel
def ratchet():
    z0, z1 = lo("ratchet_wheel"), hi("ratchet_wheel"); s = wheel("ratchet_wheel", BA); r = radii("ratchet_wheel", z1 - .05, BA, 1.66); zf = z0 + .34
    q = section("ratchet_wheel", (z0 + zf) / 2, 0).interiors[0]; sq = soften(move2(Polygon(q), -BA[0], -BA[1]), 0, .05)
    sink = lathe([(0, zf), (r - .02, zf), (r, zf + .02), (r, z1 - .05), (r + .05, z1), (r + .05, z1 + 1), (0, z1 + 1)], mats=[SP, SP, SP, BP, BP, BP, BP], n=n)
    hole = loft(sq, [(z0 - .1, -.03), (z0, -.03), (z0 + .03, 0), (zf - .035, 0), (zf, -.035), (zf + .1, -.035)], [BP, BP, ST, BP, BP], BP, BP); return minus(s, sink, hole)


# ---------------------------------------------------------------- crown wheel, its core and the oil between them
def crown():
    z0, z1 = lo("crown_wheel"), hi("crown_wheel"); t = GEARS["crown_wheel"]["tip_r"]; s = wheel("crown_wheel", CW); r = radii("crown_wheel", z1 - .05, CW, 1.65); rb = radii("crown_wheel", z0 + .4, CW, 1.21); zf = z0 + .77
    core_ = cyl(t - .22, z0 - 1, z1 + 1, ST); rise = lambda v: np.c_[v[:, :2], v[:, 2] + (v[:, 2] < z0 + .1) * np.clip(np.hypot(v[:, 0], v[:, 1]) - t + .22, 0, 1) * .25 / .27]
    s = (s ^ core_) + (s - core_).warp_batch(rise)                                     # under the teeth the wheel tapers: here the winding pinion runs in. The broken edge goes with it
    cut = lathe([(0, z0 - 1), (rb + .03, z0 - 1), (rb + .03, z0), (rb, z0 + .03), (rb, zf - .03), (rb + .03, zf), (r - .02, zf), (r, zf + .02), (r, z1 - .05), (r + .05, z1), (r + .05, z1 + 1), (0, z1 + 1)], mats=[BP, BP, BP, SP, BP, SP, SP, SP, BP, BP, BP, BP], n=n); return s - cut


def core():
    z0, z1 = lo("crown_wheel_core"), hi("crown_wheel_core"); r0, r1 = radii("crown_wheel_core", (z0 + z1) / 2, CW, .95), radii("crown_wheel_core", (z0 + z1) / 2, CW, 1.19); m = (z0 + z1) / 2; w, d, c = .08, .05, .025
    return lathe([(r0 + c, z0), (r1 - c, z0), (r1, z0 + c), (r1, m - w), (r1 - d, m - w + d * .6), (r1 - d, m + w - d * .6), (r1, m + w), (r1, z1 - c), (r1 - c, z1), (r0 + c, z1), (r0, z1 - c), (r0, z0 + c)], mats=[ST, BP, SP, "steel_circular", "steel_circular", "steel_circular", SP, BP, SP, BP, ST, BP], n=n)


def film(r0, r1, z0, z1, dip=.03, groove=None):
    """Film of oil that fills a gap between two rounds, hollow at both ends. groove: (middle, half width, depth) of a groove it also fills on the inner side."""
    k = 6; a = np.linspace(0, 1, k + 1); end = [(r0 + (r1 - r0) * u, dip * 4 * u * (1 - u)) for u in a]; P = [(r, z0 + d) for r, d in end] + [(r, z1 - d) for r, d in end[::-1]]
    if groove: m, w, d = groove; P += [(r0, m + w), (r0 - d, m + w - d * .6), (r0 - d, m - w + d * .6), (r0, m - w)]
    return lathe(P, "oil", n=n)


# ---------------------------------------------------------------- click
def click_shape():
    """Outline and bore from the arcs read on ETA's drawing of part 22, about the click screw."""
    k = LAY["scale"]; m = json.load(open(os.path.join(ROOT, "cad", "measured", "outlines.json"))); L = m["parts"]["click"]["loops"]; c = L[1]["circle"]; q = Polygon(polyline(L[0]["pts"], 40)); o = outline("click")
    q = affinity.scale(move2(q, -c[0], -c[1]), k, k, origin=(0, 0)); ref_ = move2(o, -CL[0], -CL[1])
    return q if q.hausdorff_distance(ref_) < .02 else ref_


def click():
    z0, z1 = lo("click"), hi("click"); r = radii("click", (z0 + z1) / 2, CL, .713); s = prism(click_shape(), z0, z1, top=.05, bottom=BRK, mat=SP, side="steel_grained", bot=ST, rounded=3)
    return s - lathe([(0, z0 - 1), (r + .02, z0 - 1), (r + .02, z0), (r, z0 + .02), (r, z1 - .04), (r + .04, z1), (r + .04, z1 + 1), (0, z1 + 1)], mats=[BP, BP, BP, SP, BP, BP, BP, BP], n=n)


# ---------------------------------------------------------------- click spring
FOOT = (-2.113, 1.317); DEEP = .62                                                    # where the wire turns down into the bridge, from the click screw, and the height its foot reaches
HOOK = [(.250, 2.108), (.130, 2.088), (.035, 2.013), (-.010, 1.897), (-.011, 1.847), (.006, 1.777), (.041, 1.717)]; PEG = (.052, 1.704)      # middle of the wire at the hook, read on page 1 about the click screw
def seat(shape, r):
    """Where the upright end bears on the click: on the side of the notch that faces the push of the wire, which runs along the line from its foot. That push turns the click clockwise seen from above.
    Winding turns the ratchet clockwise and drags the beak anticlockwise past the line of centres; the spring brings it back, and the run-back of the ratchet, anticlockwise, then locks beak and edge in the teeth."""
    q = np.array(shape.buffer(r + .002, quad_segs=32).exterior.segmentize(.004).coords)[:-1]; e = np.roll(q, -1, 0) - np.roll(q, 1, 0); into = np.c_[-e[:, 1], e[:, 0]] / np.linalg.norm(e, axis=1)[:, None]
    if not shape.buffer(r).contains(Point(q[0] + into[0] * r)): into = -into
    d = q - FOOT; d /= np.linalg.norm(d, axis=1)[:, None]; near = np.linalg.norm(q - PEG, axis=1) < .6; m = np.where(near, (into * d).sum(1), -9.); ok = m > m.max() - .004; k = min(np.flatnonzero(ok), key=lambda i: np.linalg.norm(q[i])); return q[k], into[k]


def spring_line(shape):
    """Middle line of the wire, foot to peg. It starts from the shape ETA draws and is bent as a spring bends when its two ends are pushed along the line between them: most where the wire lies farthest from that line. The foot is round and may swivel in its hole."""
    r = (hi("click_spring") - lo("click_spring")) / 2; z = lo("click_spring") + r; top = hi("click") - .10; R = 2.112; b = .14
    ring_ = [(R * math.cos(a), R * math.sin(a)) for a in np.linspace(PI, math.atan2(HOOK[0][1], HOOK[0][0]) + 2 * PI - .10, 150)]; K = np.array(ring_[-3:] + HOOK + [PEG]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(K, axis=0).T))]
    drawn = np.concatenate([[(FOOT[0], y) for y in np.linspace(FOOT[1], .05, 40)], ring_, CubicSpline(s, K)(np.linspace(s[2], s[-1], 60))[1:]]); d = np.diff(drawn, axis=0); L = np.hypot(*d.T); t0 = np.unwrap(np.arctan2(d[:, 1], d[:, 0])); goal, _ = seat(shape, r)
    def bent(v):                                                                      # v: swivel of the foot, bending for each mm of distance and length
        u = drawn[-1] - drawn[0]; u = u / np.linalg.norm(u); m = (drawn[1:] + drawn[:-1]) / 2 - drawn[0]; t = t0 + v[0] + v[1] * np.cumsum((u[0] * m[:, 1] - u[1] * m[:, 0]) * L); return np.r_[[drawn[0]], drawn[0] + np.cumsum(np.c_[np.cos(t), np.sin(t)] * L[:, None], 0)]
    v = fsolve(lambda v: bent(v)[-1] - goal, [0., 0.]); line = bent(v)
    def rise(plan, end, sgn):      # the last `b` of a line in the plane bends into an upright of radius b that stands on its end point
        u = np.r_[0, np.cumsum(np.hypot(*np.diff(plan, axis=0).T))]; at_ = lambda v: [np.interp(v, u, plan[:, k]) for k in (0, 1)]; flat = [(*q, z) for q, v in zip(plan, u) if v < u[-1] - b - .012]
        return flat + [(*at_(u[-1] - b + b * math.sin(f)), z + sgn * b * (1 - math.cos(f))) for f in np.linspace(0, PI / 2, 13)] + [(*plan[-1], h) for h in np.linspace(z + sgn * (b + .03), end, 7)]
    k = 20; return np.array(rise(line[:k + 1][::-1], DEEP, -1)[::-1][:-1] + rise(line[k:], top, 1)), r, v


def spring(shape):
    p, r, t = spring_line(shape); a = np.linspace(0, PI / 2, 11)[1:]                                       # rounded ends
    u0, u1 = (p[0] - p[1]) / np.linalg.norm(p[0] - p[1]), (p[-1] - p[-2]) / np.linalg.norm(p[-1] - p[-2]); cap = .07; w = cap * np.sin(a); q = r - cap + cap * np.cos(a)
    P = np.concatenate([[p[0] + u0 * v for v in w[::-1]], p, [p[-1] + u1 * v for v in w]]); return wire(P, np.r_[q[::-1], np.full(len(p), r), q], SPR, 28)


if __name__ == "__main__":
    c = Crew("winding"); place = lambda q: [(*q, 0, 0)]; eta = "ETA CT 6497-1, 2016"; shape = click_shape()
    c.add("ratchet_wheel", ratchet(), "turns the barrel arbor when the crown is wound and is held by the click", "tool steel, hardened, polished", "stamped, hobbed, hardened, face grained outward from the middle, ring and bevels polished", "square of the barrel arbor", "ratchet screw", "winding", place(BA), f"outline and 56 pointed teeth measured on {eta} p6; step, bevel 0.045 and grain from photographs of a 6497", (0, 0, 9))
    c.add("crown_wheel", crown(), "carries the turn of the winding pinion to the ratchet wheel", "tool steel, hardened, polished", "stamped, hobbed, hardened, face grained outward from the middle, ring and bevels polished", "crown wheel core", "crown wheel screw, left hand thread", "crown_wheel", place(CW), f"outline and 35 pointed teeth measured on {eta} p6; step, bevel 0.045 and grain from photographs of a 6497", (0, 0, 9))
    c.add("crown_wheel_core", core(), "bearing on which the crown wheel turns", "tool steel, hardened, polished", "turned, polished", "boss on the bridge", "under the crown wheel screw", "fixed", place(CW), f"ring drawn on {eta} p6 and p14, part 19; the oil groove is ours", (0, 0, 5))
    c.add("click", click(), "lets the ratchet wheel turn one way only", "tool steel, hardened, polished", "stamped, hardened, black polished, edge bevelled", "boss on the bridge", "click screw", "click", place(CL), f"outline measured on {eta} p6, part 22, placed as on p1; black top and bright bevel from a photograph of a 6498-1", (0, 0, 9))
    c.add("click_spring", spring(shape), "brings the click back clockwise after each tooth, so its beak locks the ratchet wheel against the pull of the mainspring", "spring steel wire", "bent from round wire 0.20", "foot in a hole of the bridge", "its own tension between bridge and click", "click_spring", place(CL), f"shape measured on {eta} p6, part 21; place of the foot on p1; ends bent down and up as on p14, detail A. Assumed: the free wire is more open than ETA draws it, so that it presses at rest", (0, 0, 5))
    z0, z1 = lo("crown_wheel_core"), hi("crown_wheel_core"); r0, r1 = radii("crown_wheel_core", (z0 + z1) / 2, CW, 1.19), radii("crown_wheel", lo("crown_wheel") + .4, CW, 1.21); e = .0015
    c.add("crown_wheel_oil", film(r0 + e, r1 - e, lo("crown_wheel") + .04, z1 - .04, groove=((z0 + z1) / 2, .076, .048)), "oils the crown wheel on its core", "Moebius HP-1300", "put on with an oiler", "gap between core and wheel", "surface tension", "fixed", place(CW), f"published, {eta} p14 and p15", (0, 0, 5))
    zb = lo("click"); c.add("click_post_oil", film(.695 + e, radii("click", zb + .2, CL, .713) - e, zb + .03, hi("click") - .05, dip=.02), "oils the click on its post", "Moebius HP-1300", "put on with an oiler", "gap between post and click", "surface tension", "fixed", place(CL), f"published, {eta} p14 and p15", (0, 0, 5))
    c.save()
