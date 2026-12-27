#!/usr/bin/env python3
"""Second code for the Swiss lever: event driven, rigid contacts, no springs at the contacts.

Three bodies: balance (theta), lever (phi), escape wheel with the train reflected on it (psi). Between events the touching
contacts are constraints and the equations are ordinary differential equations with Lagrange multipliers (RK4). An event is
a touch, a face running out under a corner, or a contact force reaching zero. A touch is a rigid impact with Newton's
restitution and Coulomb friction; which contacts take an impulse is a small complementarity problem solved by trying every
combination. Contact geometry is separating-axis distance between convex outlines, so no contact point is told in advance
where it should be.

Shares nothing with engine/ except build/geometry.json (outlines) and movement.yaml.

    python escapement2.py            check the geometry, one tick at 270 deg, the table over amplitude and torque, both without and with
                                     the train's friction turning round while the wheel is driven back
    python escapement2.py --fine     also finer steps, what each assumed number is worth, and a table twice as dense against the first
                                     (kept in escapement2.json under "fine", with the mark of the inputs it was run on)
"""
import json, sys, time
from math import pi, radians, degrees
from pathlib import Path
import numpy as np
from numba import njit
from inputs import si, ROOT, stamp

HERE = Path(__file__).resolve().parent
NC = 6  # contacts: 0 entry stone, 1 exit stone, 2 jewel on notch wall at +x, 3 jewel on wall at -x, 4 banking +, 5 banking -


# ---------------------------------------------------------------- geometry
def ccw(p):
    p = np.asarray(p, float)
    x, y = p.T
    return p if np.sum(x * np.roll(y, -1) - y * np.roll(x, -1)) > 0 else p[::-1].copy()


def normals(p):
    e = np.roll(p, -1, axis=0) - p
    n = np.stack([e[:, 1], -e[:, 0]], 1)
    return n / np.linalg.norm(n, axis=1)[:, None]


class Geo:
    def __init__(s, d=None):
        g = d or json.loads((ROOT / "build" / "geometry.json").read_text())["escapement"]
        mm = 1e-3
        w = g["escape_wheel"]
        o = np.array(w["outline"]); toe, heel = np.array(w["toe"]), np.array(w["heel"])
        ih = int(np.argmin(np.hypot(*(o - heel).T)))
        back = o[(ih + 2) % len(o)]
        back2 = o[(ih - 2) % len(o)]
        back = back if np.hypot(*back) > np.hypot(*back2) else back2  # behind the heel, not down the front
        s.tooth = ccw(np.array([w["front_root"], toe, heel, back])) * mm
        s.stones = np.array([ccw(g["stones"][k]["outline"]) for k in ("entry", "exit")]) * mm
        s.nt = normals(s.tooth); s.ns = np.array([normals(p) for p in s.stones])
        s.dt = np.einsum("ij,ij->i", s.nt, s.tooth); s.ds = np.einsum("kij,kij->ki", s.ns, s.stones)
        s.Cw = np.array(g["C_ep"]) * mm; s.Cb = np.array(g["C_pb"]) * mm
        s.N = int(w["teeth"])
        n = g["fork"]["notch"]; j = g["impulse_jewel"]
        s.hw = n["half_width"] * mm; s.mouth = n["mouth_y"] * mm; s.bottom = n["bottom_y"] * mm
        s.jr = j["round_radius"] * mm; s.jc = j["centre_radius"] * mm
        s.flat = j["flat_offset"] * mm; s.chord = j["half_chord"] * mm
        s.bank = g["bankings"]["left"]["phi"]
        s.Je, s.Jl = w["inertia_mg_cm2"] * 1e-10, g["fork"]["inertia_mg_cm2"] * 1e-10
        s.stated = g["angles_deg"]
        s.pack = (s.tooth, s.nt, s.dt, s.stones, s.ns, s.ds, s.Cw, s.Cb,
                  np.array([s.N, s.hw, s.mouth, s.jr, s.jc, s.flat, s.chord, s.bank]))


@njit(cache=True)
def pair_faces(tooth, nt, dt, stone, ns, ds, Cw, phi, psik, out, arg):
    """Support gap of every face: out[0:4] stone faces against tooth corners, out[4:8] tooth faces against stone corners."""
    cp, sp = np.cos(phi), np.sin(phi); cw, sw = np.cos(psik), np.sin(psik)
    for f in range(4):
        nx, ny = cp * ns[f, 0] - sp * ns[f, 1], sp * ns[f, 0] + cp * ns[f, 1]
        b, a = 1e9, 0
        for v in range(4):
            x = Cw[0] + cw * tooth[v, 0] - sw * tooth[v, 1]; y = Cw[1] + sw * tooth[v, 0] + cw * tooth[v, 1]
            g = nx * x + ny * y - ds[f]
            if g < b: b, a = g, v
        out[f] = b; arg[f] = a
        nx, ny = cw * nt[f, 0] - sw * nt[f, 1], sw * nt[f, 0] + cw * nt[f, 1]
        b, a = 1e9, 0
        for v in range(4):
            x = cp * stone[v, 0] - sp * stone[v, 1] - Cw[0]; y = sp * stone[v, 0] + cp * stone[v, 1] - Cw[1]
            g = nx * x + ny * y - dt[f]
            if g < b: b, a = g, v
        out[4 + f] = b; arg[4 + f] = a


@njit(cache=True)
def stone_gap(G, s, phi, psi, out, arg):
    """Nearest tooth to stone s: gap, face (0-3 stone, 4-7 tooth), corner, tooth number."""
    tooth, nt, dt, stones, ns, ds, Cw, Cb, p = G
    N = int(p[0]); pitch = 2 * np.pi / N
    c = stones[s, 0] + stones[s, 2]
    ang = np.arctan2(c[1] / 2 - Cw[1], c[0] / 2 - Cw[0]) - np.pi / 2
    k0 = int(np.round((ang - psi) / pitch))
    best, bf, bv, bk = 1e9, 0, 0, 0
    for k in range(k0 - 1, k0 + 2):
        pair_faces(tooth, nt, dt, stones[s], ns[s], ds[s], Cw, phi, psi + k * pitch, out, arg)
        m = 0
        for f in range(1, 8):
            if out[f] > out[m]: m = f
        if out[m] < best: best, bf, bv, bk = out[m], m, arg[m], k
    return best, bf, bv, bk


@njit(cache=True)
def jewel_support(p, a):
    """Reach of the D shaped jewel in direction a (its own frame): offset point and radius."""
    r, jc, flat = p[3], p[4], p[5]
    # the flat faces the lever: corners at (+-chord, -jc - flat), round elsewhere
    ac = np.arctan2(-flat, p[6])
    x = np.cos(a); y = np.sin(a)
    if y >= np.sin(ac): return 0.0, -jc, r
    return (p[6] if x > 0 else -p[6]), -jc - flat, 0.0


@njit(cache=True)
def row(G, c, face, vert, tk, q, v, J, W, mu, vs):
    """Contact c: gap, second-order term of the gap, sliding speed; fills J (gap rate) and W (force map with friction)."""
    tooth, nt, dt, stones, ns, ds, Cw, Cb, p = G
    J[:] = 0.0; W[:] = 0.0
    th, ph, ps = q[0], q[1], q[2]
    if c >= 4:
        s = 1.0 if c == 4 else -1.0
        J[1] = -s; W[1] = -s
        return p[7] - s * ph, 0.0, 0.0
    cp, sp = np.cos(ph), np.sin(ph)
    if c >= 2:
        s = 1.0 if c == 2 else -1.0  # wall at +x pushes the jewel to -x
        nx, ny = -s * cp, -s * sp
        ct, st = np.cos(th), np.sin(th)
        a = np.arctan2(-ny, -nx) - th
        ox, oy, rho = jewel_support(p, a)
        rx, ry = ct * ox - st * oy, st * ox + ct * oy
        X, Y = Cb[0] + rx, Cb[1] + ry
        g = nx * X + ny * Y + p[1] - rho
        J[0] = nx * (-ry) + ny * rx
        J[1] = -(nx * (-Y) + ny * X)
        nr = nx * rx + ny * ry
        dd = -nr * v[0]**2 - (nx * X + ny * Y) * v[1]**2 + 2 * nr * v[0] * v[1]
        cx, cy = X - rho * nx, Y - rho * ny
        tx, ty = -ny, nx
        kx, ky = cx - Cb[0], cy - Cb[1]
        vt = tx * (-ky * v[0] + cy * v[1]) + ty * (kx * v[0] - cx * v[1])
        fr = -mu[1] * np.tanh(vt / vs)
        fx, fy = nx + fr * tx, ny + fr * ty
        W[0] = -fx * ky + fy * kx; W[1] = -(-fx * cy + fy * cx)
        return g, dd, vt
    a = ps + tk * 2 * np.pi / p[0]
    cw, sw = np.cos(a), np.sin(a)
    if face < 4:   # face on the stone, corner on the tooth
        n0 = ns[c, face]; u = tooth[vert]
        nx, ny = cp * n0[0] - sp * n0[1], sp * n0[0] + cp * n0[1]
        rx, ry = cw * u[0] - sw * u[1], sw * u[0] + cw * u[1]
        X, Y = Cw[0] + rx, Cw[1] + ry
        g = nx * X + ny * Y - ds[c, face]
        nr = nx * rx + ny * ry
        J[2] = -nx * ry + ny * rx; J[1] = -(-nx * Y + ny * X)
        dd = -nr * v[2]**2 - (nx * X + ny * Y) * v[1]**2 + 2 * nr * v[1] * v[2]
        sg = 1.0
    else:          # face on the tooth, corner on the stone
        f = face - 4
        n0 = nt[f]; u = stones[c, vert]
        nx, ny = cw * n0[0] - sw * n0[1], sw * n0[0] + cw * n0[1]
        X, Y = cp * u[0] - sp * u[1], sp * u[0] + cp * u[1]
        rx, ry = X - Cw[0], Y - Cw[1]
        g = nx * rx + ny * ry - dt[f]
        nY = nx * X + ny * Y
        J[1] = -nx * Y + ny * X; J[2] = -(-nx * ry + ny * rx)
        dd = -nY * v[1]**2 - (nx * rx + ny * ry) * v[2]**2 + 2 * nY * v[1] * v[2]
        sg = -1.0
    tx, ty = -ny, nx
    # sliding speed of the pushed body over the face owner
    vt = sg * (tx * (-ry * v[2] + Y * v[1]) + ty * (rx * v[2] - X * v[1]))
    fr = -mu[0] * np.tanh(vt / vs)
    fx, fy = nx + fr * tx, ny + fr * ty
    W[2] = sg * (-fx * ry + fy * rx); W[1] = -sg * (-fx * Y + fy * X)
    return g, dd, vt


@njit(cache=True)
def solve(A, b, n):
    A = A[:n, :n].copy(); b = b[:n].copy()
    for i in range(n):
        m = i
        for j in range(i + 1, n):
            if abs(A[j, i]) > abs(A[m, i]): m = j
        if abs(A[m, i]) < 1e-300: return b * 0.0, False
        if m != i:
            for k in range(n): A[i, k], A[m, k] = A[m, k], A[i, k]
            b[i], b[m] = b[m], b[i]
        for j in range(i + 1, n):
            r = A[j, i] / A[i, i]
            for k in range(i, n): A[j, k] -= r * A[i, k]
            b[j] -= r * b[i]
    for i in range(n - 1, -1, -1):
        for k in range(i + 1, n): b[i] -= A[i, k] * b[k]
        b[i] /= A[i, i]
    return b, True


@njit(cache=True)
def lcp(A, b, n):
    """z >= 0, A z + b >= 0, one of them zero: try every combination, prefer the one with most contacts."""
    best = np.zeros(n); found = False; bn = -1
    sc = 0.0
    for i in range(n): sc = max(sc, abs(b[i]))
    tol = 1e-9 * sc + 1e-300
    for mask in range(2**n):
        idx = np.zeros(n, np.int64); k = 0
        for i in range(n):
            if mask >> i & 1: idx[k] = i; k += 1
        if k <= bn: continue
        z = np.zeros(n)
        if k:
            Ar = np.zeros((k, k)); br = np.zeros(k)
            for i in range(k):
                br[i] = -b[idx[i]]
                for j in range(k): Ar[i, j] = A[idx[i], idx[j]]
            x, ok = solve(Ar, br, k)
            if not ok: continue
            for i in range(k):
                if x[i] < 0: ok = False
            if not ok: continue
            for i in range(k): z[idx[i]] = x[i]
        ok = True
        for i in range(n):
            if mask >> i & 1: continue
            s = b[i]
            for j in range(n): s += A[i, j] * z[j]
            if s < -tol: ok = False; break
        if ok: best = z; found = True; bn = k
    return best, found


@njit(cache=True)
def push(par, v):
    """Torque of the train on the wheel. When the lever drives the wheel back, the train's own friction turns round and works against the lever:
    par[11] is torque pushing back over torque pushing on (1 = no such thing). par[12] smooths the change, rad/s of the wheel."""
    return par[5] * (1 + (par[11] - 1) * np.tanh(v[2] / par[12])) if v[2] > 0 else par[5]


@njit(cache=True)
def accel(G, q, v, act, desc, par, lam):
    """Accelerations with the active contacts held as constraints."""
    mi = par[0:3]; mu = par[7:9]; vs = par[9]
    Q = np.array([-par[3] * q[0] - par[4] * v[0], 0.0, -push(par, v)])
    idx = np.zeros(NC, np.int64); n = 0
    J = np.zeros((NC, 3)); W = np.zeros((NC, 3)); b = np.zeros(NC)
    for c in range(NC):
        lam[c] = 0.0
        if act[c]:
            g, dd, vt = row(G, c, desc[c, 0], desc[c, 1], desc[c, 2], q, v, J[n], W[n], mu, vs)
            b[n] = dd
            for i in range(3): b[n] += J[n, i] * mi[i] * Q[i]
            idx[n] = c; n += 1
    a = mi * Q
    if n:
        A = np.zeros((n, n))
        for i in range(n):
            for j in range(n):
                for m in range(3): A[i, j] += J[i, m] * mi[m] * W[j, m]
        x, ok = solve(A, -b[:n], n)
        for i in range(n):
            lam[idx[i]] = x[i]
            for m in range(3): a[m] += mi[m] * W[i, m] * x[i]
    return a


@njit(cache=True)
def rk4(G, q, v, act, desc, par, h, lam):
    a1 = accel(G, q, v, act, desc, par, lam)
    q2 = q + h / 2 * v; v2 = v + h / 2 * a1
    a2 = accel(G, q2, v2, act, desc, par, lam)
    q3 = q + h / 2 * v2; v3 = v + h / 2 * a2
    a3 = accel(G, q3, v3, act, desc, par, lam)
    q4 = q + h * v3; v4 = v + h * a3
    a4 = accel(G, q4, v4, act, desc, par, lam)
    return q + h / 6 * (v + 2 * v2 + 2 * v3 + v4), v + h / 6 * (a1 + 2 * a2 + 2 * a3 + a4)


@njit(cache=True)
def inspect(G, q, v, act, desc, par, ev, nd, w8, a8):
    """Which contacts have an event now: 1 touch, 2 face ran out, 3 another corner lands. nd holds the new pair."""
    p = G[8]; mu = par[7:9]; vs = par[9]; tol = 1e-11
    J = np.zeros(3); W = np.zeros(3); hit = False
    for c in range(NC):
        ev[c] = 0
        if c < 2:
            if not act[c]:
                g, f, vv, k = stone_gap(G, c, q[1], q[2], w8, a8)
                if g < -tol:
                    row(G, c, f, vv, k, q, v, J, W, mu, vs)
                    if J[0] * v[0] + J[1] * v[1] + J[2] * v[2] < 0:
                        ev[c] = 1; nd[c, 0] = f; nd[c, 1] = vv; nd[c, 2] = k
            else:
                f = desc[c, 0]; k = desc[c, 2]
                pair_faces(G[0], G[1], G[2], G[3][c], G[4][c], G[5][c], G[6], q[1], q[2] + k * 2 * np.pi / p[0], w8, a8)
                m = 0
                for i in range(1, 8):
                    if w8[i] > w8[m]: m = i
                if m != f and w8[m] > tol: ev[c] = 2
                elif w8[f] < -tol and a8[f] != desc[c, 1]:
                    ev[c] = 3; nd[c, 0] = m; nd[c, 1] = a8[m]; nd[c, 2] = k
        elif c < 4:
            if not act[c]:
                g, dd, vt = row(G, c, 0, 0, 0, q, v, J, W, mu, vs)
                if g < -tol and J[0] * v[0] + J[1] * v[1] < 0:
                    if notch_height(G, c, q) < p[2]: ev[c] = 1
            elif notch_height(G, c, q) > p[2]: ev[c] = 2
        else:
            if not act[c]:
                s = 1.0 if c == 4 else -1.0
                if p[7] - s * q[1] < -tol and s * v[1] > 0: ev[c] = 1
        if ev[c]: hit = True
    return hit


@njit(cache=True)
def notch_height(G, c, q):
    """Height of the jewel's contact point along the notch wall, lever frame."""
    p = G[8]; Cb = G[7]
    s = 1.0 if c == 2 else -1.0
    a = (0.0 if s > 0 else np.pi) + q[1] - q[0]
    ox, oy, rho = jewel_support(p, a)
    X = Cb[0] + np.cos(q[0]) * ox - np.sin(q[0]) * oy + rho * s * np.cos(q[1])
    Y = Cb[1] + np.sin(q[0]) * ox + np.cos(q[0]) * oy + rho * s * np.sin(q[1])
    return -np.sin(q[1]) * X + np.cos(q[1]) * Y


@njit(cache=True)
def pick(G, q, v, act, desc, par):
    """After an impact or a lost contact: which resting contacts carry a force (complementarity on accelerations)."""
    mi = par[0:3]; mu = par[7:9]; vs = par[9]
    idx = np.zeros(NC, np.int64); n = 0
    J = np.zeros((NC, 3)); W = np.zeros((NC, 3)); b = np.zeros(NC)
    Q = np.array([-par[3] * q[0] - par[4] * v[0], 0.0, -push(par, v)])
    for c in range(NC):
        if act[c]:
            g, dd, vt = row(G, c, desc[c, 0], desc[c, 1], desc[c, 2], q, v, J[n], W[n], mu, vs)
            b[n] = dd
            for i in range(3): b[n] += J[n, i] * mi[i] * Q[i]
            idx[n] = c; n += 1
    if n == 0: return True
    A = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            for m in range(3): A[i, j] += J[i, m] * mi[m] * W[j, m]
    x, ok = lcp(A, b[:n], n)
    if ok:
        for i in range(n):
            if x[i] <= 0: act[idx[i]] = False
    return ok


@njit(cache=True)
def impact(G, q, v, act, touch, desc, par, rec):
    mi = par[0:3]; e0 = par[6]; mu = par[7:9]; vs = par[9]; veps = par[10]
    idx = np.zeros(NC, np.int64); n = 0
    J = np.zeros((NC, 3)); W = np.zeros((NC, 3)); b = np.zeros(NC); gd = np.zeros(NC)
    for c in range(NC):
        if act[c] or touch[c]:
            row(G, c, desc[c, 0], desc[c, 1], desc[c, 2], q, v, J[n], W[n], mu, vs)
            u = J[n, 0] * v[0] + J[n, 1] * v[1] + J[n, 2] * v[2]
            if touch[c] and u >= 0: continue
            e = e0 if (touch[c] and -u > veps) else 0.0
            gd[n] = u; b[n] = (1 + e) * u; idx[n] = c; n += 1
            if touch[c]: rec[c] = -u
    if n == 0: return True
    A = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            for m in range(3): A[i, j] += J[i, m] * mi[m] * W[j, m]
    x, ok = lcp(A, b[:n], n)
    for i in range(n):
        for m in range(3): v[m] += mi[m] * W[i, m] * x[i]
    for i in range(n):
        u = J[i, 0] * v[0] + J[i, 1] * v[1] + J[i, 2] * v[2]
        act[idx[i]] = u < 1e-9 + 1e-6 * abs(gd[i])
    return ok


@njit(cache=True)
def project(G, q, v, act, desc, par):
    """Take out the drift: positions and speeds back on the active constraints (mass weighted)."""
    mi = par[0:3]; mu = par[7:9]
    for it in range(2):
        J = np.zeros((NC, 3)); W = np.zeros(3); g = np.zeros(NC); n = 0
        for c in range(NC):
            if act[c]:
                g[n], dd, vt = row(G, c, desc[c, 0], desc[c, 1], desc[c, 2], q, v, J[n], W, mu, par[9]); n += 1
        if n == 0 or n > 3: return
        A = np.zeros((n, n)); u = np.zeros(n)
        for i in range(n):
            for m in range(3): u[i] += J[i, m] * v[m]
            for j in range(n):
                for m in range(3): A[i, j] += J[i, m] * mi[m] * J[j, m]
        x, ok = solve(A, -g[:n], n)
        if not ok: return
        y, ok = solve(A, -u, n)
        for i in range(n):
            for m in range(3):
                q[m] += mi[m] * J[i, m] * x[i]; v[m] += mi[m] * J[i, m] * y[i]


@njit(cache=True)
def friction_power(G, q, v, act, desc, par, lam, out):
    J = np.zeros(3); W = np.zeros(3)
    for c in range(NC):
        out[c] = 0.0
        if act[c] and c < 4:
            g, dd, vt = row(G, c, desc[c, 0], desc[c, 1], desc[c, 2], q, v, J, W, par[7:9], par[9])
            out[c] = lam[c] * par[7 if c < 2 else 8] * np.tanh(vt / par[9]) * vt


@njit(cache=True)
def run(G, q, v, desc, act, par, h0, tend, log, trace, every, aud):
    """March to tend. aud collects energy lost: [0:6] sliding, [6:12] impacts, by contact, [12] in the train while it is pushed back. log rows: t, contact, kind (1 touch, 2 ran out, 3 corner change, 4 force zero), face, corner, speed, q."""
    t = 0.0; nl = 0; nt_ = 0; step = 0
    lam = np.zeros(NC); ev = np.zeros(NC, np.int64); nd = np.zeros((NC, 3), np.int64)
    w8 = np.zeros(8); a8 = np.zeros(8, np.int64); rec = np.zeros(NC); bad = 0
    p0 = np.zeros(NC); p1 = np.zeros(NC)
    pick(G, q, v, act, desc, par)
    while t < tend and nl < len(log) - 8:
        h = min(h0, tend - t)
        accel(G, q, v, act, desc, par, lam); friction_power(G, q, v, act, desc, par, lam, p0); b0 = (push(par, v) - par[5]) * v[2]
        q1, v1 = rk4(G, q, v, act, desc, par, h, lam)
        if inspect(G, q1, v1, act, desc, par, ev, nd, w8, a8):
            lo, hi = 0.0, h
            for _ in range(40):
                mid = 0.5 * (lo + hi)
                qm, vm = rk4(G, q, v, act, desc, par, mid, lam)
                if inspect(G, qm, vm, act, desc, par, ev, nd, w8, a8): hi = mid
                else: lo = mid
                if hi - lo < 1e-15: break
            q1, v1 = rk4(G, q, v, act, desc, par, hi, lam)
            inspect(G, q1, v1, act, desc, par, ev, nd, w8, a8)
            accel(G, q1, v1, act, desc, par, lam); friction_power(G, q1, v1, act, desc, par, lam, p1)
            for c in range(NC): aud[c] += 0.5 * hi * (p0[c] + p1[c])
            aud[12] += 0.5 * hi * (b0 + (push(par, v1) - par[5]) * v1[2])
            t += hi; q[:] = q1; v[:] = v1
            touch = np.zeros(NC, np.bool_)
            for c in range(NC):
                if ev[c] == 0: continue
                if ev[c] == 2: act[c] = False
                else:
                    if ev[c] == 3: act[c] = False
                    desc[c] = nd[c]; touch[c] = True
            anyt = False
            for c in range(NC): anyt = anyt or touch[c]
            rec[:] = 0
            if anyt:
                k0 = v[0]**2 / par[0] + v[1]**2 / par[1] + v[2]**2 / par[2]
                if not impact(G, q, v, act, touch, desc, par, rec): bad += 1
                k1 = v[0]**2 / par[0] + v[1]**2 / par[1] + v[2]**2 / par[2]
                for c in range(NC):
                    if touch[c]: aud[6 + c] += 0.5 * (k0 - k1); break
            for c in range(NC):
                if ev[c]:
                    log[nl, 0] = t; log[nl, 1] = c; log[nl, 2] = ev[c]; log[nl, 3] = desc[c, 0]; log[nl, 4] = desc[c, 1]
                    log[nl, 5] = rec[c]; log[nl, 6:9] = q; nl += 1
            if not pick(G, q, v, act, desc, par): bad += 1
        else:
            t += h; q[:] = q1; v[:] = v1
            accel(G, q, v, act, desc, par, lam); friction_power(G, q, v, act, desc, par, lam, p1)
            for c in range(NC): aud[c] += 0.5 * h * (p0[c] + p1[c])
            aud[12] += 0.5 * h * (b0 + (push(par, v) - par[5]) * v[2])
            neg = False
            for c in range(NC):
                if act[c] and lam[c] < 0: neg = True
            if neg:
                was = act.copy()
                if not pick(G, q, v, act, desc, par): bad += 1
                for c in range(NC):
                    if was[c] and not act[c]:
                        log[nl, 0] = t; log[nl, 1] = c; log[nl, 2] = 4; log[nl, 3] = desc[c, 0]; log[nl, 4] = desc[c, 1]
                        log[nl, 5] = 0; log[nl, 6:9] = q; nl += 1
        project(G, q, v, act, desc, par)
        if every and step % every == 0 and nt_ < len(trace):
            accel(G, q, v, act, desc, par, lam)
            trace[nt_, 0] = t; trace[nt_, 1:4] = q; trace[nt_, 4:7] = v; trace[nt_, 7:13] = lam; nt_ += 1
        step += 1
    return nl, nt_, bad, step


# ---------------------------------------------------------------- quasi-static check of the outlines
@njit(cache=True)
def _stop(G, phi, psi0, span, n):
    o = np.zeros(8); a = np.zeros(8, np.int64)
    prev = min(stone_gap(G, 0, phi, psi0, o, a)[0], stone_gap(G, 1, phi, psi0, o, a)[0])
    for i in range(1, n + 1):
        x = psi0 - span * i / n
        cur = min(stone_gap(G, 0, phi, x, o, a)[0], stone_gap(G, 1, phi, x, o, a)[0])
        if cur < 0 <= prev:
            lo, hi = x + span / n, x
            for _ in range(50):
                m = (lo + hi) / 2
                if min(stone_gap(G, 0, phi, m, o, a)[0], stone_gap(G, 1, phi, m, o, a)[0]) < 0: hi = m
                else: lo = m
            s = 0 if stone_gap(G, 0, phi, lo, o, a)[0] < stone_gap(G, 1, phi, lo, o, a)[0] else 1
            g, f, v, k = stone_gap(G, s, phi, lo, o, a)
            return lo, s, f, v
        prev = cur
    return psi0, -1, 0, 0


def wheel_stop(g, phi, psi0, span=radians(26)):
    """Turn the wheel clockwise from psi0 with the lever held until a tooth meets a stone. Returns psi, stone, face, corner."""
    r = _stop(g.pack, phi, psi0, span, 5200)
    if r[1] < 0: raise RuntimeError("the wheel never meets a stone")
    return r


def corner_ids(g):
    d = json.loads((ROOT / "build" / "geometry.json").read_text())["escapement"]
    out = {}
    for i, k in enumerate(("entry", "exit")):
        near = lambda c: int(np.argmin(np.hypot(*(g.stones[i] / 1e-3 - np.array(d["stones"][k][c])).T)))
        out[i] = {"lock": near("locking_corner"), "letoff": near("letoff_corner")}
        n = np.array(d["stones"][k]["normal_locking"]); out[i]["face_lock"] = int(np.argmax(g.ns[i] @ n))
        n = np.array(d["stones"][k]["normal_impulse"]); out[i]["face_imp"] = int(np.argmax(g.ns[i] @ n))
    toe = np.array(d["escape_wheel"]["toe"]) * 1e-3
    out["toe"] = int(np.argmin(np.hypot(*(g.tooth - toe).T)))
    heel = np.array(d["escape_wheel"]["heel"]) * 1e-3
    out["heel"] = int(np.argmin(np.hypot(*(g.tooth - heel).T)))
    out["plane"] = 4 + int(np.argmax(g.nt @ np.array(d["escape_wheel"]["normal_plane"])))
    return out


def check_geometry(g):
    """Walk the lever by hand from bank to bank and read lock, lift, drop, draw and the lift angle off the outlines."""
    ids = corner_ids(g); res = {}
    o, a = np.zeros(8), np.zeros(8, np.int64)
    for s, nm, sg in ((0, "entry", 1.0), (1, "exit", -1.0)):
        phi = sg * g.bank
        psi, st, f, vv = wheel_stop(g, phi, radians(12) * (1 if s == 0 else 0) + radians(3))
        # find the rest position in which this stone holds the wheel
        for shift in np.arange(0, 24, 1.0):
            psi, st, f, vv = wheel_stop(g, phi, radians(shift))
            if st == s: break
        assert st == s and f == ids[s]["face_lock"] and vv == ids["toe"], (nm, st, f, vv)
        rest = psi
        # unlocking: raise the lever until the toe leaves the locking face (first face changes)
        lo, hi = 0.0, g.bank * 2
        def held(dphi):
            p2 = psi_on_lock(g, s, ids, phi - sg * dphi, rest)
            pair_faces(g.tooth, g.nt, g.dt, g.stones[s], g.ns[s], g.ds[s], g.Cw, phi - sg * dphi, tooth_angle(g, s, p2, phi - sg * dphi), o, a)
            return max(o[i] for i in range(8) if i != ids[s]["face_lock"]) <= 1e-12
        for _ in range(50):
            m = (lo + hi) / 2
            if held(m): lo = m
            else: hi = m
        unlock = lo
        psi_u = psi_on_lock(g, s, ids, phi - sg * unlock, rest)
        recoil = degrees(psi_u - rest)
        # impulse: wheel follows the lever; the tooth leaves when the wheel can pass
        psi, n, wheel0 = psi_u, 4000, psi_u
        tot = 2 * g.bank
        d0 = unlock
        first_plane = None
        for i in range(1, n + 1):
            dphi = d0 + (tot - d0) * i / n
            x, st, f, vv = wheel_stop(g, phi - sg * dphi, psi + 1e-7)
            if st != s: break
            if f == ids["plane"] and first_plane is None: first_plane = dphi
            psi = x
        lo, hi = d0 + (tot - d0) * (i - 1) / n, dphi
        for _ in range(40):
            m = (lo + hi) / 2
            x, st, f, vv = wheel_stop(g, phi - sg * m, psi + 1e-7)
            if st == s: lo = m; psi = x
            else: hi = m
        letoff = lo
        land, st, f, vv = wheel_stop(g, phi - sg * hi, psi + 1e-9)
        drop = degrees(psi - land)
        # lock on the other stone at the moment of drop: how far the lever could turn back before the tooth passes the corner
        t = 1 - s
        lo, hi = 0.0, radians(6)
        def held2(dphi):
            ph = phi - sg * letoff + sg * dphi
            p2 = psi_on_lock(g, t, ids, ph, land)
            pair_faces(g.tooth, g.nt, g.dt, g.stones[t], g.ns[t], g.ds[t], g.Cw, ph, tooth_angle(g, t, p2, ph), o, a)
            return max(o[j] for j in range(8) if j != ids[t]["face_lock"]) <= 1e-12
        for _ in range(50):
            m = (lo + hi) / 2
            if held2(m): lo = m
            else: hi = m
        lock2 = lo
        # draw: turning moment on the resting lever, no friction, per unit wheel torque; angle between contact normal and the radius normal
        J, W = np.zeros(3), np.zeros(3)
        gap_, f, vv, k = stone_gap(g.pack, s, phi, rest, o, a)
        row(g.pack, s, f, vv, k, np.array([0, phi, rest]), np.zeros(3), J, W, np.zeros(2), 1e-4)
        cp, sp = np.cos(phi), np.sin(phi); n0 = g.ns[s][ids[s]["face_lock"]]
        nn = np.array([cp * n0[0] - sp * n0[1], sp * n0[0] + cp * n0[1]])
        ang = rest + k * 2 * pi / g.N; u = g.tooth[ids["toe"]]
        X = g.Cw + np.array([np.cos(ang) * u[0] - np.sin(ang) * u[1], np.sin(ang) * u[0] + np.cos(ang) * u[1]])
        draw = degrees(np.arcsin(abs(nn[0] * -X[1] + nn[1] * X[0]) / np.hypot(*X)))
        # impulse split and balance side
        th_in, th_out = jewel_touch(g, phi, sg), jewel_touch(g, phi - sg * letoff, sg, leaving=True)
        res[nm] = dict(rest_psi=degrees(rest), unlock_deg=degrees(unlock), recoil_deg=recoil, lift_deg=degrees(letoff - unlock),
                       pallet_lift_deg=degrees((first_plane or letoff) - unlock), letoff_deg=degrees(letoff), drop_deg=drop,
                       lock_after_drop_deg=degrees(lock2), draw_deg=draw,
                       draw_moment_ratio=float(-J[1] / J[2] * 1.0), theta_first_touch=degrees(th_in), theta_letoff=degrees(th_out),
                       lift_angle_deg=abs(degrees(th_out - th_in)))
    return res


def tooth_angle(g, s, psi, phi):
    o, a = np.zeros(8), np.zeros(8, np.int64)
    k = stone_gap(g.pack, s, phi, psi, o, a)[3]
    return psi + k * 2 * pi / g.N


def psi_on_lock(g, s, ids, phi, near):
    """Wheel angle that keeps the toe exactly on the plane of the locking face."""
    f = ids[s]["face_lock"]; u = g.tooth[ids["toe"]]
    k = tooth_angle(g, s, near, phi) - near
    cp, sp = np.cos(phi), np.sin(phi); n0 = g.ns[s][f]
    n = np.array([cp * n0[0] - sp * n0[1], sp * n0[0] + cp * n0[1]])
    x = near + k
    for _ in range(30):
        c, z = np.cos(x), np.sin(x)
        r = np.array([c * u[0] - z * u[1], z * u[0] + c * u[1]])
        G_ = n @ (g.Cw + r) - g.ds[s][f]; D = n @ np.array([-r[1], r[0]])
        x -= G_ / D
    return x - k


def jewel_touch(g, phi, sg, leaving=False):
    """Balance angle at which the jewel meets the notch wall it pushes (entering) or is pushed by (leaving), lever held at phi."""
    # sg=+1: the balance turns anticlockwise, the jewel travels to +x. It pushes the wall at +x and is pushed by the wall at -x.
    c = (2 if sg > 0 else 3) if not leaving else (3 if sg > 0 else 2)
    J, W = np.zeros(3), np.zeros(3)
    f = lambda th: row(g.pack, c, 0, 0, 0, np.array([th, phi, 0.0]), np.zeros(3), J, W, np.zeros(2), 1e-4)[0]
    # solve near the angle at which the jewel is level with the notch
    th0 = -phi * 4
    xs = np.linspace(radians(-32), radians(32), 1281); ys = np.array([f(x) for x in xs])
    roots = []
    for i in range(len(xs) - 1):
        if ys[i] * ys[i + 1] <= 0:
            lo, hi = xs[i], xs[i + 1]
            for _ in range(50):
                m = (lo + hi) / 2
                if f(lo) * f(m) <= 0: hi = m
                else: lo = m
            if notch_height(g.pack, c, np.array([lo, phi, 0.0])) < g.mouth + 2e-6: roots.append(lo)
    return min(roots, key=lambda r: abs(r - th0))


# ---------------------------------------------------------------- one tick
class Esc:
    def __init__(s, geo=None, P=None, **kw):
        s.g = geo or Geo(); P = P or si(); s.P = P
        s.I = P["balance"]["inertia"]; s.w = pi * P["beat"]["beats_per_hour"] * 3600 / 3600
        s.k = s.I * s.w**2
        T = P["train"]
        s.ratio = (T["barrel"] / T["centre_pinion"]) * (T["centre_wheel"] / T["third_pinion"]) * (T["third_wheel"] / T["fourth_pinion"]) * (T["fourth_wheel"] / T["escape_pinion"])
        s.mu = P["escapement"]["friction_ruby_steel"]; s.e = P["escapement"]["restitution"]
        # train seen from the escape wheel: fourth wheel guessed as a crossed brass wheel, 0.35 mg cm2, over ratio^2
        s.Jtrain = 0.35e-10 / (T["fourth_wheel"] / T["escape_pinion"])**2
        s.h = 1e-6; s.vs = 1e-4; s.veps = 5e-4; s.back = 1.0; s.vb = 0.15
        for k, v in kw.items(): setattr(s, k, v)
        s.ids = corner_ids(s.g)
        s.rest = {}
        for i, sg in ((0, 1.0), (1, -1.0)):
            for shift in np.arange(0, 24, 1.0):
                psi, st, f, vv = wheel_stop(s.g, sg * s.g.bank, radians(shift))
                if st == i: break
            s.rest[i] = psi

    def tick(s, amp, Te, side=0, tend=None, trace=0, damping=0.0):
        """One beat's escapement action. amp: amplitude the free balance arrives with (rad). Balance losses off unless damping."""
        g = s.g; sg = 1.0 if side == 0 else -1.0
        th = -sg * radians(26)
        if amp <= radians(26.5): return dict(ok=False, why="amplitude smaller than the lift")
        q = np.array([th, sg * g.bank, s.rest[side]]); v = np.array([sg * s.w * np.sqrt(amp**2 - th**2), 0.0, 0.0])
        o, a = np.zeros(8), np.zeros(8, np.int64)
        gp, f, vv, k = stone_gap(g.pack, side, q[1], q[2], o, a)
        desc = np.zeros((NC, 3), np.int64); desc[side] = (f, vv, k)
        act = np.zeros(NC, np.bool_); act[side] = True; act[4 if side == 0 else 5] = True
        par = np.array([1 / s.I, 1 / s.g.Jl, 1 / (s.g.Je + s.Jtrain), s.k, damping, Te, s.e, s.mu, s.mu, s.vs, s.veps, s.back, s.vb])
        log = np.zeros((4000, 9)); tr = np.zeros((200000 if trace else 1, 13))
        E0 = 0.5 * s.I * v[0]**2 + 0.5 * s.k * th**2; ph0 = np.arctan2(s.w * th, v[0])
        tend = tend or 0.030 * max(1.0, radians(270) / amp * 0.8)
        psi0 = q[2]; aud = np.zeros(13)
        nl, nt_, bad, st = run(g.pack, q, v, desc, act, par, s.h, tend, log, tr, trace, aud)
        E1 = 0.5 * s.I * v[0]**2 + 0.5 * s.k * q[0]**2
        ph1 = np.arctan2(s.w * q[0] * sg, v[0] * sg); ph0 = np.arctan2(s.w * th * sg, sg * sg * abs(s.w * np.sqrt(amp**2 - th**2)))
        delay = (tend - (ph1 - ph0) / s.w)
        L = log[:nl]
        other = 1 - side
        # held by the other stone, over on the other side. It need not lie on the banking: with friction above tan(draw) it stays where it stops.
        done = bool(act[other] and sg * q[1] < -0.6 * g.bank); banked = bool(act[5 if side == 0 else 4])
        r = dict(ok=done and v[0] * sg > 0, banked=banked, dE=E1 - E0, delay=delay, turned=psi0 - q[2], work=Te * (psi0 - q[2]), log=L, bad=bad, steps=st,
                 trace=tr[:nt_], q=q, v=v, act=act, side=side, amp_out=np.sqrt(2 * E1 / s.k))
        KE = 0.5 * s.g.Jl * v[1]**2 + 0.5 * (s.g.Je + s.Jtrain) * v[2]**2
        r["audit"] = aud; r["left"] = KE; r["unaccounted"] = r["work"] - r["dE"] - aud.sum() - KE
        r["eff"] = r["dE"] / (Te * pi / s.g.N)
        r["rate"] = -delay * 86400 * s.w / pi
        return r

    def phases(s, r):
        """Name the moments of the tick from the log."""
        side = r["side"]; o = 1 - side; L = r["log"]; ids = s.ids
        push, drive = (2, 3) if side == 0 else (3, 2)
        first = lambda m: L[np.argmax(m)] if m.any() else None
        c, kd, f = L[:, 1], L[:, 2], L[:, 3]
        t = {}
        a = first((c == push) & (kd == 1)); t["jewel meets the fork"] = a
        a = first((c == side) & (kd == 2) & (f == ids[side]["face_lock"]))
        if a is None: a = first((c == side) & (f != ids[side]["face_lock"]) & (L[:, 0] > 0))
        t["tooth leaves the locking face"] = a
        t0 = a[0] if a is not None else 0
        t["tooth strikes the impulse face"] = first((c == side) & (kd == 1) & (L[:, 0] >= t0) & (f != ids[side]["face_lock"]))
        t["fork strikes the jewel"] = first((c == drive) & (kd == 1) & (L[:, 0] >= t0))
        m = (c == side) & (f != ids[side]["face_lock"])
        t["tooth lets go of the stone"] = L[np.where(m)[0][-1]] if m.any() else None
        t["next tooth lands on the other stone"] = first((c == o) & (kd == 1))
        t["lever meets the banking"] = first((c == (5 if side == 0 else 4)) & (kd == 1))
        m = (c == (5 if side == 0 else 4)) | (c == o)
        t["all still"] = L[np.where(m)[0][-1]] if m.any() else None
        return t


    def beat(s, amp, Te):
        """Mean of the two pallets."""
        a, b = s.tick(amp, Te, 0), s.tick(amp, Te, 1)
        return dict(ok=a["ok"] and b["ok"], dE=(a["dE"] + b["dE"]) / 2, delay=(a["delay"] + b["delay"]) / 2,
                    eff=(a["eff"] + b["eff"]) / 2, rate=(a["rate"] + b["rate"]) / 2, dEs=(a["dE"], b["dE"]), delays=(a["delay"], b["delay"]))


def table(E, amps_deg, Tes):
    """Both stones' mean over amplitude (deg) and escape torque."""
    dE, dl = [], []
    for T in Tes:
        z = [E.beat(radians(A), T) for A in amps_deg]
        if not all(r["ok"] for r in z): raise SystemExit(f"escapement2: does not run at {T*1e6:.2f} uN m and {[A for A, r in zip(amps_deg, z) if not r['ok']]} deg")
        dE.append([r["dE"] * 1e6 for r in z]); dl.append([r["delay"] * 1e6 for r in z])
    return dict(amp_deg=[float(a) for a in amps_deg], Te=[float(t) for t in Tes], dE_uJ=dE, delay_us=dl)


def report_tick(E, amp, Te, out):
    for side, nm in ((0, "entry"), (1, "exit")):
        r = E.tick(amp, Te, side); ph = E.phases(r)
        a = ph["jewel meets the fork"][0]
        print(f"\n{nm} stone, {degrees(amp):.0f} deg, escape torque {Te*1e6:.3f} uN m: energy to the balance {r['dE']*1e6:.4f} uJ, efficiency {r['eff']:.1%}, delay {r['delay']*1e6:.1f} us")
        rows = []
        for k, l in ph.items():
            if l is None: continue
            unit = "rad/s" if "banking" in k else "mm/s"
            sp = l[5] if unit == "rad/s" else l[5] * 1e3
            print(f"   {(l[0]-a)*1e3:7.3f} ms  balance {degrees(l[6]):7.2f}  lever {degrees(l[7]):6.2f}  {k}" + (f", at {sp:.1f} {unit}" if l[5] else ""))
            rows.append(dict(event=k, t_ms=(l[0] - a) * 1e3, theta_deg=degrees(l[6]), phi_deg=degrees(l[7]), speed=sp, unit=unit))
        au = r["audit"] * 1e6; o = 1 - side; W = r["work"] * 1e6
        lost = {"sliding on the driving stone": au[side], "sliding on the locking stone after drop": au[o], "sliding in the notch": au[2] + au[3],
                "knocks at the stones": au[6] + au[7], "knocks at the jewel": au[8] + au[9], "knocks at the banking": au[10] + au[11], "train pushed back": au[12],
                "still moving at the end": r["left"] * 1e6}
        print("   where the wheel's work went: " + ", ".join(f"{k} {v/W:.1%}" for k, v in lost.items()) + f", unaccounted {r['unaccounted']*1e6/W:.2%}")
        lift = abs(rows[4]["theta_deg"] - rows[0]["theta_deg"])
        print(f"   lift angle read from the run: {lift:.2f} deg; unlock to drop {rows[4]['t_ms']-rows[1]['t_ms']:.2f} ms; first knock to last still {rows[-1]['t_ms']:.2f} ms")
        out[nm] = dict(events=rows, dE_uJ=r["dE"] * 1e6, eff=r["eff"], delay_us=r["delay"] * 1e6, lift_deg=lift, work_uJ=W,
                       lost_uJ=lost, unaccounted_uJ=r["unaccounted"] * 1e6, tick_ms=rows[4]["t_ms"], unlock_to_drop_ms=rows[4]["t_ms"] - rows[1]["t_ms"])


def fine(E, Te, first):
    """The slow questions. Results are kept with the mark of the inputs they were run on."""
    from escmap import EscMap
    g, P, R = E.g, E.P, {"stamp": stamp()}; h = E.h
    print("\nDoes the step matter? entry stone, 270 deg:"); R["steps"] = []
    for x in (8e-6, 4e-6, 1e-6, 5e-7):
        E.h = x; r = E.tick(radians(270), Te, 0); R["steps"].append([x, r["dE"] * 1e6, r["delay"] * 1e6]); print(f"   step {x*1e6:.1f} us: energy {r['dE']*1e6:.7f} uJ, delay {r['delay']*1e6:.5f} us")
    E.h = h
    print("\nWhat the assumed numbers are worth (mean of both stones, 270 deg):"); R["sensitivity"] = {}
    def show(nm, F):
        b = F.beat(radians(270), Te); R["sensitivity"][nm] = [b["eff"], b["rate"]]; print(f"   {nm:42s} efficiency {b['eff']:.1%}  rate {b['rate']:+.1f} s/day")
    show("as the file says", E)
    for mu in (0.08, 0.16, 0.20): show(f"friction {mu}", Esc(g, P, mu=mu))
    for e in (0.0, 0.6): show(f"restitution {e}", Esc(g, P, e=e))
    show("knocks under 5 mm/s do not bounce", Esc(g, P, veps=5e-3)); show("friction smoothed ten times wider", Esc(g, P, vs=1e-3))
    show("heavier train, ten times", Esc(g, P, Jtrain=10 * E.Jtrain))
    print("\nA table twice as dense against the first:")
    A = [170, 185, 215, 230, 245, 265, 290, 310, 335, 355]; T = np.sqrt(first.T[1:] * first.T[:-1]); D = table(E, A, T); R["map_check"] = D
    w1 = max(abs(first.dE(t, radians(x)) * 1e6 / D["dE_uJ"][i][j] - 1) for i, t in enumerate(T) for j, x in enumerate(A))
    w2 = max(abs(first.delay(t, radians(x)) * 1e6 - D["delay_us"][i][j]) for i, t in enumerate(T) for j, x in enumerate(A)) * 1e-6 * 86400 / 0.2
    R["map_worst"] = [w1, w2]; print(f"   between its points the table is out by at most {w1:.2%} in energy and {w2:.2f} s/day in rate")
    return R


def grid_mark(E):
    """Mark of what the tables depend on: the outlines and masses this file reads (not guard pin, horns or looks), frictions, beat, steps."""
    import hashlib
    geo = [np.round(np.asarray(x, float), 12).ravel().tolist() for x in E.g.pack] + [float(E.g.Jl), float(E.g.Je)]
    return hashlib.sha1(json.dumps([geo, [float(x) for x in (E.I, E.w, E.mu, E.e, E.Jtrain, E.h, E.vs, E.veps, E.vb)]], sort_keys=True).encode()).hexdigest()[:12]


def main():
    from escmap import EscMap
    t0 = time.time(); g = Geo(); geo = check_geometry(g); R = {"stamp": stamp(), "teeth": g.N, "geometry": geo}
    P = si(); st = g.stated
    print("Read off the outlines by my own walk (deg), against what the outline's author states:")
    for nm, d in geo.items():
        print(f"  {nm:5s} lock {d['lock_after_drop_deg']:.2f} ({st['lock']}), total lock from bank {d['unlock_deg']:.2f} ({st['lock']+st['run_to_bank']}), lift {d['lift_deg']:.2f} ({st['lever_lift']}) of which stone {d['pallet_lift_deg']:.2f},"
              f" drop {d['drop_deg']:.2f} ({st['drop']}), draw {d['draw_deg']:.1f} at rest, recoil {d['recoil_deg']:.2f}, lift angle {d['lift_angle_deg']:.2f} ({st['balance_lift']})")
    E = Esc(g, P); E.h, E.vs = 8e-6, 5e-4      # --fine shows that this step gives the same answer as one sixteen times shorter
    hand = json.loads((HERE / "hand.json").read_text())
    eta_t = hand["train_efficiency"]["value"]
    M0 = P["mainspring"]["torque_half_turn_let_down_max"]
    Te = M0 / E.ratio * eta_t
    R["escape_torque_full"] = Te; R["train_efficiency"] = eta_t
    R["tick_270"] = {}; report_tick(E, radians(270), Te, R["tick_270"])
    dr = min(d["draw_deg"] for d in geo.values()); R["friction_that_kills_draw"] = float(np.tan(radians(dr)))
    print(f"\nDraw is {dr:.1f} deg on the weaker stone with the tooth at rest: friction above {np.tan(radians(dr)):.3f} leaves the lever off its banking.")
    old = HERE / "escapement2.json"; old = json.loads(old.read_text()) if old.exists() else {}
    back = hand["train_back_ratio"]["value"]; B = Esc(g, P, h=E.h, vs=E.vs, back=back); mark = grid_mark(E)
    # The two tables take most of the time and depend on the outlines, the frictions at the stones, the inertias and the beat, not on the train. Kept while those stay.
    kept = "map_back" in old and old.get("grid_mark") == mark and old["map"]["Te"][0] < 0.6 * Te and old["map"]["Te"][-1] > 1.15 * Te and "--fine" not in sys.argv
    if kept: R["map"], R["map_back"] = old["map"], old["map_back"]; print("\nThe tables below are kept from an earlier run: nothing they depend on has changed.")
    else:
        A, Ts = [160, 180, 200, 240, 280, 320, 360], Te * np.array([0.55, 0.75, 1.0, 1.25])
        R["map"] = table(E, A, Ts); R["map_back"] = {"back": back, **table(B, A, Ts)}
    R["grid_mark"] = mark; m, m2 = EscMap(R["map"], g.N), EscMap(R["map_back"], g.N); A, Ts = R["map"]["amp_deg"], R["map"]["Te"]
    def show(m):
        print("   torque uN m  " + "".join(f"{x:15.0f}" for x in A))
        for T in Ts: print(f"   {T*1e6:9.3f}    " + "".join(f"{m.eff(T, radians(x)):8.1%}{-m.delay(T, radians(x))*86400*E.w/pi:7.1f}" for x in A))
    print("\nEfficiency (energy to the balance over torque x 12 deg), and the rate shift from the escapement alone, s/day:"); show(m)
    # The same with the train's friction turned round while the lever drives the wheel back (the draw does that at every unlocking).
    # My first version left it out. The live engine has it; compare.py shows what it is worth.
    print(f"\nThe same, with the train pushing back {back:.2f} times as hard as it pushes on while the wheel recoils:")
    R["tick_270_back"] = {}; report_tick(B, radians(270), Te, R["tick_270_back"])
    print(f"\nThe table with {R['map_back']['back']:.2f}:"); show(m2)
    R["fine"] = fine(E, Te, m) if "--fine" in sys.argv else old.get("fine")
    (HERE / "escapement2.json").write_text(json.dumps(R, indent=1, default=float) + "\n")
    print(f"\nwrote escapement2.json in {time.time()-t0:.0f} s")


if __name__ == "__main__":
    main()
