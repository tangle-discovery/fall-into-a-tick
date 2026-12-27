"""How hard is an arm to push through air? A bar 0.65 wide (in the plane of the balance) and 0.30 high, moving sideways 0.79 mm over the plate, open above.
    python analysis/air/arm_drag.py      writes analysis/air/arm_drag.json
Flow past the bar in its own frame, lattice Boltzmann, two dimensions, bounce back halfway between points. The floor moves with the stream. The answer is
the drag number on the bar's height, held against White's 1 + 10 Re^(-2/3) for a round bar, which air.py uses; air.py's arm_factor is their ratio."""
import json, sys
from pathlib import Path
import numpy as np
from numba import njit
E = np.array([[0, 0], [1, 0], [0, 1], [-1, 0], [0, -1], [1, 1], [-1, 1], [-1, -1], [1, -1]]); WT = np.array([4 / 9] + [1 / 9] * 4 + [1 / 36] * 4); OPP = np.array([0, 3, 4, 1, 2, 7, 8, 5, 6])

@njit(cache=True)
def run(nx, ny, bar, U, tau, steps, tol, E, WT, OPP):
    f = np.zeros((9, nx, ny)); g = np.zeros_like(f); x0, x1, y0, y1 = bar
    eq = np.zeros(9)
    for i in range(9): eq[i] = WT[i] * (1 + 3 * E[i, 0] * U + 4.5 * (E[i, 0] * U) ** 2 - 1.5 * U * U); f[i] = eq[i]
    op, om = 1 / tau, 1 / (0.5 + 0.25 / (tau - 0.5) * 3 / 4)      # two relaxation times, wall stays halfway (magic 3/16)
    last, F = 0.0, 0.0
    for t in range(steps):
        for x in range(nx):
            for y in range(ny):
                if x0 <= x < x1 and y0 <= y < y1: continue
                r = 0.0; u = 0.0; v = 0.0
                for i in range(9): q = f[i, x, y]; r += q; u += q * E[i, 0]; v += q * E[i, 1]
                u /= r; v /= r; s = 1.5 * (u * u + v * v)
                for i in range(9):
                    k = OPP[i]; c = 3 * (E[i, 0] * u + E[i, 1] * v); ep = r * WT[i] * (1 + 0.5 * c * c - s); em = r * WT[i] * c; fp = 0.5 * (f[i, x, y] + f[k, x, y]); fm = 0.5 * (f[i, x, y] - f[k, x, y])
                    g[i, x, y] = f[i, x, y] - op * (fp - ep) - om * (fm - em)
        F = 0.0
        for x in range(nx):
            for y in range(ny):
                if x0 <= x < x1 and y0 <= y < y1: continue
                for i in range(9):
                    a, b = x - E[i, 0], y - E[i, 1]
                    if b < 0 or b >= ny: f[i, x, y] = g[OPP[i], x, y] + 6 * WT[i] * E[i, 0] * U                      # floor and lid go with the stream
                    elif a < 0 or a >= nx: f[i, x, y] = eq[i] if a < 0 else g[i, nx - 1, b]
                    elif x0 <= a < x1 and y0 <= b < y1: f[i, x, y] = g[OPP[i], x, y]; F += -2 * E[i, 0] * g[OPP[i], x, y]
                    else: f[i, x, y] = g[i, a, b]
        if t % 1000 == 999:
            if abs(F - last) < tol * abs(F): break
            last = F
    return F, t

if __name__ == "__main__":
    rows = []
    for D, Re in ((10, 8.0), (20, 8.0), (10, 1.5), (10, 4.0), (10, 14.0)):
        U = 0.04 * min(1, Re / 4 + 0.2); nu = U * D / Re; W = round(D * 0.65 / 0.30); gap = round(D * 0.79 / 0.30); nx, ny = 14 * D + W + 22 * D, gap + D + 14 * D; x0 = 14 * D
        F, t = run(nx, ny, np.array([x0, x0 + W, gap, gap + D]), U, 3 * nu + 0.5, 60000, 2e-4, E, WT, OPP); cd = F / (0.5 * U * U * D); w = 1 + 10 * Re ** (-2 / 3)
        rows.append(dict(points_over_height=D, Re=Re, drag_number=round(cd, 3), round_bar=round(w, 3), ratio=round(cd / w, 3), steps=t)); print(rows[-1], flush=True)
    (Path(__file__).parent / "arm_drag.json").write_text(json.dumps(rows, indent=0) + "\n")
