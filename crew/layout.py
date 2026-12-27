#!/usr/bin/env python3
"""The layout every part file works to: axes, heights, seats, holes and screws, and which file makes what. Read from the machine, so it moves when movement.yaml moves.
    python crew/layout.py   writes crew/layout.json and crew/LAYOUT.md"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from crew.kit import AT, GEARS, LAY, PAR, REF, ROOT
S = {k: (v["v"] if isinstance(v, dict) else v) for k, v in PAR["stack"].items()}
OWN = dict(
 plate=["main_plate", "minute_wheel_post", "yoke_post", "setting_wheel_post_1", "setting_wheel_post_2"],
 barrel_bridge=["barrel_bridge"], train_bridges=["train_bridge", "balance_cock", "pallet_bridge"],
 barrel=["barrel", "barrel_cover", "barrel_arbor", "mainspring"], winding=["ratchet_wheel", "crown_wheel", "crown_wheel_core", "click", "click_spring"],
 train=["centre_wheel", "third_wheel", "fourth_wheel", "centre_pinion", "third_pinion", "fourth_pinion"],
 escapement=["escape_wheel", "escape_pinion", "pallet_fork", "pallet_stone_entry", "pallet_stone_exit", "guard_pin", "pallet_arbor"],
 balance=["balance_wheel", "balance_staff", "roller_table", "impulse_jewel"],
 hairspring=["hairspring", "collet", "hairspring_stud", "stud_holder", "regulator_pin_holder", "regulator_index", "regulator_key", "regulator_pin_1", "regulator_pin_2"],
 shock=[p for p in REF if "shock" in p or "incabloc" in p or "jewel_balance" in p],
 keyless=["winding_stem", "crown", "winding_pinion", "sliding_pinion", "setting_lever", "yoke", "yoke_spring", "setting_lever_jumper", "setting_wheel_1", "setting_wheel_2"],
 motion=["cannon_pinion", "minute_wheel", "hour_wheel"],
 jewels=[p for p in REF if p.startswith("jewel_") and "balance" not in p], fixings=[p for p in REF if p.startswith(("screw_", "pin_"))], bench=[])
BLOW = dict(motion=-26, keyless=-15, plate=0, escapement=9, pallet=9, train=16, barrel=16, balance=30, hairspring=36, jewels=5, train_bridges=24, barrel_bridge=24, shock=44, winding=33, fixings=40, bench=-60)
who = {p: s for s, L in OWN.items() for p in L}; miss = [p for p in REF if p not in who]; assert not miss, miss
J = dict(about="mm, movement frame, z = 0 on the bridge side of the plate, z up out of the back, crown at +x, 12 o'clock at -y", arbors=AT, heights=S, gears={k: {q: v[q] for q in ("z", "m", "pitch_r", "tip_r", "root_r")} for k, v in GEARS.items()}, own=OWN, blow=BLOW,
         parts={p: dict(owner=who[p], lo=r["lo"], hi=r["hi"], origin=r["origin"], moves=r["group"], located=r["located"], held=r["held"]) for p, r in REF.items()})
json.dump(J, open(ROOT + "/crew/layout.json", "w"), indent=1); f = lambda v: f"{v:+.3f}"
o = ["# Layout: what stands where, and which file makes it", "", J["about"] + ". Made by `python crew/layout.py` from the measured machine; do not edit by hand.", "", "**The contract.** `ref(id)` in `crew/kit.py` gives each measured part as a closed solid, with every hole, seat, shoulder and clearance already right (100 parts, 4950 pairs cut, no clash). Your version may be denser and finer, but every face that touches or passes a neighbour stays where `ref(id)` has it, within 0.005 mm. New parts must fit in free air inside your own box or in a hole you own.", "", "## Axes", "", "| axis | x | y |", "|---|---|---|"] + [f"| {k} | {v[0]:.3f} | {v[1]:.3f} |" for k, v in AT.items()] + ["| stem | runs along +x at y 0, z " + f(S["stem_axis"]) + " | |", "", "## Heights", "", "| what | mm |", "|---|---|"] + [f"| {k.replace('_', ' ')} | {v:.3f} |" for k, v in S.items() if isinstance(v, (int, float))]
o += ["", "## Teeth", "", "| gear | teeth | module | pitch radius | tip | root |", "|---|---|---|---|---|---|"] + [f"| {k} | {v['z']} | {v['m']:.4f} | {v['pitch_r']:.3f} | {v['tip_r']:.3f} | {v['root_r']:.3f} |" for k, v in J["gears"].items()]
for s, L in OWN.items():
    if not L: continue
    o += ["", f"## {s}", "", "| part | x | y | z | turns with | sits on | held by |", "|---|---|---|---|---|---|---|"] + [f"| {p} | {f(r['lo'][0])} to {f(r['hi'][0])} | {f(r['lo'][1])} to {f(r['hi'][1])} | {f(r['lo'][2])} to {f(r['hi'][2])} | {r['group']} | {r['located']} | {r['held']} |" for p in L for r in [REF[p]]]
open(ROOT + "/crew/LAYOUT.md", "w").write("\n".join(o) + "\n"); print(len(REF), "parts,", len(OWN), "files")
