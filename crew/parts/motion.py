"""Motion work, hands and dial. The wheels, the pinions and the cannon are the measured machine (ref). The dial and the hands are ours: Roman figures
on white enamel, three blued steel hands with an open eye, set at 10:09.

Two frames. World: the movement, z up out of the back. Reading frame: X to the right, Y up, h towards the eye, as the watch is read; f(s) turns a part
from there into the world by half a turn about x (so nothing is ever mirrored): x = X, y = -Y, z = -h."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from crew.kit import *

c = Crew("motion"); FOUR = AT["fourth"]; MW = AT["minute_wheel"]; OURS = "ours, not ETA's: ETA sells the movement without dial and hands; drawn after pocket watch practice"
def f(s): return s.rotate((180, 0, 0))
def boxz(id): b = ref(id).bounding_box(); return b[2], b[5]
def reach(id, z, x=0., y=0.):
    """Smallest and largest distance from (x, y) of the outline of a measured part at height z."""
    q = section(id, z, 0); q = q if q.geom_type == "Polygon" else max(q.geoms, key=lambda g: g.area); return [(d.min(), d.max()) for d in (np.hypot(*(np.array(i.coords) - [x, y]).T) for i in [q.exterior, *q.interiors])]
def arc(r, z, rad, a0, a1, n=8): return [(r + rad * math.cos(math.radians(t)), z + rad * math.sin(math.radians(t))) for t in np.linspace(a0, a1, n)]
def round_(r, z0, z1, n, mat="brass_plain"): return lathe([(0, z0), (r, z0), (r, z1), (0, z1)], mat, n=n)
def clock(deg, r): t = math.radians(deg); return r * math.sin(t), r * math.cos(t)

# ---------------------------------------------------------------- what the measured machine says
ZC0, ZC1 = boxz("cannon_pinion"); ZH0, ZH1 = boxz("hour_wheel"); ZM0, ZM1 = boxz("minute_wheel"); FACE = boxz("main_plate")[0]
RP, RPB = reach("cannon_pinion", -3.0)[0][1], reach("cannon_pinion", -3.0)[1][1]; RN = reach("cannon_pinion", -3.75)[0][1]      # pipe, its bore, the nose for the minute hand
RT, RTB = reach("hour_wheel", -3.2)[0][1], reach("hour_wheel", -3.2)[1][1]; RTU = reach("hour_wheel", -2.35)[0][1]                 # hour pipe outside, bore, undercut
RMB = min(r for r in reach("minute_wheel", -2.0, *MW)[1]); ZT = -2.2                                                              # bore on the post; dial side of the hour wheel's teeth

# ---------------------------------------------------------------- cannon pinion
def bisect(g, a, b):
    """z between a and b where g turns from false to true."""
    for _ in range(14): m = (a + b) / 2; a, b = (a, m) if g(m) else (m, b)
    return b
ra = lambda z: reach("centre_pinion", z)[0][1]; ZS = bisect(lambda z: ra(z) > .356, -2.60, -2.20); ZN = bisect(lambda z: ra(z) > ra(ZS - .30) - .02, -3.25, ZS - .1); ZG = (ZS + ZN) / 2      # step and neck of the centre arbor as crew/parts/train.py finds them; its snap groove lies midway
RG = ra(ZN + .06) - .034; pinch = lambda z: (RPB - RG - .0035) * math.cos(min(PI / 2, abs(z - ZG) * PI / .48)) ** 2                                             # floor of that groove; how far the wall is pressed in
def cannon():
    zl = -1.90; zs = -3.60                                                                                                         # leaves from zl to ZC1, shoulder for the minute hand at zs
    g = prism(gear2("cannon_pinion").simplify(.0006), zl, ZC1, top=.02, bottom=.02, mat="steel_black_polished", side="steel_plain", bevel="steel_black_polished")
    waist = [(RP - .105 * math.sin(PI * t) ** 2, ZG - .30 + .60 * t) for t in np.linspace(0, 1, 25)]
    nose = [(r, ZC0 + .075 * (r / .535) ** 2) for r in np.linspace(0, .535, 9)] + [(.535 + (RN - .535) * math.sin(t), ZC0 + .075 + .050 * (1 - math.cos(t))) for t in np.linspace(.3, PI / 2, 6)]
    p = nose + [(RN, zs - .03), (RN - .012, zs - .02), (RN - .012, zs), (RP - .02, zs), (RP, zs + .02)] + waist + [(RP, zl + .02), (0, zl + .02)]
    m = ["steel_black_polished"] * (len(nose)) + ["steel_plain", "steel_plain", "steel_black_polished", "steel_black_polished"] + ["steel_black_polished"] * len(waist) + ["steel_plain"] * 2
    s = join(g, lathe(p, mats=m, n=128))
    bulge = [(RPB - pinch(z), z) for z in np.linspace(ZG - .24, ZG + .24, 25)]                                                      # the pinch: the wall pressed into the groove of the arbor
    bore = lathe([(0, zs - .06), (RPB - .06, zs), (RPB, zs + .03)] + bulge + [(RPB, ZC1 - .03), (RPB + .05, ZC1 + .02), (0, ZC1 + .02)], "steel_plain", n=96)
    sink = lathe([(0, ZC1 - .05), (.62, ZC1 - .05), (.70, ZC1 - .02), (.73, ZC1 + .01), (0, ZC1 + .01)], "steel_black_polished", n=128)
    return minus(s, bore, sink)
c.add("cannon_pinion", cannon(), what="carries the minute hand; its waist is pinched so that it turns with the centre arbor and slips when the hands are set", material="steel", process="turned and hobbed, leaves polished, waist pressed in with a punch", located="centre arbor", held="friction of the pinched waist in the groove of the centre arbor", moves="motion_cannon", basis="outline measured (ref); waist assumed, set over the groove of the arbor", blow=(0, 0, -7))
def film():
    """Grease held in the groove round the pinch."""
    z = np.linspace(ZG - .125, ZG + .125, 21); d = np.abs(z - ZG); ri = RG + .0008 + np.where(d < .05, 0, .034 * (1 - np.cos(np.clip((d - .05) / .10, 0, 1) * PI / 2)) + .003 * np.clip((d - .05) / .05, 0, 1)); ro = np.array([RPB - pinch(q) for q in z]) - .0006
    return lathe([(r, q) for r, q in zip(ro, z)] + [(r, q) for r, q in zip(ri, z)][::-1], "grease", n=96)
c.add("cannon_grease", film(), what="lets the pinched waist slip without tearing when the hands are set", material="grease, Moebius 9501", process="put on with an oiler", located="groove of the centre arbor", held="surface tension", moves="motion_cannon", basis="published (ETA sheet, pages 16 and 17: grease where the cannon pinion slips); shape assumed", blow=(0, 0, -7))

# ---------------------------------------------------------------- minute wheel and its pinion
def minute():
    zw = -1.71; w = gear2("minute_wheel").simplify(.0008); holes = []
    q = section("minute_wheel", -1.55, 0); q = q if q.geom_type == "Polygon" else max(q.geoms, key=lambda g: g.area)
    for i in q.interiors:
        P = Polygon(i); o = P.centroid
        if math.hypot(o.x - MW[0], o.y - MW[1]) > .5: holes.append((o.x - MW[0], o.y - MW[1], math.sqrt(P.area / PI)))
    s = prism(w, zw, ZM1, top=.02, bottom=.02, mat="brass_circular", side="brass_plain", bevel="gold")
    seat = .60; H = [cyl(r, zw - 1, 0, "brass_plain", x, y) for x, y, r in holes] + [cone(r + .06, r - .02, zw - .02, zw + .06, mat="gold", x=x, y=y) for x, y, r in holes] + [cone(r - .02, r + .06, ZM1 - .06, ZM1 + .02, mat="gold", x=x, y=y) for x, y, r in holes]
    top = lathe([(0, ZM1 - .07), (.92, ZM1 - .07), (.97, ZM1 - .05), (1.05, ZM1 + .01), (0, ZM1 + .01)], "gold", n=160); low = lathe([(0, zw - .01), (1.36, zw - .01), (1.30, zw + .025), (0, zw + .025)], "gold", n=160)
    W = minus(s, *H, round_(seat, zw - 1, 0, 128), top, low)
    p = prism(gear2("minute_pinion").simplify(.0006), ZM0, zw + .025, bottom=.02, mat="steel_black_polished", side="steel_plain", bevel="steel_black_polished")
    hub = lathe([(0, zw), (seat, zw), (seat, ZM1 - .07), (.74, ZM1 - .07), (.755, ZM1 - .055), (.73, ZM1 - .035), (.66, ZM1 - .012), (.56, ZM1), (0, ZM1)], "steel_black_polished", n=128)
    b = lathe([(0, ZM0 - .02), (RMB + .05, ZM0 - .02), (RMB, ZM0 + .03), (RMB, ZM1 - .03), (RMB + .05, ZM1 + .02), (0, ZM1 + .02)], mats=["steel_plain", "steel_black_polished", "steel_plain", "steel_black_polished", "steel_plain", "steel_plain"], n=96)
    ring_ = lathe([(0, ZM0 - .01), (.60, ZM0 - .01), (.55, ZM0 + .04), (0, ZM0 + .04)], "steel_black_polished", n=96)
    return W, minus(join(p, hub), b, ring_)
W, P = minute(); mp = [(*MW, 0, 0)]
c.add("minute_wheel", W, what="takes a third of the turn of the cannon pinion and hands it to its own pinion; the keyless wheels turn it when the hands are set", material="brass, gilt", process="stamped, hobbed, circular grained, sink and bevels polished", located="hub of the minute pinion", held="riveted between the leaves and the lip of the pinion", moves="motion_minute", places=mp, basis="measured (ref)", blow=(0, 0, -4))
c.add("minute_pinion", P, what="drives the hour wheel, one turn for four", material="steel", process="turned and hobbed, leaves polished, end riveted over the wheel", located="minute wheel post", held="jumper plate and dial above it", moves="motion_minute", places=mp, basis="outline measured (ref, there one part with the wheel); steel and the rivet are assumed", blow=(0, 0, -4))

# ---------------------------------------------------------------- hour wheel and its pipe
def hour():
    s = prism(gear2("hour_wheel").simplify(.0008), ZT, ZH1, top=.02, bottom=.02, mat="brass_circular", side="brass_plain", bevel="gold"); seat = 1.20
    W = minus(s, round_(seat, ZT - 1, 0, 160), lathe([(0, ZH1 - .09), (seat, ZH1 - .09), (seat + .10, ZH1 + .01), (0, ZH1 + .01)], "gold", n=160), lathe([(0, ZT - .01), (1.62, ZT - .01), (1.56, ZT + .05), (0, ZT + .05)], "gold", n=200))
    o = [(RT - .03, ZH0), (RT, ZH0 + .04), (RT, -2.60), (RTU, -2.55), (RTU, ZT - .02), (RTU + .03, ZT), (1.46, ZT), (1.50, ZT + .04), (1.50, ZT + .05), (seat, ZT + .05), (seat, ZH1 - .09), (seat + .085, ZH1 - .005), (seat + .06, ZH1), (RTB + .04, ZH1), (RTB, ZH1 - .04), (RTB, ZH0 + .03), (RTB + .03, ZH0)]
    m = ["gold", "brass_plain", "brass_plain", "brass_plain", "gold", "brass_circular", "gold"] + ["brass_plain"] * 4 + ["brass_plain", "brass_circular", "gold", "brass_plain", "gold", "gold"]
    return W, lathe(o, mats=m, n=160)
W, P = hour()
c.add("hour_wheel", W, what="turns once in twelve hours", material="brass, gilt", process="stamped, hobbed, circular grained, bevels polished", located="its pipe", held="riveted on its pipe", moves="motion_hour", basis="measured (ref)", blow=(0, 0, -10))
c.add("hour_wheel_tube", P, what="pipe that carries the hour hand round the cannon pinion", material="brass", process="turned, shoulder and rivet lip, bore reamed", located="cannon pinion, with a gap of 0.01", held="dial washer and dial", moves="motion_hour", basis="outline measured (ref, there one part with the wheel); the rivet is assumed", blow=(0, 0, -10))

# ---------------------------------------------------------------- the dial: copper tray, enamel on both sides, sunk seconds let in from the back
RD, RH, RO = 18.30, 1.26, 4.60; SX = FOUR[0]                                                      # dial, centre hole, opening of the small seconds
H0, H1, H2, TOP = -FACE, -FACE + .08, -FACE + .30, -FACE + .55                                     # plate face, back of the copper, floor of the tray, enamel at the rim
DOME = .10; dome = lambda x, y: DOME * (1 - (x * x + y * y) / RD ** 2)
SUB = -FACE + .25                                                                                  # face of the sunk seconds
feet = []
_h = section("main_plate", -1.5, 0); _h = max(_h.geoms, key=lambda g: g.area) if _h.geom_type != "Polygon" else _h
for k in ("screw_dial_1", "screw_dial_2"):
    x, y = REF[k]["origin"][:2]; o = [(Polygon(i).centroid, math.sqrt(Polygon(i).area / PI)) for i in _h.interiors]; o = [(p.x, p.y, r) for p, r in o if r > .4 and math.hypot(p.x - x, p.y - y) < 1.6]; feet.append(min(o, key=lambda q: math.hypot(q[0] - x, q[1] - y)))
RF = min(q[2] for q in feet) - .008; flip = lambda x, y: (x, -y)

def warp(s, L=1.5, lo=None):
    """Lay flat work on the dome of the dial: everything above lo rises, the foot stays."""
    s = s.refine_to_length(L) if L else s; v, t, M = faces(s); k = np.clip((v[:, 2] - lo) / (TOP - lo), 0, 1) if lo is not None else 1.; v = v.copy(); v[:, 2] += k * dome(v[:, 0], v[:, 1]); return solid(v, t, list(M))
def rolled(p, h0, h1, w, d, mat, k=12):
    """Flat glass from h0 to h1 whose edge the fire has rounded: w across, d deep. One narrow flat ring follows the round, so the reflection of the flat starts clean."""
    a = np.linspace(0, PI / 2, k); return loft(p, [(h0, 0.)] + [(h1 - d + d * math.sin(t), w * (1 - math.cos(t))) for t in a] + [(h1, w + .04)], [mat] * (k + 1), mat, mat)
def even_top(s, step=.9):
    """New triangles of one size for the flat top of s, points in a honeycomb, so that a mirror finish shows no fans of thin triangles."""
    from scipy.spatial import Delaunay; import shapely
    v, t, M = faces(s); h = v[:, 2].max(); up = (v[t][:, :, 2] > h - 1e-7).all(1); I = np.unique(t[up]); top_ = unary_union([Polygon(v[q][:, :2]) for q in t[up]]); fine = set()
    ring_ = [q for q in t[up]]; e = {}                                                             # rim edges of the old top, as the new one must use them
    for q in ring_:
        for a, b in ((q[0], q[1]), (q[1], q[2]), (q[2], q[0])): e[(a, b)] = 1
    rim = [k for k in e if (k[1], k[0]) not in e]; ri = np.unique(np.array(rim)); P = v[ri][:, :2]; b = top_.bounds; g = [(x + (j % 2) * step / 2, y) for j, y in enumerate(np.arange(b[1], b[3], step * .866)) for x in np.arange(b[0], b[2], step)]
    core = top_.buffer(-.55 * step); g = np.array(g); g = g[shapely.contains_xy(core, g[:, 0], g[:, 1])]; Q = np.concatenate([P, g]); D_ = Delaunay(Q).simplices; m = Q[D_].mean(1); X = Q[D_]
    D_ = D_[shapely.contains_xy(top_, m[:, 0], m[:, 1])]; X = Q[D_]; u, w = X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]; ar = u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]; D_ = np.where(ar[:, None] > 0, D_, D_[:, ::-1]); D_ = D_[np.abs(ar) > 1e-9]
    ids = np.r_[ri, np.arange(len(g)) + len(v)]; V = np.concatenate([v, np.c_[g, np.full(len(g), h)]]); T = np.concatenate([t[~up], ids[D_]]); return solid(V, T, list(M[~up]) + ["dial_enamel"] * len(D_))
opening = lambda g=0.: circle(RO + g, SX, 0, 320); plan = circle(RD, n=512).difference(circle(RH, n=160)).difference(opening()); WALL = .055
def dial():
    glass = circle(RD - WALL, n=512).difference(circle(RH + WALL, n=160)).difference(opening(WALL))
    E_ = warp(even_top(rolled(glass, H2, TOP, .38, .12, "dial_enamel")), L=0, lo=H2)
    tray = prism(plan, H1, TOP - .10, mat="brass_plain", bot="brass_plain", bevel="gold"); tray = warp(tray, L=0, lo=H2) - prism(glass, H2, TOP + 1, mat="brass_plain")
    reb = cyl(RO + .52, 0, H1 + .09, "brass_plain", SX, 0); C = tray - reb
    back = circle(RD - .06, n=512).difference(circle(3.72, n=200)).difference(circle(RO + .62, SX, 0, 320))
    for x, y, r in feet: back = back.difference(circle(1.0, *flip(x, y)))
    j = REF["screw_jumper"]["origin"]; back = back.difference(circle(1.05, *flip(*j[:2]))); B = prism(back, H0, H1, bottom=.04, mat="dial_enamel", bevel="dial_enamel")
    s1 = -FACE + .12; rs = RO + .48; hole = .42
    SC = prism(circle(rs, n=320).difference(circle(hole, n=96)), H0, s1, bottom=.02, mat="brass_plain", bevel="gold"); SE = rolled(circle(RO - .035, n=320).difference(circle(hole + .02, n=96)), s1, SUB, .22, .08, "dial_enamel")
    SO = tube(RO + .10, rs - .02, s1, H1 + .09, "nickel_plain", c=.012)
    return E_, C, B, SC, SE, SO
E_, C, B, SC, SE, SO = dial(); sp = [(*FOUR, 0, 0)]; D = dict(basis=OURS)
c.add("dial_enamel", f(E_), what="white face the hands are read against", material="white enamel on copper", process="powdered glass, fired in four coats, its edge rounded by the fire", located="tray of the copper", held="fused to the copper", blow=(0, 0, -14), **D)
c.add("dial_copper", f(C), what="carries the enamel, the feet and the sunk seconds; its raised rim holds the glass at the edge and at each hole", material="copper", process="stamped, rims raised, softened", located="its two feet in the plate", held="two dial screws on the feet", blow=(0, 0, -14), **D)
c.add("dial_back_enamel", f(B), what="glass on the back pulls against the glass in front, so the copper stays flat; ground away for the dial washer, the feet and the jumper screw", material="white enamel", process="fired, stoned flat", located="back of the copper", held="fused to the copper", blow=(0, 0, -14), **D)
c.add("seconds_dial_copper", f(SC), what="floor of the sunk seconds", material="copper", process="stamped", located="recess in the back of the dial copper", held="soldered", places=sp, blow=(0, 0, -14), **D)
c.add("seconds_dial_enamel", f(SE), what="face of the small seconds, one step down so that the hour hand passes over the seconds hand", material="white enamel on copper", process="fired, its edges rounded by the fire", located="opening of the dial", held="fused to its copper", places=sp, blow=(0, 0, -14), **D)
c.add("seconds_dial_solder", f(SO), what="joins the sunk seconds to the dial", material="tin solder", process="run in from the back", located="between the two coppers", held="soldered", places=sp, blow=(0, 0, -14), **D)
def heads():
    """The edge of each dial screw's head as it turns, and where its axis stands from the foot: read from the finished fixings, so the bite follows the screw."""
    F = whole("fixings"); out = []
    for (x, y, _), k in zip(feet, ("screw_dial_1", "screw_dial_2")):
        q, pl = F[k]; X, Y, Z, _ = pl[0]; hi = q.bounding_box()[5]; z = np.arange(-.05, hi, .01); R = [max((np.hypot(*np.array(p).T).max() for p in q.slice(float(h)).to_polygons()), default=0.) for h in z]; out.append((math.hypot(X - x, Y - y), math.atan2(Y - y, X - x), z + Z, np.array(R)))
    return out
BITE = heads()
def foot():
    """Local frame: the dial screw stands on +x. The notch is what the edge of its head cuts; whole metal stays above it, so the foot cannot be drawn out."""
    z0 = -H1; e = -.10; pad = .66; d = min(b[0] for b in BITE)
    F = lathe([(0, z0), (pad, z0), (pad, z0 + .05), (RF, z0 + .20), (RF, e - .10)] + arc(RF - .10, e - .10, .10, 10, 90, 6) + [(0, e)], "brass_plain", n=96)
    z = BITE[0][2]; R = np.maximum(BITE[0][3], BITE[1][3]); R = np.array([R[max(0, i - 1):i + 2].max() for i in range(len(R))]) + .002                              # .002 of air round the edge, .01 above and below it
    m = R > .1; z, R = z[m], R[m]; F = minus(F, lathe([(0, z[0])] + list(zip(R, z)) + [(0, z[-1])], "gold", d, 0, n=240))
    n = 9; q = [(pad + .27 * (1 - math.sin(t)), z0 + .05 * (1 - math.cos(t)) ) for t in np.linspace(0, PI / 2, n)]
    return F, lathe([(pad, z0), (q[0][0], z0)] + q[1:-1] + [(pad, z0 + .05)], "nickel_plain", n=96)
F, S = foot(); fp = [(x, y, 0, b[1]) for (x, y, r), b in zip(feet, BITE)]
c.add("dial_foot", F, what="post on the back of the dial; the edge of the dial screw's head bites into its side", material="copper", process="drawn wire, headed, soldered; the notch is pressed in by the screw", located="holes of the main plate, 0.008 free", held="screw_dial_1 and screw_dial_2, whose edge stands in the notch", places=fp, basis=OURS + "; places and hole size are the plate's, the notch is the screw's", blow=(0, 0, -14))
c.add("dial_foot_solder", S, what="holds the foot to the copper", material="silver solder", process="run round the foot before the enamel is fired", located="round the foot", held="fused", places=fp, blow=(0, 0, -14), **D)

# ---------------------------------------------------------------- what is painted on it
INK = .010; LIFT = .0004
def ink(p, z=TOP, bend=True): s = prism(p, z + LIFT, z + INK, mat="dial_ink"); return f(warp(s, L=.8) if bend else s)
R0, HN = 12.50, 3.0                                                                              # feet of the figures, their height
def roman(word):
    T, t, s, h, gap = .40, .10, .15, .075, .30; x = 0.; out = []; bars = lambda a, b, ends=(0, 1): [rect(a - s, 0 if e == 0 else HN - h, b + s, h if e == 0 else HN) for e in ends]
    for i, ch in enumerate(word):
        if ch == "I": out += [rect(x, 0, x + T, HN)] + bars(x, x + T); x += T + gap
        if ch == "V": w = 1.42; m = .86; out += [Polygon([(x, HN), (x + T, HN), (x + m + .10, .0), (x + m - .16, 0)]), Polygon([(x + w - t, HN), (x + w, HN), (x + m + .10, 0), (x + m - .02, 0)])] + bars(x, x + T, (1,)) + bars(x + w - t, x + w, (1,)); x += w + gap
        if ch == "X": w = 1.40; out += [Polygon([(x, HN), (x + T, HN), (x + w, 0), (x + w - T, 0)]), Polygon([(x + w - t - .06, HN), (x + w - .06, HN), (x + .06 + t, 0), (x + .06, 0)])] + bars(x, x + T, (1,)) + bars(x + w - T, x + w, (0,)) + bars(x + w - t - .06, x + w - .06, (1,)) + bars(x + .06, x + .06 + t, (0,)); x += w + gap
    p = soften(unary_union(out), r_in=.05); b = p.bounds; return move2(p, -(b[0] + b[2]) / 2, 0)
def bend(p, deg):
    """Set a flat figure on its circle, feet to the middle, sides along the radii."""
    from shapely import transform, segmentize; rm = R0 + HN / 2; t0 = math.radians(deg); p = segmentize(p, .12)
    return transform(p, lambda q: np.c_[(R0 + q[:, 1]) * np.sin(t0 + q[:, 0] / rm), (R0 + q[:, 1]) * np.cos(t0 + q[:, 0] / rm)])
near = 9.
for n, w in ((12, "XII"), (1, "I"), (2, "II"), (3, "III"), (4, "IIII"), (5, "V"), (6, "VI"), (7, "VII"), (8, "VIII"), (10, "X"), (11, "XI")):
    p = bend(roman(w), n * 30.); near = min(near, p.distance(Point(SX, 0)) - RO)
    c.add(f"dial_figure_{n}", ink(p), what=f"hour figure {w}", material="black enamel", process="printed with a silk pad, fired", located="the dial", held="fused to the white enamel", blow=(0, 0, -14), **D)
def track(r0, r1, line, bar, bar5, over, n=60, five=5):
    L = [circle(r0 + line, n=360).difference(circle(r0, n=360)), circle(r1, n=360).difference(circle(r1 - line, n=360))]
    for i in range(n): w = bar if i % five else bar5; o = 0 if i % five else over; L.append(turn2(rect(-w / 2, r0 + line / 2, w / 2, r1 - line / 2 + o), -i * 2 * PI / n))
    return unary_union(L)
c.add("dial_minute_track", ink(track(16.02, 16.66, .055, .075, .20, 0)), what="sixty minutes between two rings, a heavier bar every five", material="black enamel", process="printed with a silk pad, fired", located="the dial", held="fused to the white enamel", blow=(0, 0, -14), **D)
c.add("dial_minute_dot", ink(circle(.14, 0, 0, 32), bend=False), what="dot outside every fifth minute", material="black enamel", process="printed, fired", located="the dial", held="fused to the white enamel", places=[(*flip(*clock(30 * i, 17.05)), -dome(17.05, 0), 0) for i in range(12)], blow=(0, 0, -14), **D)
c.add("seconds_track", ink(track(3.42, 3.86, .04, .045, .12, 0), SUB, False), what="sixty seconds between two rings", material="black enamel", process="printed, fired", located="the sunk seconds", held="fused to the white enamel", places=sp, blow=(0, 0, -14), **D)
dig = {}
from crew.letters import run
for deg, w in ((0, "60"), (90, "15"), (180, "30"), (270, "45")):
    r = run(w, .82, .10); mid_ = (r[0][1] + r[-1][1]) / 2; X, Y = clock(deg, 2.66 if deg % 180 else 2.86)
    for ch, x, q in r: dig.setdefault(ch, [q, []])[1].append((FOUR[0] + X + x - mid_, FOUR[1] - Y, 0, 0))
for ch, (q, pl) in dig.items():
    b = q.bounds; c.add(f"seconds_figure_{ch}", ink(move2(q, 0, -.41), SUB, False), what="figure of the small seconds", material="black enamel", process="printed, fired", located="the sunk seconds", held="fused to the white enamel", places=pl, blow=(0, 0, -14), **D)

# ---------------------------------------------------------------- dial washer
def washer():
    r0, r1, t = 1.02, 3.05, .030; n, k = 180, 6; V = []; T = []                 # h up; waves fill the room between wheel and copper
    m = (H1 - ZT) / 2; a_ = (H1 + ZT - t) / 2 - .0005; R = np.linspace(r0, r1, k)                                        # half way between them; height of the waves
    for side in (-1, 1):
        for r in R: V += [(r * math.cos(u), r * math.sin(u), m + a_ * math.cos(3 * u) + side * t / 2) for u in np.arange(n) * 2 * PI / n]
    g = lambda s, i, j: (s * k + i) * n + j % n
    for j in range(n):
        for i in range(k - 1): T += [(g(1, i, j), g(1, i + 1, j), g(1, i + 1, j + 1)), (g(1, i, j), g(1, i + 1, j + 1), g(1, i, j + 1)), (g(0, i, j), g(0, i + 1, j + 1), g(0, i + 1, j)), (g(0, i, j), g(0, i, j + 1), g(0, i + 1, j + 1))]
        T += [(g(0, k - 1, j), g(0, k - 1, j + 1), g(1, k - 1, j + 1)), (g(0, k - 1, j), g(1, k - 1, j + 1), g(1, k - 1, j)), (g(0, 0, j), g(1, 0, j + 1), g(0, 0, j + 1)), (g(0, 0, j), g(1, 0, j), g(1, 0, j + 1))]
    return solid(V, T, "brass_plain")
c.add("dial_washer", f(washer()), what="thin waved spring that keeps the hour wheel down on the cannon pinion and takes the shake out of the hour hand", material="brass foil, 0.03", process="stamped from foil, waved by hand", located="pipe of the hour wheel", held="between the hour wheel and the dial", moves="motion_hour", basis="a real part of the watch; size and waves assumed from the room left", blow=(0, 0, -12))

# ---------------------------------------------------------------- hands
def blade(P, H, wall=.035, k=14, bend=None, b=.008):
    """Domed strip along +Y through stations [(y, half width), ...]: flat below, a low upright edge, then a round back."""
    V = []; T = []
    for y, w in P:
        d = H * (1 - math.exp(-1.25 * w / H)); wl = min(wall, w * 1.2); e = min(b, w * .3); S = [(-w + e, 0), (w - e, 0), (w, e)] + [(w * math.cos(u), wl + d * math.sin(u)) for u in np.linspace(0, PI, k)] + [(-w, e)]
        z = bend(y) if bend else 0.; V += [(x, y, h + z) for x, h in S]
    q = k + 4; n = len(P)
    for i in range(n - 1):
        for j in range(q): A, B_, C_, D_ = i * q + j, i * q + (j + 1) % q, (i + 1) * q + (j + 1) % q, (i + 1) * q + j; T += [(A, C_, B_), (A, D_, C_)]
    T += [(0, j, j + 1) for j in range(1, q - 1)] + [((n - 1) * q, (n - 1) * q + j + 1, (n - 1) * q + j) for j in range(1, q - 1)]
    x = np.array(V)[np.array(T)]; vol = np.einsum("ij,ij->i", x[:, 0], np.cross(x[:, 1], x[:, 2])).sum(); return solid(V, T if vol > 0 else np.array(T)[:, ::-1], "steel_blued")
def eye(y0, ro, ri, off, H, wall=.035, n=144, k=16, bend=None, b=.008):
    """The open eye: a round ring at y0 with its hole moved off towards the tip, domed like the rest."""
    V = []; T = []
    for a in np.arange(n) * 2 * PI / n:
        u = np.array([math.cos(a), math.sin(a)]); I = np.array([0, y0 + off]) + ri * u; O = np.array([0, y0]) + ro * u; w = np.linalg.norm(O - I) / 2; d = H * (1 - math.exp(-1.25 * w / H)); e = u * b
        S = [(I + e, 0), (O - e, 0), (O, b)] + [((I + O) / 2 + (O - I) / 2 * math.cos(q), wall + d * math.sin(q)) for q in np.linspace(0, PI, k)] + [(I, b)]
        V += [(p[0], p[1], h + (bend(p[1]) if bend else 0)) for p, h in S]
    q = k + 4
    for i in range(n):
        m = (i + 1) % n
        for j in range(q): A, B_, C_, D_ = i * q + j, i * q + (j + 1) % q, m * q + (j + 1) % q, m * q + j; T += [(A, B_, C_), (A, C_, D_)]
    x = np.array(V)[np.array(T)]; vol = np.einsum("ij,ij->i", x[:, 0], np.cross(x[:, 1], x[:, 2])).sum(); return solid(V, T if vol > 0 else np.array(T)[:, ::-1], "steel_blued")
def boss(r0, r1, H, wall=.05):
    """Round middle of the hand: a flat seat for the rivet, a groove of light, then a domed shoulder."""
    rs = r0 + (r1 - r0) * .34; p = [(r0, 0), (r1 - .01, 0), (r1, .01)] + [(rs + (r1 - rs) * math.cos(t), wall + (H - wall) * math.sin(t)) for t in np.linspace(0, PI / 2, 12)] + [(rs - .012, H - .012), (r0, H - .012)]; return lathe(p, "steel_blued", n=nseg(r1) * 2)
def taper(y0, y1, w0, w1, n=14, flare=0., fl=.5, tip=False):
    y = np.linspace(y0, y1, n) if not tip else np.r_[np.linspace(y0, y1 - w1 * 2, n), y1 - w1 * 2 + w1 * 2 * np.sin(np.linspace(.15, PI / 2 - .12, 7))]
    out = []
    for q in y:
        s = min(1, max(0, (q - y0) / (y1 - y0))); w = w0 + (w1 - w0) * s + flare * math.exp(-(q - y0) / fl)
        if tip and q > y1 - w1 * 2: w = w1 * math.sqrt(max(.01, 1 - ((q - (y1 - w1 * 2)) / (w1 * 2)) ** 2))
        out.append((q, w))
    return out
def hand(r_in, nb, r_boss, L, eye_y, ro, ri, off, w0, w1, wt, H, Hb, bend=None, tail=None, tip=.035):
    p = [boss(r_in, r_boss, Hb)]; a = r_in + .40 * (r_boss - r_in); P = taper(a, eye_y - ro + (ro - ri + off) * .5, w0, w1, 40, flare=w0 * 2.2, fl=r_boss * .27); P = [(y, w + w1 * .9 * math.exp(-(P[-1][0] - y) / (ro * .35))) for y, w in P]; p.append(blade(P, H, bend=bend))
    y1 = eye_y + ro - .5 * (ro - ri - off); Q = taper(y1, L, wt, tip, 24, flare=wt * 1.4, fl=ro * .4, tip=True); p += [eye(eye_y, ro, ri, off, H, bend=bend), blade(Q, H, bend=bend)]
    if tail: p += tail
    return minus(join(p), round_(r_in, -1, 2, nb, "steel_blued"))
def up(s, h): return s.translate((0, 0, h))
PRESS = .003; SEC = 36.; MIN = 9 + SEC / 60; HOUR = 10 + MIN / 60; ang = lambda deg: math.radians(deg)
hour_h, min_h, sec_h = 3.10, 3.72, 2.64
bow = lambda y: -.42 * max(0., (y - 8.6) / 7.) ** 2                                               # the long hand is bent down at its end, to stand near the track
HH = hand(1.24, nseg(1.52) * 2, 1.92, 11.6, 8.05, .98, .60, .17, .17, .13, .17, .11, .17)
MH = hand(.80, nseg(1.02) * 2, 1.30, 15.95, 11.75, .78, .47, .14, .135, .10, .13, .10, .16, bend=bow, tip=.03)
tail = [blade([(-y, w) for y, w in taper(.30, 1.18, .10, .055, 8)][::-1], .06, wall=.02), lathe([(0, 0), (.20, 0), (.21, .01)] + [(.21 * math.cos(t), .02 + .07 * math.sin(t)) for t in np.linspace(0, PI / 2, 9)], "steel_blued", 0, -1.30, 64)]
SH = hand(.26, 96, .47, 3.40, 2.42, .30, .175, .05, .05, .036, .045, .06, .10, tail=tail, tip=.014)
W3 = dict(material="steel", process="sawn out, domed and polished by hand, blued over a flame at 300 C")
c.add("hour_hand", f(up(HH, hour_h)), what="shows the hour", located="its bush", held="riveted on its bush", moves="motion_hour", places=[(0, 0, 0, ang(HOUR * 30))], blow=(0, 0, -18), **W3, **D)
c.add("minute_hand", f(up(MH, min_h)), what="shows the minute", located="its bush", held="riveted on its bush", moves="motion_cannon", places=[(0, 0, 0, ang(MIN * 6))], blow=(0, 0, -21), **W3, **D)
c.add("seconds_hand", f(up(SH, sec_h)), what="shows the second", located="its pipe", held="riveted on its pipe", moves="fourth", places=[(*FOUR, 0, ang(SEC * 6))], blow=(0, 0, -17), **W3, **D)
def bush(r, neck, fl, lip, h0, hb, ht, h1, c0=.03, mat="brass_plain"):
    """Turned pipe of a hand: press bore r, flange fl under the blade (hb), neck through it, rivet lip over it (ht), collar up to h1."""
    p = [(r + c0, h0), (fl - .05, h0 + .012), (fl, h0 + .05), (fl, hb - .012), (fl - .012, hb), (neck, hb), (neck, ht), (lip, ht), (lip + .01, ht + .015), (lip - .02, ht + .04), (lip - .075, ht + .055), (neck - .08, h1 - .03), (neck - .11, h1), (r + .03, h1), (r, h1 - .03), (r, h0 + c0)]
    P = "gold"; return lathe(p, mats=[mat, P, mat, P, mat, mat, mat, P, P, P, mat, P, P, P, mat, P], n=nseg(fl) * 2)
c.add("hour_hand_bush", f(bush(RT - PRESS, 1.24, 1.52, 1.36, 2.985, hour_h, hour_h + .158, 3.47)), what="grips the pipe of the hour wheel", material="brass", process="turned, bored 0.003 small", located="pipe of the hour wheel", held="pressed on the pipe", moves="motion_hour", places=[(0, 0, 0, ang(HOUR * 30))], blow=(0, 0, -18), **D)
c.add("minute_hand_bush", f(bush(RN - PRESS, .80, 1.02, .90, 3.60, min_h, min_h + .148, 3.965, .02)), what="grips the nose of the cannon pinion", material="brass", process="turned, bored 0.003 small", located="shoulder and nose of the cannon pinion", held="pressed on the nose", moves="motion_cannon", places=[(0, 0, 0, ang(MIN * 6))], blow=(0, 0, -21), **D)
def spipe():
    h0, h1 = 2.40, 2.885; r = lambda h: reach("fourth_pinion", -min(h, 2.83), *FOUR)[0][1] - .0015; ht = sec_h + .088
    return lathe([(r(h0) + .03, h0), (.22, h0), (.235, h0 + .015), (.235, sec_h - .08), (.40, sec_h - .06), (.41, sec_h - .05), (.41, sec_h - .008), (.40, sec_h), (.26, sec_h), (.26, ht), (.315, ht), (.32, ht + .01), (.30, ht + .03), (.25, ht + .045), (.235, h1 - .03), (.21, h1), (r(h1) + .015, h1), (r(h1), h1 - .015), (r(h0), h0 + .03)], mats=["steel_black_polished"] * 16 + ["steel_plain"] * 3, n=96)
c.add("seconds_hand_tube", f(spipe()), what="grips the long pivot of the fourth wheel", material="steel", process="turned, bored 0.0015 small, polished", located="pivot of the fourth pinion", held="pressed on the pivot", moves="fourth", places=[(*FOUR, 0, ang(SEC * 6))], blow=(0, 0, -17), **D)

if __name__ == "__main__":
    print("figures stand", round(near, 3), "clear of the sunk seconds")
    c.save(allow=[("hour_hand_bush", "hour_wheel_tube"), ("minute_hand_bush", "cannon_pinion")])
