"""Puts the solved air together: the bench against the measured run-down, the watch as two constants for the engine.
    python analysis/air/results.py       reads bench_*.json, watch_*.json; writes results.json and bench.png
The whole flow is solved in four directions, the plain swirl in all 24. In between: plain swirl of that direction, times how much more the whole flow took in
the solved direction of the same kind (under the cock, over the floor of the plate, over a hole in it)."""
import csv, json, subprocess
import numpy as np
import walls
from air import ROOT, I_BALANCE
HERE, G = ROOT / "analysis/air", 9.80665
FAST = json.loads(subprocess.check_output(["node", "--input-type=module", "-e", "import fs from 'node:fs'; import {makePositions} from './engine/positions.js'; const P=JSON.parse(fs.readFileSync('build/params.json')); const f=makePositions(P).fast; console.log(JSON.stringify({rub:f.end_Nm_per_N*P.balance.mass*1e-6*9.80665, oil:f.viscous}))"], cwd=ROOT))

def kind(d, k):
    """what the ring runs past: under the cock, over the floor of the plate, or over a hole in it"""
    solid = walls.section(d, k)[0]; look = lambda z: bool(solid(*np.meshgrid(np.linspace(6.5, 7.0, 11), z, indexing="ij")).any(0).any())
    return "cock" if look(np.linspace(0.55, 1.2, 27)) else "floor" if look(np.linspace(-1.1, -0.2, 27)) else "hole"

def gather(which, name, keys):
    """-> per key: mean over all directions of ring and arms, and the same for the plain swirl"""
    rows = {r["theta"]: r for r in json.loads((HERE / name).read_text())}; d = walls.fine(which); out, kinds = {}, {t: kind(d, k) for k, t in enumerate(d["theta"])}
    if len(rows) < 24: raise SystemExit(f"{name}: only {len(rows)} directions so far")
    for k in keys:
        more = {}
        for c in set(kinds.values()):
            f = [np.array(r[f"whole_{k}"][:2]) / np.array(r[f"plain_{k}"][:2]) for t, r in rows.items() if f"whole_{k}" in r and kinds[t] == c]
            if not f: raise SystemExit(f"{name}: no whole flow yet for a direction of the kind {c}")
            more[c] = np.mean(f, 0)
        P = np.array([rows[t][f"plain_{k}"][:2] for t in rows]); W = np.array([rows[t][f"plain_{k}"][:2] * more[kinds[t]] for t in rows]); out[k] = dict(plain=P.mean(0).tolist(), whole=W.mean(0).tolist(), whole_over_plain={c: f.tolist() for c, f in more.items()})
        if len(rows[60][f"plain_{k}"]) > 2: out[k]["carried"] = float(np.mean([r[f"plain_{k}"][2] for r in rows.values()]))
    return out, {c: round(list(kinds.values()).count(c) / len(kinds), 3) for c in more}

def bench():
    q, share = gather("bench", "bench_0.05_0.0002.json", [100, 40, 12]); w = np.array([100.0, 40, 12]); out = dict(share=share, torque_Nm=q)
    air = {k: np.array([sum(q[int(x)][k]) for x in w]) for k in ("plain", "whole")}
    law = {k: np.linalg.lstsq(np.c_[w, w * w] / v[:, None], np.ones(3), rcond=None)[0] for k, v in air.items()}      # least relative error
    meas = np.array([[float(x) for x in r[:3]] for r in csv.reader(l for l in open(ROOT / "validation/outside/spin_down_6497.csv") if l[0].isdigit())])
    order = np.argsort(meas[:, 1]); at = lambda v: float(np.interp(v, meas[order, 1], meas[order, 2])); tm = lambda v: float(np.interp(v, meas[order, 1], meas[order, 0])); speeds = (100, 80, 60, 40, 20, 10)
    out["measured"] = dict(brake_at={str(v): at(v) for v in speeds}, seconds_100_to_0=float(meas[:, 0].max() - tm(100)), seconds_100_to_20=tm(20) - tm(100))
    for k, (l, s) in law.items():
        brake = lambda x: (FAST["rub"] + (l + FAST["oil"]) * x + s * x * x) / I_BALANCE
        x = np.linspace(0, 100, 4001); t = np.r_[0, np.cumsum((1 / brake(x[1:]) + 1 / brake(x[:-1])) / 2 * np.diff(x))]
        out[k] = dict(linear=l, square=s, brake_at={str(v): float(brake(v)) for v in speeds}, seconds_100_to_0=float(t[-1]), seconds_100_to_20=float(t[-1] - np.interp(20, x, t)))
    return out

def watch():
    q, share = gather("watch", "watch_0.05_0.0004.json", [300, 150]); V = 8 / (3 * np.pi) * np.radians([300.0, 150]) * 5 * np.pi; rows = {}
    for part, i in (("ring", 0), ("arms", 1)): c = np.array([q[k]["whole"][i] for k in (300, 150)]); s = (c[0] - c[1]) / (V[0] - V[1]); rows[part] = dict(linear=c[1] - s * V[1], square=s)
    ring = np.mean([q[k]["whole"][0] for k in (300, 150)])                # it hardly changes with the swing (1 percent, the wrong way for a square law), so one number
    return dict(share=share, drag_Nms=q, fit=rows, rows_for_movement_yaml=dict(rim_drag=float(ring), arm_drag=rows["arms"]["linear"], drag_square=rows["arms"]["square"], carried_mg_cm2=q[300]["carried"] * 1e10))

def main():
    out = dict(pivot_end_Nm=FAST["rub"], pivot_oil_Nms=FAST["oil"])
    for name, f in (("watch", watch), ("bench", bench)):
        try: out[name] = f()
        except SystemExit as e: print(e)
    (HERE / "results.json").write_text(json.dumps(out, indent=1) + "\n"); print(json.dumps(out, indent=1))

if __name__ == "__main__": main()
