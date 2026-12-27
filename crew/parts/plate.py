"""Main plate of the open 6497: the measured plate with a polished bevel at every mouth, real threads, turned rings, banking walls,
engraving, the four posts pressed in it and the two screws that hold it in a case.   python crew/parts/plate.py"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import functools; from crew import kit as K
from crew.kit import *
from crew.parts.fixings import groove, saw, BL, PL, TH          # the case screws are cut with the same tools as the other screws

R0 = R = ref("main_plate"); SOL = [R0, None]; DISC = circle(20, n=360); Z = -PAR["stack"]["plate_thickness"]; ST = PAR["stack"]
def many(g): return [g] if g.geom_type in ("Polygon", "LineString") else [q for q in getattr(g, "geoms", []) if q.geom_type in ("Polygon", "LineString")]
@functools.lru_cache(None)
def metal(z, q=0):
    """Flat cut through the plate at height z. q=1: with the room of the keyless milled."""
    return unary_union([Polygon(q[0], q[1:]) for q in (sorted(c.to_polygons(), key=lambda l: -Polygon(l).area) for c in SOL[q].slice(z).simplify(4e-4).decompose())])
@functools.lru_cache(None)
def air(z, q=0): return DISC.difference(metal(z, q))
@functools.lru_cache(None)
def step(z, up=False):
    """The flat floor at height z, seen from below, or from above with up."""
    return metal(z - .02).difference(metal(z + .02)) if up else metal(z + .02).difference(metal(z - .02))
def floor_at(x, y):
    """Height of the floor over this place, seen from the dial."""
    P = Point(x, y); return min(z for z in levels()[1] if metal(z + .003).contains(P) and not metal(z - .003).contains(P))
def pick(g, x, y): return min(many(g), key=lambda q: q.distance(Point(x, y)))
def flip(s): return s.mirror((0, 0, 1))
@functools.lru_cache(None)
def long_way(c, d, slow): return slow(np.frombuffer(c).reshape(-1, 2), d)
def quick(c, d, slow=K._inset):
    """The kit's inset for all corners at once. Loops in which an edge would vanish go the long way round."""
    e = np.roll(c, -1, 0) - c; e /= np.linalg.norm(e, axis=1)[:, None]; n = np.c_[-e[:, 1], e[:, 0]]; p, m = np.roll(e, 1, 0), np.roll(n, 1, 0); q = c + d * (m + n) / (1 + (m * n).sum(1))[:, None]
    return q if abs(d) > 1e-9 and ((np.roll(q, -1, 0) - q) * e).sum(1).min() > 0 and (m * n).sum(1).min() > -.9 else long_way(c.tobytes(), d, slow)
K._inset = quick
def loft(poly, levels, mats, bot="nickel_plain", top="nickel_plain"):
    """The kit's loft, all points at once where no edge vanishes."""
    C = K._loops(poly); L = [[quick(c, d) if d else c for c in C] for z, d in levels]
    if any(np.linalg.norm(np.roll(c, -1, 0) - c, axis=1).min() < 1e-6 for l in L for c in l): return K.loft(poly, levels, mats, bot, top)
    n = sum(map(len, C)); V = np.concatenate([np.c_[np.concatenate(l), np.full(n, z)] for l, (z, d) in zip(L, levels)]); i = np.arange(n); o = np.cumsum([0] + [len(c) for c in C]); j = i + 1; j[o[1:] - 1] = o[:-1]; T = []; M = []
    for k, m in enumerate(mats): a, b = k * n, (k + 1) * n; T += [np.c_[i + a, j + a, j + b], np.c_[i + a, j + b, i + b]]; M += [m] * (2 * n)
    for l, a, w, m in ((L[0], 0, -1, bot), (L[-1], n * (len(levels) - 1), 1, top)): t = np.array(m3.triangulate(l, allow_convex=False))[:, ::w] + a; T.append(t); M += [m] * len(t)
    try: return solid(V, np.concatenate(T), M)
    except ValueError: return K.loft(poly, levels, mats, bot, top)


def levels():
    """Heights of all flat floors, read from the measured solid: those that look up and those that look down."""
    v, t, _ = faces(R); X = v[t]; n = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]); A = np.linalg.norm(n, axis=1) / 2; nz = n[:, 2] / np.maximum(2 * A, 1e-30); up, dn = {}, {}
    for z, a, s in zip(X[:, :, 2].mean(1), A, nz):
        if abs(s) > .9999: d = up if s > 0 else dn; k = round(float(z), 3) + 0.; d[k] = d.get(k, 0) + a
    return sorted(k for k in up if up[k] > .25), sorted(k for k in dn if dn[k] > .25)


def mouth_tools(z, w, up, floors, q=0, where=None):
    """45 degree cutters for every edge of the floor at height z where a deeper hole or sink begins: w wide, less where the next floor is nearer than that.
    Drawn w below the mouth and .0015 clear of a 45 degree bevel, so an edge that is bevelled already is left alone. Kept inside the open space above the floor, so a wall that goes on upward is not touched."""
    s = 1 if up else -1; above = air(z + s * .003, q) if (z < -.001 if up else z > Z + .001) else None; out = []; near = {f: (metal(f - s * .003, q), metal(f + s * .003, q)) for f in floors if .003 < s * (z - f) < w + .004}
    floor = metal(z - s * .004, q).difference(metal(z + s * .003, q)).buffer(-.002).buffer(.003)
    for c in many(air(z - s * .004, q)):
        if c.area < 1e-4 or not c.intersects(floor) or where is not None and not c.intersects(where): continue
        d = min([w] + [s * (z - f) - .004 for f, (lo, hi) in near.items() if lo.difference(hi).buffer(-.004).intersection(c).area > .01]); c = c.buffer(.01)
        if d < .008: continue
        for g in many(air(z - s * d, q)):
            if g.area < 1e-4 or not c.contains(g.representative_point()): continue
            t = loft(g, [(-d - .002, .0035), (.004, -d - .0025)], ["bevel_polished"]); out.append((t if up else flip(t)).translate((0, 0, z)))
    if not out: return None
    out = join(out)
    return out if above is None else out ^ join([loft(g, [(z - w - .1, 0), (z + w + .1, 0)], ["nickel_plain"]) for g in many(grow(above, -.0009)) if g.area > 1e-4])


def base():
    """One finish per face, from the way it looks and where it is."""
    ups, dns = levels(); xs = air(ST["stem_axis"]); s = paint(R, "nickel_plain")
    s = paint(s, "nickel_perlage", lambda c, n: abs(n[:, 2]) > .999); s = paint(s, "nickel_grained", lambda c, n: (n[:, 2] > .999) & (c[:, 2] > -.001))
    small = [z for z in dns if step(z).area < 9]          # rings the wheels run on, seats of jewels and posts: turned, not spotted
    s = paint(s, "nickel_plain", lambda c, n: (n[:, 2] < -.999) & np.any([abs(c[:, 2] - z) < 1e-3 for z in small or [9.]], 0))
    rim = [z for z in ups if R0.slice(z - .004).bounds()[2] - .1 > R0.slice(z + .004).bounds()[2]]          # the two steps of the rim, where the case sits
    s = paint(s, "nickel_plain", lambda c, n: (n[:, 2] > .999) & np.any([abs(c[:, 2] - z) < 1e-3 for z in rim], 0))
    stem = lambda c: (c[:, 0] > 8) & (abs(c[:, 1]) < .75) & (np.hypot(c[:, 1], c[:, 2] - ST["stem_axis"]) < .76)
    return paint(s, "bevel_polished", lambda c, n: (abs(n[:, 2]) > .05) & (abs(n[:, 2]) < .999) & ~stem(c)), ups, dns


# ---------------------------------------------------------------- threads: screw id -> (radius, pitch, z of the point, turn of the thread)
def tapped():
    """Every hole of the plate that a screw bites in: name, x, y, radius, pitch, height of the point, turn of the thread. The groove follows the thread of the screw: same start, same turn (crew/parts/fixings.py)."""
    out = []
    for i, p in REF.items():
        if not i.startswith("screw_") or i in ("screw_crown_wheel", "screw_ratchet_wheel", "screw_click", "screw_setting_lever"): continue
        r = {"screw_jumper": .50, "screw_dial_1": .278, "screw_dial_2": .278}.get(i, .55); out.append((i, *p["origin"][:2], r, PITCH[r], *((p["hi"][2], .3) if i == "screw_jumper" else (p["lo"][2], .4))))
    return out + [(f"case_screw_{k}", x, y, .55, PITCH[.55], CASE_Z - CASE_L, a) for k, (x, y, a) in enumerate(CASE)]
def tap(r, p, zp, a, z0, z1, n=40, gap=.006):
    """The groove of a tap for a screw of radius r whose point stands at zp: 60 degree flanks, gap wide of the screw all round."""
    d = .56 * p; t3 = math.tan(PI / 6); c = gap / math.cos(PI / 6); hw = lambda q: .063 * p + (r - q) * t3 + c; ro, ri = r + gap * 1.5, r - d + .012; P = [(ri, -hw(ri)), (ro, -hw(ro)), (ro, hw(ro)), (ri, hw(ri))]
    i = np.arange(math.floor((z0 - p - zp) / p * n), math.ceil((z1 + p - zp) / p * n) + 1); m = len(i); u = i * 2 * PI / n + a; zc = zp + .44 * p + i * p / n; V = np.concatenate([np.c_[s * np.cos(u), s * np.sin(u), zc + h] for s, h in P]); T = []; k = np.arange(m - 1)
    for j in range(4): w = (j + 1) % 4; T += [np.c_[j * m + k, j * m + k + 1, w * m + k + 1], np.c_[j * m + k, w * m + k + 1, w * m + k]]
    T = np.concatenate(T + [[[0, j * m, (j + 1) * m] for j in (1, 2)], [[m - 1, (j + 1) * m + m - 1, j * m + m - 1] for j in (1, 2)]]); X = V[T]
    return solid(V, T if np.einsum("ij,ij->i", X[:, 0], np.cross(X[:, 1], X[:, 2])).sum() > 0 else T[:, ::-1], "nickel_plain")
PITCH = {.55: .25, .50: .25, .278: .15}
def open_case_holes():
    """The tapped holes near the rim that no bridge covers: a screwdriver reaches them from the back, so the case screws go there."""
    br = unary_union([Polygon(g.exterior) for n in ("barrel_bridge", "train_bridge", "balance_cock") for g in many(section(n, .05))]); used = [p["origin"][:2] for i, p in REF.items() if i.startswith(("screw_", "pin_"))]; out = []
    for g in many(metal(-1.0)):
        for i in g.interiors:
            q = Polygon(i); c = q.centroid; r = math.sqrt(q.area / PI)
            if .40 < r < .45 and math.hypot(c.x, c.y) > 17 and br.distance(c) > 1. and min(math.dist(u, (c.x, c.y)) for u in used) > .5: out.append((c.x, c.y))
    return out
# The screw for the case, ETA sheet IH 6497-1, page 6, no. 180992000: S 1.1, head 2.5 across, .5 high with its dome, its underside 2.75 above the flange, so that it laps the edge of the movement by .4 and presses on the ledge of the case by itself.
# Read off the same drawing at 99 pixels a millimetre: shank 2.70 and a point of .30, plain for .76, slot .30 by .30, side of the head .35, a cone of .10 under the head; the hole opens towards the dial from .55 to .68 over 1.13.
CASE_Z = Z + ST["flange_height"] + 2.75; CASE_L = 3.0; CASE = [(x, y, a) for (x, y), a in zip(open_case_holes(), (.9, 2.3))]          # turn of the slot


def case_screw():
    """Stands on the underside of its head at z = 0."""
    R, r, p = 1.25, .55, PITCH[.55]; h, side, n = .5, .35, 12; q = (R * R - (h - side) ** 2) / (2 * (h - side)) + (h - side); t1 = math.asin((R - .03) / q); dome = [(q * math.sin(t), h - q + q * math.cos(t)) for t in np.linspace(t1, 0, n)]          # q: radius of the dome
    head = [(R - .03, 0), (R, .03), (R, side - .02), (R - .008, side - .006)] + dome[:-1] + [(.02, h)]; end = [(0, -CASE_L)] + [(r * .9 * k, -CASE_L + .27 * k * k ** .15) for k in (.12, .5, 1.)] + [(r, -CASE_L + .31)]
    P = end + [(r, -.10), (r + .10, 0)] + head + [(0, h)]; s = lathe(P, n=144, mats=[BL] * (len(end) - 1) + [PL] * 2 + [PL] + [BL] * (len(P) - len(end) - 2))
    s = minus(s, groove(r, p, .44 * p - CASE_L, -CASE_L, -.76 - .8 * p)); return minus(s, saw(head, .30, h - .30))


def bankings():
    """The two walls that stop the lever. On this calibre they are milled in the plate. The measured plate has the pocket without them; the lines come from the escapement (build/geometry.json)."""
    f = LAY["escapement_frame"]; B = GEO["escapement"]["bankings"]; deep = DISC.difference(section(R0, -1.40, 2e-5)); zt = REF["pallet_fork"]["hi"][2] + .04; zf = ST["pallet_bridge_seat"]; T = []
    f0 = section("pallet_fork", (REF["pallet_fork"]["lo"][2] + REF["pallet_fork"]["hi"][2]) / 2, 1e-6); fork = turn2(move2(f0, -PAL[0], -PAL[1]), -f["angle_rad"])
    for k, sg in (("left", -1), ("right", 1)):
        a, b = (np.array(q) for q in B[k]["wall"]); u = (b - a) / np.linalg.norm(b - a); nn = np.array([-u[1], u[0]]) * (1 if sg * u[1] > 0 else -1)          # nn looks from the wall to the lever
        q = turn2(fork, -sg * math.radians(GEO["escapement"]["angles_deg"]["bank"])).intersection(Polygon([a - .2 * nn, b - .2 * nn, b + .2 * nn, a + .2 * nn])); d = min((np.array(q.exterior.coords) - a) @ nn) - .002; a, b = a + d * nn, b + d * nn       # .002 mm of air beside the lever at rest
        pl = lambda far: move2(turn2(Polygon([a, b, (sg * far, b[1]), (sg * far, a[1])]), f["angle_rad"]), *PAL)
        T += [prism(q, -1.45, z, mat="nickel_plain") for far, z in ((1.7, zt), (3.6, zf)) for q in many(pl(far).difference(deep)) if q.area > .02]
    return join(R0, *T)


def stem_mouths():
    """The stem runs in the brass itself: a wide bearing at the rim and a small one for its pilot. Both get a bevel where the stem goes in."""
    ax = ST["stem_axis"]; m = air(ax - .001); half = lambda x: pick(m.intersection(LineString([(x, -3), (x, 3)])), x, 0).length / 2; x1 = PAR["size"]["casing_diameter"] / 2
    xs = max(pick(m.intersection(LineString([(5, y), (20, y)])), 13, y).bounds[0] for y in (-.5, .5)); big, pil = half(x1 - .4), half(xs - .4)
    return [along_x(cone(big - .002, big + .118, x1 - .13, x1 - .01), 0, 0, ax), along_x(cone(pil - .002, pil + .06, xs - .06, xs + .002), 0, 0, ax)]


def rings(x, y, z, radii, up=True, d=.004, w=.05):
    """Fine turned lines a cutter leaves in a floor."""
    t = [lathe([(r - w / 2, 0), (r, -d), (r + w / 2, 0), (r, .01)], "nickel_plain") for r in radii]; t = join(t); return at(t if up else flip(t), x, y, z)


# ---------------------------------------------------------------- room for the keyless when the crown is pulled
SWING = dict(setting_lever=.3477, yoke=.1079, setting_lever_jumper=.4515)          # how far they go: radians, radians, mm at the tip of the arm. From crew/keyless_moves.py, which needs the finished plate, so the numbers are copied
CLEAR = .10
def swept():
    """Outline of all places the lever, the yoke and the arm of the jumper pass on their way, with CLEAR of air all round."""
    mid = lambda n: Polygon(section(n, (REF[n]["lo"][2] + REF[n]["hi"][2]) / 2, 5e-4).exterior); out = {}
    for n, by in (("setting_lever", "screw_setting_lever"), ("yoke", "yoke_post")): f = mid(n); out[n] = [affinity.rotate(f, t, origin=tuple(REF[by]["origin"][:2]), use_radians=True) for t in np.linspace(0, SWING[n], 40)]
    k = LAY["scale"]; root = np.array([11.9, -3.5]) * k; v = np.array([15.41, 4.83]) * k - root; L = np.hypot(*v); u = v / L; nn = np.array([-u[1], u[0]]); P = np.array(mid("setting_lever_jumper").exterior.coords)[:, :2]; q = (P - root) @ u; e = np.clip(q, 0, L) / L          # the arm bends as cad/parts.py bends it
    w = np.where((q > 0) & (P[:, 0] > 11.574 * k), e * e * (3 - e) / 2 + 1.5 * np.maximum(0, q / L - 1), 0); out["setting_lever_jumper"] = [Polygon(P + np.outer(w * d, nn)).buffer(0) for d in np.linspace(0, SWING["setting_lever_jumper"], 24)]
    return {n: Polygon(unary_union(g).buffer(CLEAR + .3, quad_segs=24).buffer(-.3, quad_segs=24).exterior).simplify(.001) for n, g in out.items()}
def rooms():
    """[(what is milled away, height of its floor)]: each room goes up to the floor of the sink it widens. Corners as a cutter of radius .2 leaves them; ribs under .44 thick that would stand between two sinks go with the chips, but not the rim."""
    W = swept(); dns = levels()[1]; out = []; low, flat = (max((z for z in dns if z > REF[ns[-1]]["hi"][2]), key=lambda z: step(z).intersection(W[ns[-1]]).area if z < REF[ns[-1]]["hi"][2] + .3 else 0) for ns in (("setting_lever", "yoke"), ("setting_lever_jumper",)))
    for ns, f in ((("setting_lever", "yoke"), low), (("setting_lever_jumper",), flat)):
        old = air(f - .02); W_ = unary_union([W[n] for n in ns]); A = old.union(W_.buffer(.02)); A = old.union(A.buffer(-.2, quad_segs=16).buffer(.2, quad_segs=16)); new = unary_union([g for g in many(A.difference(old).intersection(W_.buffer(.03))) if g.area > .01]); ribs = []
        for z in [f - .02] + [z - .02 for z in dns if Z < z < f - .05]: B = air(z).union(new); ribs += many(B.buffer(.22, quad_segs=16).buffer(-.22, quad_segs=16).difference(B))
        new = unary_union([new] + [g for g in ribs if g.area > .01 and g.distance(new) < .02 and max(np.hypot(*np.array(g.exterior.coords).T)) < PAR["size"]["casing_diameter"] / 2 - .6] + [Polygon(g.exterior) for g in many(DISC.difference(old)) if g.area < 1.2 and g.intersection(new).area > .1])          # an island the lever cuts in two has no work left to do
        out.append((unary_union([g for g in many(new.buffer(.004)) if g.area > .02]), f))
    return out
def rim_wall(s):
    """The measured sink of the setting lever breaks out through the rim by a slit. The lever does not need it: the wall is made whole, as far as the lever leaves room."""
    c = PAR["size"]["casing_diameter"] / 2; W = swept()["setting_lever"].buffer(.02); x, y = REF["screw_setting_lever"]["origin"][:2]; top = max((z for z in levels()[1] if z > REF["yoke"]["hi"][2]), key=lambda z: step(z).intersection(W).area if z < -1. else 0); T = []
    for z, r, h in ((-1.5, c, top), (-1.9, c + .2, max(z for z in levels()[0] if z < -1.7 and air(z + .01).area - air(z - .01).area > 20))):          # the band, and below it the flange
        P = circle(r, n=1200).intersection(DISC.difference(section(s, z, 4e-4))); B = rect(x + .4, y - 1.4, r + 1, y + 1.9); N = P.difference(P.difference(W).intersection(rect(x + .55, y - 1.2, r + 1, y + 1.6))); N = N.buffer(-.3, quad_segs=16).buffer(.6, quad_segs=16).buffer(-.3, quad_segs=16).union(W)
        T += [loft(q.buffer(.004).intersection(circle(r, n=1200)).difference(W), [(Z, 0), (h + (.01 if h == top else -.002), 0)], ["nickel_plain"]) for q in many(P.difference(N).intersection(B)) if q.area > .02]
    return join(s, *T)


R = bankings(); SOL[0] = R = rim_wall(R); ROOMS = rooms(); milled = lambda: [loft(g, [(Z - 1, 0), (f, 0)], ["nickel_plain"], top="nickel_perlage") for q, f in ROOMS for g in many(q)]; SOL[1] = minus(R, *milled()); metal.cache_clear(); air.cache_clear(); step.cache_clear()


def plate():
    s, ups, dns = base(); T = []
    for z in ups: T.append(mouth_tools(z, .08 if z > -.5 else .06 if z > -.77 or -1.2 < z < -.9 else .04, True, ups))
    for z in dns: T.append(mouth_tools(z, .08 if z < -2.2 else .05, False, dns))
    s = minus(s, *[t for t in T if t is not None], *stem_mouths()); s = minus(s, *milled()); near = unary_union([q for q, f in ROOMS])
    s = minus(s, *[t for t in (mouth_tools(z, .03, False, dns, 1, near) for z in dns if z <= min(f for q, f in ROOMS)) if t is not None])
    cuts = []; hole = lambda z, P: metal(z).distance(P) > .02
    for i, x, y, r, p, zp, a in tapped():
        P = Point(x, y); zt = max([z for z in ups if hole(z - .02, P) and step(z, True).distance(P) < r + .1] or [0.]); lo = Z if hole(Z + .05, P) else max(z for z in ups if hole(z + .02, P) and not hole(z - .02, P))
        t = tap(r, p, zp, a, Z - .1, .1); m = r + .045; T = [cone(m - .22, m + .004, zt - .22, zt + .004)]             # the countersink is wider than the thread, so the thread ends in it and not in the land
        if lo > Z: t = t.trim_by_plane((0, 0, 1), lo + .02); T.append(cone(.01, math.sqrt(pick(air(lo + .02), x, y).area / PI) - .001, lo - .12, lo + .001, "nickel_plain"))          # blind: the drill leaves its point
        b = pick(air(zt - .35), x, y)
        if b.centroid.distance(P) > .005: T.append(cyl(math.sqrt(b.area / PI), lo - .1, zt - .01, "nickel_plain"))          # the measured hole stands beside the axis of its screw (jumper screw, .0145): bored again on the axis
        if i.startswith("case"): T.append(cone(.68, .55, Z - .002, Z + 1.13, "nickel_plain"))
        cuts += [at(q, x, y) for q in [t] + T]
    # splinters that three sinks leave between them: a cutter would have taken them along
    for g in many(metal(-.004)):
        if g.area < .06: f = max(f for f in ups if f < -.02 and any(q.area > .3 and q.contains(g.centroid) for q in many(metal(f - .02)))); cuts.append(loft(grow(g, .12), [(f, 0), (.1, 0)], ["nickel_plain"], bot="nickel_perlage"))
    # turned lines, and the cup that keeps oil at the lower bearing of the barrel arbor
    bx, by = AT["barrel"]; f = ST["barrel_floor"]; rb = math.sqrt(pick(air(f - .1), bx, by).area / PI); MOTION = [max(z for z in dns if step(z).distance(Point(x, y)) < .01) for x, y in ((AT["minute_wheel"][0], AT["minute_wheel"][1] - 1.1), (-2.6, 0.))]
    s = minus(s, *cuts, rings(bx, by, f, [1.32, 1.45, 3.7, 6.35, 6.5, 7.85]), rings(*BAL, ST["pallet_bridge_seat"], [4.6, 5.85]), rings(*AT["minute_wheel"], MOTION[0], [1.1, 2.2, 4.15], False), rings(0, 0, MOTION[1], [2.6, 4.4], False))
    s = minus(s, at(flip(lathe([(0, -.10)] + [(rb + .30 * math.sin(t), -.10 * math.cos(t)) for t in np.linspace(0, PI / 2, 9)] + [(rb + .33, .03), (0, .03)], "bevel_polished")), bx, by, Z))
    return s


def engraving():
    """[(shape, height, faces up)]: the name on the strip of land that stays open to the eye between balance cock and barrel bridge. ETA puts its number on open floor too, by the edge of the plate (CT 6497-1, page 16)."""
    k = LAY["scale"]; x, h = 6.4 * k, .48; br = unary_union([Polygon(g.exterior) for n in ("barrel_bridge", "balance_cock") for g in many(section(n, .05))]); free = metal(-.004, 1).difference(br.buffer(.12)).buffer(-.12)
    y = pick(LineString([(x, -8.5 * k), (x, -13 * k)]).difference(br), x, -10.9 * k).centroid.y; ends = [pick(free.intersection(LineString([(0, q), (12, q)])), x, q).bounds for q in np.linspace(y - h / 2, y + h / 2, 9)]; x0, x1 = max(e[0] for e in ends), min(e[2] for e in ends)
    g = letters("OPEN 6497", h); w = g.bounds[2] - g.bounds[0]; f = min(1., (x1 - x0) / w); return [(move2(affinity.scale(g, f, f, origin=(0, 0)), (x0 + x1) / 2, y), 0., True)]
def cut_text(g, z, up): t = join([loft(q, [(-.04, 0), (-.012, 0), (.002, -.014)], ["nickel_plain", "bevel_polished"], bot="nickel_plain") for q in many(g)]); return (t if up else flip(t)).translate((0, 0, z))
def ink(g, z, up): t = join([loft(q, [(-.04, 0), (-.013, 0)], ["engraving_ink"], "engraving_ink", "engraving_ink") for q in many(g)]); return (t if up else flip(t)).translate((0, 0, z))


def post(r, z_in, z_out, neck=None, tip=.05, dish=.28, polish="steel_black_polished"):
    """Turned pin pressed in a blind bore from the dial side: led in by a small bevel, relieved at the floor, its free end dished."""
    q = r * dish / .28 * .55; pts = [(0, z_in), (r - .05, z_in), (r, z_in - .05)]; m = ["steel_plain", "bevel_polished", "steel_plain"]
    if neck: pts += [(r, neck + .02), (r - .02, neck), (r - .02, neck - .05), (r, neck - .07)]; m += ["steel_plain"] * 3 + [polish]
    pts += [(r, z_out + tip), (r - tip, z_out), (q, z_out), (q * .55, z_out + .045), (0, z_out + .06)]; m += ["bevel_polished", "steel_plain", "bevel_polished", "bevel_polished", "steel_plain"]
    return pts, m


def build():
    c = Crew("plate"); s = plate(); E = engraving(); s = max(minus(s, *[cut_text(*e) for e in E]).simplify(2e-4).decompose(), key=lambda q: q.volume()); r0 = REF["main_plate"]
    c.add("main_plate", s, "carries every bridge, wheel and spring; the bankings that stop the lever and the seats of the jewels are cut in it", "brass, nickel plated", "stamped blank, sinks and pockets milled, bores jig bored, tapped, edges bevelled, plated", "the datum of the movement", "two case screws", basis="measured outline and depths; banking walls computed from the escapement; bevels and turned lines assumed")
    c.add("plate_ink", ink(*E[0]), "names the calibre, on the open land beside the balance cock", "black lacquer", "wiped into the cut letters and baked", "in letters cut .04 deep", "sticks to the brass", basis="ours: ETA cuts its own number on the plate, this is not a text of the maker")
    # posts, about their own axis
    def put(n, pts, m, what, basis="measured diameter and length; end faces assumed"):
        o = REF[n]; c.add(n, lathe(pts, mats=m), what, "hardened steel", "turned, hardened, polished", "blind bore of the plate", f"pressed in, {PAR['fits']['rivet_press'] * 1000:.0f} um", places=[(o["origin"][0], o["origin"][1], 0)], basis=basis, blow=(0, 0, -4))
    for n, tip, w in (("minute_wheel_post", .10, "the minute wheel turns on it"), ("yoke_post", .03, "the yoke swings on it"), ("setting_wheel_post_1", .04, "setting wheel 1 turns on it; its end stands in the jumper plate and places it"), ("setting_wheel_post_2", .04, "setting wheel 2 turns on it")):
        q = REF[n]; r = (q["hi"][0] - q["lo"][0]) / 2; put(n, *post(r, q["hi"][2], q["lo"][2], neck=floor_at(q["origin"][0] + .8 * r, q["origin"][1] - .8 * r), tip=tip), w)
    c.add("case_screw", case_screw(), "its head laps the edge of the movement by .4 and holds it down on the ledge of the case", "carbon steel, hardened, blued", "turned, threaded, slotted, hardened, blued", "tapped hole of the plate", f"thread S 1.10 x {PITCH[.55]}", places=[(x, y, CASE_Z, a) for x, y, a in CASE], basis="published: thread, head, height and place, ETA IH 6497-1 page 6; slot, dome and point read off that drawing; pitch from ISO 1501", blow=(0, 0, 14))
    c.save(allow=[(n, "main_plate") for n in ("minute_wheel_post", "yoke_post", "setting_wheel_post_1", "setting_wheel_post_2")]); return c


if __name__ == "__main__": build()
