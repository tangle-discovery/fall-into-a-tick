"""Where the watch is caught: a tooth locked on the entry stone, the lever on its banking, the balance on its way to the notch.
POSE: radians each group stands from its drawn zero, anticlockwise from above, about its own arbor. crew/kit.py turns every part by it when it saves. Run this file to check that nothing cuts."""
import json, math, os
_R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); _G = json.load(open(os.path.join(_R, "build", "geometry.json"))); _E, _L = _G["escapement"], _G["layout"]
_z = lambda n: _L["gears"][n]["z"]; _way = _L["turns"]; _pitch = 2 * math.pi / _E["escape_wheel"]["teeth"]; _deg = {k: math.radians(v) for k, v in _E["angles_deg"].items()}

POSE = {"lever": _deg["bank"],                                                                           # anticlockwise holds the entry stone down in the wheel
        "escape": _way["escape"] * ((_way["escape"] * _E["stones"]["entry"]["psi_rest_bank"]) % _pitch),  # the first rest on the entry stone in the way the wheel runs; every tooth is the same
        "balance": _deg["theta_first_touch"] - _deg["bank"]}                                             # before the jewel first touches the notch, by as much as the lever stands from the middle
for _on, _by, _pinion, _wheel in (("fourth", "escape", "escape_pinion", "fourth_wheel"), ("third", "fourth", "fourth_pinion", "third_wheel"), ("centre", "third", "third_pinion", "centre_wheel"), ("barrel", "centre", "centre_pinion", "barrel_teeth")):
    POSE[_on] = _way[_on] * abs(POSE[_by]) * _z(_pinion) / _z(_wheel)
POSE["mainspring"] = POSE["barrel"]

if __name__ == "__main__":
    import sys; sys.path.insert(0, _R)
    from crew.kit import GEO, AT, GEARS, gear2, turn2, move2; from shapely.geometry import Polygon
    deg = lambda n: f"{n} {math.degrees(POSE[n]):+.4f}"; print(", ".join(map(deg, POSE)), "degrees")
    at_ = lambda pts, group, o: move2(turn2(Polygon(pts).buffer(0), POSE[group]), *o); lev = {n: at_(p, "lever", (0, 0)) for n, p in dict(fork=_E["fork"]["outline"], entry=_E["stones"]["entry"]["outline"], exit=_E["stones"]["exit"]["outline"], guard=_E["fork"]["guard_pin"]["outline"]).items()}
    bal = {n: at_(p, "balance", _E["C_pb"]) for n, p in dict(jewel=_E["impulse_jewel"]["outline"], safety=_E["roller"]["safety_outline"]).items()}; wh = at_(_E["escape_wheel"]["outline"], "escape", _E["C_ep"]); bad = 0
    for a, b, p, q in (("wheel", "entry", wh, lev["entry"]), ("wheel", "exit", wh, lev["exit"]), ("wheel", "fork", wh, lev["fork"]), ("jewel", "fork", bal["jewel"], lev["fork"]), ("guard pin", "safety roller", lev["guard"], bal["safety"])):
        o = p.intersection(q).area; bad += o > 1e-5; print(f"{a} to {b}: gap {p.distance(q):.4f}, overlap {o:.7f} mm2")
    for m in _L["meshes"]:
        g = {}; 
        for r in ("wheel", "pinion"):
            n = m[r]; on = n.split("_")[0]
            if on in POSE and n not in ("minute_pinion",): g[r] = move2(turn2(gear2(n), POSE[on]), *AT[on])
        if len(g) == 2: o = g["wheel"].intersection(g["pinion"]).area; bad += o > 2e-4; print(f"{m['wheel']} to {m['pinion']}: gap {g['wheel'].distance(g['pinion']):.4f}, overlap {o:.7f} mm2")
    sys.exit(bool(bad))
