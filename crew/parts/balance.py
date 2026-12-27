"""The balance: screwed glucydur wheel, gold timing and mean time screws, washers, staff, double roller, impulse jewel in its shellac.

    python crew/parts/balance.py        writes build/crew/balance.glb and .json, prints the solved inertia

Everything is built about its own axis: x y from the balance arbor, z as in the movement, and turned to the escapement frame when it is set down (HOME).
That is the drawn angle of the measured machine; kit.save() turns the lot to its pose, because every part says moves="balance". In that frame the lever lies at -y, so the impulse jewel is at -y and one arm points to +y. The inner radius of the rim is not typed: it is solved, so that
all that turns has the inertia of movement.yaml, from the solids themselves.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from crew.kit import *
from scipy.optimize import brentq

B, S, F = PAR["balance"], PAR["stack"], PAR["fits"]; E = GEO["escapement"]; J, RO = E["impulse_jewel"], E["roller"]; FR = LAY["escapement_frame"]["angle_rad"]; ZE = LAY["escape_plane_z"]
HOME = [(*BAL, 0, FR)]
RHO = dict(glucydur=8.3, gold=15.5, steel=7.8, ruby=4.0, shellac=1.15, collet=PAR["materials"]["nivarox"])      # g/cm3 = mg/mm3
ZB = S["balance_rim_bottom"]; H = S["balance_rim_height"]; ZT = ZB + H; ZA = ZB + S["balance_arm_thickness"]; ZM = ZB + H / 2      # foot of rim and arms, top of rim, top of arms, line of the screws
R = B["outer_diameter"] / 2                       # over the heads of the mean time screws
RIM = R - .50                                     # outside of the rim itself
NA, NS = 3, 18                                    # arms, screws: 18 divides by 2 and by 3, so every screw has its opposite and every arm its screw
BEV = .05                                         # bevel of the rim
G = "glucydur"
# timing screws, S 0.35: head, thread
HR, TR, TP = .280, .175, .090; FIT = .004; SEAT = HR + .0085; RS = math.sqrt(RIM ** 2 - SEAT ** 2)      # RS: the faced flat a head sits on
GAP = .0006                                      # between surfaces that touch, so that a cut never finds two faces in one place
DIMPLE = .16                                      # ball cutter of the poising marks
WASHER = .040; SLOT_W, SLOT_D = .100, .150


def spin(s):
    """Volume, moment about the z axis and first moments of a closed solid, exactly, from its triangles."""
    v, t, _ = faces(s); a, b, c = (v[t[:, i]] for i in range(3)); d = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6; q = a + b + c
    return d.sum(), (d[:, None] * (a * a + b * b + c * c + q * q))[:, :2].sum() / 20, (d[:, None] * q).sum(0) / 4


def rod(r, z0, z1, mat="gold", c0=0., c1=0., n=72):
    """Round bar with enough sides for a close look; c0, c1: bevels at its ends."""
    return lathe([(0, z0), (r - c0, z0)] + ([(r, z0 + c0)] if c0 else []) + [(r, z1 - c1)] + ([(r - c1, z1)] if c1 else []) + [(0, z1)], mat, n=n)
def helix(r, z0, z1, point=False):
    """The thread of screw or tap, in one phase for all heights, so a screw always finds the flanks of its hole. point: bevelled at the tip and run out at the head, as a die leaves it."""
    s = thread(r, TP, z0 - .1, z1 + .1, "gold" if r == TR else G, n=40, end=.001).rotate((0, 0, math.degrees(2 * PI * ((z0 - .1) % TP) / TP))); d = .058 if point else 0.; return s ^ rod(r + .01, z0, z1, "gold" if r == TR else G, d, d)
def radial(s, r=0.): """Laid along +x at the height of the screws, its z = 0 at radius r."""; return along_x(s, r, 0, ZM)


# ---------------------------------------------------------------- wheel
def web(Ri):
    """Hub and arms seen from above: straight arms that lean in a little, then swing out in an arc and meet the rim in a crisp corner."""
    rh, end, fl, rise = 1.35, Ri + .16, 1.15, .46; rho = (fl * fl + rise * rise) / (2 * rise); w = lambda r: .335 - .100 * (r - rh) / (Ri - rh)
    x = np.linspace(0, fl, 49); f = rho - np.sqrt(rho * rho - x * x); X = np.r_[0, Ri - fl + x, end]; Y = w(X) + np.r_[0, f, rise + fl / math.sqrt(rho * rho - fl * fl) * (end - Ri)]; arm = Polygon(np.r_[np.c_[X, -Y], np.c_[X, Y][::-1]])
    q = unary_union([circle(rh, n=360)] + [turn2(arm, PI / 2 + 2 * PI * k / NA) for k in range(NA)]); return q.buffer(.55, quad_segs=60).buffer(-.55, quad_segs=60).simplify(.0002)


def rounded(w, k=4):
    """A polished edge w wide, 45 degrees and slightly full, from the wall (0, w) to the face (w, 0)."""
    s = np.linspace(0, 1, k + 1); q = .03 * w * np.sin(PI * s); return [(w * a - b, w * (1 - a) - b) for a, b in zip(s, q)]


def staff_seat(d=0.): """Where the staff goes through the wheel, with the sink its rivet is spread into."""; r = .55; return [(0, ZB - 1), (r + .014 + d, ZB - 1), (r + .014 + d, ZB), (r + d, ZB + .014), (r + d, ZA - .055), (r + .055 + d, ZA), (r + .055 + d, ZA + .2), (0, ZA + .2)]


def holes(Ri, kinds):
    """All that is cut into the rim for its screws: flat seat, tapped hole, bevelled mouths. kinds: True where a screw sits down on its seat."""
    w = RS - Ri; tap = helix(TR + FIT, -(w + .003 + (RIM - RS)), .10); r = TR + FIT; out = []
    outer = lathe([(0, -.022), (r - .028, -.022), (r + .022, .028), (r + .022, .2), (0, .2)], G, n=72); inner = lathe([(0, -w - .06), (r + .022, -w - .06), (r + .022, -w - .004), (r - .028, -w + .046), (0, -w + .046)], G, n=72); face = rod(SEAT, 0, .2, G)
    for k in range(NS):
        s = [tap, outer] + ([face] if kinds[k] else []); s = [radial(q, RS) for q in s]; i = radial(inner, RS); arm = k % (NS // NA) == 0
        s.append(i - bar(0, Ri + .004, -1, 1, ZB - 1, ZA + .002, G) if arm else i); out += [turn(q, PI / 2 + 2 * PI * k / NS) for q in s]
    return out


def wheel(Ri, kinds, poise=()):
    e = rounded(BEV); P = [(Ri + a, ZB + b) for a, b in e] + [(RIM - a, ZB + b) for a, b in e[::-1]] + [(RIM - a, ZT - b) for a, b in e] + [(Ri + a, ZT - b) for a, b in e[::-1]]
    rim = lathe(P, G, n=360); arms = prism(web(Ri), ZB, ZA, .04, BEV, G, bevel=G, rounded=3)
    sink = lathe([(.76, ZA + .1), (.76, ZA), (.80, ZA - .04), (1.16, ZA - .04), (1.20, ZA), (1.20, ZA + .1)], G, n=240)
    return minus(rim + arms, sink, lathe(staff_seat(GAP), G, n=96), holes(Ri, kinds), [lathe([(0, ZB - .2), (DIMPLE, ZB - .2)] + [(DIMPLE * math.cos(t), ZB + h - DIMPLE + DIMPLE * math.sin(t)) for t in np.linspace(0, PI / 2, 19)], G, x=x, y=y, n=64) for x, y, h in poise])


# ---------------------------------------------------------------- screws, standing on their seat at z = 0, head up
def gold_screw(face, tip, a, under=0., neck=.05):
    """face: height of the outer face over the seat; tip: depth of the point; under: how far the head stands off the seat; a: how the slot happens to stand."""
    b = .035; dome = .008; k = 8; r = HR; w = SLOT_W / 2; c = .010
    top = [((r - b) * (1 - i / k), face - dome + dome * (1 - (1 - i / k) ** 2)) for i in range(k + 1)]
    h = lathe([(0, under - .03), (TR * .72, under - .03), (TR * .72, under), (r - .012, under), (r, under + .012), (r, face - dome - b)] + top, "gold", n=72)
    s = join(h, rod(TR * .72, under - neck - .08, under + .01), helix(TR, -tip, under - neck, True)); L = 2 * r
    cut_ = loft(rect(-L, -w - c, L, w + c), [(face - SLOT_D, c), (face - dome - c, c), (face, -.004), (face + .3, -.004)], ["gold"] * 3, "gold", "gold"); return s - at(cut_, a=a)


# ---------------------------------------------------------------- staff, turned from one bar
def staff():
    lo, hi = S["balance_cap_low"] + F["endshake_balance"] / 2, S["balance_cap_high"] - F["endshake_balance"] / 2; r = B["pivot_diameter"] / 2; cb = S["collet_bore"] / 2; ch = S["collet_height"]; zr = lo + .585
    bp = "steel_black_polished"; q = np.linspace(0, PI / 2, 15); tip = [(r * math.sin(t), .035 * (1 - math.cos(t))) for t in q]; rb = .17 - r; horn = [(.17 - rb * math.cos(t), rb * math.sin(t)) for t in np.linspace(0, PI / 2, 15)]
    P = [(a, lo + z) for a, z in tip] + [(a, lo + .16 + z) for a, z in horn]; M = [bp] * len(P)
    def go(*pts, m=bp):
        for p in pts: P.append(p); M.append(m)
    go((.17, zr - .07), (.24, zr - .02), (.24, ZB - .075), (.228, ZB - .068), (.228, ZB - .05 + GAP), (.70, ZB - .05 + GAP), (.72, ZB - .03), (.72, ZB - GAP), (.562, ZB - GAP), (.55, ZB + .012), (.55, ZA - .055), (.605, ZA))
    go(*[(.605 + .035 * math.sin(t), ZA + .009 - .009 * math.cos(t)) for t in np.linspace(0, PI, 9)][1:], (.55, ZA + .02), (.50, ZA + .02), (.44, ZA - .035), (.40, ZA - .035), (cb + .012, ZA + .012), (cb, ZA + .02), (cb, ZA + ch), (cb - .04, ZA + ch + .03), (.19, ZA + ch + .045), (.17, ZA + ch + .06))
    P += [(a, hi - .16 - z) for a, z in horn[::-1]] + [(a, hi - z) for a, z in tip[::-1]]; M += [bp] * (len(horn) + len(tip)); return lathe(P, n=96, mats=M)


# ---------------------------------------------------------------- double roller, jewel, shellac
T0, T1 = ZB - .25, ZB - .05; Z0, Z1 = ZB - 1.05, ZE - .13                                # table, safety roller
def dee(d=0.): r, y = J["round_radius"], J["centre_radius"]; q = circle(r, 0, -y, 120).intersection(rect(-1, -J["face_radius"], 1, 0)); return soften(q, 0, .010) if not d else grow(q, d)
def roller():
    n = 240; bp = "steel_black_polished"; t = prism(circle(RO["table_radius"], n=n), T0, T1, .025, .025, "steel_circular", side=bp, bot=bp, bevel=bp, rounded=3)
    s = join(t, rod(.46, Z0 + .03, T1 - .03, bp, n=160), prism(Polygon(RO["safety_outline"]), Z0, Z1, .010, .010, bp, bevel=bp)); j = dee(.004)
    mouth = loft(j, [(T1 - .02, 0), (T1 + .01, -.03)], ["steel_plain"]) + loft(j, [(T0 - .01, -.022), (T0 + .012, 0)], ["steel_plain"])
    return minus(s, lathe([(0, Z0 - 1), (.24 + GAP, Z0 - 1), (.24 + GAP, T1 + 1), (0, T1 + 1)], "steel_plain", n=96), prism(j, T0 - 1, T1 + 1, mat="steel_plain"), mouth, lathe([(0, Z0 - .001), (.266, Z0 - .001), (.236, Z0 + .029), (0, Z0 + .029)], bp, n=96))
def jewel_(): return prism(dee(), ZE - .13, T1 - .01, .012, .012, "ruby_pallet", bevel="ruby_pallet", rounded=2)
def shellac(rol, jew):
    def drop(r, h, y, z, up): q = (r * r + h * h) / (2 * h); a = math.asin(r / q); return lathe([(0, z - up * .012), (r, z - up * .012)] + [(q * math.sin(t), z + up * (h - q + q * math.cos(t))) for t in np.linspace(a, 0, 15)], "shellac", 0, -y, n=96)
    top = drop(.330, .032, J["centre_radius"] - .055, T1 + GAP, 1); foot = drop(.270, .090, J["face_radius"] - .272, T0 - GAP, -1)      # a flat one over the end of the jewel, a full one behind it; the flat face stays clean
    fat = prism(dee(GAP), ZE - .13 - GAP, T1 - .01 + GAP, .012, .012, "shellac", bevel="shellac", rounded=2); s = minus(join(top, foot, prism(dee(.004 - GAP), T0 - .001, T1, mat="shellac")), rol, fat); return max(s.decompose(), key=lambda q: q.volume())


# ---------------------------------------------------------------- set together, rim solved
def build():
    order = ["mean" if k % 3 == 0 else "time" for k in range(NS)]; seated = [o == "time" for o in order]; rng = np.random.default_rng(6497); half = NS // 2
    washed = (2, 7)                                                             # opposite pairs, k and k + 9, that got a washer to bring the rate right
    rol, jew, stf = roller(), jewel_(), staff(); shl = shellac(rol, jew); c = .006; ri, ro = TR + .008, HR - .012; wash = lathe([(ri + c, GAP), (ro - c, GAP), (ro, c), (ro, WASHER - c), (ro - c, WASHER - GAP), (ri + c, WASHER - GAP), (ri, WASHER - c), (ri, c)], "gold", n=72); rest = {}
    fixed = [("balance_staff", stf, "steel"), ("roller_table", rol, "steel"), ("impulse_jewel", jew, "ruby"), ("impulse_shellac", shl, "shellac"), ("collet, not ours", at(ref("collet"), -BAL[0], -BAL[1]), "collet")]
    slots = rng.permutation(np.linspace(0, PI, half, endpoint=False) + rng.uniform(-.12, .12, half))
    def screws(Ri):
        tip = RS - Ri - .015; out = []
        for k in range(half):
            if order[k] == "mean": q = gold_screw(R - RS, tip, slots[k], under=.095, neck=.03)
            else: d = WASHER if k in washed else 0.; q = gold_screw(R - .07 - RS + d, tip, slots[k], under=d)
            out.append(q)
        return out
    def weigh(Ri, poise=()):
        W = wheel(Ri, seated, poise); sc = screws(Ri); T = {}
        for n, s, m in [("balance_wheel", W, "glucydur")] + fixed: v, i, c = spin(s); T[n] = (RHO[m] * v, RHO[m] * i, RHO[m] * c)
        for n, L in (("timing_screw", [k for k in range(half) if order[k] == "time"]), ("mean_time_screw", [k for k in range(half) if order[k] == "mean"])): z = [spin(radial(sc[k], RS)) for k in L]; T[n] = (RHO["gold"] * 2 * sum(q[0] for q in z), RHO["gold"] * 2 * sum(q[1] for q in z), np.zeros(3))
        v, i, c = spin(radial(wash, RS)); T["timing_washer"] = (4 * RHO["gold"] * v, 4 * RHO["gold"] * i, np.zeros(3)); return W, sc, T
    def dimples(Ri, T):
        """Two marks under the rim, either side of the heavy point, between the screws: they take away what the roller and the jewel leave out of poise."""
        c = sum(q[2] for q in T.values()); a = math.atan2(c[1], c[0]); d = PI / NS; r = (Ri + RIM) / 2; V = math.hypot(c[0], c[1]) / (2 * math.cos(d) * r * RHO["glucydur"]); h = brentq(lambda h: PI * h * h * (DIMPLE - h / 3) - V, 0, DIMPLE); return [(r * math.cos(a + e), r * math.sin(a + e), h) for e in (-d, d)]
    want = B["inertia"]; I = lambda T: sum(q[1] for q in T.values()) / 100; r1 = RIM - .535; poise = ()
    for k in range(8):                          # Newton: a ring loses 2 pi rho h r^3 of its inertia for each mm its bore grows
        W, sc, T = weigh(r1, poise); y1 = I(T) - want
        if not poise: poise = dimples(r1, T); continue
        if abs(y1) < 1e-4: break
        r1 += y1 / (2 * PI * RHO["glucydur"] * H * r1 ** 3 / 100)
    if abs(y1) > .01 or not .28 < RIM - r1 < 1.2: raise ValueError(f"no rim gives {want} mg cm2: {RIM - r1:.3f} mm wide leaves {y1:+.3f}")
    m = sum(q[0] for q in T.values()); c = sum(q[2] for q in T.values()) / m
    for n, q in T.items(): print(f"   {n:18s} {q[0]:8.3f} mg  {q[1] / 100:8.4f} mg cm2")
    print(f"   all that turns     {m:8.3f} mg  {I(T):8.4f} mg cm2, wanted {want}; rim {r1:.4f} to {RIM:.3f} mm, {RIM - r1:.4f} wide; out of poise {100 * m * math.hypot(c[0], c[1]):.2f} ug cm, poising marks {poise[0][2]:.3f} deep")
    return dict(Ri=r1, W=W, sc=sc, order=order, washed=washed, wash=wash, rol=rol, jew=jew, stf=stf, shl=shl, inertia=I(T), mass=m)


def crew(q, home=HOME):
    c = Crew("balance"); (bx, by, _, fa), half = home[0], NS // 2; w = dict(moves="balance"); up, mid_, low = (0, 0, 17), (0, 0, 13), (0, 0, 10)
    def spots(ks): return [(bx + RS * math.cos(a), by + RS * math.sin(a), ZM, a) for k in ks for a in [fa + PI / 2 + 2 * PI * k / NS]]
    lay = lambda s: along_x(s)
    ours = "ours: older 6497 balances carried screws, today's 6497-1 has a smooth rim; outside diameter 14.0, height and inertia as published"
    c.add("balance_wheel", q["W"], "swings, and its inertia with the hairspring keeps the time", "glucydur (beryllium bronze)", "turned, arms filed out, 18 holes tapped S 0.35, edges and hub sink polished, poised by two marks milled under the rim", "bore on the staff, foot on the staff shoulder", "staff rivet spread into the sink of the bore", places=home, basis=ours + f"; rim {RIM - q['Ri']:.3f} wide, solved for {q['inertia']:.2f} mg cm2", blow=up, **w)
    n = dict(time=0, mean=0)
    for k in range(half):
        o = q["order"][k]; n[o] += 1
        if o == "time": c.add(f"timing_screw_{n[o]}", lay(q["sc"][k]), "weight on the rim: a pair is made lighter, heavier or washered to set rate and poise", "gold 18 ct", "turned, thread rolled S 0.35, slotted, face polished", "faced seat on the rim" if k not in q["washed"] else "washer on the faced seat", "own thread in the rim", places=spots((k, k + half)), basis=ours, blow=up, **w)
        else: c.add(f"mean_time_screw_{n[o]}", lay(q["sc"][k]), "screwed in or out with its opposite to change the rate without touching the poise", "gold 18 ct", "turned, thread rolled tight S 0.35, slotted, face polished", "tapped hole, head stands off the rim", "tight thread in the rim", places=spots((k, k + half)), basis=ours + "; three pairs for three arms", blow=up, **w)
    c.add("timing_washer", lay(q["wash"]), "adds a little weight under two opposite pairs to slow the balance to rate", "gold 18 ct", "punched, faced", "neck of the timing screw", "under the screw head", places=spots([k + i for k in q["washed"] for i in (0, half)]), basis="ours, as an adjuster does it", blow=up, **w)
    c.add("balance_staff", q["stf"], "axis of the balance, turns on two pivots of 0.11", "steel 20AP, 700 HV", "turned from one bar, hardened, pivots rolled and black polished", "pivots in the hole jewels, ends on the cap jewels", "between two sprung jewel sets", places=home, basis="measured, every seat as cad/parts.py; undercuts and pivot flare ours", blow=mid_, **w)
    c.add("roller_table", q["rol"], "carries the impulse jewel; the small safety roller keeps the lever from tripping", "steel", "turned in one piece, hardened, crescent milled, faces and edges black polished", "staff seat, against the shoulder", "pressed on the staff", places=home, basis="computed outline of the escapement, heights as cad/parts.py", blow=low, **w)
    c.add("impulse_jewel", q["jew"], "unlocks the lever and takes its push, twice in each swing", "ruby", "drawn rod, flat lapped, edges broken", "D hole in the table", "shellac", places=home, basis="computed outline of the escapement", blow=low, **w)
    c.add("impulse_shellac", q["shl"], "glues the jewel", "shellac", "melted in on the warm roller", "round the jewel, behind it and over its end", "sticks", places=home, basis="ours: usual practice, size assumed", blow=low, **w)
    return c


if __name__ == "__main__": crew(build()).save(allow=())
