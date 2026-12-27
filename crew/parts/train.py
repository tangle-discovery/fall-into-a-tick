"""Going train: centre, third and fourth wheel, each riveted on its own pinion. Every part is built about its own arbor and set in place with places=.
Radii, heights, arm widths and bores are read from the measured solids (ref, section, GEARS); the small typed numbers are bevels, sinks and the shape of the rolled rivet, which no sheet shows."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from crew.kit import *

N = 120                                          # sides of a turned pinion: 0.0004 mm off round at the centre seat, less everywhere else
RIM = 288                                        # sides of the turned faces of a wheel
MIR, ARB = "steel_black_polished", "steel_circular"
FACE, POL, CUT = "brass_circular", "brass_gilt", "brass_plain"
SHARE = .0003                                    # after the press and the rivet both metals meet in one face; drawn this far apart so that a cut shows whose is whose
SINK = .040                                      # depth of the polished sinks in the wheels
_solid = {}


# ---------------------------------------------------------------- reading the measured parts
def meas(id):
    """Measured part moved to its own arbor."""
    if id not in _solid: x, y = AT[id.split("_")[0]]; _solid[id] = ref(id).translate((-x, -y, 0))
    return _solid[id]
def rad(id, z): """Outer radius of a turned part at height z."""; q = section(meas(id), z, 0); c = np.array(outer(q).exterior.coords); return float(np.hypot(*c.T).max())
def outer(q): return max(q.geoms, key=lambda g: g.area) if q.geom_type != "Polygon" else q
def flats(id):
    """Level faces of a measured part: [(z, looks up, inner radius, outer radius), ...] from the bottom."""
    v, t, _ = faces(meas(id)); X = v[t]; n = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]); L = np.linalg.norm(n, axis=1); w = (np.abs(n[:, 2]) > .9999 * L) & (L > 1e-9); out = {}
    for x, u in zip(X[w], n[w, 2] > 0): k = (round(float(x[0, 2]), 3), bool(u)); r = np.hypot(x[:, 0], x[:, 1]); a = out.get(k, (9, 0)); out[k] = (min(a[0], r.min()), max(a[1], r.max()))
    return [(z, u, *map(float, r)) for (z, u), r in sorted(out.items())]
def stations(name):
    """Where the arbor of a pinion has its ends, its two bearing shoulders and its leaves."""
    id = name + "_pinion"; g = GEARS[id]; F = flats(id); b = meas(id).bounding_box(); J = PAR["jewels"]
    leaf = [f[0] for f in F if f[3] > g["tip_r"] - .12]; h = lambda e: J[f"{name}_{e}"][1] / 2
    low = max(f[0] for f in F if not f[1] and h("lower") - .03 < f[2] <= h("lower")); high = min(f[0] for f in F if f[1] and h("upper") - .03 < f[2] <= h("upper"))
    return dict(id=id, z0=b[2], z1=b[5], low=low, high=high, leaf=list(zip(leaf[::2], leaf[1::2])), F=F)


# ---------------------------------------------------------------- turning
def bend(a, c, b, n=6): """Round corner from a to b, drawn towards c."""; return [tuple((1 - t) ** 2 * np.array(a) + 2 * t * (1 - t) * np.array(c) + t * t * np.array(b)) for t in np.linspace(0, 1, n + 1)]
class Turn:
    """Outline of an arbor, walked from the bottom end to the top end. Each step says what finish its faces get."""
    def __init__(s, z): s.p = [(0., z)]; s.m = []
    def to(s, *pts, mat=ARB):
        for q in pts:
            if math.dist(q, s.p[-1]) > 1e-6: s.p.append((float(q[0]), float(q[1]))); s.m.append(mat)
        return s
    def solid(s): return lathe(s.p, mats=s.m + [ARB], n=N)
def pivot_end(z, r, up, c=.030):
    """Rounded, burnished end of a pivot, from the axis to the full radius (reversed at the top)."""
    d = -1 if up else 1; q = [(r * .35, z + d * .001), (r * .62, z + d * .004)] + bend((r * .72, z + d * .0065), (r * .97, z + d * .010), (r, z + d * (c + .012)), 7); return q[::-1] + [(0., z)] if up else q
def shoulder(z, p, r, up, f=.010, b=.018):
    """Square shoulder a jewel may touch: small fillet at the pivot, mirror face, broken outer edge."""
    d = -1 if up else 1; q = bend((p, z - d * f), (p, z), (p + f, z), 4) + [(r - b, z)] + bend((r - b, z), (r - b * .35, z + d * b * .35), (r, z + d * b), 2); return q[::-1] if up else q
RIVET = [(0, -.030), (.030, 0), (.052, 0)] + bend((.052, 0), (.068, .002), (.066, .020), 4) + bend((.066, .020), (.064, .045), (.034, .0465), 5) + [(.004, .047)] + bend((.004, .047), (-.018, .047), (-.027, .028), 5) + bend((-.036, -.018), (-.040, -.038), (-.060, -.038), 5)
def rivet(rs, zf, up): """Edge of the pinion rolled over the wheel. rs: radius of the seat, zf: floor of the sink in the wheel."""; d = 1 if up else -1; q = [(rs + u, zf + d * h) for u, h in RIVET]; return q if up else q[::-1]
def bowl(z, up, r, depth, r0, lip=.010):
    """Polished sink in the end of a pinion: a hollow, deepest at the arbor. Full to the axis; the arbor is put back after."""
    d = 1 if up else -1; f = z - d * depth; q = [(0, f), (r0, f)] + bend((r0 + .004, f), (r0 + (r - r0) * .55, f), (r, z - d * lip), 9) + [(r + lip, z), (r + lip + .03, z + d * .03), (0, z + d * .03)]; return lathe(q, MIR, n=N)
def leaves(gear, a, c, under=(None, None), e=.008):
    """Leaves cut the whole way, ends rounded over the tips and black polished, edges of the flanks just broken."""
    g = GEARS[gear]; t = g["tip_r"]; p = gear2(gear).simplify(.0003); s = loft(p, [(a, e), (a + e, 0), (c - e, 0), (c, e)], [MIR] * 3, MIR, MIR)
    env = [(0, a - .01), (t - .115, a - .01), (t - .115, a)] + bend((t - .11, a), (t - .012, a + .002), (t + .003, a + .075), 8); env += [(r, a + c - z) for r, z in env[::-1]]; return s ^ lathe(env, MIR, n=RIM)
def undercut(z, up, r0, r1, depth): """Groove that frees the back of the leaves."""; d = 1 if up else -1; return lathe([(r0, z + d * .001), (r0, z - d * depth), (r1 - depth * .5, z - d * depth), (r1, z + d * .001)], ARB, n=N)


# ---------------------------------------------------------------- wheels
def bev(w): return [(w * t - .06 * w * math.sin(PI * t), w * (1 - t) - .06 * w * math.sin(PI * t)) for t in np.linspace(0, 1, 4)]      # a hair of swell, as a file and wood leave it
def flare(z0, z1, w): """How far a window has opened at each height: [(z, how far)], bevelled at both faces."""; b = bev(w); return [(z0 - .02, w + .02)] + [(z0 + h, e) for e, h in b[::-1]] + [(z1 - h, e) for e, h in b] + [(z1 + .02, w + .02)]
def wheel(id, rivet_up, seat, leaf_tip, arm_bevel=.045, rim_bevel=.028, tooth=.012):
    m = meas(id); b = m.bounding_box(); z0, z1 = b[2], b[5]; q = section(m, (z0 + z1) / 2, 0); g = GEARS[id]; H = [Polygon(r) for r in outer(q).interiors]; mid_ = Point(0, 0)
    bore = max(np.hypot(*np.array(h.exterior.coords).T).max() for h in H if h.contains(mid_)); W = [np.array(h.exterior.coords) for h in H if not h.contains(mid_)]; R = np.concatenate([np.hypot(*w.T) for w in W]); hub, rim, k = float(R.min()), float(R.max()), len(W)
    s = loft(gear2(id).simplify(.0002), [(z0, tooth), (z0 + tooth, 0), (z1 - tooth, 0), (z1, tooth)], [POL] * 3, FACE, FACE); cut = []
    F = flare(z0, z1, rim_bevel); ringf = lathe([(rim + e, z) for z, e in F] + [(hub - e, z) for z, e in F[::-1]], n=RIM, mats=[POL] * 4 + [CUT] + [POL] * 4 + [POL] + [POL] * 4 + [CUT] + [POL] * 4 + [POL])
    A = [math.atan2(c.y, c.x) for c in (Polygon(w).centroid for w in W)]; half = PI / k; rm = (hub + rim) / 2; open_ = [Polygon(w).intersection(LineString(circle(rm, n=2880).exterior.coords)).length / rm / 2 for w in W]; side = rm * np.sin(half - np.array(open_))      # half an arm, read across the middle of each window
    if np.ptp(side) > .004: raise ValueError(f"{id}: arms of unequal width {side}")
    ap, far = np.mean(side) / math.sin(half), 1.6 * rim; tri = Polygon([(ap, 0), (ap + far, -far * math.tan(half)), (ap + far, far * math.tan(half))]); F = flare(z0, z1, arm_bevel)
    one = loft(tri, [(z, -e) for z, e in F], [POL] * 4 + [CUT] + [POL] * 4, POL, POL) ^ ringf; cut = [at(one, a=a) for a in A]      # wedge between two arms cut with the turned ring: the bevels meet in true mitres
    if min(c.volume() for c in cut) <= 0: raise ValueError(f"{id}: a window was lost")
    for up in (False, True):                     # one turned, polished sink a side: the rivet lies in the one, the leaves stand in the other
        z, d = (z1, 1) if up else (z0, -1); riv = up == rivet_up; r1 = hub - .22; r0 = 0 if riv else leaf_tip + .05; fl = z - d * SINK
        P = [(r0, z + d * .03), (r0, fl)] if riv else [(r0 - .04, z + d * .03), (r0 - .01, z)] + bend((r0 + .012, z - d * .022), (r0 + .022, fl), (r0 + .05, fl), 4)
        cut.append(lathe(P + bend((r1 - .045, fl), (r1 - .014, fl), (r1 - .004, z - d * .012), 5) + [(r1 + .008, z), (r1 + .038, z + d * .03)], POL, n=RIM))
    fl, d = (z1 - SINK, 1) if rivet_up else (z0 + SINK, -1); e = seat - bore; far = z0 - .1 if rivet_up else z1 + .1; cut.append(lathe([(0, far), (bore, far), (bore, fl - d * (.030 + e)), (seat + .030, fl), (seat + .06, fl + d * .03), (0, fl + d * .03)], CUT, n=N))
    return minus(s, *cut), z0, z1


# ---------------------------------------------------------------- the three arbors
def seat_of(id): m = meas(id); b = m.bounding_box(); q = section(m, (b[2] + b[5]) / 2, 0); h = [r for r in outer(q).interiors if Polygon(r).contains(Point(0, 0))][0]; return float(np.hypot(*np.array(h.coords).T).max()) - SHARE
def line(id, a, c, n): return [(rad(id, z), z) for z in np.linspace(a, c, n)]


def centre():
    S = stations("centre"); id = S["id"]; (a, _), = S["leaf"]; b = meas("centre_wheel").bounding_box(); c = b[2]; rs = seat_of("centre_wheel"); g = GEARS[id]; fl = b[5] - SINK
    step = next(f[0] for f in S["F"] if not f[1] and S["z0"] + .1 < f[0] < S["low"]); neck = max(z for z in np.linspace(S["z0"] + .2, step - .1, 400) if rad(id, z) < rad(id, step - .3) - .02)
    zg, rg, fr = (neck + step) / 2, rad(id, neck + .06) - .034, rad(id, S["low"] + .1); q = max(f[0] for f in S["F"] if not f[1] and f[0] < S["low"] - .1)      # zg, rg: middle and floor of the snap groove in the taper, where the waist of the cannon pinion is pinched (crew/parts/motion.py finds the same place). q: foot of the lower journal
    T = Turn(S["z0"]).to(*pivot_end(S["z0"], rad(id, S["z0"] + .05), 0, .04), mat=MIR).to(*line(id, S["z0"] + .06, zg - .175, 4)).to((rad(id, zg - .160), zg - .160), *bend((rg + .030, zg - .145), (rg, zg - .10), (rg, zg - .05), 5), mat=MIR)
    T.to(*bend((rg, zg + .05), (rg, zg + .10), (rg + .030, zg + .145), 5), (rad(id, zg + .18) - .004, zg + .178), (rad(id, zg + .19), zg + .188), mat=MIR).to(*line(id, zg + .20, step - .012, 3)); t = rad(id, step + .05)      # above the taper: the round seat the pipe turns on
    T.to((t - .012, step), (t, step + .012), mat=MIR).to(*line(id, step + .05, q - .012, 4), mat=MIR); p = rad(id, q + .06)
    T.to(*shoulder(q, rad(id, q - .012), p, 0, .008, .025), mat=MIR).to(*line(id, q + .06, S["low"] - .04, 3), mat=MIR).to(*shoulder(S["low"], rad(id, S["low"] - .02), fr, 0, .012, .025), mat=MIR)
    T.to((fr, a - .055), (fr - .012, a - .043), (fr - .085, a - .043), *bend((fr - .095, a - .036), (fr - .11, a - .02), (fr - .11, a + .06), 4)).to((g["root_r"] - .05, a + .2), (g["root_r"] - .05, c - .2), (rs - .03, c - .1), (rs, c - .07))
    T.to((rs, fl - .03), *rivet(rs, fl, True), mat=MIR); u, h = rad(id, S["high"] - .1), S["high"]; f = fl - .038
    T.to(*bend((u + .06, f), (u + .012, f), (u + .006, f + .04), 5), mat=MIR).to((rad(id, h - .04) + .004, h - .03), mat=ARB); p = rad(id, h + .1)
    T.to(*shoulder(h, p, rad(id, h - .04) + .002, 1, .012, .022), mat=MIR).to((p, S["z1"] - .06), *pivot_end(S["z1"], p, 1, .034), mat=MIR)
    L = minus(leaves(id, a, c), bowl(a, False, g["root_r"] + .20, .045, fr - .09)); return join(L, T.solid()), S


def third():
    S = stations("third"); id = S["id"]; (a0, a1), (b0, b1) = S["leaf"]; w = meas("third_wheel").bounding_box(); a0 = w[5]; rs = seat_of("third_wheel"); root = GEARS[id]["root_r"]; fl = w[2] + SINK; lo, hi = S["low"], S["high"]
    p = rad(id, lo - .03); R = rad(id, lo + .03); T = Turn(S["z0"]).to(*pivot_end(S["z0"], rad(id, S["z0"] + .04), 0), mat=MIR).to((p, lo - .03), *shoulder(lo, p, R, 0), mat=MIR); e = fl - .13
    T.to(*line(id, lo + .03, e - .012, 3)).to((rad(id, e) - .014, e), mat=MIR).to(*bend((rs - .075, e + .006), (rs - .085, e + .012), (rs - .085, e + .04), 4), *bend((rs - .085, fl + .02), (rs - .085, fl + .038), (rs - .07, fl + .038), 3)).to(*rivet(rs, fl, False), mat=MIR)
    T.to((rs, a0 + .1), (rs, a1 - .1)); m0, m1 = rad(id, a1 + .3), rad(id, b0 - .3); k = rad(id, a1 + .05)
    T.to((root - .055, a1 - .05), (root - .055, a1 + .030), (k - .010, a1 + .030), (k, a1 + .040), (k, a1 + .080), (k - .012, a1 + .092), mat=ARB).to(*bend((k - .012, a1 + .092), (m0 + .004, a1 + .10), (m0, a1 + .23), 9)).to((m1, b0 - .23))
    T.to(*bend((m1, b0 - .23), (m1 + .004, b0 - .10), (k - .012, b0 - .092), 9), (k, b0 - .080), (k, b0 - .040), (k - .010, b0 - .030), (root - .055, b0 - .030), (root - .055, b0 + .05)); r = rad(id, hi - .025); d = .075
    T.to((r + .02, b0 + .2), (r + .02, b1 - d - .02), (r + .012, b1 - d + .01), (r, b1 + .01)); q = rad(id, hi + .04)
    T.to(*shoulder(hi, q, r, 1), mat=MIR).to((rad(id, S["z1"] - .04), S["z1"] - .045), *pivot_end(S["z1"], rad(id, S["z1"] - .04), 1), mat=MIR)
    A = minus(leaves(id, a0, a1), undercut(a0, False, rs, rs + .07, .02)); B = minus(leaves(id, b0, b1), bowl(b1, True, root - .035, d, r + .018)); return join(A, B, T.solid()), S


def fourth():
    S = stations("fourth"); id = S["id"]; (a, c), = S["leaf"]; w = meas("fourth_wheel").bounding_box(); c = w[2]; rs = seat_of("fourth_wheel"); root = GEARS[id]["root_r"]; fl = w[5] - SINK; lo, hi = S["low"], S["high"]
    p = rad(id, lo - .03); R = rad(id, lo + .03); T = Turn(S["z0"]).to(*pivot_end(S["z0"], rad(id, S["z0"] + .04), 0, .04), mat=MIR).to(*line(id, S["z0"] + .06, lo - .03, 4), *shoulder(lo, p, R, 0), mat=MIR); d = .070; r = rad(id, a - .06)
    T.to(*line(id, lo + .03, a - .06, 3), (r, a - .02), (r - .022, a + .01), (r - .03, a + d - .01), (r - .03, a + .2), (r - .03, c - .2), (rs, c - .1)).to((rs, fl - .03), *rivet(rs, fl, True), mat=MIR); e = fl + .13; k = rad(id, e + .03)
    T.to(*bend((rs - .07, fl - .038), (rs - .085, fl - .038), (rs - .085, fl - .02), 3), *bend((rs - .085, e - .04), (rs - .085, e - .012), (rs - .075, e - .006), 4)).to((k - .014, e), (k, e + .014), mat=MIR).to(*line(id, e + .03, hi - .03, 4)); q = rad(id, hi + .04)
    T.to(*shoulder(hi, q, rad(id, hi - .03), 1), mat=MIR).to((q, S["z1"] - .05), *pivot_end(S["z1"], rad(id, S["z1"] - .04), 1), mat=MIR)
    L = minus(leaves(id, a, c), bowl(a, False, root + .075, d, r - .025), undercut(c, True, rs, rs + .07, .02)); return join(L, T.solid()), S


if __name__ == "__main__":
    C = Crew("train"); where = {n: [(*AT[n], 0, 0)] for n in ("centre", "third", "fourth")}
    size = "teeth, heights, arms and bore from the measured machine (ETA CT 6497-1 sheet); bevels, sinks, sharp window corners and tooth breaks assumed, as on hand finished wheels"
    brass = dict(material="brass", process="blanked, teeth hobbed, windows filed sharp, sinks turned and polished, faces grained in circles, gilded")
    steel = dict(material="hardened steel", process="turned from 20AP bar, leaves hobbed, hardened, leaf ends black polished, pivots burnished", located="two pivots in jewels", held="between the two jewels, with endshake")
    turned_ = "steps and tapers measured on the ETA CT 6497-1 sheet through cad/parts.py; pinion sinks, undercuts and the shape of the rolled rivet assumed"
    for n, up, job in (("centre", True, "turns once an hour and drives the third pinion"), ("third", False, "drives the fourth pinion"), ("fourth", True, "turns once a minute and drives the escape pinion")):
        s, z0, z1 = wheel(n + "_wheel", up, seat_of(n + "_wheel"), GEARS[n + "_pinion"]["tip_r"]); C.add(n + "_wheel", s, what=job, located=f"on its seat, flat against the leaves of the {n} pinion", held=f"rolled edge of the {n} pinion", moves=n, places=where[n], basis=size, blow=(0, 0, 3 if up else -3), **brass)
    for n, f, job in (("centre", centre, "takes the pull of the barrel, carries the centre wheel and the cannon pinion"), ("third", third, "driven by the centre wheel, carries the third wheel"), ("fourth", fourth, "driven by the third wheel, carries the fourth wheel; its long lower pivot carries the seconds hand")):
        s, S = f(); C.add(n + "_pinion", s, what=job, moves=n, places=where[n], basis=turned_, **steel)
    C.save()
