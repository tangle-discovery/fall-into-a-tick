"""The escapement as a table: energy per beat and delay per beat over amplitude and escape torque, made by escapement2.py.

Kept apart so that rate2.py and compare.py can read the committed table without compiling the contact code. What is
interpolated is smooth: energy over (torque x 12 deg), and delay x A^3 / torque.
"""
import json
from math import pi
from pathlib import Path
import numpy as np
from scipy.interpolate import RectBivariateSpline

HERE = Path(__file__).resolve().parent


class EscMap:
    def __init__(m, grid, teeth=15):
        m.A, m.T = np.radians(grid["amp_deg"]), np.array(grid["Te"]); m.beta = pi / teeth
        dE, dl = np.array(grid["dE_uJ"]) * 1e-6, np.array(grid["delay_us"]) * 1e-6
        kx, ky = min(3, len(m.T) - 1), min(3, len(m.A) - 1)
        m._e = RectBivariateSpline(m.T, m.A, dE / (m.T[:, None] * m.beta), kx=kx, ky=ky)
        m._d = RectBivariateSpline(m.T, m.A, dl * m.A**3 / m.T[:, None], kx=kx, ky=ky)

    def _in(m, T, A):
        if not (m.T[0] * 0.999 <= T <= m.T[-1] * 1.001 and m.A[0] * 0.999 <= A <= m.A[-1] * 1.001):
            raise ValueError(f"outside the escapement table: {T*1e6:.2f} uN m, {np.degrees(A):.0f} deg")

    def eff(m, T, A): m._in(T, A); return float(m._e(T, A)[0, 0])
    def dE(m, T, A): return m.eff(T, A) * T * m.beta
    def delay(m, T, A): m._in(T, A); return float(m._d(T, A)[0, 0]) * T / A**3


class Between:
    """Two tables, straight line between them in how hard the train pushes back (1 in the first, m.back in the second)."""
    def __init__(b, m1, m2, back, at): b.m1, b.m2, b.x = m1, m2, (at - 1) / (back - 1)
    def eff(b, T, A): return b.m1.eff(T, A) * (1 - b.x) + b.m2.eff(T, A) * b.x
    def dE(b, T, A): return b.eff(T, A) * T * b.m1.beta
    def delay(b, T, A): return b.m1.delay(T, A) * (1 - b.x) + b.m2.delay(T, A) * b.x


def read(): return json.loads((HERE / "escapement2.json").read_text())


def load(which="map", back=None):
    """which: "map", "map_back". back: a table for that ratio of torque pushing back over torque pushing on."""
    d = read()
    if back is None: return EscMap(d[which], d["teeth"])
    return Between(EscMap(d["map"], d["teeth"]), EscMap(d["map_back"], d["teeth"]), d["map_back"]["back"], back)
