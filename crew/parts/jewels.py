#!/usr/bin/env python3
"""The ten pressed jewels of plate and bridges, and the oil they hold.

Each stone is one turned solid: flat faces, olive hole, round oil cup on the outer face, bevelled rim. Sizes from movement.yaml `jewels`, heights from ref.
Each drop is one turned solid too. Its free surface is worked out, not drawn: at this size weight does nothing (0.4 mm against a capillary length of 1.9 mm), so the
surface has one mean curvature all over, r sin(slope) = k r^2 / 2 + C, and meets steel and ruby at the contact angle. The wetted wall goes WET into the ruby, so light
passes from oil to stone without a film of air between them; GAP of air stays at the steel, which turns.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from crew.kit import *

SAG = .0006             # a round stays this close to true
WET, GAP = .0005, .001  # oil into the ruby, air at the steel
ANGLE = math.radians(20)        # contact angle of oil on clean ruby and steel: assumed
FILL = .30              # share of the cup's room that is oil: assumed; 0.3 to 0.5 is what drawings/limits.csv allows. Less where the pivot is too short or the cup too steep to hold it
TIP = math.radians(12)   # a drop stopped by the end of the pivot still falls away from it by this much
CUP = .66               # oil cup over outside: 1.30 of 1.97 mm, measured, LOOK.md line 9
OILS = dict(centre="slow_pivots", third="slow_pivots", fourth="fast_pivots", escape="fast_pivots")      # which oil where: movement.yaml `oil`. Pallet pivots carry no mark on the ETA sheet: dry
HOME = dict(centre="barrel bridge", pallet="pallet bridge")


def bisect(f, a, b, n=60):
    fa = f(a)
    for _ in range(n):
        m = (a + b) / 2; fm = f(m)
        if (fm > 0) == (fa > 0): a, fa = m, fm
        else: b = m
    return (a + b) / 2


def pivot(arbor, axis, D):
    """Radius of the pivot at depth d, read from the corners of the measured arbor. At the shoulder two radii share one height: the pivot is the smaller one."""
    m = ref(arbor).to_mesh64(); v = np.array(m.vert_properties)[:, :3]; r = np.hypot(v[:, 0] - axis[0], v[:, 1] - axis[1]); d = np.round(D(v[:, 2]), 4); P = sorted((q, (r[d == q].max() if q > 0 else r[d == q].min())) for q in np.unique(d) if q > -.12)
    d, r = np.array(P).T; return lambda q: float(np.interp(q, d, r)), d, r


class Stone:
    """Outline of one jewel in (r, d): d = 0 at the inner face, where the shoulder of the arbor runs, d = H at the outer face with the cup."""
    def __init__(s, o, hole, H, floor):
        s.r, s.h, s.H = o / 2, hole / 2, H; s.rim = max(s.h + .17, CUP * s.r); s.dep = H - floor
        if s.h < .4 * s.r: s.cx = 0.; a = s.h; s.R = math.sqrt(((s.rim ** 2 - a ** 2 - s.dep ** 2) / (2 * s.dep)) ** 2 + s.rim ** 2)       # ball on the axis, through the rim and the floor at the hole
        else: s.cx = s.h; w = s.rim - s.h; s.R = (w * w + s.dep ** 2) / (2 * s.dep)      # wide hole: a round groove along it
        s.cz = H + math.sqrt(s.R ** 2 - (s.rim - s.cx) ** 2)
        s.L = floor; s.m = floor / 2; s.Ro = s.m ** 2 / (2 * .05 * floor)       # olive: opens by a twentieth of its length at each end
        s.e_in, s.e_out = .016, .022                                              # rounded edges of the hole
        s.d_in = bisect(lambda d: s.off(d, s.e_in)[1] - s.e_in, -.01, s.m); s.d_out = bisect(lambda d: math.dist(s.off(d, s.e_out), (s.cx, s.cz)) - s.R - s.e_out, s.m, s.H)
        s.c_in = s.off(s.d_in, s.e_in); s.c_out = s.off(s.d_out, s.e_out)
        u = (s.c_out[0] - s.cx, s.c_out[1] - s.cz); s.r_cup = s.cx + u[0] / math.hypot(*u) * s.R                                         # where the rounded edge runs into the cup
    def bore(s, d): return s.h + (d - s.m) ** 2 / (2 * s.Ro)
    def off(s, d, e): t = (d - s.m) / s.Ro; q = math.hypot(1, t); return s.bore(d) + e / q, d - e * t / q
    def cup(s, r): return s.cz - math.sqrt(s.R ** 2 - (r - s.cx) ** 2)
    def slope(s, r): return math.asin((r - s.cx) / s.R)
    def wall(s, r1, phi, e=0., k=(6, 11, 8, 18)):
        """The wall the oil wets, from angle phi round the inner edge up to radius r1 in the cup, e deep in the ruby."""
        cx, cz = s.c_in; a1 = PI + math.atan((s.d_in - s.m) / s.Ro); a1 = math.atan2(s.d_in - cz, s.bore(s.d_in) - cx) % (2 * PI); a0 = 1.5 * PI - phi; A = [(cx + (s.e_in - e) * math.cos(t), cz + (s.e_in - e) * math.sin(t)) for t in np.linspace(a0, a1, k[0])]
        B = [s.off(d, e) for d in np.linspace(s.d_in, s.d_out, k[1])][1:-1]
        cx, cz = s.c_out; b0 = math.atan2(s.d_out - cz, s.bore(s.d_out) - cx) % (2 * PI); u = math.atan2(s.cz - cz, s.cx - cx) % (2 * PI); C = [(cx + (s.e_out - e) * math.cos(t), cz + (s.e_out - e) * math.sin(t)) for t in np.linspace(b0, u, k[2])]
        t0, t1 = s.slope(s.r_cup), s.slope(r1); D = [(s.cx + (s.R + e) * math.sin(t), s.cz - (s.R + e) * math.cos(t)) for t in np.linspace(t0, t1, k[3])][1:]; return A + B + C + D
    def rim_(s, c0, c1, e=.004):
        """Outer side from the inner face up to the outer face: two bevels, corners broken."""
        P = [(s.r - c0, 0), (s.r, c0), (s.r, s.H - c1), (s.r - c1, s.H)]; out = []
        for a, p, b in zip([(0, 0)] + P, P, P[1:] + [(0, s.H)]):
            p, a, b = map(np.array, (p, a, b)); u = (a - p) / np.linalg.norm(a - p); w = (b - p) / np.linalg.norm(b - p); t = e * math.tan((PI - math.acos(u @ w)) / 2); c = p + (u + w) / np.linalg.norm(u + w) * e / math.sin(math.acos(u @ w) / 2)
            q0, q1 = p + u * t - c, p + w * t - c; out += [p + u * (t + .002)] + [c + (q0 * math.sin((1 - f) * g) + q1 * math.sin(f * g)) / math.sin(g) for g in [math.acos(q0 @ q1 / e / e)] for f in (0, .5, 1)] + [p + w * (t + .002)]
        return [tuple(q) for q in out]
    def outline(s):
        w = s.wall(s.rim, 0.); return [(w[0][0] + .002, 0.)] + s.rim_(.04, .05) + [(s.rim + .002, s.H), (s.rim, s.H), (s.rim - .002, s.cup(s.rim - .002))] + w[:-1][::-1]


def surface(a, sa, c, sc, n=30):
    """Free surface between the pivot at radius a (slope sa) and the wall at c (slope sc), heights from the wall. One mean curvature: r sin(slope) = k r r / 2 + C."""
    k = 2 * (c * math.sin(sc) - a * math.sin(sa)) / (c * c - a * a); C = a * math.sin(sa) - k * a * a / 2; f = lambda r: k * r / 2 + C / r
    r = a + (c - a) * (1 - np.cos(np.linspace(0, PI, 2001))) / 2; t = f(r); g = t / np.sqrt(1 - np.minimum(t * t, .999999)); h = np.r_[0, np.cumsum((g[1:] + g[:-1]) / 2 * np.diff(r))]; h -= h[-1]; j = np.round(np.linspace(0, 2000, n)).astype(int); return list(zip(r[j], h[j])), k


def vol(P): P = np.array(P); Q = np.roll(P, -1, 0); x = P[:, 0] * Q[:, 1] - Q[:, 0] * P[:, 1]; return abs(PI / 3 * ((P[:, 0] + Q[:, 0]) * x).sum())      # of an outline turned round the axis


class Drop:
    def __init__(s, st, steel, end):
        """steel(d): radius of the pivot; end: height where its side stops."""
        s.st, s.steel, s.end = st, steel, end; s.phi = math.radians(40); s.room = vol([(steel(d), d) for d in np.linspace(min(end, st.H), st.d_out, 9)] + [p for p in st.wall(st.rim, 0.) if p[1] >= st.d_out] + ([(steel(st.H), st.H)] if end > st.H else [(0, st.H), (0, end)]))
        lo = st.r_cup + .01; hi = st.h + .85 * (st.rim - st.h); s.top(hi)
        if s.sa > -TIP: hi = bisect(lambda c: (s.top(c), s.sa + TIP)[1], lo, hi)      # more would flood the end of the pivot
        s.c = hi if vol(s.shape(hi)) < FILL * s.room else bisect(lambda c: vol(s.shape(c)) - FILL * s.room, lo, hi)
    def top(s, c):
        """The free surface in the cup. It climbs the pivot to the contact angle, or stops at the end of its side."""
        st = s.st; z = st.cup(c); sc = st.slope(c) - ANGLE; go = lambda t: surface(s.steel(z), t, c, sc)[0][0][1] + z; t = ANGLE - PI / 2; s.pinned = go(t) > s.end
        if s.pinned: t = bisect(lambda t: go(t) - s.end, t, .3)
        P, s.k = surface(s.steel(z), t, c, sc); s.sa = t; P = [(r, h + z) for r, h in P]; return [(s.steel(P[0][1]), P[0][1])] + P[1:]
    def foot(s):
        st = s.st; cx, cz = st.c_in; g = 1.5 * PI - s.phi; r, d = cx + st.e_in * math.cos(g), cz + st.e_in * math.sin(g); P, _ = surface(s.steel(d), -(PI / 2 - ANGLE), r, s.phi - ANGLE, 9); return [(q, d - h) for q, h in P]
    def shape(s, c, wet=0., gap=0.):
        T, F, W = s.top(c), s.foot(), s.st.wall(c, s.phi, wet); m = lambda P: [(r + gap * max(0, 1 - i / 3), d) for i, (r, d) in enumerate(P)]; T, F = m(T), m(F)
        if not wet: W = W[1:-1]
        side = [(s.steel(d) + gap, d) for d in np.linspace(T[0][1], F[0][1], 9)][1:-1]; return F + W + T[::-1] + side


C = Crew("jewels"); rows = []; press = []
for n in ("centre", "third", "fourth", "escape", "pallet"):
    x, y = AT[n]
    for e in ("lower", "upper"):
        id = f"jewel_{n}_{e}"; o, hole, th = PAR["jewels"][f"{n}_{e}"]; lo, hi = REF[id]["lo"][2], REF[id]["hi"][2]; up = e == "upper"; Z = (lambda d: lo + d) if up else (lambda d: hi - d); rad, ds, R = pivot("pallet_arbor" if n == "pallet" else n + "_pinion", (x, y), (lambda z: z - lo) if up else (lambda z: hi - z))
        tip = ds[-1]; body = rad(th / 3) * .985; full = next((bisect(lambda q: rad(q) - body, th / 3, d) for d, r in zip(ds, R) if d > th / 3 and r < body), tip)      # where the pivot ends, and where its straight side ends
        st = Stone(o, hole, th, min(th - min(.16, th * .42), tip - .06)); N = 4 * math.ceil(PI / math.acos(1 - SAG / st.r) / 4)      # the cup as deep as in ref, deeper where the pivot would not reach into it
        home = HOME.get(n, "train bridge") if up else "plate"
        C.add(id, lathe([(r, Z(d)) for r, d in st.outline()], "ruby", x, y, N), what=f"bearing for the {'upper' if up else 'lower'} pivot of the {n} arbor; its inner face takes the shoulder", material="synthetic ruby, corundum", process="flame grown, sawn, drilled, olive hole and cup polished with diamond, faces lapped",
              located=f"reamed hole in the {home}", held=f"friction, {PAR['fits']['jewel_press'] * 1000:.0f} um press", basis="outside, hole, thickness published (FHF/Unitas sheet 1981); height measured; cup width measured on a 6498; olive and edges assumed", blow=(0, 0, 6 if up else -6))
        if n not in OILS: continue
        q = Drop(st, rad, full); oil = PAR["oil"][OILS[n]]; k = f"oil_{n}_{e}"; P = q.shape(q.c, WET, GAP); V = vol(q.shape(q.c)) * 1000
        C.add(k, lathe([(r, Z(d)) for r, d in P], "oil", x, y, N), what=f"keeps steel and ruby apart at the {'upper' if up else 'lower'} {n} pivot, {V:.0f} nanolitres", material=oil, process="one drop from an oiler", located=f"cup and hole of {id}", held="surface tension", basis=f"which oil: published (ETA CT 6497-1, 2016). Fill {V / q.room / 10:.0f} percent of the cup and contact angle 20 degrees: assumed. Shape: computed", blow=(0, 0, 9 if up else -9))
        press.append((k, id)); rows.append((k, oil, V, q.room * 1000, 2 * q.c, 2 * st.rim, q.top(q.c)[0][1] - st.cup(st.r_cup), "pivot end" if q.pinned else "pivot side"))

C.save(allow=press)
print(f"{'drop':20}{'oil':18}{'nl':>6}{'cup nl':>8}{'fill':>7}{'drop dia':>10}{'cup dia':>9}{'climbs':>8}  stops at")
for r in rows: print(f"{r[0]:20}{r[1]:18}{r[2]:6.1f}{r[3]:8.1f}{r[2] / r[3]:7.0%}{r[4]:10.3f}{r[5]:9.3f}{r[6]:8.3f}  {r[7]}")
print(f"all drops {sum(r[2] for r in rows):.0f} nl. movement.yaml names the oils and gives no volume to hold this against. Pallet pivots: no oil, ETA marks none")
mine = len([k for k in C.parts if k.startswith("jewel")]); rest = [k for k in REF if k not in C.parts and ("jewel" in k or "pallet_stone" in k)]; print(f"stones: {mine} here + {len(rest)} elsewhere ({', '.join(rest)}) = {mine + len(rest)}, movement.yaml says {PAR['size']['jewels']}")
