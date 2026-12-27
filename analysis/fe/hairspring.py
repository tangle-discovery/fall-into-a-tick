"""How the hairspring itself rings when a coil is struck: beam elements along the spring as it lies, clamped at collet and stud, held across at the index pins.

    . ~/shop/env.sh; python analysis/fe/hairspring.py        10 s, writes analysis/fe/out/hairspring.json
"""
import json, math, sys
from pathlib import Path
import numpy as np, scipy.sparse as sp
from scipy.sparse.linalg import eigsh
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; P = json.loads((ROOT / "build/params.json").read_text())["hairspring"]
H = json.loads((ROOT / "build/geometry.json").read_text())["hairspring"]; P["thickness"] = H["thickness"]      # the last micrometre is set by the beat


def line(n):
    """Centre line from collet to stud, n points a turn: the shape the engine's own spring takes at rest (build/geometry.json)."""
    c = np.array(H["centreline"]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; q = np.linspace(0, s[-1], int(n * H["turns"]) + 1); return np.c_[np.interp(q, s, c[:, 0]), np.interp(q, s, c[:, 1])]


def modes(n, k=60):
    """3D frame elements, lumped to consistent mass; b across the thickness (in the plane), h the height."""
    X = line(n); t, h = P["thickness"], P["height"]; E = P["young"] * 1e3; nu = .3; Gm = E / 2 / (1 + nu); rho = P["density"] * 1e-9; A = t * h; Iz, Iy = h * t ** 3 / 12, t * h ** 3 / 12; J = h * t ** 3 / 3 * (1 - .63 * t / h); N = len(X); I, Jx, K, M = [], [], [], []
    for i in range(N - 1):
        d = X[i + 1] - X[i]; L = math.hypot(*d); c, s = d / L; k_, m = np.zeros((12, 12)), np.zeros((12, 12))
        def add(ix, k2, m2): k_[np.ix_(ix, ix)] += k2; m[np.ix_(ix, ix)] += m2
        add([0, 6], E * A / L * np.array([[1, -1], [-1, 1]]), rho * A * L / 6 * np.array([[2, 1], [1, 2]])); add([3, 9], Gm * J / L * np.array([[1, -1], [-1, 1]]), rho * (Iy + Iz) * L / 6 * np.array([[2, 1], [1, 2]]))
        for ix, EI, q in (([1, 5, 7, 11], E * Iz, 1), ([2, 4, 8, 10], E * Iy, -1)):
            l = q * L; add(ix, EI / L ** 3 * np.array([[12, 6 * l, -12, 6 * l], [6 * l, 4 * L * L, -6 * l, 2 * L * L], [-12, -6 * l, 12, -6 * l], [6 * l, 2 * L * L, -6 * l, 4 * L * L]]), rho * A * L / 420 * np.array([[156, 22 * l, 54, -13 * l], [22 * l, 4 * L * L, 13 * l, -3 * L * L], [54, 13 * l, 156, -22 * l], [-13 * l, -3 * L * L, -22 * l, 4 * L * L]]))
        R = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]); T = np.kron(np.eye(4), R); ix = np.r_[6 * i:6 * i + 12]; I.append(np.repeat(ix, 12)); Jx.append(np.tile(ix, 12)); K.append((T.T @ k_ @ T).ravel()); M.append((T.T @ m @ T).ravel())
    I, Jx = np.concatenate(I), np.concatenate(Jx); K, M = (sp.csc_matrix((np.concatenate(v), (I, Jx))) for v in (K, M)); free = np.setdiff1d(np.arange(6 * N), np.r_[0:6, 6 * N - 6:6 * N])
    lam, V = eigsh(K[free][:, free], k=k, M=M[free][:, free], sigma=0); f = np.sqrt(lam) / 2 / math.pi; U = np.zeros((6 * N, k)); U[free] = V; return X, f, U, M


def main():
    out = {"runs": {}}
    for n in (24, 48, 96):
        X, f, U, M = modes(n, 160 if n == 48 else 40); flat = np.array([(U[0::6, i] ** 2 + U[1::6, i] ** 2).sum() / (U[0::6, i] ** 2 + U[1::6, i] ** 2 + U[2::6, i] ** 2).sum() for i in range(len(f))]); out["runs"][n] = {"points": len(X), "f_Hz": f[:40].round(2).tolist(), "in_plane": flat[:40].round(3).tolist()}; print(n, len(X), "in the plane", f[flat > .5][:10].round(1), "up and down", f[flat < .5][:8].round(1))
        if n == 48:
            # a blow across the wire on the outer coils, where a bent or sticky spring touches: which modes take it up (velocity squared for a unit blow)
            r = np.hypot(*X.T); hit = [int(np.argmin(abs(r - q))) for q in (3.2, 3.5, 3.73)]; g = np.zeros(len(f))
            for i in hit: d = X[i] / r[i]; g += (U[6 * i] * d[0] + U[6 * i + 1] * d[1]) ** 2
            # what reaches the cock is the force on the stud, so weigh with the reaction: stiffness times shape at the last element
            i = len(X) - 2; d = X[i] / r[i]; stud = np.abs(U[6 * i] * d[0] + U[6 * i + 1] * d[1]) * 12 / np.hypot(*(X[-1] - X[-2])) ** 3 * P["young"] * 1e3 * P["height"] * P["thickness"] ** 3 / 12; a = np.sqrt(g) * stud; o = np.argsort(-a)[:24]
            out["struck"] = {"hit_at_radius_mm": [3.2, 3.5, 3.73], "f_Hz": f[o].round(1).tolist(), "share": (a[o] / a[o[0]]).round(3).tolist(), "highest_mode_Hz": float(f[-1])}; print("struck:", list(zip(f[o].round(0), (a[o] / a[o[0]]).round(2)))[:14], "up to", f[-1].round())
    R, t = P["outer_radius"], P["thickness"]; c = math.sqrt(P["young"] * 1e9 / P["density"] / 1e3) * 1e3; hand = 6 / math.sqrt(5) / 2 / math.pi * t / math.sqrt(12) * c / R ** 2; out["hand_outer_coil_as_a_ring_Hz"] = hand; print("one outer coil taken as a closed ring, two lobes:", round(hand), "Hz")
    (HERE / "out").mkdir(exist_ok=True); (HERE / "out/hairspring.json").write_text(json.dumps(out) + "\n"); return out


if __name__ == "__main__": main()
