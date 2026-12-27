"""Barrel bridge: holds the barrel, the centre wheel, the ratchet and crown wheels and the click. The largest face of the watch.
Outline, window and stem slot from the measured drawing, holes from ref('barrel_bridge') by way of the same drawing, heights from PAR['stack'], wheels from GEARS."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from crew.kit import *
from crew.letters import run

ID = "barrel_bridge"
def _find(o): return o[ID] if ID in o else next((r for v in o.values() if isinstance(v, dict) for r in [_find(v)] if r), None)
S = PAR["stack"]; K = LAY["scale"]; H = S["bridge_thickness"]; RF, CF, STEM = S["ratchet_floor"], S["crown_wheel_floor"], S["stem_axis"]
C, B, CW, CL = (AT[k] for k in ("centre", "barrel", "crown_wheel", "click")); LOOPS = _find(json.load(open(os.path.join(ROOT, "cad", "measured", "outlines.json"))))["loops"]
STRIPE, SPOT, FLOOR, WALL, EDGE = "nickel_striped", "nickel_perlage", "nickel_plain", "nickel_grained", "bevel_polished"
BEVEL, LIP, BREAK = .18, .08, .03                           # polished edge of the bridge, of the recesses, and the broken edge below
UP = H + .06                                                # tools stop here, above the top


HI = REF[ID]["hi"]
def sides(r, sag=.0012): return max(32, int(math.ceil(PI / math.acos(1 - sag / max(r, .01)) / 8) * 8))
HOLES = [(x * K, y * K, r) for x, y, r in (l["circle"] for l in LOOPS if "circle" in l)]


def _arc3(a, b, c):
    a, b, c = (np.array(q, float) for q in (a, b, c)); o = np.linalg.solve(2 * np.array([b - a, c - a]), [b @ b - a @ a, c @ c - a @ a]); r = np.hypot(*(a - o)); t = [math.atan2(*(q - o)[::-1]) for q in (a, b, c)]
    sw = (t[2] - t[0]) % (2 * PI); sw = sw if (t[1] - t[0]) % (2 * PI) < sw else sw - 2 * PI; n = max(2, int(abs(sw) / (2 * PI) * sides(r)) + 1); w = t[0] + np.linspace(0, sw, n + 1); return o, r, sw, np.c_[o[0] + r * np.cos(w), o[1] + r * np.sin(w)]


def drawn(loop, file_inner=False):
    """A loop of the measured drawing with fine true arcs. file_inner: the radius the milling cutter left in an inward corner is filed out to a point."""
    P = loop["pts"]; seg = []; last = np.array(P[0], float)
    for q in P[1:]: seg.append(("arc", *_arc3(last, q[:2], q[2:])) if len(q) == 4 else ("line", np.array([last, q]))); last = np.array(q[-2:], float)
    turn_ = np.sign(sum(s[3] * s[2] for s in seg if s[0] == "arc")); out = []
    for i, s in enumerate(seg):
        pts = s[-1]
        if file_inner and s[0] == "arc" and s[3] * turn_ < 0 and s[2] < 1:
            a, b = seg[i - 1][-1], seg[(i + 1) % len(seg)][-1]; u, v = a[-1] - a[-2], b[1] - b[0]; t = np.linalg.solve(np.c_[u, -v], b[0] - a[-1]); pts = np.array([a[-1] + t[0] * u])
        out += [tuple(p) for p in pts]
    c = np.array(out) * K; c = c[np.hypot(*(c - np.roll(c, 1, 0)).T) > 1e-4]; return Polygon(c).buffer(0)


# ---------------------------------------------------------------- tools
def recess(r, floor, at_, inner=None, lip=LIP, nose=.05):
    """Turned recess open at the top: floor, the small round the tool nose leaves, grained wall, polished lip. inner: (radius, floor) of a deeper middle."""
    t = np.linspace(0, PI / 2, 5); wall = [(r - nose + nose * math.sin(a), floor + nose - nose * math.cos(a)) for a in t]; P = ([(0, inner[1]), (inner[0] - .04, inner[1]), (inner[0], inner[1] + .04)] if inner else [(0, floor)])
    if inner: P += [(inner[0], floor - .02), (inner[0] + .02, floor)]
    P += wall + [(r, H - lip), (r + lip + UP - H, UP), (0, UP)]; k = len(P); m = [FLOOR] * k
    m[k - 4] = WALL; m[k - 3] = EDGE; m[k - 4 - 4:k - 4] = [EDGE] * 4; return lathe(P, mats=m, x=at_[0], y=at_[1], n=sides(r))


def bore(r, x, y, z0, z1, mat=FLOOR, top=None, low=None):
    """Hole with its own polished mouth. top, low: (radius at the face, z where the cone starts)."""
    P = [(0, z0)]; m = [mat]
    if low: P += [(low[0] + (low[0] - r), z0), (r, low[1])]; m += [EDGE, mat]
    else: P += [(r, z0)]; m += [mat]
    if top: s = (top[0] - r) / (H - top[1]); P += [(r, top[1]), (r + s * (z1 - top[1]), z1)]; m += [EDGE]
    else: P += [(r, z1)]
    P += [(0, z1)]; m += [mat, mat]; return lathe(P, mats=m, x=x, y=y, n=sides(r))


# ---------------------------------------------------------------- words, cut .04 deep by a cutter with a slightly tapered end, inked
DEEP, DRY, TAPER = .040, .012, .5                           # depth, how far the ink lies below the face, slope of the wall


def on_line(text, h, x, y): L = run(text, h, .16 * h); w = L[-1][1] + L[0][1]; return unary_union([move2(q, x + m - w / 2, y - h / 2) for c, m, q in L])
def on_arc(text, h, r, mid_, at_):
    """Letters standing on a circle of radius r - h / 2, read clockwise, spaced along its middle line as letters.py spaces them."""
    L = run(text, h, .16 * h); w = L[-1][1] + L[0][1]; out = []
    for c, m, q in L: a = mid_ - (m - w / 2) / r; out.append(move2(turn2(move2(q, 0, -h / 2), a - PI / 2), at_[0] + r * math.cos(a), at_[1] + r * math.sin(a)))
    return unary_union(out)


def lettering():
    a = math.atan2(B[1], B[0])                              # the narrowest place between ratchet wheel and rim lies on the line from the centre through the barrel
    return [on_arc("SEVENTEEN JEWELS", .84, GEARS["ratchet_wheel"]["tip_r"] + .20 + LIP + .27 + .42, a + math.radians(9), B), on_line("OPEN MOVEMENT", .93, 9.15, CW[1] - 5.80), on_line("16 1/2 LIGNES", .62, 7.05, CW[1] - 7.45)]


def bare():
    """The flat of the top: inside the bevel, outside every mouth."""
    q = drawn(LOOPS[0], True).buffer(-BEVEL, join_style="mitre"); M = [(GEARS["ratchet_wheel"]["tip_r"] + .20 + LIP, *B), (GEARS["crown_wheel"]["tip_r"] + .20 + LIP, *CW), (2.60 + LIP, *CL), (1.55, *C)] + [(1.28 if r > .64 else r + LIP, x, y) for x, y, r in HOLES if .60 < r < .68]
    return q.difference(unary_union([circle(r, x, y, 256) for r, x, y in M]))


def engraved():
    W = lettering(); free = bare(); near = [round(free.boundary.distance(w), 3) if free.contains(w) else -1 for w in W]; gap = min(W[i].distance(W[j]) for i in range(len(W)) for j in range(i))
    print("letters to the nearest edge or hole, mm:", near, "between lines", round(gap, 2)); assert min(near) > .15 and gap > .3, "a letter comes too near an edge"
    w = unary_union(W).simplify(.0006); f = lambda z: (z, (H - z) * TAPER)
    return loft(w, [f(H - DEEP), f(H + .02)], [EDGE], "nickel_plain", EDGE), loft(w, [f(H - DEEP), f(H - DRY)], ["engraving_ink"], "engraving_ink", "engraving_ink")


def tap(id, r, pitch, x, y, z1, left=False):
    """Thread cut by the tap for the measured screw id: same start as fixings.py gives the screw (START, crest at angle 0), .01 wider."""
    z = REF[id]["lo"][2]; t = thread(r + .01, pitch, -pitch, z1 - z, FLOOR, end=.01, n=48); return at(t.mirror((0, 1, 0)) if left else t, x, y, z)


def rings(at_, z, radii, k, up=True, d=.012, w=.030):
    q = lambda v: z - v if up else z + v; return [lathe([((r - w / 2) * k, q(-.002)), (r * k, q(d)), ((r + w / 2) * k, q(-.002))], FLOOR, *at_, n=sides(r, .002)) for r in radii]


def post(r, z0, z1, at_, c): return lathe([(0, z0), (r, z0), (r, z1 - c), (r - c, z1), (0, z1)], mats=[FLOOR, FLOOR, EDGE, FLOOR, FLOOR], x=at_[0], y=at_[1], n=sides(r))
def foot(r, x, y, w=.04): return cone(r + w + .1, r, -.1, w, EDGE, x, y)      # broken edge of a hole in the face that lies on the plate


def build():
    s = prism(drawn(LOOPS[0], True), 0, H, top=BEVEL, bottom=BREAK, mat=STRIPE, side=WALL, bot=SPOT, rounded=3); T = []
    # from below: room for the barrel, for the centre wheel round a boss for its jewel, tunnels for the winding work
    z = LAY["z"]["barrel"] + 2.707 + .13; T += [lathe([(0, -1), (8.95 * K, -1), (8.95 * K, z), (0, z)], mats=[FLOOR, WALL, FLOOR, FLOOR], x=B[0], y=B[1], n=sides(8.95))]
    JB = S["centre_jewel_high"]; r1 = 6.45 * K; T += [lathe([(0, -1), (r1, -1), (r1, JB + .03), (1.75, JB + .03), (1.75, JB - .02), (0, JB - .02)], mats=[SPOT, WALL, FLOOR, FLOOR, FLOOR, FLOOR], x=C[0], y=C[1], n=sides(r1))]
    T += [along_x(lathe([(0, a), (r, a), (r, b), (0, b)], FLOOR, n=sides(r)), 0, 0, STEM) for r, a, b in ((1.95, 14.70 * K, 14.70 * K + 1.45), (1.35, 11 * K, 11 * K + 4.4), (.71, 13 * K, 13 * K + 6))]
    # from above
    rr, rc = GEARS["ratchet_wheel"]["tip_r"] + .20, GEARS["crown_wheel"]["tip_r"] + .20
    T += [recess(rr, RF, B, (5.96 * K, RF - .10)), recess(rc, CF, CW), recess(2.60, .95, CL)]
    lens = circle(rr - .002, *B, n=sides(rr)).intersection(circle(r1 - .002, *C, n=sides(r1))); T += [prism(lens, RF - .4, RF + .1, mat=WALL)]      # the window: the drawing opens it to the full width of the recess
    w = LOOPS[2]["pts"][3][1] * -K; q = unary_union([rect(CW[0] + .80, -w, 15 * K, w), soften(rect(14.70 * K, -1.62, 17 * K, 1.62), 0, .25)]).intersection(circle(rc - .004, *CW, n=sides(rc))); T += [loft(q, [(CF - .45, 0), (CF - BREAK, 0), (CF + .02, -BREAK - .02)], [WALL, EDGE]) ^ cyl(rc - .004, 0, H, WALL, *CW)]      # slot over the sliding pinion as drawn, wide end over the winding pinion
    T += [bore(1.10, *B, -.5, RF - .10 + .2, mat=FLOOR), cone(1.10, 1.13, RF - .115, RF - .085, EDGE, *B)]
    # no raw edge: window, wall round the barrel, horns between the recesses, mouth of the stem hole
    ri = 5.96 * K; ring_ = lambda ax, r, w, z0, z1: lathe([(r - .1, z0), (r, z0), (r + w, z1), (r + w, z1 + .004), (r - .1, z1 + .004)], EDGE, *ax, n=sides(r))
    T += [ring_(C, r1, BREAK, RF - .10 - BREAK, RF - .10) ^ cyl(ri - .002, 0, H, EDGE, *B), ring_(C, r1, BREAK, RF - BREAK, RF) ^ tube(ri + .002, rr - .002, 0, H, EDGE, *B)]
    T += [lathe([(r - .1, -.1), (r + BREAK + .1, -.1), (r, BREAK), (r - .1, BREAK)], EDGE, *q, n=sides(r)) for q, r in ((B, 8.95 * K), (C, r1))]
    for a, ra, b, rb in ((B, rr, CW, rc), (B, rr, CL, 2.60)):
        for p in circle(ra, *a, 720).exterior.intersection(circle(rb, *b, 720).exterior).geoms: d = sum(np.array([p.x - q[0], p.y - q[1]]) / r for q, r in ((a, ra), (b, rb))); T += [prism(turn2(rect(-.2, -.1, .022, .1), math.atan2(d[1], d[0]), p.x, p.y), RF + .002, UP, mat=EDGE)]
    T += [along_x(cone(.71, .81, HI[0] - .07, HI[0] + .03, EDGE), 0, 0, STEM)]
    o = drawn(LOOPS[0], True); under = o.difference(circle(r1, *C, n=sides(r1)))      # where barrel and wheel break out through the wall it would end in a feather: stop it blunt, .12 thick
    for w, top_ in ((under.difference(circle(8.95 * K, *B, n=sides(8.95))), z), (under, JB + .03)):
        tips = w.difference(w.buffer(-.06, quad_segs=16).buffer(.062, quad_segs=16)); T += [prism(grow(g, .004, False), -1, top_ - .0005, mat=WALL) for g in getattr(tips, "geoms", [tips]) if g.area > 1e-3]
    # slots for the screwdriver that lifts the bridge off its two steady pins, cut in the lower edge of the rim beside each pin
    for i in (1, 2): x, y = REF[f"pin_barrel_bridge_{i}"]["origin"][:2]; T += [prism(turn2(soften(rect(HI[1] - .42, -.75, 20 * K, .75), 0, .2), math.atan2(y, x)), -1, .36, top=.05, mat=WALL)]
    # the lines a turning tool leaves in its floors
    T += rings(B, RF - .10, [2.2, 3.1, 4.0, 4.9, 5.7], K) + rings(CW, CF, [1.75, 2.5, 3.25, 4.0], K) + rings(B, z, [2.0, 3.6, 5.2, 6.8, 8.3], K, False) + rings(CL, .95, [1.35, 1.8], 1)
    s = minus(s, T)
    s = join(s, post(.94, CF - .05, CF + .79, CW, .05), post(.95, .90, RF + .01, CL, .02), post(.695, .90, RF + .47, CL, .04)); T = []
    for x, y, r in HOLES:
        if .64 < r < .68: T += [bore(.605, x, y, -.5, 1.2), foot(.605, x, y), bore(1.0, x, y, REF["screw_barrel_bridge_1"]["hi"][2] - .97, UP, top=(1.28, H - .14))]
        elif .60 < r < .64: T += [bore(r, x, y, -.5, UP, top=(r + LIP, H - LIP)), bore(.825, x, y, -.5, .92), foot(.825, x, y)]
        elif r < .5: T += [bore(r, x, y, -.5, UP)]
    x, y = CL[0] - 2.113, CL[1] + 1.317; T += [bore(.11, x, y, .47, 1.1), cone(.11, .24, .93, 1.06, EDGE, x, y)]      # the bent end of the click spring stands in here (ETA sheet, winding builder)
    jr = REF["jewel_centre_upper"]["hi"][0] - .005; T += [bore(jr, *C, 0, UP), lathe([(0, H - .24), (jr + .005, H - .24), (1.55 + .45 / .24 * (UP - H), UP), (0, UP)], mats=[EDGE] * 4, x=C[0], y=C[1], n=sides(1.55))]
    for i in (1, 2): p = REF[f"pin_barrel_bridge_{i}"]; T += [bore(p["hi"][0] - p["origin"][0] - PAR["fits"]["rivet_press"] / 2, *p["origin"][:2], -.5, p["hi"][2] + .02), foot(.4975, *p["origin"][:2])]
    T += [tap("screw_crown_wheel", .55, .25, *CW, H, left=True), tap("screw_click", .325, .15, *CL, H)]
    for r, p, z1, q in ((.55, .25, CF + .79, CW), (.325, .15, RF + .47, CL)): T += [lathe([(0, z1 - 1.6 * p - .05), (r - .035, z1 - 1.6 * p - .05), (r + .015, z1 - 1.6 * p), (r + .015, z1 - .03), (r + .075, z1 + .03), (0, z1 + .03)], mats=[FLOOR, EDGE, FLOOR, EDGE, FLOOR, FLOOR], x=q[0], y=q[1], n=sides(r))]      # clear of the smooth neck of the screw
    words, ink = engraved(); return minus(s, T, words), ink


if __name__ == "__main__":
    c = Crew(ID); s, ink = build()
    c.add(ID, s, "Carries the upper pivot of the barrel arbor and of the centre wheel, and the ratchet, crown wheel and click on its back", "brass, nickel plated", "stamped, milled, bored, turned, bevelled and striped by hand, nickel plated", "two steady pins in the plate", "three blued screws", basis="measured outline and heights; bevel .18 and sharp inner corner as hand finished, not factory")
    c.add("bridge_ink", ink, "Makes the engraved words readable", "black engraver's lacquer", "rubbed into the cut letters, wiped off the face, baked", "cut letters of the barrel bridge", "sticks in the cuts", basis="size of the letters as measured on a 6498; the words are ours")
    c.save()
