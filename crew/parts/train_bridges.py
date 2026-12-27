"""Train bridge, balance cock and pallet bridge: striped tops, one polished 45 degree bevel that meets in a sharp line at every inner corner, dished jewel and screw sinks, undercuts,
turned rings, words and an index scale cut in and filled with ink. Outlines come from the arcs of the measured sheet, pockets and seats from ref(id), places from the parts that sit in them."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from collections import Counter
from crew.kit import *
from crew.kit import _inset, _loops
from crew.letters import run

SHEET = json.load(open(os.path.join(ROOT, "cad", "measured", "outlines.json"))); K = LAY["scale"]; ST = PAR["stack"]; FIT = PAR["fits"]
H = ST["bridge_thickness"]; BEVEL = .18; EDGE = .05                # EDGE: broken edge under a bridge, polished
STEP = .0008                                                      # how far a facet may leave the true round
FAN = (-23.4, 21.)                                                # the pointer's sink, degrees either side of the pointer; -25 as drawn leaves no flat beside the bevel of the arm
GUARD = .012; HAIR = 2e-5                                         # see level(): keeps the shine of one facet out of the next


# ---------------------------------------------------------------- outlines from the arcs of the sheet
def circle3(p, m, q):
    a, b, c = (np.asarray(v, float) for v in (p, m, q)); A = 2 * np.array([b - a, c - a]); o = np.linalg.solve(A, [b @ b - a @ a, c @ c - a @ a]); return o, float(np.linalg.norm(a - o))


def drawn(part, i=0, about=None, square=0.):
    """Loop i of a part as a fine polygon. square: an inner corner rounded with a cutter radius below this is filed out to a point."""
    s = (np.array(AT[about]) - K * np.array(SHEET["arbors"][about])) if about else np.zeros(2); pts = SHEET["parts"][part]["loops"][i]["pts"]; seg = []; last = np.array(pts[0][-2:]) * K + s
    for q in pts[1:] + [pts[0][-2:]]:
        e = np.array(q[-2:]) * K + s
        if np.linalg.norm(e - last) < 1e-6: continue
        o = r = None
        if len(q) == 4: m = np.array(q[:2]) * K + s; o, r = circle3(last, m, e); w = np.sign((m - last)[0] * (e - m)[1] - (m - last)[1] * (e - m)[0])
        seg.append([last, e, o, r, w if r else 0]); last = e
    if sum(a[0] * b[1] - a[1] * b[0] for a, b, *_ in seg) < 0: seg = [[b, a, o, r, -w] for a, b, o, r, w in seg[::-1]]
    if square:
        cut = [bool(r and r < square and w < 0) for a, b, o, r, w in seg]; n = len(seg); k0 = next(k for k in range(n) if not cut[k]); seg = seg[k0:] + seg[:k0]; cut = cut[k0:] + cut[:k0]; keep = [k for k in range(n) if not cut[k]]
        for a, b in zip(keep, keep[1:] + keep[:1]):
            if (a + 1) % n != b: p = meet(seg[a], seg[b], (seg[a][1] + seg[b][0]) / 2); seg[a][1] = p; seg[b][0] = p
        seg = [seg[k] for k in keep]
    P = []
    for a, b, o, r, w in seg:
        P.append(a)
        if r:
            t0, t1 = (math.atan2(*(v - o)[::-1]) for v in (a, b)); d = (t1 - t0) % (2 * PI) if w > 0 else -((t0 - t1) % (2 * PI)); n = max(1, math.ceil(abs(d) / min(math.radians(6), 2 * math.acos(1 - STEP / max(r, .01)))))
            P += [o + r * np.array([math.cos(t0 + d * j / n), math.sin(t0 + d * j / n)]) for j in range(1, n)]
    return Polygon(P)


def meet(A, B, near):
    """Where two neighbours of a removed corner cross: lines or arcs, both run on past their ends."""
    def path(s):
        a, b, o, r, _ = s
        if r: return [o + r * np.array([math.cos(t), math.sin(t)]) for t in np.linspace(0, 2 * PI, 7200)]
        d = (b - a) / np.linalg.norm(b - a); f = a + d * ((near - a) @ d); return [f - 3 * d, f + 3 * d]
    q = LineString(path(A)).intersection(LineString(path(B))); q = list(q.geoms) if hasattr(q, "geoms") else [q]; return np.array(min(((p.x, p.y) for p in q if p.geom_type == "Point"), key=lambda p: math.dist(p, near)))


def mid2(id): a, b = REF[id]["lo"], REF[id]["hi"]; return (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
def radius_about(id, z, c, lo, hi):
    """Radius of the round pocket a cutter left about a known middle: the distance most corners of the section share."""
    q = section(id, z, 0); d = [math.dist(p, c) for g in getattr(q, "geoms", [q]) for r in [g.exterior, *g.interiors] for p in r.coords]; n = Counter(round(v, 3) for v in d if lo < v < hi); return max(n, key=lambda k: sum(n.get(round(k + e / 1000, 3), 0) for e in (-1, 0, 1)))
def step_z(id, a, b):
    """Height of the level face of a measured part that lies between a and b, where nothing else changes."""
    s = ref(id); f = lambda z: s.slice(z).area(); A = f(a)
    for _ in range(18):
        m = (a + b) / 2; a, b = (m, b) if abs(f(m) - A) < 1e-3 * abs(A) + .02 else (a, m)
    return round((a + b) / 2, 4)
def whole(q): return max(q.geoms, key=lambda g: g.area) if hasattr(q, "geoms") else q      # the cutters leave a loose tooth of 0.03 mm2 between three pockets of the train bridge: milled away
def hull(p, q, r): return unary_union([disc2(r, *p), disc2(r, *q)]).convex_hull
def disc2(r, x=0, y=0): return circle(r, x, y, nr(r))
def nr(r): return max(64, int(math.ceil(PI / math.acos(1 - STEP / r) / 8) * 8))


# ---------------------------------------------------------------- plates with a bevel that looks filed and burnished
def swell(w, a=(49, 45, 41)):
    """The bevel in three narrow facets, 4 degrees apart, read as one slightly round one. [(inset, depth), ...] from the wall to the top."""
    c = [math.cos(math.radians(v)) for v in a]; s = [math.sin(math.radians(v)) for v in a]; S = sum(c); T = sum(s); p = [(0., w)]
    for u, v in zip(c, s): p.append((p[-1][0] + w * u / S, p[-1][1] - w * v / T))
    return p[:-1] + [(w, 0.)]


def level(c, d):
    """Loop c moved d into the metal. Beside every corner, and where a long straight runs into a curve, it gets a point a hair off the line: the shine of one side then stops there, and a mitre stays a line."""
    n = len(c); Q = _inset(c, d); e = np.roll(c, -1, 0) - c; L = np.linalg.norm(e, axis=1); e = e / L[:, None]; m = np.c_[-e[:, 1], e[:, 0]]; out = []
    for i in range(n):
        p = i - 1; j = (i + 1) % n; turn = abs(math.degrees(math.atan2(e[p, 0] * e[i, 1] - e[p, 1] * e[i, 0], e[p] @ e[i]))); g0 = GUARD if turn > 6.5 else L[i]; g1 = GUARD if turn > 6.5 else L[p]
        if L[p] > 5 * g0: out.append(Q[i] - e[p] * min(g0, .3 * max(0, (Q[i] - Q[p]) @ e[p])) + m[p] * HAIR)
        out.append(Q[i])
        if L[i] > 5 * g1: out.append(Q[i] + e[i] * min(g1, .3 * max(0, (Q[j] - Q[i]) @ e[i])) + m[i] * HAIR)
    return np.array(out)


def stack(rings, mats, bot, top):
    """Closed solid through rings of points: rings[level][loop] is n x 3, the same count on every level."""
    V = []; T = []; M = []; idx = {}
    def vid(p):
        k = tuple(round(float(v), 6) for v in p)
        if k not in idx: idx[k] = len(V); V.append(k)
        return idx[k]
    I = [[[vid(p) for p in l] for l in R] for R in rings]
    for k in range(len(I) - 1):
        for a, b in zip(I[k], I[k + 1]):
            n = len(a)
            for i in range(n):
                j = (i + 1) % n
                for t in ((a[i], a[j], b[j]), (a[i], b[j], b[i])):
                    if len(set(t)) == 3: T.append(t); M.append(mats[k])
    for R, up, mt in ((I[0], False, bot), (I[-1], True, top)):
        P = []; J = []
        for q in R:
            w = [i for i in range(len(q)) if q[i] != q[i - 1]]
            if len(w) > 2: P.append(np.array([V[q[i]][:2] for i in w], float)); J += [q[i] for i in w]
        for t in m3.triangulate(P, allow_convex=False):
            t = [J[x] for x in t]
            if len(set(t)) == 3: T.append(t if up else t[::-1]); M.append(mt)
    return solid(V, T, M)


def plate(q, z0, z1, top=0., bottom=0., mat="nickel_plain", side="nickel_grained", bot="nickel_perlage", bevel="bevel_polished"):
    L = [(d, z0 + h) for d, h in swell(bottom)[::-1]] if bottom else [(0., z0)]; M = [bevel] * (len(L) - 1) + [side]
    if top: b = [(d, z1 - h) for d, h in swell(top)]; L += b; M += [bevel] * (len(b) - 1)
    else: L.append((0., z1))
    c = _loops(q); return stack([[np.c_[level(l, d), np.full(len(level(l, d)), z)] for l in c] for d, z in L], M, bot, mat)


# ---------------------------------------------------------------- cutters
def turned(P, mats, x, y): return lathe(P, x=x, y=y, mats=mats, n=nr(max(r for r, z in P)))
def dish(r0, r1, z0, z1, mouth=46., n=9):
    """Polished sink from (r0, z0) up to a sharp mouth (r1, z1), hollow, so it meets the flat top at a clear angle."""
    a = math.atan2(z1 - z0, r1 - r0); d = max(0., math.radians(mouth) - a)
    if d < 1e-3: return [(r0, z0), (r1, z1)]
    c = math.hypot(z1 - z0, r1 - r0); R = c / 2 / math.sin(d); t = np.linspace(a - d, a + d, n); ox, oz = r0 - R * math.sin(a - d), z0 + R * math.cos(a - d); return [(r0, z0)] + [(ox + R * math.sin(v), oz - R * math.cos(v)) for v in t[1:-1]] + [(r1, z1)]


def screw_hole(at_, seat, mouth, wide, z0, z1, r_hole, e0=EDGE):
    """Clearance hole for the shank, flat seat under the head, dished polished mouth."""
    c = dish(wide, mouth, z1 - (.14 if mouth - wide > .1 else mouth - wide), z1); P = [(0, z0 - 1), (r_hole + e0, z0 - 1), (r_hole + e0, z0), (r_hole, z0 + e0), (r_hole, seat - .02), (r_hole + .02, seat), (wide, seat)] + c + [(mouth, z1 + 1), (0, z1 + 1)]
    return turned(P, ["nickel_plain", "nickel_plain", "bevel_polished", "nickel_plain", "bevel_polished", "nickel_plain", "nickel_plain"] + ["bevel_polished"] * (len(c) - 1) + ["nickel_plain"] * 3, *at_)


def pin_hole(id, z0, deep):
    """Blind bore for a steady pin, pressed in from below; the drill leaves its cone at the end."""
    r = (REF[id]["hi"][0] - REF[id]["lo"][0]) / 2 - FIT["rivet_press"] / 2; return turned([(0, z0 - 1), (r + EDGE, z0 - 1), (r + EDGE, z0), (r, z0 + EDGE), (r, deep), (0, deep + r * .31)], ["nickel_plain", "nickel_plain", "bevel_polished", "nickel_plain", "nickel_plain", "nickel_plain"], *mid2(id))


def jewel_hole(n, z0, z1, mouth, deep, face=.35):
    """Reamed bore for a pressed jewel, faced from below, and the dished sink above it."""
    r = PAR["jewels"][n + "_upper"][0] / 2; b = r - FIT["jewel_press"] / 2; c = dish(r, r + mouth, z1 - deep, z1); f = .02 if face else 0
    P = [(0, z0 - .4)] + ([(b + face, z0 - .4), (b + face, z0 + f)] if face else [(b + .02, z0 - .4)]) + [(b + .02, z0 + f), (b, z0 + f + .02), (b, z1 - deep)] + c + [(r + mouth, z1 + 1), (0, z1 + 1)]
    k = len(P) - len(c) - 2; return turned(P, ["nickel_plain"] * (k - 3) + ["bevel_polished", "nickel_plain", "nickel_plain"] + ["bevel_polished"] * (len(c) - 1) + ["nickel_plain"] * 3, *AT[n])


def ring_cut(r, x, y, z, w=.07, d=.03):
    """A turned circle in a downward face at height z."""
    return lathe([(r - w, z - d), (r + w, z - d), (r, z + d)], "bevel_polished", x, y, n=nr(r))


def engrave(q, z, deep, slope=.35):
    """Cutter for flat shape q in the top at z, and the ink that lies in it, both with the leaning walls a graver leaves."""
    s = deep * slope; f = .3 * deep; c = _loops(q); r = lambda d, zz: [np.c_[_inset(l, d), np.full(len(l), zz)] for l in c]
    return stack([r(s, z - deep), r(0, z), r(0, z + 1)], ["bevel_polished", "nickel_plain"], "nickel_plain", "nickel_plain"), stack([r(s, z - deep), r(s * f / deep, z - f)], ["engraving_ink"], "engraving_ink", "engraving_ink")


def lift_notch(o, a, z0, w=1.5, deep=.85, high=.36):
    """Slot under the rim at angle a for the blade that lifts the bridge off its pins: round inner end, broken edge."""
    d = np.array([math.cos(a), math.sin(a)]); p = o.exterior.intersection(LineString([d * 0, d * 40])); p = np.array(max(getattr(p, "geoms", [p]), key=lambda g: g.distance(Point(0, 0))).coords[0])
    q = slot(p - d * (deep - w / 2), p + d * 2, w); return plate(q, z0 - 1, z0 + high, top=0, side="nickel_plain", mat="nickel_plain", bot="nickel_plain") + stack([[np.c_[level(l, .0), np.full(len(level(l, 0.)), z0 + EDGE)] for l in _loops(q)], [np.c_[level(l, -EDGE), np.full(len(level(l, 0.)), z0)] for l in _loops(q)], [np.c_[level(l, -EDGE), np.full(len(level(l, 0.)), z0 - 1)] for l in _loops(q)]][::-1], ["nickel_plain", "bevel_polished"], "nickel_plain", "nickel_plain")


C = Crew("train_bridges"); INK = dict(what="shows the engraving dark", material="engraving lacquer", process="wiped in, baked, stoned flush with the metal", located="its engraved line", held="baked into the line", basis="ours: the 6497-1 has no such words", blow=(0, 0, 9))
MARK = INK | dict(what="shows which way the pointer makes the watch run faster or slower", basis="ours: number and length of the lines and the letters A and R (avance, retard) are chosen", blow=(0, 0, 14))
SCREW_SEAT = step_z("screw_balance_cock", .5, 1.0)                 # underside of the head: the floor of the sink goes up to it, so the screw truly holds


def guard_area(o, holes, edge=BEVEL): return o.buffer(-edge - .06).difference(unary_union(holes).buffer(.06))
def letters_in(q, room, name): assert room.contains(q), f"{name}: engraving leaves its field by {q.difference(room).area:.4f} mm2"; return q


# ---------------------------------------------------------------- train bridge
def train_bridge():
    c_, t_, q_, e_ = (AT[n] for n in ("centre", "third", "fourth", "escape")); id = "train_bridge"; o = drawn(id, square=.6); zw = step_z(id, 1.0, 1.6); zb = step_z(id, .3, .74)
    rt = radius_about(id, 1.0, q_, 4, 5); re = radius_about(id, 1.0, e_, 2.2, 3); rc = radius_about("barrel_bridge", 1.0, c_, 6, 7); rb = radius_about(id, .3, BAL, 6.8, 8)
    wheels = unary_union([hull(t_, q_, rt), hull(q_, e_, re), disc2(rc, *c_)]); s = join(plate(o, zw, H, BEVEL, EDGE, "nickel_striped"), plate(whole(o.difference(wheels)), zb, zw + .3, 0, EDGE), plate(whole(o.difference(wheels).difference(disc2(rb, *BAL))), 0, zb + .3, 0, EDGE))
    cut = [screw_hole(mid2(f"screw_train_bridge_{i}"), SCREW_SEAT, 1.28, 1.0, 0, H, .605) for i in (1, 2)] + [jewel_hole(n, zw, H, .36, .22) for n in ("third", "fourth", "escape")] + [pin_hole(f"pin_train_bridge_{i}", 0, .92) for i in (1, 2)]
    rings = join(*[ring_cut(r, *p, zw) for p, R in ((t_, rt), (q_, rt), (e_, re)) for r in np.linspace(1.75, R - .3, 1 + round((R - 2.05) / 1.27))], ring_cut(rc - .3, *c_, zw)); cut.append(rings ^ prism(wheels.buffer(-.02), zw - 1, zw + 1))
    cut += [lift_notch(o, PI + .12, 0)]
    sinks = [disc2(1.28, *mid2(f"screw_train_bridge_{i}")) for i in (1, 2)] + [disc2(PAR["jewels"][n + "_upper"][0] / 2 + .36, *AT[n]) for n in ("third", "fourth", "escape")]; room = guard_area(o, sinks)
    ink = []; R = run("OPEN 6497", .93); x, y = -11.6, 5.35; x0 = x - (R[0][1] + R[-1][1]) / 2; ink += [(ch, move2(g, x0 + dx, y)) for ch, dx, g in R]
    h = .66; w = .15 * h; n_, o_, k_ = run("N", h)[0][2], run("O", .5 * h, w)[0][2], run("1", h)[0][2]; y -= .42 + h; ink += [("N", move2(n_, x - .62, y)), ("o", move2(o_, x + .06, y + .5 * h)), ("rule", slot((x - .06, y + .26 * h), (x + .18, y + .26 * h), w)), ("1", move2(k_, x + .72, y))]
    for ch, g in ink: letters_in(g, room, f"train bridge {ch}")
    for i, (ch, g) in enumerate(ink): a, b = engrave(g, H, .04); cut.append(a); C.add("train_bridge_ink" + (f"_{i + 1}" if i else ""), b, **INK)
    C.add(id, minus(s, *cut), what="carries the upper pivots of third, fourth and escape wheel", material="nickel plated brass", process="stamped, milled, bored, striped on top, spotted below, bevel filed and burnished by hand, plated", located="two steady pins", held="two screws", basis="outline, holes and heights measured from the ETA sheets; squared inner corner, words, turned rings and lifting notch ours", blow=(0, 0, 9))


# ---------------------------------------------------------------- balance cock
def balance_cock():
    id = "balance_cock"; b = BAL; o = drawn(id, 0, "balance", square=.6); za = step_z(id, .3, .9); zt = ST["cock_ring_top"]; rb = radius_about(id, .3, b, 7, 8); rr = radius_about(id, 1.2, b, 2.8, 3.3); zc = lambda r: zt + (H - zt) * (r - 3.05) / (7.1 * K - 3.05); r_m = 7.1 * K
    ix = np.array(drawn("regulator_index", 0, "balance").exterior.coords); ip = math.atan2(*(ix[np.argmax(np.hypot(*(ix - b).T))] - b)[::-1])
    pol = lambda r, d: (b[0] + r * math.cos(ip + math.radians(d)), b[1] + r * math.sin(ip + math.radians(d)))
    side = lambda A, B: [tuple(np.array(pol(*A)) + (np.array(pol(*B)) - np.array(pol(*A))) * f) for f in np.linspace(0, 1, 25)]
    fan = Polygon([pol(2.2, -34)] + side((2.79, -32.7), (7.6 * K, FAN[0])) + [pol(7.6 * K, d) for d in np.linspace(*FAN, 24)[1:-1]] + side((7.6 * K, FAN[1]), (2.72, 29)) + [pol(2.2, 34)]); hole = fan.union(disc2(rr, *b))
    # the mouth of the recess: a full bevel, running out to nothing where the fan climbs to the top
    c = _loops(hole)[0]; depth = np.clip([H - zc(math.dist(p, b)) if math.dist(p, b) > rr else BEVEL for p in c], 0, BEVEL); full = lambda d: _inset(c, -d); R = [np.c_[c, np.full(len(c), .3)]]
    for d, h in swell(BEVEL): R.append(np.c_[c + (full(d) - c) * (depth / BEVEL)[:, None], H - depth * h / BEVEL])
    R.append(np.c_[R[-1][:, :2], np.full(len(c), H + 1)]); mouth = stack([[r] for r in R], ["nickel_grained"] + ["bevel_polished"] * 3 + ["nickel_plain"], "nickel_plain", "nickel_plain")
    g0, g1 = r_m - .05, r_m + .04; low = zt - .15; floor = turned([(0, low), (rr, low), (rr, zc(rr)), (g0, zc(g0)), ((g0 + g1) / 2, zc(g0) - .035), (g1, H), (g1, H + 1), (0, H + 1)], ["nickel_plain", "nickel_plain", "nickel_grained", "bevel_polished", "bevel_polished", "nickel_plain", "nickel_plain", "nickel_plain"], *b)
    s = join(plate(o, za, H, BEVEL, EDGE, "nickel_striped") - (mouth ^ floor), plate(o, za, zt, .06, EDGE, "nickel_plain"), plate(o.difference(disc2(rb, *b)), 0, za + .3, 0, EDGE))
    rs = ST["shock_lower_r"] - FIT["jewel_press"] / 2 - .005; at_s = mid2("screw_balance_cock")
    cut = [turned([(0, za - .3), (rs + .06, za - .3), (rs + .06, za), (rs, za + .06), (rs, zt - .03), (rs + .03, zt), (rs + .03, zt + .02), (0, zt + .02)], ["nickel_plain", "nickel_plain", "bevel_polished", "nickel_plain", "bevel_polished", "nickel_plain", "nickel_plain", "nickel_plain"], *b), screw_hole(at_s, SCREW_SEAT, 1.28, 1.0, 0, H, .605)] + [pin_hole(f"pin_balance_cock_{i}", 0, .92) for i in (1, 2)]
    cut += [join(*[ring_cut(r, *b, za) for r in (1.75, 3.4, 5.1, rb - .3)]), lathe([(rr - .36, zt + .02), (rr - .32, zt - .02), (rr - .28, zt + .02)], "bevel_polished", *b, n=nr(rr))]; cut.append(lift_notch(o, math.atan2(at_s[1], at_s[0]) + .10, 0))
    # the scale: fine lines behind the pointer. Moving the pins away from the stud shortens the spring: faster, A and +
    g = GEO["hairspring"]; ap = math.atan2(g["pins"]["y"], g["pins"]["x"]); as_ = math.atan2(g["stud"]["y"], g["stud"]["x"]); fast = 1 if math.sin(ap - as_) > 0 else -1
    room = guard_area(o, [disc2(1.28, *at_s), hole.buffer(BEVEL).intersection(disc2(r_m, *b))]).difference(disc2(g1 + .03, *b)); lines = {}
    for i in range(-12, 13): lines.setdefault(.62 if i == 0 else .48 if i % 4 == 0 else .30, []).append(ip + math.radians(1.5 * i))
    for n, (L, A) in enumerate(sorted(lines.items())):
        q = rect(g1 + .10, -.025, g1 + .10 + L, .025); t, ink = engrave(q, H, .03, .2)
        for a in A: letters_in(move2(turn2(q, a), *b), room, "scale line"); cut.append(at(t, *b, 0, a))
        C.add("cock_ink" + (f"_lines_{n + 1}" if n else ""), ink, places=[(*b, 0, a) for a in A], **MARK)
    for word, sg in (("+A", fast), ("-R", -fast)):
        x, y = pol(8.62, 15.5 * sg); h = .62; w = .15 * h; sign = unary_union([slot((-.2, 0), (.2, 0), w)] + ([slot((0, -.2), (0, .2), w)] if word[0] == "+" else []))
        for nm, q in ((dict([("+", "plus"), ("-", "minus")])[word[0]], move2(sign, x - .42, y)), (word[1], move2(run(word[1], h)[0][2], x + .40, y - h / 2))): t, ink = engrave(letters_in(q, room, nm), H, .04); cut.append(t); C.add(f"cock_ink_{nm}", ink, **MARK)
    C.add(id, minus(s, *cut), what="carries the upper shock setting of the balance and the regulator", material="nickel plated brass", process="stamped, milled, bored, striped on top, spotted below, bevel filed and burnished by hand, plated", located="two steady pins", held="one screw", basis="outline, ring and fan measured from the ETA sheets; squared inner corners, scale, letters, turned rings and lifting notch ours", blow=(0, 0, 14))


# ---------------------------------------------------------------- pallet bridge
def pallet_bridge():
    id = "pallet_bridge"; p = np.array(PAL); z0 = ST["pallet_bridge_seat"]; z1 = z0 + ST["pallet_bridge_thickness"]; zr = z1 - ST["pallet_bridge_relief"]; a = LAY["escapement_frame"]["angle_rad"] + PI / 2; u = np.array([math.cos(a), math.sin(a)])
    lp = [i for i, l in enumerate(SHEET["parts"][id]["loops"]) if "pts" in l]; o = drawn(id, lp[0], "pallet").difference(drawn(id, lp[1], "pallet")); A, B = p - 1.5 * u, p + 2.6 * u
    # room for the fork from banking to banking: 2.35 as in cad/parts.py lets one arm of the resting fork touch by 0.03, so the cutter is as wide as the fork needs and 0.08 more
    bank = math.radians(GEO["escapement"]["angles_deg"]["bank"]); fork = [turn2(move2(section(n, (REF[n]["lo"][2] + REF[n]["hi"][2]) / 2), *-p), w) for n in ("pallet_fork", "pallet_stone_entry", "pallet_stone_exit") for w in (-bank, bank)]
    far = max(LineString([A - p, B - p]).distance(Point(v)) for f in fork for g in [f.intersection(move2(o, *-p))] for h in getattr(g, "geoms", [g]) if h.area > 1e-6 for v in h.exterior.coords); swing = hull(A, B, max(2.35, far + .08))
    s = join(plate(o, zr, z1, .08, .03, "nickel_grained"), plate(o.difference(swing), z0, zr + .15, 0, .04)); cut = [screw_hole(mid2(f"screw_pallet_bridge_{i}"), step_z(f"screw_pallet_bridge_{i}", -.9, -.45), .92, .84, z0, z1, .605, .04) for i in (1, 2)] + [jewel_hole("pallet", zr, z1, .12, .10, 0)]
    for i in (1, 2):
        r = .5022; cut.append(turned([(0, z0 - 1), (r + .04, z0 - 1), (r + .04, z0), (r, z0 + .04), (r, z1 - .05), (r + .05, z1), (r + .05, z1 + 1), (0, z1 + 1)], ["nickel_plain", "nickel_plain", "bevel_polished", "nickel_plain", "bevel_polished", "nickel_plain", "nickel_plain", "nickel_plain"], *mid2(f"pin_pallet_bridge_{i}")))
    C.add(id, minus(s, *cut), what="carries the upper pivot of the pallet arbor", material="nickel plated brass", process="stamped, milled from below so the fork can swing under it, straight grained, bevelled, plated", located="two steady pins", held="two screws", basis="outline, holes and heights measured from the ETA sheets", blow=(0, 0, 5))


if __name__ == "__main__": train_bridge(); balance_cock(); pallet_bridge(); C.save()
