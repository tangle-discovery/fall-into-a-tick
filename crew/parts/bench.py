"""The bench the watch stands on: a movement holder with the movement seated in it back up, and the tools of the trade round it, true size.
Holder frame = movement frame. The rim of the plate rests on a ledge at the plate's own dial side, dial and hands hang free in the well. Front of the bench is -y."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from crew.kit import *

C = Crew("bench"); NONE = "not part of the 6497-1: a bench tool. "
_p = [np.hypot(*np.array(outline("main_plate", z).exterior.coords).T).max() for z in (-2.0, -1.0)]
RIM = _p[0]; BAND = _p[1]; ZD = ref("main_plate").bounding_box()[2]          # flange radius 18.62, case band radius 18.3, dial side of the plate
BORE = BAND + .06; SEAT2 = BAND - .8; WEB = -5.15                              # the dial (18.3) hangs free in the first bore; second seat 17.5; floor of the well, below the hands
MAT = -18.0                                                                   # top of the leather, everything stands on it


# ---------------------------------------------------------------- small helpers
def skin(rings, mat, mats=None):
    """Closed solid through rings of points (k x n x 3), each ring star shaped about its own middle. mats: one per step along the length."""
    R = np.asarray(rings, float); k, n = R.shape[:2]; V = np.concatenate([R.reshape(-1, 3), R[0].mean(0)[None], R[-1].mean(0)[None]]); i = np.arange(n); j = (i + 1) % n; T = []; M = []
    for q in range(k - 1): a, b, c, d = q * n + i, q * n + j, (q + 1) * n + j, (q + 1) * n + i; T += [np.c_[a, b, c], np.c_[a, c, d]]; M += [(mats[q] if mats else mat)] * (2 * n)
    T += [np.c_[np.full(n, k * n), j, i], np.c_[np.full(n, k * n + 1), (k - 1) * n + i, (k - 1) * n + j]]; M += [mats[0] if mats else mat] * n + [mats[-1] if mats else mat] * n; T = np.concatenate(T); X = V[T]
    if np.einsum("ij,ij->i", X[:, 0], np.cross(X[:, 1], X[:, 2])).sum() < 0: T = T[:, ::-1]
    return solid(V, T, M)


def star(r, n, d, m=8):
    """Outline of a straight knurl: n rounded ribs, d deep, crest at r."""
    a = np.arange(n * m) * 2 * PI / (n * m); return np.c_[np.cos(a), np.sin(a)] * (r - d * (1 - np.abs(np.cos(n * a / 2)) ** .8))[:, None]


def knurl(r, z0, z1, n, d, lay=0., mat="nickel_plain", c=None, m=8):
    """Knurled band about z with a chamfer at both ends. lay: helix angle in degrees, two crossed rollers cut diamonds; 0 is a straight knurl."""
    c = c or 1.6 * d; S = star(r, n, d, m); H = z1 - z0
    def roll(s):
        k = max(2, int(H / .7)) if lay else 2; z = np.linspace(z0, z1, k); t = s * np.tan(math.radians(lay)) * (z - z0) / r
        return skin([np.c_[S[:, 0] * math.cos(q) - S[:, 1] * math.sin(q), S[:, 0] * math.sin(q) + S[:, 1] * math.cos(q), np.full(len(S), h)] for q, h in zip(t, z)], mat)
    s = roll(1) ^ roll(-1) if lay else roll(1); return s ^ lathe([(0, z0), (r - c, z0), (r + .001, z0 + c), (r + .001, z1 - c), (r - c, z1), (0, z1)], mat)


def to_y(s): return s.rotate((-90, 0, 0))                                     # z becomes +y
def pts(s): return np.array(s.to_mesh64().vert_properties)[:, :3]
def centre(s):
    v, t, _ = faces(s); X = v[t]; w = np.einsum("ij,ij->i", X[:, 0], np.cross(X[:, 1], X[:, 2])); return (X.sum(1) * w[:, None]).sum(0) / (4 * w.sum())


def lie(parts, z=MAT, gap=.003):
    """Pitch of a long tool lying along x: the two lowest points on both sides of its weight touch the table. Returns the parts laid down, tail and all."""
    P = np.concatenate([pts(s) for s in parts]); W = np.array([s.volume() for s in parts]); g = (np.array([centre(s)[0] for s in parts]) * W).sum() / W.sum(); q = P[:, [0, 2]]; q = q[np.lexsort((q[:, 1], q[:, 0]))]; h = []
    for p in q:
        while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0: h.pop()
        h.append(p)
    a, b = next((a, b) for a, b in zip(h[:-1], h[1:]) if a[0] <= g <= b[0]); t = math.atan2(b[1] - a[1], b[0] - a[0]); out = [s.rotate((0, math.degrees(t), 0)) for s in parts]
    low = min(s.bounding_box()[2] for s in out); return [s.translate((0, 0, z + gap - low)) for s in out]


# ---------------------------------------------------------------- the holder
ZT = -1.55; HJ = 13.8; ZB = ZT - HJ; ZM = (ZT + ZB) / 2                      # jaw top, height, bottom, and the middle where pins and screw run
RO = 24.8; WX = 15.5; PX = 12.0; RP = 1.25; RS = 1.5; PITCH = .5; YB = 7.0; YH = -24.25; YE = 26.8; BT = ZB - .05; BB = BT - 2.0; HALF = math.radians(54)
DARK = "steel_blackened"; WORN = "steel_plain"                              # blackened steel, rubbed bright on its edges


def sector(P, mats, half, b, end, worn):
    """Turned profile [(r, z), ...] over an arc of +-half about +y, with a bevel b round both sawn ends."""
    P = np.array(P, float)
    if np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]) < 0: P = P[::-1]; k = len(P); mats = [mats[(k - 2 - i) % k] for i in range(k)]
    from crew.kit import _inset
    Q = _inset(P, b); m = int(nseg(P[:, 0].max()) * half / PI) + 1; d = b / P[:, 0].mean(); A = np.r_[-half, np.linspace(-half + d, half - d, m), half]; n = len(P); V = []; T = []; M = []
    for i, t in enumerate(A):
        q = Q if i in (0, len(A) - 1) else P; V.append(np.c_[-q[:, 0] * math.sin(t), q[:, 0] * math.cos(t), q[:, 1]])
    for i in range(len(A) - 1):
        for j in range(n): w = (j + 1) % n; T += [(i * n + j, i * n + w, (i + 1) * n + w), (i * n + j, (i + 1) * n + w, (i + 1) * n + j)]; M += [worn if i in (0, len(A) - 2) else mats[j]] * 2
    c = m3.triangulate([Q], allow_convex=False); e = (len(A) - 1) * n
    for t in c: T += [tuple(t[::-1]), tuple(e + np.array(t))]; M += [end] * 2
    V = np.concatenate(V); T = np.array(T); X = V[T]
    if np.einsum("ij,ij->i", X[:, 0], np.cross(X[:, 1], X[:, 2])).sum() < 0: T = T[:, ::-1]
    return solid(V, T, M)


# outline of a jaw, from the mouth of the seat outward, down the back and up the seats again. d dark, w worn edge
JAW = [((RIM + .16, ZT), "d"), ((20.3, ZT - .13), "w"), ((20.5, ZT - .33), "d"), ((20.5, ZT - .95), "d"), ((20.65, ZT - 1.10), "d"), ((22.35, ZT - 1.32), "w"), ((22.55, ZT - 1.52), "d"), ((22.55, ZT - 2.20), "d"), ((22.7, ZT - 2.35), "d"), ((24.5, ZT - 2.75), "w"), ((RO, ZT - 3.05), "d"),
       ((RO, ZB + .3), "w"), ((RO - .3, ZB), "d"), ((16.3, ZB), "w"), ((16.1, ZB + .2), "d"), ((16.1, ZB + 1.0), "d"), ((15.4, ZB + 1.0), "w"), ((15.3, ZB + 1.1), "d"), ((15.3, ZB + 2.0), "d"), ((14.65, ZB + 2.0), "w"), ((14.5, ZB + 2.15), "d"),
       ((14.5, WEB - .15), "w"), ((14.65, WEB), "d"), ((SEAT2, WEB), "d"), ((SEAT2, ZD - 1.25), "w"), ((SEAT2 + .1, ZD - 1.15), "d"), ((BORE, ZD - 1.15), "d"), ((BORE, ZD - .042), "w"), ((BORE + .04, ZD - .002), "d"), ((RIM + .002, ZD - .002), "d"), ((RIM + .002, ZT - .16), "w")]


def jaw(tapped):
    s = sector([p for p, _ in JAW], [DARK if m == "d" else WORN for _, m in JAW], HALF, .16, DARK, WORN)
    for x in (-PX, PX): s -= to_y(join(cyl(RP + .01, 0, 40, "steel_plain"), cone(RP + .20, RP, 21.50, 21.75, WORN))).translate((x, 0, ZM))
    if tapped: s = minus(s, to_y(thread(RS + .03, PITCH, -YE - 1, -9.8, "steel_thread").rotate((180, 0, 0))).translate((0, 0, ZM)), to_y(cone(RS, RS + .4, RO - .38, RO + .02, WORN)).translate((0, 0, ZM)))
    else: s = minus(s, to_y(cyl(RS + .10, 0, 40, "steel_plain")).translate((0, 0, ZM)), to_y(cyl(4.6, -YH, 40, "steel_plain")).translate((0, 0, ZM)))
    s -= to_y(cyl(2.75, 0, 16.2, "steel_plain")).translate((0, 0, ZM)); return s


JB = NONE + "Bars, pins and screw read from a photograph of a 6497 in its holder; seats from the measured plate; the turned steps and the black finish are ours"
far = jaw(True); near = turn(jaw(False), PI)
word = prism(letters("36.6", .75), 0, 40, mat="steel_plain").transform([[1, 0, 0, -8.2], [0, 0, -1, 0], [0, 1, 0, -6.1]]); near -= word ^ tube(RO - .05, RO + 2, -9, -4, "steel_plain")          # on the side wall, read from the front
C.add("holder_mark", word ^ tube(RO - .042, RO - .015, -9, -4, "engraving_ink") ^ cyl(40, -9, -4, "engraving_ink"), "size of the seat in mm, twice 18.3", "black engraving lacquer", "filled and wiped flush", "engraved letters on the side wall of the front jaw", "sticks in the cut", basis=NONE + "ours", blow=(0, -14, 0))
C.parts["holder_mark"]["s"] = paint(C.parts["holder_mark"]["s"], "engraving_ink")
C.add("holder_jaw", far, "holds the rim of the plate on a ledge and presses it sideways; tapped for the clamp screw. The other face has seats for smaller movements", "blackened steel", "turned as a ring, sawn in two, bored, blackened", "slides on the two guide pins", "clamp screw pulls it in, spring pushes it out", basis=JB, blow=(0, 14, 0))
C.add("holder_jaw_front", near, "the second jaw: clear hole for the screw, flat for its shoulder", "blackened steel", "turned as a ring, sawn in two, bored, blackened", "slides on the two guide pins", "shoulder of the clamp screw", basis=JB, blow=(0, -14, 0))

base = lathe([(0, BB), (24.9, BB), (25.3, BB + .4), (25.3, BT - .75), (25.1, BT - .55), (24.7, BT - .55), (24.7, BT - .2), (24.5, BT), (0, BT)], mats=[DARK, WORN, DARK, WORN, DARK, DARK, WORN, DARK, DARK])
block = prism(soften(circle(20.5).intersection(rect(-WX, -YB, WX, YB)), 0, .7), BT - .2, WEB - .1, .2, 0, DARK, bevel=WORN); body = base + block
for x in (-PX, PX): body -= to_y(cyl(RP + .0005, -40, 40, "steel_plain")).translate((x, 0, ZM))
body = minus(body, to_y(cyl(RS + .15, -40, 40, "steel_plain")).translate((0, 0, ZM)), to_y(cyl(2.75, -40, -YB + 1.6, "steel_plain")).translate((0, 0, ZM)), to_y(cyl(2.75, YB - 1.6, 40, "steel_plain")).translate((0, 0, ZM)))
FT = [(21.5 * math.cos(a), 21.5 * math.sin(a), 0, a) for a in (PI / 4 + np.arange(4) * PI / 2)]
for x, y, _, _ in FT: body -= cyl(2.5005, BB - 1, BB + .9, "steel_plain", x, y)
C.add("movement_holder", body, "carries pins, jaws and screw; its disc stands on the bench and its middle block is the floor of the well under dial and hands", "blackened steel", "turned disc and milled block, one piece", "stands on four feet", "its own weight", basis=NONE + "The round base is ours: the photographed holder is two bars, pins and screw only", blow=(0, 0, -10))
C.add("holder_foot", lathe([(0, MAT + .002), (1.9, MAT + .002), (2.5, MAT + .35), (2.5, BB + .75), (2.35, BB + .9 - .001), (0, BB + .9 - .001)], "rubber"), "keeps the holder from sliding on the leather", "black rubber", "punched from sheet", "blind hole in the base", "pressed in", places=FT, basis=NONE + "ours", blow=(0, 0, -14))
pin = lathe([(0, -23), (RP - .3, -23), (RP, -22.7), (RP, 22.7), (RP - .3, 23), (0, 23)], mats=["steel_plain", "bevel_polished", "steel_plain", "bevel_polished", "steel_plain", "steel_plain"])
C.add("holder_guide_pin", to_y(pin), "keeps the two jaws in line while they slide", "hardened steel", "centreless ground", "reamed hole through the block", "pressed in the block", places=[(-PX, 0, ZM), (PX, 0, ZM)], basis=NONE + "diameter near 2 to 2.5 mm read from a photograph", blow=(0, 0, 0))
RH = 4.4; y0 = YH; grip = knurl(RH, y0 - 11.0, y0 - 2.6, 36, .36, 30, "brass_plain", m=4)
head = lathe([(0, y0 - 12.0), (1.6, y0 - 12.0), (2.2, y0 - 11.7), (3.1, y0 - 11.7), (3.5, y0 - 11.3), (3.5, y0 - 10.8), (3.5, y0 - 2.8), (3.3, y0 - 2.4), (2.6, y0 - 2.0), (2.6, y0 - 1.0), (3.6, y0 - .8), (3.8, y0 - .6), (3.8, y0 - .2), (3.6, y0 - .002), (0, y0 - .002)], "brass_plain")
shank = join(head, grip, cyl(RS - .02, y0 - .5, 12.0, "brass_plain"), thread(RS, PITCH, -YE, -11.5, end=.35, mat="brass_plain").rotate((180, 0, 0)))
C.add("holder_screw", to_y(shank), "pulls the jaws together on the rim of the movement", "brass", "turned, head knurled with two crossed rollers, thread M3 x 0.5 cut", "clear hole of the front jaw and block", "thread in the other jaw", places=[(0, 0, ZM)], basis=NONE + "thread near 2.8 mm and diamond knurl read from a photograph", blow=(0, -26, 0))
def coil(r, w, z0, z1, turns, n=36):
    a, b = z0 + .004, z1 - .004; z0 -= .35 * w; z1 += .35 * w                      # wound a little long, then ground flat on both ends
    k = int((turns + 2) * n) + 1; t = np.linspace(0, turns + 2, k); z = np.interp(t, [0, 1, turns + 1, turns + 2], [z0 + w, z0 + 3.05 * w, z1 - 3.05 * w, z1 - w]); s = wire(np.c_[r * np.cos(t * 2 * PI), r * np.sin(t * 2 * PI), z], w, "spring_steel", 12); return s ^ cyl(r + 2 * w, a, b, "spring_steel")
C.add("holder_spring", to_y(coil(2.15, .22, YB - 1.6, 16.2, 9)), "pushes the jaw out when the screw is loosened", "spring steel", "wound wire, ends closed and ground flat", "round the clamp screw, in a sink of block and jaw", "pressed between block and jaw", places=[(0, 0, ZM), (0, 0, ZM, PI)], basis=NONE + "ours", blow=(0, 6, 0))


# ---------------------------------------------------------------- tools
def put(names, solids, x, y, a, words, tilt=0):
    for n, s, w in zip(names, solids, words): C.add(n, s, *w[:5], places=[(x, y, 0, a)], basis=NONE + (w[5] if len(w) > 5 else "Usual size of the tool, from general knowledge"), blow=(0, 0, 8))


# tweezers, lying on their edges: length along x, tips at x = 0
LT = 112.0; sx = np.r_[np.linspace(0, 6, 13), np.linspace(7, LT, 70)]
def smooth(x, X, Y):
    from scipy.interpolate import PchipInterpolator; return PchipInterpolator(X, Y)(x)
yi = smooth(sx, [0, 8, 28, 52, 80, 100, LT], [3.6, 4.1, 5.2, 5.0, 2.7, .9, .9]); th = smooth(sx, [0, 2, 10, 30, 60, 100, LT], [.10, .22, .60, 1.05, 1.15, 1.35, 1.35]); wd = smooth(sx, [0, 2, 10, 22, 45, 70, 100, LT], [.10, .42, 1.6, 4.2, 8.8, 9.4, 8.2, 7.6]) / 2
def leaf(sg):
    R = []
    for x, y, t, w in zip(sx, yi, th, wd): c = min(.22 * t, .25 * w); R.append([(x, sg * a, b) for a, b in [(y, -w + c), (y + c, -w), (y + t - c, -w), (y + t, -w + c), (y + t + .04 * t, 0), (y + t, w - c), (y + t - c, w), (y + c, w), (y, w - c), (y, 0)]])
    return skin(R, "steel_grained")
la, lb = leaf(1), leaf(-1); rivs = [to_y(cyl(.9, -2.6, 2.6, "steel_plain", top=.0)).translate((x, 0, 0)) for x in (101.5, 108.5)]
hole = [to_y(cyl(.9005, -6, 6, "steel_plain")).translate((x, 0, 0)) for x in (101.5, 108.5)]; env = [(1, la), (-1, lb)]
spacer = minus(prism(rect(99.5, -.899, LT, .899), -3.7, 3.7, .15, .15, "steel_grained"), hole); la = minus(la, hole); lb = minus(lb, hole)
mark = prism(letters("3C  INOX", 2.0), -1, 12, mat="steel_plain").transform([[-1, 0, 0, 86.0], [0, 0, 1, 0], [0, 1, 0, 0]]); down = lambda d: la.translate((0, -d, 0))
etch = mark ^ minus(down(.012), down(.04)); etch = paint(etch, "engraving_ink"); la -= mark ^ minus(la, down(.04)); rivs = [r ^ to_y(cyl(1, -2.27, 2.27, "steel_plain")).translate((x, 0, 0)) for r, x in zip(rivs, (101.5, 108.5))]
W = ("fine steel", "forged strip, ground to 0.1 at the point, grained lengthwise", "against the spacer", "two rivets")
put(["tweezers_leaf_1", "tweezers_leaf_2", "tweezers_spacer", "tweezers_rivet_1", "tweezers_rivet_2", "tweezers_mark"], lie([la, lb, spacer] + rivs + [etch]), 47, -51, math.radians(71), [("one arm: grips screws and wheels", *W), ("the other arm", *W), ("sets the gap of the arms", "steel", "milled strip", "between the arms", "two rivets"), ("joins the arms", "steel", "turned pin", "reamed hole", "riveted and filed flush"), ("joins the arms", "steel", "turned pin", "reamed hole", "riveted and filed flush"), ("shape number of the points and the steel", "black oxide of the etch", "etched", "sunk letters of the arm", "part of the surface")])


def wheel(R, y, z): return cyl(R, -9, 9, "steel_circular").rotate((0, 90, 0)).translate((0, y, z))        # the grinding wheel that hollows a blade


# screwdriver, blade end at x = 0. Black ring marks a 1.0 mm blade
def driver(w, ink="engraving_ink"):
    r = w / 2; n = 15.0; blade = cyl(r, 0, n + 11, "steel_plain", top=.1)
    for s in (-1, 1): blade -= wheel(6, s * (6 + .085 * w), .7 * w)
    P = [(0, n), (1.35, n), (1.7, n + .35), (1.7, n + 5.0), (1.8, n + 5.1)] + list(zip(smooth(np.linspace(5.4, 10.4, 14), [5.4, 7.6, 10.4], [1.82, 2.2, 2.5]), n + np.linspace(5.4, 10.4, 14))) + [(2.5, n + 11.6), (2.3, n + 11.9), (2.3, n + 41.6), (2.5, n + 41.9), (2.5, n + 46), (2.1, n + 46.2), (2.1, n + 48.2), (2.5, n + 48.4), (2.5, n + 60), (2.1, n + 60.6), (1.5, n + 60.6), (0, n + 60.6)]
    body = join(lathe(P, "nickel_plain"), knurl(2.75, n + 12, n + 41.5, 38, .20, 0, "nickel_plain")); body = minus(body, cyl(r + .01, n - 1, n + 11.01, "steel_plain"), cyl(.55, n + 56, n + 62, "steel_plain"))
    ring_ = tube(2.1005, 2.46, n + 46.21, n + 48.19, ink, c=.05)
    grub = thread(.5, .2, 0, 1.0, end=.1) - prism(rect(-1, -.09, 1, .09), .7, 2, mat="steel_plain"); gh = thread(.525, .2, -.4, 3, end=.01) + cyl(.45, -1, 3, "steel_thread")
    q = n + 3; body -= gh.translate((0, 0, r - .02)).rotate((0, 90, 0)).translate((0, 0, q)); grub = grub.translate((0, 0, r - .02)).rotate((0, 90, 0)).translate((0, 0, q)); blade -= bar(r - .02, 2, -1, 1, q - 1, q + 1, "steel_plain")
    z = n + 60.62; hd = lathe([(1.1, z), (3.0, z), (4.6, z + 1.4), (4.9, z + 1.8), (4.9, z + 3.4), (4.5, z + 3.8), (4.1, z + 3.8), (2.6, z + 3.2), (2.3, z + 3.1), (2.3, z + 2.2), (1.1, z + 2.2)], "nickel_plain")
    ax = join(cyl(1.05, z - .02, z + 2.25, "steel_plain"), cyl(2.0, z + 2.23, z + 2.95, "steel_plain", top=.12), cyl(.5, z - 3.5, z, "steel_thread")); return [t.rotate((0, 0, 152)).rotate((0, 90, 0)) for t in (blade, body, ring_, grub, hd, ax)]                    # as it was put down: set screw up and to one side
SW = [("turns screws: blade 1.0 wide", "hardened steel", "drawn wire, end ground hollow on a wheel", "bore of the handle", "set screw on its flat"), ("the grip, turned between finger and thumb", "nickel plated brass", "turned and knurled", "in the hand", "loose tool"), ("black for a 1.0 blade: tells the size at a glance", "lacquer", "filled groove, turned flush", "groove in the handle", "baked on"), ("holds the blade, so that it can be changed", "steel", "turned, M1 thread", "tapped hole in the nose", "thread"), ("stands still under the finger while the handle turns", "nickel plated brass", "turned, hollow for the fingertip", "on its axle", "head of the axle"), ("axle of the head", "steel", "turned", "end of the handle", "screwed in")]
RX, RY, RA, GD = -60, 12, math.radians(12), 4.5                               # the tool rest: place, angle, height of the groove floor over the mat
def on_rest(parts, d, r, tail, rt, s):
    """Tool along x with its point in the air: lies in groove s of the rest at distance d from the point, tail on the mat. Returns parts and place."""
    t = .05
    for _ in range(20): t = math.asin((GD + r / math.cos(t) - rt * math.cos(t)) / (tail - d - 6))
    H = GD + r / math.cos(t) + (d + 6) * math.sin(t) + .012; ux, uy = math.cos(RA), math.sin(RA); a = RA - PI / 2; return [q.rotate((0, math.degrees(t), 0)).translate((0, 0, MAT + H)) for q in parts], RX + s * ux - d * math.cos(a), RY + s * uy - d * math.sin(a), a
q, x, y, a = on_rest(driver(1.0), 33, 2.75, 79.0, 4.9, 8); put([f"screwdriver_{q}" for q in "blade handle ring set_screw head axle".split()], q, x, y, a, SW)

# oiler: tip at x = 0
n = 24.0; tip = skin([[(x, y * a, z * b) for y, z in np.c_[np.cos(np.arange(20) * PI / 10), np.sin(np.arange(20) * PI / 10)]] for x, a, b in [(0, .05, .03), (.08, .13, .035), (.3, .20, .04), (.9, .19, .045), (1.3, .13, .08), (1.8, .12, .12), (8, .22, .22), (16, .40, .40), (n + 8, .40, .40)]], "steel_blued")
P = [(0, 0), (.7, 0), (1.0, .4), (1.4, 3), (1.4, 5), (1.15, 5.4), (1.15, 6.2), (1.7, 7), (2.1, 9), (2.1, 23), (1.8, 24), (1.8, 25)] + list(zip(smooth(np.linspace(25.4, 67, 30), [25.4, 28, 45, 60, 67], [1.95, 2.2, 1.95, 1.45, 1.35]), np.linspace(25.4, 67, 30))) + [(1.4, 68), (1.9, 69), (1.9, 70), (1.2, 71.2), (0, 71.2)]
grip = minus(join(lathe(P, "brass_plain"), knurl(2.3, 9.5, 22.5, 26, .2, 0, "brass_plain")), cyl(.405, -1, 8.01, "brass_plain")).rotate((0, 90, 0)).translate((n, 0, 0))
drop = skin([[(-.07 + .36 * (1 - math.cos(t)), .25 * math.sin(t) ** .8 * math.cos(q), (.13 + .07 * (q > PI)) * math.sin(t) ** .8 * math.sin(q)) for q in np.arange(32) * PI / 16] for t in np.linspace(.12, PI - .12, 24)], "oil") - tip
q, x, y, a = on_rest([tip, grip, drop], 40, 2.3, n + 70, 1.9, -8)
put(["oiler_tip", "oiler_handle", "oiler_drop"], q, x, y, a, [("takes up one drop and sets it in the oil sink of a jewel", "blued steel", "drawn wire, end hammered to a spade", "bore of the handle", "pressed in"), ("the grip", "brass", "turned, straight knurl", "in the hand and on the tool rest", "loose tool"), ("one drop for one jewel", "watch oil", "taken from the cup", "on the spade of the tip", "surface tension")])

# tool rest
rest = prism(rect(-19, -6, 19, 6), MAT + .003, MAT + 7.0, .8, .4, "wood", bevel="wood", rounded=3)
for u, r in ((8, 3.05), (-8, 2.6)): rest -= join(cyl(r, -20, 20, "wood"), bar(-r, r, 0, 9, -20, 20, "wood")).rotate((90, 0, 0)).translate((u, 0, MAT + GD + r))
for u, r in ((-3.2, .3), (-1.6, .4), (.2, .55), (2.3, .75), (13.2, 1.0), (16, 1.3), (-13.2, 1.0), (-16, 1.3)): rest -= join(cyl(r, MAT + 7 - 3.2, MAT + 9, "wood", u), cone(r, r + .5, MAT + 7 - .18, MAT + 7.32, "wood", u))
C.add("tool_rest", rest, "keeps points and blades off the bench; the small holes hold parts by their pivots", "walnut", "sawn, planed, grooves and holes cut", "stands on the mat", "its own weight", places=[(RX, RY, 0, RA)], basis=NONE + "ours", blow=(0, 0, 6))

# oil cup
Z = MAT + .003; CP = (0, 47, 0)
C.add("oil_cup_base", minus(join(lathe([(0, Z), (9.2, Z), (9.6, Z + .4), (9.6, Z + 1.4), (8.4, Z + 2.2), (8.4, Z + 6.6), (8.0, Z + 7.0), (0, Z + 7.0)], "brass_circular"), knurl(8.8, Z + 2.8, Z + 6.0, 90, .22, 0, "brass_plain")), cyl(7.2, Z + 2.5, Z + 9, "brass_plain")), "holds the glass and keeps it from tipping", "brass", "turned and knurled", "stands on the mat", "its own weight", places=[CP], basis=NONE + "Usual form of an oil cup", blow=(0, 0, 4))
a = np.linspace(0, 1.15, 16); Ro = 5.6; zc = Z + 9.6
cup = lathe([(0, Z + 2.503), (6.9, Z + 2.503), (7.19, Z + 2.8), (7.19, Z + 7.6), (6.7, Z + 8.1), (Ro * math.sin(1.15) + .25, Z + 8.1)] + [(Ro * math.sin(t), zc - Ro * math.cos(t)) for t in a[::-1]], "glass"); C.add("oil_cup", cup, "holds a day's oil, clean", "glass", "pressed, hollow ground and polished", "sink of the brass base", "its own weight", places=[CP], basis=NONE + "Usual form of an oil cup", blow=(0, 0, 8))
a = np.linspace(0, 1.15, 16)[:11]; zo = zc - Ro * math.cos(a[-1]); C.add("oil_cup_oil", lathe([((Ro - .003) * math.sin(t), zc - (Ro - .003) * math.cos(t)) for t in a] + [((Ro - .003) * math.sin(a[-1]) - .35, zo - .16), (1.5, zo - .2), (0, zo - .2)], "oil", n=nseg(7.19)), "the oil for the train and balance jewels", "watch oil", "poured", "hollow of the cup", "gravity", places=[CP], basis=NONE + "ours", blow=(0, 0, 10))
lid = lathe([(8.0, Z), (8.9, Z), (9.1, Z + .2), (9.1, Z + 1.6), (8.6, Z + 2.4), (6, Z + 3.2), (2.2, Z + 3.7), (1.3, Z + 4.2), (1.3, Z + 4.8), (2.0, Z + 5.4), (2.3, Z + 6.2), (1.9, Z + 7.0), (1.0, Z + 7.4), (0, Z + 7.5), (0, Z + 2.9), (5.5, Z + 2.5), (7.7, Z + 1.7), (8.0, Z + 1.4)], "brass_circular")
C.add("oil_cup_lid", lid, "keeps dust out of the oil", "brass", "turned", "lies beside the cup; its skirt fits the rim of the base", "its own weight", places=[(16.5, 36.5, 0)], basis=NONE + "Usual form of an oil cup", blow=(0, 0, 6))

# watch glass used as a dish, with spare parts in it
RD = 34.0; TD = 1.6; aD = math.asin(17 / RD); f = 7.0; af = math.asin(f / (RD + TD)); zi = Z + (RD + TD) * math.cos(af)          # centre of the sphere
floor = lambda x, y: zi - np.sqrt(RD ** 2 - x ** 2 - y ** 2)
t0 = np.linspace(af, aD, 14); t1 = np.linspace(aD, 0, 18); dish = lathe([(0, Z), (f, Z)] + [((RD + TD) * math.sin(t), zi - (RD + TD) * math.cos(t)) for t in t0[1:]] + [((RD + TD / 2) * math.sin(aD) + TD / 2 * math.sin(q) * math.sin(aD) + TD / 2 * math.cos(q) * math.cos(aD), zi - (RD + TD / 2) * math.cos(aD) - TD / 2 * math.sin(q) * math.cos(aD) + TD / 2 * math.cos(q) * math.sin(aD)) for q in np.linspace(PI / 2, -PI / 2, 11)[1:-1]] + [(RD * math.sin(t), zi - RD * math.cos(t)) for t in t1], "glass"); DX, DY = -30, 44
C.add("dish", dish, "keeps small spare parts together", "glass", "a watch glass turned over, foot ground flat", "stands on the mat", "its own weight", places=[(DX, DY, 0)], basis=NONE + "Usual size", blow=(0, 0, 4))
def drop_in(s, x, y): s = s.translate((x, y, 0)); p = pts(s); return s.translate((0, 0, float((floor(p[:, 0], p[:, 1]) - p[:, 2]).max()) + .002))
st = ref("balance_staff", "steel_black_polished"); bb = st.bounding_box(); st = st.translate((-(bb[0] + bb[3]) / 2, -(bb[1] + bb[4]) / 2, 0)).rotate((0, 90, 25))
C.add("spare_balance_staff", drop_in(st, -1.5, 2.6), "a new staff, ready to go in", "hardened steel", "turned, pivots burnished", "lies in the dish", "its own weight", places=[(DX, DY, 0)], basis="the measured balance staff", blow=(0, 0, 9))
sc = screw(1.075, .55, .5, 2.6, .15); C.add("spare_bridge_screw", drop_in(sc.rotate((0, 97, 200)), 3.2, 1.4), "a spare bridge screw", "blued steel", "turned, slot sawn, polished, blued", "lies in the dish", "its own weight", places=[(DX, DY, 0)], basis="head 2.15 measured on a 6498", blow=(0, 0, 9))
C.add("spare_bridge_screw_2", drop_in(sc.rotate((180, 0, 40)), .6, -3.2), "a second spare bridge screw, standing on its head", "blued steel", "turned, slot sawn, polished, blued", "stands in the dish", "its own weight", places=[(DX, DY, 0)], basis="head 2.15 measured on a 6498", blow=(0, 0, 9))
C.add("spare_jewel", drop_in(jewel(1.0, .2, 0, .5, .65, .22), -4.2, -1.4), "a spare train jewel", "ruby", "grown, drilled, turned and polished", "lies in the dish", "its own weight", places=[(DX, DY, 0)], basis="flat of 1.97 measured on a 6498", blow=(0, 0, 9))

# eye glass (loupe): axis x, lens end at x = 0
RL = 12.2; FL = 42.0; x0 = 1.2; EL = 1.6; sg = FL - math.sqrt(FL ** 2 - RL ** 2); t = np.linspace(0, math.asin(RL / FL), 20); xe = x0 + sg + EL
lens = lathe([(FL * math.sin(q), x0 + FL * (1 - math.cos(q))) for q in t] + [(FL * math.sin(q), x0 + 2 * sg + EL - FL * (1 - math.cos(q))) for q in t[::-1]], "glass")
bk = "engraving_ink"; TH = dict(pitch=.75, n=160, end=.3)
ring_l = minus(thread(13.4, z0=.5, z1=3.0, mat="nickel_plain", **TH), lathe([(0, -1), (12.3, -1), (12.3, .5), (11.6, 1.2), (11.6, 2.25), (12.25, 2.97), (12.25, 4), (0, 4)], bk), [bar(-.5, .5, 11, 15, -1, 1.1, "nickel_plain"), bar(-.5, .5, -15, -11, -1, 1.1, "nickel_plain")])
uo = np.linspace(8.4, 32.6, 26); ro = smooth(uo, [8.4, 14, 20, 26, 30, 32.6], [14.3, 14.3, 14.75, 15.9, 17.2, 18.0]); ui = np.linspace(33.2, 12.0, 22); ri = smooth(ui, [12, 14, 20, 26, 30, 33.2], [13.1, 13.1, 13.6, 14.8, 16.1, 17.1])
rim = [(18.15, 33.0), (18.15, 33.35), (18.0, 33.65), (17.75, 33.8), (17.45, 33.75), (17.2, 33.55)]                                  # rolled edge, smooth on the skin
shell = join(lathe([(0, .3), (0, 0), (14.6, 0), (15.0, .4), (15.0, 1.4), (14.7, 1.6), (14.7, 6.6), (15.0, 6.8), (15.0, 7.6), (14.7, 7.9), (14.3, 8.0)] + list(zip(ro, uo)) + rim + [(0, 33.55)], "nickel_plain"), knurl(15.3, 1.7, 6.5, 110, .3, 0, "nickel_plain"))
barrel = minus(shell, lathe([(0, 40), (17.2, 40), (17.2, 33.55)] + list(zip(ri, ui)) + [(13.1, 7.9), (11.6, 7.2), (11.6, xe + .19), (RL + .03, xe + .004), (RL + .03, -1), (0, -1)], bk), thread(13.43, z0=-1.0, z1=3.05, mat="nickel_plain", **TH), cone(13.9, 13.4, -.001, .5, "nickel_plain"))
barrel = minus(barrel, [join(cyl(1.3, 10, 20, bk), cone(1.3, 1.9, 14.55, 15.15, "bevel_polished")).rotate((0, 90, 0)).translate((0, 0, 21.0)).rotate((0, 0, d)) for d in (45, 165, 285)])
put(["loupe_barrel", "loupe_lens", "loupe_ring"], [q.rotate((180, 0, 0)).translate((0, 0, MAT + .003 + barrel.bounding_box()[5])) for q in (barrel, lens, ring_l)], 51.5, 43.5, math.radians(20), [("holds the lens at its distance from the eye; the wide end sits in the eye socket, three holes let the damp out, black inside against stray light", "nickel plated brass", "turned, knurled, thread M27 x 0.75 cut inside, plated, blackened inside", "in the eye, here on the mat", "loose tool"), ("makes the work 3 times larger", "crown glass", "ground and polished on both sides", "bore and shoulder of the barrel", "retaining ring"), ("presses the lens on its shoulder and lets it out for cleaning", "nickel plated brass", "turned, thread cut, two slots for a key", "thread of the barrel", "thread")])

# mat and bench
def slab(x, y0, y1, r): return rect(-x + r, y0 + r, x - r, y1 - r).buffer(r, quad_segs=48)
TM = 2.4; q = slab(86, -54, 58, 5); edge = [(MAT - TM, .35), (MAT - TM + .35, 0)] + [(MAT - .9 + .9 * math.sin(t), .9 * (1 - math.cos(t))) for t in np.linspace(0, PI / 2, 8)]
mat = loft(q, edge, ["leather"] * (len(edge) - 1), "leather", "leather")
line = q.buffer(-4.0).difference(q.buffer(-4.7)); mat -= loft(line, [(MAT - .22, .18), (MAT, .0), (MAT + 1, 0)], ["leather"] * 2, "leather", "leather")
C.add("bench_mat", mat, "soft ground: a dropped part does not jump and tools do not slip", "leather", "cut, edges rounded and burnished, line pressed round the border", "lies on the bench", "its own weight and friction", basis=NONE + "ours", blow=(0, 0, -20))
ZW = MAT - TM - .003; top = prism(slab(92, -59, 62, 4), ZW - 20, ZW, .8, .8, "wood", bevel="wood", rounded=3)
top -= bar(-120, 120, -10, 0, -20, 20, "wood").rotate((-45, 0, 0)).translate((0, -59 + 5, ZW)); C.add("bench_top", top, "the bench", "walnut", "planed, front edge bevelled, oiled", "on the bench frame", "its own weight", basis=NONE + "a piece of the bench, cut to the 220 mm round the picture needs", blow=(0, 0, -30))
C.save()
