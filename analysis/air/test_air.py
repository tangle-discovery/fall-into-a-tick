"""python analysis/air/test_air.py : the solver against flows with known answers."""
import numpy as np
from air import Section, MU, RHO
none = lambda r, z: np.zeros_like(r, bool); nu = MU / RHO; bad = 0
def ok(name, got, want, tol):
    global bad
    good = abs(got / want - 1) < tol; bad += not good; print(("ok   " if good else "MISS ") + f"{name}: {got:.4g} against {want:.4g}  ({(got/want-1)*100:+.1f} %)")
# 1. a tall drum in a tall tube: twist = 4 pi mu L Om a2 b2/(b2-a2). Ring of full height, closed inside
ring = dict(zb=-2.15, h=6.0, w=5.0, Ro=7.0, arm=0.3, hub=2.0, arms=3)
s = Section(lambda r, z: r > 7.5, ring=ring, top=3.85, rout=8, h=0.05, arms=False); q = s.still(1.0); a, b, L = 7e-3, 7.5e-3, 6e-3
g = 4 * np.pi * MU * L * a * a * b * b / (b * b - a * a)                        # and the two lids cost a little, so compare the middle only
F = 2 * np.pi * MU * (s.gr[1:-1] * ((s.rim[:-1] & s.air[1:]) * (1.0 - s.W[1:]))).sum(0); mid = len(F) // 2
ok("drum in a tube, per length", F[mid] / s.dz[mid], g / L, 0.01)
# 2. a disc turning in open air, von Karman: 0.616 (pi/2) rho R4 sqrt(nu) Om^1.5 a side. A disc 0.1 thick, both sides, edge counted
for h in (0.1, 0.05):
    ring = dict(zb=0.0, h=0.1, w=6.6, Ro=7.0, arm=0.05, hub=0.4, arms=3); Om = 400.0
    s = Section(none, ring=ring, floor=-6, top=6.1, rout=18, h=h, arms=False); t, _, T = s.settle(Om, dt=5e-5, longest=1.0, every=0.05)
    # the ideal disc has no edge; White gives the torque of a real disc in the laminar range as Cm = 3.87/sqrt(Re) for two sides, Cm = T/(rho Om2 R5/2)
    ok(f"disc in open air at Re {Om*49e-6/nu:.0f}, grid {h}", t, 3.87 / np.sqrt(Om * 49e-6 / nu) * RHO * Om ** 2 * (7e-3) ** 5 / 2, 0.15)
# 3. a wide disc swinging far from walls: each face loses like a plate, twist per speed = (pi/2) mu R4/ delta ... (1/sqrt2 of |k|)
ring = dict(zb=0.0, h=0.1, w=6.6, Ro=7.0, arm=0.05, hub=0.4, arms=3); f = 250.0; s = Section(none, ring=ring, floor=-2, top=2.1, rout=9, h=0.02, arms=False, throwing=False); q = s.still(1.0, f); d = np.sqrt(2 * nu / (2 * np.pi * f))
print(f"layer {d*1e3:.3f} mm"); ok("small quick swings of a disc", q["ring"], 2 * (np.pi / 2) * MU * (7e-3) ** 4 / d, 0.12)
raise SystemExit(bad > 0)
