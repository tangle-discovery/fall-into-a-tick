#!/usr/bin/env python3
"""Keyless works: stem, crown, winding and sliding pinions, setting lever, yoke, yoke spring, jumper, setting wheels.   python crew/parts/keyless.py

The show cut is y = 0, the plane of the stem. Parts on the stem are built about their own axis with local z running outward, then laid along +x by on_stem().
The stem starts .19 further in than crew/ref: u_stem in cad/parts.py leaves out the cone at the tip, which ETA draws."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from crew.kit import *

C = Crew("keyless"); ZS = LAY.get("stem_axis", PAR["stack"].get("stem_axis", -.4)) if isinstance(PAR.get("stack"), dict) else -.4
R0, PT = .60, .25      # thread S 1.20
BLACK, POL, GRAIN, PLAIN = "steel_black_polished", "bevel_polished", "steel_grained", "steel_plain"


# ---------------------------------------------------------------- places read from the measured machine
def off_stem(id): return ref(id).translate((-REF[id]["origin"][0], 0, -ZS)).rotate((0, -90, 0))      # measured part about its own axis
def on_stem(s, x, a=0.): return s.rotate((0, 0, math.degrees(a))).rotate((0, 90, 0)).translate((x, 0, ZS))
XW, XS, XC, X1 = (REF[k]["origin"][0] for k in ("winding_pinion", "sliding_pinion", "crown", "winding_stem"))      # x of each part's own zero
_sq = np.array(section(off_stem("sliding_pinion"), 1.5).interiors[0].coords)[:-1]; _t = math.atan2(*(_sq[1] - _sq[0])[::-1]) % (PI / 2); TILT = _t - PI / 2 if _t > PI / 4 else _t
PH = PI + TILT; SQ = min(np.linalg.norm(_sq[1] - _sq[0]), np.linalg.norm(_sq[2] - _sq[1])) / 2           # turn of stem and pinions together; half the square bore
NOSE = section("setting_lever", -1.0).centroid.coords[0]; PIN = section("setting_lever", -2.1).centroid.coords[0]
def rad(p): b = p.bounds; return (b[2] - b[0]) / 2
def holes(id, z): q = section(id, z); return [(h.centroid.x, h.centroid.y, math.sqrt(h.area / PI)) for h in map(Polygon, q.interiors)]
def fair(p, step=.035, corner=.35):
    """The measured outlines come as chords. Put the round back: points between two chords go on the curve that both ends agree on; straight sides and corners stay as they are."""
    def loop(c):
        c = np.array(c)[:-1, :2]; c = c[np.linalg.norm(c - np.roll(c, 1, 0), axis=1) > 2e-4]; e = np.roll(c, -1, 0) - c; L = np.linalg.norm(e, axis=1); d = np.arctan2(e[:, 1], e[:, 0]); wrap = lambda a: (a + PI) % (2 * PI) - PI
        turn_ = wrap(d - np.roll(d, 1)); l0 = np.roll(L, 1); ta = np.zeros(len(c)); tb = np.zeros(len(c)); out = []                       # direction in which the curve leaves (ta) and reaches (tb) each corner point
        for i in range(len(c)):
            if abs(turn_[i]) > corner: ta[i], tb[i] = d[i], d[i - 1]
            elif L[i] > 2.5 * l0[i]: ta[i] = tb[i] = d[i]
            elif l0[i] > 2.5 * L[i]: ta[i] = tb[i] = d[i - 1]
            else: ta[i] = tb[i] = d[i - 1] + turn_[i] * l0[i] / (l0[i] + L[i])
        for i in range(len(c)):
            j = (i + 1) % len(c); a, b = wrap(ta[i] - d[i]), wrap(tb[j] - d[i]); m = max(1, math.ceil(max(abs(a), abs(b), abs(b - a)) / step)) if a * b <= 0 and abs(a) + abs(b) < corner else 1
            for k in range(m): t = k / m; h = L[i] * (t * (1 - t) ** 2 * math.tan(a) + t * t * (t - 1) * math.tan(b)); out.append(c[i] + e[i] * t + h * np.array([-e[i][1], e[i][0]]) / L[i])
        return out
    q = Polygon(loop(p.exterior.coords), [loop(r.coords) for r in p.interiors]); return q if q.is_valid else p
def box_z(id): b = REF[id]; return b["lo"][2], b["hi"][2]


# ---------------------------------------------------------------- turned and toothed solids
def rings(R, mats):
    """Closed solid from rings of m points each, walked round the section: each ring joins the next, the last joins the first. A ring of one repeated point is a tip on the axis."""
    m = len(R[0]); V = []; I = []; T = []; M = []
    for r in R:
        r = np.asarray(r, float)
        if np.ptp(r, 0).max() < 1e-9: I.append(np.full(m, len(V))); V.append(r[0])
        else: I.append(np.arange(m) + len(V)); V += list(r)
    for k in range(len(R)):
        a, b = I[k], I[(k + 1) % len(R)]; a1, b1 = np.roll(a, -1), np.roll(b, -1)
        for q in (np.c_[a, a1, b1], np.c_[a, b1, b]):
            q = q[(q[:, 0] != q[:, 1]) & (q[:, 1] != q[:, 2]) & (q[:, 0] != q[:, 2])]; T.append(q); M += [mats[k % len(mats)]] * len(q)
    V = np.array(V); T = np.concatenate(T); x = V[T]; vol = np.einsum("ij,ij->i", x[:, 0], np.cross(x[:, 1], x[:, 2])).sum(); return solid(V, T if vol > 0 else T[:, ::-1], M)
def around(r, z, th): r, z = np.broadcast_to(r, len(th)), np.broadcast_to(z, len(th)); return np.c_[r * np.cos(th), r * np.sin(th), z]


def inset_wave(s, z, L, d):
    """A wave z(s) of period L moved into the metal below it by d, each corner keeping its partner."""
    if not d: return s, z
    p = np.c_[np.r_[s[-1] - L, s, s[0] + L], np.r_[z[-1], z, z[0]]]; e = np.diff(p, axis=0); e /= np.linalg.norm(e, axis=1)[:, None]; n = np.c_[e[:, 1], -e[:, 0]]; b = n[:-1] + n[1:]; b /= (b * n[1:]).sum(1)[:, None]
    q = p[1:-1] + b * d; return q[:, 0], q[:, 1]
def dense(w, n, step=.045):
    """More points along a wave wherever it runs further round than step (radians), so its cylinders stay round."""
    out = []; w = list(w); e = w + [(w[0][0] + 1, w[0][1])]
    for (u, h), (v, k) in zip(e, e[1:]): m = max(1, math.ceil((v - u) * 2 * PI / n / step)); out += [(u + (v - u) * i / m, h + (k - h) * i / m) for i in range(m)]
    return out
def face_teeth(n, wave, r0, r1, z, back, up=True, c=.02, phase=0., mats=(POL, BLACK)):
    """A ring with teeth cut in one end face. wave: [(u, height)] over one tooth, u from 0 to 1, height 0 at the tip and below. back: turned section [(r, z)] from the outside of the ring round to its bore."""
    wave = dense(wave, n); s = 1 if up else -1; u = np.array([(i + a) for i in range(n) for a, h in wave]) / n; h = np.array([h for i in range(n) for a, h in wave]); A = []
    for r, d in ((r0, c), (r0 + c, 0), (r1 - c, 0), (r1, c)): L = 2 * PI * r; q, w = inset_wave(u * L, h, L, d); A.append(around(r, z + s * w, q / r + phase))
    th = u * 2 * PI + phase; R = A + [around(r, zz, th) for r, zz in back]; return rings(R, [mats[0], mats[1], mats[0]] + [mats[1]] * len(back))


# ---------------------------------------------------------------- stem
def stem():
    q = SQ - .01; r = .60; J, G, N = .70, .40, .475                         # half square, turned size, journal, groove, neck behind the square: u_stem in cad/parts.py. The tip, 0 to .20, is ETA's: page 6 draws it .354 across at the very end, .20 of cone, and the groove 7.944 from that end
    P = [(0, 0, BLACK), (.165, 0, POL), (.177, .012, POL), (.25, .20, BLACK), (.25, 2.35, BLACK), (.45, 2.62, BLACK), (.585, 2.716, POL), (r, 2.74, PLAIN), (r, 5.93, POL), (.575, 5.955, BLACK), (N, 5.985, PLAIN), (N, 6.36, BLACK),
         (.665, 6.39, POL), (J, 6.425, BLACK), (J, 7.465, POL), (.68, 7.50, BLACK), (.44, 7.513, PLAIN), (.41, 7.525, PLAIN), (G, 7.55, BLACK), (G, 8.34, PLAIN), (.41, 8.362, PLAIN), (.44, 8.373, BLACK), (.68, 8.385, POL), (J, 8.42, BLACK), (J, 8.87, POL), (.66, 8.93, BLACK), (r, 9.0, BLACK)]
    x2 = REF["winding_stem"]["hi"][0] - X1; xt = XC - .75 - X1; pt = PT; core = r - .55 * pt      # the thread runs from the cut end to 0.75 below the crown
    P += [(r, xt - .10, POL), (core - .01, xt, PLAIN), (core - .01, x2 - .2, PLAIN), (0, x2 - .2, PLAIN)]
    s = lathe([p[:2] for p in P], mats=[p[2] for p in P], n=128)
    a, b = 2.45, 5.99; cut = [prism(rect(q, -2, 3, 2), a, b, mat=GRAIN).rotate((0, 0, 90 * i)) for i in range(4)]; s = minus(s, *cut)
    t = thread(r, pt, 0, x2 - xt + .12, n=64, end=.16).rotate((180, 0, 0)).translate((0, 0, x2)); return on_stem(s + t, X1, TILT)
C.add("winding_stem", stem(), what="Turns the winding pinion by its square, and pulls or pushes the setting lever by its groove.", material="Hardened carbon steel, 0.9 % C", process="Turned, square milled on four sides, thread rolled, journals burnished",
      located="Pilot in the plate, 1.40 journals between plate and bridge", held="Pin of the setting lever in its groove", moves="stem", basis="measured on the ETA sheet; end cut for a 37.2 mm case as crew/ref has it", blow=(9, 0, 0))


# ---------------------------------------------------------------- the two pinions and their Breguet teeth
NT = 12; TIP_W, TIP_S = off_stem("winding_pinion").bounding_box()[2], off_stem("sliding_pinion").bounding_box()[5]
PT12 = PH - .38 * 2 * PI / NT; DEEP = (XS + TIP_S) - (XW + TIP_W); GAP = .006; RT0 = .76
def breguet(sliding):
    """One tooth of the ratchet pair over u = 0 to 1: a steep wall, a tip land with a small bevel, a long ramp, a root. The winding pinion gets the same line turned over, GAP away along the axis and .004 back at the wall, so the two lie in each other."""
    D = DEEP + GAP; ramp = [(u, -.010 - (D - .010) * (u - .135) / .80) for u in np.linspace(.135, .935, 9)]
    if sliding: return [(.010, -D), (.022, -.018), (.045, 0), (.10, 0)] + ramp
    return [(-.022, 0), (.002, -.020), (.014, -D + .018), (.037, -D), (.10, -D)] + [(u, -D - h) for u, h in ramp]


def winding_pinion():
    g = fair(Polygon(section(off_stem("winding_pinion"), .4).exterior), .06); b = off_stem("winding_pinion").bounding_box(); z1 = .738; rb = .71; r1 = 1.145
    t = face_teeth(NT, breguet(False), RT0, r1, TIP_W, [(r1, .05), (RT0, .05)], up=False, phase=PT12)
    body = prism(g, 0, z1, top=.02, bottom=.02, mat=BLACK, side=POL)
    face = lathe([(.5, -.05), (r1 - .03, -.05), (r1 - .03, z1 - .01), (r1 - .005, z1 - .01), (1.0, b[5]), (.5, b[5])], mats=[PLAIN, PLAIN, PLAIN, BLACK, BLACK, PLAIN])
    bore = lathe([(0, -1), (rb, -1), (rb, b[5] - .03), (rb + .03, b[5]), (rb + .05, b[5] + .02), (0, b[5] + .02)], mats=[BLACK, BLACK, POL, POL, POL, BLACK])
    hub = lathe([(.5, TIP_W + DEEP + .02), (RT0 + .02, TIP_W + DEEP + .02), (RT0 + .02, 0), (.5, 0)], mat=BLACK)
    return on_stem(minus(join(t, body, face, hub), bore), XW)
C.add("winding_pinion", winding_pinion(), what="Takes the turn of the stem through its ratchet face and drives the crown wheel with its 13 leaves.", material="Hardened carbon steel", process="Turned, leaves hobbed, Breguet teeth milled, faces polished flat",
      located="Round 1.40 journal of the stem", held="Between plate and barrel bridge", moves="winding_pinion", basis="measured; tooth form of the ratchet face assumed, cut full width", blow=(5, 0, 0))


def setting_teeth(R):
    """Count, depth, form and turn of the round topped teeth that drive setting wheel 1. The count follows its pitch. When the crown is out the lever brings them to within .02 of the root of the wheel,
    so they are as deep as its teeth and .03 more, and slim enough that the wheel still fits between them .86 from the axis, where its upper face stands. Turned so that they find the gaps of the wheel as it is drawn. crew/keyless_moves.py turns the two through each other."""
    g = GEARS["setting_wheel_1"]; n = round(2 * PI * (R - .02) / (PI * g["m"])); h = g["tip_r"] - g["root_r"] + .03; wt, wr, rt = .101, .156, .10; p = 2 * PI / g["z"]; gap = (g["phase"] + p / 2 + p / 2) % p - p / 2
    w = [(-wr - .03, -h), (-wr - .012, -h + .012), (-wr, -h + .04)] + [(wt * math.sin(t), -rt * (1 - math.cos(t))) for t in np.linspace(-PI / 2, PI / 2, 15)] + [(wr, -h + .04), (wr + .012, -h + .012), (wr + .03, -h)]
    return n, h, w, math.atan2(g["pitch_r"] * math.sin(gap), R - .11) - .007          # turned a hair further: the middle of the free way over one tooth
def sliding_pinion():
    R = 1.19; rg = .795; g0, g1 = .95, 1.96; n, h, w, ph = setting_teeth(R)
    a = face_teeth(n, w, .80, R, 0, [(R, g0 - .05), (R - .03, g0), (.80, g0)], up=False, c=.02, phase=ph)
    b = face_teeth(NT, breguet(True), RT0, R, TIP_S, [(R, g1 + .05), (R - .03, g1), (RT0, g1)], up=True, phase=PT12)
    neck = lathe([(0, h - .02), (.81, h - .02), (.81, g0 - .1), (rg, g0 - .1), (rg, g1 + .1), (RT0 + .02, g1 + .1), (RT0 + .02, TIP_S - DEEP - .02), (0, TIP_S - DEEP - .02)], mat=BLACK)
    bore = prism(rect(-SQ, -SQ, SQ, SQ), -1, 4, mat=PLAIN).rotate((0, 0, math.degrees(TILT))); s = minus(join(a, b, neck), bore)
    for z, u in ((h - .02, 1), (TIP_S - DEEP - .02, -1)): s = s - loft(rect(-SQ - .03, -SQ - .03, SQ + .03, SQ + .03), [(z - .001, 0), (z + .03, .03)] if u > 0 else [(z - .03, .03), (z + .001, 0)], [POL]).rotate((0, 0, math.degrees(TILT)))
    return on_stem(s, XS)
C.add("sliding_pinion", sliding_pinion(), what="Slides on the square: outward it locks on the winding pinion, inward it drives the setting wheels.", material="Hardened carbon steel", process="Turned, square broached, both ends milled, polished",
      located="Square of the stem", held="Foot of the yoke in its groove", moves="sliding_pinion", basis="measured; its 11 setting teeth are computed from the pitch of setting wheel 1", blow=(2.5, 0, 0))


# ---------------------------------------------------------------- setting lever and its pins
def lever():
    z0 = box_z("setting_lever")[0] + .428; z0, z1 = round(z0, 3), round(z0 + .49, 3); o = fair(outline("setting_lever", -1.6)); hr = holes("setting_lever", -1.6)[0][2]; hx, hy = REF["screw_setting_lever"]["origin"][:2]; lo = REF["screw_setting_lever"]["lo"][2]      # tapped on the axis of its screw
    s = prism(o, z0, z1, top=.03, bottom=.05, mat=GRAIN, side=PLAIN, rounded=3)
    tap = thread(rad(section("screw_setting_lever", -1.6)) + .010, .25, lo - .5, z1 + .5, n=64, end=.01, x=hx, y=hy)      # crest at angle 0 stands .44 pitch above the point of the screw, as crew/parts/fixings.py cuts it
    s = minus(s, cyl(hr, z0 - 1, z1 + 1, "steel_thread", hx, hy), tap, cone(hr + .05, hr, z0 - .001, z0 + .05, x=hx, y=hy), cone(hr, hr + .05, z1 - .05, z1 + .001, x=hx, y=hy))
    rn = rad(section("setting_lever", -1.0)); rp = rad(section("setting_lever", -2.1)); zn = box_z("setting_lever")[1]; zp = box_z("setting_lever")[0]; hn, hp = .25, .19; NP = 80
    s = minus(s, lathe([(0, z0 - 1), (hn + .06, z0 - 1), (hn + .06, z0), (hn, z0 + .06), (hn, z1 + 1), (0, z1 + 1)], PLAIN, *NOSE, n=NP), lathe([(0, z0 - 1), (hp, z0 - 1), (hp, z1 - .05), (hp + .05, z1), (hp + .05, z1 + 1), (0, z1 + 1)], PLAIN, *PIN, n=NP))
    C.add("setting_lever", s, what="Turns push and pull of the stem into the swing that moves the yoke, and keeps the stem in the watch.", material="Hardened spring steel", process="Stamped, straight grained, edges bevelled and polished, hole tapped S 1.00",
          located="Setting lever screw", held="Setting lever screw, which loosens to let the stem out", moves="setting_lever", basis="measured", blow=(0, 0, -4))
    e = .0015; k = 9; dome = [((rn - .05) * math.cos(t), zn - .022 + .022 * math.sin(t)) for t in np.linspace(0, PI / 2, k)]
    p = lathe([(0, z0), (hn + .058 - e, z0), (hn - e, z0 + .06), (hn - e, z1), (rn, z1), (rn, zn - .06), (rn - .012, zn - .038)] + dome, mats=[BLACK, PLAIN, PLAIN, PLAIN, BLACK, POL, POL] + [BLACK] * k, x=NOSE[0], y=NOSE[1], n=NP)
    C.add("setting_lever_pin", p, what="Rides in the groove of the stem.", material="Hardened steel", process="Turned, polished, riveted flush", located="Hole and shoulder in the nose of the lever", held="Riveted under the lever", moves="setting_lever", basis="measured outside; rivet assumed", blow=(0, 0, -3))
    p = lathe([(0, zp), (rp - .05, zp), (rp - .012, zp + .015), (rp, zp + .05), (rp, z0), (hp - e, z0), (hp - e, z1 - .05), (hp + .048 - e, z1), (0, z1)], mats=[BLACK, POL, POL, BLACK, PLAIN, PLAIN, PLAIN, BLACK, PLAIN], x=PIN[0], y=PIN[1], n=NP)
    C.add("setting_lever_click_pin", p, what="Drops into the notches of the jumper: the two clicks felt at the crown.", material="Hardened steel", process="Turned, polished, riveted flush", located="Hole and shoulder at the far end of the lever", held="Riveted over the lever", moves="setting_lever", basis="measured outside; rivet assumed", blow=(0, 0, -5))
lever()


# ---------------------------------------------------------------- yoke, spring, jumper, wheels
def yoke():
    z0, z1 = box_z("yoke"); hx, hy, hr = holes("yoke", (z0 + z1) / 2)[0]; s = prism(fair(outline("yoke")), z0, z1, top=.03, bottom=.05, mat=GRAIN, side=PLAIN, rounded=3)
    return minus(s, cyl(hr, z0 - 1, z1 + 1, BLACK, hx, hy), cone(hr + .04, hr, z0 - .001, z0 + .04, x=hx, y=hy), cone(hr, hr + .03, z1 - .03, z1 + .001, x=hx, y=hy))
C.add("yoke", yoke(), what="Moves the sliding pinion along the stem, its foot in the groove of the pinion.", material="Hardened steel", process="Stamped, straight grained, edges bevelled and polished", located="Its post", held="Under the jumper plate", moves="yoke", basis="measured", blow=(0, 0, -4))


def yoke_spring():
    """One leg leans on the wall of the sink, the other on the yoke: ETA draws them .01 apart, so that leg is bent out, like a strip held where the round begins, until it touches."""
    z0, z1 = box_z("yoke_spring"); o = fair(outline("yoke_spring")); y = fair(outline("yoke")); P = np.array(o.exterior.coords); c = P[:, 0].mean(); top = P[P[:, 1] > P[:, 1].max() - .5]; tip = top[top[:, 0] > c].mean(0); low = P[P[:, 1] < tip[1] - 5.8]; root = low[low[:, 0] > low[:, 0].max() - .3].mean(0)
    u = (tip - root) / np.linalg.norm(tip - root); n = np.array([u[1], -u[0]]); s = (P - root) @ u / np.linalg.norm(tip - root); on = (P @ n > (tip + root) @ n / 2 - .3) & (s > 0); w = np.where(on, np.where(s < 1, s * s * (3 - s) / 2, 1 + 1.5 * (s - 1)), 0)
    lo, hi = 0., .2; bent = lambda d: Polygon(P + np.outer(w * d, n))
    for _ in range(24): m = (lo + hi) / 2; lo, hi = (m, hi) if bent(m).distance(y) > .001 else (lo, m)
    return prism(bent(lo), z0, z1, top=.04, bottom=.04, mat="spring_steel", bevel="spring_steel", rounded=3)
C.add("yoke_spring", yoke_spring(), what="Presses the yoke, so the sliding pinion stays in the ratchet teeth and slips when the crown is turned back.", material="Spring steel wire, rolled flat", process="Drawn, rolled, bent, blued and polished white", located="Wall of its sink", held="Its own tension between sink and yoke", basis="measured", blow=(0, 0, -5))


def jumper():
    z0, z1 = box_z("setting_lever_jumper"); H = holes("setting_lever_jumper", z1 - .01); s = prism(fair(outline("setting_lever_jumper")), z0, z1, top=.012, bottom=.04, mat=GRAIN, side=PLAIN)
    k = min(range(3), key=lambda i: H[i][2]); cut = []; ra, rb = (max(q[2] for q in holes("setting_lever_jumper", z)) for z in (z0 + .05, z0 + .25)); g = (ra - rb) / .20; R = ra + .05 * g      # the cone of the sink, as measured
    for i, (x, y, r) in enumerate(H):
        if i == k: cut += [lathe([(0, z0 - .01), (R + .025, z0 - .01), (R + .025, z0), (R - .02 * g, z0 + .02), (r, z0 + (R - r) / g), (r, z1 + .001), (0, z1 + .001)], mats=[POL, POL, POL, BLACK, POL, POL, POL], x=x, y=y)]
        else: cut += [cyl(r, z0 - 1, z1 + 1, PLAIN, x, y), cone(r + .035, r, z0 - .001, z0 + .035, x=x, y=y)]
    return minus(s, *cut)
C.add("setting_lever_jumper", jumper(), what="Covers the setting parts and holds the lever in one of two places with the notches of its long spring arm.", material=f"Hardened spring steel sheet, {box_z('setting_lever_jumper')[1] - box_z('setting_lever_jumper')[0]:.2f} mm", process="Stamped, straight grained, edges bevelled, holes polished", located="Post of setting wheel 1 and the cone of its screw", held="One countersunk screw", basis="measured; arm bent to the rest position as in cad", blow=(0, 0, -8))


def setting_wheel(i):
    n = f"setting_wheel_{i}"; z0, z1 = box_z(n); r = rad(Polygon(section(n, (z0 + z1) / 2).interiors[0])); rr = GEARS[n]["root_r"]
    s = prism(gear2(n), z0, z1, top=.018, bottom=.018, mat="steel_circular", side=POL)
    return at(minus(s, cyl(r, z0 - 1, z1 + 1, BLACK), cone(r + .03, r, z0 - .001, z0 + .03), cone(r, r + .03, z1 - .03, z1 + .001), lathe([(r + .12, z0 - .01), (rr - .10, z0 - .01), (rr - .10, z0), (rr - .15, z0 + .05), (r + .17, z0 + .05), (r + .12, z0)], mats=[POL, POL, POL, "steel_circular", POL, POL])), *AT[n])
for i, w in ((1, "Takes the turn of the sliding pinion when the crown is pulled."), (2, "Passes the turn on to the minute wheel, so hands and crown turn the same way.")):
    C.add(f"setting_wheel_{i}", setting_wheel(i), what=w, material="Hardened carbon steel", process="Stamped, hobbed, circular grained, teeth bevelled and polished", located="Its post", held="Under the jumper plate", moves=f"setting_wheel_{i}", basis="measured", blow=(0, 0, -5))


# ---------------------------------------------------------------- crown: a common case part, not ETA's
def crown_shell():
    n = 32; Rm = 3.245; H = REF["crown"]["hi"][0] - XC; t = np.array([-1, -.93, -.8, -.6, -.35, 0, .35, .6, .8, .93]); th = np.array([(i + a / 2) * 2 * PI / n for i in range(n) for a in t]); g = np.tile((1 - np.sqrt(1 - (.975 * t) ** 2)) / (1 - math.sqrt(1 - .975 ** 2)), n)
    za, zm, zb = .62, 1.62, 3.02; Rf = lambda z: Rm - (Rm - 2.62) * ((zm - z) / (zm - za)) ** 2.2 if z < zm else Rm - (Rm - 2.02) * ((z - zm) / (zb - zm)) ** 2.1
    P = [(1.0, .05, POL), (1.05, 0, BLACK), (1.92, 0, POL), (2.0, .08, BLACK), (2.0, .50, PLAIN), (2.06, .56, BLACK), (2.30, .60, BLACK)]; A = [around(r, z, th) for r, z, m in P]; M = [p[2] for p in P]
    zz = np.linspace(za, zb, 22); zz = np.r_[za, za + .012, za + .04, zz[1:]]; off = np.r_[.045, .018, np.zeros(len(zz) - 2)]      # rib ends with a broken edge
    for z, o in zip(zz, off): d = .27 * min(1, .35 + .65 * math.sin(PI * (z - za + .12) / (zb - za + .24))) * Rf(z) / Rm; A.append(around(Rf(z) - d * g - o, z, th)); M.append(BLACK)
    Q = [(1.80, 3.06, BLACK), (1.74, 3.09, PLAIN), (1.74, 3.17, POL), (1.79, 3.22, BLACK)] + [(1.79 * math.cos(a), 3.22 + (H - 3.22) * math.sin(a), BLACK) for a in np.linspace(0, PI / 2, 12)[1:]]
    Q += [(0, 2.98, PLAIN), (.85, 2.98, PLAIN), (1.0, 2.90, PLAIN)]
    A += [around(r, z, th) for r, z, m in Q]; M += [p[2] for p in Q]; return on_stem(rings(A, M), XC)
C.add("crown", crown_shell(), what="The knob: turned to wind, pulled to set.", material="Stainless steel 1.4435", process="Turned, ribs milled, polished", located="Pressed on its threaded core", held="Press fit on the core", moves="stem", basis="assumed: a common pocket watch crown, not ETA's; diameter and length as crew/ref", blow=(16, 0, 0))

def crown_core():
    L = 2.90; x2 = REF["winding_stem"]["hi"][0] - XC; s = lathe([(0, .12), (.958, .12), (.998, .16), (.998, L - .02), (.86, L + .06), (0, L + .06)], "brass_plain")
    d = lathe([(0, 1), (R0 - .13, 1), (R0 - .13, x2 + .24), (0, x2 + .24 + (R0 - .13) * .6)], "brass_plain", n=64)
    t = thread(R0 + .008, PT, -PT, x2 + .4, n=64, end=.001).rotate((180, 0, 0)).translate((0, 0, x2)) ^ cyl(1, 0, x2 + .12, "brass_plain"); return on_stem(minus(s, t, d, cone(R0 + .06, R0 - .1, .119, .279)), XC, TILT)      # same turn of the thread as on the stem, .008 wider
C.add("crown_core", crown_core(), what="Carries the thread that screws on the stem.", material="Brass CuZn39Pb3", process="Turned, tapped S 1.20", located="Bore in the roof of the crown", held="Pressed in the crown", moves="stem", basis="assumed: common part, not ETA's", blow=(13, 0, 0))

# ---------------------------------------------------------------- grease where steel rubs on steel
AIR = .0015                                                                 # grease and steel never share a face: a cut stays clean and light finds one surface at a time
def film(name, blob, *near, what, moves, trim=()):
    """What is left of a small blob of grease between the parts it touches."""
    b = blob.bounding_box(); room = Manifold.cube([b[i + 3] - b[i] + .1 for i in range(3)]).translate([b[i] - .05 for i in range(3)]); cut = list(trim)
    for n in near: k = C.parts[n]["s"] ^ room; cut += [k] + [k.translate([AIR * (i == a) * d for i in range(3)]) for a in range(3) for d in (1, -1)]
    s = minus(blob, *cut); p = max(s.decompose(), key=lambda q: q.volume())
    C.add(name, paint(p, "grease"), what=what, material="Watch grease, thick, for sliding steel", process="Set with an oiler", located="Between the rubbing faces", held="Surface tension", moves=moves, basis="assumed", blow=C.parts[near[-1]]["blow"])
def pad(x0, x1, r, h, a0, a1, wall=.05, lean_=.3, n=49, k=21):
    """A smear of grease on a turned groove, about the axis z: thickest near the middle of its angle, thin at its ends, climbing both walls a little."""
    S = []; t = np.linspace(-1, 1, k); x = (x0 + x1) / 2 + t * (x1 - x0) / 2
    for i, u in enumerate(np.linspace(-1, 1, n)):
        f = max(0, 1 - abs(u) ** 2.4) ** .8; a = (a0 + a1) / 2 + u * (a1 - a0) / 2; w = 1 - .10 * (1 - f); top = r + .001 + f * (h * (1 + lean_ * .3 * math.sin(3.1 * u + .6)) + wall * np.abs(t) ** 6)
        P = np.r_[np.c_[np.full(k, r), (x0 + x1) / 2 + w * (x - (x0 + x1) / 2)], np.c_[top, (x0 + x1) / 2 + w * (x - (x0 + x1) / 2)][::-1]]; q = np.c_[P[:, 0] * math.cos(a), P[:, 0] * math.sin(a), P[:, 1]]; S.append(np.tile(q.mean(0), (len(q), 1)) if i in (0, n - 1) else q)
    return rings(S, ["grease"])
def ratchet_film():
    """The thin layer between the two ratchet faces, drawn straight from the two tooth lines."""
    A, B = ([(u + k, h) for k in (-1, 0, 1) for u, h in breguet(q)] for q in (True, False)); ya, yb = (lambda u, W=W: np.interp(u, *np.array(W).T) for W in (A, B)); d = .0015
    U = sorted({round((u + e) % 1, 5) for q in (True, False) for u, h in breguet(q) for e in (-d, 0, d)} | {round(k / 24, 5) for k in range(24)}); U = np.array([u for i, u in enumerate(U) if not i or u - U[i - 1] > 4e-4]); near = [-d, -d / 2, 0, d / 2, d]
    lo = TIP_S + XS - XW + np.max([ya(U + e) for e in near], 0) + AIR; hi = TIP_W - np.max([yb(U + e) for e in near], 0) - AIR; hi = np.maximum(hi, lo + .001); th = ((U[None, :] + np.arange(NT)[:, None]).ravel()) * 2 * PI / NT + PT12; lo, hi = np.tile(lo, NT), np.tile(hi, NT); m = (lo + hi) / 2
    return on_stem(rings([around(.80, lo, th), around(1.115, lo, th), around(1.127, m, th), around(1.115, hi, th), around(.80, hi, th), around(.788, m, th)], ["grease"]), XW)
def greases():
    x0, x1 = X1 + 7.553, X1 + 8.337; ry = rad(section("setting_lever", -1.0)); zt = box_z("setting_lever")[1]; G = .40 + AIR
    skirt = lathe([(0, zt - .12), (ry + .002, zt - .12), (ry + .006, zt - .07), (ry + .014, zt - .03), (ry + .05, zt + .02), (0, zt + .02)], "grease", *NOSE, n=96) ^ on_stem(cyl(.54, x0, x1, "grease"), 0)
    film("grease_stem_groove", on_stem(pad(x0, x1, G, .032, -1.05, 1.15), 0) + skirt, "winding_stem", "setting_lever_pin", what="Lets the stem turn on the pin of the setting lever.", moves="setting_lever")
    C.add("grease_ratchet_teeth", ratchet_film(), what="Greases the ratchet teeth, which slip when the crown is turned back.", material="Watch grease, thick, for sliding steel", process="Set with an oiler", located="Between the rubbing faces", held="Surface tension", moves="sliding_pinion", basis="assumed", blow=(3.7, 0, 0))
    film("grease_yoke_groove", on_stem(pad(.95 + .02, 1.96 - .02, .795 + AIR, .034, -.62, .55, wall=.04), XS), "sliding_pinion", "yoke", what="Lets the pinion turn against the foot of the yoke.", moves="yoke")
    z0, z1 = box_z("setting_lever_jumper"); q = grow(section("setting_lever_jumper", z1 - .02), .045, False).intersection(circle(rad(section("setting_lever", -2.1)) + .05, *PIN)); q = q if q.geom_type == "Polygon" else max(q.geoms, key=lambda g: g.area)
    film("grease_jumper_notch", prism(q.simplify(.002), z0 + .03, z1 - .012, .02, .02, "grease", bevel="grease"), "setting_lever_jumper", "setting_lever_click_pin", what="Lets the pin of the lever slide from notch to notch.", moves="setting_lever")
greases()


if __name__ == "__main__": C.save()
