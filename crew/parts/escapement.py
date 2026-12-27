#!/usr/bin/env python3
"""The escapement: escape wheel on its pinion, pallet fork with two ruby stones in shellac, guard pin, pallet arbor, and the oil between them.
    python crew/parts/escapement.py
Every angle and corner comes from build/geometry.json. Parts stand at the drawn zero, each about its own arbor; crew/pose.py says where the watch is caught."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from crew import kit as K
from crew.kit import *
from scipy.interpolate import CubicSpline
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
K.SEG = .0006                                                       # rounds this close to true: the lens stands at 10 to 1 here

G = GEO["escapement"]; EW, ST, FK = G["escape_wheel"], G["stones"], G["fork"]; DEG = PI / 180
A, O = LAY["escapement_frame"]["angle_rad"], LAY["escapement_frame"]["origin"]; EC = AT["escape"]; ZM = LAY["escape_plane_z"]; STEP = 2 * PI / EW["teeth"]
CEP = np.array(G["C_ep"]); PRESS = PAR["fits"]["rivet_press"] / 2
WT, FT = EW["thickness"] / 2, FK["thickness"] / 2; W0, W1, F0, F1 = ZM - WT, ZM + WT, ZM - FT, ZM + FT
BRIGHT, MIRROR, STEEL, ROUND = "bevel_polished", "steel_black_polished", "steel_plain", "steel_circular"
cross = lambda a, b: a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]
rot = lambda p, a: np.asarray(p, float) @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
step = lambda t: (lambda q: q * q * (3 - 2 * q))(np.clip(t, 0, 1))


# ---------------------------------------------------------------- lines the lens can follow
def fair(pts, corner=33, tol=.0002, long=.10, keep=()):
    """Closed loop of drawn points turned into a smooth one: corners stay, long edges stay straight, the rest is a spline through every drawn point. Returns points and the drawn edge each new edge lies on."""
    p = np.asarray(pts, float); far = [0]                              # points drawn on top of each other are one point
    for i in range(1, len(p)):
        if np.hypot(*(p[i] - p[far[-1]])) > .0022 and np.hypot(*(p[i] - p[0])) > .0022: far.append(i)
    p = p[far]; n = len(p); e = np.roll(p, -1, 0) - p; L = np.hypot(*e.T); d = e / L[:, None]; turn_ = np.abs([math.atan2(a[0] * b[1] - a[1] * b[0], a @ b) for a, b in zip(np.roll(d, 1, 0), d)])
    line = L > long; brk = [i for i in range(n) if turn_[i] > corner * DEG or line[i] or line[i - 1] or i in keep]; out = []; tag = []
    for a, b in zip(brk, brk[1:] + [brk[0] + n]):
        idx = [i % n for i in range(a, b + 1)]
        if len(idx) == 2: out.append(p[idx[0]]); tag.append(idx[0]); continue
        s = np.r_[0, np.cumsum(L[idx[:-1]])]; t0 = d[idx[0] - 1] if line[idx[0] - 1] and turn_[idx[0]] < corner * DEG else None; t1 = d[idx[-1]] if line[idx[-1]] and turn_[idx[-1]] < corner * DEG else None
        f = CubicSpline(s, p[idx], bc_type=((1, t0) if t0 is not None else (2, np.zeros(2)), (1, t1) if t1 is not None else (2, np.zeros(2)))); u = np.linspace(0, s[-1], 60 * len(idx)); v, w = f(u, 1), f(u, 2); k = np.abs(v[:, 0] * w[:, 1] - v[:, 1] * w[:, 0]) / np.maximum(np.hypot(*v.T), 1e-9) ** 3
        c = np.r_[0, np.cumsum((np.sqrt(k / (8 * tol)) + 6)[1:] * np.diff(u))]; m = max(2, int(math.ceil(c[-1]))); q = np.interp(np.linspace(0, c[-1], m + 1)[:-1], c, u); out += list(f(q)); tag += [idx[min(np.searchsorted(s, x + 1e-9) - 1, len(idx) - 2)] for x in q]
    return np.array(out), np.array(far)[tag]


def round_corner(p, tag, at_, r, k=6):
    """Rounds the corner of loop p nearest to the point at_ with radius r; the new edges get tag -1."""
    i = int(np.argmin(np.hypot(*(p - at_).T))); n = len(p); a, c, b = p[i - 1], p[i], p[(i + 1) % n]; u, v = (a - c) / np.hypot(*(a - c)), (b - c) / np.hypot(*(b - c)); h = math.acos(np.clip(u @ v, -1, 1)) / 2; t = r / math.tan(h); m = (u + v) / np.hypot(*(u + v)); o = c + m * r / math.sin(h)
    lo, hi = i, i
    while np.hypot(*(p[(lo - 1) % n] - c)) < t * 1.05: lo -= 1
    while np.hypot(*(p[(hi + 1) % n] - c)) < t * 1.05: hi += 1
    s, e = c + u * t - o, c + v * t - o; a0 = math.atan2(s[1], s[0]); da = (math.atan2(e[1], e[0]) - a0 + PI) % (2 * PI) - PI; arc = [o + r * np.array([math.cos(a0 + da * j / k), math.sin(a0 + da * j / k)]) for j in range(k + 1)]
    keep = [j % n for j in range(hi + 1, lo + n)]; j0 = tag[keep[-1]]; j1 = tag[hi % n]
    return np.array([p[j] for j in keep] + arc), np.array([tag[j] for j in keep[:-1]] + [j0] + [-1] * k + [j1])


def finer(p, tag, which, h=.009):
    """Cuts the long straight edges that `which` picks into short ones, so that a bevel can grow along them."""
    P = []; Q = []
    for a, b, t in zip(p, np.roll(p, -1, 0), tag): k = max(1, int(np.hypot(*(b - a)) / h)) if which(t) else 1; P += [a + (b - a) * i / k for i in range(k)]; Q += [t] * k
    return np.array(P), np.array(Q)


def mitre(p):
    """Vector of each corner that moves both its edges inward (to the left) by one."""
    e = np.roll(p, -1, 0) - p; e /= np.hypot(*e.T)[:, None]; n = np.c_[-e[:, 1], e[:, 0]]; m = np.roll(n, 1, 0); return (m + n) / np.maximum(1 + (m * n).sum(1), .2)[:, None]


def plate(loops, z0, z1, side, bevel, top, bot, swell=.05):
    """Flat part whose bevel may change from point to point. loops: [(points, top bevel, bottom bevel width, bottom bevel height, material of each edge)], outer loop to the left, holes to the right. The bevel swells a little, as one made by hand does."""
    V = []; T = []; M = []; caps = [([], []), ([], [])]
    for p, ct, wb, hb, ms in loops:
        n = len(p); m = mitre(p); ct, wb, hb = (np.broadcast_to(np.asarray(c, float), (n,)) for c in (ct, wb, hb)); e = np.roll(p, -1, 0) - p
        for c in (ct, wb):
            q = p + m * c[:, None]; g = ((np.roll(q, -1, 0) - q) * e).sum(1)
            if (g <= 0).any(): raise ValueError(f"a bevel folds over at {p[np.argmin(g)]}")
        row = lambda w, z: np.c_[p + m * w[:, None], z]; b = len(V)
        R = [row(wb, np.full(n, z0)), row(wb * (.5 - swell), z0 + hb * (.5 - swell)), row(wb * 0, z0 + hb), row(ct * 0, z1 - ct), row(ct * (.5 - swell), z1 - ct * (.5 - swell)), row(ct, np.full(n, z1))]
        for r in R: V += r.tolist()
        i = np.arange(n); j = (i + 1) % n
        for k in range(5):
            u, w = b + k * n, b + (k + 1) * n; T += [np.c_[u + i, u + j, w + j], np.c_[u + i, w + j, w + i]]; mt = [bevel] * n if k != 2 else list(ms); M += mt + mt
        for c, o in ((0, 0), (1, 5 * n)): caps[c][0].append(np.array(R[0 if c == 0 else 5])[:, :2]); caps[c][1].extend(range(b + o, b + o + n))
    for c, mt in ((0, bot), (1, top)):
        t = np.array(m3.triangulate(caps[c][0], allow_convex=False)); I = np.array(caps[c][1]); t = I[t]; T.append(t if c else t[:, ::-1]); M += [mt] * len(t)
    return solid(V, np.concatenate(T), M)


def sheet(rows, close_low, close_high, mat):
    """Closed solid from rings of the same count, first to last, each end closed by a point."""
    R = np.array(rows); k, n, _ = R.shape; V = np.concatenate([R.reshape(-1, 3), [close_low, close_high]]); i, j = np.meshgrid(np.arange(k - 1), np.arange(n), indexing="ij"); w = (j + 1) % n; a, b, c, d = i * n + j, i * n + w, (i + 1) * n + w, (i + 1) * n + j
    j = np.arange(n); w = (j + 1) % n; T = np.concatenate([np.c_[a.ravel(), b.ravel(), c.ravel()], np.c_[a.ravel(), c.ravel(), d.ravel()], np.c_[np.full(n, k * n), w, j], np.c_[np.full(n, k * n + 1), (k - 1) * n + j, (k - 1) * n + w]])
    x = V[T]; vol = np.einsum("ij,ij->i", x[:, 0], np.cross(x[:, 1], x[:, 2])).sum(); return solid(V, T if vol > 0 else T[:, ::-1], mat)


# ---------------------------------------------------------------- where the watch is caught: crew/pose.py says it, kit turns the parts. Here only the oil at the locked tooth has to know
PHI, PSI = pose("lever"), pose("escape"); LEVER, WHEEL = [(*O, 0, 0)], [(*EC, 0, 0)]
c = Crew("escapement")


# ---------------------------------------------------------------- escape wheel, about its own arbor
def wheel():
    n = len(EW["outline"]); per = n // EW["teeth"]; D = np.array(EW["outline"])
    if cross(D, np.roll(D, -1, 0)).sum() < 0: raise ValueError("the wheel is drawn the wrong way round")
    p, tag = fair(D); hub_r = PAR["escapement_shape"]["hub_radius"]; toe = np.array(EW["toe"]); heel = np.array(EW["heel"])
    for k in range(EW["teeth"]):
        for q, r in ((toe, .003), (heel, .005)): p, tag = round_corner(p, tag, rot(q, k * STEP), r)      # .005 at the toe would open the lock by .0015
    # which edge is which: the drawn points of one tooth are root, front, toe, impulse face, heel, back, rim
    it = int(np.argmin(np.hypot(*(D[:per] - toe).T))); front, impulse = it - 1, it
    p, tag = finer(p, tag, lambda t: t >= 0 and t % per == it + 1); e = np.roll(p, -1, 0) - p; L = np.hypot(*e.T); work = np.array([t < 0 or t % per in (front, impulse) for t in tag])
    s = np.r_[0, np.cumsum(L)[:-1]]; tot = L.sum(); W = np.flatnonzero(work | np.roll(work, 1)); near = np.min(np.abs((s[:, None] - s[W][None] + tot / 2) % tot - tot / 2), 1)          # way along the edge to the nearest working face
    top = .002 + (.015 - .002) * step(near / .05)                     # working edges hardly broken, all others bevelled
    # the back of the tooth, thinned from below so that the oil stays on the impulse face: from just behind the heel to where the back runs into the rim
    back = np.zeros(len(p)); depth = np.zeros(len(p)); H = np.array([np.argmin(np.hypot(*(p - rot(heel, k * STEP)).T)) for k in range(EW["teeth"])]); d = np.min((s[:, None] - s[H][None]) % tot, 1); f = step((d - .010) / .085) * step((.74 - d) / .22); back = top + .070 * f; depth = top + .048 * f
    mats = [MIRROR if t < 0 or t % per in (front, impulse) else STEEL for t in tag]; loops = [(rot(p, A), top, back, depth, mats)]
    for w in EW["windows"]:
        q = np.array(w); q = q[::-1] if cross(q, np.roll(q, -1, 0)).sum() > 0 else q; q, _ = fair(q); loops.append((rot(q, A), .018, .012, .012, [STEEL] * len(q)))
    s = plate(loops, W0, W1, STEEL, BRIGHT, ROUND, ROUND); b = EW["bore"] / 2 - PRESS; tip = GEARS["escape_pinion"]["tip_r"]
    sink = lathe([(0, SEAT), (tip + .014, SEAT), (tip + .014 + (W1 - SEAT) * 1.2, W1), (tip + .1, W1 + .02), (0, W1 + .02)], mats=[MIRROR, BRIGHT, BRIGHT, BRIGHT, BRIGHT])
    under = lathe([(0, W0 - .02), (hub_r - .055, W0 - .02), (hub_r - .055, W0), (hub_r - .072, W0 + .012), (0, W0 + .012)], mats=[MIRROR, BRIGHT, BRIGHT, MIRROR, MIRROR])
    bore = lathe([(0, W0 - .1), (b + LIP, W0 - .1), (b + LIP, W0 + .012), (b, W0 + .012 + LIP), (b, W1 + .1), (0, W1 + .1)], mats=[STEEL, STEEL, BRIGHT, STEEL, STEEL, STEEL])
    return minus(s, sink, under, bore)


SEAT = -.875 if "escape" not in LAY["z"] else round(LAY["z"]["escape"] + 1.012, 4); LIP = .022      # the leaves stand on the hub here; the rivet lip is this wide
WH = c.add("escape_wheel", wheel(), what="takes the pull of the train and gives it tooth by tooth to the stones", material="hardened carbon steel", process="blanked, ground, hardened, teeth lapped and polished, back of the teeth thinned from below, top circular grained, arms bevelled",
           located="seat on the escape pinion, against the ends of the leaves", held="riveted on the escape pinion", moves="escape", places=WHEEL, basis="measured: outline, 15 teeth, 4 arms and thickness from ETA's drawing. Hub sinks, bevel widths and the thinned back assumed", blow=(0, 0, 3))


# ---------------------------------------------------------------- escape pinion
def pinion():
    r = REF["escape_pinion"]; lo, hi = r["lo"][2], r["hi"][2]; z0 = LAY["z"]["escape"]; g = GEARS["escape_pinion"]; tip, root = g["tip_r"], g["root_r"]; b = EW["bore"] / 2 - PRESS; zt = z0 + 2.605
    prof = lambda h: next(v for v in (section("escape_pinion", h).bounds,))
    rad = lambda h: (lambda q: (q[2] - q[0]) / 2)(prof(h)); piv = rad(lo + .1); v = np.array(ref("escape_pinion").to_mesh64().vert_properties)[:, :3]; q = np.hypot(v[:, 0] - EC[0], v[:, 1] - EC[1]); lev = lambda a, e: sorted({(round(float(z), 4), round(float(w), 4)) for z, w in zip(v[:, 2], q) if a <= z <= e})
    low = [k for k in lev(lo, z0 + .73) if k[1] < .2]; high = [k for k in lev(zt + .03, hi)]; s0 = [z for z, w in low if abs(w - piv) < 1e-3][-1]; s1 = [z for z, w in high if abs(w - piv) < 1e-3][0]; cl = max((k for k in low if k[1] > piv + .02), key=lambda k: k[1]); ch = max(high, key=lambda k: k[1])
    a0 = min(k[1] for k in low if k[0] > s0 + .015 and k[1] > piv + .02); a1 = min(k[1] for k in high if k[0] < s1 - .015)
    end = lambda z, u: [(piv * math.sin(t) if t < 1e-9 else e, z + u * h) for t, e, h in [(0, 0, 0), (1, piv * .45, .0018), (1, piv * .68, .0062), (1, piv * .86, .0135), (1, piv * .96, .021), (1, piv, .032)]]
    lipz = W0 + .012; ln = [*end(lo, 1), (piv, s0), (a0 - .018, s0), (a0 - .005, s0 + .005), (a0, s0 + .018), (cl[1], cl[0] - .012), (cl[1] + .012, cl[0]), (.302, cl[0]), (.314, cl[0] + .012), (.314, W0 - .042), (.300, W0 - .036), (.300, W0 - .026), (b - .02, W0 - .016), (b + .004, W0 - .015), (b + LIP - .004, W0 - .008), (b + LIP, W0), (b + LIP, lipz), (b, lipz + LIP), (b, SEAT + .001)]
    rn = [(.30, SEAT + .001), (.30, 0)]; up = [(ch[1], zt - .05), (ch[1], ch[0] + .005), (a1, s1 - .018), (a1 - .005, s1 - .005), (a1 - .018, s1), (piv, s1), *end(hi, -1)[::-1]]
    ml = [MIRROR] * 6 + [MIRROR] + [BRIGHT] * 2 + [STEEL] + [BRIGHT] + [MIRROR] + [BRIGHT] + [ROUND] + [STEEL] * 3 + [BRIGHT] * 5 + [STEEL] * 2
    core = lathe(ln + [(0, SEAT + .001)], n=96, mats=(ml + [STEEL] * 9)[:len(ln) + 1]); head = lathe([(0, zt - .3)] + [(root * .9, zt - .3), (root * .9, zt - .06), (ch[1], zt - .06)] + up[1:], n=96, mats=[STEEL, STEEL, MIRROR, STEEL, STEEL, STEEL, BRIGHT, BRIGHT, MIRROR] + [MIRROR] * 9)
    o = np.array(_loops_ccw(gear2("escape_pinion"))); o, _ = fair(o, tol=.00012); l = plate([(o, .010, .008, .008, [MIRROR] * len(o))], SEAT, zt, MIRROR, BRIGHT, MIRROR, MIRROR)
    l = l ^ lathe([(0, SEAT), (tip - .06, SEAT), (tip + .02, SEAT + .045), (tip + .02, zt - .05), (tip - .10, zt), (0, zt)], mats=[MIRROR, BRIGHT, STEEL, BRIGHT, MIRROR, MIRROR])
    l = l - lathe([(0, zt - .055), (ch[1] + .012, zt - .055), (root + .105, zt - .004), (root + .125, zt + .02), (0, zt + .02)], mats=[MIRROR, MIRROR, BRIGHT, MIRROR, MIRROR])
    return join(core, l, head)
def _loops_ccw(p): q = np.array(p.exterior.coords)[:-1]; return q if cross(q, np.roll(q, -1, 0)).sum() > 0 else q[::-1]


PI_ = c.add("escape_pinion", pinion(), what="takes the turn of the fourth wheel to the escape wheel", material="20AP steel, hardened", process="turned and hobbed from bar, hardened, leaves and pivots polished, ends of the leaves sunk and faced, seat swaged over the wheel",
            located="pivots in two jewels", held="between two jewels, 0.05 of end play", moves="escape", places=[(*EC, 0, 0)], basis="measured: 7 leaves, shoulders and pivots from ETA's drawing. Rivet lip and sink assumed")


# ---------------------------------------------------------------- pallet fork, about the pallet arbor
turned = lambda p: turn2(p if isinstance(p, Polygon) else Polygon(p), A)
STONE = {n: Polygon(ST[n]["outline"]).buffer(0) for n in ST}; GAP = .004; GP = (0., 3.40)                                      # play of a stone in its slot, and the hole of the guard pin, both as in cad/parts.py
def fork():
    o = Polygon(FK["outline"]).buffer(0).simplify(.0001)
    for n in STONE: o = o.difference(grow(STONE[n], GAP))
    o = turned(o); b = .03; g = rot(GP, A); r = PAR and .19 - PRESS; lev = [(F0, .012), (F0 + .012, 0), (F1 - b, 0), (F1 - b * .45, b * .45), (F1, b)]
    s = loft(o, lev, [BRIGHT, "nickel_plain", BRIGHT, BRIGHT], "nickel_grained", "nickel_grained")
    hole = lambda r, x, y, t, u: lathe([(0, F0 - .1), (r + u, F0 - .1), (r + u, F0), (r, F0 + u), (r, F1 - t), (r + t, F1), (r + t, F1 + .1), (0, F1 + .1)], "nickel_plain", x, y, mats=["nickel_plain", BRIGHT, BRIGHT, "nickel_plain", BRIGHT, BRIGHT, "nickel_plain", "nickel_plain"])
    return minus(s, hole(r, 0, 0, .022, .008), hole(.10 - PRESS, g[0], g[1], .012, .010))


FO = c.add("pallet_fork", fork(), what="carries the two stones and gives each push of the wheel to the balance", material="nickel plated brass", process="stamped, slots and notch milled, top straight grained, bevels polished, plated", located="seat and shoulder of the pallet arbor", held="riveted on the pallet arbor",
           moves="lever", places=LEVER, basis="computed from the notch, stones and bankings; width and slots measured on ETA's drawing; thickness assumed", blow=(0, 0, 5))


# ---------------------------------------------------------------- the stones
def stone(n):
    h = ST[n]["thickness"] / 2; q = np.array(ST[n]["outline"]); u = np.array(ST[n]["slot_axis"]["direction"]); s = q @ u; back = set(np.argsort(s)[2:]); p = []
    for i in range(len(q)):                                          # the two corners at the back are broken, the two that work stay true
        if i in back: a, b = q[i - 1] - q[i], q[(i + 1) % len(q)] - q[i]; p += [q[i] + a / np.hypot(*a) * .008, q[i] + b / np.hypot(*b) * .008]
        else: p.append(q[i])
    return loft(turned(p), [(ZM - h, .004), (ZM - h + .004, 0), (ZM + h - .004, 0), (ZM + h, .004)], ["ruby_pallet"] * 3, "ruby_pallet", "ruby_pallet")


RB = {}
for n, w in (("entry", "stops the wheel, then takes its push, on the side where the teeth come in"), ("exit", "stops the wheel, then takes its push, on the side where the teeth go out")):
    RB[n] = c.add(f"pallet_stone_{n}", stone(n), what=w, material="synthetic ruby", process="sawn from grown corundum, lapped, polished on all faces, edges broken 0.004", located="slot of the fork", held="shellac", moves="lever", places=LEVER,
                  basis="measured: width, length, angles from ETA's drawing; corners computed; thickness assumed", blow=(0, 0, 8))


# ---------------------------------------------------------------- shellac: a drop over the back of each stone, its skin found as a real one finds it
def drop(n, up=1, front=.42, side=.135, tail=.145, load=5.2, film=.006, shoulder=.08, rings=36):
    """The skin of a liquid drop lying on the fork and over the back of the stone: a stretched skin under even pressure that cannot sink below what it lies on. Then the stone and the fork are taken out of it, so it fills the slot."""
    u = np.array(ST[n]["slot_axis"]["direction"]); v = np.array([-u[1], u[0]]); Q = np.array(ST[n]["outline"]); o = np.array(ST[n]["slot_axis"]["origin"]); a = (Q - o) @ u; b = (Q - o) @ v; ub, vc, hw = a.max(), (b.max() + b.min()) / 2, (b.max() - b.min()) / 2; h = ST[n]["thickness"] / 2 - FT
    land = Polygon(FK["outline"]).buffer(-.036); land = land.union(grow(STONE[n], .05)).buffer(.03).buffer(-.03); uc = ub + (tail - front) / 2; m = 256; th = np.arange(m) * 2 * PI / m; ce, si = np.cos(th), np.sin(th); e = 2.6
    wob = 1 + .022 * np.cos(2 * th + (1.1 if n == "entry" else 2.6)) + .014 * np.cos(3 * th + .7) + .008 * np.cos(5 * th + (2.0 if n == "entry" else .4)); R = wob / ((np.abs(ce) / ((front + tail) / 2)) ** e + (np.abs(si) / (hw + side)) ** e) ** (1 / e)
    for i in range(m):                                               # never past the edge of the fork
        far = LineString([o + u * uc + v * vc, o + u * (uc + ce[i] * R[i]) + v * (vc + si[i] * R[i])]).intersection(land); R[i] = min(R[i], far.length if far.geom_type == "LineString" else far.geoms[0].length)
    R = np.real(np.fft.ifft(np.fft.fft(R) * (np.minimum(np.arange(m), m - np.arange(m)) < 16)))
    # the skin itself: linear triangles on rings, solved at once; where it would sink into the stone it lies on it, and we solve again
    k = np.r_[1 - np.linspace(0, 1, rings + 1)[:-1] ** 1.5]; x = np.r_[np.outer(k, ce * R).ravel(), 0.]; y = np.r_[np.outer(k, si * R).ravel(), 0.]; N = len(x); i, j = np.meshgrid(np.arange(rings - 1), np.arange(m), indexing="ij"); w = (j + 1) % m; j_ = np.arange(m)
    T = np.concatenate([np.c_[(i * m + j).ravel(), (i * m + w).ravel(), (i * m + m + w).ravel()], np.c_[(i * m + j).ravel(), (i * m + m + w).ravel(), (i * m + m + j).ravel()], np.c_[(rings - 1) * m + j_, (rings - 1) * m + (j_ + 1) % m, np.full(m, N - 1)]])
    P = np.stack([x, y], 1)[T]; E = np.stack([P[:, 2] - P[:, 1], P[:, 0] - P[:, 2], P[:, 1] - P[:, 0]], 1); ar = np.abs(E[:, 0, 0] * E[:, 1, 1] - E[:, 0, 1] * E[:, 1, 0]) / 2
    Kq = np.einsum("tad,tbd->tab", E, E) / (4 * ar)[:, None, None]; KK = coo_matrix((Kq.ravel(), (np.repeat(T, 3, 1).ravel(), np.tile(T, (1, 3)).ravel())), shape=(N, N)).tocsr(); rhs = np.bincount(T.ravel(), np.repeat(ar / 3, 3), N) * load
    dx, dy = np.maximum(x + uc - ub, 0), np.maximum(np.abs(y) - hw, 0); ds = np.hypot(dx, dy); under = np.where(ds < shoulder, h + film * (1 - np.r_[np.repeat(k, m), 0.] ** 5) - shoulder + np.sqrt(np.maximum(shoulder ** 2 - ds ** 2, 0)), 0.);        # over the edge of the stone the skin bends, it does not break
    rim = h * (1 - step((np.abs(y[:m]) - hw + .006) / .075)) * (x[:m] + uc < ub - .15); fix = np.zeros(N, bool); fix[:m] = True; val = under.copy(); val[:m] = rim; lies = fix.copy()
    for _ in range(12):
        z = val.copy(); f = ~lies; z[f] = spsolve(KK[f][:, f], rhs[f] - KK[f][:, lies] @ val[lies]); pull = rhs - KK @ z; new = fix | (z < under - 1e-9) | (lies & (pull < 0))
        if (new == lies).all(): break
        lies = new
    edge = rim; rows = [(x[q * m:q * m + m], y[q * m:q * m + m], z[q * m:q * m + m]) for q in range(rings)]
    foot = [(ce * (R + .85 * edge), si * (R + .85 * edge), np.full(m, .0)), (ce * (R + .85 * edge), si * (R + .85 * edge), np.full(m, -.034))]
    place = lambda x, y, z: np.c_[rot(o + np.outer(x + uc, u) + np.outer(y + vc, v), A), ZM + up * (FT + z)]
    ring_ = [place(*q) for q in foot[::-1] + rows]; low = place(np.zeros(1), np.zeros(1), np.full(1, -.034))[0]; top = place(np.zeros(1), np.zeros(1), z[-1:])[0]; return sheet(ring_, low, top, "shellac")


def shellac(n):
    u = np.array(ST[n]["slot_axis"]["direction"]); q = Polygon(FK["outline"]); s = grow(STONE[n], GAP + .002); a = np.array(s.exterior.coords) @ u; cutp = np.array(ST[n]["slot_axis"]["origin"]) @ u + 0
    ub = a.max(); back = s.intersection(Polygon([tuple(u * k + np.array([-u[1], u[0]]) * w) for k, w in ((ub - .30, -9), (ub + 1, -9), (ub + 1, 9), (ub - .30, 9))])); fill = prism(turned(back), F0 + .004, F1, mat="shellac", bevel="shellac")
    return minus(join(drop(n), drop(n, -1, front=.33, side=.12, tail=.12, load=4.6), fill), FO, RB[n])


for n in ("entry", "exit"):
    c.add(f"shellac_{n}", shellac(n), what="glue that holds the stone, and lets go again when it is warmed to set the stone deeper", material="shellac", process="laid on as a thread, melted at 90 to 100 degrees, left to run round the back of the stone", located="slot of the fork and back of the stone", held="sticks to both",
          moves="lever", places=LEVER, basis="assumed: the shape of a drop held up by its own skin; ETA only prints that the stones are glued", blow=(0, 0, 9))


# ---------------------------------------------------------------- guard pin: one brass wire, pressed in the fork, bent forward, flattened and filed to a nose
def sect(a, b, r, k=12):
    """Rounded rectangle a wide, b high (halves), corner r, as points."""
    t = np.linspace(0, PI / 2, k + 1); q = [(sx * (a - r) + r * math.cos(w + p), sy * (b - r) + r * math.sin(w + p)) for (sx, sy), p in (((1, 1), 0), ((-1, 1), PI / 2), ((-1, -1), PI), ((1, -1), 1.5 * PI)) for w in t]; return np.array(q)
def guard():
    g = FK["guard_pin"]; q = np.array(g["outline"]); hw = np.abs(q[:, 0]).max(); nr = g["nose_radius"]; ny = g["nose_centre"][1]; ys = max(y for x, y in q if abs(x) > hw - 1e-6); b = .10 - PRESS; zt, zb = F0 - .05, F0 - .15; hh = (zt - zb) / 2; x0, y0 = GP; ri = .014; R = []
    add = lambda p, cx, y, z, dy, dz: R.append(np.c_[p[:, 0] + cx, y + p[:, 1] * dy, z + p[:, 1] * dz])          # section: x across, second axis along (dy, dz)
    for z, r in ((F1 + .004, b * .55), (F1 + .003, b * .80), (F1 - .003, b * .955), (F1 - .013, b), (F0, b), (F0 - .012, b)): add(sect(r, r, r), x0, y0, z, -1, 0)
    pz, py = zt + ri, y0 + b + ri                                    # the bend turns about this line
    for t in np.linspace(0, 1, 15):
        f = step(t); hb = b + (hh - b) * f; wb = b + (hw - b) * f; r = b + (.022 - b) * f; w = t * PI / 2; add(sect(wb, hb, min(r, wb, hb)), x0, py - (ri + hb) * math.cos(w), pz - (ri + hb) * math.sin(w), -math.cos(w), -math.sin(w))
    zc = (zt + zb) / 2; line = [(y, hw) for y in (py + .04, ys - .004)] + [(ys + .004, hw - .001)] + [(ny - .012, nr + .012 * (hw - nr) / (ny - ys))] + [(ny + nr * math.sin(w), nr * math.cos(w)) for w in np.linspace(.12, PI / 2 - .10, 14)]
    for y, w in line: add(sect(w, hh, min(.022, w * .9)), x0, y, zc, 0, -1)
    R = [np.c_[rot(p[:, :2], A), p[:, 2]] for p in R]; return sheet(R, R[0].mean(0), R[-1].mean(0), "brass_plain")


GU = c.add("guard_pin", guard(), what="rides past the small roller so that a knock cannot throw the fork over while the jewel is away", material="brass", process="drawn wire, tapered, bent, flattened, nose filed round", located="hole behind the notch", held="pressed in the fork", moves="lever", places=LEVER,
           basis="nose computed from the safety roller and 0.5 degrees of shake; bend and flattening assumed", blow=(0, 0, -3))


# ---------------------------------------------------------------- pallet arbor
def arbor():
    v = np.array(ref("pallet_arbor").to_mesh64().vert_properties)[:, :3]; q = np.hypot(v[:, 0] - O[0], v[:, 1] - O[1]); P = sorted({(round(float(z), 4), round(float(r), 4)) for z, r in zip(v[:, 2], q)}); lo, hi = P[0][0], P[-1][0]; piv = min(r for z, r in P if lo + .03 < z < hi - .03)
    s0 = max(z for z, r in P if r == piv and z < ZM); s1 = min(z for z, r in P if r == piv and z > ZM); fl = max(r for z, r in P); zf = min(z for z, r in P if r == fl); seat = .19 - PRESS; body = max(r for z, r in P if z < zf - .1); top = max(z for z, r in P if r > seat); a1 = max(r for z, r in P if z == s1)
    end = lambda z, u: [(0, z), (piv * .45, z + u * .0018), (piv * .68, z + u * .0062), (piv * .86, z + u * .0135), (piv * .96, z + u * .021), (piv, z + u * .032)]
    p = [*end(lo, 1), (piv, s0), (body - .030, s0), (body - .008, s0 + .008), (body, s0 + .030), (body, zf - .012), (body + .012, zf), (fl - .012, zf), (fl, zf + .012), (fl, F0 - .010), (fl - .010, F0), (seat, F0), (seat, F1 - .022), (seat + .022, F1), (seat + .021, F1 + .006), (seat + .012, F1 + .013), (seat - .004, F1 + .015), (seat - .018, F1 + .009), (seat - .018, F1 + .020), (.185, top + .004), (a1 + .021, s1 - .028), (a1 + .015, s1 - .008), (a1 - .004, s1), (piv, s1), *end(hi, -1)[::-1]]
    m = [MIRROR] * 6 + [MIRROR, BRIGHT, BRIGHT, STEEL, BRIGHT, MIRROR, BRIGHT, MIRROR, BRIGHT, STEEL, STEEL, STEEL] + [BRIGHT] * 5 + [STEEL, STEEL, BRIGHT, BRIGHT, MIRROR] + [MIRROR] * 9
    return lathe(p, n=120, mats=m[:len(p)])


AR = c.add("pallet_arbor", arbor(), what="axle of the lever", material="20AP steel, hardened", process="turned, hardened, pivots rolled, lip closed over the fork", located="pivots in two jewels", held="between two jewels, 0.03 of end play", moves="lever", places=LEVER, basis="published: pivots 0.13; measured: length and shoulders; flange and lip assumed", blow=(0, 0, 1.5))


# ---------------------------------------------------------------- oil: a thin lens on each working face, thickest in the middle, nothing at its edge
def film(mid2, along, out, a, b, t0, bump=None, n=96, k=16, e=2.6):
    """mid2: middle on the face, along: way along the face, out: normal, all in the plane of the drawing; b is the half height along z."""
    along, out = np.asarray(along) / np.hypot(*along), np.asarray(out) / np.hypot(*out); th = np.arange(n) * 2 * PI / n; C, S = np.cos(th), np.sin(th); R = (1 + .03 * np.cos(3 * th + 1) + .02 * np.cos(5 * th)) / ((np.abs(C) / a) ** e + (np.abs(S) / b) ** e) ** (1 / e); rows = []
    pt = lambda x, y, t: np.c_[rot(np.asarray(mid2) + np.outer(x, along) + np.outer(t, out), A), ZM + y]
    for s in 1 - np.linspace(0, 1, k + 1)[:-1] ** 1.5: x, y = C * R * s, S * R * s; t = np.full(n, t0 * (1 - s ** 2)); t = t + (bump(x, y) * (1 - s ** 4) if bump else 0); rows.append(pt(x, y, t))
    z = np.zeros(1); return sheet([pt(C * R, S * R, np.zeros(n) - 0), *rows[1:]], pt(z, z, z)[0], pt(z, z, z + t0 + (bump(z, z) if bump else 0))[0], "oil")


def on_stone(n, face, a, b, t0, shift=0.):
    p, q = np.array(ST[n][face]); return film((p + q) / 2 + (q - p) / np.hypot(*(q - p)) * shift, q - p, np.array(ST[n]["normal_" + face.split("_")[0]]), a, b, t0)
def at_rest():
    """The oil where the tooth stands on the entry stone: the film climbs into the corner between toe and ruby. Cut by the tooth as it stands in crew/pose.py."""
    p, q = np.array(ST["entry"]["locking_face"]); al = (q - p) / np.hypot(*(q - p)); toes = rot(np.array([rot(EW["toe"], PSI + k * STEP) for k in range(EW["teeth"])]) + CEP, -PHI); toe = min(toes, key=lambda t: abs((t - p) @ np.array(ST["entry"]["normal_locking"])) + (9 if (t - p) @ al < 0 else 0)); uc = float((toe - p) @ al); mid_ = uc + .035
    bump = lambda x, y: .010 * np.exp(-((x + mid_ - uc) / .020) ** 2) * (1 - step((np.abs(y) - WT + .005) / .03)); s = film(p + al * mid_, al, np.array(ST["entry"]["normal_locking"]), .088, WT + .035, .003, bump)
    return s - at(WH, *rot(rot(CEP, A), -PHI), 0, PSI - PHI)


OIL = dict(material="oil, Moebius 9415", process="one drop on the stone, spread by the teeth", held="its own skin", basis="assumed: ETA prints which faces are oiled, not how thick")
c.add("oil_entry_locking", at_rest(), what="lets the tooth slide on the locking face", located="locking face of the entry stone, round the tooth that rests there", moves="lever", places=LEVER, **OIL)
c.add("oil_entry_impulse", on_stone("entry", "impulse_face", .150, .10, .005), what="lets the tooth slide on the impulse face", located="impulse face of the entry stone", moves="lever", places=LEVER, **OIL)
c.add("oil_exit_locking", on_stone("exit", "locking_face", .085, .09, .004, shift=-.175), what="lets the tooth slide on the locking face", located="locking face of the exit stone, near its corner", moves="lever", places=LEVER, **OIL)
c.add("oil_exit_impulse", on_stone("exit", "impulse_face", .155, .10, .006), what="lets the tooth slide on the impulse face", located="impulse face of the exit stone", moves="lever", places=LEVER, **OIL)
def tooth_film(): p, q = np.array(EW["toe"]), np.array(EW["heel"]); return film(p + (q - p) * .54, q - p, np.array(EW["normal_plane"]), .105, WT - .012, .0035)
c.add("oil_tooth", tooth_film(), what="what a tooth carries away from the stones", located="impulse face of the tooth", moves="escape", places=[(*EC, 0, k * STEP) for k in (3, 4, 5, 8, 11)], **OIL)


c.save(allow=[("escape_wheel", "escape_pinion"), ("pallet_fork", "pallet_arbor"), ("pallet_fork", "guard_pin")])
