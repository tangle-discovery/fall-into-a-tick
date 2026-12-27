"""What ETA's own drawing of the 6497-1 says about lock, lift, drop and draw, and what it cannot say.

    python analysis/escapement_from_drawing.py        writes validation/escapement_from_drawing.json

Input: validation/outside/escapement_drawing.json (vector paths of CT 6497-1, 2016, page 6). Nothing here comes from
movement.yaml except where printed as assumed.

As drawn the escapement cannot run. The slots lean the right way for draw with the wheel turning clockwise, but the ground end
of both stones slopes the other way: the locking corner stands nearest the wheel, so a tooth leaving it meets a face that
falls away and pushes nothing. Mirror the fork and the ends are right but the draw becomes a push OUT of the wheel. No view
makes both right. The stones are drawn the wrong way round in their slots, the mistake every apprentice makes once.
So the slots, widths, end angle, tooth and centre distance are taken from the sheet, the stones are turned round, and the
one thing a watchmaker sets by hand, how far each stone stands out, is set to give the lock. Lift and drop then follow.
"""
import json, math, sys
from pathlib import Path
import numpy as np
from scipy.optimize import brentq, fsolve
ROOT = Path(__file__).resolve().parent.parent
d = json.loads((ROOT / "validation/outside/escapement_drawing.json").read_text())
D2R = math.pi / 180
rot = lambda a: np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
cross = lambda a, b: a[0] * b[1] - a[1] * b[0]
turn = lambda p: np.array([-p[1], p[0]])                      # sheet frame to ours: wheel below, balance above, entry left
E = np.array([0, -d["centre_distance_escape_pallet"]])
wh = np.array(d["escape_wheel_outline"]); r = np.hypot(*wh.T); a = np.unwrap(np.arctan2(wh[:, 1], wh[:, 0]))
toes = [i for i in range(len(wh) - 1) if abs(r[i] - 3.049) < .004 and abs(r[i + 1] - 3.1485) < .004]
Rt, Rh = float(np.mean(r[toes])), float(np.mean(r[[i + 1 for i in toes]]))
tau = float(np.mean([(a[i + 1] - a[i] + math.pi) % (2 * math.pi) - math.pi for i in toes]))
pitch = 2 * math.pi / 15
en, ex = [turn(p) for p in d["stone_entry"]], [turn(p) for p in d["stone_exit"]]
# side faces as lines: (point at the wheel end, point at the slot end)
sides = {"entry": dict(lock=(en[10], en[11]), let=(en[1], en[0])), "exit": dict(lock=(ex[3], ex[2]), let=(ex[0], ex[1]))}
geo = {}
for k, s in sides.items():
    u = s["lock"][1] - s["lock"][0]; u /= np.hypot(*u); f = np.array([u[1], -u[0]])
    w = (s["let"][0] - s["lock"][0]) @ f
    # end slope: the impulse face as drawn, extended to the sharp corner on the rounded side
    if k == "entry": q0, q1 = en[1], en[2]
    else: q0, q1 = ex[0], ex[-2]
    sl = ((q1 - q0) @ u) / ((q1 - q0) @ f)                      # rise along the stone per unit across, as drawn
    geo[k] = dict(o=s["lock"][0], u=u, f=f, w=w, slope=sl)


def stone(k, s0, flip=True):
    g = geo[k]; L = g["o"] + s0 * g["u"]
    return L, L + g["w"] * g["f"] + (-1 if flip else 1) * abs(g["slope"]) * g["w"] * g["u"]


def phi_at(p, R):                                                # lever angle that brings corner p to radius R of the wheel, by Newton from the middle
    x = 0.0
    for _ in range(30):
        q = rot(x) @ p; m = np.hypot(*(q - E)); x -= (m - R) / ((q - E) @ np.array([-q[1], q[0]]) / m)
    return x


def toe_on(k, L, phi):                                           # wheel angle of the toe resting on the locking face
    q, u = rot(phi) @ L - E, rot(phi) @ geo[k]["u"]; b = q @ u
    p = q + (-b + math.sqrt(b * b - (q @ q - Rt * Rt))) * u
    return math.atan2(p[1], p[0]), p + E


def solve(lock):
    def res(x):
        (Le, De), (Lx, Dx) = stone("entry", x[0]), stone("exit", x[1])
        ue, de, ux, dx = phi_at(Le, Rt), phi_at(De, Rh), phi_at(Lx, Rt), phi_at(Dx, Rh)
        return [0.5 * ((dx - ue) + (ux - de)) - lock, dx + de]        # mean lock as asked, and the lever drops equally far each side
    x, _, ok, msg = fsolve(res, [0.1, 0.1], full_output=True)
    if ok != 1: raise SystemExit(msg)
    (Le, De), (Lx, Dx) = stone("entry", x[0]), stone("exit", x[1])
    ue, de, ux, dx = phi_at(Le, Rt), phi_at(De, Rh), phi_at(Lx, Rt), phi_at(Dx, Rh)
    ang = lambda p, phi: math.atan2(*(rot(phi) @ p - E)[::-1])
    dr = lambda D, phi, k2, L2: ((ang(D, phi) - tau - toe_on(k2, L2, phi)[0]) % pitch)
    out = dict(lock=lock / D2R, lock_entry=(dx - ue) / D2R, lock_exit=(ux - de) / D2R, lift_entry=(ue - de) / D2R, lift_exit=(dx - ux) / D2R, letoff_entry=de / D2R, letoff_exit=dx / D2R,
               drop_after_entry=dr(De, de, "exit", Lx) / D2R, drop_after_exit=dr(Dx, dx, "entry", Le) / D2R, total_between_drops=(dx - de) / D2R)
    for k, L, phi, sg in (("entry", Le, dx, 1), ("exit", Lx, de, -1)):
        P = toe_on(k, L, phi)[1]; P = rot(-phi) @ P
        out["draw_" + k] = math.asin(sg * cross(P, geo[k]["f"]) / np.hypot(*P)) / D2R; out["depth_mm_" + k] = float((P - L) @ geo[k]["u"])
        out["locking_radius_" + k] = float(np.hypot(*L))
        out["stone_proud_shift_mm_" + k] = float((L - (en[2] if k == "entry" else ex[-2])) @ geo[k]["u"])
        out["draw_at_corner_" + k] = math.asin(sg * cross(L, geo[k]["f"]) / np.hypot(*L)) / D2R
    out["pallet_layout"] = (out["locking_radius_entry"] - out["locking_radius_exit"]) / geo["entry"]["w"]
    return out


def balance_lift(letoff, bank, clearance=0.015, horn=0.03, kept=2 / 3):
    """Balance turn from first touch to drop with the drawn notch and staff distance. The jewel's radius is not drawn. The notch
    bounds it: too long and it catches the horn as it comes in, too short and it strikes the mouth instead of the notch side."""
    C, hw, mouth = d["centre_distance_pallet_balance"], d["notch_width"] / 2, d["notch_mouth_from_arbor"]
    rho = hw - clearance / 2; flat, hc = 2 * rho * (kept - .5), rho * math.sqrt(1 - (2 * kept - 1) ** 2)
    y = lambda th, ph, r: r * math.sin(th) * math.cos(ph) + (C - r * math.cos(th)) * math.sin(ph)
    th = lambda ph, side, r: brentq(lambda t: y(t, ph, r) - side * clearance / 2, -1.2, 1.2)
    corner = rot(bank) @ np.array([-hw, mouth]) - np.array([0, C])
    r_max = math.sqrt((np.hypot(*corner) - horn) ** 2 - hc * hc) - flat
    touch = lambda r: (lambda t: np.array([r * math.sin(t), C - r * math.cos(t)]) @ np.array([-math.sin(bank), math.cos(bank)]))(th(bank, 1, r))
    r_min = brentq(lambda r: touch(r) - (mouth - 0.02), 0.8, 1.6)
    lift = lambda r: (th(-letoff, -1, r) - th(bank, 1, r)) / D2R
    return dict(jewel_radius=[r_min, r_max], lift_deg=[lift(r_min), lift(r_max)])


if __name__ == "__main__":
    print(f"tooth: toe {Rt:.3f} mm, heel {Rh:.3f} mm, {tau/D2R:.2f} deg wide")
    for k, g in geo.items(): print(f"{k}: width {g['w']:.3f} mm, end ground {math.degrees(math.atan(abs(g['slope']))):.1f} deg off square, side face leans {math.degrees(math.atan2(-g['u'][0], g['u'][1])):.1f} deg")
    rows = [solve(l * D2R) for l in (1.0, 1.5, 2.0)]
    for q in rows:
        b = balance_lift(q["letoff_exit"] * D2R, (q["letoff_exit"] + 0.5) * D2R)      # run to banking 0.5 deg, assumed
        q["balance_lift_longest_jewel"], q["balance_lift_shortest_jewel"], q["jewel_centre_radius_longest"], q["jewel_centre_radius_shortest"] = b["lift_deg"][1], b["lift_deg"][0], b["jewel_radius"][1], b["jewel_radius"][0]
    for key in rows[0]: print(f"  {key:28s}" + "".join(f"{q[key]:10.3f}" for q in rows))
    out = dict(source="CT 6497-1 2016 p6, stones turned round in their slots", toe_radius=Rt, heel_radius=Rh, tooth_width_deg=tau / D2R,
               stones={k: dict(width=g["w"], end_angle_deg=math.degrees(math.atan(abs(g["slope"]))), lean_deg=math.degrees(math.atan2(-g["u"][0], g["u"][1]))) for k, g in geo.items()}, by_lock=rows)
    (ROOT / "validation/escapement_from_drawing.json").write_text(json.dumps(out, indent=1) + "\n")
