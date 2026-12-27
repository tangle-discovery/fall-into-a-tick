"""How much the watch's air (plain swirl, swinging 300 degrees) moves with the grid, with the air itself and with every guess.
    python analysis/air/spread.py      writes analysis/air/spread.json"""
import json
import numpy as np
import walls
from air import ROOT, Section, RING, MU, RHO
T = [0, 60, 120, 180, 240, 330]; CASE = json.loads((ROOT / "build/geometry.json").read_text())["layout"]["top_z"]
def run(h=0.05, back=0.5, freq=2.5, deg=300, **o):
    d = walls.fine("watch"); w = [(lambda q: Section(q[0], h=h, top=CASE + back, marks_r=q[1], marks_z=q[2], **o))(walls.section(d, d["theta"].index(t))).still(np.radians(deg) * 2 * np.pi * freq, freq) for t in T]
    return [float(np.mean([x[k] for x in w])) for k in ("ring", "arms", "carried")]
if __name__ == "__main__":
    out = {}; lift = lambda up: dict(RING, zb=RING["zb"] + up)
    cases = {"as run": {}, "grid 0.1": dict(h=0.1), "grid 0.025": dict(h=0.025), "drag number of an arm x 0.7": dict(arm_factor=0.7), "x 1.4": dict(arm_factor=1.4), "case back 0.2 over the movement": dict(back=0.2), "1.0": dict(back=1.0),
             "rim 0.05 lower": dict(ring=lift(-0.05)), "rim 0.05 higher": dict(ring=lift(0.05)), "8 C": dict(mu=1.754e-5, rho=1.255), "38 C": dict(mu=1.899e-5, rho=1.134), "800 hPa": dict(rho=RHO * 800 / 1013.25), "3 Hz": dict(freq=3.0)}
    for k, o in cases.items(): out[k] = run(**o); print(f"{k:34}", *("%.3e" % x for x in out[k]), "  against as run:", *("%+.1f %%" % (100 * (a / b - 1)) for a, b in zip(out[k], out["as run"])), flush=True); (ROOT / "analysis/air/spread.json").write_text(json.dumps(out, indent=0) + "\n")
