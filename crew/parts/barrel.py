#!/usr/bin/env python3
"""Barrel and mainspring: drum, lid, arbor, spring, its bridle and rivets, grease and oil. python crew/parts/barrel.py
Built about the barrel axis and set down at AT['barrel']. Angle 0 is +x. The hook of the arbor and the slot of the lid lie at 0, the rivets of the bridle at 180 degrees, so one plane, y = 8.369, cuts them all."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from crew.kit import *

X, Y = AT["barrel"]; HERE = [(X, Y, 0, 0)]; ms = PAR["mainspring"]; W, T, LEN = ms["width"], ms["thickness"], ms["length"]; R = ms["barrel_bore"] / 2; RC = ms["arbor_core_diameter"] / 2
BP = "bevel_polished"; BC = "brass_circular"; BG = "brass_gilt"; BR = "brass_plain"; ST = "steel_plain"; SP = "steel_black_polished"; SC = "steel_circular"; N = 360; n = 144
TURN = {g: -pose(g) for g in ("barrel", "mainspring")}      # save() turns these groups to the pose of the picture: what must lie in the cut is set back by as much


# ---------------------------------------------------------------- heights and radii, read from the measured parts
_half = {}
def half(id, a=2.2):
    """Measured part cut by a half plane through the barrel axis, as a flat shape (r, z)."""
    if id not in _half:
        q = Polygon()
        for p in at(ref(id), -X, -Y).rotate((0, 0, -math.degrees(a))).rotate((-90, 0, 0)).slice(0).to_polygons(): q = q.symmetric_difference(Polygon(np.array(p)).buffer(0))
        _half[id] = q
    return _half[id]
def _cut(id, line, k): g = line.intersection(half(id)); return [tuple(sorted(round(p[k], 4) for p in s.coords)) for s in ([g] if g.geom_type == "LineString" else g.geoms) if s.length > 1e-6]
def heights(id, r): return _cut(id, LineString([(r, -9), (r, 9)]), 1)[0]
def radii(id, z): return _cut(id, LineString([(0, z), (12, z)]), 0)[0]
rnd = lambda v: round(v, 3)                                                          # the measured rounds are many sided: back to the drawn radius

ZB, ZF = heights("barrel", 4.); ZH = heights("barrel", .9)[0]; ZL = heights("barrel", R + .08)[1]; ZT = heights("barrel", R + .30)[1]; ZG = heights("barrel", GEARS["barrel_teeth"]["root_r"] - .05)[0]      # underside, floor, boss, ledge of the lid, top, underside of the teeth
RO = 7.849 if abs(radii("barrel", -1.)[1] - 7.849) < .006 else radii("barrel", -1.)[1]; RB = .505; RH = 1.18; RS = rnd(radii("barrel", (ZL + ZT) / 2)[0])      # wall, bearing bore, boss, seat of the lid
C0, C1 = heights("barrel_cover", 4.); C2 = heights("barrel_cover", 1.3)[1]; RK = rnd(radii("barrel_cover", (C0 + C1) / 2)[1]); RKB = 1.11; RKO = 1.40                               # lid: under, top, boss top, rim, bore, boss
az = lambda r: heights("barrel_arbor", r); A0 = REF["barrel_arbor"]["lo"][2]; A5 = REF["barrel_arbor"]["hi"][2]; A1 = az(.95)[0]; A2 = az(1.3)[1]; A3 = az(.95)[1]; RP = .485; RU = 1.09; RQ = .90; Q = .74; RT = .374; ZH0 = .28      # arbor: ends, core, shoulder of the square, pivots, square, thread
SZ0, SZ1 = REF["mainspring"]["lo"][2], REF["mainspring"]["hi"][2]; ZM = (SZ0 + SZ1) / 2      # the spring, standing clear of floor and lid


# ---------------------------------------------------------------- the spring: one line from eye to end
TS, TE = -.50, None                                                                  # the strip begins half a radian before the hook
G0 = .006; H = T + .004; BL = .70; RIV = .10                                         # play between wound coils; step the bridle takes; length of the bridle and place of its rivets from the end, radians
sm = lambda x: np.clip(x, 0, 1) ** 3 * (10 - 15 * np.clip(x, 0, 1) + 6 * np.clip(x, 0, 1) ** 2)
def line(turns_on, tc=None, dense=400):
    """Centre line (angle, radius). The coils near the arbor and near the wall lie G0 apart; the free turns between them are where the rest of the room is. Length and both ends are given, the place of the free turns follows."""
    te = math.pi + RIV + 2 * math.pi * turns_on; th = np.linspace(TS, te, int((te - TS) / (2 * math.pi) * dense)); r0 = RC + .006 + T / 2; r1 = R - .006 - T / 2; p = (T + G0) / (2 * math.pi)
    def curve(tc):
        g = np.exp(-np.abs((th - tc) / 17.) ** 2.6); I = np.r_[0, np.cumsum((g[1:] + g[:-1]) / 2 * np.diff(th))]; b = r0 + p * (th - TS) + (r1 - r0 - p * (te - TS)) * I / I[-1]; P = 2 * math.pi
        # near the arbor: the first turn lies on the round core and climbs over its own end; near the wall: the last turn lies on the wall, and steps in where the bridle sits behind it
        f = (th - TS) % P; ei = P * p * (sm((f - P + 1.5) / 1.35) - f / P); q = (te - th) % P; eo = P * p * (q / P - sm((q - P + 1.25) / 1.25)) - H * (1 - sm((q - .28) / .42)) - H * sm((q - P + 1.25) / 1.25)
        wi = 1 - sm((b - 2.9) / 1.6); wo = sm((b - 5.4) / 1.35); return b + ei * wi + eo * wo
    def length(r): x, y = r * np.cos(th), r * np.sin(th); return np.hypot(np.diff(x), np.diff(y)).sum()
    lo_, hi_ = TS + 15, te - 5
    for _ in range(40): m = (lo_ + hi_) / 2; lo_, hi_ = (m, hi_) if length(curve(m)) > LEN else (lo_, m)      # free turns further out leave more strip on the arbor, and less length in all
    return th, curve((lo_ + hi_) / 2), (lo_ + hi_) / 2, length(curve((lo_ + hi_) / 2))


DOWN = (R - math.sqrt(R * R - LEN * (T + G0) / PI)) / (T + G0); FULL = (math.sqrt(RC * RC + LEN * (T + G0) / PI) - RC) / (T + G0)      # turns in the strip when it all lies on the wall, and when it is all on the arbor
TURNS = round(DOWN + .7 * (FULL - DOWN) + (TS - PI - RIV) / (2 * PI))                     # about 70 percent wound; whole turns, so the rivets stay opposite the hook
TH, RR, _, LEN_IS = line(TURNS); TE = TH[-1]; TIP = math.pi + RIV - BL; COILS = (TE - TS) / (2 * PI); WOUND = (COILS - DOWN) / (FULL - DOWN); GAP = np.interp(TH[TH < TE - 2 * PI] + 2 * PI, TH, RR) - RR[TH < TE - 2 * PI] - T
if GAP.min() < .003 or abs(LEN_IS - LEN) > .5: raise ValueError(f"the spring does not fit: length {LEN_IS:.1f} for {LEN}, smallest gap {GAP.min():.4f}")
def bent(a): """Angles after the pose is taken off, for things that turn with the drum."""; return a + TURN["barrel"]


def strip(th, r, t, hw, zm, mat, e=.045, turn=0.):
    """Rolled strip on edge along r(th), t thick, half as high as hw(th), its two edges rounded by e."""
    x, y = r * np.cos(th + turn), r * np.sin(th + turn); d = np.c_[np.gradient(x), np.gradient(y)]; d /= np.linalg.norm(d, axis=1)[:, None]; nn = np.c_[d[:, 1], -d[:, 0]]; h = np.broadcast_to(hw, x.shape); q = [(math.cos(a), math.sin(a)) for a in np.linspace(0, PI / 2, 4)]
    P = [(t / 2 - e + e * c, e * s - e) for c, s in q] + [(-t / 2 + e - e * c, e * s - e) for c, s in q[::-1]]; P = [(u, v, 1) for u, v in P] + [(u, v, -1) for u, v in P[::-1]]; m = len(P); k = len(x)
    V = np.concatenate([np.c_[x + nn[:, 0] * u, y + nn[:, 1] * u, zm + s * (h + v)] for u, v, s in P]); T_ = []; i = np.arange(k - 1)
    for j in range(m): w = (j + 1) % m; T_ += [np.c_[j * k + i, w * k + i, w * k + i + 1], np.c_[j * k + i, w * k + i + 1, j * k + i + 1]]
    T_ = np.concatenate(T_ + [np.array([[0, (j + 1) * k, j * k] for j in range(1, m - 1)]), np.array([[k - 1, j * k + k - 1, (j + 1) * k + k - 1] for j in range(1, m - 1)])]); X_ = V[T_]
    vol = np.einsum("ij,ij->i", X_[:, 0], np.cross(X_[:, 1], X_[:, 2])).sum(); return solid(V, T_ if vol > 0 else T_[:, ::-1], mat)
def even(a, b, f, sag=.0012):
    """Angles from a to b, close enough together that no chord leaves the curve by more than sag."""
    o = [a]
    while o[-1] < b: r = f(o[-1]); o.append(o[-1] + math.sqrt(8 * r * sag) / r)
    return np.array(o[:-1] + [b]) if b - o[-2] > .3 * (o[-1] - o[-2]) else np.array(o[:-2] + [b])
def nose(s, c, h):
    """Half height of a strip s away from its end, corners rounded by c."""
    s = np.clip(s, 0, c); return h - c + np.sqrt(np.maximum(0, c * c - (c - s) ** 2))
def round_ends(th, r, c, first=True, last=True):
    """Adds stations at the ends so the rounded corners are smooth."""
    w = c / r * (1 - np.cos(np.linspace(0, PI / 2, 9))); return np.unique(np.r_[th[0] + w if first else [], th[(th > th[0] + (w[-1] if first else 0)) & (th < th[-1] - (w[-1] if last else 0))], th[-1] - w if last else [], th[0], th[-1]])


def mainspring():
    f = lambda a: float(np.interp(a, TH, RR)); th = round_ends(even(TS, TE, f), 3.0, .3); r = np.interp(th, TH, RR); s = np.minimum((th - TS) * r[0], (TE - th) * r[-1]); w = turn(strip(th, r, T, nose(s, .3, W / 2), ZM, "mainspring"), TURN["mainspring"])
    eye = along_x(prism(soften(rect(-HE - EYE_W / 2, EYE0, -HE + EYE_W / 2, EYE1), 0, .12), 1.8, 2.6, mat="mainspring"), 0, 0, 0) ^ prism(circle(RC + T + .0095, n=720), -9, 9, mat="mainspring")      # the punch goes through the first turn only
    return minus(w, turn(eye, TURN["mainspring"]), *[rivet_hole(g, "mainspring") for g in RIVZ])


# ---------------------------------------------------------------- hook, eye, notch, bridle, rivets
HE = ZM; HOOK_H = .62; EYE_W = .74; EYE0, EYE1 = -.232, .70                               # hook and eye, height and length along the strip
RIVZ = (ZM - .40, ZM + .40); RI0 = R - .006 - H - T; RI1 = R - .006                    # the two rivets, and the inner and outer face of the stack they hold
def riv(d, z, mat):
    L = RI1 - RI0; o = .02 if d > 0 else 0; q = lathe([(0, -o), (.24 + d + o, -o), (.13 + d, .12), (.13 + d, L - .12), (.24 + d + o, L + o), (0, L + o)], mat, n=48); return along_x(q, RI0, 0, z)
def rivet_hole(z, g): return turn(riv(.0015, z, "mainspring") ^ tube(RI0 - .004, 9, -9, 9, "mainspring"), PI + TURN[g])
def rivets(): return [turn(riv(-.0005, z, ST), PI + TURN["barrel"]) for z in RIVZ]
def bridle_out(th): return R - .006 + H * sm((TE - th - .28) / .42)
def bridle():
    th = round_ends(even(TE - BL, TE, lambda a: R, .0006), R, .35); h = nose(np.minimum((th - th[0]) * R, (TE - th) * R), .35, W / 2 - .03); return minus(turn(strip(th, bridle_out(th) - T / 2, T, h, ZM, "spring_steel", turn=0), TURN["barrel"]), *[rivet_hole(z, "barrel") for z in RIVZ])


def drum():
    g = gear2("barrel_teeth").simplify(.0004); r = 7.60
    P = [(RB + .035, ZH, SP), (RH - .04, ZH, BP), (RH, ZH + .04, BG), (RH, ZB, BC), (1.72, ZB, BP), (1.77, ZB + .05, BC), (6.70, ZB + .05, BP), (6.75, ZB, BC), (RO - .05, ZB, BP), (RO, ZB + .05, BG), (RO, ZG + .20, BG), (r + .06, ZG + .20, BG), (r + .06, ZT, BC),
         (RS + .025, ZT, BP), (RS, ZT - .025, BR), (RS, ZT - .085, BR), (RS + .04, ZT - .15, BR), (RS + .04, ZL + .03, BR), (RS + .025, ZL, BC), (R + .02, ZL, BP), (R, ZL - .02, BR), (R, ZF + .06, BR), (R - .06, ZF, BC), (1.09, ZF, BP), (RB + .035, ZF, BP), (RB, ZF - .035, BP), (RB, ZH + .035, BP)]
    b = lathe([p[:2] for p in P], mats=[p[2] for p in P], n=N); t = prism(g.difference(circle(r, n=N)), ZG, ZT, .02, .02, BC, side=BG, bot=BC)
    q = np.linspace(BL + .0006, .24, 90); f = np.minimum(R - .012 + (RS - R + .012) * sm((q - .24) / .42), RS); q, f = q[f > R + .001], f[f > R + .001]; a = bent(TE % (2 * PI) - q)
    notch = prism(Polygon(np.r_[np.c_[f * np.cos(a), f * np.sin(a)], np.c_[(R - .065) * np.cos(a), (R - .065) * np.sin(a)][::-1]]).buffer(0), ZF, ZL + .1, mat=BR)
    v = lathe([(7.86, ZT + .01), (7.90, ZT - .03), (7.94, ZT + .01)], BP, n=N)      # a line turned between rim and teeth
    return minus(b + t, notch, v)


def lid():
    P = [(RKB + .03, C0, BC), (RK - .03, C0, BP), (RK, C0 + .03, BP), (RK + .034, C0 + .062, BP), (RK + .034, C0 + .078, BP), (RK - .006, C0 + .13, BR), (RK - .006, C1 - .035, BP), (RK - .04, C1, BC), (6.82, C1, BP), (6.785, C1 - .035, BP), (6.615, C1 - .035, BP), (6.58, C1, BC),
         (1.90, C1, BP), (1.87, C1 - .03, BP), (RKO, C1 - .03, BG), (RKO, C2 - .035, BP), (RKO - .035, C2, BP), (RKB + .035, C2, BP), (RKB, C2 - .035, BP), (RKB, C0 + .03, BP)]
    s = lathe([p[:2] for p in P], mats=[p[2] for p in P], n=N); q = soften(rect(R - .25, -.5, R + 1, .5), 0, .08); return s - turn(prism(q, C0 - 1, C1 + 1, mat=BR) + loft(grow(q, .03), [(C1 - .03, .03), (C1 + .01, -.01)], [BP], BP, BP), TURN["barrel"])


PITCH = .25; THREAD_A = 0.; THREAD_Z = REF["screw_ratchet_wheel"]["lo"][2]                                          # S 1.00 x 0.25, start of the thread as the ratchet screw has it
def arbor():
    P = [(0, A0, SP), (RP - .045, A0, BP), (RP, A0 + .05, SP), (RP, A1, SP), (1.0, A1, BP), (1.02, A1 + .02, SC), (RC - .06, A1 + .02, BP), (RC, A1 + .08, SC), (RC, A2 - .07, BP), (RC - .06, A2 - .015, SC), (1.40, A2 - .015, BP), (1.38, A2 + .001, SP), (RU, A2 + .001, SP), (RU, A3 - .038, BP), (RU - .04, A3, SP), (0, A3, SP)]
    b = lathe([p[:2] for p in P], mats=[p[2] for p in P], n=n); top = prism(rect(-Q, -Q, Q, Q), A3 - .3, A5, .035, mat=SP, side=SP) ^ lathe([(0, A3 - .4), (RQ, A3 - .4), (RQ, A5 - .035), (RQ - .035, A5), (0, A5)], mats=[SP, BP, BP, SP, SP], n=n)
    k = RC + .006 + T - .012; fy = lambda x: EYE0 + .004 + (k - x) * .25                     # the working face leans over the edge of the eye, so the pull seats it
    back = [(RC - .10 + (k - RC + .10) * math.cos(t), .02 + .46 * math.sin(t)) for t in np.linspace(0, PI / 2, 24)]; hook = prism(soften(Polygon([(RC - .5, .48), (RC - .5, fy(RC - .5)), (k, fy(k))] + back), 0, .012), HE - HOOK_H / 2, HE + HOOK_H / 2, .02, .02, SP) ^ along_x(prism(soften(rect(-HE - HOOK_H / 2, EYE0 + .004, -HE + HOOK_H / 2, 1), 0, .10), RC - .6, RC + 1, mat=SP))
    sink = prism(soften(Polygon([(RC + .4, -.62), (RC - .13, -.62), (RC - .13, fy(RC - .13)), (RC + .4, fy(RC + .4))]), 0, .06), HE - .42, HE + .42, mat=ST); hole = lathe([(0, ZH0 - .10), (RT, ZH0 + .08), (RT, A5 - .16), (RT + .16, A5 + .0), (RT + .16, A5 + .2), (0, A5 + .2)], mats=[ST, ST, BP, BP, BP, BP], n=96)
    th = at(thread(.506, PITCH, THREAD_Z, A5 + .2, n=48), a=THREAD_A); return minus(minus(b + top, sink) + hook, hole, th)


# ---------------------------------------------------------------- grease and oil
def film(r0, r1, z, up, seed, hmax=.017):
    """A smear of grease on a flat face: thickness and both edges uneven, from a fixed seed, dying away at a wet edge."""
    g = np.random.default_rng(seed); K = 300; M = 26; a = np.arange(K) * 2 * PI / K; wave = lambda ks, amp: sum(amp * 1.5 / k ** .9 * g.normal() * np.cos(k * a + g.uniform(0, 7)) for k in ks)
    A = r0 + .12 + np.clip(wave(range(2, 26), .10), -.11, .5); B = r1 - .16 - np.clip(wave(range(2, 30), .16), -.15, .8); u = (1 - np.cos(np.linspace(0, PI, M))) / 2; rr = A[None] + (B - A)[None] * u[:, None]; h = np.zeros((M, K))
    for _ in range(26): k, w = g.integers(0, 14), g.uniform(2, 11); h += g.normal() * np.cos(k * a[None] + w * rr + g.uniform(0, 7))
    h = .0125 + .0035 * np.clip(h / h.std(), -2, 2) * .8; h = np.minimum(h, hmax) * np.sqrt(np.clip(np.minimum(rr - A, B - rr) / .06, 0, 1)); s = 1 if up else -1; i = np.arange(K); j = (i + 1) % K; V = np.c_[(rr * np.cos(a)).ravel(), (rr * np.sin(a)).ravel(), (z + s * (h + .0006)).ravel()]
    F = [t for m in range(M - 1) for t in (np.c_[m * K + i, (m + 1) * K + i, (m + 1) * K + j], np.c_[m * K + i, (m + 1) * K + j, m * K + j])]; l = (M - 1) * K; F += [np.c_[i, l + j, l + i], np.c_[i, j, l + j]]; F = np.concatenate(F); X_ = V[F]; vol = np.einsum("ij,ij->i", X_[:, 0], np.cross(X_[:, 1], X_[:, 2])).sum(); return turn(solid(V, F if vol > 0 else F[:, ::-1], "grease"), TURN["barrel"])
def hollow(p, q, d, k=7):
    """Points from p to q along an arc that sags d to the left: the skin of a drop between two walls."""
    (a, b), (c, e) = p, q; L = math.hypot(c - a, e - b); return [(a + (c - a) * t - (e - b) / L * d * 4 * t * (1 - t), b + (e - b) * t + (c - a) / L * d * 4 * t * (1 - t)) for t in np.linspace(0, 1, k)]
def oils():
    low = hollow((RP + .0012, A0 + .062), (RB - .0035, A0 + .045), .005) + [(RB - .0035, ZH - .0635), (RB + .0445, ZH - .0125), (RB + .0475, ZH - .0094)] + hollow((.80, ZH - .0094), (.80, ZH - .0008), .006) + [(RB + .036, ZH - .0008), (RB - .0012, ZH + .036)] + hollow((RB - .0012, ZF - .075), (RP + .0012, ZF - .055), .005)
    zu = C2 + .037; fl = PAR["stack"]["ratchet_floor"] - .10
    top = hollow((RU + .0012, C0 + .07), (RKB - .0012, C0 + .05), .005) + [(RKB - .0012, C2 - .036), (RKB + .036, C2 + .0008)] + hollow((1.33, C2 + .0008), (1.33, zu - .001), .02) + [(RU + .006, zu - .001), (RU + .006, fl - .0155), (RU + .0225, fl + .001)] + hollow((RU + .085, fl + .001), (RU + .0012, fl + .075), .018)
    return lathe(low, "oil", n=n), lathe(top, "oil", n=n)


if __name__ == "__main__":
    c = Crew("barrel"); turned = "turned from brass bar"
    c.add("barrel", drum(), what="holds the mainspring and drives the centre pinion with its 88 teeth", material="brass, gilt", process=turned + ", teeth hobbed, wall notched on a slotting tool, faces grained in circles, edges polished", located="on the lower pivot of the arbor", held="between plate and barrel bridge, by the arbor", moves="barrel", places=HERE, blow=(0, 0, -6),
          basis="published: bore 14.65 (sheet UT 6.1, 1981). Measured: 88 teeth, outer steps (ETA sheet 2016 p6). Assumed: the undercut for the lid, the notch in the wall, the shallow ring turned in the underside, broken edges")
    c.add("barrel_cover", lid(), what="closes the drum and carries the upper bearing on the arbor", material="brass, gilt", process=turned + ", grooves turned and polished, slot milled, faces grained in circles", located="on the ledge of the drum", held="its rim snaps under the lip of the drum", moves="barrel", places=HERE, blow=(0, 0, 9), basis="measured: outer size and boss (ETA sheet 2016 p6). Assumed: the snap rim, the turned groove, the slot for a screwdriver")
    c.add("barrel_arbor", arbor(), what="takes the winding from the ratchet wheel and pulls the inner end of the spring round", material="hardened steel", process="turned, square and hook milled, bored and tapped, hardened, pivots polished", located="lower pivot in the plate, upper in the barrel bridge", held="between plate and barrel bridge", moves="winding", places=HERE, blow=(0, 0, 3), basis="published: core 4.30 (sheet UT 6.1, 1981). Measured: pivots, shoulders and square (ETA sheet 2016 p6). Assumed: shape of the hook, thread S 1.00 x 0.25")
    c.add("mainspring", mainspring(), what=f"the store of energy: {LEN} mm of strip, {T} thick, {100 * WOUND:.0f} percent wound", material="spring alloy", process="rolled, eye punched, heat set", located="wound on the core of the arbor and along the wall of the drum", held="its eye on the hook of the arbor, its outer end by the bridle", moves="mainspring", places=HERE, blow=(0, 0, 6), basis=f"published: {W} x {T} x {LEN} (sheet UT 6.1, 1981). Computed: {COILS:.1f} turns in this pose, between {DOWN:.1f} let down and {FULL:.1f} full. Assumed: how the free turns lie, play of {G0} between wound coils, the eye, the rounded edges")
    c.add("bridle", bridle(), what="springs into the notch of the wall and holds the outer end of the spring", material="spring steel strip", process="cut from strip, bent, drilled", located="its free end in the notch of the drum", held="two rivets through the end of the spring", moves="barrel", places=HERE, blow=(-3, 0, 6), basis="assumed: a manual watch needs a fixed outer end; length and form are ours")
    for i, s in enumerate(rivets()): c.add(f"bridle_rivet_{i + 1}", s, what="joins bridle and spring", material="soft steel", process="turned, set flush on both sides", located="hole through bridle and spring", held="its two sunk heads", moves="barrel", places=HERE, blow=(-3, 0, 6), basis="assumed")
    c.add("grease_floor", film(RC + .1, R - .08, ZF, True, 11), what="lets the lower edges of the coils slide on the floor", material="grease", process="spread thin with a brush", located="on the floor of the drum", held="its own stickiness", moves="barrel", places=HERE, basis="assumed: place and thickness")
    c.add("grease_lid", film(RC + .1, R - .08, C0, False, 12), what="lets the upper edges of the coils slide under the lid", material="grease", process="spread thin with a brush", located="under the lid", held="its own stickiness", moves="barrel", places=HERE, blow=(0, 0, 9), basis="assumed: place and thickness")
    lo_, up_ = oils()
    c.add("oil_lower", lo_, what="oils the lower pivot of the arbor in plate and drum", material="Moebius HP-1300", process="set with an oiler", located="between pivot, plate and boss", held="surface tension in the narrow gap", places=HERE, blow=(0, 0, 3), basis="published: oil at both ends of the arbor (ETA sheet 2016 p14, p15). Assumed: shape of the drop")
    c.add("oil_upper", up_, what="oils the upper pivot of the arbor in lid and bridge", material="Moebius HP-1300", process="set with an oiler", located="between arbor, lid and bridge", held="surface tension in the narrow gap", places=HERE, blow=(0, 0, 3), basis="published: oil at both ends of the arbor (ETA sheet 2016 p14, p15). Assumed: shape of the drop")
    c.save()
