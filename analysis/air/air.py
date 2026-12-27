"""Air round a turning ring, solved in the r, z section. Library; run bench.py and watch.py.

Unknowns: W = w/r, the air's own turning speed, and the slow flow u (outward) and v (up) that the turning throws up, with the pressure that keeps the air from piling up.
    r2 dW/dt  = nu [ (1/r) d(r3 dW/dr)/dr + r2 d2W/dz2 ] - div(U r2 W) + arms
    du/dt     = nu (lap u - u/r2) - dp/dr + W2 r - U.grad u + arms,   dv/dt = nu lap v - dp/dz - U.grad v + arms,   div U = 0
Leave u, v out (throwing=False) and it is the plain swirl equation dw/dt = nu (lap w - w/r2).
Finite volumes on a staggered grid whose lines lie on the edges of the ring, walls half a cell from the last point, so the twist handed to the air is
exactly the flux through the faces of the ring. Friction implicit, carrying explicit (second order), pressure by projection. SI inside, mm outside.
Arms: they are not round, so they enter as a drag on the air they sweep through, spread round the circle: three bars across the stream, drag number
1 + 10 Re^(-2/3) (White, Viscous Fluid Flow, for a round bar) on their thickness. That number is the one guess in here: `arm_factor`.
"""
import json, sys
from pathlib import Path
import numpy as np
from scipy.ndimage import label
from scipy.sparse import coo_matrix, identity, diags
from scipy.sparse.linalg import splu
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis/air"))
P = json.loads((ROOT / "build/params.json").read_text()); S = P["stack"]
RING = dict(zb=S["balance_rim_bottom"], h=S["balance_rim_height"], w=S["balance_rim_width"], Ro=P["balance"]["outer_diameter"] / 2, arm=S["balance_arm_thickness"], hub=0.4, arms=3)
I_BALANCE = P["balance"]["inertia"] * 1e-10
MU, RHO = 1.813e-5, 1.204                                            # 20 C, 1013 hPa


def lines(marks, size):
    """Grid lines through all marks, spacing about size(middle) between them."""
    out = [marks[0]]
    for a, b in zip(marks[:-1], marks[1:]):
        x = a
        cuts = max(1, int(np.ceil((b - a) / size((a + b) / 2) - 1e-9)))
        out += list(a + (b - a) * np.arange(1, cuts + 1) / cuts)
    return np.array(out)


class Section:
    def __init__(self, solid, h=0.05, top=6.0, rout=11.0, ring=RING, floor=-2.15, marks_r=(), marks_z=(), arm_factor=1.0, mu=MU, rho=RHO, throwing=True, arms=True):
        """solid(r, z) -> True where a fixed part is, r and z in mm (arrays)."""
        Ri, Ro, zb, zt = ring["Ro"] - ring["w"], ring["Ro"], ring["zb"], ring["zb"] + ring["h"]
        fine = lambda x, a, b: h if a < x < b else 2 * h if a - 1.5 < x < b + 1.5 else 4 * h
        near = lambda xs, lo, hi: sorted({round(float(x), 4) for x in xs if lo <= x <= hi})
        steps = lambda a, b, d: list(np.arange(a, b, d))
        rf = lines(near([0, ring["hub"], Ri, Ro, rout, *marks_r, *steps(1, 5.4, 1), 5.5, 8.5, 9.5], 0, rout), lambda x: fine(x, 5.5, 8.5)) * 1e-3
        zf = lines(near([floor, zb, zb + ring["arm"], zt, top, *marks_z, 1.3, 2.0, 3.0, 4.0], floor, top), lambda x: fine(x, -0.95, 1.3)) * 1e-3
        self.rf, self.zf, self.rc, self.zc = rf, zf, (rf[1:] + rf[:-1]) / 2, (zf[1:] + zf[:-1]) / 2
        self.dr, self.dz = np.diff(rf), np.diff(zf); nr, nz = len(self.rc), len(self.zc); self.shape = (nr, nz)
        self.nu, self.mu, self.rho, self.throwing = mu / rho, mu, rho, throwing
        RR, ZZ = np.meshgrid(self.rc * 1e3, self.zc * 1e3, indexing="ij")
        rim = (RR > Ri) & (RR < Ro) & (ZZ > zb) & (ZZ < zt); hub = RR < ring["hub"]
        wall = solid(RR, ZZ) & ~rim
        self.turning, air = rim | hub, ~(rim | hub | wall)
        lab, n = label(air); keep = np.zeros_like(air)                # pockets the ring does not touch are of no interest
        edge = np.zeros_like(rim); edge[1:] |= rim[:-1]; edge[:-1] |= rim[1:]; edge[:, 1:] |= rim[:, :-1]; edge[:, :-1] |= rim[:, 1:]
        for k in set(lab[edge & air]) - {0}: keep |= lab == k
        self.air, self.rim, self.wall = keep, rim, ~(keep | rim | hub)
        self.arm = keep & (RR > ring["hub"]) & (RR < Ri) & (ZZ > zb) & (ZZ < zb + ring["arm"]) & arms
        self.n_arms, self.arm_h, self.arm_factor = ring["arms"], ring["arm"] * 1e-3, arm_factor
        self._swirl(); self.dt = None
        self.W = np.zeros(self.shape); self.u = np.zeros((nr + 1, nz)); self.v = np.zeros((nr, nz + 1)); self.old = None

    # ---- the swirl -----------------------------------------------------------------------------------------------------
    def _swirl(self):
        nr, nz = self.shape; ix = -np.ones(self.shape, int); ix[self.air] = np.arange(self.air.sum()); self.ix = ix
        gr = np.zeros((nr + 1, nz)); gz = np.zeros((nr, nz + 1))      # conductance of the faces, per nu: twist per difference of W, over 2 pi
        a = self.air; r3 = self.rf[1:-1, None] ** 3 * self.dz[None, :]
        d = (self.dr[1:, None] * a[1:] + self.dr[:-1, None] * a[:-1]) / 2                       # to a wall only the half cell on the air's side counts
        gr[1:-1] = np.where(a[1:] | a[:-1], r3 / np.where(d > 0, d, 1), 0)
        A = self.rc[:, None] ** 3 * self.dr[:, None]; dd = (self.dz[None, 1:] * a[:, 1:] + self.dz[None, :-1] * a[:, :-1]) / 2
        gz[:, 1:-1] = np.where(a[:, 1:] | a[:, :-1], A / np.where(dd > 0, dd, 1), 0)
        gr[-1] = np.where(a[-1], self.rf[-1] ** 3 * self.dz / (self.dr[-1] / 2), 0)
        gz[:, 0] = np.where(a[:, 0], A[:, 0] / (self.dz[0] / 2), 0); gz[:, -1] = np.where(a[:, -1], A[:, 0] / (self.dz[-1] / 2), 0)
        self.gr, self.gz = gr, gz; self.m = self.rc[:, None] ** 3 * self.dr[:, None] * self.dz[None, :]                     # moment of the cell, over 2 pi rho
        I, J, V = [], [], []; diag = np.zeros(a.sum()); b = np.zeros(a.sum()); turn = self.turning
        def side(g, me, other_ix, other_turn):
            nonlocal b
            k = ix[me]; ok = k >= 0; k, g, o, t = k[ok], g[ok], other_ix[ok], other_turn[ok]; diag[k] += 0; np.add.at(diag, k, g)
            q = o >= 0; I.extend(k[q]); J.extend(o[q]); V.extend(-g[q]); np.add.at(b, k[t], g[t])
        pad = lambda M, fill: np.pad(M, 1, constant_values=fill); ip, tp = pad(ix, -1), pad(turn, False); all_ = np.ones(self.shape, bool)
        i, j = np.nonzero(all_); me = (i, j)
        for g, o, t in ((gr[1:], ip[2:, 1:-1], tp[2:, 1:-1]), (gr[:-1], ip[:-2, 1:-1], tp[:-2, 1:-1]), (gz[:, 1:], ip[1:-1, 2:], tp[1:-1, 2:]), (gz[:, :-1], ip[1:-1, :-2], tp[1:-1, :-2])):
            side(g[me], me, o[me], t[me])
        N = a.sum(); self.K = (coo_matrix((V, (I, J)), (N, N)) + diags(diag)).tocsc(); self.b = b; self.M = self.m[a]

    def ring_twist(self, W, Om):
        """Torque the ring gives the air, N m, from the flux through its faces."""
        F = np.where(self.air, W, 0); R = self.rim; a = self.air; t = 0.0
        t += (self.gr[1:-1] * ((R[:-1] & a[1:]) * (Om - F[1:]) + (R[1:] & a[:-1]) * (Om - F[:-1]))).sum()
        t += (self.gz[:, 1:-1] * ((R[:, :-1] & a[:, 1:]) * (Om - F[:, 1:]) + (R[:, 1:] & a[:, :-1]) * (Om - F[:, :-1]))).sum()
        return 2 * np.pi * self.mu * t

    def arm_rate(self, W, Om, v=None):
        """1/s: how fast the arms pull the air they sweep to their own speed."""
        r = self.rc[:, None]; rel = np.sqrt(((Om - W) * r) ** 2 + (0 if v is None else v ** 2)) + 1e-9; Re = rel * self.arm_h / self.nu
        return np.where(self.arm, self.arm_factor * self.n_arms * 0.5 * (1 + 10 * Re ** (-2 / 3)) * rel / (2 * np.pi * r), 0)

    def arm_twist(self, W, Om, k):
        return 2 * np.pi * self.rho * (k * self.m * (Om - W))[self.arm].sum()

    def still(self, Om=1.0, freq=None, turns=60):
        """Plain swirl, no throwing: steady at Om, or swinging with peak speed Om at freq (complex). Arms by repeated solving. -> ring, arms, moment of the air carried along (kg m2)"""
        W = np.zeros(self.shape, complex); w = 2 * np.pi * (freq or 0); k = self.arm_rate(abs(W), Om)
        for it in range(turns):
            A = self.nu * self.K + diags((k[self.air] + 1j * w) * self.M); x = splu(A.tocsc().astype(complex)).solve((self.nu * self.b * Om + (k[self.air] * self.M) * Om).astype(complex))
            new = np.zeros(self.shape, complex); new[self.air] = x; new[self.turning] = Om
            k2 = self.arm_rate(abs(new - Om) * -1 + Om, Om) * (1 if not freq else 0.85); step = np.abs(new - W).max() / Om; W = new   # 0.85: mean of |cos|^3 over mean of cos^2, for a drag that grows with the square
            k = 0.5 * (k + k2)
            if step < 1e-5: break
        tr = self.ring_twist(W, Om); ta = self.arm_twist(W, Om, k); self.W = W.real
        return dict(ring=tr.real / Om, arms=ta.real / Om, carried=(tr + ta).imag / Om / w if w else 0.0, its=it)

    # ---- the whole flow -------------------------------------------------------------------------------------------------
    def _flow(self, dt):
        self.dt = dt; nr, nz = self.shape; a = self.air; nu = self.nu
        self.LW = splu((nu * dt * self.K + diags(self.M)).tocsc())
        self.fu = np.zeros((nr + 1, nz), bool); self.fu[1:-1] = a[1:] & a[:-1]; self.fv = np.zeros((nr, nz + 1), bool); self.fv[:, 1:-1] = a[:, 1:] & a[:, :-1]
        drf = np.r_[self.dr[0], (self.dr[1:] + self.dr[:-1]) / 2, self.dr[-1]]; dzf = np.r_[self.dz[0], (self.dz[1:] + self.dz[:-1]) / 2, self.dz[-1]]; self.drf, self.dzf = drf, dzf
        def lap(mask, xr, xz, wr_face, r_here, hr, hz, dist_r, dist_z, half_r, half_z, extra):
            """friction matrix of a velocity living on `mask`; a missing neighbour is a wall at the half distance (or the neighbouring line itself along its own direction)"""
            ix = -np.ones(mask.shape, int); ix[mask] = np.arange(mask.sum()); ip = np.pad(ix, 1, constant_values=-1); i, j = np.nonzero(mask); me = ix[i, j]
            I, J, V, D = [], [], [], np.zeros(mask.sum())
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                o = ip[i + 1 + di, j + 1 + dj]; has = o >= 0
                if di: c = wr_face(i, di) / (r_here[i] * hr[i]) / np.where(has, dist_r(i, di), half_r(i, di))
                else: c = 1 / hz[j] / np.where(has, dist_z(j, dj), half_z(j, dj))
                D[me] += c; I.extend(me[has]); J.extend(o[has]); V.extend(-c[has])
            D += extra[i] if extra is not None else 0
            return (coo_matrix((V, (I, J)), (mask.sum(),) * 2) + diags(D)).tocsc()
        rc, rf, d_r, d_z = self.rc, self.rf, self.dr, self.dz
        cz = np.r_[self.zc]; gapz = lambda j, s: np.where(s > 0, dzf[np.minimum(j + 1, nz)], dzf[j])
        gapr = lambda i, s: np.where(s > 0, drf[np.minimum(i + 1, nr)], drf[i])
        rs = np.maximum(rf, 1e-9)
        Au = lap(self.fu, None, None, lambda i, s: np.where(s > 0, rc[np.minimum(i, nr - 1)], rc[np.maximum(i - 1, 0)]), rs, drf, d_z,
                 lambda i, s: np.where(s > 0, d_r[np.minimum(i, nr - 1)], d_r[np.maximum(i - 1, 0)]), lambda j, s: gapz(j, s), lambda i, s: np.where(s > 0, d_r[np.minimum(i, nr - 1)], d_r[np.maximum(i - 1, 0)]), lambda j, s: d_z[j] / 2, 1 / rs ** 2)
        Av = lap(self.fv, None, None, lambda i, s: np.where(s > 0, rf[i + 1], rf[i]), rc, d_r, dzf,
                 lambda i, s: gapr(i, s), lambda j, s: np.where(s > 0, d_z[np.minimum(j, nz - 1)], d_z[np.maximum(j - 1, 0)]), lambda i, s: d_r[i] / 2, lambda j, s: np.where(s > 0, d_z[np.minimum(j, nz - 1)], d_z[np.maximum(j - 1, 0)]), None)
        self.LU = splu((identity(Au.shape[0]) + dt * nu * Au).tocsc()); self.LV = splu((identity(Av.shape[0]) + dt * nu * Av).tocsc())
        ix = self.ix; N = a.sum(); I, J, V = [], [], []; D = np.zeros(N)
        cu = np.where(self.fu, rs[:, None] * d_z[None, :] / drf[:, None], 0); cv = np.where(self.fv, rc[:, None] * d_r[:, None] / dzf[None, :], 0)
        i, j = np.nonzero(self.fu); p, q, c = ix[i - 1, j], ix[i, j], cu[i, j]; I += [*p, *q]; J += [*q, *p]; V += [*-c, *-c]; np.add.at(D, p, c); np.add.at(D, q, c)
        i, j = np.nonzero(self.fv); p, q, c = ix[i, j - 1], ix[i, j], cv[i, j]; I += [*p, *q]; J += [*q, *p]; V += [*-c, *-c]; np.add.at(D, p, c); np.add.at(D, q, c)
        self.LP = splu((coo_matrix((V, (I, J)), (N, N)) + diags(D + 1e-9 * D.max())).tocsc())
        self.xu, self.xv = np.nonzero(self.fu), np.nonzero(self.fv)

    def _carry(self, W, u, v):
        """What the flow carries: of W (as a flux balance, over the cell's moment), of u and of v."""
        r3u = self.rf[:, None] ** 3 * self.dz[None, :] * u; Wf = np.zeros_like(u); Wf[1:-1] = (W[1:] * self.dr[:-1, None] + W[:-1] * self.dr[1:, None]) / (self.dr[1:, None] + self.dr[:-1, None])
        r3v = self.rc[:, None] ** 3 * self.dr[:, None] * v; Wg = np.zeros_like(v); Wg[:, 1:-1] = (W[:, 1:] * self.dz[None, :-1] + W[:, :-1] * self.dz[None, 1:]) / (self.dz[None, 1:] + self.dz[None, :-1])
        cW = (np.diff(r3u * Wf, axis=0) + np.diff(r3v * Wg, axis=1)) / self.m
        vu = np.zeros_like(u); vu[1:-1] = (v[1:, 1:] + v[1:, :-1] + v[:-1, 1:] + v[:-1, :-1]) / 4; uv = np.zeros_like(v); uv[:, 1:-1] = (u[1:, 1:] + u[1:, :-1] + u[:-1, 1:] + u[:-1, :-1]) / 4
        cu, cv = np.zeros_like(u), np.zeros_like(v)
        cu[1:-1] = u[1:-1] * (u[2:] - u[:-2]) / (self.dr[1:] + self.dr[:-1])[:, None]
        U = np.pad(u, ((0, 0), (1, 1))); z = np.r_[self.zc[0] - self.dz[0], self.zc, self.zc[-1] + self.dz[-1]]; cu += vu * (U[:, 2:] - U[:, :-2]) / (z[2:] - z[:-2])[None, :]
        cv[:, 1:-1] = v[:, 1:-1] * (v[:, 2:] - v[:, :-2]) / (self.dz[1:] + self.dz[:-1])[None, :]
        X = np.pad(v, ((1, 1), (0, 0))); r = np.r_[self.rc[0] - self.dr[0], self.rc, self.rc[-1] + self.dr[-1]]; cv += uv * (X[2:] - X[:-2]) / (r[2:] - r[:-2])[:, None]
        return cW, cu, cv

    def step(self, Om, dt):
        """One step to a time when the ring turns at Om. -> torque of the ring and of the arms on the air"""
        if self.dt != dt: self._flow(dt); self.old = None
        a, W, u, v = self.air, self.W, self.u, self.v; W[self.turning] = Om
        c = self._carry(W, u, v) if self.throwing else (0 * W, 0 * u, 0 * v); o = self.old or c; ex = [1.5 * x - 0.5 * y for x, y in zip(c, o)]; self.old = c
        k = self.arm_rate(W, Om, (v[:, 1:] + v[:, :-1]) / 2) * dt
        x = self.LW.solve(((W - dt * ex[0]) * self.m)[a] + self.nu * dt * self.b * Om); N = np.zeros(self.shape); N[a] = x
        k2 = k / (1 + k); ta = 2 * np.pi * self.rho * (k2 * self.m * (Om - N))[self.arm].sum() / dt; N = N + k2 * (Om - N); N[self.turning] = Om; N[self.wall] = 0
        if self.throwing:
            r = self.rf[:, None]; C = np.zeros_like(u); w2 = N * N; C[1:-1] = (w2[1:] * self.dr[:-1, None] + w2[:-1] * self.dr[1:, None]) / (self.dr[1:, None] + self.dr[:-1, None]) * r[1:-1]
            A, B = np.zeros_like(u), np.zeros_like(v); A[self.xu] = self.LU.solve((u + dt * (C - ex[1]))[self.xu]); B[self.xv] = self.LV.solve((v - dt * ex[2])[self.xv])
            ku = np.zeros_like(u); ku[1:-1] = (k[1:] + k[:-1]) / 2; kv = np.zeros_like(v); kv[:, 1:-1] = (k[:, 1:] + k[:, :-1]) / 2; A /= 1 + ku; B /= 1 + kv
            div = np.diff(self.rf[:, None] * A, axis=0) * self.dz[None, :] + np.diff(B, axis=1) * self.rc[:, None] * self.dr[:, None]
            p = np.zeros(self.shape); p[a] = self.LP.solve(-div[a])
            A[1:-1] -= np.where(self.fu[1:-1], np.diff(p, axis=0) / self.drf[1:-1, None], 0); B[:, 1:-1] -= np.where(self.fv[:, 1:-1], np.diff(p, axis=1) / self.dzf[None, 1:-1], 0)
            self.u, self.v = A, B
        self.W = N
        return self.ring_twist(N, Om), ta

    def settle(self, Om, dt=2e-4, tol=2e-3, longest=4.0, every=0.1):
        """Turn at one speed until the torque stands still. -> ring, arms (N m), time it took"""
        last, n, t = None, round(every / dt), 0.0
        while t < longest - 1e-9:                                     # if it never stands still (eddies), the mean of the last stretch is what counts
            q = np.mean([self.step(Om, dt) for _ in range(n)], 0); t += every
            if last and abs(sum(q) - last) < tol * sum(q): break
            last = sum(q)
        return (*map(float, q), t)

    def swing(self, amp, freq=2.5, dt=2e-4, periods=3):
        """Swing by amp rad at freq. -> work a period of ring and arms (J), the drag a plain viscous brake would need (N m s), air carried along (kg m2), period by period"""
        n = round(1 / freq / dt); dt = 1 / freq / n; w = 2 * np.pi * freq; rows = []
        for p in range(periods):
            E = np.zeros(2); G = 0.0
            for i in range(1, n + 1):
                t = i * dt; Om = amp * w * np.cos(w * t); q = np.array(self.step(Om, dt)); E += q * Om * dt; G += q.sum() * -np.sin(w * t) * dt
            rows.append(dict(ring_J=E[0], arms_J=E[1], ring=E[0] / (np.pi * amp ** 2 * w), arms=E[1] / (np.pi * amp ** 2 * w), carried=G * 2 * freq / (amp * w * w)))
        return rows
