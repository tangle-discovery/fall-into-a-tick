"""The two shock settings of the balance: block, setting, hole jewel, cap jewel, drop of oil, lyre spring.

    python crew/parts/shock.py          writes build/crew/shock.glb and .json, prints the clearances it has checked

Each set is built once in its own frame: the balance axis is z, w = 0 is the flat face of the cap jewel the pivot runs on, w grows outward (to the back for the
upper set, to the dial for the lower one, which is the same set turned over about x). The hinge of the lyre lies at +y in that frame.
The lyre follows the outline of part 28-5 on ETA's sheet (cad/measured/outlines.json), drawn there about 1.7 times too big for its block; the open top of the upper
block, two polished kidneys with a slot between them, follows the same sheet, page 16, and microscope pictures of a 6498-1.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from crew.kit import *
from scipy.interpolate import splprep, splev
from scipy.spatial import Delaunay
import shapely

S, F, B = PAR["stack"], PAR["fits"], PAR["balance"]; UP, LO = S["balance_cap_high"], S["balance_cap_low"]      # faces of the two cap stones: the staff and its endshake lie between them
RP = B["pivot_diameter"] / 2; RH = RP + B["jewel_hole_clearance"] / 2; ES = F["endshake_balance"] / 2              # pivot, olive hole, half the endshake
N = 256; NS = 160                                                                                                  # sides of a round: metal, stones
TOP = .45                                          # outer face of both blocks over the cap face: flush with the plate, level with the ring of the cock
LIP, LIP_W, UNDER = .98, .345, 1.10                # mouth of the block, underside of its lip, groove behind the lip where feet and hinge sit
RC, HC, DOME, G0 = .64, .24, 4.0, .018             # cap stone: radius, height, radius of its dome; gap to the hole jewel on the axis
RJ, HJ, DJ = .45, .17, 2.0                         # hole jewel: radius, thickness, radius of its dome
RS_, CONE = .90, .81                               # setting: radius; its 45 degree cone is r = CONE + w
T, FOOT = .07, (.263, .440, 1.060)                 # sheet of the lyre; its feet: from x to x, out to radius
STEEL, SHINE, BEVEL, FLOOR = "steel_plain", "steel_black_polished", "bevel_polished", "steel_circular"


# ---------------------------------------------------------------- turning
def turned(steps, n=N):
    """Lathe from [(r, w, material of the edge that leaves here[, radius to round this corner]), ...]. A rounded corner gets an arc and a narrow band of flat on both sides, so that the flat keeps its true normal."""
    P, M = [], []; k = len(steps)
    for i, s in enumerate(steps):
        p = np.array(s[:2], float); c = s[3] if len(s) > 3 else 0; m0 = steps[i - 1][2]; m1 = s[2]
        if not c: P.append(tuple(p)); M.append(m1); continue
        a, b = np.array(steps[i - 1][:2], float) - p, np.array(steps[(i + 1) % k][:2], float) - p; a /= np.linalg.norm(a); b /= np.linalg.norm(b); h = math.acos(np.clip(a @ b, -1, 1)) / 2; d = c / math.tan(h); mid_ = (a + b) / np.linalg.norm(a + b) * c / math.sin(h) + p
        v0, v1 = p + a * d - mid_, p + b * d - mid_; w = PI - 2 * h; q = max(3, int(math.ceil(w / .26))); P.append(tuple(p + a * (d + min(.004, c)))); M.append(m0)
        for j in range(q + 1): t = j / q; P.append(tuple(mid_ + (v0 * math.sin((1 - t) * w) + v1 * math.sin(t * w)) / math.sin(w))); M.append(m1 if j >= q / 2 else m0)
        P.append(tuple(p + b * (d + min(.004, c)))); M.append(m1)
    return lathe(P, mats=M, n=n)


HOME = [(*BAL, 0, 0)]                              # every part is made about the balance axis, so that turned lines run round it
def upper(s): return s.translate((0, 0, UP))
def lower(s): return s.rotate((180, 0, 0)).translate((0, 0, LO))


# ---------------------------------------------------------------- stones and oil
def cap_dome(r): return HC - DOME + np.sqrt(DOME ** 2 - np.asarray(r) ** 2)
def hole_dome(r): return -G0 - DJ + np.sqrt(DJ ** 2 - np.asarray(r) ** 2)


def cap_jewel():
    """Flat and polished towards the pivot, domed outward. The lyre presses on the dome."""
    e = .60; w = cap_dome(e); rim = [(e + (RC - e) * math.sin(t), w - .045 + .045 * math.cos(t)) for t in np.linspace(0, PI / 2, 9)][1:]
    flat = [(0, 0), (.606, 0), (.610, 0), (.6145, .0006), (.619, .0035), (.6355, .020), (.639, .0245), (RC, .029), (RC, .033)]
    return lathe(flat + rim[::-1] + [(r, float(cap_dome(r))) for r in np.linspace(e, 0, 26)], "ruby", n=NS)


def olive(w):
    """Radius of the hole at height w: narrowest half way, never a straight tube."""
    m = -.078; return RH + .5 * (w - m) ** 2 / .25


def hole_jewel():
    """Domed towards the cap, a hollow oil cup on the side of the staff, olive hole. The staff passes as in the measured machine: hole at its narrowest, face at w = -HJ."""
    cup, dc = .25, .050; R = (cup ** 2 + dc ** 2) / (2 * dc); th = np.linspace(math.asin(cup / R), math.asin(.082 / R), 20); bowl = [(R * math.sin(t), -HJ + dc - (R - R * math.cos(t))) for t in th]; a = bowl[-1][1]; b = float(hole_dome(.080))
    hole = [(float(olive(w)), w) for w in np.linspace(a + .012, b - .012, 13)]
    r0, r1 = hole[0][0], hole[-1][0]; inn = [(.082 - (.082 - r0) * math.sin(t), a + .012 * (1 - math.cos(t))) for t in np.linspace(0, PI / 2, 6)][1:-1]; out = [(r1 + (.080 - r1) * (1 - math.cos(t)), b - .012 * (1 - math.sin(t))) for t in np.linspace(0, PI / 2, 6)][1:-1]
    top = [(r, float(hole_dome(r))) for r in np.linspace(.080, .425, 24)]; e = top[-1][1]; shoulder = [(.425 + .025 * math.sin(t), e - .018 * (1 - math.cos(t))) for t in np.linspace(0, PI / 2, 6)][1:]
    foot = [(RJ, -HJ + .029), (RJ, -HJ + .025), (.4485, -HJ + .021), (.429, -HJ + .0015), (.425, -HJ), (.421, -HJ), (.258, -HJ), (.254, -HJ), (.2515, -HJ + .0004)]
    return lathe(foot + bowl[1:] + inn + hole + out + top + shoulder, "ruby", n=NS)


def oil(ro=.33, bite=.0004):
    """The drop: fills the gap round the pivot where the two stones come closest, rim drawn inward by its own surface; a film runs down the hole. It bites 0.4 thousandths into what it wets, so no air is left between."""
    g = float(-hole_dome(ro)); th = math.radians(22); rad = g / 2 / math.cos(th); arc = [(ro - rad * math.cos(t) + rad * math.sin(th), -g / 2 + rad * math.sin(t)) for t in np.linspace(-(PI / 2 - th), PI / 2 - th, 15)]      # turned inward: hollow rim
    arc[0] = (arc[0][0], arc[0][1] - bite); arc[-1] = (arc[-1][0], bite); under = [(r, float(hole_dome(r)) - bite) for r in np.linspace(.080, arc[0][0], 22)[:-1]]
    w1 = -.078; film = [(float(olive(w)) + bite, w) for w in np.linspace(w1, float(hole_dome(.080)) - .012, 7)]; r1 = film[-1][0]; b = under[0][1]; lip = [(r1 + (.080 - r1) * (1 - math.cos(t)), b - .012 * (1 - math.sin(t))) for t in np.linspace(0, PI / 2, 6)][1:-1]
    pin = [(0, -ES - .0006), (RP * .5, -ES - .0006), (RP - .0006, -ES - .0402), (RP - .0006, w1), (RP + .0025, w1 + .0016)]     # the end of the staff in the middle of its shake
    return lathe(pin + film + lip + under + arc + [(0, bite)], "oil", n=128)


# ---------------------------------------------------------------- setting and blocks
def setting():
    """The chaton: both stones in one turned piece. Its 45 degree cone rests in the block, so a blow slides it up the cone and the lyre brings it back to the centre."""
    G = "brass_gilt"; c = RS_ - CONE
    return turned([(RJ - .001, -HJ + .012, G), (RJ + .012, -HJ, G), (CONE - HJ - .012, -HJ, G, .006), (CONE - HJ + .006, -HJ + .006, "gold"), (RS_, c, G, .008), (RS_, .200, "gold", .004), (.888, .212, G, .004), (.872, .212, "gold", .004), (.852, .188, G, .004), (.812, .188, "gold", .008), (.756, .166, G, .010), (.668, .166, "gold", .005), (RC + .005, .148, G, .004),
                   (RC + .005, -.0010, G), (.475, -.0010, "gold", .006), (RJ - .001, -.030, G)], n=160)


def slot_cut(poly, w0, w1, b, mat=STEEL): return loft(poly, [(w0, 0), (w1 - b, 0), (w1, -b), (w1 + .1, -b)], [mat, BEVEL, BEVEL], bot=FLOOR)


HINGE_SLOT, TOOL_SLOT = .147, .160               # half widths: where the tongue of the hinge lies, where the watchmaker's tool reaches the feet


def block_lower():
    """Pressed in the plate from the dial side, its shoulder at w = -0.20 of the measured part."""
    r = S["shock_lower_r"]; p = turned([(.315, -.40, STEEL), (.435, -.40, BEVEL), (.450, -.385, STEEL), (.470, -.25, STEEL), (.840, -.25, BEVEL), (.850, -.24, STEEL), (.850, -.20, STEEL), (r - .015, -.20, BEVEL), (r, -.185, STEEL), (r, TOP - .04, BEVEL), (r - .04, TOP, SHINE),
                                        (LIP + .075, TOP, BEVEL), (LIP, TOP - .065, SHINE), (LIP, LIP_W + .010, STEEL), (LIP + .010, LIP_W, STEEL), (UNDER, LIP_W, STEEL), (UNDER, .0776, FLOOR), (.8876, .0776, SHINE), (.665, -.145, STEEL), (.665, -.195, FLOOR), (.315, -.195, BEVEL), (.300, -.210, STEEL), (.300, -.385, BEVEL)])
    return minus(p, slot_cut(rect(-HINGE_SLOT, .9, HINGE_SLOT, 1.5), .24, TOP, .02), slot_cut(rect(-TOOL_SLOT, -1.5, TOOL_SLOT, -.9), .24, TOP, .02))


def kidneys():
    """The two raised halves of the upper block, from above: a fan opens to the hinge, a straight slot to the feet."""
    x = np.linspace(0, 1, 40); y = 1.24 + 1.4 * x; half = HINGE_SLOT + .98 * x ** 1.25; fan = Polygon(np.r_[[(HINGE_SLOT, .5)], np.c_[half, y], np.c_[-half, y][::-1], [(-HINGE_SLOT, .5)]])
    q = circle(2.295, n=360).difference(circle(LIP, n=240)).difference(fan).difference(rect(-.24, -3, .24, 0))
    return [soften(g, 0, .13).simplify(.0002) for g in q.geoms]


def block_upper():
    r1, base = 2.325, S["cock_ring_top"] - UP; zi = base - .375; g = base + .74; fl = .24; bw, bd = .10, .075      # base: the face that sits on the ring of the cock; g: the groove over the three regulator rings
    p = turned([(.315, zi, STEEL), (.62, zi, STEEL), (.70, zi + .04, STEEL), (1.245, zi + .22, STEEL), (1.245, base, STEEL), (r1 - .012, base, BEVEL), (r1, base + .012, STEEL), (r1, g, STEEL), (r1 - .07, g, STEEL), (r1 - .07, g + .11, STEEL), (r1 - .03, g + .11, STEEL), (r1 - .03, fl - .015, BEVEL), (r1 - .045, fl, FLOOR),
                (UNDER, fl, STEEL), (UNDER, .0776, FLOOR), (.8876, .0776, SHINE), (.665, -.145, STEEL), (.665, -.195, FLOOR), (.315, -.195, BEVEL), (.300, -.210, STEEL), (.300, zi + .015, BEVEL)], n=360)
    K = [loft(q, [(fl - .05, 0), (TOP - bd, 0), (TOP, bw)], [STEEL, BEVEL], top=SHINE) for q in kidneys()]
    return minus(join(p, K), lathe([(.5, .10), (UNDER, .10), (UNDER, LIP_W), (LIP + .010, LIP_W), (LIP - .010, LIP_W + .020), (.5, LIP_W + .020)], STEEL, n=360))


# ---------------------------------------------------------------- the lyre
def lyre_line():
    """Middle line of one arm, hinge to foot, read from ETA's part 28-5 and brought to our size, hinge at +y: points, evenly spaced and smooth."""
    q = json.load(open(os.path.join(ROOT, "cad", "measured", "outlines.json")))["parts"]["incabloc_spring"]["loops"][0]["pts"]; P = []; a = np.array(q[0][:2])
    for s in q[1:]:                               # outside of the right arm: lines (x, y) and arcs (middle, end)
        b = np.array(s[-2:]); m = np.array(s[:2]) if len(s) == 4 else (a + b) / 2; t = np.linspace(0, 1, 13)[1:, None]
        P += list(a * (1 - t) * (1 - 2 * t) + 4 * m * t * (1 - t) + b * t * (2 * t - 1)); a = b
        if b[1] < -1.6: break
    P = np.array(P); P = P[(P[:, 1] < 1.40)]; d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; P = P + np.c_[d[:, 1], -d[:, 0]] * .098
    P = P[::-1]; P[:, 1] *= -1; th = np.arctan2(P[:, 0], P[:, 1]); s = np.clip((th - .45) / .85, 0, 1); P *= (.560 + .0256 * s * s * (3 - 2 * s))[:, None]
    a, e = np.linspace(0, .33, 14)[:, None], np.linspace(2.66, 2.86, 9)[:, None]; th = np.arctan2(P[:, 0], P[:, 1]); C = np.r_[np.c_[np.sin(a), np.cos(a)] * .930, P[(th > .42) & (th < 2.58)], np.c_[np.sin(e), np.cos(e)] * .892]
    k, _ = splprep(np.r_[(C * [-1, 1])[1:][::-1], C].T, s=.0012, k=5); X = np.array(splev(np.linspace(0, 1, 6001), k)).T; return (X[::-1] * [-1, 1] + X) / 2


def lyre_flat():
    """The lyre as it is stamped: arms a little broader at the hinge than where they press, two feet turned out, a tongue and two short wings at the hinge."""
    X = lyre_line(); t = np.gradient(X, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.c_[-t[:, 1], t[:, 0]]; th = np.abs(np.arctan2(X[:, 0], X[:, 1])); w = (.126 - .024 * np.exp(-((th - PI / 2) / .45) ** 2) - .008 * np.clip((th - 2) / .8, 0, 1))[:, None] / 2
    arms = Polygon(np.r_[X + n * w, (X - n * w)[::-1]]).buffer(0).difference(rect(-FOOT[0], -2, FOOT[0], 0)); arc = lambda r, a, b: [(r * math.sin(q), r * math.cos(q)) for q in np.linspace(a, b, 40)]
    foot = Polygon([(FOOT[0], -.86), (FOOT[1], -.86), (FOOT[1], -1.2), (FOOT[0], -1.2)]).intersection(circle(FOOT[2], n=720)); wing = Polygon(arc(1.080, -.300, .300) + arc(.90, .330, -.330)); tongue = rect(-.132, .92, .132, 1.225)
    q = unary_union([arms, foot, affinity.scale(foot, -1, 1, origin=(0, 0)), wing, tongue]); q = q.buffer(.045, quad_segs=32).buffer(-.045 - .032, quad_segs=32).buffer(.032, quad_segs=32); return Polygon(q.exterior)


def sheet(q, h, e1, e0):
    """Flat sheet from -h to h with round edges (e1 on top, e0 below): even rows of points all round, faces filled with an even net, so that it can be bent."""
    r = q.exterior; m = int(r.length / .0125); C = np.array([r.interpolate(i * r.length / m).coords[0] for i in range(m)]); C = C if r.is_ccw else C[::-1]; d = np.roll(C, -1, 0) - np.roll(C, 1, 0); d /= np.linalg.norm(d, axis=1)[:, None]; n = np.c_[-d[:, 1], d[:, 0]]
    lev = [(-h, e0 + .003)] + [(-h + e0 * (1 - math.sin(t)), e0 * (1 - math.cos(t))) for t in np.linspace(PI / 2, 0, 5)] + [(h - e1 * (1 - math.sin(t)), e1 * (1 - math.cos(t))) for t in np.linspace(0, PI / 2, 7)] + [(h, e1 + .003)]
    V = [np.c_[C + n * d_, np.full(m, z)] for z, d_ in lev]; T = []; i = np.arange(m); j = (i + 1) % m
    for k in range(len(lev) - 1): a, b = k * m, (k + 1) * m; T += [np.c_[a + i, a + j, b + j], np.c_[a + i, b + j, b + i]]
    k = len(lev) * m
    for L, up in ((0, False), (len(lev) - 1, True)):
        edge = V[L][:, :2]; P = Polygon(edge); g = .021; x0, y0, x1, y1 = P.bounds; X, Y = np.meshgrid(np.arange(x0, x1, g), np.arange(y0, y1, g * .866)); X[1::2] += g / 2; X, Y = X.ravel(), Y.ravel(); w = shapely.contains_xy(P.buffer(-.011), X, Y); I = np.c_[X[w], Y[w]]
        A = np.r_[edge, I]; D = Delaunay(A).simplices; c = A[D].mean(1); D = D[shapely.contains_xy(P, c[:, 0], c[:, 1])]; x = A[D]; e, f = x[:, 1] - x[:, 0], x[:, 2] - x[:, 0]; o = e[:, 0] * f[:, 1] > e[:, 1] * f[:, 0]; D[~o] = D[~o][:, ::-1]
        ids = np.r_[L * m + i, k + np.arange(len(I))]; V.append(np.c_[I, np.full(len(I), lev[L][0])]); k += len(I); D = ids[D]; T.append(D if up else D[:, ::-1])
    return np.concatenate(V), np.concatenate(T)


def lyre():
    """Stamped sheet 0.07 thick, edges rounded, then bent: hinge and feet stand up against the lip, the two waists come down on the dome of the cap stone."""
    h = T / 2; v, t = sheet(lyre_flat(), h, .020, .012)
    X = lyre_line(); rc = float(abs(X[len(X) // 2:][np.abs(X[len(X) // 2:, 1]).argmin(), 0])); sl = rc / math.sqrt(DOME ** 2 - rc ** 2); H = LIP_W - .0006 - h                        # sl: slope of the dome where the arm touches it
    r = np.hypot(v[:, 0], v[:, 1]); th = np.abs(np.arctan2(v[:, 0], v[:, 1])); u = np.clip(np.abs(th - PI / 2) / .85, 0, 1); b = .5 * (1 + np.cos(PI * u)); k = r < .60
    bend = lambda D: np.c_[v[:, :2], v[:, 2] + H - D * b - sl * (r - rc) * b ** 6]; D = H - float(cap_dome(rc)) - h; D += (bend(D)[k, 2] - cap_dome(r[k])).min() - .0004
    return solid(bend(D), t, "gold"), D


# ---------------------------------------------------------------- the book
def main():
    c = Crew("shock"); sp, D = lyre(); one = dict(hole=hole_jewel(), cap=cap_jewel(), oil=oil(), set=setting(), spring=sp); blocks = dict(upper=block_upper(), lower=block_lower())
    print(f"endshake {UP - LO - S['staff_length']:.4f} mm between the cap stones; the lyre comes down {D:.3f} from hinge to waist")
    for k, a, b in (("spring to cap", "spring", "cap"), ("spring to setting", "spring", "set"), ("cap to setting", "cap", "set"), ("cap to hole jewel", "cap", "hole")): print(f"  {k}: {one[a].min_gap(one[b], .2):.4f}")
    for t, b in blocks.items(): print(f"  {t} block: to setting {b.min_gap(one['set'], .2):.4f}, to spring {b.min_gap(sp, .2):.4f}")
    for tag, put, sgn, host in (("upper", upper, 1, "cock"), ("lower", lower, -1, "plate")):
        W = "back" if sgn > 0 else "dial"; up = lambda d: (0, 0, sgn * d)
        c.add(f"shock_block_{tag}", put(blocks[tag]), what=f"holds the {tag} balance jewels and takes the blow: the staff strikes its bore before the pivot bends" + ("; carries the three rings of the regulator" if sgn > 0 else ""), material="free cutting steel, hardened, polished", process="turned, slots milled, cone and top polished, lip undercut", located=f"bore of the {host}", held=f"pressed in the {host}", basis="outside measured from ETA CT 6497-1 2016; inside after the same sheet and pictures of a 6498-1, sizes ours", blow=up(5), places=HOME)
        c.add(f"shock_setting_{tag}", put(one["set"]), what="carries hole jewel and cap jewel; slides up its cone under a side blow and comes back to the centre", material="brass, gilt", process="turned, burnished on the cone, gilded", located="45 degree cone in the block", held="lyre spring over the cap jewel", basis="radius measured in ref; cone at 45 degrees ours", blow=up(7), places=HOME)
        c.add(f"jewel_balance_hole_{tag}", put(one["hole"]), what="side bearing of the balance pivot, 0.12 olive hole", material="synthetic ruby", process="grown, drilled, olive hole polished, dome and cup lapped", located="bore of the setting", held="pressed in the setting", basis="hole published, FHF/Unitas UT 6497; dome and cup ours after the usual form", blow=up(8), places=HOME)
        c.add(f"oil_capillary_{tag}", put(one["oil"]), what="oils pivot and cap jewel; the narrow gap round the hole keeps it there", material="Moebius 9010 oil", process="put on the cap jewel with an automatic oiler", located="narrowest gap between the two stones", held="its own surface tension", basis="oil published, ETA CT 6497-1; size of the drop ours, half the stone across", blow=up(9), places=HOME)
        c.add(f"jewel_balance_cap_{tag}", put(one["cap"]), what="end bearing of the pivot: takes the weight of the balance lying down", material="synthetic ruby", process="grown, flat face lapped and polished, back domed", located="recess of the setting", held="lyre spring", basis="radius and height measured in ref, dome ours", blow=up(10), places=HOME)
        c.add(f"incabloc_spring_{tag}", put(sp), what="presses the cap jewel down and gives way under a blow along the axis", material="spring bronze, gilt", process="stamped from 0.07 sheet, tumbled, bent, hardened, gilded", located="tongue in the hinge slot of the block", held="wings and feet hooked under the lip of the block", basis="outline of ETA CT 6497-1 2016 part 28-5, scaled to this block", blow=up(12), places=HOME)
    return c.save(allow=[(f"jewel_balance_{j}_{t}", o) for t in ("upper", "lower") for j, o in (("hole", f"oil_capillary_{t}"), ("cap", f"oil_capillary_{t}"), ("hole", f"shock_setting_{t}"))])


if __name__ == "__main__": main()
