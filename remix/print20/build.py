#!/usr/bin/env python3
"""Every printed part of the twenty times escapement: STL and 3MF lying as they are printed, STEP of each and of the whole.

    . ~/shop/env.sh
    python remix/print20/build.py                 all parts, assembly STEP, weights, clash check
    python remix/print20/build.py --only lever    one part
    python remix/print20/build.py --quick         weights and clash check only

Outlines that carry the timing come from shape.py (movement.yaml through watch/escapement_geometry.py, times 20). Everything else, the frame,
hubs, drum and clamps, is drawn here from the table Z and the numbers in print20.yaml.
Frame: pallet arbor at x = y = 0, escape wheel below at y = -72.4, balance above at y = +99, z out of the wall toward you.
"""
import argparse, json, math, sys
from pathlib import Path
import numpy as np
import build123d as b
from build123d import Align, Axis, BuildPart, Compound, Edge, Face, Location, Plane, Solid, Vector, Wire

from shapely import affinity
from shapely.geometry import Point, Polygon

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import shape   # noqa: E402

OUT = HERE / "out"
D2R = math.pi / 180
BED = 256.0

# heights of everything, mm from the wall side of the frame plate
Z = dict(plate=(0, 8), wheel=(14, 20), lever=(13, 21), stone=(12, 22), finger=(9, 12.6), table=(23, 27), hub=(27, 37), rim=(37, 49), splice=(49, 53),
         washer=(49, 51), spring=(51, 63), pallet_bridge=(26, 33), click=(20, 24), cup=(20.5, 27.5), drum=(27.5, 47.5), escape_bridge=(50, 58), cock=(66, 74))
BRG_R, BRG_H = 5.0, 4.0                     # 623ZZ ball bearing 3 x 10 x 4
PILLAR = [(-80.0, -72.4), (80.0, -72.4)]    # y is replaced by the escape arbor's own
LEG = [(-68.0, 8.0), (68.0, 8.0)]


# ------------------------------------------------------------------ small shapes
def wire(pts, z):
    E = []
    n = len(pts)
    for i in range(n):
        p, q = pts[i], pts[(i + 1) % n]
        if math.dist(p, q) > 1e-5:
            E.append(Edge.make_line((p[0], p[1], z), (q[0], q[1], z)))
    return Wire(E)


def plate(pts, z0, z1, holes=()):
    return Solid.extrude(Face(wire(pts, z0), [wire(h, z0) for h in holes]), Vector(0, 0, z1 - z0))


def cyl(r, z0, z1, at=(0, 0)):
    return Solid.make_cylinder(r, z1 - z0, Plane((at[0], at[1], z0)))


def cone(r0, r1, z0, z1, at=(0, 0)):
    return Solid.make_cone(r0, r1, z1 - z0, Plane((at[0], at[1], z0)))


def hexa(af, z0, z1, at, turn=0.0):
    r = af / math.sqrt(3)
    return plate([(at[0] + r * math.cos(turn + k * math.pi / 3), at[1] + r * math.sin(turn + k * math.pi / 3)) for k in range(6)], z0, z1)


def bar(p, q, w, z0, z1):
    """A straight bar with round ends from p to q."""
    a = math.atan2(q[1] - p[1], q[0] - p[0])
    n = (-math.sin(a) * w / 2, math.cos(a) * w / 2)
    s = plate([(p[0] + n[0], p[1] + n[1]), (p[0] - n[0], p[1] - n[1]), (q[0] - n[0], q[1] - n[1]), (q[0] + n[0], q[1] + n[1])], z0, z1)
    return s + cyl(w / 2, z0, z1, p) + cyl(w / 2, z0, z1, q)


def sector(r0, r1, a0, a1, z0, z1, at):
    """Ring sector, angles in degrees."""
    P = lambda r, a: (at[0] + r * math.cos(a * D2R), at[1] + r * math.sin(a * D2R), z0)
    m = (a0 + a1) / 2
    E = [Edge.make_three_point_arc(P(r1, a0), P(r1, m), P(r1, a1)), Edge.make_line(P(r1, a1), P(r0, a1)),
         Edge.make_three_point_arc(P(r0, a1), P(r0, m), P(r0, a0)), Edge.make_line(P(r0, a0), P(r1, a0))]
    return Solid.extrude(Face(Wire(E)), Vector(0, 0, z1 - z0))


def polar(c, r, a):
    return (c[0] + r * math.cos(a * D2R), c[1] + r * math.sin(a * D2R))


def cut(s, *tools):
    for t in tools:
        s = s - t
    return s


def one(s):
    """Exactly one lump, or say so."""
    L = s.solids() if hasattr(s, "solids") else [s]
    if len(L) != 1:
        big = sorted(L, key=lambda q: -q.volume)
        raise RuntimeError(f"part falls into {len(L)} pieces of {[round(q.volume, 1) for q in big[:5]]} mm3")
    return L[0]


def bearing_pocket(at, z_open, up):
    """Seat for a 623 bearing, open at height z_open. up: the pocket is entered from +z. The rod runs through behind it."""
    play = N["fits"]["bearing_seat"] / 2
    z0, z1 = (z_open - BRG_H, z_open + 1) if up else (z_open - 1, z_open + BRG_H)
    return [cyl(BRG_R + play, z0, z1, at), cyl(3.4, z_open - 30, z_open + 30, at)]


# ------------------------------------------------------------------ the parts, each standing where it works
def parts():
    P = {}
    E, B = tuple(X["C_ep"]), tuple(X["C_pb"])
    pil = [(p[0], E[1]) for p in PILLAR]
    f = N["fits"]
    rod, tap, m3 = f["rod_hole"] / 2, 1.3, 1.65

    def add(name, solid, turn, why, material="PLA", n=1):
        P[name] = dict(solid=one(solid), turn=turn, orient=why, material=material, n=n)

    # --- frame plate with the back bearings and the two banking posts
    z0, z1 = Z["plate"]
    s = bar((0, E[1]), B, 40, z0, z1) + bar(pil[0], pil[1], 28, z0, z1) + bar(LEG[0], LEG[1], 20, z0, z1)
    s = s + bar(pil[0], LEG[0], 14, z0, z1) + bar(pil[1], LEG[1], 14, z0, z1) + bar(LEG[0], (0, 70), 14, z0, z1) + bar(LEG[1], (0, 70), 14, z0, z1) + cyl(23, z0, z1, B)
    for side in ("left", "right"):
        k = X["bankings"][side]
        c = [k["contact"][i] - 6.0 * k["normal"][i] for i in (0, 1)]           # a round post whose skin stands where the wall stands
        s = s + cyl(6.0, z1 - 0.5, Z["lever"][1] + 1, c)
    for at in (E, (0, 0), B):
        s = cut(s, *bearing_pocket(at, z1, True))
    for at in pil:
        s = cut(s, cyl(2.75, -1, 9, at), hexa(8.3, -1, 4.0, at))
    for at in LEG:
        s = cut(s, cyl(m3, -1, 9, at), cone(3.2, m3, 0, 1.8, at))
    for x in (-55, 55):                                                        # keyholes for two wall screws
        s = cut(s, cyl(4.6, -1, 9, (x, E[1] - 4)), bar((x, E[1] - 4), (x, E[1] + 7), 4.6, -1, 9))
    add("frame_plate", s, None, "back on the bed")

    # --- escape wheel
    W = X["escape_wheel"]
    s = plate(W["outline"], *Z["wheel"], [w for w in W["windows"]]).moved(Location((E[0], E[1], 0)))
    s = s - cyl(rod, 0, 40, E)
    for k in range(3):
        at = polar(E, 6.6, 90 + 120 * k)
        s = cut(s, cyl(m3, 0, 40, at), hexa(5.7, Z["wheel"][0] - 1, Z["wheel"][0] + 2.6, at, (90 + 120 * k) * D2R))
    add("escape_wheel", s, None, "back on the bed, tooth corners sharp, no elephant's foot")

    # --- ratchet between wheel and drum, so that the weight can be wound up without turning the wheel back
    z0, z1 = Z["click"]
    s = cyl(10.5, z0, z1, E)
    for k in range(2):
        a = 200 + 180 * k
        root, tip = polar(E, 9.0, a), polar(E, 15.3, a + 62)              # tip points against the turn, so the cup pushes it lengthways
        s = s + bar(root, tip, 1.26, z0 + 0.4, z1) + cyl(1.0, z0 + 0.4, z1, tip)
    s = s - cyl(rod, 0, 40, E)
    for k in range(3):
        at = polar(E, 6.6, 90 + 120 * k)
        s = cut(s, cyl(m3, 0, 40, at), cone(m3, 3.2, z1 - 1.7, z1 + 0.05, at))
    add("click", s, None, "back on the bed", material="PETG")
    z0, z1 = Z["cup"]
    n, r0, r1 = 16, 14.6, 17.6
    teeth = []
    for k in range(n):                                                         # saw teeth inside the ring: steep one way, a ramp the other
        a0 = 200 + 62 + 4.2 - 360 * k / n                                      # steep face just behind the pawl tips
        teeth += [polar((0, 0), r1, a0), polar((0, 0), r1 - 0.2, a0 - 360 / n * 0.35), polar((0, 0), r0 + 1.4, a0 - 360 / n * 0.68), polar((0, 0), r0, a0 - 360 / n * 0.985)]
    s = cyl(21, z0, z1, E) - plate(teeth, z0 - 1, z1 - 3.0).moved(Location((E[0], E[1], 0)))
    s = s - cyl(rod + 0.1, 0, 90, E)
    for k in range(3):
        at = polar(E, 6.0, 30 + 120 * k)
        s = cut(s, cyl(m3, 0, 60, at), cone(3.2, m3, z1 - 3.05, z1 - 1.3, at))
    add("ratchet_cup", s, (180, 0, 0), "web on the bed, teeth up")
    z0, z1 = Z["drum"]
    rd = N["drive"]["drum_radius"] - N["drive"]["cord"] / 2
    s = cyl(rd, z0, z1 - 1, E) + cyl(18, z1 - 2, z1, E)
    s = s - cyl(rod + 0.1, 0, 90, E)
    for k in range(3):
        s = s - cyl(tap, z0 - 1, z0 + 12, polar(E, 6.0, 30 + 120 * k))
    s = s - Solid.make_cylinder(0.9, 30, Plane(origin=(E[0], E[1] + 4.4, z1 - 4.5), z_dir=(1, 0, 0))).moved(Location((-15, 0, 0)))    # the cord goes through and is knotted
    add("drum", s, (180, 0, 0), "flange on the bed")

    # --- lever, stones, guard finger
    F = X["fork"]
    # The watch's lever lies above its wheel; ours lies in the wheel's plane. Whatever the tooth tips could reach, at any lean of the lever, is cut away.
    body, tips = Polygon(F["outline"]), Point(*E).buffer(X["escape_wheel"]["heel_radius"] + N["lever"]["tip_air"], 256)
    for a in np.linspace(-X["angles_deg"]["bank"], X["angles_deg"]["bank"], 31):
        body = body.difference(affinity.rotate(tips, a, origin=(0, 0)))
    s = plate(list(body.exterior.coords)[:-1], *Z["lever"])
    g = f["stone_slot"] / 2
    for q in X["stones"].values():
        o, u, v = q["outline"], q["slot_axis"]["direction"], q["push_direction"]
        grow = [(o[0][0] - 9 * u[0] - g * v[0], o[0][1] - 9 * u[1] - g * v[1]), (o[1][0] + g * u[0] - g * v[0], o[1][1] + g * u[1] - g * v[1]),
                (o[2][0] + g * u[0] + g * v[0], o[2][1] + g * u[1] + g * v[1]), (o[3][0] - 9 * u[0] + g * v[0], o[3][1] - 9 * u[1] + g * v[1])]
        s = s - plate(grow, Z["lever"][0] - 1, Z["lever"][1] + 1)
    s = s - cyl(rod, 0, 40)
    for y in (24.0, 56.0):
        s = s - cyl(tap, Z["lever"][0] - 1, Z["lever"][0] + 7, (0, y))
    add("lever", s, (180, 0, 0), "front face on the bed, notch and slots sharp")
    for k, q in X["stones"].items():
        add(f"stone_{k}", plate(q["outline"], *Z["stone"]), None, "flat, so the tooth slides along the print lines and never across them", material="PETG")
    ny, nr = F["guard_pin"]["nose_centre"][1], F["guard_pin"]["nose_radius"]
    z0, z1 = Z["finger"]
    s = bar((0, 20), (0, 62), 9, z0, z1) + plate([(-4.5, 62), (4.5, 62), (nr, ny), (-nr, ny)], z0, z1) + cyl(nr, z0, z1, (0, ny))
    for y in (24.0, 56.0):                                                     # slots: the finger can be moved 1.5 mm either way
        s = s - bar((0, y - 1.5), (0, y + 1.5), 3.3, z0 - 1, z1 + 1) - bar((0, y - 1.5), (0, y + 1.5), 6.3, z0 - 1, z0 + 2.1)
    add("guard_finger", s, (180, 0, 0), "flat, sunk slots up")

    # --- roller: table, half round impulse pin, safety roller, all in one print
    R, J = X["roller"], X["impulse_jewel"]
    z0, z1 = Z["table"]
    s = cyl(R["table_radius"], z0, z1, B)
    pin = cyl(J["round_radius"], Z["lever"][0] + 0.6, z0 + 0.5, (B[0], B[1] - J["centre_radius"]))
    keep = J["centre_radius"] + J["flat_offset"]                               # the flat looks away from the staff
    s = s + (pin & plate([(-9, B[1] - keep), (9, B[1] - keep), (9, B[1] - 5), (-9, B[1] - 5)], 0, 60))
    zs0, zs1 = Z["finger"][0], Z["finger"][1] + 0.4
    s = s + cyl(8.6, zs1, z0 + 0.5, B)
    screws = [(B[0] + sx * 5.2, B[1] + 1.0) for sx in (-1, 1)]                 # off centre, so the disc goes on one way only
    for at in screws:
        s = s - cyl(tap, zs1 - 1, zs1 + 9, at)
    s = s - cyl(rod, 0, 60, B)
    for k in range(3):
        at = polar(B, 13.0, 30 + 120 * k)
        s = cut(s, cyl(m3, z0 - 1, z1 + 1, at), cone(3.2, m3, z0 - 0.05, z0 + 1.7, at))
    s = s - bar((B[0], B[1] + 25), (B[0], B[1] + 33), 1.2, z1 - 0.6, z1 + 1)   # a mark on the table opposite the pin
    add("roller", s, (180, 0, 0), "table on the bed, pin and hub standing up")
    safe = cyl(R["safety_radius"], zs0, zs1, B) - cyl(R["crescent"]["radius"], zs0 - 1, zs1 + 1, (B[0], B[1] + R["crescent"]["centre"][1]))
    s = max(safe.solids(), key=lambda q: q.volume) - cyl(rod, 0, 60, B)
    for at in screws:
        s = cut(s, cyl(m3, zs0 - 1, zs1 + 1, at), cone(3.2, m3, zs0 - 0.05, zs0 + 1.6, at))
    add("safety_roller", s, (180, 0, 0), "flat, screw heads up")

    # --- balance: hub, three thirds, three splices
    z0, z1 = Z["hub"]
    s = cyl(32, z1 - 4, z1, B) + cyl(17.5, z0, z1, B)
    s = s - cyl(rod, 0, 90, B)
    H = N["balance"]
    for k in range(3):
        s = cut(s, cyl(tap, z0 - 1, z0 + 8, polar(B, 13.0, 30 + 120 * k)))
        a = 30 + 120 * k
        at, at2 = polar(B, 26.5, a), polar(B, H["beat_screw_radius"], a + 60)
        s = cut(s, cyl(m3, z0 - 1, z1 + 1, at), cyl(tap, z0 - 1, z1 + 1, at2))     # M3x20 and nut for the thirds, M3x25 cutting its own thread for the beat disc
    s = s - Solid.make_cylinder(tap, 30, Plane(origin=(B[0], B[1], z0 + 3), z_dir=(1, 0, 0)))
    add("balance_hub", s, (180, 0, 0), "wide face on the bed")
    z0, z1 = Z["rim"]
    ro, ri, rb = H["outer_diameter"] / 2, H["rim_inner_radius"], H["bolt_radius"]
    half = 60 - H["joint_gap_deg"] / 2
    s = sector(ri, ro, 30 - half, 30 + half, z0, z1, B)
    arm = plate([(20, -H["arm_width"] / 2), (ri + 3, -H["arm_width"] / 2), (ri + 3, H["arm_width"] / 2), (20, H["arm_width"] / 2)], z0, z1)
    pad = sector(5.0, 31.5, -59.2, 59.2, z0, z1, (0, 0))
    s = s + (arm + pad).moved(Location((B[0], B[1], 0), (0, 0, 30)))
    bolts = [30 + sg * (60 - a) for sg in (-1, 1) for a in H["bolt_angles_deg"]]
    spare = [30 + a for a in H["spare_angles_deg"]]
    for a in bolts + spare:
        at = polar(B, rb, a)
        s = cut(s, cyl(3.2, z0 - 1, z1 + 1, at), hexa(10.3, z0 - 1, z0 + 7.0, at, (a + 30) * D2R))
    at, at2, at3 = polar(B, 26.5, 30), polar(B, H["beat_screw_radius"], 30 + 57), polar(B, H["beat_screw_radius"], 30 - 57)
    s = cut(s, cyl(m3, z0 - 1, z1 + 1, at), cone(m3, 3.3, z1 - 1.8, z1 + 0.05, at))
    # the three screws of the beat disc go through the seams between the thirds
    for q in (90, -30):
        s = s - cyl(m3 + 0.15, z0 - 1, z1 + 1, polar(B, H["beat_screw_radius"], q))
    add("balance_third", s, (180, 0, 0), "front face on the bed, nut pockets up", n=3)
    z0, z1 = Z["splice"]
    s = sector(ri, ro, 90 - H["splice_half_deg"], 90 + H["splice_half_deg"], z0, z1, B)
    for a in H["bolt_angles_deg"]:
        for sg in (-1, 1):
            s = s - cyl(3.2, z0 - 1, z1 + 1, polar(B, rb, 90 + sg * a))
    add("balance_splice", s, None, "flat", n=3)

    # --- hairspring with its beat disc and stud in one print
    S = N["hairspring"]
    z0, z1 = Z["washer"]
    s = cyl(23.0, z0, z1, B) - cyl(6, z0 - 1, z1 + 1, B)
    for k in range(3):
        s = s - cyl(m3 + 0.15, z0 - 1, z1 + 1, polar(B, H["beat_screw_radius"], 90 + 120 * k))
    add("spring_washer", s, None, "flat")
    z0, z1 = Z["spring"]
    n = int(S["turns"] * 48)
    rs = lambda q: S["collet_radius"] + (S["outer_radius"] - S["collet_radius"]) * q
    th1 = S["stud_angle"] * D2R
    th = lambda q: th1 - S["hand"] * S["turns"] * 2 * math.pi * (1 - q)
    left, right = [], []
    for i in range(n + 1):
        q = i / n
        r, a = rs(q), th(q)
        slope = (S["outer_radius"] - S["collet_radius"]) / (S["hand"] * S["turns"] * 2 * math.pi)
        tx, ty = slope * math.cos(a) - r * math.sin(a), slope * math.sin(a) + r * math.cos(a)
        L = math.hypot(tx, ty)
        nx, ny_ = -ty / L * S["thickness"] / 2, tx / L * S["thickness"] / 2
        x, y = B[0] + r * math.cos(a), B[1] + r * math.sin(a)
        left.append((x + nx, y + ny_)); right.append((x - nx, y - ny_))
    s = plate(left + right[::-1], z0, z1)
    s = s + (cyl(S["collet_radius"] + 0.8, z0, z1, B) - cyl(S["collet_radius"] - 2.2, z0 - 1, z1 + 1, B)) + (cyl(S["collet_radius"] - 1, z0, z0 + 4, B) - cyl(6, z0 - 1, z1 + 1, B))
    stud = polar(B, S["outer_radius"], S["stud_angle"])
    turn = Location((stud[0], stud[1], 0), (0, 0, S["stud_angle"]))
    block = Solid.make_box(14, 16, Z["cock"][0] - 0.2 - z0, Plane((-7, -8 , z0))).moved(turn)
    s = s + block
    s = cut(s, cyl(2.2, z0 - 1, 90, stud), hexa(7.2, z0 - 1, z0 + 8.0, stud, S["stud_angle"] * D2R))
    for k in range(3):                                                         # slots of 2 x 18 deg to put it in beat
        a0 = 90 + 120 * k
        for a in range(-18, 19, 3):
            s = s - cyl(m3 + 0.1, z0 - 1, z0 + 5, polar(B, H["beat_screw_radius"], a0 + a))
    s = s - Solid.make_box(3, 2.0, 30, Plane((B[0] + S["collet_radius"] - 1.8, B[1] - 1.0, z0 + 10.5)))
    add("hairspring", s, None, "flat, seam at the stud, no brim between the coils", material=S["material"])

    # --- bridges, pillars, cock
    z0, z1 = Z["pallet_bridge"]
    s = bar(LEG[0], LEG[1], 16, z0, z1) + cyl(12, z0, z1, (0, 0)) + bar((0, 0), (0, 8), 20, z0, z1)
    for at in LEG:
        s = s + cyl(6.8, Z["plate"][1], z0 + 1, at)
        s = s - cyl(tap, Z["plate"][1] - 1, Z["plate"][1] + 14, at)
    s = cut(s, *bearing_pocket((0, 0), z0, False))
    add("pallet_bridge", s, (180, 0, 0), "front on the bed, legs up")
    z0, z1 = Z["escape_bridge"]
    s = bar(pil[0], pil[1], 20, z0, z1)
    s = cut(s, *bearing_pocket(E, z0, False))
    for at in pil:
        s = s - cyl(2.75, z0 - 1, z1 + 1, at)
    add("escape_bridge", s, (180, 0, 0), "front on the bed")
    for name, a0, a1 in (("pillar_long", Z["plate"][1], Z["escape_bridge"][0]), ("pillar_short", Z["escape_bridge"][1], Z["cock"][0])):
        add(name, cyl(9, a0, a1, pil[0]) - cyl(2.75, a0 - 1, a1 + 1, pil[0]), None, "standing", n=2)
    z0, z1 = Z["cock"]
    s = bar(pil[0], B, 20, z0, z1) + bar(pil[1], B, 20, z0, z1) + cyl(16, z0, z1, B) + bar((-31, 32.7 + E[1] + 72.4), (31, 32.7 + E[1] + 72.4), 12, z0, z1)
    s = cut(s, *bearing_pocket(B, z0, False))
    for at in pil:
        s = s - cyl(2.75, z0 - 1, z1 + 1, at)
    rad = S["stud_angle"]
    s = s - bar(polar(B, S["outer_radius"] - 3, rad), polar(B, S["outer_radius"] + 3, rad), 4.4, z0 - 1, z1 + 1)
    add("balance_cock", s, (180, 0, 0), "front on the bed")

    # --- spacers on the three rods. es is the shake along the rod
    es = f["endshake"] / 2
    def tube(name, at, a, c):
        add(name, cyl(2.45, a, c, at) - cyl(rod + 0.1, a - 1, c + 1, at), None, "standing, brim")
    tube("spacer_escape_back", E, Z["plate"][1] + es, Z["wheel"][0])
    tube("spacer_escape_front", E, Z["drum"][1], Z["escape_bridge"][0] - es)
    tube("spacer_lever_back", (0, 0), Z["plate"][1] + es, Z["lever"][0])
    tube("spacer_lever_front", (0, 0), Z["lever"][1], Z["pallet_bridge"][0] - es)
    tube("spacer_staff_front", B, Z["rim"][1], Z["cock"][0] - es)
    tube("spacer_staff_back", B, Z["plate"][1] + es, Z["finger"][0])

    # --- two coupons to print first
    s = Solid.make_box(70, 16, 8, Plane((0, 0, 0)))
    for i, d in enumerate((9.9, 10.0, 10.1, 10.2)):
        s = s - cyl(d / 2, 4, 9, (9 + 17.3 * i, 8)) - cyl(3.4, -1, 9, (9 + 17.3 * i, 8))
    add("coupon_bearing", s, None, "flat")
    s = Solid.make_box(160, S["thickness"], S["height"], Plane((0, 0, 0))) + Solid.make_box(20, 14, S["height"], Plane((-20, -7 + S["thickness"] / 2, 0)))
    s = s - Solid.make_box(1.2, 1.0, 99, Plane((150, S["thickness"] - 0.6, -1)))
    add("coupon_spring", s, None, "flat, same material, wall and settings as the hairspring", material=S["material"])
    return P


COPIES = {  # where the repeated parts stand
    "balance_third": lambda s, B, E: [s.rotate(Axis((B[0], B[1], 0), (0, 0, 1)), 120 * k) for k in range(3)],
    "balance_splice": lambda s, B, E: [s.rotate(Axis((B[0], B[1], 0), (0, 0, 1)), 120 * k) for k in range(3)],
    "pillar_long": lambda s, B, E: [s, s.moved(Location((160, 0, 0)))],
    "pillar_short": lambda s, B, E: [s, s.moved(Location((160, 0, 0)))],
}
RIDES = dict(escape_wheel="wheel", click="wheel", ratchet_cup="wheel", drum="wheel", spacer_escape_back="wheel", spacer_escape_front="wheel",
             lever="lever", stone_entry="lever", stone_exit="lever", guard_finger="lever", spacer_lever_back="lever", spacer_lever_front="lever",
             roller="balance", safety_roller="balance", balance_hub="balance", balance_third="balance", balance_splice="balance", spring_washer="balance", spacer_staff_front="balance", spacer_staff_back="balance")


def hardware(E, B):
    """What is bought, drawn plainly so that clashes and the picture are honest."""
    H, zc = N["balance"], Z
    L = []
    for at, z0, z1 in ((E, 2, 56), ((0, 0), 2, 32), (B, 2, 72)):
        L.append(("rod", "steel", cyl(1.5, z0, z1, at), {E: "wheel", (0, 0): "lever", B: "balance"}[at]))
    for at, zz in ((E, 4), (E, Z["escape_bridge"][0]), ((0, 0), 4), ((0, 0), Z["pallet_bridge"][0]), (B, 4), (B, Z["cock"][0])):
        L.append(("bearing_623", "steel", cyl(5, zz, zz + 4, at) - cyl(1.5, zz - 1, zz + 5, at), "frame"))
    for k in range(3):
        J = [(90 + sg * a, Z["splice"][1]) for a in H["bolt_angles_deg"] for sg in (-1, 1)] + [(30 + a, Z["rim"][1]) for a in H["timing_angles_deg"]]
        for a, zh in J:
            at, t = polar(B, H["bolt_radius"], 120 * k + a), (120 * k + a + 30) * D2R
            L.append(("bolt_m6x16", "steel", hexa(10, zh, zh + 4.0, at, t) + cyl(2.75, zh - 16, zh + 0.1, at), "balance"))
            L.append(("nut_m6", "steel", hexa(10, Z["rim"][0] + 1.95, Z["rim"][0] + 6.95, at, t) - cyl(2.75, 0, 99, at), "balance"))
    for x in (-80, 80):
        at = (x, E[1])
        L.append(("bolt_m5x80", "steel", hexa(8, 0.5, 4.0, at) + cyl(2.5, 0.6, 84, at) + hexa(8, Z["cock"][1], Z["cock"][1] + 4.7, at), "frame"))
    return L


def pose(s, who, at, a):
    c = {"wheel": at[0], "lever": (0, 0), "balance": at[1]}.get(who)
    return s if c is None or not a else s.rotate(Axis((c[0], c[1], 0), (0, 0, 1)), a)


def assembly(P, psi=0.0, phi=0.0, theta=0.0):
    E, B = tuple(X["C_ep"]), tuple(X["C_pb"])
    A = []
    for n, p in P.items():
        if n.startswith("coupon"):
            continue
        for s in COPIES.get(n, lambda s, *_: [s])(p["solid"], B, E):
            who = RIDES.get(n, "frame")
            A.append((n, p["material"], pose(s, who, (E, B), dict(wheel=psi, lever=phi, balance=theta).get(who, 0)), who))
    for n, m, s, who in hardware(E, B):
        A.append((n, m, pose(s, who, (E, B), dict(wheel=psi, lever=phi, balance=theta).get(who, 0)), who))
    return A


def lying(p):
    s = p["solid"]
    if p["turn"]:
        s = s.rotate(Axis((0, 0, 0), (1, 0, 0)), p["turn"][0])
    bb = s.bounding_box()
    s = s.moved(Location((-bb.min.X, -bb.min.Y, -bb.min.Z)))
    best = (max(bb.size.X, bb.size.Y), 0)
    if best[0] > BED - 6:                                                      # turn it on the bed until it fits
        for a in range(5, 180, 5):
            q = s.rotate(Axis((0, 0, 0), (0, 0, 1)), a).bounding_box()
            best = min(best, (max(q.size.X, q.size.Y), a))
        s = s.rotate(Axis((0, 0, 0), (0, 0, 1)), best[1])
        bb = s.bounding_box()
        s = s.moved(Location((-bb.min.X, -bb.min.Y, -bb.min.Z)))
    return s


def weigh(P):
    """Mass and polar inertia of what turns with the balance and with the escape wheel. Plastic at its fill, steel solid."""
    E, B = tuple(X["C_ep"]), tuple(X["C_pb"])
    out = {}
    for n, m, s, who in assembly(P):
        c = {"wheel": E, "lever": (0, 0), "balance": B}.get(who)
        if c is None and n != "hairspring":
            continue
        who = who if n != "hairspring" else "hairspring"
        c = c or B
        rho = 7.85e-6 if m == "steel" else N["plastic"]["density_" + m.lower()] * 1e-6 * (N["plastic"]["fill"] if n not in ("stone_entry", "stone_exit", "hairspring") else 1.0)
        M = s.volume * rho
        com = s.center()
        T = s.matrix_of_inertia                                                 # about its own centre of mass, mm5
        J = T[2][2] * rho + M * ((com.X - c[0]) ** 2 + (com.Y - c[1]) ** 2)
        o = out.setdefault(who, dict(mass=0.0, J=0.0, mx=0.0, my=0.0, parts={}))
        o["mass"] += M; o["J"] += J; o["mx"] += M * (com.X - c[0]); o["my"] += M * (com.Y - c[1])
        q = o["parts"].setdefault(n, [0.0, 0.0]); q[0] += M; q[1] += J * 1e-6
    return {k: dict(mass_kg=v["mass"], inertia_kg_m2=v["J"] * 1e-6, com_mm=[v["mx"] / v["mass"], v["my"] / v["mass"]], parts={a: [round(b_, 6) for b_ in q] for a, q in v["parts"].items()}) for k, v in out.items()}


def clashes(P, psi, phi, theta, all_pairs=False):
    """Parts that share space. The hairspring is left at rest: it moves with the balance and is checked by its own solver."""
    A = assembly(P, psi, phi, theta)
    bad = []
    boxes = [s.bounding_box() for _, _, s, _ in A]
    for i in range(len(A)):
        for j in range(i + 1, len(A)):
            if A[i][3] == A[j][3] and not all_pairs:
                continue
            p, q = boxes[i], boxes[j]
            if p.max.X < q.min.X or q.max.X < p.min.X or p.max.Y < q.min.Y or q.max.Y < p.min.Y or p.max.Z < q.min.Z + 1e-6 or q.max.Z < p.min.Z + 1e-6:
                continue
            c = A[i][2] & A[j][2]
            v = sum(k.volume for k in c.solids()) if c is not None and hasattr(c, "solids") else 0
            if v > 0.05:
                bad.append((A[i][0], A[j][0], round(v, 2)))
    return bad


def load():
    global N, X
    D = shape.build()
    N, X = D["numbers"], D["geometry"]["escapement"]
    return D


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--only", default="")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    load()
    P = parts()
    print(f"{len(P)} parts drawn")
    if a.only:
        P = {k: v for k, v in P.items() if k in a.only.split(",")}
    OUT.mkdir(exist_ok=True)
    rows = []
    for n, p in P.items():
        s = lying(p)
        bb = s.bounding_box()
        if max(bb.size.X, bb.size.Y) > BED - 4:
            sys.exit(f"{n} is {bb.size.X:.0f} x {bb.size.Y:.0f} mm: too big for a {BED:.0f} mm bed")
        rho = N["plastic"]["density_" + p["material"].lower()]
        fill = 1.0 if n in ("stone_entry", "stone_exit", "hairspring", "coupon_spring") else N["plastic"]["fill"]
        rows.append(dict(part=n, pieces=p["n"], material=p["material"], size_mm=[round(v, 1) for v in (bb.size.X, bb.size.Y, bb.size.Z)], grams_each=round(s.volume * rho * 1e-3 * fill, 1), lies=p["orient"]))
        if not a.quick:
            for d in ("stl", "3mf", "step"):
                (HERE / d).mkdir(exist_ok=True)
            b.export_stl(s, str(HERE / "stl" / f"{n}.stl"), tolerance=0.02, angular_tolerance=0.2)
            m = b.Mesher(); m.add_shape(s, linear_deflection=0.02, angular_deflection=0.2); m.write(str(HERE / "3mf" / f"{n}.3mf"))
            b.export_step(s, str(HERE / "step" / f"{n}.step"))
        print(f"  {n:20s} x{p['n']}  {bb.size.X:6.1f} x {bb.size.Y:6.1f} x {bb.size.Z:5.1f} mm  {rows[-1]['grams_each']:6.1f} g  {p['material']:4s} {p['orient']}")
    if a.only:
        return
    w = weigh(P)
    for k, v in w.items():
        print(f"{k:10s} {v['mass_kg']*1e3:6.1f} g  {v['inertia_kg_m2']:.3e} kg m2  centre of mass {v['com_mm'][0]:+.2f} {v['com_mm'][1]:+.2f} mm")
    bank = X["angles_deg"]["bank"]
    turn = X["stones"]["entry"]["psi_rest_bank"] / D2R, X["stones"]["exit"]["psi_rest_bank"] / D2R
    clash = {}
    for name, ps, ph, th in (("resting on the entry stone", turn[0], bank, 130.0), ("resting on the exit stone", turn[1], -bank, -130.0), ("first touch, entry", turn[0], bank, X["angles_deg"]["theta_first_touch"])):
        clash[name] = clashes(P, ps, ph, th, all_pairs=not clash)
        print("clash check,", name + ":", clash[name] or "none")
    (OUT / "parts.json").write_text(json.dumps(dict(about="Written by remix/print20/build.py", parts=rows, moving=w, clash=clash), indent=1) + "\n")
    if not a.quick:
        kids = []
        for n, m, s, who in assembly(P, turn[0], bank, 60.0):
            s.label = n; kids.append(s)
        b.export_step(Compound(label="print20", children=kids), str(HERE / "step" / "assembly.step"))
    total = sum(f.stat().st_size for d in ("stl", "3mf", "step") for f in (HERE / d).glob("*")) if (HERE / "stl").exists() else 0
    print(f"plastic {sum(r['pieces']*r['grams_each'] for r in rows):.0f} g, files {total/1e6:.1f} MB")


if __name__ == "__main__":
    main()
