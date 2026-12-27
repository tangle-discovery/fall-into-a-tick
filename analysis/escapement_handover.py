"""How loud is the moment when the push passes from the stone's slope to the tooth's slope?

    python analysis/escapement_handover.py        writes validation/escapement_handover.json

During the lift the tooth's toe first slides along the slope of the stone; then the stone's far corner slides along the slope of the tooth.
Where the two slopes are not parallel at that instant the wheel has to change speed at a stroke, loses the stone for a tenth of a
millisecond and lands on it again. How far from parallel they are hangs on one length, how much higher the heel stands than the toe
(escapement.tooth_rise), read off ETA's drawing as 0.0996 mm, good to about 0.015. So that length is swept here.
"""
import json, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from watch import escapement_geometry as EG, params as WP

rows = []
for rise in (0.08, 0.09, 0.0996, 0.11, 0.12, 0.13):
    G = EG.build(WP.load({"escapement.tooth_rise": rise}))
    with tempfile.NamedTemporaryFile("w", suffix=".json") as f:
        json.dump(G, f); f.flush()
        r = json.loads(subprocess.run(["node", str(ROOT / "analysis/escapement_handover.mjs"), f.name], capture_output=True, text=True, check=True).stdout)
    row = dict(tooth_rise_mm=rise, true_swing_deg=round(r["amplitude_deg"], 1), machine_deg=round(r["machine_deg"], 1))
    for b in r["beats"]:
        land = max(b["knocks"], key=lambda k: k["energy_nJ"])
        mid = [k for k in b["knocks"] if 4 < k["t_ms"] < land["t_ms"] - 0.7 and k["kind"] == "tooth_strikes"]
        m = max(mid, key=lambda k: k["energy_nJ"], default=None)
        row[b["stone"]] = dict(handover_ms=m and round(m["t_ms"], 2), handover_nJ=m and round(m["energy_nJ"], 1), landing_ms=round(land["t_ms"], 2), landing_nJ=round(land["energy_nJ"], 1),
                               handover_height_of_landing=m and round((m["energy_nJ"] / land["energy_nJ"]) ** 0.5, 2))
    rows.append(row); print(row, flush=True)
(ROOT / "validation/escapement_handover.json").write_text(json.dumps(dict(
    about="knock at the handover from stone slope to tooth slope against the rise of the tooth, computed by the live engine; heights are square roots of energy ratios, not microphone readings",
    held_against="recording W02 is quiet from 6.2 to 9.3 ms after the first noise, validation/REPORT.md", rows=rows), indent=1) + "\n")
