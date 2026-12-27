#!/usr/bin/env python3
"""How the keyless works, the winding and the hand setting move: pull the crown, wind it, turn the hands. Writes build/crew/keyless_moves.json.

    python crew/keyless_moves.py            work the angles out and check them; prints what clashes
    python crew/keyless_moves.py --fast     write the file, no check

Every number comes from contact between the finished solids in build/crew/*.glb, or from counts in GEARS. Contact is solved flat, in the plane in which the parts touch, and then checked in space.
Wind: stem turned clockwise seen from the crown, that is NEGATIVE about +x. The click of this calibre recoils: it rides up with the ratchet wheel for 2.7 teeth before it ticks, and comes back with it when the crown is let go."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from crew.kit import *
from crew.assemble import read_glb, closed

EPS = 2e-5                                     # mm2 of overlap in the plane that still counts as touching
turned = lambda p, a, c: affinity.rotate(p, a, origin=tuple(c), use_radians=True)
CB = OUT + "/{}.json"; META = {n: json.load(open(CB.format(n)))["parts"] for n in ("keyless", "winding", "barrel", "motion", "plate", "fixings", "barrel_bridge")}
_glb = {}
def pieces(sub, part):
    """[(name, solid)] of one part where it stands in the drawn watch."""
    if sub not in _glb: _glb[sub] = read_glb(OUT + f"/{sub}.glb")
    P, N = _glb[sub]; s, _ = closed(*P[part]); return [(q[0], at(s, *q[2:6])) for q in N if q[1] == part]
def one(sub, part): return pieces(sub, part)[0][1]
def flat(s, z): return section(s, z, .0002)
def rests(free, x, step, down=-1, reach=80):
    """A sprung part: it is pushed up until it is free, and its spring brings it back down until it touches."""
    if not free(x):
        k = next((k for k in range(1, reach) if free(x - down * step * k)), None)
        if k is None: raise ValueError("stuck")
        x -= down * step * k; lo = x + down * step
    else:
        k = 0
        while k < reach and free(x + down * step): x += down * step; k += 1
        lo = x + down * step
    for _ in range(7): m = (lo + x) / 2; lo, x = (lo, m) if free(m) else (m, x)
    return x


# ---------------------------------------------------------------- places
ZS = PAR["stack"]["stem_axis"] if "stem_axis" in PAR.get("stack", {}) else REF["winding_stem"]["origin"][2] if len(REF["winding_stem"]["origin"]) > 2 else -.4
SC = REF["screw_setting_lever"]["origin"][:2]; YP = REF["yoke_post"]["origin"][:2]; CL, BA, CW = AT["click"], AT["barrel"], AT["crown_wheel"]; S1, S2, MW = AT["setting_wheel_1"], AT["setting_wheel_2"], AT["minute_wheel"]
XS, XW = REF["sliding_pinion"]["origin"][0], REF["winding_pinion"]["origin"][0]; Z = {k: GEARS[k]["z"] for k in GEARS} | dict(winding_pinion=PAR["train"]["winding_pinion"]); K = {}
mid = lambda id: (REF[id]["lo"][2] + REF[id]["hi"][2]) / 2; ZJ, ZY, ZF = mid("setting_lever_jumper"), mid("yoke"), mid("yoke_spring"); ZL = REF["setting_lever"]["lo"][2] + .428 + .245          # where the flat cuts are taken: half way through each part
def load():
    K.update({n: one("keyless", n) for n in META["keyless"]}); return K


# ---------------------------------------------------------------- crown pulled: lever, jumper, yoke, sliding pinion
class Beam:
    """An arm that bends in the plane like a strip held at its root and pushed at length L: a point s along it moves w = d (e2 (3 - e) / 2 + 1.5 max(0, s / L - 1)) along n, e = min(s, L) / L. side: only points right of this line belong to the arm."""
    def __init__(self, root, tip, side): self.root = np.array(root, float); v = np.array(tip, float) - root; self.L = float(np.hypot(*v)); self.u = v / self.L; self.n = np.array([-self.u[1], self.u[0]]); self.side = np.array(side, float)
    def move(self, P, d):
        P = np.asarray(P, float); q = P[:, :2]; s = (q - self.root) @ self.u; a, b = self.side; on = ((b - a)[0] * (q[:, 1] - a[1]) - (b - a)[1] * (q[:, 0] - a[0])) < 0; e = np.clip(s, 0, self.L) / self.L
        w = np.where(on & (s > 0), d * (e * e * (3 - e) / 2 + 1.5 * np.maximum(0, s / self.L - 1)), 0); o = P.copy(); o[:, :2] += np.outer(w, self.n); return o
    def flat(self, p, d): return Polygon(self.move(np.array(p.exterior.coords), d), [self.move(np.array(r.coords), d) for r in p.interiors]).buffer(0)
    def words(self): return dict(kind="beam", root=self.root, along=self.u, push=self.n, length=self.L, side=self.side)


def spans(p, y, x0=-99, x1=99): q = p.intersection(LineString([(x0, y), (x1, y)])); return sorted((g.bounds[0], g.bounds[2]) for g in (q.geoms if hasattr(q, "geoms") else [q]) if g.length > 1e-6)
def arms():
    """The two springs that bend: the arm of the jumper (root and shape as cad/parts.py bends it) and the leg of the yoke spring that leans on the yoke."""
    k = LAY["scale"]; j = flat(K["setting_lever_jumper"], ZJ); root = np.array([11.9, -3.5]) * k; tip = np.array([15.41, 4.83]) * k; a, b = [s for s in spans(j, 0) if s[1] > 9.5][-2:]; m = (a[1] + root[0]) / 2; J = Beam(root, tip, [(m, 0.), (m, 1.)])      # the arm stands right of the upright line through the slot
    p = flat(K["yoke_spring"], ZF); ax = lambda y: sum(spans(p, y)[-1]) / 2; x0, x1 = ax(-6.), ax(-3.); g = (x1 - x0) / 3.; line = lambda y: x1 + g * (y + 3.); yr = next(y for y in np.arange(-6., -10.2, -.02) if abs(ax(y) - line(y)) > .012 or len(spans(p, y)) < 2)
    l0 = sum(spans(p, -3.)[0]) / 2; return J, Beam((line(yr), yr), (line(-4.3), -4.3), [(sum(spans(p, yr)[0]) / 2 + (line(yr) - sum(spans(p, yr)[0]) / 2) / 2, yr), ((l0 + x1) / 2, -3.)]), j, p


def groove():
    """The two walls of the groove in the sliding pinion, inner and outer, in the plane of the yoke."""
    a, b = spans(flat(K["sliding_pinion"], ZY), 0.)[:2]; return a[1], b[0]
def foot(y): b = y.intersection(rect(9, -.872, 18, .872)).bounds; return b[0], b[2]


def pull():
    J, Y, jp, sp = arms(); lev = flat(K["setting_lever"], ZL); yk = flat(K["yoke"], ZY); pin = flat(K["setting_lever_click_pin"], ZJ); nose = flat(K["setting_lever_pin"], -1.0); PN, NO = pin.centroid, nose.centroid; rp = rad_(pin); wall = groove()
    dent = lambda b, d: Point(turned(PN, b, SC)).buffer(rp, 32).intersection(J.flat(jp, d)).area < EPS
    def follow(betas, d):
        out = []
        for b in betas: d = rests(lambda v: dent(b, v), d, .012); out.append(d)
        return np.array(out)
    B = np.radians(np.arange(0, 21.01, .25)); D = follow(B, 0.); i = next(i for i in range(4, len(D) - 1) if D[i + 1] < D[i]); k = next(k for k in range(i + 1, len(D) - 1) if D[k + 1] > D[k]); fine_ = np.linspace(B[k - 1], B[k + 1], 13); d1 = follow(fine_, D[k - 1]); b2 = float(fine_[int(np.argmin(d1))]); ridge = float(B[i])      # second notch: where the arm comes to rest again
    b = np.linspace(0, b2, 41); d = follow(b, 0.); sx = np.array([turned(NO, q, SC).x - NO.x for q in b]); g = 0.; G, T, S = [], [], []; ds = 0.
    for q in b:
        L = turned(lev, q, SC); g = max(0., rests(lambda v: turned(yk, v, YP).distance(L) > .0005, g, .004)) if turned(yk, 0, YP).distance(L) < .001 or g else 0.; y = turned(yk, g, YP); G.append(g); T.append(min(0., foot(y)[0] - wall[0]))                 # the foot pushes the inner wall of the groove
        if sp.distance(y) > .001 and ds == 0: S.append(0.)
        else: ds = max(0., rests(lambda v: Y.flat(sp, v).distance(y) > .001, ds, .01)); S.append(ds)
    return dict(J=J, Y=Y, beta=b, arm=d, stem=sx, yoke=np.array(G), pinion=np.array(T), spring=np.array(S), ridge=turned(NO, ridge, SC).x - NO.x, yk=yk, sp=sp, wall=wall, lev=lev, jp=jp)
def rad_(p): b = p.bounds; return (b[2] - b[0]) / 2


# ---------------------------------------------------------------- winding: ratchet teeth of the stem, click
def slip(Q, n=24):
    """Crown turned backwards: the sliding pinion climbs the teeth of the winding pinion and drops into the next. Shift, and what the yoke does, over one tooth."""
    import importlib.util; m = open(os.path.join(ROOT, "crew", "parts", "keyless.py")).read(); a, b = m.index("def breguet("), m.index("def winding_pinion():"); g = dict(PI=PI, np=np); tip = lambda n_, i, ax: K[n_].bounding_box()[i]
    deep = tip("sliding_pinion", 3, 0) - tip("winding_pinion", 0, 0); g |= dict(DEEP=deep, GAP=.006); exec(m[a:b], g)      # the tooth line itself, from the part file
    W = lambda q: np.array([(u + k, h) for k in (-2, -1, 0, 1, 2) for u, h in g["breguet"](q)]).T; ws, ww = W(True), W(False); U = np.linspace(0, 1, 4001); x = np.linspace(0, 1, n + 1); t = []
    for r in x: t.append(max(0., float(np.max(deep + np.interp(U - r, *ws) + np.interp(U, *ww))) + .006))
    t[-1] = t[0]; x = np.r_[x[:-1], .9999, 1.]; t = np.array(t[:-1] + [t[-2] + (t[-2] - t[-3]) * .98, 0.]); G = np.linspace(0, .06, 31); F = np.array([Q["wall"][1] - foot(turned(Q["yk"], v, YP))[1] for v in G]); y = np.where(t > F[0], np.interp(t, F, G), 0.)      # the outer wall pushes the foot
    s = []; d = 0.
    for v in y: k = turned(Q["yk"], v, YP); d = max(0., rests(lambda q: Q["Y"].flat(Q["sp"], q).distance(k) > .001, d, .01)) if v else 0.; s.append(d)
    return x, -t, y, np.array(s)


def click_ride(n=32):
    """The click against the ratchet wheel as it is wound. e: teeth the wheel has gone since the beak lay locked. Up to the end of the table the beak rides with the wheel; there it drops back one tooth, and that is the tick."""
    R = flat(one("winding", "ratchet_wheel"), 1.55); C_ = flat(one("winding", "click"), 1.55); near = Point(*CL).buffer(4.2); p = 2 * PI / Z["ratchet_wheel"]; a = 0.; A = []
    for i in range(4 * n):
        w = turned(R, -p * ((i / n) % 1), BA).intersection(near); a1 = max(0., rests(lambda v: w.intersection(turned(C_, v, CL)).area < EPS, a, math.radians(.3)))
        if a1 < a - math.radians(4): break
        a = a1; A.append(a)
    return np.arange(len(A)) / n, np.array(A)


def lean_on(A, bend):
    """How far the click spring bends for each angle of the click: a little more than the click turns, because its foot slides on the pin. Found on the solids: the least bend that leaves the click free."""
    c, s = one("winding", "click"), one("winding", "click_spring"); g = dict(axis=dict(point=[float(CL[0]), float(CL[1]), 0.], dir=[0, 0, 1])); out = []; more = 0.
    for a in A:
        k = moved(c, g, a, 0., 0., None, ""); more = max(0., more - .004)
        while (moved(s, {}, 0., 0., a + more, dict(click_spring=bend), "click_spring") ^ k).volume() > 1e-6 and more < .08: more += .001
        out.append(a + more if a else 0.)
    return np.array(out)


# ---------------------------------------------------------------- wheels in mesh
def play(A, ca, za, B, cb, zb, n=8, sign=-1, eps=2e-4):
    """How far a driven wheel can turn against its driver, both ways, wherever the driver stands. (0, 0) must lie inside: then the two turn by their counts and never cut."""
    lo, hi = -9., 9.; p = 2 * PI / zb; near = Point(*cb).buffer(np.hypot(*(np.array(cb) - ca)) - rad_(A) * .7)
    for i in range(n):
        a = 2 * PI / za * i / n; PA = turned(A, a, ca).intersection(near); f = lambda v: turned(B, sign * a * za / zb + v, cb).intersection(PA).area < eps
        for s in (1, -1):
            v = next((s * p * k / 200 for k in range(61) if not f(s * p * k / 200)), s * p * .3); v = 0. if v == 0 else v - s * p / 200
            if s > 0: hi = min(hi, v)
            else: lo = max(lo, v)
    ok = all(turned(B, sign * 2 * PI / za * i / n * za / zb, cb).intersection(turned(A, 2 * PI / za * i / n, ca).intersection(near)).area < eps for i in range(n)); return lo, hi, ok


# ---------------------------------------------------------------- the file
def rows(x): return [round(float(v), 6) for v in np.asarray(x, float).ravel()] if np.ndim(x) == 1 else [rows(v) for v in x]
def named(sub, *moves, only=None): return [f"{sub}.{k}.{j}" for k, p in META[sub].items() if (only and k in only) or (not only and p["moves"] in moves) for j in range(len(p["places"]))]
def groups():
    X = lambda x: dict(point=[x, 0., ZS], dir=[1, 0, 0]); up = lambda c: dict(point=[float(c[0]), float(c[1]), 0.], dir=[0, 0, 1]); k = lambda *n: named("keyless", only=n)
    return {"stem": dict(pieces=named("keyless", "stem"), axis=X(XS)), "stem_grease": dict(pieces=k("grease_stem_groove"), axis=X(XS)),
            "sliding_pinion": dict(pieces=named("keyless", "sliding_pinion"), axis=X(XS)), "pinion_grease": dict(pieces=k("grease_yoke_groove"), axis=X(XS)), "winding_pinion": dict(pieces=named("keyless", "winding_pinion"), axis=X(XW)),
            "setting_lever": dict(pieces=k("setting_lever", "setting_lever_pin", "setting_lever_click_pin") + named("fixings", only=("screw_setting_lever",)), axis=up(SC)), "yoke": dict(pieces=k("yoke"), axis=up(YP)),
            "yoke_spring": dict(pieces=k("yoke_spring")), "jumper": dict(pieces=k("setting_lever_jumper", "grease_jumper_notch")),
            "setting_wheel_1": dict(pieces=k("setting_wheel_1"), axis=up(S1)), "setting_wheel_2": dict(pieces=k("setting_wheel_2"), axis=up(S2)),
            "minute_wheel": dict(pieces=named("motion", "motion_minute"), axis=up(MW)), "cannon_pinion": dict(pieces=named("motion", "motion_cannon"), axis=up((0, 0))), "hour_wheel": dict(pieces=named("motion", "motion_hour"), axis=up((0, 0))),
            "crown_wheel": dict(pieces=named("winding", "crown_wheel"), axis=up(CW)), "ratchet_wheel": dict(pieces=[n for s in ("winding", "barrel", "fixings") for n in named(s, "winding")], axis=up(BA)),
            "click": dict(pieces=named("winding", "click"), axis=up(CL)), "click_spring": dict(pieces=named("winding", "click_spring"))}


HOW = ["mm and radians, watch frame: z up out of the back, crown at +x. The GLB files are y up: watch (x, y, z) is file (x, z, -y). All motions start from the pose in build/crew/*.glb.",
       "A group with an axis moves as a screw: p' = point + turn(dir, angle) (p - point) + shift dir. Angles are right handed about dir.",
       "A group without an axis bends; its one number d goes in the formula of `bends`.",
       "pull: tables over `out`, the way of the stem as a part of its travel, 0 pushed in, 1 pulled out. Read between the rows in a straight line. Everything not named stands still.",
       "Let go before `ridge` and the jumper pushes the crown back in; past it, it snaps out.",
       "Between free[0] and free[1] of `out` the sliding pinion touches nothing: there turn the stem by the smallest angle that finds the teeth. On the way out: stem = setting_wheel_1 * stem_per_wheel_1 + a whole number of set.tooth. On the way in: stem = winding_pinion + a whole number of wind.tooth.",
       "wind (out = 0): the visitor turns the stem by d. d < 0 winds: rel = stem - winding_pinion; the stem first takes rel down to 0, then pushes the winding pinion with it; crown wheel and ratchet wheel turn by wind.per_stem times what the winding pinion turned. d > 0 slips: only the stem turns, rel grows, and at one wind.tooth starts again at 0. Read wind.slip at rel / tooth.",
       "click: keep e, the teeth the ratchet wheel has gone since it lay locked; e grows by the turn wound / click.tooth. Past the end of the table take 1 off: that is the tick, one sound. Crown let go: the mainspring turns ratchet wheel, crown wheel and winding pinion back by e teeth, e runs to 0, and the click lies locked; with rel = 0 the crown is carried back in the hand by the same turn. Read click and click_spring at e.",
       "Backlash and the play of the pins are left out: the wheels turn by their counts, which cuts nothing.",
       "set (out = 1): every wheel turns by set.per_stem times the turn of the stem. `play` is what each wheel can turn against the one that drives it, for whoever wants the lost motion: driven = clip(driven, ratio * driver + lo, ratio * driver + hi)."]


def make():
    load(); Q = pull(); x, ts, ys, ss = slip(Q); e, A = click_ride(); g = groups(); r13 = Z["winding_pinion"] / Z["crown_wheel"]; rr = r13 * Z["crown_wheel"] / Z["ratchet_wheel"]; n1 = round(2 * PI * 1.17 / (PI * GEARS["setting_wheel_1"]["m"])); w1 = n1 / Z["setting_wheel_1"]; w2 = Z["setting_wheel_1"] / Z["setting_wheel_2"]; wm = Z["setting_wheel_2"] / Z["minute_wheel"]
    per = dict(stem=1., sliding_pinion=1., setting_wheel_1=w1, setting_wheel_2=-w1 * w2, minute_wheel=w1 * w2 * wm, cannon_pinion=-w1 * w2 * wm * Z["minute_wheel"] / Z["cannon_pinion"], hour_wheel=-w1 * w2 * wm * Z["minute_pinion"] / Z["hour_wheel"])
    P = {}; f = lambda n, z: flat(one(*n), z); W1, W2 = (flat(K[f"setting_wheel_{i}"], -1.6) for i in (1, 2)); m0, p0 = f(("motion", "minute_wheel"), -1.5), f(("motion", "minute_pinion"), -2.05); c0, h0 = f(("motion", "cannon_pinion"), -1.6), f(("motion", "hour_wheel"), -2.05); G2 = [Polygon(max(q.geoms, key=lambda v: v.area).exterior if q.geom_type != "Polygon" else q.exterior) for q in (W1, W2, m0, p0, c0, h0)]
    for n, a in dict(setting_wheel_2=(G2[0], S1, Z["setting_wheel_1"], G2[1], S2, Z["setting_wheel_2"]), minute_wheel=(G2[1], S2, Z["setting_wheel_2"], G2[2], MW, Z["minute_wheel"]), cannon_pinion=(G2[2], MW, Z["minute_wheel"], G2[4], (0, 0), Z["cannon_pinion"]), hour_wheel=(G2[3], MW, Z["minute_pinion"], G2[5], (0, 0), Z["hour_wheel"]),
                    ratchet_wheel=(Polygon(f(("winding", "crown_wheel"), 1.55).exterior), CW, Z["crown_wheel"], Polygon(f(("winding", "ratchet_wheel"), 1.55).exterior), BA, Z["ratchet_wheel"])).items(): P[n] = play(*a)
    out = Q["stem"] / Q["stem"][-1]; tip = S1[0] + GEARS["setting_wheel_1"]["tip_r"] - XS; deep = K["sliding_pinion"].bounding_box()[3] - K["winding_pinion"].bounding_box()[0]; at_t = lambda t: float(np.interp(-t, -Q["pinion"], out)); cs = one("winding", "click_spring").bounding_box(); rw = 2.112; hook = 4.6
    v = np.array(one("winding", "click_spring").to_mesh64().vert_properties)[:, :2] - CL; a = (np.arctan2(v[:, 1], v[:, 0]) - PI) % (2 * PI); hook = float(a[a < 5.2].max()) - .12; rw = float(np.median(np.hypot(*v.T)))
    coil = dict(kind="coil", centre=CL, start=PI, sweep=hook, radius=rw); CS = lean_on(A, coil)
    d = dict(about="Motion of crown, stem, keyless works, winding and hand setting, by crew/keyless_moves.py", how=HOW, groups=g,
             bends=dict(jumper=Q["J"].words(), yoke_spring=Q["Y"].words(), click_spring=coil,
                        beam="s = (p - root) . along; only points with s > 0 on the right hand of the line side[0] to side[1]; e = min(s, length) / length; p' = p + push d (e e (3 - e) / 2 + 1.5 max(0, s / length - 1))",
                        coil="q = p - centre in the plane, a = (angle(q) - start) mod 2 pi, r = |q|; w = 0 if a > 5.2 else min(1, a / sweep); the angle grows by d w, r shrinks by sin(pi w)^2 2 radius d / (sweep + d): the length of the wire stays"),
             pull=dict(travel=float(Q["stem"][-1]), ridge=float(Q["ridge"] / Q["stem"][-1]), free=[at_t(-deep), at_t(tip)], out=rows(out), shift=dict(stem=rows(Q["stem"]), stem_grease=rows(Q["stem"]), sliding_pinion=rows(Q["pinion"]), pinion_grease=rows(Q["pinion"])),
                       angle=dict(setting_lever=rows(Q["beta"]), yoke=rows(Q["yoke"])), bend=dict(jumper=rows(Q["arm"]), yoke_spring=rows(Q["spring"]))),
             wind=dict(tooth=2 * PI / 12, per_stem=dict(stem=1., sliding_pinion=1., winding_pinion=1., crown_wheel=-r13, ratchet_wheel=rr), slip=dict(rel=rows(x), shift=dict(sliding_pinion=rows(ts), pinion_grease=rows(ts)), angle=dict(yoke=rows(ys)), bend=dict(yoke_spring=rows(ss))),
                       click=dict(tooth=2 * PI / Z["ratchet_wheel"], e=rows(e), angle=dict(click=rows(A)), bend=dict(click_spring=rows(CS)))),
             set=dict(tooth=2 * PI / n1, stem_per_wheel_1=1 / w1, per_stem=per, play={k: [round(v[0], 5), round(v[1], 5)] for k, v in P.items()}, note="motion_cannon turns on the centre arbor by friction, so the train stands still while the hands are set"))
    for k, v in P.items():
        if not v[2]: print(f"  ! {k}: cuts its driver when both turn by their counts")
    d = json.loads(json.dumps(d, default=lambda v: v.tolist() if hasattr(v, "tolist") else float(v))); return d, Q


def write(d): json.dump(d, open(OUT + "/keyless_moves.json", "w"), indent=None, separators=(",", ":")); print(f"build/crew/keyless_moves.json {os.path.getsize(OUT + '/keyless_moves.json') / 1e3:.1f} kB, {len(d['groups'])} groups, {sum(len(g['pieces']) for g in d['groups'].values())} pieces")


# ---------------------------------------------------------------- read the file as a page would, and look for clashes
def state(d, out=0., stem=0., rel=0., e=0., wound=0., hands=0.):
    """{group: (angle, shift, bend)}. out: how far the crown is pulled, 0 to 1. stem: its turn. rel: stem ahead of the winding pinion. wound: turn of the winding pinion. e: see click. hands: turn of the stem while it drives the setting wheels."""
    A, S, B = {k: 0. for k in d["groups"]}, {k: 0. for k in d["groups"]}, {k: 0. for k in d["groups"]}; put = lambda D, t, x, xs: [D.__setitem__(k, D[k] + float(np.interp(x, xs, v))) for k, v in t.items()]
    p, w, s = d["pull"], d["wind"], d["set"]; [put(D, p[n], out, p["out"]) for D, n in ((S, "shift"), (A, "angle"), (B, "bend"))]
    if rel: [put(D, w["slip"][n], rel / w["tooth"], w["slip"]["rel"]) for D, n in ((S, "shift"), (A, "angle"), (B, "bend"))]
    if e: [put(D, w["click"][n], e, w["click"]["e"]) for D, n in ((A, "angle"), (B, "bend"))]
    for k, v in w["per_stem"].items(): A[k] += (stem if k in ("stem", "sliding_pinion") else wound * v)
    for k, v in s["per_stem"].items(): A[k] += hands * v if k not in ("stem", "sliding_pinion") else 0.
    return {k: (A[k], S[k], B[k]) for k in A}


def moved(s, g, a, sh, b, bends, name):
    if "axis" in g: p, u = np.array(g["axis"]["point"]), np.array(g["axis"]["dir"]); return s.translate(tuple(-p)).rotate(tuple(math.degrees(a) * u)).translate(tuple(p + sh * u)) if a or sh else s
    if not b: return s
    q = bends[name]; v, t, M = faces(s)
    if q["kind"] == "beam": h = Beam((0, 0), (1, 0), q["side"]); h.root, h.u, h.n, h.L = (np.array(q["root"]), np.array(q["along"]), np.array(q["push"]), q["length"]); return solid(h.move(v, b), t, list(M))
    c = np.array(q["centre"]); w = v[:, :2] - c; an = np.arctan2(w[:, 1], w[:, 0]); r = np.hypot(*w.T); x = (an - q["start"]) % (2 * PI); f = np.where(x > 5.2, 0, np.minimum(1, x / q["sweep"])); an = an + b * f; r = r - np.sin(PI * f) ** 2 * 2 * q["radius"] * b / (q["sweep"] + b); v = v.copy(); v[:, 0] = c[0] + r * np.cos(an); v[:, 1] = c[1] + r * np.sin(an); return solid(v, t, list(M))


STILL = dict(plate=("main_plate", "yoke_post", "setting_wheel_post_1", "setting_wheel_post_2", "minute_wheel_post"), barrel_bridge=("barrel_bridge",), barrel=("barrel", "barrel_cover"), winding=("crown_wheel_core",), fixings=("screw_jumper", "screw_barrel_bridge_1", "screw_barrel_bridge_2", "screw_barrel_bridge_3", "screw_crown_wheel", "screw_click", "screw_dial_1"))
SOFT = ("grease", "oil")                       # these give way
def check(d):
    boxes = [(6.5, -11, -2.3, 24.5, 7, 2.1), (-9.6, 5.5, .4, 11.5, 17.5, 2.3)]; room = [Manifold.cube([b[i + 3] - b[i] for i in range(3)]).translate(b[:3]) for b in boxes]; still = {}; live = {}; where = {n: k for k, g in d["groups"].items() for n in g["pieces"]}
    for sub, parts in STILL.items():
        for p in parts:
            for n, s in pieces(sub, p):
                for i, r in enumerate(room):
                    q = s ^ r
                    if not q.is_empty(): still[f"{n}#{i}"] = q
    for n in where:
        if any(w in n for w in ("hand", "washer", *SOFT)): continue
        sub, p, j = n.split("."); live[n] = pieces(sub, p)[int(j)][1]
    seen = {}
    def look(tag, st):
        now = {n: moved(s, d["groups"][where[n]], *st[where[n]], d["bends"], where[n]) for n, s in live.items() if st is not None}; allp = list(now.items()) + list(still.items()); bx = [s.bounding_box() for _, s in allp]; hit = []
        for i in range(len(now)):
            a, A = allp[i]
            for j in range(i + 1, len(allp)):
                b, B = allp[j]
                if where.get(b) == where[a] or not all(bx[i][k] < bx[j][k + 3] and bx[j][k] < bx[i][k + 3] for k in range(3)): continue
                key = (a, b.split("#")[0]); o = A ^ B; v = o.volume()
                if v < 2e-5: continue
                deep = 2 * v / max(o.surface_area(), 1e-9)
                if deep < .002: continue
                b_ = o.bounding_box(); hit.append((key, v, deep, tuple(round((b_[k] + b_[k + 3]) / 2, 2) for k in range(3))))
        for key, v, deep, m in hit: seen.setdefault(key, []).append((tag, round(v, 5), round(deep, 4), m))
        print(f"{tag}: {len(hit)} clashes", flush=True)
    p, w, s = d["pull"], d["wind"], d["set"]
    for u in np.linspace(0, 1, 7): look(f"pull {u:.2f}", state(d, out=u))
    for i in range(1, 7): look(f"set {i}/7 tooth", state(d, out=1, stem=s["tooth"] * i / 7, hands=s["tooth"] * i / 7))
    top = w["click"]["e"][-1]
    for i in range(1, 7): a = -top * i / 6 * w["click"]["tooth"] / w["per_stem"]["ratchet_wheel"]; look(f"wind {top * i / 6:.2f} teeth", state(d, stem=a, wound=a, e=top * i / 6))
    for i in range(1, 7): look(f"slip {i}/7 tooth", state(d, stem=w["tooth"] * i / 7, rel=w["tooth"] * i / 7))
    rows_ = [dict(a=k[0], b=k[1], at=[q[0] for q in v], mm3=max(q[1] for q in v), deep=max(q[2] for q in v), where=max(v, key=lambda q: q[1])[3]) for k, v in seen.items()]; rows_.sort(key=lambda r: -r["mm3"])
    for r in rows_: print(f"  ! {r['a']} runs into {r['b']}: up to {r['mm3']:.5f} mm3, about {r['deep']:.3f} deep near {r['where']}, at {', '.join(r['at'])}")
    print("nothing clashes" if not rows_ else f"{len(rows_)} pairs clash"); return rows_


def room_needed(Q):
    """The room that lever, yoke, jumper and yoke spring sweep, .10 clear all round: outlines to mill in the plate from the dial side up to z[1], and how much metal still stands in them."""
    pl = one("plate", "main_plate"); out = []; S = [int(i) for i in np.linspace(0, len(Q["beta"]) - 1, 14)]
    for n, polys, z in (("setting_lever", [turned(Q["lev"], Q["beta"][i], SC) for i in S], REF["setting_lever"]), ("yoke", [turned(Q["yk"], Q["yoke"][i], YP) for i in S], REF["yoke"]), ("setting_lever_jumper", [Q["J"].flat(Q["jp"], v) for v in np.linspace(0, Q["arm"].max(), 8)], REF["setting_lever_jumper"]), ("yoke_spring", [Q["Y"].flat(Q["sp"], v) for v in np.linspace(0, Q["spring"].max(), 8)], REF["yoke_spring"])):
        b = K[n].bounding_box(); way = unary_union(polys).buffer(.10); way = Polygon(way.exterior).simplify(.002); a = max(section(pl, v, .0004).intersection(way).area for v in (b[2] + .02, (b[2] + b[5]) / 2, b[5] - .02))
        out.append(dict(part=n, z=[round(b[2] - .02, 3), round(b[5] + .04, 3)], still_in_the_way_mm2=round(a, 3), polygon=[rows(q) for q in np.array(way.exterior.coords)[:-1]]))
    return out


if __name__ == "__main__":
    d, Q = make(); p, w, s = d["pull"], d["wind"], d["set"]; deg = math.degrees
    print(f"pull: stem {p['travel']:.3f} mm, lever {deg(p['angle']['setting_lever'][-1]):.2f} deg, ridge at {p['ridge']:.2f}, jumper arm up to {max(p['bend']['jumper']):.3f} mm, yoke {deg(p['angle']['yoke'][-1]):.2f} deg, sliding pinion {p['shift']['sliding_pinion'][-1]:.3f} mm, free from {p['free'][0]:.2f} to {p['free'][1]:.2f}")
    print(f"wind: click rides {w['click']['e'][-1]:.2f} teeth up to {deg(max(w['click']['angle']['click'])):.1f} deg, then ticks; slip lifts the pinion {-min(w['slip']['shift']['sliding_pinion']):.3f} mm"); print("set: per turn of the stem", {k: round(v, 4) for k, v in s["per_stem"].items()}, "play", s["play"])
    d["room_needed"] = room_needed(Q); [print(f"  plate: {r['still_in_the_way_mm2']} mm2 still in the way of {r['part']}, z {r['z']}") for r in d["room_needed"]]; write(d)
    if "--fast" not in sys.argv: d["clashes"] = check(d); write(d)
