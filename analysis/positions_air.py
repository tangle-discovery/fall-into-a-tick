"""SUPERSEDED by analysis/air (its README says how), whose numbers are the `air` rows of movement.yaml. Kept because edge.md and the regleur page were first run on it.
Air on the balance rim, solved in the real cross-section. Run: python analysis/positions_air.py
Swinging swirl flow, small steps: (d2/dr2 + (1/r) d/dr - 1/r2 + d2/dz2) v = i w rho/mu v, rim at v = Omega r, walls at 0. Finite differences.
Gives the drag of the rim per rad/s and the air that swings with it, to set `rim_gap` in engine/positions.js, which uses a round bar in a tube.
What lies above the rim differs round the circle: open air under the glass or back, or the cock. Both are solved.
"""
import json, pathlib, sys
import numpy as np
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve
P = json.loads((pathlib.Path(__file__).resolve().parent.parent / 'build' / 'params.json').read_text()); S = {}
for k, v in P.items():
    if isinstance(v, dict) and 'balance_rim_height' in v: S = v
zb, hr, floor, R = S['balance_rim_bottom'], S['balance_rim_height'], S['balance_seat'], P['balance']['outer_diameter'] / 2
mu, rho, w = 1.813e-5, 1.204, 2 * np.pi * P['beat']['beats_per_hour'] / 7200; wr, wall = 0.62, 7.48 * P['size']['casing_diameter'] / 36.6
def solve(top, h, side_top):
    """top: height of what is above, mm; the sink's side wall reaches up to side_top, open air beyond it"""
    r = np.arange(3.5, 9.0 + h / 2, h); z = np.arange(floor, top + h / 2, h); nr, nz = len(r), len(z); A = lil_matrix((nr * nz, nr * nz), dtype=complex); b = np.zeros(nr * nz, complex); q = lambda i, j: i * nz + j; e = 1e-9
    rim = lambda i, j: R - wr - e < r[i] < R + e and zb - e < z[j] < zb + hr + e
    solid = lambda i, j: j == 0 or j == nz - 1 or i == nr - 1 or (r[i] > wall - e and z[j] < side_top + e)
    for i in range(nr):
        for j in range(nz):
            k = q(i, j)
            if rim(i, j): A[k, k] = 1; b[k] = r[i]
            elif solid(i, j): A[k, k] = 1
            elif i == 0: A[k, k] = 1; A[k, q(1, j)] = -1
            else:
                A[k, k] = -4 / h ** 2 - 1 / r[i] ** 2 - 1j * w * rho / mu * 1e-6
                A[k, q(i + 1, j)] = 1 / h ** 2 + 1 / (2 * h * r[i]); A[k, q(i - 1, j)] = 1 / h ** 2 - 1 / (2 * h * r[i]); A[k, q(i, j + 1)] = A[k, q(i, j - 1)] = 1 / h ** 2
    v = spsolve(A.tocsr(), b).reshape(nr, nz)
    # power put into the air by the rim: torque = - int r^2 mu d(v/r)/dn dA. By energy: sum over the fluid of v* times the residual on the rim
    T = 0
    for i in range(nr):
        for j in range(nz):
            if rim(i, j):
                for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    a, c = i + di, j + dj
                    if not rim(a, c): rm = (r[i] + r[a]) / 2; T += 2 * np.pi * rm * rm * mu * (v[i, j] / r[i] - v[a, c] / r[a]) * (rm if di else r[i]) * (1e-9)
    return T.real, T.imag / w
out = {}
for name, top, side in (('open air above', 1.55, 0.0), ('under the cock', 0.60, 0.0), ('beside a bridge, open above', 1.55, 1.0)):
    out[name] = [solve(top, h, side) for h in (0.05, 0.025)]
    print(f'{name:30s} drag {out[name][0][0]:.3e} -> {out[name][1][0]:.3e} N m s   swinging air {out[name][1][1]:.2e} kg m2')
mean = 0.45 * out['open air above'][1][0] + 0.30 * out['under the cock'][1][0] + 0.25 * out['beside a bridge, open above'][1][0]
print(f'round the circle, shares 45/30/25 by eye from the photograph (assumed): {mean:.3e} N m s')
