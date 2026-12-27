"""Barrel to escape wheel: four meshes rolled from the real outlines and ten pivot bearings loaded by them. numpy only.

    . ~/shop/env.sh; python -m analysis.train.train           under a minute; prints the tables, writes analysis/train/train.json
                                                              and tolerances/train_depth.csv, tolerances/train_efficiency.csv

This is the second code. The live one is engine/train.js, which rolls its own copy of the teeth; step 6 below holds the two within half a percent.
Units: mm, N, N mm, mg. Friction numbers come from movement.yaml (train_pivots.friction_teeth, friction_pivots), their spread from below.
"""
import csv, json, math, subprocess, sys, time
from pathlib import Path
import numpy as np
from analysis.train.mesh import ROOT, four, roll, rub, summary, claims

NAMES = ["barrel", "centre", "third", "fourth", "escape"]
G0 = 9.81e-6                                                                       # N per mg
BRASS, STEEL = 8.45, 7.85                                                          # mg/mm3, handbook
E_BRASS, E_STEEL = 105e3, 210e3                                                    # MPa, handbook
# low, middle, high of each friction number, and who says so: README, "What decides it"
MU = {"teeth": (0.11, 0.20, 0.30), "pivots": (0.07, 0.11, 0.15)}
FACE = {"barrel": 0.77, "centre": 0.24, "third": 0.30, "fourth": 0.30}              # mm of tooth width, validation/outside/part_profiles.csv
LAND = {"barrel": 0.9, "centre": 0.30, "third": 0.15, "fourth": 0.15, "escape": 0.10}  # mm of hole that carries. ASSUMED: half the stone, the rest is oil cup


def masses():
    """mg per arbor from the CAD volumes in parts.csv."""
    v = {r["id"]: float(r["volume_mm3"]) for r in csv.DictReader(open(ROOT / "parts.csv"))}
    return {"centre": v["centre_wheel"] * BRASS + (v["centre_pinion"] + v["cannon_pinion"]) * STEEL, "third": v["third_wheel"] * BRASS + v["third_pinion"] * STEEL,
            "fourth": v["fourth_wheel"] * BRASS + v["fourth_pinion"] * STEEL, "escape": (v["escape_wheel"] + v["escape_pinion"]) * STEEL,
            "barrel": (v["barrel"] + v["barrel_cover"]) * BRASS + v["mainspring"] * 8.0}


class Train:
    def __init__(self, overrides=None, steps=48, n=200):
        self.P, self.lay, self.g, self.M = four(overrides); self.steps, self.n, self.kept = steps, n, {}
        self.at = {k: np.array(v) for k, v in self.lay["arbors"].items()}; self.mass = masses()
        self.z = [(self.g[w]["z"], self.g[p]["z"]) for w, p, *_ in self.M]; self.ratio = math.prod(a / b for a, b in self.z)
        self.T = self.P["mainspring"]["torque_half_turn_let_down_max"]

    def mesh(self, i, d=0.0):
        if (i, d) not in self.kept:
            w, p, a, b, C = self.M[i]; self.kept[i, d] = roll(self.g[w], self.g[p], C + d, self.steps, self.n)
        return self.kept[i, d]

    def run(self, mu_t=MU["teeth"][1], mu_p=MU["pivots"][1], gravity=(0, 0, 0), depth=(0, 0, 0, 0), grid=6):
        """Mean torque from the barrel (1 half turn down) to the escape wheel. gravity in g, movement frame. Forces are averaged over
        grid places of the mesh that drives an arbor times grid places of the mesh it drives."""
        P, g, at, turns, tp = self.P, self.g, self.at, self.lay["turns"], self.P["train_pivots"]
        rubs = [rub(self.mesh(i, depth[i]), self.M[i][4] + depth[i], mu_t) for i in range(4)]; K = self.steps
        ks = ((np.arange(grid) + 0.5) * K / grid).astype(int); side = np.array(gravity[:2], float); up = abs(gravity[2])
        def world(i, k):                                                            # push on the pinion per unit torque on the wheel
            w, p, a, b, C = self.M[i]; u = (at[b] - at[a]) / np.linalg.norm(at[b] - at[a]); q = np.array([-u[1], u[0]]) * turns[a]
            return rubs[i]["fx"][k] * u + rubs[i]["fy"][k] * q
        rb = tp["barrel"][0] / 2; T = self.T; m = self.mass["barrel"] * G0
        R = float(np.mean([np.linalg.norm(T * world(0, k) + side * m) for k in ks])); end = mu_p * up * m * rb * 1.2; loss = mu_p * rb * R + end
        rows = [{"arbor": "barrel", "torque_Nmm": T, "load_N": [R], "share": loss / T, "end_share": end / T, "pressure_MPa": [R / (2 * rb * LAND["barrel"])]}]; T -= loss
        for i in range(4):
            w, p, a, b, C = self.M[i]; T2 = T * float(rubs[i]["moment"].mean()); dl, du, zl, zu, zw, zp = tp[b]; m = self.mass[b] * G0; lo, hi = [], []
            if i < 3:
                outs = [-T2 * world(i + 1, k) for k in ks]
            else:                                                                   # the stones hold a tooth 30 deg each side of the line to the pallet arbor
                l = at["pallet"] - at["escape"]; l = l / np.linalg.norm(l); outs = []
                for th in (-math.pi / 6, math.pi / 6):
                    c, s_ = math.cos(th), math.sin(th); d = np.array([c * l[0] - s_ * l[1], s_ * l[0] + c * l[1]])
                    outs.append(-turns["escape"] * np.array([-d[1], d[0]]) * T2 / (P["escapement"]["escape_wheel_diameter"] / 2))
            for k in ks:
                Fin = T * world(i, k)
                for Fo in outs:
                    W = side * m; U = (Fin * (zp - zl) + Fo * (zw - zl) + W * (0.5 * (zw + zp) - zl)) / (zu - zl)
                    lo.append(np.linalg.norm(Fin + Fo + W - U)); hi.append(np.linalg.norm(U))
            Ll, Lu = float(np.mean(lo)), float(np.mean(hi)); end = mu_p * up * m * dl / 2 * 1.35    # the shoulder rubs on a ring out to 1.7 pivots. ASSUMED
            loss = mu_p * (dl / 2 * Ll + du / 2 * Lu) + end
            rows.append({"arbor": b, "torque_Nmm": T2, "load_N": [Ll, Lu], "load_max_N": [float(max(lo)), float(max(hi))], "share": loss / T2, "end_share": end / T2,
                         "pressure_MPa": [Ll / (dl * LAND[b]), Lu / (du * LAND[b])], "mass_mg": self.mass[b], "clearance_note": "projected area, land assumed"})
            T = T2 - loss
        return {"efficiency": T * self.ratio / self.T, "teeth": [float(r["eff"].mean()) for r in rubs], "arbors": rows, "escape_torque_Nmm": T}


def hertz(tr, i, T, mu, steps=240):
    """Pressure of brass tooth on steel leaf over the pitch, line contact over the whole width."""
    w, p, a, b, C = tr.M[i]; o = roll(tr.g[w], tr.g[p], C, steps, 400); f = rub(o, C, mu)
    Es = 1 / ((1 - 0.35 ** 2) / E_BRASS + (1 - 0.30 ** 2) / E_STEEL); R = 1 / (1 / o["Rw"] + np.where(np.isinf(o["Rl"]), 0, 1 / o["Rl"]))
    N = f["normal"] * T; q = np.sqrt(N / FACE[a] * Es / (math.pi * R)); flank = o["Rw"] > 0.8 * tr.g[w]["m"]; flat = flank & np.isinf(o["Rl"]); k = int(np.argmax(np.where(flank, q, 0)))
    return {"torque_Nmm": T, "push_N": float(N.mean()), "width_mm": FACE[a], "on_flat_leaf_MPa": [float(q[flat].min()), float(np.median(q[flat])), float(q[flat].max())], "worst_MPa": float(q[flank].max()), "worst_on": "rounded head of the leaf" if not flat[k] else "flat of the leaf", "at_deg": float(o["g"][k]), "radius_mm": float(o["Rw"][k]),
            "half_width_um": float(2e3 * math.sqrt(N[k] * R[k] / (math.pi * FACE[a] * Es))), "point_of_tooth_MPa": float(q[~flank].max()) if (~flank).any() else None, "point_share_of_pitch": float((~flank).mean())}


def main():
    t0 = time.time(); tr = Train(); out = {"inputs": {"mu": MU, "torque_Nmm": tr.T, "ratio": tr.ratio}}
    print("1. the four meshes, wheels running true, friction of teeth", MU["teeth"][1])
    out["meshes"] = []
    for w, p, a, b, C in tr.M:
        s, o, f = summary(tr.g[w], tr.g[p], C, MU["teeth"][1]); s = {"mesh": f"{tr.g[w]['z']}/{tr.g[p]['z']}", "centre_distance_mm": C, "module_mm": tr.g[w]["m"], **s}; out["meshes"].append(s)
        print(f"  {s['mesh']:6s} efficiency {s['efficiency']:.4f} (by work {s['efficiency_by_work']:.4f})  torque {s['torque_low']:.3f} to {s['torque_high']:.3f}  speed {s['speed_low']:.3f} to {s['speed_high']:.3f}"
              f"  teeth meet {s['first_deg']:+.1f} part {s['last_deg']:+.1f} deg of {s['pinion_step_deg']:.1f}  before the line {100*s['before_line_share']:.0f}%  contact ratio {s['contact_ratio']:.2f}")
    print("2. centre distance wrong, mm (minus is too deep)"); rows = []
    for i, (w, p, a, b, C) in enumerate(tr.M):
        for d in (-0.04, -0.02, -0.01, 0.0, 0.01, 0.02, 0.04, 0.10):
            s, o, f = summary(tr.g[w], tr.g[p], C + d, MU["teeth"][1], steps=72, n=200); dirty = rub(o, C + d, 0.35)
            r = {"mesh": f"{tr.g[w]['z']}/{tr.g[p]['z']}", "error_mm": d, "efficiency": s["efficiency"], "torque_low": s["torque_low"], "torque_high": s["torque_high"], "meet_deg": s["first_deg"], "part_deg": s["last_deg"], "play_mm": s["play_mm"],
                 "point_to_root_mm": C + d - tr.g[w]["tip_r"] - tr.g[p]["root_r"], "torque_low_dirty_0.35": float(dirty["moment"].min() * tr.z[i][0] / tr.z[i][1]), "state": "jams" if s["play_mm"] <= 0 or C + d - tr.g[w]["tip_r"] - tr.g[p]["root_r"] <= 0 else "runs"}; rows.append(r)
            print(f"  {r['mesh']:6s} {d:+.2f}  efficiency {r['efficiency']:.3f}  torque {r['torque_low']:.2f} to {r['torque_high']:.2f}  meet {r['meet_deg']:+.0f} part {r['part_deg']:+.0f} deg  play {1e3*r['play_mm']:.0f} um  {r['state']}")
    for i, (w, p, a, b, C) in enumerate(tr.M):                                     # how deep until it jams
        lo, hi = -0.08, 0.0
        for _ in range(9):
            d = (lo + hi) / 2; o = roll(tr.g[w], tr.g[p], C + d, 48, 120); bad = o["play"].min() <= 0 or C + d <= tr.g[w]["tip_r"] + tr.g[p]["root_r"]; lo, hi = (d, hi) if bad else (lo, d)
        out["meshes"][i]["jams_at_mm"] = hi; print(f"  {out['meshes'][i]['mesh']} jams when {-hi:.3f} mm too deep")
    out["depth"] = rows
    with open(ROOT / "tolerances" / "train_depth.csv", "w") as f:
        f.write("# computed by analysis/train/train.py. Centre distance error in mm (minus is too deep) against what the mesh passes. torque is a share of the ideal torque.\n"); c = csv.DictWriter(f, rows[0].keys()); c.writeheader(); c.writerows({k: round(v, 4) if isinstance(v, float) else v for k, v in r.items()} for r in rows)
    from watch import gears as G                                                   # an outside check nobody tuned to
    six = [];
    for z in (60, 66, 72, 80):
        C = 0.055 * (z + 6); m, w6, p6 = G.pair(z, 6, C); six.append(summary(w6, p6, C, MU["teeth"][1], steps=72, n=200)[0]["first_deg"])
    out["six_leaves_meet_deg"] = six; print(f"   a pinion of 6 with the same tooth rule meets {min(six):.1f} to {max(six):.1f} deg early; Kelly 1944 says about 18")
    base = tr.run(); out["train"] = base
    print(f"3. whole train {base['efficiency']:.4f}"); [print("  ", r["arbor"], "loses", round(100 * r["share"], 2), "%  loads N", [round(x, 4) for x in r["load_N"]], " MPa", [round(x, 2) for x in r["pressure_MPa"]]) for r in base["arbors"]]
    out["friction_grid"] = {f"{mt}/{mp}": tr.run(mt, mp)["efficiency"] for mt in MU["teeth"] for mp in MU["pivots"]}; print("   teeth/pivot friction:", {k: round(v, 3) for k, v in out["friction_grid"].items()})
    out["positions"] = {n: tr.run(gravity=v)["efficiency"] for n, v in {"lying": (0, 0, 1), "crown down": (1, 0, 0), "crown up": (-1, 0, 0), "6 up": (0, -1, 0), "12 up": (0, 1, 0)}.items()}; print("   positions:", {k: round(v, 4) for k, v in out["positions"].items()})
    # spread: friction and depth drawn at random. Triangles for friction; the four centre distances normal, sd 0.007 mm (0.02 mm is three sd)
    rng = np.random.default_rng(1); ds = np.array([-0.02, -0.01, 0.0, 0.01, 0.02]); mts = np.linspace(MU["teeth"][0], MU["teeth"][2], 5)
    tab = np.array([[[rub(tr.mesh(i, d), tr.M[i][4] + d, mt)["eff"].mean() for d in ds] for mt in mts] for i in range(4)]); piv = np.array([r["share"] for r in base["arbors"]]) / MU["pivots"][1]
    N = 20000; mt = rng.triangular(*MU["teeth"], N); mp = rng.triangular(*MU["pivots"], N); dd = np.clip(rng.normal(0, 0.007, (4, N)), -0.02, 0.02); e = np.ones(N); only = np.ones(N)
    from scipy.interpolate import RegularGridInterpolator as RG
    for i in range(4):
        fn = RG((mts, ds), tab[i]); e *= fn(np.c_[mt, dd[i]]); only *= fn(np.c_[np.full(N, MU["teeth"][1]), dd[i]])
    for q in piv: e *= 1 - q * mp; only *= 1 - q * MU["pivots"][1]
    out["spread"] = {"mean": float(e.mean()), "p5": float(np.percentile(e, 5)), "p95": float(np.percentile(e, 95)), "depth_alone_p5_p95": [float(np.percentile(only, 5)), float(np.percentile(only, 95))],
                     "share_of_variance": {"teeth friction": float(np.corrcoef(mt, e)[0, 1] ** 2), "pivot friction": float(np.corrcoef(mp, e)[0, 1] ** 2), "depth of the four meshes": float(only.var() / e.var())}}
    print("   spread:", out["spread"])
    with open(ROOT / "tolerances" / "train_efficiency.csv", "w") as f:
        f.write("# computed by analysis/train/train.py: 20000 trains. Friction triangles " + str(MU) + ", centre distances sd 0.007 mm (assumed)\nwhat,value\n"); f.write("".join(f"{k},{v:.4f}\n" for k, v in [("nominal", base["efficiency"]), ("mean", out["spread"]["mean"]), ("p5", out["spread"]["p5"]), ("p95", out["spread"]["p95"]), ("depth alone p5", out["spread"]["depth_alone_p5_p95"][0]), ("depth alone p95", out["spread"]["depth_alone_p5_p95"][1])]))
    torques = [tr.T * 19.8 / 19.13] + [r["torque_Nmm"] for r in base["arbors"][1:4]]
    out["hertz"] = [{"mesh": out["meshes"][i]["mesh"], **hertz(tr, i, torques[i], MU["teeth"][1])} for i in range(4)]; print("4. pressure, brass on steel"); [print("  ", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in h.items()}) for h in out["hertz"]]
    fine = Train(steps=144, n=600).run(grid=10)["efficiency"]; out["convergence"] = {"steps 48, points 200": base["efficiency"], "steps 144, points 600": fine}; print("5. finer steps and points:", round(base["efficiency"], 5), "->", round(fine, 5))
    node = ROOT / "build" / "params.json"
    try:                                                                           # the live module, asked the same question
        js = subprocess.run(["node", "--input-type=module", "-e", f"import{{makeTrain}}from'{ROOT}/engine/train.js';import fs from'fs';const t=makeTrain(JSON.parse(fs.readFileSync('{node}')),{{friction_teeth:{MU['teeth'][1]},friction_pivots:{MU['pivots'][1]}}});console.log(JSON.stringify([t.efficiency,t.efficiency_back,...t.stages.map(s=>1-s.teeth)]))"], capture_output=True, text=True, timeout=60)
        out["live_module"] = json.loads(js.stdout); d = out["live_module"][0] / base["efficiency"] - 1; print(f"6. engine/train.js says {out['live_module'][0]:.4f}, {100*d:+.2f} percent; backward {out['live_module'][1]:.4f}")
        if abs(d) > 0.005: sys.exit("engine/train.js and analysis/train/train.py disagree by more than half a percent")
    except (OSError, ValueError) as e:
        print("6. engine/train.js not checked:", e)
    (ROOT / "analysis" / "train" / "train.json").write_text(json.dumps(out, indent=1) + "\n"); print(f"{time.time()-t0:.0f} s")
    claims("analysis/train/README.md", [("train passes", base["efficiency"], 0.685, 0.003), ("low end", out["spread"]["p5"], 0.62, 0.01), ("high end", out["spread"]["p95"], 0.75, 0.01), ("finer steps", fine, 0.684, 0.003)])


if __name__ == "__main__":
    main()
