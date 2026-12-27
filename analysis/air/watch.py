"""(b) The watch: the balance swinging at 2.5 Hz between plate, bridges, wheels and cock, the case back 0.5 mm over the movement (assumed).
    python analysis/air/watch.py [grid mm] [step s] [directions] [swings]      writes analysis/air/watch_<grid>_<step>.json
The plain swirl in all 24 directions, the whole flow in four, three periods from rest, the last one counted."""
import json, sys, time
import numpy as np
import walls
from air import ROOT, Section
h, dt = float(sys.argv[1]) if len(sys.argv) > 1 else 0.05, float(sys.argv[2]) if len(sys.argv) > 2 else 2e-4
whole = [int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else [60, 330, 135, 240]
SWINGS = [int(x) for x in sys.argv[4].split(",")] if len(sys.argv) > 4 else [300, 150]
PLAIN = [300, 150]
if __name__ == "__main__":
    top = json.loads((ROOT / "build/geometry.json").read_text())["layout"]["top_z"] + 0.5
    d = walls.fine("watch"); new = lambda k, **o: (lambda q: Section(q[0], h=h, top=top, marks_r=q[1], marks_z=q[2], **o))(walls.section(d, k))
    out = ROOT / f"analysis/air/watch_{h:g}_{dt:g}.json"
    rows = {r["theta"]: r for r in json.loads(out.read_text())} if out.exists() else {}                 # carries on where it was stopped
    def keep(row): rows[row["theta"]] = row; print({x: ["%.3e" % z for z in y] if x != "theta" else y for x, y in row.items()}, f"cpu {time.process_time():.0f}", flush=True); out.write_text(json.dumps(sorted(rows.values(), key=lambda r: r["theta"]), indent=0) + "\n")
    for th in d["theta"] if len(sys.argv) < 4 else whole:
        if th in rows: continue
        row = dict(theta=th)
        for deg in PLAIN: q = new(d["theta"].index(th)).still(np.radians(deg) * 2 * np.pi * 2.5, 2.5); row[f"plain_{deg}"] = [q["ring"], q["arms"], q["carried"]]
        keep(row)
    for th in whole:
        row = rows[th]
        for deg in SWINGS:
            if f"whole_{deg}" not in row: p = new(d["theta"].index(th)).swing(np.radians(deg), dt=dt); row[f"whole_{deg}"] = [p[-1]["ring"], p[-1]["arms"], p[-1]["carried"]]; row[f"before_{deg}"] = [p[-2]["ring"], p[-2]["arms"], p[-2]["carried"]]
        keep(row)
