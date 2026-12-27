#!/usr/bin/env python3
"""What the 18 screw heads of the drawn balance take from the swing: the air solved with and without them, then the engine told of the extra drag.

    python analysis/air/screws.py           writes screws.json. About a minute of work; the hand sum and the prediction are in screws.md
    python analysis/air/screws.py --keep    keeps the solved air in screws.json and only asks the engine again

The solver is the second code's (analysis/second_code/air2.py): the half plane over the bridges, 45 of 72 directions of the watch. A head is a bar across the stream, like the arms
there: 18 of them push the air at the speed they have relative to air that already goes round. So the shelter they give each other, and take from the rim, comes out of the solve;
the wake of a single head does not, because the push is spread evenly round the circle. Drag number 0.9 (1 + 10 Re^-2/3): within 4 percent of Tritton's 2.926, 2.103 and 1.605.
"""
import json, subprocess, sys, time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "second_code"))
from air2 import WATCH, section
from inputs import raw

A, w = np.radians(329), 5 * np.pi; T = 2 * np.pi / w; H = 0.0775
P = json.loads((HERE.parents[1] / "build/crew/balance.json").read_text())["parts"]
S = next(g for g in raw().values() if "balance_rim_width" in g); foot, height, arm = (S[k]["v"] for k in ("balance_rim_bottom", "balance_rim_height", "balance_arm_thickness"))
SMOOTH, DRAWN = (7.0 - S["balance_rim_width"]["v"], 7.0), (6.50 - 0.535, 6.50)         # balance.py: RIM = 6.50, and the width it solves for the inertia
HEAD = (P["timing_screw_1"]["lo"][2], P["timing_screw_1"]["hi"][2])                    # foot and top of the heads
places = sum(len(p["places"]) for n, p in P.items() if n.startswith(("timing_screw", "mean_time_screw"))); assert places == 18


def drag(rim, heads=0.0):
    """Drag that loses the same as the air does in one swing of 329 deg. heads: factor on their drag number, 0 = no heads."""
    a = section(WATCH["bridges"][1], dict(r1=rim[0], r2=rim[1], z1=foot, z2=foot + height, arm=arm), H)
    if heads:
        for r0, r1, n in ((6.50, 6.59, 12), (6.59, 6.93, 18), (6.93, 7.0, 6)):       # the six mean time screws stand off the rim and reach further out
            q = np.ix_((a.r > r0) & (a.r < r1), (a.z > HEAD[0]) & (a.z < HEAD[1])); a.arm[q] = (HEAD[1] - HEAD[0]) * 1e-3; a.num[q] = 0.9 * n * heads
    x = a.run(lambda t: A * w * np.sin(w * t), 0.75 * T); x = x[x[:, 0] >= 0.25 * T]; f = lambda k: float(np.mean(x[:, k] * x[:, 1]) / ((A * w)**2 / 2))
    return f(2), f(3)


def main():
    t0 = time.time(); R = {"what": "drag in N m s that loses the same as the air in one swing of 329 deg, half plane over the bridges: rim, bars (arms and heads)"}
    old = json.loads((HERE / "screws.json").read_text()) if "--keep" in sys.argv else {}
    for k, v in (("smooth rim, 7.0 mm, as the engine has it", (SMOOTH,)), ("drawn rim, 6.5 mm, no heads", (DRAWN,)), ("drawn rim with 18 heads", (DRAWN, 1.0)),
                 ("heads, drag number x 0.6", (DRAWN, 0.6)), ("heads, drag number x 1.6", (DRAWN, 1.6))):
        R[k] = old.get(k) or drag(*v); print(f"{k:42s} rim {R[k][0]*1e10:.2f}, bars {R[k][1]*1e10:.2f}, together {sum(R[k])*1e10:.2f}e-10   {time.time()-t0:.0f} s", flush=True)
    t = {k: sum(v) for k, v in R.items() if k != "what"}; bare = t["drawn rim, 6.5 mm, no heads"]
    # Two ceilings. The likely one: the gaps between the heads filled solid, that is the smooth rim out to 7.0 in place of the rim at 6.5. The impossible one: each alone in still air, as in screws.md
    u = lambda s: A * w * 6.72e-3 * abs(np.sin(s)); s = (np.arange(400) + .5) * np.pi / 400; V = u(s); Re = V * 0.56e-3 / 1.506e-5
    alone = 18 * np.mean(0.5 * 1.204 * V**3 * 0.56e-3 * 0.445e-3 * 0.9 * (1 + 10 * Re**(-2 / 3))) / ((A * w)**2 / 2)
    R["added"] = dict(low=t["heads, drag number x 0.6"] - bare, heads=t["drawn rim with 18 heads"] - bare, stronger_heads=t["heads, drag number x 1.6"] - bare,
                      gaps_filled_solid=R["smooth rim, 7.0 mm, as the engine has it"][0] - R["drawn rim, 6.5 mm, no heads"][0], each_alone_in_still_air=float(alone),
                      drawn_against_smooth=t["drawn rim with 18 heads"] - t["smooth rim, 7.0 mm, as the engine has it"])
    print("added, N m s: " + ", ".join(f"{k} {v:.2e}" for k, v in R["added"].items()))
    (HERE / "screws.json").write_text(json.dumps(R, indent=1) + "\n"); subprocess.run(["node", str(HERE / "screws.mjs")], check=True)


if __name__ == "__main__":
    main()
