"""The Swiss lever escapement, solved from its angles. Writes build/geometry.json.

    python -m watch.escapement_geometry [--plot look/escapement.png]

Frame (2D, mm, seen from +z): pallet arbor at (0,0), escape wheel centre at (0,-C_ep), balance staff at (0,+C_pb).
The escape wheel turns clockwise, so its teeth cross the top from left to right: entry stone left (-x), exit stone right.
Lever angle phi is anticlockwise positive. phi > 0 leans the fork left and holds the ENTRY stone down in the wheel.
theta = 0 puts the impulse jewel on the line of centres, pointing at the pallet arbor.

One beat on the entry stone, as lever angles (all from movement.yaml):

    +bank ........ +d ........ +a ................................ -d ...... -bank
      run_to_bank      lock        lever_lift (impulse, stone then tooth)    run_to_bank

    a = (lever_lift - lock)/2,  d = (lever_lift + lock)/2,  bank = d + run_to_bank

What is given: both centre distances, wheel size over the heels, rise of the tooth, stone width, draw, lock, lift, drop, run.
What is solved: where the stones sit (embrace), the width of the tooth, both impulse faces, and the
radius of the impulse jewel that makes the balance turn beat.lift_angle from first touch to drop. Every one of the given
angles is then measured back on the finished outlines with a separate routine, and a miss stops the build.
"""
import argparse, json, math, sys
from pathlib import Path
import numpy as np
from scipy.optimize import brentq, fsolve
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from . import params as WP

RHO_STEEL, RHO_RUBY = 7.85, 3.98      # g/cm3, handbook values
PIN_MG, ARBOR_MG = 0.41, 0.84          # guard pin and pallet arbor, from the solids of cad/parts.py
D2R = math.pi / 180


class CannotBeMade(Exception):
    pass


def rot(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s], [s, c]])


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def unit(v):
    v = np.asarray(v, float)
    return v / np.hypot(*v)


def ang(v):
    return math.atan2(v[1], v[0])


# ---------------------------------------------------------------- the working corners

def stone_from(L_world, phi_L, draw, side):
    """Stone frame at phi = 0 from the locking corner's place at lever angle phi_L.
    f: the way the tooth pushes the stone; u: along the side faces, away from the wheel."""
    L = rot(-phi_L) @ L_world
    f0 = unit(-L) if side == "entry" else unit(L)      # push with no draw goes through the pallet arbor
    f = rot(-draw) @ f0
    u = np.array([-f[1], f[0]])                        # f turned +90 deg: away from the wheel for both stones
    return L, f, u


def solve_working(P):
    e = P["escapement"]
    N = int(P["train"]["escape_wheel"])
    pitch = 2 * math.pi / N
    C, Rh, w = e["centre_distance_ep"], e["escape_wheel_diameter"] / 2, e["stone_width"]
    lock, lift, run = e["lock"] * D2R, e["lever_lift"] * D2R, e["run_to_bank"] * D2R
    Rt, drop, q = Rh - e["tooth_rise"], e["drop"] * D2R, e["pallet_layout"]
    a, d = (lift - lock) / 2, (lift + lock) / 2
    bank = d + run
    E = np.array([0.0, -C])
    span = e["pallet_span_teeth"] * pitch / 2

    def corners(x):
        rm, se, sx = x[0], x[2], x[3]
        out = {}
        for side, r, phi_L, dr, s, sg in (("entry", rm + q * w / 2, a, e["draw_entry"] * D2R, se, -1),
                                          ("exit", rm - q * w / 2, -a, e["draw_exit"] * D2R, sx, +1)):
            cb = (C * C + Rt * Rt - r * r) / (2 * C * Rt)
            b = math.acos(max(-1, min(1, cb)))
            Lw = E + Rt * np.array([sg * math.sin(b), math.cos(b)])
            L, f, u = stone_from(Lw, phi_L, dr, side)
            out[side] = dict(L=L, f=f, u=u, D=L + w * f + s * u, beta=b, r=r)
        return out

    def toe_on_face(st, phi, Rt):
        """Wheel angle of a toe resting on the locking face with the lever at phi."""
        L, u = rot(phi) @ st["L"] - E, rot(phi) @ st["u"]
        b = L @ u
        disc = b * b - (L @ L - Rt * Rt)
        if disc < 0:
            raise CannotBeMade("the toe cannot reach the locking face")
        return ang(L + (-b + math.sqrt(disc)) * u)

    def residual(x):
        rm, tau, se, sx = x
        c = corners(x)
        De, Dx = c["entry"]["D"], c["exit"]["D"]
        r1 = np.hypot(*(rot(-d) @ De - E)) - Rh                      # heel leaves the entry stone at -d
        r2 = np.hypot(*(rot(+d) @ Dx - E)) - Rh                      # heel leaves the exit stone at +d
        he, hx = ang(rot(-d) @ De - E), ang(rot(+d) @ Dx - E)
        k_x = round((he - tau - toe_on_face(c["exit"], -d, Rt) - drop) / pitch)
        k_e = round((hx - tau - toe_on_face(c["entry"], +d, Rt) - drop) / pitch)
        r3 = he - tau - toe_on_face(c["exit"], -d, Rt) - k_x * pitch - drop       # drop, entry let-off to exit lock
        r4 = hx - tau - toe_on_face(c["entry"], +d, Rt) - k_e * pitch - drop      # drop, exit let-off to entry lock
        return [r1, r2, r3, r4]

    if not 0.01 < e["tooth_rise"] < 0.15 * Rh:
        raise CannotBeMade("escapement.tooth_rise must be a small part of the wheel: the heel stands a little outside the toe")
    r0 = math.sqrt(C * C + Rt * Rt - 2 * C * Rt * math.cos(span))
    x0 = [r0, pitch / 2 - w / Rh - drop, -0.15, -0.15]
    try:
        x, info, ok, msg = fsolve(residual, x0, full_output=True, xtol=1e-13)
    except ValueError:
        raise CannotBeMade("these angles leave no room for a tooth on this wheel and centre distance")
    if ok != 1 or max(abs(v) for v in residual(x)) > 1e-9:
        raise CannotBeMade(f"no escapement closes with these numbers ({msg.strip()})")
    c = corners(x)
    tau = float(x[1])
    if tau < 1.5 * D2R:
        raise CannotBeMade(f"stone {w} mm plus drop {e['drop']} deg leave a tooth only {tau/D2R:.2f} deg wide")
    return dict(C=C, E=E, N=N, pitch=pitch, a=a, d=d, bank=bank, Rh=Rh, Rt=Rt, tau=tau, w=w, stones=c, toe_on_face=toe_on_face)


def tooth(P, W):
    """Tooth 0 with its toe at 90 deg, wheel frame."""
    sh = P["escapement_shape"]
    f = sh["tooth_front_angle"] * D2R
    toe = np.array([0.0, W["Rt"]])
    heel = W["Rh"] * np.array([-math.sin(W["tau"]), math.cos(W["tau"])])
    front = np.array([-math.sin(f), -math.cos(f)])                       # from the toe inward, leaning back
    return toe, heel, front


def wheel_outline(P, W):
    sh = P["escapement_shape"]
    toe, heel, front = tooth(P, W)
    Rt, tau, N = W["Rt"], W["tau"], W["N"]
    R0 = Rt - sh["tooth_height"]
    if R0 - sh["rim_width"] <= sh["hub_radius"] + 0.1:
        raise CannotBeMade("escape wheel too small for its rim and hub")
    b = toe @ front
    t_end = -b - math.sqrt(b * b - (Rt * Rt - (R0 + 0.10) ** 2))
    root_f = toe + front * t_end
    # back of the club: a short land from the heel, then a hollow curve into the rim
    club = heel + 0.13 * unit(rot(8 * D2R) @ (toe * 0 + np.array([math.sin(tau), -math.cos(tau)])))
    stem_w = 0.34 * tau * Rt + 0.05
    a_rf = ang(root_f)
    root_b = (R0 + 0.0) * np.array([math.cos(a_rf + (stem_w + 0.26) / R0), math.sin(a_rf + (stem_w + 0.26) / R0)])
    c1 = club + 0.30 * unit(np.array([toe[0] - 0.05, toe[1]]) + front * 0.45 - club)
    c2 = root_b + 0.26 * unit(rot(-18 * D2R) @ root_b)
    t = np.linspace(0, 1, 15)[:, None]
    back = (1 - t) ** 3 * club + 3 * (1 - t) ** 2 * t * c1 + 3 * (1 - t) * t ** 2 * c2 + t ** 3 * root_b
    # small fillet from the front face into the rim
    fr = []
    a_end = a_rf - 0.12 / R0
    p_end = R0 * np.array([math.cos(a_end), math.sin(a_end)])
    m = root_f + front * 0.09
    for s in np.linspace(0, 1, 7):
        fr.append((1 - s) ** 2 * root_f + 2 * (1 - s) * s * m + s * s * p_end)
    fr = fr[::-1]                                                          # rim to front face
    one = np.array(fr + [toe, heel] + list(back))                          # anticlockwise order
    a0, a1 = ang(one[0]), ang(one[-1])
    pts = []
    for k in range(N):
        R = rot(k * W["pitch"])
        pts += [R @ p for p in one]
        gap0, gap1 = a1 + k * W["pitch"], a0 + (k + 1) * W["pitch"]
        for g in np.linspace(gap0, gap1, 6)[1:-1]:
            pts.append(R0 * np.array([math.cos(g), math.sin(g)]))
    outline = np.array(pts)
    # windows between the arms
    n, ri = int(sh["wheel_arms"]), R0 - sh["rim_width"]
    disc = Point(0, 0).buffer(ri, 96).difference(Point(0, 0).buffer(sh["hub_radius"], 48))
    arms = unary_union([Polygon([rot(2 * math.pi * k / n) @ q for q in
                                 [(-sh["arm_width"] / 2, 0), (sh["arm_width"] / 2, 0), (sh["arm_width"] / 2, ri + 1), (-sh["arm_width"] / 2, ri + 1)]])
                        for k in range(n)])
    win = disc.difference(arms).buffer(-0.08).buffer(0.08)
    wins = [np.array(g.exterior.coords)[:-1] for g in (win.geoms if hasattr(win, "geoms") else [win])]
    return outline, wins


# ---------------------------------------------------------------- the balance side

def jewel_y(theta, phi, C, r):
    """Offset of the jewel's round centre from the lever's middle line, to the lever's right."""
    return r * math.sin(theta) * math.cos(phi) + (C - r * math.cos(theta)) * math.sin(phi)


def contact_theta(phi, side, C, r, half, near=0.0):
    """Balance angle where the round of the jewel touches a notch side. side +1 right, -1 left."""
    g = lambda th: jewel_y(th, phi, C, r) - side * half
    lo, hi = -math.acos(min(1, r / C)) + 1e-6, math.acos(min(1, r / C)) - 1e-6
    # jewel_y rises with theta through the notch region
    return brentq(g, max(lo, -1.35), min(hi, 1.35), xtol=1e-14)


def horn_shake(G):
    """How far the lever may stand off its banking, in rad, before the jewel coming home meets the horn or the mouth and not the notch.
    Must be more than the guard pin allows, or a knock at the wrong time sends the jewel into the horn."""
    from shapely.affinity import rotate, translate
    x = G["escapement"]
    fork, jewel, B, bank = Polygon(x["fork"]["outline"]), Polygon(x["impulse_jewel"]["outline"]), x["C_pb"], x["angles_deg"]["bank"] * D2R
    half = x["fork"]["notch"]["half_width"]
    sides = fork.difference(box(-half, x["fork"]["notch"]["bottom_y"] - 1, half, 99)).intersection(box(-9, x["fork"]["notch"]["bottom_y"], 9, 99))
    def first(phi):                                                    # where the jewel, coming home, first touches: height above the mouth in the lever's frame
        f = rotate(sides, phi, origin=(0, 0), use_radians=True)
        for t in np.arange(-75.0, 0.0, 0.25):
            j = translate(rotate(jewel, t, origin=(0, 0)), *B)
            if j.intersects(f):
                p = j.intersection(f).centroid
                return (rot(-phi) @ np.array([p.x, p.y]))[1] - x["fork"]["notch"]["mouth_y"]
        return -1.0
    lo, hi = 0.0, 3 * D2R
    if first(bank) > -0.002:
        return 0.0
    for _ in range(12):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if first(bank - m) < -0.002 else (lo, m)
    return lo


def solve_balance_side(P, W):
    e, sh = P["escapement"], P["escapement_shape"]
    C, dj, cl = e["centre_distance_pb"], e["roller_jewel_diameter"], e["notch_clearance"]
    rho, half = dj / 2, cl / 2
    bank, d = W["bank"], W["d"]
    target = P["beat"]["lift_angle"] * D2R

    def lift(r):
        return contact_theta(-d, -1, C, r, half) - contact_theta(bank, +1, C, r, half)
    lo, hi = C * math.sin(bank) / math.sin(1.2), C * 0.45
    if not (lift(hi) < target < lift(lo)):
        raise CannotBeMade(f"no impulse jewel radius gives {target/D2R:.0f} deg lift with this lever travel")
    r = brentq(lambda x: lift(x) - target, lo, hi, xtol=1e-13)
    hw = rho + half                                                   # half width of the notch
    flat = dj * (sh["jewel_kept"] - 0.5)                              # round centre to flat
    half_chord = math.sqrt(rho * rho - flat * flat)
    r_face, r_out = r + flat, math.hypot(r + flat, half_chord)
    # horn: how far it stays clear of the jewel, lever on the banking, at the mouth of the notch. It opens from there, horn_flare at the tip
    Rh = r_out + e["horn_clearance"]
    Bl = np.array([-C * math.sin(bank), C * math.cos(bank)])          # staff in the lever frame, lever at -bank
    y_m = Bl[1] - math.sqrt(Rh * Rh - (hw - Bl[0]) ** 2)              # mouth corner of the right prong
    y_bot = C - r_face - 0.06
    th1 = contact_theta(bank, +1, C, r, half)
    J = np.array([r * math.sin(th1), C - r * math.cos(th1)])
    y_touch = J @ np.array([-math.sin(bank), math.cos(bank)])
    if y_touch > y_m - 0.005:
        raise CannotBeMade(f"the jewel would strike the horn, not the notch: touch at {y_touch:.3f} mm, mouth at {y_m:.3f} mm")
    # guard pin and small roller
    Rs, shake = e["safety_roller_radius"], e["guard_shake"] * D2R
    ph_g = bank - shake
    g = lambda L: math.hypot(L * math.sin(ph_g), C - L * math.cos(ph_g)) - Rs - sh["guard_tip_radius"]
    Lc = brentq(g, 0.5 * C, C - 0.05 * Rs)                            # centre of the pin's nose
    pin_polar = lambda p: math.atan2(-Lc * math.sin(p), C - Lc * math.cos(p))   # same sense as theta
    need = 0.0
    for p in np.linspace(-ph_g, ph_g, 81):
        for s in (+1, -1):
            need = max(need, abs(pin_polar(p) - contact_theta(p, s, C, r, half)))
    half_cr = need + math.asin(sh["guard_tip_radius"] / Rs) + 4 * D2R
    deep = C - Lc - sh["guard_tip_radius"] - 0.06                     # bottom of the crescent from the staff
    p_edge = Rs * np.array([math.sin(half_cr), -math.cos(half_cr)])
    yb = -deep                                                        # circle through both edges and the bottom
    yc = (p_edge @ p_edge - yb * yb) / (2 * (p_edge[1] - yb))
    rc = abs(yc - yb)
    # the horn has to hold the lever until the solid part of the roller has come round to the pin
    jewel_half = math.asin(half_chord / r_out)
    horn_reach = abs(pin_polar(bank)) + half_cr - jewel_half + 3 * D2R        # polar angle round the staff
    return dict(C=C, r=r, rho=rho, hw=hw, flat=flat, half_chord=half_chord, r_face=r_face, r_out=r_out, R_horn=Rh, Bl=Bl,
                y_m=y_m, y_bot=y_bot, y_touch=y_touch, Rs=Rs, Lc=Lc, half_cr=half_cr, cres_yc=yc, cres_r=rc,
                horn_reach=horn_reach, th_unlock=th1, th_drop=contact_theta(-d, -1, C, r, half), pin_polar_bank=abs(pin_polar(bank)))


def fork_outline(P, W, B):
    sh, e = P["escapement_shape"], P["escapement"]
    Bl, Rh, hw = B["Bl"], B["R_horn"], B["hw"]
    # right prong, going outward along the horn
    a_m = math.atan2(hw - Bl[0], Bl[1] - B["y_m"])                    # polar angle round the staff, from straight down
    fw, Rt = sh["fork_width"] / 2, Rh + sh["horn_flare"]
    a_t = max(a_m + 6 * D2R, B["horn_reach"], math.asin(min(1.0, (fw - Bl[0]) / Rt)))      # out to the side of the fork, further if the pin needs it
    mouth, tip = np.array([hw, B["y_m"]]), Bl + Rt * np.array([math.sin(a_t), -math.cos(a_t)])
    inner = [mouth + (tip - mouth) * k for k in np.linspace(0, 1, 9)]                     # ETA draws it straight
    tip_o = tip + sh["horn_width"] * unit(np.array([0.0, -1.0]) + 0.3 * unit(tip - Bl))
    base = B["y_bot"] - 0.30
    outer = [tip_o, np.array([max(fw, tip_o[0] * 0.80), B["y_bot"] + 0.18]), np.array([fw * 0.86, B["y_bot"] - 0.06]),
             np.array([sh["shank_width"] * 0.62, base - 0.22])]
    right = [np.array([hw, B["y_bot"]])] + inner + outer
    left = [np.array([-p[0], p[1]]) for p in right[::-1]]
    head = Polygon([tuple(p) for p in right + left])
    if not head.is_valid:
        raise CannotBeMade("the fork crosses itself: horns too long or notch too deep")
    sw = sh["shank_width"] / 2
    shank = Polygon([(-sw * 1.25, 0), (sw * 1.25, 0), (sw, sh["banking_arm"]), (sw * 0.95, B["y_bot"] - 0.25), (-sw * 0.95, B["y_bot"] - 0.25), (-sw, sh["banking_arm"])])
    parts, slots = [head, shank, Point(0, 0).buffer(sh["boss_radius"], 48)], []
    for side in ("entry", "exit"):
        st = W["stones"][side]
        L, f, u, w = st["L"], st["f"], st["u"], W["w"]
        s0, s1 = sh["stone_proud"], e["stone_length"] + 0.0
        wall = sh["slot_wall"]
        q = lambda a, s: tuple(L + a * f + s * u)
        block = Polygon([q(-wall, s0), q(w + wall, s0), q(w + wall, s1 + wall), q(-wall, s1 + wall)]).buffer(-0.08).buffer(0.08, 12)
        slots.append(Polygon([q(0, -2), q(w, -2), q(w, s1), q(0, s1)]))
        mid = L + 0.5 * w * f + 0.5 * (s0 + s1 + wall) * u
        n = unit(np.array([-mid[1], mid[0]]))
        t = 0.30
        parts.append(Polygon([tuple(n * 0.42), tuple(mid + n * t), tuple(mid - n * t), tuple(-n * 0.42)]))
        parts.append(block)
    body = unary_union(parts).buffer(0.10, 12).buffer(-0.20, 12).buffer(0.10, 12)      # soft inside corners
    keep = head.intersection(box(-9, B["y_bot"] - 0.05, 9, 99))                         # the notch and horns stay sharp
    body = unary_union([body.difference(Polygon([(-hw, B["y_bot"]), (hw, B["y_bot"]), (hw, 99), (-hw, 99)])), keep])
    # The tooth tips pass closer to the arbor than the boss is thick: cut the fork back round the wheel, wherever the lever stands.
    reach = W["Rh"] + sh["fork_clear_of_teeth"]
    sweep = [Point(W["C"] * math.sin(p), -W["C"] * math.cos(p)).buffer(reach, 128) for p in np.linspace(-W["bank"], W["bank"], 9)]
    body = body.difference(unary_union(sweep)).buffer(-0.03, 12).buffer(0.03, 12)
    if body.is_empty or not (body.geoms[0] if hasattr(body, "geoms") else body).contains(Point(0, 0)) or Point(0, 0).distance(unary_union(sweep)) < 0.28:
        raise CannotBeMade("the teeth sweep so close to the pallet arbor that no fork is left round it: arbors too close, or teeth too long")
    body = body.difference(unary_union(slots))
    if hasattr(body, "geoms"):
        body = max(body.geoms, key=lambda g: g.area)
    return np.array(body.exterior.coords)[:-1], dict(inner=inner, tip_outer=tip_o, outer=outer, a_tip=a_t)


def second_moment(poly):
    """Area and polar second moment about the origin of a shapely polygon with holes."""
    def ring(c):
        c = np.asarray(c)
        x, y = c[:-1].T
        x1, y1 = c[1:].T
        k = x * y1 - x1 * y
        return k.sum() / 2, (k * (x * x + x * x1 + x1 * x1 + y * y + y * y1 + y1 * y1)).sum() / 12, np.array([((x + x1) * k).sum(), ((y + y1) * k).sum()]) / 6
    A, J, S = 0, 0, np.zeros(2)
    for g in (poly.geoms if hasattr(poly, "geoms") else [poly]):
        for i, r in enumerate([g.exterior, *g.interiors]):
            a, j, s = ring(r.coords)
            sg = math.copysign(1, a) * (1 if i == 0 else -1)
            A, J, S = A + sg * a, J + sg * j, S + sg * s
    return A, J, S / A if A else S


# ---------------------------------------------------------------- measure it back

def measure(G):
    """Read the angles off the finished outlines by brute contact search with shapely, no use of the solver's equations."""
    esc = G["escapement"]
    E = np.array(esc["C_ep"])
    pitch = 2 * math.pi / esc["escape_wheel"]["teeth"]
    psi_mid = esc["stones"]["entry"]["psi_rest_bank"]
    top = [p for p in esc["escape_wheel"]["outline"] if abs((math.atan2(p[1], p[0]) - math.pi / 2 + psi_mid + math.pi) % (2 * math.pi) - math.pi) < 1.25]
    cut = max(range(len(top)), key=lambda i: math.dist(top[i], top[i - 1]))       # start the list at the gap
    wh = Polygon([(0, 0)] + top[cut:] + top[:cut])                                # the teeth near the pallets, enough and quicker
    from shapely.affinity import rotate, translate
    stones = {k: Polygon(v["outline"]) for k, v in esc["stones"].items()}

    def wheel(psi):
        return translate(rotate(wh, psi, origin=(0, 0), use_radians=True), *E)

    def lev(poly, phi):
        return rotate(poly, phi, origin=(0, 0), use_radians=True)

    def gap(psi, phi, side):
        """Signed: overlap area makes it negative."""
        w, s = wheel(psi), lev(stones[side], phi)
        dist = w.distance(s)
        return dist if dist > 0 else -math.sqrt(w.intersection(s).area + 1e-30)

    def rest(phi, side, psi0, step=0.2 * D2R, reach=1.2 * pitch):
        """Turn the wheel clockwise from psi0 until it stops on the stone."""
        psi = psi0
        while gap(psi - step, phi, side) > 0:
            psi -= step
            if psi < psi0 - reach:
                raise CannotBeMade(f"a tooth runs past the {side} stone at lever angle {phi/D2R:.2f} deg: no lock")
        lo, hi = psi - step, psi
        for _ in range(48):
            m = (lo + hi) / 2
            lo, hi = (m, hi) if gap(m, phi, side) <= 0 else (lo, m)
        return hi

    s = G["escapement"]["angles_deg"]
    bank = s["bank"] * D2R
    out = {}
    for side, other, sg in (("entry", "exit", 1), ("exit", "entry", -1)):
        base = esc["stones"][side]["psi_rest_bank"]
        base += round((psi_mid - base) / pitch) * pitch + 1.0 * D2R
        psi = rest(sg * bank, side, base)
        # walk the lever over, letting the wheel follow (or be pushed back), until the tooth lets go
        phi, dphi = sg * bank, 0.02 * D2R
        path = [(phi, psi)]
        unlocked = None
        while True:
            phi2 = phi - sg * dphi
            try:
                p2 = rest(phi2, side, psi + 0.35 * D2R)
            except CannotBeMade:
                break
            if p2 < psi - 1.5 * D2R:
                break
            if unlocked is None and p2 < psi and len(path) > 3:
                unlocked = phi
            phi, psi = phi2, p2
            path.append((phi, psi))
            if abs(phi) > 12 * D2R:
                break
        # finer end point
        for h in (0.004, 0.0008, 0.00016, 0.00003):
            while True:
                try:
                    p2 = rest(phi - sg * h * D2R, side, psi + 0.02 * D2R, 0.005 * D2R, 0.3 * D2R)
                except CannotBeMade:
                    break
                if p2 < psi - 0.2 * D2R:
                    break
                phi, psi = phi - sg * h * D2R, p2
        # tooth let go at (phi, psi): how far does the wheel fall on to the other stone
        p_other = rest(phi, other, psi - 1e-6)
        i = int(np.argmax([p for _, p in path]))
        out[side] = dict(unlock_at=path[i][0] / D2R, letoff_at=phi / D2R, drop=(psi - p_other) / D2R,
                         recoil=(path[i][1] - path[0][1]) / D2R, lift=abs(path[i][0] - phi) / D2R)
    for side, other in (("entry", "exit"), ("exit", "entry")):
        out[side]["lock"] = abs(out[other]["letoff_at"]) - abs(out[side]["unlock_at"])
        out[side]["run_to_bank"] = s["bank"] - abs(out[other]["letoff_at"])
    return out


# ---------------------------------------------------------------- everything together

def build(P):
    e, sh = P["escapement"], P["escapement_shape"]
    for k in ("lock", "drop", "stone_width", "notch_clearance"):
        if e[k] <= 0:
            raise CannotBeMade(f"escapement.{k} must be more than nothing")
    if e["guard_shake"] >= e["lock"] + e["run_to_bank"]:
        raise CannotBeMade("guard_shake is wider than the total lock: a knock would unlock the watch before the guard pin stops it")
    W = solve_working(P)
    B = solve_balance_side(P, W)
    toe, heel, front = tooth(P, W)
    wheel, windows = wheel_outline(P, W)
    fork, horn = fork_outline(P, W, B)
    bore = np.array(Point(0, 0).buffer(sh["wheel_bore"] / 2, 32).exterior.coords)[:-1]

    G = {}
    stones, ruby = {}, []
    for side in ("entry", "exit"):
        st = W["stones"][side]
        L, D, f, u = st["L"], st["D"], st["f"], st["u"]
        n_imp = unit(np.array([(D - L)[1], -(D - L)[0]]))
        if n_imp @ u > 0:
            n_imp = -n_imp                                             # outward: toward the wheel
        top = e["stone_length"]
        outline = [L, L + top * u, L + W["w"] * f + top * u, D]
        ruby.append(Polygon([tuple(p) for p in outline]))
        sgn = 1 if side == "entry" else -1
        Lb = rot(sgn * W["bank"])
        psi_rest = W["toe_on_face"](st, sgn * W["bank"], W["Rt"]) - math.pi / 2
        # impulse angle of the stone: impulse face against the line square to the arbor radius at the locking corner
        imp_angle = math.acos(abs(unit(D - L) @ unit(L))) / D2R
        stones[side] = dict(outline=outline, locking_corner=L, letoff_corner=D, locking_face=[L, L + sh["stone_proud"] * u],
                            impulse_face=[L, D], letoff_face=[D, L + W["w"] * f + sh["stone_proud"] * u],
                            slot_axis=dict(origin=L + 0.5 * W["w"] * f + 0.5 * top * u, direction=u), push_direction=f,
                            normal_locking=-f, normal_impulse=n_imp, normal_letoff=f,
                            locking_radius=np.hypot(*L), letoff_radius=np.hypot(*D), embrace_deg=st["beta"] / D2R,
                            impulse_face_to_radius_deg=imp_angle, thickness=e["stone_thickness"], psi_rest_bank=psi_rest)
        # effective draw with the tooth at rest on the banking: angle between the push and the line to the arbor
        Pc = rot(-sgn * W["bank"]) @ (np.array(W["E"]) + W["Rt"] * np.array([math.cos(psi_rest + math.pi / 2), math.sin(psi_rest + math.pi / 2)]))
        stones[side]["draw_at_rest_deg"] = math.asin(sgn * cross(Pc, f) / np.hypot(*Pc)) / D2R
        stones[side]["rest_depth_mm"] = float((Pc - L) @ u)

    n_plane = unit(np.array([(heel - toe)[1], -(heel - toe)[0]]))
    n_plane = n_plane if n_plane[1] > 0 else -n_plane
    n_front = np.array([math.cos(sh["tooth_front_angle"] * D2R), -math.sin(sh["tooth_front_angle"] * D2R)])

    wheel_poly = Polygon([tuple(p) for p in wheel], [[tuple(q) for q in w] for w in windows] + [[tuple(q) for q in bore]])
    if not wheel_poly.is_valid:
        raise CannotBeMade("the escape wheel outline crosses itself")
    Aw, Jw, _ = second_moment(wheel_poly)
    fork_poly = Polygon([tuple(p) for p in fork])
    Af, Jf, cf = second_moment(fork_poly)
    # the blank weighs what the weighed fork leaves after its stones, guard pin and arbor; the last two sit too near the axis to matter
    mf = e["fork_mass"] - PIN_MG - ARBOR_MG - sum(second_moment(r)[0] * e["stone_thickness"] * RHO_RUBY for r in ruby)
    if mf <= 0:
        raise CannotBeMade(f"escapement.fork_mass {e['fork_mass']} mg is less than its stones, pin and arbor weigh")
    Jl = Jf / Af * mf
    ms, Js, cg = mf, Jl, mf * np.array(cf)
    for r in ruby:
        Ar, Jr, cr = second_moment(r)
        m = Ar * e["stone_thickness"] * RHO_RUBY
        ms, Js, cg = ms + m, Js + Jr * e["stone_thickness"] * RHO_RUBY, cg + m * np.array(cr)
    mw = Aw * e["escape_wheel_thickness"] * RHO_STEEL

    th = np.linspace(0, 2 * math.pi, 97)[:-1]
    # impulse jewel in the balance frame: round centre at (0,-r), flat outward (down)
    a0 = math.asin(B["flat"] / B["rho"])
    arc = np.linspace(-a0, math.pi + a0, 33)
    jewel = [np.array([B["rho"] * math.cos(t), -B["r"] + B["rho"] * math.sin(t)]) for t in arc]
    small = Point(0, 0).buffer(B["Rs"], 96).difference(Point(0, B["cres_yc"]).buffer(B["cres_r"], 96))
    if hasattr(small, "geoms"):
        small = max(small.geoms, key=lambda g: g.area)
    R_table = B["r"] + B["rho"] + 0.30
    gt = sh["guard_tip_radius"]
    pin = Polygon([(-0.09, B["y_bot"] - 0.55), (0.09, B["y_bot"] - 0.55), (0.09, B["Lc"] - 0.12), (gt, B["Lc"]), (-gt, B["Lc"]), (-0.09, B["Lc"] - 0.12)]).union(Point(0, B["Lc"]).buffer(gt, 16))

    ya, sw, bank = sh["banking_arm"], sh["shank_width"] / 2, W["bank"]
    banks = {}
    for name, s in (("left", 1), ("right", -1)):                       # left wall stops phi = +bank
        R = rot(s * bank)
        p = R @ np.array([-s * sw, ya])
        t = R @ np.array([0.0, 1.0])
        banks[name] = dict(phi=s * bank, contact=p, wall=[p - 0.35 * t, p + 0.35 * t], normal=R @ np.array([float(s), 0.0]))

    esc = dict(
        about="2D profiles in mm. Lever parts are drawn at phi = 0, balance parts at theta = 0 about the staff, the wheel at psi = 0 about its own centre with the toe of tooth 0 at 90 deg.",
        C_ep=[0.0, -W["C"]], C_pb=[0.0, B["C"]],
        angles_deg=dict(lock=e["lock"], run_to_bank=e["run_to_bank"], lever_lift=e["lever_lift"], drop=e["drop"],
                        unlock_at=W["a"] / D2R, letoff_at=W["d"] / D2R, bank=W["bank"] / D2R, tooth_width=W["tau"] / D2R,
                        balance_lift=(B["th_drop"] - B["th_unlock"]) / D2R, theta_first_touch=B["th_unlock"] / D2R, theta_drop=B["th_drop"] / D2R,
                        guard_shake=e["guard_shake"], pitch=W["pitch"] / D2R),
        escape_wheel=dict(outline=wheel, windows=windows, bore=sh["wheel_bore"], teeth=W["N"], turns="clockwise seen from +z",
                          toe=toe, heel=heel, toe_radius=W["Rt"], heel_radius=W["Rh"], normal_plane=n_plane, normal_front=n_front,
                          front_root=toe + front * 0.45, tooth_width_mm=float(np.hypot(*(heel - toe))),
                          rim_outer=W["Rt"] - sh["tooth_height"], thickness=e["escape_wheel_thickness"],
                          mass_mg=mw, inertia_mg_cm2=Jw * e["escape_wheel_thickness"] * RHO_STEEL / 100),
        stones=stones,
        fork=dict(outline=fork, thickness=sh["lever_thickness"], arbor_boss_radius=sh["boss_radius"],
                  notch=dict(half_width=B["hw"], mouth_y=B["y_m"], bottom_y=B["y_bot"], first_touch_y=B["y_touch"]),
                  horn=dict(inner_radius=B["R_horn"], inner_centre=B["Bl"], tip_polar_deg=horn["a_tip"] / D2R, inner=horn["inner"], tip_outer=horn["tip_outer"], outer=horn["outer"]),
                  guard_pin=dict(outline=np.array(pin.exterior.coords)[:-1], nose_centre=[0.0, B["Lc"]], nose_radius=gt),
                  mass_mg=ms, inertia_mg_cm2=Js / 100, centre_of_mass=cg / ms),
        roller=dict(table_radius=R_table, table_outline=[R_table * np.array([math.cos(t), math.sin(t)]) for t in th],
                    safety_radius=B["Rs"], safety_outline=np.array(small.exterior.coords)[:-1],
                    crescent=dict(half_angle_deg=B["half_cr"] / D2R, centre=[0.0, B["cres_yc"]], radius=B["cres_r"])),
        impulse_jewel=dict(outline=jewel, centre_radius=B["r"], round_radius=B["rho"], flat_offset=B["flat"], half_chord=B["half_chord"],
                           face_radius=B["r_face"], outer_radius=B["r_out"], thickness=0.6),
        bankings=banks,
        solved=dict(roller_jewel_radius=B["r_face"], lever_length=B["C"] - B["r_face"], embrace_deg=[stones["entry"]["embrace_deg"], stones["exit"]["embrace_deg"]],
                    toe_radius=W["Rt"], tooth_width_deg=W["tau"] / D2R),
    )
    G["escapement"] = esc
    free = horn_shake(G) / D2R
    esc["angles_deg"]["horn_shake"] = free
    if free < e["guard_shake"]:
        raise CannotBeMade(f"the lever can lean {e['guard_shake']:.2f} deg off its banking before the guard pin stops it, but the jewel clears the horns only up to {free:.2f}: a knock would send the jewel into the horn")
    return clean(G)


def clean(x):
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, np.ndarray)):
        return [clean(v) for v in x]
    if isinstance(x, (float, np.floating)):
        return round(float(x), 9)
    if isinstance(x, np.integer):
        return int(x)
    return x


def check(P, G, tol=0.02):
    """Compare the angles measured on the outlines with the ones asked for. Returns the table, raises on a miss."""
    e, m = P["escapement"], measure(G)
    rows = []
    for side in ("entry", "exit"):
        for name, want in (("lock", e["lock"]), ("lift", e["lever_lift"]), ("drop", e["drop"]), ("run_to_bank", e["run_to_bank"])):
            rows.append((side, name, want, m[side][name]))
        rows.append((side, "draw", e["draw_" + side], _draw_back(G, side)))
    rows.append(("balance", "lift", P["beat"]["lift_angle"], _lift_back(G)))
    bad = [r for r in rows if abs(r[2] - r[3]) > tol]
    if bad:
        raise CannotBeMade("the finished outlines do not measure as asked: " + "; ".join(f"{s} {n} wanted {w} deg, measured {g:.3f}" for s, n, w, g in bad))
    return rows, m


def _draw_back(G, side):
    s = G["escapement"]["stones"][side]
    A, Bp = np.array(s["locking_face"][0]), np.array(s["locking_face"][1])
    face, radius = unit(Bp - A), unit(A)
    return abs(90 - math.acos(abs(face @ radius)) / D2R)


def _lift_back(G):
    """Balance turn from first touch to drop, by moving the jewel outline against the fork outline."""
    from shapely.affinity import rotate, translate
    x = G["escapement"]
    hw, ym, yb = (x["fork"]["notch"][k] for k in ("half_width", "mouth_y", "bottom_y"))
    jew = Polygon(x["impulse_jewel"]["outline"])
    B = x["C_pb"]
    def first(phi, side, a, b):
        wall = Polygon([(side * hw, yb), (side * hw, ym), (side * (hw + 0.3), ym), (side * (hw + 0.3), yb)])
        wall = rotate(wall, phi, origin=(0, 0), use_radians=True)
        hit = lambda t: translate(rotate(jew, t, origin=(0, 0), use_radians=True), *B).intersects(wall)
        for _ in range(50):
            m = (a + b) / 2
            a, b = (a, m) if hit(m) else (m, b)
        return b
    bank, d = x["angles_deg"]["bank"] * D2R, x["angles_deg"]["letoff_at"] * D2R
    r = lambda t: x["angles_deg"][t] * D2R
    t1 = first(bank, +1, r("theta_first_touch") - 0.2, r("theta_first_touch") + 0.1)
    t2 = first(-d, -1, r("theta_drop") + 0.2, r("theta_drop") - 0.1)
    return (t2 - t1) / D2R


def write(G, name="geometry.json"):
    """Merge into build/geometry.json: other scripts keep their own top level keys there."""
    p = WP.BUILD / name
    p.parent.mkdir(exist_ok=True)
    old = json.loads(p.read_text()) if p.exists() else {}
    old.update(G)
    p.write_text(json.dumps(old, separators=(",", ":")) + "\n")
    return p


def draw(G, ax, theta, phi, psi, colours=True):
    x = G["escapement"]
    E, B = np.array(x["C_ep"]), np.array(x["C_pb"])
    tr = lambda pts, a, c=(0, 0): (np.array(pts) @ rot(a).T) + np.array(c)
    def fill(pts, a, c, **k):
        q = tr(pts, a, c)
        ax.fill(q[:, 0], q[:, 1], **k)
    fill(x["escape_wheel"]["outline"], psi, E, fc="#c9b27a", ec="#5b4a1c", lw=.7)
    for w in x["escape_wheel"]["windows"]:
        fill(w, psi, E, fc="white", ec="#5b4a1c", lw=.5)
    fill(x["roller"]["safety_outline"], theta, B, fc="#ddd", ec="#555", lw=.6)
    fill(x["fork"]["outline"], phi, (0, 0), fc="#9fb0c0", ec="#223", lw=.7)
    fill(x["fork"]["guard_pin"]["outline"], phi, (0, 0), fc="#d7c06a", ec="#443", lw=.5)
    for s in x["stones"].values():
        fill(s["outline"], phi, (0, 0), fc="#d8315b", ec="#600", lw=.6)
    fill(x["impulse_jewel"]["outline"], theta, B, fc="#d8315b", ec="#600", lw=.6)
    for b in x["bankings"].values():
        q = np.array(b["wall"]); ax.plot(q[:, 0], q[:, 1], color="k", lw=2)
    ax.plot(0, 0, "k+"); ax.plot(*B, "k+"); ax.plot(*E, "k+")
    ax.set_aspect("equal")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--plot", default="")
    a = ap.parse_args(argv)
    P = WP.load()
    try:
        G = build(P)
        rows, m = check(P, G)
    except CannotBeMade as err:
        sys.exit(f"watch.escapement_geometry: {err}")
    for s, n, want, got in rows:
        print(f"  {s:8s}{n:12s} asked {want:6.2f} deg   measured on the outline {got:7.3f}")
    s = G["escapement"]
    print(f"  impulse jewel at {s['solved']['roller_jewel_radius']:.3f} mm, lever {s['solved']['lever_length']:.3f} mm, tooth {s['solved']['tooth_width_deg']:.2f} deg wide")
    print(f"  draw at rest on the banking: entry {s['stones']['entry']['draw_at_rest_deg']:.1f}, exit {s['stones']['exit']['draw_at_rest_deg']:.1f} deg; lever {s['fork']['inertia_mg_cm2']:.3f}, wheel {s['escape_wheel']['inertia_mg_cm2']:.3f} mg cm2")
    for k, st in s["stones"].items():
        L, D, u, f = (np.array(v) for v in (st["locking_corner"], st["letoff_corner"], st["slot_axis"]["direction"], st["push_direction"]))
        print(f"  {k} stone: end ground {math.degrees(math.atan2(-(D - L) @ u, (D - L) @ f)):.1f} deg off square, locking radius {st['locking_radius']:.3f} mm")
    print("wrote", write(G))
    if a.plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        ad = s["angles_deg"]
        fig, axs = plt.subplots(1, 3, figsize=(21, 13))
        rb = s["stones"]["entry"]["psi_rest_bank"]
        draw(G, axs[0], ad["theta_first_touch"] * D2R, ad["bank"] * D2R, rb)
        axs[0].set_title("locked on the entry stone, jewel just touching")
        draw(G, axs[1], 0, 0, rb - 5.5 * D2R)
        axs[1].set_title("lever in the middle (wheel angle by eye)")
        draw(G, axs[2], ad["theta_drop"] * D2R, -ad["letoff_at"] * D2R, s["stones"]["exit"]["psi_rest_bank"])
        axs[2].set_title("locked on the exit stone at drop")
        Path(a.plot).parent.mkdir(parents=True, exist_ok=True)
        fig.tight_layout(); fig.savefig(a.plot, dpi=60)


if __name__ == "__main__":
    main()
