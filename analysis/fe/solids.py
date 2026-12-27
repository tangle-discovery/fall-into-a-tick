"""Takes the parts that ring out of the CAD and makes them ready to mesh: glued together where the watchmaker presses, rivets or
shellacs them, in the frame the engine uses (escapement frame, mm) or, for plate and bridges, in the movement frame.

    . ~/shop/env.sh; python analysis/fe/solids.py        1 min; writes analysis/fe/solids/*.brep and solids.json
"""
import json, math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path[:0] = [str(ROOT), str(ROOT / "cad")]
from build123d import Axis, Location, Solid, export_brep
from kit import disc, one, plate
import parts
from parts import Watch, grow
from watch import params as WP

OUT = HERE / "solids"


def main():
    P = WP.load(); geom = json.loads((ROOT / "build/geometry.json").read_text()); w = Watch(P, geom); OUT.mkdir(exist_ok=True)
    # built without the bevels and the countersinks of small holes: they weigh little and their slivers choke the mesher
    b_, c_ = parts.bevel, parts.cone; parts.bevel = lambda s, *a, **k: s; parts.cone = lambda r0, r1, z0, z1, *a: c_(r0, r1, z0, z1, *a) if abs(r1 - r0) > .45 else disc(min(r0, r1) / 2, z0, z1, *a)
    try:
        for q in ("escapement", "train", "plate_and_bridges", "balance"): getattr(w, q)()
    finally: parts.bevel, parts.cone = b_, c_
    S = {k: v["solid"] for k, v in w.parts.items()}; f = w.lay["escapement_frame"]; O, a = f["origin"], f["angle_rad"]; zm = w.lay["escape_plane_z"]; g = geom["escapement"]
    # escapement frame: arbor of the pallets at the origin, balance staff on +y, plane of the escape wheel at z = 0
    esc = lambda s: s.moved(Location((-O[0], -O[1], -zm))).rotate(Axis.Z, -math.degrees(a))
    out, info = {}, {"frame": {"origin": list(O), "angle_deg": math.degrees(a), "escape_plane_z": zm}, "parts": {}}

    def save(name, solid, material, movement=False):
        s = one(solid if movement else esc(solid)); export_brep(s, str(OUT / f"{name}.brep")); b = s.bounding_box()
        info["parts"][name] = {"material": material, "volume_mm3": s.volume, "box": [list(b.min), list(b.max)]}; out[name] = s; print(f"{name:18s} {s.volume:9.4f} mm3  {b.min} {b.max}")
    # pallets: the slot is cut 4 um wide of the stone for shellac; here the stone fits, so the glue is as stiff as the brass (README says what that costs)
    fk = S["pallet_fork"]; F = g["fork"]; tf = F["thickness"]; blank = plate(w.esc(F["outline"]), zm - tf / 2, zm + tf / 2)
    for n in ("entry", "exit"): fk = one(fk + one(plate(w.esc(grow(g["stones"][n]["outline"], .006), False), zm - tf / 2, zm + tf / 2) & blank))
    for n in ("pallet_stone_entry", "pallet_stone_exit", "guard_pin", "pallet_arbor"): fk = one(fk - S[n])
    save("fork", fk, "nickel_brass"); save("stone_entry", S["pallet_stone_entry"], "ruby"); save("stone_exit", S["pallet_stone_exit"], "ruby"); save("guard_pin", S["guard_pin"], "brass"); save("pallet_arbor", S["pallet_arbor"], "steel")
    save("escape_wheel", one(S["escape_wheel"] - S["escape_pinion"]), "steel"); save("escape_pinion", S["escape_pinion"], "steel")
    save("balance_wheel", one(S["balance_wheel"] - S["balance_staff"]), "gilt_brass"); save("balance_staff", S["balance_staff"], "steel")
    rt = one(one(S["roller_table"] + one(plate(w.fr(grow(g["impulse_jewel"]["outline"], .008), w.at["balance"], a), *w.z_table))) - S["impulse_jewel"] - S["balance_staff"]); save("roller_table", rt, "steel"); save("impulse_jewel", S["impulse_jewel"], "ruby"); save("collet", one(S["collet"] - S["balance_staff"]), "nivarox")
    for n in ("main_plate", "barrel_bridge", "train_bridge", "pallet_bridge", "balance_cock"): save(n, S[n], "nickel_brass", True)
    info["arbors"] = {k: list(v) for k, v in w.at.items()}; info["cock_screw"] = list(w.cock_screw); info["pb_screws"] = [list(p) for p in w.pb_screws]; info["pb_pins"] = [list(p) for p in w.pb_pins]; info["bridge_screws"] = {k: [list(p) for p in v] for k, v in w.bridge_screws.items()}; info["pins"] = {k: [[c * w.k for c in p] for p in v] for k, v in parts.STEADY.items()}; info["z"] = {k: v for k, v in w.S.items() if isinstance(v, (int, float))}
    (HERE / "solids.json").write_text(json.dumps(info, indent=1) + "\n")


if __name__ == "__main__": main()
