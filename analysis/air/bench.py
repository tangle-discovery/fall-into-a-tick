"""(a) The bench: a bare balance of a real 6497-1 running down with only the plate and the cock round it. Naperkoski 2022, PDF p69 to p78.
    python analysis/air/bench.py [grid mm] [step s] [directions] [speeds]        writes analysis/air/bench_<grid>_<step>.json
Each direction round the staff is solved as if its walls went all the way round, and the twists are averaged. Air above is open to 6 mm (his cover, not
drawn, stood higher). The plain swirl is solved in all 24 directions, the whole flow in four: over solid floor (60, 240), over the pallet window (120),
under the cock (330). Speeds are steady: the run-down takes a minute, the air settles in a second."""
import json, sys, time
import walls
from air import ROOT, Section
h, dt = float(sys.argv[1]) if len(sys.argv) > 1 else 0.05, float(sys.argv[2]) if len(sys.argv) > 2 else 2e-4
whole = [int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else [60, 330, 240, 120]
SPEEDS = [float(x) for x in sys.argv[4].split(",")] if len(sys.argv) > 4 else [100.0, 40.0, 12.0]
if __name__ == "__main__":
    d = walls.fine("bench"); new = lambda k: (lambda q: Section(q[0], h=h, marks_r=q[1], marks_z=q[2]))(walls.section(d, k))
    out = ROOT / f"analysis/air/bench_{h:g}_{dt:g}.json"
    rows = {r["theta"]: r for r in json.loads(out.read_text())} if out.exists() else {}                 # carries on where it was stopped
    def keep(row): rows[row["theta"]] = row; print({x: ["%.3e" % z for z in y] if x != "theta" else y for x, y in row.items()}, f"cpu {time.process_time():.0f}", flush=True); out.write_text(json.dumps(sorted(rows.values(), key=lambda r: r["theta"]), indent=0) + "\n")
    for th in d["theta"] if len(sys.argv) < 4 else whole:
        if th in rows: continue
        row = dict(theta=th)
        for Om in SPEEDS: q = new(d["theta"].index(th)).still(Om); row[f"plain_{Om:.0f}"] = [q["ring"] * Om, q["arms"] * Om]
        keep(row)
    for th in whole:
        row = rows[th]
        for Om in SPEEDS:
            if f"whole_{Om:.0f}" not in row: row[f"whole_{Om:.0f}"] = list(new(d["theta"].index(th)).settle(Om, dt=dt, longest=1.0)); keep(row)
