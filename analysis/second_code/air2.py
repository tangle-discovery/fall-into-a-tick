#!/usr/bin/env python3
"""Second code for the air round the balance: where is the 57 percent that the thin layer sum in hand.md misses?

PREDICTION, written 2026-12-24 04:12 UTC, before any run of this file (committed as f2c5b2c; that copy says 04:25, a slip).
What I had seen: the measured run-down (validation/outside/spin_down_6497.csv: 0.0407 /s x speed is the part that grows with speed), the prediction and the
wall pictures in analysis/air/README.md and walls.json, which are another worker's; not that worker's results.
That run-down had no hairspring and no lever, so spring metal and lever are out. Oil sheared in the pivots is a fiftieth of the gap (Petroff). It must be air.
By hand at 100 rad/s, torque in 1e-9 N m, against 25.6 measured for the part that grows with speed:
    film of 0.335 mm under the rim over three quarters of the circle   4.2      side wall beside the lower rim    0.9
    outer face 3.7, top 2.9, inner face 1.9, rest of the bottom 0.7    9.2      three arms in air already going round   3.6
    together 18, that is 70 percent of the measured part; between 55 and 90. The thin layer sum had 43.
So I expect the walls and the arms to give about half of what was missing, and something like 30 percent to stay open.
For the watch, swinging 270 deg at 2.5 Hz: 1.6e-10 N m s, between 1.1 and 2.2, against about 1.8e-10 for steady turning at 100 rad/s: near each other, for different reasons.

RESULT, 2026-12-24 04:41 UTC (air2.json). The prediction was too low: the walls, the edges and the arms find the whole of it, not half.
    steady, 100 rad/s   ring in the open 18.4, with the walls of the bench 22.9, with the arms 26.5e-9 N m, against 25.6 measured: 104 percent
    steady, 60 and 20   95 and 86 percent. What is left there is 2.8 to 3.1 nN m that does not fade with speed, so it is rubbing at the pivot end, twice the engine's 1.6
    swinging, watch     2.66e-10 N m s. The other worker's solver, seen only after the bench numbers and two of the three swinging bench sections were in, has 2.67
Weakest: the arms' drag number, the same as the other solver uses, and each half plane solved as if its walls went all the way round.
The disc test reads 15 percent over von Karman's infinite disc; that disc has no edge and ours has one, so it is a rough test.

STOPPED HALF WAY, 2026-12-24. air2.json and the numbers above were solved with the arm of the cock at 0.9 mm; it stands at 0.725 now, and SECTIONS and WATCH below have that.
The run with the new height was halted before it wrote its file. What it had printed for the bench, steady: 27.4e-9 N m at 100 rad/s, 107 percent of the measured part,
99 percent at 60 and 89 at 20; swinging under the cock, rim 3.05e-10 where 0.9 mm gave 2.56. The watch under the cock was not reached, so its 2.66e-10 will rise by a few percent.
To finish: python air2.py --only "plate and cock, bridges and cock, bridges and side wall", then sh refresh.sh.

Method: the air in a half plane (r, z) round a rim of rectangular section, everything the same all the way round. The swirl and the flow it throws outward are both solved
(incompressible Navier-Stokes, finite volumes on a staggered grid, explicit steps, pressure from a direct solve). The angular speed of the air is the unknown for the swirl, so solid rotation is exact.
The walls differ round the circle, so three half planes are solved and weighted by how much of the circle looks like each. The three arms are not the same all the way round:
they push the air with the drag of a bar across a stream (White, Cd = 1 + 10 Re^-2/3) at the speed they have relative to the air that is already going round.
Shares no code with analysis/air or engine/. The heights of the walls are read off analysis/air/walls.json (bench set).

    python air2.py            test on a plain disc, then steady turning and swinging; writes air2.json. Ten minutes on the shared machine; refresh.sh does not run it
    python air2.py --fine     one of the half planes again on a finer grid
"""
import json, sys, time
from math import pi, sqrt
from pathlib import Path
import numpy as np
from numba import njit
from scipy.sparse import csc_matrix
from scipy.sparse.linalg import splu
from inputs import ROOT, raw, stamp

HERE = Path(__file__).resolve().parent
RHO, NU = 1.204, 1.506e-5          # air at 20 C, sea level


@njit(cache=True)
def step(Om, u, w, kind, fu, fw, h, dt, om, arm, num, nu, out):
    """One explicit step for the swirl and the trial velocities. kind: 0 air, 1 turning with the balance, 2 standing. arm: bar height in each cell's share (m), else 0. num: how many such bars round the circle (times a factor on their drag number)."""
    nr, nz = Om.shape; O2 = Om.copy(); us = u.copy(); ws = w.copy(); T = 0.0; Ta = 0.0
    for i in range(nr):
        rc = (i + .5) * h; m3 = ((i + 1)**4 - i**4) / 4 * h**3       # mean of r^3 over the cell
        for j in range(nz):
            if kind[i, j]: continue
            q = 0.0
            for s in (0, 1):                                  # faces in r
                k = i - 1 + 2 * s; rf = (i + s) * h; sg = 2 * s - 1
                if rf == 0: continue
                if k >= nr: On, d, vel = (Om[i, j] if u[nr, j] > 0 else 0.0), 0.0, u[nr, j]
                elif kind[k, j]: On, d, vel = (om if kind[k, j] == 1 else 0.0), 2 / h, 0.0
                else: On, d, vel = Om[k, j], 1 / h, u[i + s, j]
                f = nu * rf**3 * (On - Om[i, j]) * d; q += f
                if 0 <= k < nr and kind[k, j] == 1: T += f * h
                q -= sg * rf * vel * rf * rf * (On + Om[i, j]) / 2
            for s in (0, 1):                                  # faces in z
                k = j - 1 + 2 * s; sg = 2 * s - 1
                if k < 0 or k >= nz: vel = w[i, j + s]; On, d = (Om[i, j] if sg * vel > 0 else 0.0), 0.0
                elif kind[i, k]: On, d, vel = (om if kind[i, k] == 1 else 0.0), 2 / h, 0.0
                else: On, d, vel = Om[i, k], 1 / h, w[i, j + s]
                f = nu * m3 * (On - Om[i, j]) * d; q += f
                if 0 <= k < nz and kind[i, k] == 1: T += f * h
                q -= sg * m3 * vel * (On + Om[i, j]) / 2
            if arm[i, j] > 0:                                  # bars across the stream, spread over the circle
                v = (om - Om[i, j]) * rc; Re = abs(v) * arm[i, j] / nu + 1e-9
                g = num[i, j] * 0.5 * abs(v) * v * (1 + 10 * Re**(-2 / 3)) * rc / (2 * pi)      # per dr and dz of the bar, over rho
                q += g * h; Ta += g * h * h
            O2[i, j] += dt * q / (m3 * h)
    for i in range(1, nr + 1):
        rf = i * h
        for j in range(nz):
            if not fu[i, j]: continue
            if i == nr: us[i, j] = us[i - 1, j] * (nr - 1) / nr; continue
            a = 0.25 * (Om[i - 1, j] + Om[i, j])**2 * rf
            up = u[i + 1, j] if i + 1 <= nr else u[i, j]; dn = u[i - 1, j]
            t = u[i, j + 1] if j + 1 < nz else u[i, j]; b = u[i, j - 1] if j > 0 else u[i, j]
            if j + 1 < nz and kind[i - 1, j + 1] and kind[i, j + 1]: t = -u[i, j]
            if j > 0 and kind[i - 1, j - 1] and kind[i, j - 1]: b = -u[i, j]
            wf = 0.25 * (w[i - 1, j] + w[i, j] + w[i - 1, j + 1] + w[i, j + 1])
            lap = (up - 2 * u[i, j] + dn) / h**2 + (up - dn) / (2 * h * rf) - u[i, j] / rf**2 + (t - 2 * u[i, j] + b) / h**2
            us[i, j] = u[i, j] + dt * (a + nu * lap - u[i, j] * (up - dn) / (2 * h) - wf * (t - b) / (2 * h))
    for i in range(nr):
        rc = (i + .5) * h
        for j in range(nz + 1):
            if not fw[i, j]: continue
            if j == 0: ws[i, 0] = ws[i, 1]; continue
            if j == nz: ws[i, nz] = ws[i, nz - 1]; continue
            up = w[i + 1, j] if i + 1 < nr else w[i, j]; dn = w[i - 1, j] if i > 0 else w[i, j]
            if i + 1 < nr and kind[i + 1, j - 1] and kind[i + 1, j]: up = -w[i, j]
            if i > 0 and kind[i - 1, j - 1] and kind[i - 1, j]: dn = -w[i, j]
            uf = 0.25 * (u[i, j - 1] + u[i, j] + u[i + 1, j - 1] + u[i + 1, j])
            lap = (up - 2 * w[i, j] + dn) / h**2 + (up - dn) / (2 * h * rc) + (w[i, j + 1] - 2 * w[i, j] + w[i, j - 1]) / h**2
            ws[i, j] = w[i, j] + dt * (nu * lap - uf * (up - dn) / (2 * h) - w[i, j] * (w[i, j + 1] - w[i, j - 1]) / (2 * h))
    out[0] = T; out[1] = Ta
    return O2, us, ws


@njit(cache=True)
def divergence(u, w, idx, h, b):
    nr, nz = idx.shape
    for i in range(nr):
        for j in range(nz):
            if idx[i, j] >= 0: b[idx[i, j]] = (i + 1) * u[i + 1, j] - i * u[i, j] + (i + .5) * (w[i, j + 1] - w[i, j])


@njit(cache=True)
def correct(u, w, fu, fw, idx, p):
    nr, nz = idx.shape; P = lambda i, j: p[idx[i, j]] if 0 <= i < nr and 0 <= j < nz else 0.0
    for i in range(1, nr + 1):
        for j in range(nz):
            if fu[i, j]: u[i, j] -= P(i, j) - P(i - 1, j)
    for i in range(nr):
        for j in range(nz + 1):
            if fw[i, j]: w[i, j] -= P(i, j) - P(i, j - 1)


class Air:
    """solid(r, z) -> 0 air, 1 balance, 2 standing, for cell centres in mm. Domain r 0..Rm, z z0..z1, all in mm; open where it is not solid."""
    def __init__(s, solid, h=0.067, Rm=11.0, z0=-2.2, z1=3.6, arms=None):
        s.h = h * 1e-3; nr, nz = int(round(Rm / h)), int(round((z1 - z0) / h)); s.r = (np.arange(nr) + .5) * h; s.z = z0 + (np.arange(nz) + .5) * h
        s.kind = np.array([[solid(r, z) for z in s.z] for r in s.r], np.int64)
        s.arm = np.zeros((nr, nz)); s.num = np.full((nr, nz), 3.0)
        if arms: a, b, lo, hi = arms; s.arm[np.ix_((s.r > a) & (s.r < b), (s.z > lo) & (s.z < hi))] = (hi - lo) * 1e-3; s.arm[s.kind > 0] = 0
        air = s.kind == 0; s.fu = np.zeros((nr + 1, nz), np.bool_); s.fw = np.zeros((nr, nz + 1), np.bool_)
        s.fu[1:-1] = air[1:] & air[:-1]; s.fu[-1] = air[-1]; s.fw[:, 1:-1] = air[:, 1:] & air[:, :-1]; s.fw[:, 0], s.fw[:, -1] = air[:, 0], air[:, -1]
        s.idx = np.full((nr, nz), -1, np.int64); s.idx[air] = np.arange(air.sum()); n = air.sum(); I, J, V = [], [], []; dia = np.zeros(n)
        ii, jj = np.nonzero(s.fu)
        for i, j in zip(ii, jj):
            a = s.idx[i - 1, j]; dia[a] += i
            if i < nr: b = s.idx[i, j]; dia[b] += i; I += [a, b]; J += [b, a]; V += [-i, -i]
        ii, jj = np.nonzero(s.fw)
        for i, j in zip(ii, jj):
            c = i + .5; a = s.idx[i, j - 1] if j > 0 else -1; b = s.idx[i, j] if j < nz else -1
            if a >= 0: dia[a] += c
            if b >= 0: dia[b] += c
            if a >= 0 and b >= 0: I += [a, b]; J += [b, a]; V += [-c, -c]
        s.lu = splu(csc_matrix((np.r_[V, dia], (np.r_[I, np.arange(n)], np.r_[J, np.arange(n)])), (n, n)), permc_spec="MMD_AT_PLUS_A", options=dict(SymmetricMode=True))
        s.b = np.zeros(n); s.Om = np.zeros((nr, nz)); s.u = np.zeros((nr + 1, nz)); s.w = np.zeros((nr, nz + 1)); s.t = 0.0

    def run(s, speed, tend, every=1, still=False):
        """speed(t) in rad/s. Returns rows t, speed, torque on the air from the rim, from the arms (N m). still: leave out the flow in the half plane."""
        dt = 0.2 * s.h**2 / NU; n = int(np.ceil(tend / dt)); dt = tend / n; out = np.zeros(2); rows = []
        for k in range(n):
            om = speed(s.t); s.Om, us, ws = step(s.Om, s.u, s.w, s.kind, s.fu, s.fw, s.h, dt, om, s.arm, s.num, NU, out)
            if not still:
                divergence(us, ws, s.idx, s.h, s.b); correct(us, ws, s.fu, s.fw, s.idx, -s.lu.solve(s.b)); s.u, s.w = us, ws
            if k % every == 0: rows.append((s.t, om, 2 * pi * RHO * out[0], 2 * pi * RHO * out[1]))
            s.t += dt
        return np.array(rows)


SHAPE = dict(r1=6.466, r2=7.0, z1=-0.15, z2=0.53, arm=0.30)            # rim of movement.yaml (width, height, foot), mm; main() reads it again
# bench set of analysis/air/walls.json: under the rim the plate stands at -0.46 round 62 of 72 directions; 12 of those have the foot and the arm of the cock
SECTIONS = {"plate": (50 / 72, lambda r, z: (r > 7.4 and z < 0) or (6 < r and z < -0.46) or (r > 1.5 and z < -0.9)),
            "plate and cock": (12 / 72, lambda r, z: (r > 7.6 and z < 1.9) or (6 < r and z < -0.46) or (r > 1.5 and z < -0.9) or (r > 3 and 0.725 < z < 1.9)),
            "open": (10 / 72, lambda r, z: r < 5.5 and z < -1.35)}

# (its arm hangs at 0.725, 0.195 over the rim: that half plane gets a finer grid).
# watch set: the bridges come up to -0.22 under the arms; round 17 directions something stands beside the rim and over it, the cock in 12 of them
WATCH = {"bridges": (45 / 72, lambda r, z: (r > 7.4 and z < 0) or (6 < r and z < -0.46) or (1.5 < r < 5.7 and z < -0.22) or (r > 1.5 and z < -0.9)),
         "bridges and cock": (12 / 72, lambda r, z: (r > 7.6 and z < 1.9) or (6 < r and z < -0.46) or (1.5 < r < 5.7 and z < -0.22) or (r > 1.5 and z < -0.9) or (r > 3 and 0.725 < z < 1.9)),
         "bridges and side wall": (5 / 72, lambda r, z: (r > 7.6 and z < 1.9) or (6 < r and z < -0.46) or (1.5 < r < 5.7 and z < -0.22) or (r > 1.5 and z < -0.9) or (r > 3 and 0.9 < z < 1.9)),
         "open under the rim": (10 / 72, lambda r, z: 1.5 < r < 5.7 and z < -0.22)}


def section(wall, S, h, arms=True):
    turn = lambda r, z: S["r1"] < r < S["r2"] and S["z1"] < z < S["z2"]
    return Air(lambda r, z: 1 if turn(r, z) else 2 if wall(r, z) else 0, h=h, z0=S["z1"] - np.ceil(2.05 / h) * h, arms=(0.8, S["r1"], S["z1"], S["z1"] + S["arm"]) if arms else None)


def main():
    """--only "name, name": solve just these half planes again and keep the rest of air2.json."""
    t0 = time.time(); h = 0.0775; fine_h = lambda nm: 0.0517 if "cock" in nm else h
    only = [x.strip() for x in sys.argv[sys.argv.index("--only") + 1].split(",")] if "--only" in sys.argv else None; old = json.loads((HERE / "air2.json").read_text()) if only else {}
    R = {"stamp": stamp(), "cell_mm": h}; L = raw()["layout"] if "balance_rim_width" in raw().get("layout", {}) else next(g for g in raw().values() if "balance_rim_width" in g); v = lambda k: L[k]["v"]
    S = dict(r1=7.0 - v("balance_rim_width"), r2=7.0, z1=v("balance_rim_bottom"), z2=v("balance_rim_bottom") + v("balance_rim_height"), arm=v("balance_arm_thickness"))
    I = raw()["balance"]["inertia"]["v"] * 1e-10; hand = json.loads((HERE / "hand.json").read_text()); c1 = hand["spin_c1"]["value"]
    if "--fine" in sys.argv:      # one half plane, steady at 100 rad/s, on a grid half as fine again; kept in air2.json
        old = json.loads((HERE / "air2.json").read_text()); x = section(SECTIONS["plate"][1], S, 0.0517).run(lambda t: 100.0, 0.12)[-1]; a = old["steady"]["plate"]["rows"][0]
        old["fine"] = dict(cell_mm=0.0517, rim=x[2], arms=x[3], rim_plain=a[1], arms_plain=a[2]); (HERE / "air2.json").write_text(json.dumps(old, indent=1) + "\n")
        print(f"plate, 100 rad/s: rim {x[2]*1e9:.2f}, arms {x[3]*1e9:.2f}e-9 N m with cells of 0.052 mm; {a[1]*1e9:.2f} and {a[2]*1e9:.2f} with {h} mm. {time.time()-t0:.0f} s"); return
    # a plain disc, 7 mm, in open air: von Karman's swirl has a known torque, both faces 0.616 pi rho r^4 sqrt(nu w^3); the edge and the finite radius add to it
    if only: R["disc"] = old["disc"]
    else:
        d = Air(lambda r, z: 1 if r < 7 and abs(z) < 0.1 else 0, h=0.1, Rm=14, z0=-5, z1=5); q = d.run(lambda t: 100.0, 0.25)[-1]
        kar = 0.616 * pi * RHO * 7e-3**4 * sqrt(NU * 100.0**3); edge = 0.2 / 14 * 4
        R["disc"] = [q[2], kar]; print(f"test, plain disc at 100 rad/s: {q[2]*1e9:.2f}e-9 N m, von Karman without edge {kar*1e9:.2f}e-9, ratio {q[2]/kar:.2f}", flush=True)
    R["steady"] = {}; speeds = (100.0, 60.0, 20.0)
    for nm, (wt, wall) in SECTIONS.items():
        if only and nm not in only: R["steady"][nm] = {**old["steady"][nm], "weight": wt}; continue
        a = section(wall, S, fine_h(nm)); rows = []
        for om, dur in zip(speeds, (0.15, 0.1, 0.15)): x = a.run(lambda t: om, dur); rows.append([om, x[-1, 2], x[-1, 3], float(x[-1, 2] / x[int(len(x) * .8), 2] - 1)])
        R["steady"][nm] = dict(weight=wt, rows=rows); print(f"{nm:16s} " + "   ".join(f"{o:.0f} rad/s: rim {T*1e9:.2f}, arms {Ta*1e9:.2f} (still moving {c:+.1%})" for o, T, Ta, c in rows) + f"   e-9 N m, {time.time()-t0:.0f} s", flush=True)
    print("\nsteady turning, whole circle, against the speed dependent part of the run-down:")
    tot = []
    for i, om in enumerate(speeds):
        rim = sum(s["weight"] * s["rows"][i][1] for s in R["steady"].values()); arm = sum(s["weight"] * s["rows"][i][2] for s in R["steady"].values()); m = c1 * om * I
        tot.append([om, rim, arm, m]); print(f"   {om:5.0f} rad/s: rim {rim*1e9:.2f} + arms {arm*1e9:.2f} = {(rim+arm)*1e9:.2f}e-9 N m, measured {m*1e9:.2f}e-9: {(rim+arm)/m:.0%}")
    R["steady_total"] = tot
    A, w = np.radians(270), 5 * pi; mean2 = (A * w)**2 / 2; T = 2 * pi / w
    for key, walls in (("swing_bench", SECTIONS), ("swing_watch", WATCH)):
        q = R[key] = {}; print(f"\nswinging 270 deg at 2.5 Hz, walls of the {key[6:]}: the drag that would lose the same")
        for nm, (wt, wall) in walls.items():
            if only and nm not in only: q[nm] = {**old[key][nm], "weight": wt}; continue
            x = section(wall, S, fine_h(nm)).run(lambda t: A * w * np.sin(w * t), 2 * T); x = x[x[:, 0] >= T]
            q[nm] = dict(weight=wt, rim=np.mean(x[:, 2] * x[:, 1]) / mean2, arms=np.mean(x[:, 3] * x[:, 1]) / mean2)
            print(f"   {nm:22s} rim {q[nm]['rim']*1e10:.2f}, arms {q[nm]['arms']*1e10:.2f}e-10 N m s, {time.time()-t0:.0f} s", flush=True)
        q["whole circle"] = [sum(z["weight"] * z[k] for z in q.values() if "weight" in z) for k in ("rim", "arms")]
        print(f"   whole circle: rim {q['whole circle'][0]*1e10:.2f} + arms {q['whole circle'][1]*1e10:.2f} = {sum(q['whole circle'])*1e10:.2f}e-10 N m s")
    air = raw().get("air")
    if air:      # what the live engine takes, brought to one number at the same swing: torque a w + b |w| w loses the same as a + b V 8 / (3 pi)
        a_ = air["rim_drag"]["v"] + air["arm_drag"]["v"]; b_ = air["drag_square"]["v"] * A * w * 8 / (3 * pi); R["movement_yaml_air"] = a_ + b_
        print(f"\nmovement.yaml has {(a_ + b_)*1e10:.2f}e-10 at this swing, solved by analysis/air with other code; mine is {sum(R['swing_watch']['whole circle'])/(a_ + b_)-1:+.0%}")
    if "fine" in old: R["fine"] = old["fine"]
    (HERE / "air2.json").write_text(json.dumps(R, indent=1, default=float) + "\n"); print(f"wrote air2.json in {time.time()-t0:.0f} s")


if __name__ == "__main__":
    main()
