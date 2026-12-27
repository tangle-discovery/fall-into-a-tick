#!/usr/bin/env python3
"""parts.csv: one row for every kind of part in the whole machine. Measured parts (cad/parts.py) keep their row, the crew's extra parts follow with the same columns.
    python crew/parts_list.py"""
import csv, glob, json, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); F = f"{R}/parts.csv"
rows = list(csv.DictReader(open(F))); cols = list(rows[0]); cols = [c for c in cols if c not in ("subsystem", "basis")]; have = {}
measured = json.load(open(f"{R}/crew/ref/ref.json"))["parts"]; rows = [r for r in rows if r["id"] in measured]      # the rest is written again from the crew's files
for f in sorted(glob.glob(f"{R}/build/crew/*.npz")):
    s = os.path.basename(f)[:-4]; have |= {k: (s, p) for k, p in json.load(open(f"{R}/build/crew/{s}.json"))["parts"].items()}
out = [dict(r, subsystem=have[r["id"]][0], basis=have[r["id"]][1]["basis"], count=len(have[r["id"]][1]["places"])) for r in rows if r["id"] in have and have[r["id"]][0] != "bench"]; done = {r["id"] for r in out}
for k, (s, p) in have.items():
    if k in done or s == "bench": continue
    x, y, z, a = p["places"][0]; m = [(p["lo"][i] + p["hi"][i]) / 2 for i in range(3)]
    out.append(dict(id=k, name=p["what"].split(". ")[0].split(": ")[0][:90], count=len(p["places"]), moving_group=p["moves"], material=p["material"], finish="", process=p["process"], located_by=p["located"], held_by=p["held"], axis_x_mm=round(m[0], 4), axis_y_mm=round(m[1], 4), axis_z_mm=round(m[2], 4), axis_dir="0 0 1", volume_mm3=p["volume"], subsystem=s, basis=p["basis"]))
with open(F, "w", newline="") as g: w = csv.DictWriter(g, cols + ["subsystem", "basis"]); w.writeheader(); w.writerows(out)
print(f"parts.csv: {len(out)} kinds, {sum(int(r['count']) for r in out)} pieces; not in the crew's machine: {[r['id'] for r in rows if r['id'] not in have]}")
