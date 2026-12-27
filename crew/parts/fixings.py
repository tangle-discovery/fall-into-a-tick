#!/usr/bin/env python3
"""Screws and steady pins: fifteen screws and eight pins, each under its measured id. python crew/parts/fixings.py
Blue: the six bridge screws and the two of the pallet bridge. All others are bright, black polished steel, as on the photographed 6497 with blued screws (faults-of-the-dense-model.md, row 11).

A screw is turned (lathe), threaded (one groove cut along a helix, running out of the metal at its end), slotted with a saw (fine lines left on the floor),
its slot edges broken all along the cut, face, bevel and side, and then blued if it is a bridge screw, so the slot is blue too: heat colours every bare surface, and a grey slot
would mean a slot sawn after blueing. LOOK.md 13 wants the floor never the same as the head: the lines of the saw do that, the colour is one.
The rounded end is blue as well (LOOK.md 14: blue dots at the bottom of the holes on the dial side). Shank and thread are left grey by choice, so that a cut reads well.

Threads keep one phase, so that they lie in the threads their neighbours cut. The crest stands at angle a at the height  point + 0.44 pitch  and climbs with the angle
(falls, on the left handed one). That is kit.thread(r, pitch, z of the point, ...) turned by a. a is START below; slots stand where chance put them."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from crew.kit import *

BL, PL, TH, BP = "steel_blued", "steel_plain", "steel_thread", "bevel_polished"
NH, NT = 128, 64                                                                     # sides of a head, steps in a turn of thread
RIDGE, DEEP = .063, .56                                                              # of the pitch: half the flat of the crest, depth of the groove. 60 degree flanks
BLUED = (BL, BL, BL); BRIGHT = ("steel_black_polished", "steel_black_polished", BP)    # face, slot and dome; side; bevel and slot edges
START = dict(screw_jumper=.3, screw_crown_wheel=0., screw_ratchet_wheel=0., screw_click=0., screw_setting_lever=0.)      # as plate.py and barrel.py cut them; every other screw .4
rng = np.random.default_rng(6497)


# ---------------------------------------------------------------- tools
def groove(r, p, c0, z0, z1, out=.8, left=False, stop=None):
    """The cut of the threading tool in a screw of radius r. c0: height of the crest at angle 0. Full depth from below z0 up to z1, then it leaves the metal within out turns. stop: nothing is cut above, for a thread that ends in a turned neck."""
    root = r - DEEP * p; t3 = math.tan(PI / 6); hr = .5 * p - RIDGE * p - DEEP * p * t3; top = r + .05 * p; hw = lambda q: hr + (q - root) * t3
    P = [(top, -hw(top)), (root + .035 * p, -hw(root + .035 * p)), (root + .008 * p, -.55 * hr), (root, 0), (root + .008 * p, .55 * hr), (root + .035 * p, hw(root + .035 * p)), (top, hw(top))]
    m0 = c0 + p / 2; i0 = math.floor((z0 - p - m0) / p * NT); i1 = math.ceil((z1 + out * p - m0) / p * NT); i = np.arange(i0, i1 + 1); a = i * 2 * PI / NT; zc = m0 + i * p / NT; f = np.clip((zc - z1) / (out * p), 0, 1); f = (DEEP + .06) * p * f * f * (3 - 2 * f); m = len(i); q = len(P)
    V = np.concatenate([np.c_[(s + f) * np.cos(a), (s + f) * np.sin(a), zc + h] for s, h in P]); T = []
    for j in range(q): w = (j + 1) % q; k = np.arange(m - 1); T += [np.c_[j * m + k, j * m + k + 1, w * m + k + 1], np.c_[j * m + k, w * m + k + 1, w * m + k]]
    T = np.concatenate(T + [[[0, j * m, (j + 1) * m] for j in range(1, q - 1)], [[m - 1, (j + 1) * m + m - 1, j * m + m - 1] for j in range(1, q - 1)]])
    X = V[T]; s = solid(V, T if np.einsum("ij,ij->i", X[:, 0], np.cross(X[:, 1], X[:, 2])).sum() > 0 else T[:, ::-1], TH); s = s.mirror((0, 1, 0)) if left else s; return s if stop is None else s.trim_by_plane((0, 0, -1), -stop)


def saw(head, w, zf, c=.01, fin=BLUED):
    """The slot, w wide, floor at zf, through a head given by its outline [(r, z), ...] from the foot to the face. Its edge is broken c wide on the face, down the bevel and down the side."""
    h = w / 2; e = .6 * c; top = head[-1][1]; R = max(r for r, z in head); y0 = h + c; lo = zf - .12
    rr = [(np.interp(lo, [z for r, z in head], [r for r, z in head]), lo)] + [(r, z) for r, z in head if z > lo + 1e-6]; X = [(math.sqrt(max(r, y0) ** 2 - y0 ** 2), z) for r, z in rr if r > y0 + 1e-4]
    H = Polygon(X + [(-x, z) for x, z in X[::-1]]); m = .439 * c                       # two facets at 38 and 52 degrees: read as one rounded, polished edge
    cheek = loft(H, [(h, c), (h + m, m), (h + c, 0), (h + c + e, -e * m / (c - m))], [fin[2]] * 3, fin[0], fin[0])
    n = max(8, int(w / .0095)); y = np.linspace(-h, h, n + 1); d = rng.uniform(0, .0022, n + 1) + .0010 * (np.arange(n + 1) % 2); d[0] = d[-1] = .012; d[1] = d[-2] = .001      # floor as the saw leaves it, corners a little round
    f = Polygon([(-h - c - e, zf)] + list(zip(y, zf + d)) + [(h + c + e, zf), (h + c + e, top + .1), (-h - c - e, top + .1)])
    box = prism(f, -R - .1, R + .1, mat=fin[0]).transform(np.array([[0, 0, 1., 0], [1, 0, 0, 0], [0, 1, 0, 0]])); k = cheek.rotate((90, 0, 0)); return minus(box, k, k.rotate((0, 0, 180)))


def lean(s, z0, z1, k, a):
    """The polished face stands k radians out of square, as from the lap: heads do not all flash at once. Nothing under z0 moves."""
    v, t, M = faces(s); w = np.clip((v[:, 2] - z0) / (z1 - z0), 0, 1); v = v.copy(); v[:, 2] += w * k * (v[:, 0] * math.cos(a) + v[:, 1] * math.sin(a)); return solid(v, t, list(M))


def rim(R, H, b, foot=.03):
    """Outline of a head from its foot to the edge of its face: broken foot, side, bevel b wide in two facets 4 degrees either way of 45."""
    u = .035 * b; return [(R - foot, 0.), (R, foot), (R, H - b), (R - b / 2 + u, H - b / 2 + u), (R - b, H)]


def end(r, L, blunt=0.):
    """Point of the screw: a low polished dome, then a cone. blunt: height of the cone, for a short screw that needs its thread to the end."""
    t = r - blunt / 1.06 if blunt else .64 * r; h = .02 * r if blunt else .06 * r; return [(t * s, -L + h * s * s) for s in np.linspace(0, 1, 7)] + [(r, -L + h + 1.06 * (r - t))]


def make(R, H, r, L, p, w, d, c0, slot_a, bevel=.05, plain=0., left=False, tilt=.006, fin=BLUED, bite=None, blunt=0., deep=0.):
    """Screw standing on its seat at z = 0, head up. Under the head the shank is turned down to the root of the thread, about .6 of a pitch long: there the thread runs out and the hole may be tapped up to its mouth.
    With plain, a smooth shank of that length instead, with a small relief under the head, and the thread runs out in the shank. With deep, the thread runs right up into a hollow of that depth under the head.
    bite: (radius, height, height where it is back to the head, how far the flat stands from the axis, its angle), a wider rim low on the head, with a flat."""
    fa, si, be = fin; o = rim(R, H, bevel); mo = [si, si, be, be]                      # one finish per edge of the outline
    if bite: o = [(bite[0] - .02, 0.), (bite[0], .02), (bite[0], bite[1]), (R, bite[2])] + o[2:]; mo = [si] * 4 + [be, be]
    u = deep or .03; rn = r * .88 if plain else r - DEEP * p - .012; ns = -u + .01 if deep else .10 if plain else .62 * p; ru = min(r + .08 + u, R - .12); zr = -ns - (r - rn) * (1 if plain else math.tan(PI / 6))
    head = lathe([(0, u), (ru - u, u), (ru, 0)] + o + [(0, H)], n=NH, mats=[PL] * 3 + mo + [fa, PL])
    P = end(r, L, blunt) + ([(r, -plain)] if plain else []) + [(r, zr), (rn, -ns), (rn, u + .03), (0, u + .03)]; shank = lathe(P, n=NT, mats=[fa] * 6 + [TH] * 2 + [PL] * (len(P) - 8))
    s = minus(join(head, shank), groove(r, p, c0, -L, -plain - .8 * p, left=left) if plain else groove(r, p, c0, -L, .1, left=left, stop=u - .01))
    if bite: s = minus(s, at(bar(bite[3], bite[0] + 1, -2, 2, -.01, H + 1, si), a=bite[4]))
    s = minus(s, at(saw(o, w, H - d, fin=fin), a=slot_a)); return lean(s, H - d + .02, H - bevel - .01, tilt, rng.uniform(0, 2 * PI))


# ---------------------------------------------------------------- chance angles of the slots, one seed, no two alike and none square to the watch
ORDER = [f"screw_barrel_bridge_{i}" for i in (1, 2, 3)] + ["screw_train_bridge_1", "screw_train_bridge_2", "screw_balance_cock", "screw_pallet_bridge_1", "screw_pallet_bridge_2", "screw_crown_wheel", "screw_ratchet_wheel", "screw_click", "screw_setting_lever", "screw_jumper", "screw_dial_1", "screw_dial_2"]
def chance():
    A = {}; g = np.random.default_rng(1950); off = lambda a, b: abs((a - b + PI / 2) % PI - PI / 2)
    for i in ORDER:
        while True:
            a = g.uniform(0, PI)
            if min(off(a, 0), off(a, PI / 2)) > .09 and all(off(a, b) > (.45 if math.dist(REF[i]["origin"][:2], REF[j]["origin"][:2]) < 9 else .11) for j, b in A.items()): break
        A[i] = a
    return A
SLOT = chance()


def crest(id, z_point, p, z_seat, left=False): """Height of the crest at angle 0 above the seat."""; s = START.get(id, .4); return z_point + .44 * p - (-1 if left else 1) * p * s / (2 * PI) - z_seat


C = Crew("fixings"); STEEL = "carbon steel, hardened"; CUT = "turned, thread cut, slotted, edges broken, hardened, face lapped to a black polish"; HEAT = ", blued by heat at about 300 C"
ISO = "the pitch of ISO 1501 from memory, table not opened"; SIZE = {.55: f"S 1.10 x 0.25, {ISO}", .50: f"S 1.00 x 0.25, {ISO}"}
def put(id, s, z, what, located, held, size, extra="", moves="fixed", blow=(0, 0, 14), fin=BLUED, more=""):
    x, y = REF[id]["origin"][:2]
    blue = fin is BLUED; C.add(id, s, what=what, material=STEEL + (", blued" if blue else ", polished"), process=CUT + (HEAT if blue else "") + extra, located=located, held=held, moves=moves, places=[(x, y, z, 0)], blow=blow,
          basis=f"measured: head, shank and place, as in cad/parts.py. assumed: thread {size}; bevel, slot, end, thread profile, chance angle of the slot, face a third of a degree out of square{more}" + (". ours: shank and thread left grey, on a real one they are blued too" if blue else ". bright, as on the photographed 6497 with blued bridge screws"))


def flat_head(id, H, p, d, slot, z=None, tip=None, **kw):
    """A screw with a flat head, sizes read from the measured one. H: height of its head. tip: height of its point, if not the measured one; the thread keeps its phase."""
    v = faces(ref(id))[0]; x, y = REF[id]["origin"][:2]; q = np.hypot(v[:, 0] - x, v[:, 1] - y); lo, hi = REF[id]["lo"][2], REF[id]["hi"][2]; z0 = hi - H if z is None else z
    R = round(q.max(), 3); r = round(q[v[:, 2] < hi - H - .01].max(), 3); left = "left" in REF[id]["held"]; return make(R, hi - z0, r, z0 - (lo if tip is None else tip), p, slot, d, crest(id, lo, p, z0, left), SLOT[id], left=left, **kw), z0


def dial_foot(x, y):
    """Middle of the hole in the plate for the dial foot beside a dial screw."""
    g = section("main_plate", -1.5, 0); H = [Polygon(i) for q in (getattr(g, "geoms", None) or [g]) for i in q.interiors]; H = [(h.centroid.x, h.centroid.y) for h in H if math.sqrt(h.area / PI) > .4]; return min(H, key=lambda c: abs(math.dist(c, (x, y)) - 1.2) if math.dist(c, (x, y)) < 1.6 else 9)


def build():
    # six bridge screws, alike but for the angle of the slot: each keeps its own id, and its thread the phase of its hole
    for i in ORDER[:6]:
        b = "balance cock" if "cock" in i else i[6:-2].replace("_", " "); s, z = flat_head(i, .97, .25, .43, .24, plain=.62)
        put(i, s, z, f"pulls the {b} down on the plate", f"clearance hole of the {b}", "thread in the plate", SIZE[.55])
    for i in ORDER[6:8]: s, z = flat_head(i, .38, .25, .17, .20, bevel=.045); put(i, s, z, "pulls the pallet bridge down on the plate", "clearance hole of the pallet bridge", "thread in the plate", SIZE[.55], blow=(0, 0, 9))
    s, z = flat_head("screw_crown_wheel", .35, .25, .16, .30, fin=BRIGHT, tip=REF["screw_crown_wheel"]["lo"][2] - .020, blunt=.045, deep=.07); put("screw_crown_wheel", s, z, "holds the core on which the crown wheel turns", "tapped boss of the barrel bridge", "left hand thread in the barrel bridge: the wheel turns the way that would loosen a right hand one", SIZE[.55] + ", left hand", ". One slot, as in cad/parts.py", fin=BRIGHT, more="; point .02 longer and blunter than measured, so that three turns bite: the sliding pinion passes under it when the crown is out")
    s, z = flat_head("screw_ratchet_wheel", .39, .25, .175, .30, fin=BRIGHT); put("screw_ratchet_wheel", s, z, "keeps the ratchet wheel on the square of the barrel arbor", "tapped end of the barrel arbor", "thread in the barrel arbor", SIZE[.50], moves=REF["screw_ratchet_wheel"]["group"], fin=BRIGHT)
    s, z = flat_head("screw_click", .32, .15, .145, .26, fin=BRIGHT); put("screw_click", s, z, "holds the click down on its boss and lets it turn", "tapped boss of the barrel bridge", "thread in the barrel bridge", "0.65 x 0.15: diameter as drawn, no standard size we know", fin=BRIGHT)
    for i in ORDER[13:]:                                                             # a wider edge low on the head bites .067 into the side of the dial foot; half a turn back its flat lets the foot go
        x, y = REF[i]["origin"][:2]; fx, fy = dial_foot(x, y); BITE = (.68, .12, .18, .59, math.atan2(y - fy, x - fx))
        s, z = flat_head(i, .44, .15, .20, .16, z=-.70, bevel=.04, fin=BRIGHT, bite=BITE)
        put(i, s, z, "holds the dial: the edge of its head bites into the side of a dial foot; turned back half a turn, its flat lets the foot go", "tapped hole beside the hole of the dial foot", "thread in the plate", "0.556 x 0.15: diameter as drawn, pitch of the S 0.60 it is called", ", flat milled on the side of the head", fin=BRIGHT, more="; edge of the head .08 wider than measured, and its flat")
    setting_lever_screw(); jumper_screw(); pins()


def setting_lever_screw():
    """Thread in the setting lever, bearing in the plate, a flange that rests on the plate and stays captive under the bridge, a slotted post up through the bridge."""
    id = "screw_setting_lever"; v = faces(ref(id))[0]; x, y = REF[id]["origin"][:2]; q = np.hypot(v[:, 0] - x, v[:, 1] - y); lo, hi = REF[id]["lo"][2], REF[id]["hi"][2]; at_ = lambda a, b: round(q[(v[:, 2] > a) & (v[:, 2] < b)].max(), 3)
    rt, rn, rb, rf, rp = at_(lo - .01, lo + .01), .386, at_(-1.319, -.0018), at_(.0018, .3785), at_(.5, 9); zf0, zf1 = .002, .380; zn, zb = -1.535, -1.320; p = .25; b = .04; u = .035 * b
    P = [(rt * .84 * s, lo + .02 * s * s) for s in np.linspace(0, 1, 7)] + [(rt, lo + .11), (rt, zn), (rn, zn + .06), (rn, zb), (rb - .02, zb), (rb, zb + .02), (rb, zf0 - .055), (rb - .03, zf0 - .025), (rb - .03, zf0 + .02), (rb + .02, zf0 + .02), (rb + .04, zf0), (rf - .02, zf0), (rf, zf0 + .02), (rf, zf1 - .03), (rf - .03, zf1), (rp + .02, zf1), (rp, zf1 + .02)]
    fa, si, be = BRIGHT; M = [fa] * 6 + [TH, TH] + [PL] * 11 + [si, be, si, be, si]; o = [(rp, zf1 + .02), (rp, hi - b), (rp - b / 2 + u, hi - b / 2 + u), (rp - b, hi)]; s = lathe(P + o[1:] + [(0, hi)], n=NH, mats=M + [be, be, fa, PL])
    s = minus(s, groove(rt, p, crest(id, lo, p, 0), lo, zn - .6 * p, out=.75)); s = minus(s, at(saw(o, .20, hi - .30, fin=BRIGHT), a=SLOT[id])); s = lean(s, hi - .28, hi - b - .01, .006, 1.)
    put(id, s, 0., "axis of the setting lever; turned back two turns through the hole in the barrel bridge it lets the stem out", "bearing in the plate, flange on the plate", "thread in the setting lever; the flange stays captive under the barrel bridge", SIZE[.50], fin=BRIGHT)


def jumper_screw():
    """Head down on the dial side, sunk with its cone in the setting lever jumper."""
    id = "screw_jumper"; lo, hi = REF[id]["lo"][2], REF[id]["hi"][2]; x, y = REF[id]["origin"][:2]; pt = Point(x, y); sink = lambda z: section("setting_lever_jumper", z, 1e-5).boundary.distance(pt)
    za, zb = -2.16, -2.07; ra, rb = sink(za), sink(zb); g = (ra - rb) / (zb - za); R, r, p = .80, .50, .25; u = .003                      # the cone follows the measured sink of the jumper .003 off, so the head really bears
    z = lambda rr: za + (ra - u - rr) / g; zs = z(r); H = zs - lo; L = hi - zs; b = .045; k = .035 * b; o = [(r, 0.), (R, zs - z(R)), (R, H - b), (R - b / 2 + k, H - b / 2 + k), (R - b, H)]
    e = end(r, L); rn = r - DEEP * p - .012; head = lathe([(0, -.0)] + o + [(0, H)], n=NH, mats=[PL, PL, BRIGHT[1], BP, BP, BRIGHT[0], PL]); shank = lathe(e + [(r, -.20), (rn, -.12), (rn, .05), (0, .05)], n=NT, mats=[BRIGHT[0]] * 6 + [TH] * 2 + [PL] * 4)
    c0 = zs - (hi + .44 * p - p * START[id] / (2 * PI)); s = minus(join(head, shank), groove(r, p, c0, -L, .1, stop=-.001)); s = minus(s, at(saw(o, .20, H - .13, fin=BRIGHT), a=SLOT[id])); s = lean(s, H - .06, H - b + .001, .004, 2.)
    put(id, s.rotate((180, 0, 0)), zs, "holds the setting lever jumper on the dial side of the plate", "cone of its head in the sink of the jumper", "thread in the plate", SIZE[.50], blow=(0, 0, -14), fin=BRIGHT)


def pins():
    """Steady pins: pressed end with a turned bevel, free end rounded and polished with a fine edge where the dome meets the ground body."""
    def pin(r, z0, z1, up, n=96):                                                    # up: the rounded end is the upper one
        L = z1 - z0; h = .15; e = .012; dome = [((r - e) * math.sin(t), h * (1 - math.cos(t))) for t in np.linspace(0, 1.30, 10)]; f = (r - e) / dome[-1][0]; dome = [(q * f, z) for q, z in dome]
        P = dome + [(r, dome[-1][1] + e), (r, L - .045), (r - .02, L - .015), (r - .05, L), (0, L)]; s = lathe(P, n=n, mats=["steel_black_polished"] * (len(dome) - 1) + [BP, PL, BP, BP, PL, PL])
        return s.rotate((180, 0, 0)).translate((0, 0, z1)) if up else s.translate((0, 0, z0))
    for id, q in REF.items():
        if not id.startswith("pin_"): continue
        x, y = q["origin"][:2]; r = round((q["hi"][0] - q["lo"][0]) / 2, 3); pb = "pallet" in id; b = id[4:-2].replace("_", " ")
        C.add(id, pin(r, q["lo"][2], q["hi"][2], pb), what=f"sets the {b} in its one right place on the plate, so that the jewels stand in line", material="carbon steel, hardened", process="turned, ground to size, free end rounded and polished",
              located="bore of the plate" if pb else f"blind bore of the {b}; its free end slides into the plate", held="pressed in the plate" if pb else f"pressed in the {b}", places=[(x, y, 0, 0)], blow=(0, 0, 3 if pb else 14), basis="measured: place and length, from ETA's drawing. assumed: shape of the ends")


if __name__ == "__main__": build(); C.save()
