"""Which pivots and faces wear first: Archard's law on every rubbing place of the watch. numpy only.

    . ~/shop/env.sh; python -m analysis.wear.wear        3 s; prints the ranking, writes analysis/wear/wear.json and wear.csv

depth = K x (load x slide) / area that shares it. load x slide comes from the train (analysis/train), the escapement's own energy ledger
(build/run_efficiency.json, written by engine/run.mjs) and the winding work. K is the weak number: see README for each source and range.
"""
import csv, json, math, sys, time
import numpy as np
from analysis.train.mesh import ROOT, claims, roll, rub
from analysis.train.train import Train, MU, FACE

YEAR = 365.25 * 86400
# wear rate K, mm3 per N m: low, middle, high. 1e-6 is the textbook's border between good and bad lubrication, 1e-8 what watchmaking aims at
# (Reymondin, p. 278). Brass 2.65e-4 is measured with a broken oil film (Moshkovich 2014). Middle values are ASSUMED inside those.
K = {("steel", "oiled"): (1e-9, 1e-8, 1e-6), ("steel", "dry"): (1e-6, 3e-6, 1e-5),
     ("brass", "oiled"): (1e-6, 2e-5, 2.65e-4), ("brass", "dry"): (2e-5, 1e-4, 5e-4),
     ("steel on brass", "oiled"): (1e-8, 1e-7, 1e-6), ("steel on brass", "dry"): (1e-8, 1e-7, 1e-6),    # leaves: never oiled, so both states are one
     ("brass tooth", "oiled"): (1e-6, 2e-5, 2.65e-4), ("brass tooth", "dry"): (1e-6, 2e-5, 2.65e-4),
     ("ruby", "oiled"): (1e-10, 1e-9, 1e-7), ("ruby", "dry"): (1e-7, 3e-7, 1e-6)}
OLIVE = 0.06                                                                       # mm of an olived balance hole that touches. ASSUMED
DOME, FLAT0 = 0.10, 0.012                                                          # mm, end of a balance pivot, as in engine/positions.js


def dry_share(y, half=15.0, n=2.5):
    return 1 - math.exp(-math.log(2) * (y / half) ** n)


def dry_years(y, m=400):
    return sum(dry_share(y * (i + 0.5) / m) for i in range(m)) * y / m


def places():
    """(name, metal that wears, load N, slide m a year, area mm2, how, note)"""
    tr = Train(); P = tr.P; run = tr.run(); T = P["mainspring"]; out = []
    add = lambda name, metal, N, s, A, note: out.append({"place": name, "wears": metal, "load_N": N, "slide_m_per_year": s, "area_mm2": A, "work_Nm_per_year": N * s, "work_per_area": N * s / A, "note": note})
    turns = {"barrel": YEAR / (3600 * tr.z[0][0] / tr.z[0][1])}; turns["centre"] = YEAR / 3600; turns["third"] = turns["centre"] * tr.z[1][0] / tr.z[1][1]
    turns["fourth"] = turns["third"] * tr.z[2][0] / tr.z[2][1]; turns["escape"] = turns["fourth"] * tr.z[3][0] / tr.z[3][1]
    arb = {r["arbor"]: r for r in run["arbors"]}; tp = P["train_pivots"]; mean = 0.5 * (T["torque_half_turn_let_down_max"] + T["torque_24h_min"]) / T["torque_half_turn_let_down_max"]
    # winding: the arbor turns in the bridge against the ratchet's push and half of the drum's
    d = tp["barrel"][1]; ratchet = 6.58; Fr = T["torque_half_turn_let_down_max"] * 1.05 * mean / ratchet; F = math.hypot(Fr, 0.5 * arb["barrel"]["load_N"][0] * mean); s = turns["barrel"] * math.pi * d / 1e3
    add("barrel arbor hole in the bridge", "brass", F, s, d * 0.57, "no jewel. Turns only while winding. One side of the hole, so depth = volume / (diameter x length)")
    add("drum bore on the arbor", "brass", arb["barrel"]["load_N"][0] * mean, s, math.pi * d * 0.9, "turns all day, spread round the bore; length 0.9 assumed")
    for a, land in (("centre", 0.30), ("third", 0.15), ("fourth", 0.15), ("escape", 0.10)):
        for k, w in enumerate(("lower", "upper")):
            d = tp[a][k]; add(f"{a} pivot, {w}", "steel", arb[a]["load_N"][k] * mean, turns[a] * math.pi * d / 1e3, math.pi * d * land, "spread round the pivot")
    # teeth: each leaf and each tooth once a turn
    Tq = T["torque_half_turn_let_down_max"] * mean
    for i, (w, p, a, b, C) in enumerate(tr.M):
        o = roll(tr.g[w], tr.g[p], C, 60, 200); f = rub(o, C, MU["teeth"][1]); torque = (Tq if i == 0 else run["arbors"][i]["torque_Nmm"] * mean)
        Ns = float(np.mean(f["normal"] * np.abs(o["slide"]))) * torque * 2 * math.pi / tr.z[i][0] / 1e3                 # N m a tooth passage
        add(f"{b} pinion leaves", "steel on brass", float(np.mean(f["normal"])) * torque, Ns / (float(np.mean(f["normal"])) * torque) * turns[b], FACE[a] * float(np.ptp(o["r2"])), "one leaf")
        add(f"{a} wheel teeth", "brass tooth", float(np.mean(f["normal"])) * torque, Ns / (float(np.mean(f["normal"])) * torque) * turns[a], FACE[a] * float(np.ptp(o["r1"])), "one tooth")
    # escapement: the engine's friction work divided by the friction it used
    led = json.loads((ROOT / "build" / "run_efficiency.json").read_text()); beats = P["beat"]["beats_per_hour"] * YEAR / 3600; mu = P["escapement"]["friction_ruby_steel"]
    J = {k: float(np.mean([r[k] for r in led])) * 1e-9 * beats / mu for k in ("slide_entry", "slide_exit", "lever_pivots")}; g = json.loads((ROOT / "build" / "geometry.json").read_text())["escapement"]
    face = math.dist(*g["stones"]["entry"]["impulse_face"]) * g["escape_wheel"]["thickness"]; slide = 16.6e-3 / 2 * turns["escape"]
    for k in ("entry", "exit"):
        add(f"{k} stone, working face", "ruby", J["slide_" + k] / slide, slide, face, "16.6 mm of slide a wheel turn for both stones")
    z = P["train"]["escape_wheel"]; W = (J["slide_entry"] + J["slide_exit"]) / z; st = 2 * slide / z
    add("escape wheel tooth", "steel", W / st, st, g["escape_wheel"]["tooth_width_mm"] * g["escape_wheel"]["thickness"], "one tooth of 15")
    add("pallet arbor pivot", "steel", J["lever_pivots"] / 2 / 1.0, 1.0, P["escapement"]["pallet_pivot_diameter"] * 0.10, "swings 10 deg, so one side takes it; only load x slide is known")
    # balance
    A, m, d, hz = math.radians(275), P["balance"]["mass"] * 9.81e-6, P["balance"]["pivot_diameter"], P["beat"]["beats_per_hour"] / 7200
    add("balance pivot, side (hanging)", "steel", m / 2, 4 * A * d / 2 * hz * YEAR / 1e3, math.pi * d * OLIVE, "always hanging; touching length assumed")
    add("balance pivot, end (lying)", "steel", m, 4 * A * 2 / 3 * FLAT0 * hz * YEAR / 1e3, math.pi * FLAT0 ** 2, "always lying one way, at the fresh flat; see the growing flat below")
    add("click tip on the ratchet", "steel", 0.39, turns["barrel"] * 56 * 0.738 / 1e3, 0.42 * 0.10, "push from the stiffness of the click spring (fatigue.py), half bent; tip 0.10 mm assumed")
    add("cannon pinion on the centre arbor", "steel", 1.5 / (0.15 * 0.375), 365 * math.pi * 0.75 / 1e3, math.pi * 0.75 * 0.40, "slip torque 1.5 N mm and one turn of the hands a day, assumed")
    return out, P


def flat(years, Kv, P):
    """Radius of the worn flat on the end of a balance pivot lying on its cap stone, and what the staff loses. The flat grows, so the law is a cube root."""
    A, W, hz = math.radians(275), P["balance"]["mass"] * 9.81e-6, P["beat"]["beats_per_hour"] / 7200
    c = Kv * W * 8 / 3 * A * hz * DOME / math.pi / 1e3                               # a^2 da/dt, mm3/s
    a = (FLAT0 ** 3 + 3 * c * years * YEAR) ** (1 / 3); top = P["balance"]["pivot_diameter"] / 2
    if a <= top:
        return a, a * a / (2 * DOME) - FLAT0 ** 2 / (2 * DOME)
    t = (top ** 3 - FLAT0 ** 3) / (3 * c); return top, top ** 2 / (2 * DOME) + Kv * W * 8 / 3 * A * hz * top * (years * YEAR - t) / (math.pi * top ** 2) / 1e3


def swing(end_ratio, led, supply=1.0):
    """Amplitude lying down when the end friction is multiplied: the engine's own ledger, air as its power 2.5, end friction as its first power, the rest as its square."""
    L = next(r for r in led if r["position"] == "CH"); give = L["balance_air"] + L["balance_pivots"] + L["pivot_oil"] + L["wire"]; give *= supply; a, b = 0.2, 1.3
    for _ in range(50):
        x = (a + b) / 2; use = L["balance_air"] * x ** 2.5 + L["balance_pivots"] * end_ratio * x + (L["pivot_oil"] + L["wire"]) * x * x; a, b = (x, b) if use < give else (a, x)
    return L["amplitude_deg"], L["amplitude_deg"] * a


def main():
    t0 = time.time(); rows, P = places(); led = json.loads((ROOT / "build" / "run_efficiency.json").read_text())
    for r in rows:
        k = lambda state: K[(r["wears"], state)]
        for y in (5, 10, 40):
            r[f"oiled_{y}y_um"] = [r["work_per_area"] * q * y * 1e3 for q in k("oiled")]; r[f"dry_{y}y_um"] = [r["work_per_area"] * q * y * 1e3 for q in k("dry")]
            dr = dry_years(y); r[f"left_alone_{y}y_um"] = r["work_per_area"] * 1e3 * (k("oiled")[1] * (y - dr) + k("dry")[1] * dr)
    end = next(r for r in rows if r["place"] == "balance pivot, end (lying)")                                           # its flat grows, so its depth is not a straight line in time
    for y in (5, 10, 40):
        for state in ("oiled", "dry"): end[f"{state}_{y}y_um"] = [1e3 * flat(y, q, P)[1] for q in K[("steel", state)]]
        dr = dry_years(y); end[f"left_alone_{y}y_um"] = 1e3 * flat(y, (K[("steel", "oiled")][1] * (y - dr) + K[("steel", "dry")][1] * dr) / y, P)[1]
    rows.sort(key=lambda r: -r["left_alone_10y_um"]); print(f"{'depth in um':38s} load mN  m/year   Nm/y/mm2 | oiled 10 y: low mid high    | dry 10 y: low mid high      | never serviced 5, 10, 40 y")
    f3 = lambda v: " ".join(f"{x:8.2g}" for x in v)
    for r in rows:
        print(f"{r['place']:38s} {1e3*r['load_N']:8.3g} {r['slide_m_per_year']:8.4g} {r['work_per_area']:8.3g} | {f3(r['oiled_10y_um'])} | {f3(r['dry_10y_um'])} | {f3([r[f'left_alone_{y}y_um'] for y in (5, 10, 40)])}")
    ends = {}
    for state in ("oiled", "dry"):
        for q, n in zip(K[("steel", state)], ("low", "mid", "high")):
            for y in (5, 10, 40):
                a, h = flat(y, q, P); A0, A1 = swing(a / FLAT0, led); ends[f"{state} {n} {y} y"] = {"flat_radius_mm": a, "staff_loses_um": 1e3 * h, "amplitude_lying_deg": A1}
    print("end of a balance pivot lying on its cap stone, flat 0.012 mm when new, amplitude", round(swing(1, led)[0]), "deg lying,", round(next(r for r in led if r["position"] == "6H")["amplitude_deg"]), "hanging")
    for n, e in ends.items():
        if "10 y" in n or "40" in n: print(f"   {n:16s} flat {1e3*e['flat_radius_mm']:.0f} um  shorter by {e['staff_loses_um']:.1f} um  lying amplitude {e['amplitude_lying_deg']:.0f}")
    a1 = FLAT0; c = 3e-8 * P["balance"]["mass"] * 9.81e-6 * 8 / 3 * math.radians(275) * 2.5 * DOME / math.pi / 1e3; n = 200000; t = 10 * YEAR / n      # step by step, against the cube root
    for _ in range(n): a1 += c / a1 ** 2 * t if a1 < 0.055 else 0
    print("check of the cube root by small steps:", round(flat(10, 3e-8, P)[0], 5), round(min(a1, 0.055), 5))
    # the order of the train's pivots, plain and with K growing with the pressure on the oil: whose order do watchmakers see?
    piv = [r for r in rows if " pivot, " in r["place"] and "balance" not in r["place"]]
    for r in piv: r["pressure_MPa"] = r["load_N"] * math.pi / r["area_mm2"]        # load over diameter x length
    order = {n: [r["place"] for r in sorted(piv, key=lambda r: -r["work_per_area"] * r["pressure_MPa"] ** n)] for n in (0.0, 0.5, 1.0)}
    print("train pivots, worst first:"); [print(f"   K x pressure^{n}: " + "; ".join(v[:6])) for n, v in order.items()]
    worst = lambda a: max(piv, key=lambda r: r["work_per_area"] if r["place"].startswith(a) else -1); need = {}
    for hi, lo in (("third", "escape"), ("fourth", "escape"), ("centre", "escape"), ("centre", "fourth")):
        A_, B_ = worst(hi), worst(lo); need[f"{hi} over {lo}"] = max(0.0, math.log(B_["work_per_area"] / A_["work_per_area"]) / math.log(A_["pressure_MPa"] / B_["pressure_MPa"]))
    print("   power of the pressure that is needed:", {k: round(v, 2) for k, v in need.items()})
    pit = 0.020; lim = pit / (P["balance"]["mass"] * 9.81e-6 * 8 / 3 * math.radians(275) * 2.5 * 0.055 / (math.pi * 0.055 ** 2) / 1e3 * 10 * YEAR); print(f"   a pivot end that loses no more than 20 um in ten dry years has K under {lim:.1e}")
    hole = next(r for r in rows if "arbor hole" in r["place"]); lean = 0.69; print("barrel arbor hole: the drum's teeth move", [round(lean * x / 1e3, 4) for x in hole["oiled_40y_um"]], "mm after 40 years, low mid high")
    (ROOT / "analysis" / "wear" / "wear.json").write_text(json.dumps({"K_mm3_per_Nm": {" ".join(k): v for k, v in K.items()}, "places": rows, "balance_pivot_end": ends, "train_pivot_order": {str(k): v for k, v in order.items()}, "pressure_power_needed": need, "K_bound_from_20um_in_10_dry_years": lim}, indent=1) + "\n")
    with open(ROOT / "analysis" / "wear" / "wear.csv", "w") as f:
        f.write("# computed by analysis/wear/wear.py. Depth in micrometres of the part that wears more. K ranges in README.md. left_alone = never serviced, bearings going dry as in engine/train.js oilAge\n")
        c = csv.writer(f); c.writerow(["place", "wears", "load_mN", "slide_m_per_year", "work_per_area_Nm_mm2_year"] + [f"{s}_{y}y_{q}" for s in ("oiled", "dry") for y in (5, 10, 40) for q in ("low", "mid", "high")] + ["left_alone_5y", "left_alone_10y", "left_alone_40y"])
        for r in rows: c.writerow([r["place"], r["wears"], f"{1e3*r['load_N']:.4g}", f"{r['slide_m_per_year']:.4g}", f"{r['work_per_area']:.4g}"] + [f"{x:.3g}" for s in ("oiled", "dry") for y in (5, 10, 40) for x in r[f"{s}_{y}y_um"]] + [f"{r[f'left_alone_{y}y_um']:.3g}" for y in (5, 10, 40)])
    print(f"{time.time()-t0:.0f} s"); end = next(r for r in rows if "end (lying)" in r["place"])
    claims("analysis/wear/README.md", [("pivot end loses, um in ten years", end["oiled_10y_um"][1], 3.0, 0.1), ("arbor hole, um in ten years", hole["oiled_10y_um"][1], 3.9, 0.1), ("drum teeth move, mm in forty", lean * hole["oiled_40y_um"][1] / 1e3, 0.011, 0.001), ("the end goes first", rows.index(end), 0, 0),
        ("swing lost lying in ten years of wear, deg", swing(1, led)[0] - ends["oiled mid 10 y"]["amplitude_lying_deg"], 17, 3), ("swing lost with a dry, worn flat, deg", swing(1, led)[0] - ends["dry mid 10 y"]["amplitude_lying_deg"], 46, 6), ("K bound", lim * 1e7, 1.8, 0.1)])


if __name__ == "__main__":
    main()
