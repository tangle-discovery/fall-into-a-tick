"""Where every arbor and part stands. Writes `layout` into build/geometry.json and leaves `escapement` alone.

    python -m watch.layout

x, y in the movement frame of CONTRIBUTING.md, mm. Arbors come from movement.yaml (read on ETA's drawing); they scale with
the casing diameter. Pallet arbor and balance are placed from the escape wheel along the line of centres with the distances the
escapement was solved for, so the two can never disagree. Gear modules follow from the centre distances and the tooth counts.
"""
import json, math, sys
from pathlib import Path

from . import gears as G, params as WP

GEOM = WP.BUILD / "geometry.json"
NOMINAL_CASE = 36.60                        # the size the drawing was read at


class CannotBeMade(Exception):
    pass


def unit(a):
    return (math.cos(a), math.sin(a))


def solve(P=None):
    P = P or WP.load()
    L, S, F, T, E = P["layout"], P["stack"], P["fits"], P["train"], P["escapement"]
    k = P["size"]["casing_diameter"] / NOMINAL_CASE
    at = {"centre": (0.0, 0.0)}
    for n in ("third", "fourth", "escape", "barrel", "crown_wheel", "minute_wheel", "setting_wheel_1", "setting_wheel_2", "click"):
        at[n] = (L[n][0] * k, L[n][1] * k)
    a = math.radians(L["line_of_centres"])
    at["pallet"] = tuple(at["escape"][i] + E["centre_distance_ep"] * unit(a)[i] for i in (0, 1))
    at["balance"] = tuple(at["pallet"][i] + E["centre_distance_pb"] * unit(a)[i] for i in (0, 1))
    d = lambda p, q: math.dist(at[p], at[q]); ang = lambda p, q: math.atan2(at[q][1] - at[p][1], at[q][0] - at[p][0])

    # ---- beat and train must agree, or this is not a watch
    bpm = T["fourth_wheel"] / T["escape_pinion"] * T["escape_wheel"] * 2
    want = P["beat"]["beats_per_hour"] / 60
    if abs(bpm - want) > 1e-6:
        raise CannotBeMade(f"the train gives {bpm*60:.0f} beats an hour with the seconds wheel turning once a minute, the balance is asked for {want*60:.0f}. "
                           f"Change train.fourth_wheel and train.escape_pinion (wheel/pinion must be {want/2/T['escape_wheel']:.4g})")
    hour = T["centre_wheel"] * T["third_wheel"] / (T["third_pinion"] * T["fourth_pinion"])
    if abs(hour - 60) > 1e-9:
        raise CannotBeMade(f"centre to fourth is {hour:.3f} to 1, it must be 60")
    motion = T["minute_wheel"] / T["cannon_pinion"] * T["hour_wheel"] / T["minute_pinion"]
    if abs(motion - 12) > 1e-9:
        raise CannotBeMade(f"motion work is {motion:.3f} to 1, it must be 12")

    # ---- meshes. turns: +1 anticlockwise seen from +z. The seconds hand turns clockwise on the dial, so the fourth wheel is +1 here.
    turns = {"escape": -1, "fourth": 1, "third": -1, "centre": 1, "barrel": -1, "minute_wheel": -1, "hour_wheel": 1}
    gears, meshes = {}, []
    def mesh(w_id, zw, on_w, p_id, zp, on_p, wkw={}, pkw={}):
        a_ = d(on_w, on_p); m = 2 * a_ / (zw + zp)
        w = G.wheel(zw, m, zp, **wkw); p = G.pinion(zp, m, w["tip_r"] / m - zw / 2, **pkw)
        gears[w_id], gears[p_id] = w, p
        meshes.append({"wheel": w_id, "pinion": p_id, "distance": a_, "module": m, "line": ang(on_w, on_p)})
        return w, p
    mesh("barrel_teeth", T["barrel"], "barrel", "centre_pinion", T["centre_pinion"], "centre")
    mesh("centre_wheel", T["centre_wheel"], "centre", "third_pinion", T["third_pinion"], "third")
    mesh("third_wheel", T["third_wheel"], "third", "fourth_pinion", T["fourth_pinion"], "fourth")
    mesh("fourth_wheel", T["fourth_wheel"], "fourth", "escape_pinion", T["escape_pinion"], "escape")
    motion_w = {"addendum": 1.12, "dedendum": 1.75}
    mesh("minute_wheel", T["minute_wheel"], "minute_wheel", "cannon_pinion", T["cannon_pinion"], "centre", motion_w, {"head": 0.72})
    mesh("hour_wheel", T["hour_wheel"], "centre", "minute_pinion", T["minute_pinion"], "minute_wheel", motion_w, {"head": 1.0})
    # winding wheels: pointed teeth, read on ETA's drawing
    a_ = d("crown_wheel", "barrel"); m = 2 * a_ / (T["crown_wheel"] + T["ratchet_wheel"]); W = P["winding_teeth"]
    for i, n in enumerate(("crown_wheel", "ratchet_wheel")): gears[n] = G.winding_wheel(T[n], m, *(W[q][i] for q in ("tip", "root", "shoulder", "thickness", "head_radius")), W["nose"])
    meshes.append({"wheel": "crown_wheel", "pinion": "ratchet_wheel", "distance": a_, "module": m, "line": ang("crown_wheel", "barrel")})
    # setting wheels: both ends drive in turn, both get wheel teeth
    def even(a_id, za, on_a, b_id, zb, on_b, add):
        a_ = d(on_a, on_b); m = 2 * a_ / (za + zb)
        kw = {"addendum": add, "dedendum": add + 0.35, "thickness": 1.40, "tip_land": 0.2}
        gears.setdefault(a_id, G.wheel(za, m, zb, **kw)); gears.setdefault(b_id, G.wheel(zb, m, za, **kw))
        meshes.append({"wheel": a_id, "pinion": b_id, "distance": a_, "module": m, "line": ang(on_a, on_b)})
    even("setting_wheel_1", T["setting_wheel"], "setting_wheel_1", "setting_wheel_2", T["setting_wheel"], "setting_wheel_2", 1.10)
    even("setting_wheel_2", T["setting_wheel"], "setting_wheel_2", "minute_wheel", T["minute_wheel"], "minute_wheel", 1.10)

    # ---- phases, walked down the train so that every driven leaf rests on the flank that drives it
    ph = {"barrel_teeth": 0.0, "centre_wheel": 0.0, "third_wheel": 0.0, "fourth_wheel": 0.0, "minute_wheel": 0.0, "crown_wheel": 0.0, "setting_wheel_1": 0.0}
    drive = [("barrel_teeth", "centre_pinion", "barrel"), ("centre_wheel", "third_pinion", "centre"), ("third_wheel", "fourth_pinion", "third"), ("fourth_wheel", "escape_pinion", "fourth")]
    line = {(m["wheel"], m["pinion"]): m["line"] for m in meshes}
    for w, p, on in drive:
        g, q = gears[w], gears[p]
        ph[p] = G.mesh_phase(g["z"], g["half_angle"], q["z"], q["half_angle"], line[(w, p)], turns[on], ph[w])
    # cannon drives the minute wheel, the minute pinion drives the hour wheel; winding: crown wheel drives the ratchet
    g, q = gears["cannon_pinion"], gears["minute_wheel"]; ph["cannon_pinion"] = 0.0
    ph["minute_wheel"] = G.mesh_phase(g["z"], g["half_angle"], q["z"], q["half_angle"], line[("minute_wheel", "cannon_pinion")] + math.pi, turns["centre"], 0.0)
    g, q = gears["minute_pinion"], gears["hour_wheel"]; ph["minute_pinion"] = 0.0
    ph["hour_wheel"] = G.mesh_phase(g["z"], g["half_angle"], q["z"], q["half_angle"], line[("hour_wheel", "minute_pinion")] + math.pi, turns["minute_wheel"], 0.0)
    ph["hour_wheel"] += turns["hour_wheel"] * 0.0045 / (q["m"] * q["z"] / 2)      # a pinion that drives meets the wheel before the line of centres; this much play keeps the solids apart
    ph["ratchet_wheel"] = G.rest_phase(gears["crown_wheel"], gears["ratchet_wheel"], d("crown_wheel", "barrel"), line[("crown_wheel", "ratchet_wheel")], 1)
    g = gears["minute_wheel"]; q = gears["setting_wheel_2"]
    ph["setting_wheel_2"] = G.mesh_phase(g["z"], g["half_angle"], q["z"], q["half_angle"], line[("setting_wheel_2", "minute_wheel")] + math.pi, turns["minute_wheel"], ph["minute_wheel"])
    ph["setting_wheel_1"] = G.mesh_phase(q["z"], q["half_angle"], q["z"], q["half_angle"], line[("setting_wheel_1", "setting_wheel_2")] + math.pi, 1, ph["setting_wheel_2"])

    # ---- heights: z of each arbor's lower end, so that the drawn arbors sit between their jewels with half the endshake each side
    zl, zh, es = S["train_jewel_low"], S["train_jewel_high"], F["endshake_train"] / 2
    z = {"third": zl + es - 0.450, "fourth": zl + es - 1.350, "escape": zl + es - 0.262, "centre": S["centre_jewel_high"] - F["endshake_centre"] / 2 - 4.749}
    z["barrel"] = S["ratchet_floor"] + 0.03 - 3.60
    esc_mid = z["escape"] + (0.911 + 1.008) / 2
    top = P["size"]["height"] - S["plate_thickness"]
    half = {"entry_exit_mid": esc_mid}
    room = {}
    def clear(name, gap, least):
        room[name] = round(gap, 4)
        if gap < least:
            raise CannotBeMade(f"{name}: {gap:.3f} mm of room, {least} needed")
    tip = lambda g: gears[g]["tip_r"]
    for top_, low, length, shake in (("balance_cap_high", "balance_cap_low", "staff_length", "endshake_balance"), ("pallet_high", "pallet_low", "pallet_arbor_shoulders", "endshake_pallet")):
        if abs(S[top_] - S[low] - S[length] - F[shake]) > 1e-6:
            raise CannotBeMade(f"stack.{top_} is {S[top_]}, but {low} + {length} + fits.{shake} = {S[low] + S[length] + F[shake]:.4f}. Move one of them")
    clear("fourth wheel to balance rim, in plan", d("fourth", "balance") - tip("fourth_wheel") - P["balance"]["outer_diameter"] / 2, 0.10)
    clear("centre wheel over balance rim, in height", (z["centre"] + 4.404) - (S["balance_rim_bottom"] + S["balance_rim_height"]), 0.10)
    clear("balance rim to its sink", 7.48 * k - P["balance"]["outer_diameter"] / 2, 0.15)
    clear("barrel teeth to plate rim", P["size"]["casing_diameter"] / 2 - math.dist((0, 0), at["barrel"]) - tip("barrel_teeth"), 0.05)
    clear("barrel drum to third wheel, in plan", d("barrel", "third") - 7.85 * k - tip("third_wheel"), 0.05)
    clear("third wheel to escape wheel, in plan", d("third", "escape") - tip("third_wheel") - E["escape_wheel_diameter"] / 2, 0.05)
    return {"scale": k, "arbors": {n: [round(c, 6) for c in v] for n, v in at.items()}, "turns": turns,
            "escapement_frame": {"origin": [round(c, 6) for c in at["pallet"]], "angle_rad": round(a - math.pi / 2, 9),
                                 "about": "turn the 2D escapement frame by this angle and shift it to origin: its +y then points from the pallet arbor to the balance"},
            "z": {n: round(v, 4) for n, v in z.items()}, "escape_plane_z": round(esc_mid, 4), "top_z": round(top, 4), "dial_z": -S["plate_thickness"],
            "gears": {n: {q: (round(v, 6) if isinstance(v, float) else v) for q, v in g.items() if q != "loop"} | {"phase": round(ph.get(n, 0.0), 8)} for n, g in gears.items()},
            "meshes": [{q: (round(v, 6) if isinstance(v, float) else v) for q, v in m.items()} for m in meshes], "room_mm": room,
            "seconds_per_turn": {"escape": 60 * T["escape_pinion"] / T["fourth_wheel"], "fourth": 60.0, "third": 60 * T["third_wheel"] / T["fourth_pinion"], "centre": 3600.0,
                                 "barrel": 3600 * T["barrel"] / T["centre_pinion"], "minute_wheel": 3600 * T["minute_wheel"] / T["cannon_pinion"], "hour_wheel": 43200.0}}, gears


def write():
    lay, _ = solve()
    g = json.loads(GEOM.read_text()) if GEOM.exists() else {}
    g["layout"] = lay
    WP.BUILD.mkdir(exist_ok=True); GEOM.write_text(json.dumps(g, indent=1) + "\n")
    return lay


ETA_TIPS = {"barrel_teeth": 17.276, "centre_pinion": 2.475, "centre_wheel": 12.379, "third_pinion": 1.669, "third_wheel": 8.539, "fourth_pinion": 1.25,
            "fourth_wheel": 8.338, "escape_pinion": 0.937, "minute_wheel": 8.149, "cannon_pinion": 2.86, "hour_wheel": 8.615, "minute_pinion": 2.491,
            "crown_wheel": 8.782, "ratchet_wheel": 13.648, "setting_wheel_1": 3.899}


def report_gears():
    lay, gears = solve(WP.load(use_file=False))
    print("tip circle, ours against ETA's drawing (never fitted for the going train)")
    for n, t in ETA_TIPS.items():
        g = gears[n]; print(f"  {n:16s} z={g['z']:3d} m={g['m']:.4f}  {2*g['tip_r']:.3f}  ETA {t:.3f}  {2*g['tip_r']-t:+.3f} mm")
    for m in lay["meshes"]:
        print(f"  {m['wheel']:16s} on {m['pinion']:16s} distance {m['distance']:.4f} module {m['module']:.4f}")
    for n, v in lay["room_mm"].items(): print(f"  room: {n}: {v}")


if __name__ == "__main__":
    try:
        L = write()
    except (CannotBeMade, G.CannotMesh) as e:
        sys.exit(f"watch.layout: {e}")
    print("wrote layout into", GEOM); [print(f"  room: {n}: {v} mm") for n, v in L["room_mm"].items()]
