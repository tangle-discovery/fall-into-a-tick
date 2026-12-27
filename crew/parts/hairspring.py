#!/usr/bin/env python3
"""Hairspring, collet with its two weld spots, Etachron stud with its glue, stud holder, pin holder with its key and pins, index.

The spring is the solved curve of build/geometry.json, arc by arc, bent to the pose of the balance: the inner end goes with the collet, the outer end stays in the stud.
Shapes of collet, stud and key follow ETA CT 6497-1 (2016), page 1 (plan) and page 16 (parts 27, 28-2, 28-3, 28-4, seen from above and below); heights and places follow ref()."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from crew.kit import *

G = GEO["hairspring"]; W, H, L0 = G["thickness"], G["height"], G["length"]; X0, Y0 = BAL[:2]; HOME = [(X0, Y0, 0, 0)]
box_ = lambda id: ref(id).bounding_box()
Z0 = box_("hairspring")[2]; Z1 = Z0 + H; ZM = (Z0 + Z1) / 2
ZH0, ZH1 = box_("stud_holder")[2::3]; ZP0, ZP1 = box_("regulator_pin_holder")[2::3]; ZI0 = box_("regulator_index")[2]; ZI1 = ZI0 + ZP1 - ZP0
ZSEAT = PAR["stack"]["cock_ring_top"]                        # top of the cock ring, where the stack starts
LIE = .003                                                 # film between two rings that lie on each other
BORE = round(min(math.hypot(x - X0, y - Y0) for x, y in outline("stud_holder").exterior.coords), 2) + .0005
A_ST, A_PN = math.radians(G["stud"]["angle_deg"]), math.radians(G["pins"]["angle_deg"])


# ---------------------------------------------------------------- the spring
def curve(sag=.00015):
    """Dense points on the solved centre line, about the arbor, with the length run so far. Every three points of the file lie on one arc."""
    C = np.array(G["centreline"], float); P = [C[0]]; S = [0.]
    for i in range(0, len(C) - 2, 2):
        a, b, c = C[i:i + 3]; u, v = b - a, c - a; d = 2 * (u[0] * v[1] - u[1] * v[0]); lc = np.hypot(*v)
        if abs(d) < 1e-9 * lc: n = max(1, int(lc / .05)); q = a + np.outer(np.arange(1, n + 1) / n, v); ds = lc / n
        else:
            uu, vv = u @ u, v @ v; o = a + np.array([v[1] * uu - u[1] * vv, u[0] * vv - v[0] * uu]) / d; r = np.hypot(*(a - o)); t0 = math.atan2(*(a - o)[::-1]); t1 = math.atan2(*(c - o)[::-1]); sg = 1 if d > 0 else -1; dt = (sg * (t1 - t0)) % (2 * PI)
            n = max(2, int(math.ceil(dt * r / min(.07, math.sqrt(8 * r * sag))))); t = t0 + sg * dt * np.arange(1, n + 1) / n; q = o + r * np.c_[np.cos(t), np.sin(t)]; ds = dt * r / n
        P += list(q); S += list(S[-1] + ds * np.arange(1, n + 1))
    return np.array(P), np.array(S)


def bend(P, S, a):
    """Turn each point by the share of the swing that is left there: all of it at the collet, none at the stud."""
    t = a * (1 - S / S[-1]); c, s = np.cos(t), np.sin(t); return np.c_[c * P[:, 0] - s * P[:, 1], s * P[:, 0] + c * P[:, 1]]


def strip(P, S, k0=0, k1=None):
    """Rolled strip on edge: flat sides, edges rounded as the rolls leave them."""
    T = np.gradient(P, S, axis=0, edge_order=2); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.c_[-T[:, 1], T[:, 0]]; P, N = P[k0:k1], N[k0:k1]; k = len(P); b = .016; w = W / 2
    t = np.radians([0, 28, 58, 90, 122, 152, 180]); sec = [(w * math.cos(q), Z1 - b + b * math.sin(q)) for q in t] + [(-w * math.cos(q), Z0 + b - b * math.sin(q)) for q in t]; m = len(sec)
    V = np.concatenate([np.c_[P + N * x, np.full(k, z)] for x, z in sec]); i = np.arange(k - 1); F = []
    for j in range(m): g = (j + 1) % m; F += [np.c_[j * k + i, g * k + i, g * k + i + 1], np.c_[j * k + i, g * k + i + 1, j * k + i + 1]]
    F += [np.array([[0, (j + 1) * k, j * k] for j in range(1, m - 1)]), np.array([[k - 1, j * k + k - 1, (j + 1) * k + k - 1] for j in range(1, m - 1)])]; F = np.concatenate(F); x = V[F]
    return solid(V, F if np.einsum("ij,ij->i", x[:, 0], np.cross(x[:, 1], x[:, 2])).sum() > 0 else F[:, ::-1], "hairspring")


# ---------------------------------------------------------------- collet: four lobes, bore eased on two sides, the spring welded on one lobe
def collet(P, S):
    b = ref("collet").bounding_box(); z0, z1 = b[2], b[5]; R = PAR["hairspring"]["collet_radius"]; rb = PAR["stack"]["collet_bore"] / 2 - .002
    half = math.radians(8.5); a0 = math.atan2(P[0, 1], P[0, 0]) + half; g = PI / 4 - half; h, d = R * math.sin(g), R * math.cos(g); low = rb + .092; s = d - low; rr = (h * h + s * s) / (2 * s)
    q = circle(R, n=360)
    for i in range(4): t = a0 + PI / 4 + i * PI / 2; q = q.difference(circle(rr, (low + rr) * math.cos(t), (low + rr) * math.sin(t), n=480))
    q = turn2(q, 0).difference(circle(rb, n=160)); e = a0 + PI / 4
    for t in (e, e + PI): q = q.difference(circle(rb - .035, .07 * math.cos(t), .07 * math.sin(t), n=128))
    T = np.gradient(P, S, axis=0, edge_order=2); N = np.c_[-T[:, 1], T[:, 0]] / np.linalg.norm(T, axis=1)[:, None]; k = int(np.searchsorted(S, .34)); inn = P[:k] + N[:k] * W / 2; out = P[:k] * 1.4
    ext = inn[0] - (inn[1] - inn[0]) / np.hypot(*(inn[1] - inn[0])) * .05; q = q.difference(Polygon(np.r_[[ext], inn, out[::-1], [ext * 1.4]]).buffer(0))      # the lobe is lapped to the inner face of the strip
    q = biggest(q)
    body = prism(q, z0, z1, top=.025, bottom=.02, mat="steel_circular", side="steel_plain", bot="steel_plain", rounded=2)
    spots = []
    for s_ in (.065, .145):
        i = int(np.searchsorted(S, s_)); p, n = P[i], -N[i]; f = W / 2; r = .030
        sp = along_x(lathe([(0, -f - .030), (r * .45, -f - .026), (r * .8, -f - .012), (r, f - .004), (r, f), (r * .8, f + .0035), (r * .45, f + .0055), (0, f + .0065)], "steel_plain", n=32)); spots.append((sp, (p[0], p[1], ZM, math.atan2(n[1], n[0]))))
    return body, spots


# ---------------------------------------------------------------- Etachron stud and its glue, own axis at (0, 0), x outward
def cap(z0, z1, flat, across, bulge, mat, bevel=.03):
    """Rectangle with two curved ends, the curved ends along y."""
    w, h = across / 2, flat / 2; r = (w * w + bulge * bulge) / (2 * bulge); t = np.linspace(-math.asin(w / r), math.asin(w / r), 41); e = np.c_[r * np.sin(t), h + bulge - r + r * np.cos(t)]
    return prism(Polygon(np.r_[e, -e]), z0, z1, top=bevel, bottom=.012, mat=mat, side="steel_plain" if mat[0] == "s" else mat, bot="steel_plain" if mat[0] == "s" else mat, bevel="bevel_polished" if mat[0] == "s" else mat, rounded=3)

SLOT = W / 2 + .022; ZS = Z1 + .022
def stud_profile(d=0.):
    b = box_("hairspring_stud"); z0 = b[2]; zt = ZSEAT - .005; e = .012; zc = (Z1 + zt) / 2 - .017
    return [(0, z0 - d), (.185 + d, z0 - d), (.205 + d, z0 + .02 - d), (.245 + d, Z1 + .02), (.262 + d, Z1 + .05), (.262 + d, zc - .02), (.262 + d - e, zc - .02 + e), (.262 + d - e, zc), (.300 + d - e, zc), (.300 + d, zc + e), (.300 + d, zt - e), (.300 + d - e, zt), (.172 + d, zt), (.172 + d, ZH1 + .02), (0, ZH1 + .02)]
def stud():
    b = box_("hairspring_stud"); body = lathe(stud_profile(), "steel_plain", n=128) + cap(ZH1 + LIE, b[5], .80, .69, .11, "steel_circular")
    dot = lathe([(0, b[5] - .016), (.028, b[5] + .004), (0, b[5] + .004)], "steel_plain", n=32); q = prism(rect(-SLOT, -1, SLOT, 1), 0, ZS, mat="steel_plain"); c = .012
    lead = prism(Polygon([(-SLOT - c, b[2] - .001), (SLOT + c, b[2] - .001), (SLOT, b[2] + c), (-SLOT, b[2] + c)]), -1, 1, mat="bevel_polished", bevel="bevel_polished").rotate((90, 0, 0)); return minus(body, dot, q, lead)
def glue(st, wire_local):
    b = box_("hairspring_stud")[2]; fill = prism(rect(-SLOT, -1, SLOT, 1), b + .012, ZS, mat="shellac") ^ lathe(stud_profile(-.004), "shellac", n=128)
    bead = ball(1, 0, 0, 0, "shellac", 40).scale((.043, .040, .105)).translate((0, -.222, ZM)); end = ball(1, 0, 0, 0, "shellac", 40).scale((.040, .022, .090)).translate((0, .222, ZM))
    return minus(join(fill, bead, end), st, wire_local)


# ---------------------------------------------------------------- the three rings
def loops(id):
    """Shadow of a measured part on the plate, about the arbor."""
    out = Polygon()
    for p in ref(id).project().to_polygons(): out = out.symmetric_difference(Polygon(np.array(p)).buffer(0))
    return biggest(out)
def biggest(q): return max(getattr(q, "geoms", [q]), key=lambda u: u.area)
def own(id):
    """The same about the arbor, with the chords of every drawn curve made fine again: points on the smooth curve through the measured ones."""
    q = affinity.translate(loops(id), -X0, -Y0).simplify(.0004)
    def fine(r):
        c = np.array(r.coords)[:-1, :2]; e = np.roll(c, -1, 0) - c; l = np.hypot(*e.T); p = np.roll(e, 1, 0); lp = np.roll(l, 1); turn_ = np.arctan2(p[:, 0] * e[:, 1] - p[:, 1] * e[:, 0], (p * e).sum(1)); t = p / (lp ** 2)[:, None] + e / (l ** 2)[:, None]; t /= np.hypot(*t.T)[:, None]; out = []
        for i in range(len(c)):
            j = (i + 1) % len(c); k, m = turn_[i], turn_[j]; out.append(c[i])
            if .02 < l[i] < .6 and k * m > 0 and .004 < abs(k) < .35 and .004 < abs(m) < .35 and max(lp[i], l[j]) / l[i] < 40:
                n = int(math.ceil(l[i] / .045)); a, b = t[i], t[j]; h = e[i] / l[i]; ca, cb = math.acos(min(1, a @ h)), math.acos(min(1, b @ h))
                if max(ca, cb) > 2.2 * min(ca, cb): continue           # one end runs into a straight side
                for u in np.arange(1, n) / n: out.append(c[i] * (2 * u ** 3 - 3 * u ** 2 + 1) + a * l[i] * (u ** 3 - 2 * u ** 2 + u) + c[j] * (3 * u ** 2 - 2 * u ** 3) + b * l[i] * (u ** 3 - u ** 2))
        return out
    return biggest(Polygon(fine(q.exterior), [fine(r) for r in q.interiors]).buffer(0))
TOP = dict(mat="steel_black_polished", side="steel_plain", bot="steel_plain", rounded=3)

def stud_holder():
    q = turn2(own("stud_holder"), -A_ST); win = max(q.interiors, key=lambda r: Polygon(r).area); c = Polygon(win).centroid; q = turn2(q, -math.atan2(c.y, c.x)); win = max(q.interiors, key=lambda r: Polygon(r).area)      # the ring is turned on the block until its window and fork stand square behind the stud
    R = G["stud"]["radius"]; arm = q.intersection(rect(R - .35, 0, 9, 2)); arm = unary_union([arm, affinity.scale(arm, 1, -1, origin=(0, 0))]); arm = arm.buffer(.15, join_style="mitre").buffer(-.15, join_style="mitre"); xe = max(p[0] for p in arm.exterior.coords)      # the side of the arm that the stud does not cut, on both sides
    q = unary_union([Polygon(q.exterior).difference(rect(R - .32, -2, 9, 2)), arm, rect(R - .4, -.5, xe - .1, .5)]).difference(Polygon(win)); r = .178; q = q.difference(circle(r, R, 0, n=96)).difference(Polygon([(R, -.150), (R + .16, -.150), (9, -.150 - (9 - R - .16) * .95), (9, .150 + (9 - R - .16) * .95), (R + .16, .150), (R, .150)]))
    q = soften(q.difference(circle(BORE, n=400)).buffer(0), .012, .015); q = biggest(q)
    return prism(q, ZSEAT + LIE, ZH1, top=.04, bottom=.015, **TOP)


def pin_holder():
    q = turn2(own("regulator_pin_holder"), -A_PN); R = G["pins"]["radius"]; x0 = min(p[0] for r in q.interiors for p in r.coords if p[0] > 2.6 and abs(p[1]) < .3); w = .125; xe = max(p[0] for p in q.exterior.coords)
    q = unary_union([Polygon(q.exterior), rect(R - .5, -.4, R + .55, .4)]).difference(LineString([(x0 + w, 0), (xe + 1, 0)]).buffer(w, quad_segs=24)).difference(circle(.196, R, 0, n=96))
    q = soften(q.difference(circle(BORE, n=400)).buffer(0), .008, .015); q = biggest(q)
    return prism(q, ZH1 + LIE, ZP1, top=.04, bottom=.015, **TOP)


def index():
    """Split ring with a hook inside that snaps in the groove of the shock block and holds the two rings below it; pointer bent up once, close to the ring."""
    q = own("regulator_index"); tip = max(q.exterior.coords, key=lambda p: math.hypot(*p)); far = [p for p in q.exterior.coords if math.hypot(*p) > math.hypot(*tip) - .12]; a = math.atan2(sum(p[1] for p in far), sum(p[0] for p in far)); q = turn2(q, -a)
    gap = ring(BORE + .004, BORE + .03).difference(q.buffer(.0005)); gap = biggest(gap).centroid; at_ = math.atan2(gap.y, gap.x); ro = 2.47; rs = 2.405
    flat = soften(unary_union([q, circle(ro, n=480)]), .09, 0).difference(circle(BORE, n=400)); body = prism(flat, ZP1 + LIE, ZI1, top=.04, bottom=.015, **TOP)
    sb = ref("shock_block_upper"); wide = lambda z: max(np.hypot(np.array(p)[:, 0] - X0, np.array(p)[:, 1] - Y0).max() for p in sb.slice(z).to_polygons()); zz = np.arange(ZI1 + .01, ZI1 + .4, .0025); rz = np.array([wide(z) for z in zz]); rg = rz.min(); bz = zz[rz < rg + .012]
    g0, g1 = min(bz) + .004, max(bz) - .004; ri = rg + .006
    hook = lathe([(BORE, ZI1 - .06), (rs + .02, ZI1 - .06), (rs + .02, ZI1 - .01), (rs, ZI1), (rs, g1 - .03), (rs - .012, g1 - .011), (rs - .03, g1), (ri + .012, g1), (ri, g1 - .012), (ri, g0 + .012), (ri + .012, g0), (BORE, g0)], mats=["steel_plain"] * 3 + ["steel_plain"] + ["bevel_polished"] * 2 + ["steel_black_polished", "bevel_polished", "steel_plain", "steel_plain", "steel_plain", "steel_plain"], n=400)
    xb = 2.90; k = .12; rad = .5; lo = xb - rad * k / 2; hi = xb + rad * k / 2                                       # one bend of 7 degrees with a radius of 0.5
    def lift(x): return 0 if x < lo else (x - lo) ** 2 / (2 * rad) if x < hi else (hi - lo) ** 2 / (2 * rad) + k * (x - hi)
    cuts = list(np.linspace(lo, hi, 6)); parts = []; rest = body
    for x in cuts: far_, near = rest.split_by_plane((1, 0, 0), x); parts.append(near); rest = far_
    parts.append(rest); s = join([p.warp(lambda v: (v[0], v[1], v[2] + lift(v[0]))) for p in parts if not p.is_empty()] + [hook]); slit = .055; e = .012
    saw = prism(rect(1, -slit / 2, 3, slit / 2), 1, 3, mat="steel_plain"); return minus(s, saw.rotate((0, 0, math.degrees(at_)))), a


# ---------------------------------------------------------------- the key and the two pins it turns, own axis at (0, 0), x outward
ZR = Z1 + .25                                              # floor of the slot between the pins
def key():
    zt = box_("regulator_key")[5]; e = .012; z = ZH1 + LIE - .004
    body = lathe([(0, ZR), (.235, ZR), (.235, ZSEAT + .045), (.268 - e, ZSEAT + .045), (.268, ZSEAT + .045 + e), (.268, z - e), (.268 - e, z), (.190, z), (.190, ZP1 + .03), (0, ZP1 + .03)], "brass_gilt", n=128) + cap(ZP1 + LIE, zt, .82, .69, .12, "brass_gilt").rotate((0, 0, 90))
    d = .035; sink = lathe([(0, zt - d), (.158, zt - d), (.158, zt - .014), (.173, zt + .001), (0, zt + .001)], "brass_circular", mats=["brass_circular", "brass_gilt", "brass_gilt", "brass_gilt", "brass_gilt"], n=96)
    rivet = lathe([(0, zt - .06), (.069, zt - .06), (.069, zt - d + .010)] + [(.069 * math.cos(t), zt - d + .010 + .016 * math.sin(t)) for t in np.radians([25, 50, 70])] + [(0, zt - d + .026)], "brass_gilt", n=64); return minus(body, sink) + rivet
def pin():
    """One leg of the split stem, on the +x side: round outside, crowned where the spring touches it."""
    h = (W + G["pins"]["clear_gap"]) / 2; z0 = box_("regulator_pin_1")[2]; P = [(0, z0), (.060, z0), (.085, z0 + .012), (.104, z0 + .04), (.130, z0 + .10), (.150, z0 + .17), (.168, Z1 - .02), (.186, Z1 + .06), (.206, Z1 + .13), (.224, Z1 + .19), (.235, Z1 + .235), (.235, ZR), (0, ZR)]
    y = np.linspace(-.26, .26, 41); side = Polygon(np.r_[np.c_[h + y * y / (2 * .55), y], [[1, .26], [1, -.26]]]); s = lathe(P, "brass_gilt", n=128) ^ prism(side, z0 - 1, ZR + 1, mat="brass_gilt")
    lead = prism(Polygon([(-.1, z0 - .01), (h + .030, z0 - .01), (h + .022, z0 + .012), (h, z0 + .055), (-.1, z0 + .055)]), -1, 1, mat="brass_gilt").rotate((90, 0, 0)); return minus(s, lead)


def main():
    c = Crew("hairspring"); a = pose("balance"); P, S = curve(); B = bend(P, S, a); sp = strip(B, S); col, spots = collet(P, S); weld = join([at(s, *p) for s, p in spots]); col = minus(col, weld); sp = minus(sp, turn(weld, a))
    k0 = int(np.searchsorted(S, S[-1] - 1.2)); tail = strip(B, S, k0); sx, sy, kx, ky = G["stud"]["x"], G["stud"]["y"], G["pins"]["x"], G["pins"]["y"]; st = stud(); gl = glue(st, tail.translate((-sx, -sy, 0)).rotate((0, 0, -math.degrees(A_ST)))); ST = [(X0 + sx, Y0 + sy, 0, A_ST)]; KY = [(X0 + kx, Y0 + ky, 0, A_PN)]
    ix, ai = index(); ang = math.degrees(a); eta = "ETA CT 6497-1, 2016, "
    c.add("hairspring", sp, "drives the balance back to the middle, 2.5 swings each way in a second", "Nivarox, blued tone from the heat setting", "wire rolled flat, wound in fours, heat set", "inner end on the collet, outer end in the stud", "welded inside, glued outside", moves="hairspring", places=HOME, basis=f"computed: build/geometry.json, 13.3 turns; bent by {ang:.1f} deg at the collet, 0 at the stud", blow=(0, 0, 5))
    c.add("collet", col, "holds the inner end of the spring and turns with the staff", "Nivatronic alloy", "turned, four sides milled hollow, bore eased on two sides, top lapped", "collet seat of the staff", "press fit, two sides of the bore spring", moves="balance", places=HOME, basis=f"measured: {eta}p16, four lobes, no slit; diameter 1.40 and bore 0.68 published 1981", blow=(0, 0, 5))
    c.add("collet_weld", spots[0][0], "joins the spring to the collet", "melted Nivarox and collet metal", "laser spot weld through the strip", "on one lobe of the collet", "one metal with both", moves="balance", places=[(X0 + p[0], Y0 + p[1], p[2], p[3]) for s, p in spots], basis="ours: a laser welded collet is published, number and size of the spots assumed", blow=(0, 0, 5))
    c.add("hairspring_stud", st, "holds the outer end of the spring", "steel", "turned in steps, two flats and a slot milled, cap lapped", "neck in the fork of the stud holder, cap on its top", "clipped in the fork", moves="regulator", places=ST, basis=f"measured: {eta}p1 and p16, part 27; heights from ref", blow=(0, 0, 9))
    c.add("stud_glue", gl, "fixes the spring in the slot of the stud", "shellac", "melted in, with a small bead where the spring enters", "slot of the stud", "sticks", moves="regulator", places=ST, basis="ours: Etachron studs are glued, size of the bead assumed", blow=(0, 0, 9))
    c.add("stud_holder", stud_holder(), "carries the stud; turned to set the beat", "steel", "stamped, hardened, black polished, edges bevelled", "round the shock block, on the ring of the cock", "its own spring on the block, under the ring above", moves="regulator", places=[(X0, Y0, 0, A_ST)], basis=f"measured: {eta}part 28-2", blow=(0, 0, 11))
    c.add("regulator_pin_holder", pin_holder(), "carries the key with the two pins; turned to set the rate", "steel", "stamped, slotted, hardened, black polished, edges bevelled", "round the shock block, on the stud holder", "its own spring on the block, under the index", moves="regulator", places=[(X0, Y0, 0, A_PN)], basis=f"measured: {eta}part 28-3", blow=(0, 0, 13))
    c.add("regulator_index", ix, "points at the scale on the cock and keeps the two rings below it down", "steel", "stamped, bent, split, black polished, edges bevelled", "round the shock block, on the pin holder", "hook inside the ring, snapped in the groove of the block", moves="regulator", places=[(X0, Y0, 0, ai)], basis=f"measured: {eta}part 28-4; hook ours, from the groove in the block", blow=(0, 0, 16))
    c.add("regulator_key", key(), "turns in the arm to close or open the pins on the spring", "brass, gilt", "turned, cap milled on two sides", "round hole in the slot of the arm", "the two sides of the slot spring on its neck", moves="regulator", places=KY, basis=f"measured: {eta}p1 and p16, part 28-3", blow=(0, 0, 15))
    for i, t in ((1, PI), (2, 0)): c.add(f"regulator_pin_{i}", pin(), "stops the spring on one side, so it bends from here", "brass, gilt", "one half of the split stem of the key, slot sawn and polished", "the key", "one piece with the key", moves="regulator", places=[(KY[0][0], KY[0][1], 0, A_PN + t)], basis=f"measured: {eta}p16, part 28-3 from below; gap to the spring computed", blow=(0, 0, 15))
    return c.save()


if __name__ == "__main__": main()
