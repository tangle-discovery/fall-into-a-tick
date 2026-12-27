#!/usr/bin/env python3
"""Second code for the hairspring: one planar elastica, minimum of energy over a smooth spline.

The unknown is the tangent angle of the strip, psi(s) = psi0(s) + theta (1 - s/L) + u(s). u is a quintic B-spline that vanishes
at both ends (the collet turns the inner end by theta, the stud holds the outer end). The staff stays in its jewels, so the
strip must also end where the stud is: two conditions, whose multipliers are the force between spring and staff.
The energy  1/2 EI (psi' - kappa0)^2 + weight  is made stationary by Newton's method with Gauss quadrature. No rods, no joints.

    python hairspring2.py      torque, centre of mass, side force, gravity, rate; writes hairspring2.json
"""
import json, sys, time
from math import pi, radians, degrees
from pathlib import Path
import numpy as np
from scipy.interpolate import BSpline
from scipy.linalg import solve_banded
from inputs import si, G, stamp

HERE = Path(__file__).resolve().parent


def smooth5(x):
    x = np.clip(x, 0, 1); return x**3 * (10 - 15 * x + 6 * x * x)


class Spring:
    """The spring as drawn: flat spiral, dogleg, arc about the staff through the index pins to the stud.

    end = "pins": the strip is held fast at the index pins (the sum every textbook does).
    end = "play": it is held at the stud and the pins only stop it when it has crossed their clear space.
    end = "stud": no index.
    Thickness is chosen so that the averaged stiffness at cal_deg gives the published beat; the drawing's thickness is reported beside it.
    """
    def __init__(s, P=None, end="play", per_turn=12, p=5, ng=6, e=None, cal_deg=270.0, dog_deg=7.0):
        P = P or si(); H = P["hairspring"]; s.P, s.end = P, end
        ri, ro, ra = H["collet_radius"], H["outer_radius"], H["outer_arc_radius"]
        s.ri = ri
        stud, pins = H["stud_angle"], H["pins_angle"]; fo = 2 * pi * H["turns"]; f_pin = fo - (stud - pins) % (2 * pi)
        nfull = np.floor(H["turns"] + 1e-9); f1 = 2 * pi * nfull; dog = radians(dog_deg)
        a = (ro - ri) / f1
        s.start = stud - fo
        rad = lambda f: np.where(f <= f1, ri + a * f, ro + a * (f - f1) * (1 - smooth5((f - f1) / dog)) + (ra - ro) * smooth5((f - f1) / dog))
        # derivatives of r by exact differentiation of the pieces
        def der(f):
            x = np.clip((f - f1) / dog, 0, 1); S = smooth5(x); S1 = 30 * x**2 * (1 - x)**2 / dog; S2 = 60 * x * (1 - x) * (1 - 2 * x) / dog**2
            y = f - f1; inn = f <= f1
            r1 = np.where(inn, a, a * (1 - S) - a * y * S1 + (ra - ro) * S1)
            r2 = np.where(inn, 0.0, -2 * a * S1 - a * y * S2 + (ra - ro) * S2)
            return r1, r2
        s.rad = rad
        ds = lambda f: np.sqrt(rad(f)**2 + der(f)[0]**2)
        end_f = f_pin if end == "pins" else fo
        # break points in polar angle: even along the spiral, tight in the dogleg, one at the pins
        n1 = int(round(per_turn * nfull)); m = max(6, per_turn // 2)
        br = [np.linspace(0, f1, n1 + 1), f1 + dog * np.arange(1, m + 1) / m]
        tail = lambda x, y: np.linspace(x, y, max(3, int(np.ceil((y - x) / (2 * pi / per_turn)))) + 1)[1:]
        br.append(tail(f1 + dog, f_pin))
        if end != "pins": br.append(tail(f_pin, fo))
        br = np.concatenate(br); s.ne = len(br) - 1
        gx, gw = np.polynomial.legendre.leggauss(ng); gx2, gw2 = np.polynomial.legendre.leggauss(16)
        seg = np.array([(gw2 * ds((x + y) / 2 + (y - x) / 2 * gx2)).sum() * (y - x) / 2 for x, y in zip(br[:-1], br[1:])])
        S = np.r_[0, np.cumsum(seg)]; s.L = S[-1]; s.knots = S
        # quadrature points even in arc inside each piece; polar angle found by Newton
        s.half = seg / 2; s.ng = ng
        s.S = ((S[1:] + S[:-1])[:, None] / 2 + s.half[:, None] * gx).ravel(); s.gw = (s.half[:, None] * gw).ravel(); s.q = s.S / s.L
        f = np.interp(s.S, S, br); k = np.repeat(np.arange(s.ne), ng)
        for _ in range(12):
            x0 = br[k]; h = (f - x0) / 2
            arc = S[k] + (gw2[None, :] * ds(x0[:, None] + h[:, None] * (1 + gx2[None, :]))).sum(1) * h
            f = f - (arc - s.S) / ds(f)
        s.f = f
        r = rad(f); r1, r2 = der(f)
        s.psi0 = f + s.start + np.arctan2(r, r1)
        s.kap0 = (r * r + 2 * r1**2 - r * r2) / (r * r + r1**2)**1.5
        kapf = lambda f: (rad(f)**2 + 2 * der(f)[0]**2 - rad(f) * der(f)[1]) / (rad(f)**2 + der(f)[0]**2)**1.5
        s.psi_start = s.start + np.arctan2(ri, a); s.psi_end = s.start + end_f + np.arctan2(float(rad(np.array(end_f))), float(der(np.array(end_f))[0]))
        def dense(m=400):
            ff = np.unique(np.concatenate([np.linspace(x, y, m + 1) for x, y in zip(br[:-1], br[1:])])); mid = (ff[1:] + ff[:-1]) / 2
            sf = np.r_[0, np.cumsum((ff[1:] - ff[:-1]) / 6 * (ds(ff[:-1]) + 4 * ds(mid) + ds(ff[1:])))]
            return sf * s.L / sf[-1], kapf(ff)
        s.dense = dense
        t = np.r_[[0.0] * p, S / s.L, [1.0] * p]
        if end != "pins":
            s.sp = S[np.argmin(np.abs(br - f_pin))]; t = np.sort(np.r_[t, [s.sp / s.L] * (p - 2)])     # the pin may kink the bending moment
            s.mask = s.S > s.sp; s.np_ = np.array([np.cos(pins), np.sin(pins)]); s.play = H["pin_gap"] / 2
        nb = len(t) - p - 1
        B = BSpline(t, np.eye(nb), p); D = B.derivative()
        s.B = B(s.q)[:, 1:-1]; s.D = D(s.q)[:, 1:-1] / s.L; s.D0 = D(0.0)[1:-1] / s.L; s.n = nb - 2
        V = np.vander(gx, ng, increasing=True); C = np.linalg.inv(V)
        s.cum = np.array([[sum(C[k_, j] * (gx[i]**(k_ + 1) - (-1.0)**(k_ + 1)) / (k_ + 1) for k_ in range(ng)) for j in range(ng)] for i in range(ng)])
        s.rin = ri * np.array([np.cos(s.start), np.sin(s.start)])
        fe = s.start + end_f; s.rout = rad(np.array(end_f)) * np.array([np.cos(fe), np.sin(fe)])
        I = P["balance"]["inertia"]; w = pi * P["beat"]["beats_per_hour"]
        s.I, s.w, s.k0 = I, w, I * w * w
        s.h, s.E, s.rho = H["height"], H["young"], H["density"]
        # every spline touches few stations: keep the p+1 live ones per station and build the matrix as a band
        s.p = p; nz = np.abs(s.B) + np.abs(s.D) * s.L > 0
        first = np.minimum(np.argmax(nz, 1), s.n - p - 1); col = first[:, None] + np.arange(p + 1)
        s.Bl, Dl = np.take_along_axis(s.B, col, 1), np.take_along_axis(s.D, col, 1)
        rr, cc = np.repeat(col, p + 1, 1), np.tile(col, (1, p + 1))
        s.slot = ((p + rr - cc) * s.n + cc).ravel(); s.BB = np.repeat(s.Bl, p + 1, 1) * np.tile(s.Bl, (1, p + 1))
        s.DD1 = s.band((np.repeat(Dl, p + 1, 1) * np.tile(Dl, (1, p + 1))) * s.gw[:, None])
        s.BT, s.DT = s.B.T.copy(), s.D.T.copy()
        s.set_e(e or H["thickness"])
        s.e_drawn = H["thickness"]
        if e is None:
            tab = s.sweep(radians(cal_deg) * 1.05, 25); kav = -harmonic(tab.T, radians(cal_deg), getattr(tab, "pins", ()))
            s.set_e(s.e * (s.k0 / kav)**(1 / 3))

    def band(s, w):
        return np.bincount(s.slot, w.ravel(), (2 * s.p + 1) * s.n).reshape(2 * s.p + 1, s.n)

    def set_e(s, e):
        s.e = e; s.EI = s.E * s.h * e**3 / 12; s.lin = s.rho * s.h * e; s.m = s.lin * s.L; s.DD = s.EI * s.DD1

    def positions(s, psi, th):
        """Points of the strip at the quadrature stations, from the collet outwards."""
        e = np.stack([np.cos(psi), np.sin(psi)], 1).reshape(s.ne, s.ng, 2)
        ins = np.einsum("ij,kjd->kid", s.cum, e) * s.half[:, None, None]
        whole = (e * s.gw.reshape(s.ne, s.ng)[:, :, None]).sum(1)
        start = np.vstack([[0, 0], np.cumsum(whole, 0)])[:-1]
        c, z = np.cos(th), np.sin(th)
        r0 = np.array([c * s.rin[0] - z * s.rin[1], z * s.rin[0] + c * s.rin[1]])
        return (r0 + start[:, None, :] + ins).reshape(-1, 2)

    def solve(s, th, g=np.zeros(2), start=None):
        """Shape at balance angle th with gravity vector g (m/s2) in the plane of the spring."""
        if s.end != "play": return s._solve(th, g, start, 0)
        side = start[3] if start is not None and len(start) > 3 else 0
        for _ in range(4):
            o = s._solve(th, g, start, side); w = o["pin_w"]
            if side == 0:
                new = int(np.sign(w)) if abs(w) > s.play * (1 + 1e-9) else 0
            else:
                new = side if o["pin_force"] * side >= 0 else 0
            if new == side: return o
            side = new; start = None if start is None else (*start[:2], 0.0, side)
        return o

    def _solve(s, th, g, start, side):
        c = np.zeros(s.n) if start is None else start[0].copy(); F = np.zeros(2) if start is None else start[1].copy()
        N = 0.0 if (start is None or not side) else start[2]
        base = s.psi0 + th * (1 - s.q)
        cz, sz = np.cos(th), np.sin(th)
        r0 = np.array([cz * s.rin[0] - sz * s.rin[1], sz * s.rin[0] + cz * s.rin[1]]); d = s.rout - r0
        W = s.lin * (s.L - s.S)[:, None] * g[None, :]
        if s.end == "play":
            e0 = np.stack([np.cos(s.psi0), np.sin(s.psi0)], 1); mk = (s.gw * s.mask)[:, None]
            tail0 = (mk * e0).sum(0)
        w = 0.0
        for it in range(60):
            psi = base + s.B @ c
            e = np.stack([np.cos(psi), np.sin(psi)], 1); en = np.stack([-e[:, 1], e[:, 0]], 1)
            dk = -th / s.L + s.D @ c
            Pf = F[None, :] + W
            if side: Pf = Pf + N * s.mask[:, None] * s.np_[None, :]
            R = s.DT @ (s.gw * dk) * s.EI - s.BT @ (s.gw * (Pf * en).sum(1))
            C = (s.gw[:, None] * e).sum(0) - d
            H = s.DD + s.band(s.BB * (s.gw * (Pf * e).sum(1))[:, None])
            Bn = s.BT @ (s.gw[:, None] * en)
            if s.end == "play":
                # outward displacement of the strip at the pins, measured back from the stud
                w = -((mk * e).sum(0) - tail0) @ s.np_
                if side:
                    Bn = np.c_[Bn, s.BT @ (s.gw * s.mask * (en @ s.np_))]; C = np.r_[C, -(w - side * s.play)]
            Y = solve_banded((s.p, s.p), H, np.c_[R, Bn], check_finite=False)
            dF = np.linalg.solve(Bn.T @ Y[:, 1:], -C + Bn.T @ Y[:, 0])
            dc = -Y[:, 0] + Y[:, 1:] @ dF
            sc = min(1.0, 0.3 / (np.abs(s.B @ dc).max() + 1e-30))
            c += sc * dc; F += sc * dF[:2]
            if side: N += sc * dF[2]
            if sc == 1.0 and np.abs(dc).max() < 1e-11 and np.abs(dF).max() < 1e-12 * s.EI / s.ri**2: break
        else:
            raise RuntimeError(f"spring did not settle at {degrees(th):.0f} deg")
        psi = base + s.B @ c
        r = s.positions(psi, th)
        cm = (s.gw[:, None] * r).sum(0) / s.L
        dk = -th / s.L + s.D @ c
        U = 0.5 * s.EI * (s.gw * dk * dk).sum() - s.m * g @ cm
        # moment on the staff about its axis: bending moment at the collet plus the end force on its arm
        m_in = s.EI * (-th / s.L + s.D0 @ c)
        F0 = F + s.lin * s.L * g
        T = m_in + r0[0] * F0[1] - r0[1] * F0[0]
        # N multiplies the outward displacement with a minus sign: pin pushing inward gives N > 0 on side +1
        return dict(c=c, F=F, U=U, torque=T, cm=cm, force=F0, r=r, dk=dk, iters=it, stress=s.E * s.e / 2 * np.abs(dk).max(),
                    pin_w=w, pin_force=N, side=side, sol=(c, F, N, side))

    def _walk(s, xs, g, st=None, prev=0.0, stride=radians(30)):
        out = []
        for x in xs:
            steps = max(1, int(np.ceil(abs(x - prev) / stride)))
            for j in range(1, steps + 1):
                o = s.solve(prev + (x - prev) * j / steps, g, st); st = o["sol"]
            out.append(o); prev = x
        return out

    def meets_pin(s, sg, g=np.zeros(2)):
        """Balance angle at which the strip reaches the pin on side sg. None if it never does."""
        from scipy.optimize import brentq
        w = lambda x: s._solve(x, g, None, 0)["pin_w"]
        w0 = w(0.0); sl = (w(0.05) - w(-0.05)) / 0.1
        x = (sg * s.play - w0) / sl
        for _ in range(8): x -= (w(x) - sg * s.play) / sl
        return x

    def sweep(s, A=radians(330), n=25, g=np.zeros(2)):
        """Chebyshev points on [-A, A], walking out from the middle. With pin play: one set of points between the pins and one on each side."""
        if s.end != "play":
            x = cheb(-A, A, n); mid = n // 2
            return Table([(-A, A, x, s._walk(x[mid - 1::-1], g)[::-1] + s._walk(x[mid:], g))])
        a, b = sorted((s.meets_pin(1, g), s.meets_pin(-1, g)))
        parts = []
        for lo, hi in ((-A, a), (a, b), (b, A)):
            m = n if hi - lo > 1 else 9
            x = cheb(lo, hi, m)
            out = s._walk(x, g) if lo == b else (s._walk(x[::-1], g)[::-1] if hi == a else [s.solve(v, g) for v in x])
            parts.append((lo, hi, x, out))
        t = Table(parts); t.pins = (a, b); return t

    def coil_gap(s, o):
        """Least clear space between neighbouring coils, along rays from the staff."""
        r = o["r"]; a = np.unwrap(np.arctan2(r[:, 1], r[:, 0])); R = np.hypot(*r.T)
        inner = np.interp(a - 2 * pi, a, R, left=np.nan)
        return np.nanmin(R - inner) - s.e


def cheb(lo, hi, n):
    return (lo + hi) / 2 - (hi - lo) / 2 * np.cos(pi * (np.arange(n) + 0.5) / n)


class Piece:
    """Chebyshev fits side by side."""
    def __init__(p, parts, get):
        C = np.polynomial.chebyshev.Chebyshev
        p.lo = [q[0] for q in parts]; p.A = parts[-1][1]
        p.f = [C.fit(x, np.array([get(o) for o in out]), len(x) - 1, domain=[lo, hi]) for lo, hi, x, out in parts]

    def __call__(p, x):
        x = np.asarray(x, float); k = np.clip(np.searchsorted(p.lo, x, "right") - 1, 0, len(p.f) - 1)
        return sum(np.where(k == i, f(x), 0.0) for i, f in enumerate(p.f))

    def d(p, x):
        x = np.asarray(x, float); k = np.clip(np.searchsorted(p.lo, x, "right") - 1, 0, len(p.f) - 1)
        return sum(np.where(k == i, f.deriv()(x), 0.0) for i, f in enumerate(p.f))


class Table:
    """What a sweep found, as functions of the balance angle."""
    def __init__(t, parts):
        t.parts = parts; t.out = [o for q in parts for o in q[3]]; t.x = np.concatenate([q[2] for q in parts]); t.A = parts[-1][1]
        P = lambda g: Piece(parts, g)
        t.T, t.U = P(lambda o: o["torque"]), P(lambda o: o["U"])
        t.cx, t.cy = P(lambda o: o["cm"][0]), P(lambda o: o["cm"][1])
        t.Fx, t.Fy = P(lambda o: o["force"][0]), P(lambda o: o["force"][1])


def harmonic(fun, A, breaks=(), n=48):
    """(1/pi A) times the integral over one swing of fun(A cos p) cos p: the stiffness that sets the period (first averaging).
    Gauss-Legendre between the angles where fun has a kink."""
    gx, gw = np.polynomial.legendre.leggauss(n)
    cut = sorted({0.0, pi, *(float(np.arccos(b / A)) for b in breaks if abs(b) < A)}); tot = 0.0
    for lo, hi in zip(cut[:-1], cut[1:]):
        p = (lo + hi) / 2 + (hi - lo) / 2 * gx
        tot += (hi - lo) / 2 * np.sum(gw * fun(A * np.cos(p)) * np.cos(p))
    return 2 / (pi * A) * tot


def day(s, tab, A):
    """Rate in s/day against the nominal beat, spring alone, no added mass."""
    return 43200 * (-harmonic(tab.T, A, getattr(tab, "pins", ())) / s.k0 - 1)


def added_inertia(s, tab):
    """Moving mass of the strip seen by the staff, as a function of theta (only with one smooth piece)."""
    lo, hi, x, out = tab.parts[0]; R = np.array([o["r"] for o in out]); n = len(x); ch = np.polynomial.chebyshev
    fit = ch.chebfit(x / tab.A, R.reshape(n, -1), n - 1); der = ch.chebder(fit) / tab.A
    v = ch.chebval(x / tab.A, der).T.reshape(n, -1, 2)
    J = s.lin * np.einsum("p,npd,npd->n", s.gw, v, v)
    return ch.Chebyshev.fit(x, J, n - 1, domain=[-tab.A, tab.A])


def shoot(s, th, o):
    """The same spring once more as an initial value problem: march from the collet, correct three unknowns until the strip ends in the stud."""
    from scipy.integrate import solve_ivp
    from scipy.interpolate import CubicSpline
    from scipy.optimize import fsolve
    cz, sz = np.cos(th), np.sin(th); r0 = np.array([cz * s.rin[0] - sz * s.rin[1], sz * s.rin[0] + cz * s.rin[1]])
    kap = lambda x: np.interp(x, fine, kf)
    fine, kf = s.dense()
    sc = s.EI
    m0 = -th / s.L + s.D0 @ o["c"]; f0 = o["F"] / sc
    def march(z):
        def rhs(x, y):
            c_, s_ = np.cos(y[0]), np.sin(y[0])
            return [kap(x) + y[1], z[1] * s_ - z[2] * c_, c_, s_]
        return solve_ivp(rhs, (0, s.L), [s.psi_start + th, z[0], *r0], method="DOP853", rtol=1e-10, atol=1e-13, max_step=s.L / 600).y[:, -1]
    psiL = s.psi_end
    scale = np.array([1.0, 1e-3, 1e-3]); z0 = np.array([m0, *f0]); unit = np.array([1.0, 1e3, 1e3]) * 1.0
    def miss(u):
        y = march(z0 + u * unit); return np.array([y[0] - psiL, y[2] - s.rout[0], y[3] - s.rout[1]]) / scale
    u = fsolve(miss, np.zeros(3), xtol=1e-11, epsfcn=1e-10)
    z = z0 + u * unit; F = z[1:] * sc
    return z[0] * sc + r0[0] * F[1] - r0[1] * F[0], np.abs(miss(u)).max()


VERT = {"3H crown up": (-G, 0), "9H crown down": (G, 0), "12H": (0, G), "6H": (0, -G)}   # gravity, CONTRIBUTING.md frame


def swept(end="play", dog_deg=7.0):
    """The spring and its five sweeps (no weight, and gravity in four positions). Kept in .cache under a mark of the inputs and of this file,
    so that the scripts that ask for the same spring do not solve it again."""
    import hashlib
    P = si(); mark = hashlib.sha1(json.dumps([P["hairspring"], P["balance"]["inertia"], P["beat"], end, dog_deg, Path(__file__).read_text()], sort_keys=True).encode()).hexdigest()[:16]
    f = HERE / ".cache" / f"spring_{mark}.npz"; keys = ("torque", "U", "cm", "force", "r", "gap")
    if f.exists():
        with np.load(f, allow_pickle=False) as z:
            s = Spring(P, end=end, dog_deg=dog_deg, e=float(z["e"])); tabs = {}
            for i, nm in enumerate((None, *VERT)):
                parts = []
                for j in range(int(z["parts"])):
                    q = f"{i}_{j}_"; x = z[q + "x"]; cols = {k: z[q + k] for k in keys if q + k in z}
                    parts.append((float(z[q + "lo"]), float(z[q + "hi"]), x, [{k: c[m] for k, c in cols.items()} for m in range(len(x))]))
                tabs[nm] = Table(parts)
                if "pins" in z: tabs[nm].pins = tuple(z["pins"][i])
        return s, tabs
    s = Spring(P, end=end, dog_deg=dog_deg); tabs = {None: s.sweep(), **{nm: s.sweep(g=np.array(g, float)) for nm, g in VERT.items()}}
    d = {"e": s.e, "parts": len(tabs[None].parts)}
    if hasattr(tabs[None], "pins"): d["pins"] = np.array([t.pins for t in tabs.values()])
    for i, t in enumerate(tabs.values()):
        for j, (lo, hi, x, out) in enumerate(t.parts):
            q = f"{i}_{j}_"; d[q + "lo"], d[q + "hi"], d[q + "x"] = lo, hi, x
            for k in keys[:4] + (("r",) if i == 0 else ()): d[q + k] = np.array([o[k] for o in out])
            if i == 0: d[q + "gap"] = np.array([s.coil_gap(o) for o in out])
    for o in tabs[None].out: o["gap"] = s.coil_gap(o)
    f.parent.mkdir(exist_ok=True); tmp = f.with_name(f.name + ".tmp.npz"); np.savez_compressed(tmp, **d); tmp.replace(f)
    for old in sorted(f.parent.glob("spring_*.npz"), key=lambda x: x.stat().st_mtime)[:-8]: old.unlink()
    return s, tabs


def fine(e):
    """Slow questions, asked with --fine only: the mesh, and the same strip by another method. Kept with the mark of the inputs they were run on."""
    print("\n=== does the mesh matter? held at the pins, thickness fixed")
    R = {"stamp": stamp(), "mesh": [], "shoot": []}
    for lab, kw in (("8 a turn, quintic", dict(per_turn=8)), ("12 a turn, quintic", dict()), ("20 a turn, quintic", dict(per_turn=20)), ("20 a turn, cubic", dict(per_turn=20, p=3))):
        s = Spring(end="pins", e=e, **kw); t = s.sweep(); v = [day(s, t, radians(a)) for a in (180, 270, 300)]
        o = s.solve(radians(270), start=s._walk([radians(240)], np.zeros(2))[0]["sol"])
        R["mesh"].append([lab, s.n, o["torque"] * 1e6, np.hypot(*o["force"]) * 1e6, v]); print(f" {lab:20s} {s.n:4d} unknowns: torque at 270 {o['torque']*1e6:.7f} uN m, side force {np.hypot(*o['force'])*1e6:.4f} uN, rate at 180/270/300 " + " ".join(f"{x:.3f}" for x in v))
    print("\n=== the same strip marched as an initial value problem (shooting)")
    s = Spring(end="pins", e=e)
    for d in (-270, 90, 270):
        o = s._walk([radians(d)], np.zeros(2))[0]; T, miss = shoot(s, radians(d), o)
        R["shoot"].append([d, o["torque"], T]); print(f" {d:5d} deg: spline {o['torque']*1e6:.7f}, shooting {T*1e6:.7f} uN m, differ by {T/o['torque']-1:.1e}")
    return R


def main():
    t0 = time.time(); R = {"stamp": stamp()}
    amps = np.radians([120, 150, 180, 220, 250, 270, 300, 320])
    for end in ("pins", "play"):
        s, tabs = swept(end); tab = tabs[None]; q = R[end] = {}
        print(f"\n=== held {'fast at the index pins' if end == 'pins' else 'at the stud, index pins with %.0f um of play' % (2e6*s.play)}")
        print(f"strip {s.L*1e3:.2f} mm, thickness for the beat {s.e*1e3:.4f} mm (drawn {s.e_drawn*1e3:.3f}), mass {s.m*1e6:.2f} mg, {s.n} spline unknowns, least coil gap {min(o['gap'] for o in tab.out)*1e6:.0f} um")
        print(f"E h e^3/(12 L) = {s.EI/s.L:.5e} N m/rad; averaged stiffness at 270 deg {-harmonic(tab.T, radians(270), getattr(tab,'pins',())):.5e}; I w^2 = {s.k0:.5e}")
        if end == "play": print(f"the strip meets a pin at {degrees(tab.pins[0]):.1f} and {degrees(tab.pins[1]):.1f} deg")
        q.update(length_mm=s.L * 1e3, e_mm=s.e * 1e3, mass_mg=s.m * 1e6, EI_over_L=s.EI / s.L, k0=s.k0)
        print(" theta   torque uN m   centre of mass um    side force uN  (fx, fy)   -T - dU/dtheta over k")
        q["rows"] = []
        for d in (-300, -270, -180, -90, -45, 45, 90, 180, 270, 300):
            x = radians(d); T, cx, cy, fx, fy = (float(f(x)) for f in (tab.T, tab.cx, tab.cy, tab.Fx, tab.Fy))
            q["rows"].append([d, T * 1e6, cx * 1e6, cy * 1e6, fx * 1e6, fy * 1e6])
            print(f"{d:6d} {T*1e6:12.5f}   ({cx*1e6:8.2f},{cy*1e6:8.2f})  {np.hypot(fx,fy)*1e6:8.1f} ({fx*1e6:7.1f},{fy*1e6:7.1f})   {(-T-float(tab.U.d(x)))/s.k0:9.1e}")
        q["stress_300_MPa"] = s.solve(radians(300))["stress"] / 1e6 if end == "pins" else None
        iso = [day(s, tab, a) for a in amps]; q["amps_deg"] = np.degrees(amps).tolist(); q["iso_s_per_day"] = iso
        print(" amplitude   " + "".join(f"{degrees(a):8.0f}" for a in amps)); print(" spring alone" + "".join(f"{v:8.2f}" for v in iso) + "   s/day against the nominal beat")
        # The path of the centre of mass is a constant, a drift in step with the angle, and a part that turns with the collet. The textbook sum has only the last.
        x = np.radians(np.linspace(-330, 330, 67)); C = np.stack([np.ones_like(x), x, np.cos(x), np.sin(x)], 1)
        cf = np.linalg.lstsq(C, np.stack([tab.cx(x), tab.cy(x)], 1), rcond=None)[0]; q["turning_ugcm"] = s.m * np.sqrt((cf[2:]**2).sum() / 2) * 1e11
        print(f" the part of the strip's centre of mass that turns with the collet: {q['turning_ugcm']:.3f} ug cm; it also drifts {np.hypot(*cf[1])*1e6:.0f} um a radian")
        q["gravity"] = {}
        for nm, g in VERT.items():
            tg = tabs[nm]; v = [day(s, tg, a) - i for a, i in zip(amps, iso)]; q["gravity"][nm] = v
            print(f" {nm:12s}" + "".join(f"{x:8.2f}" for x in v) + "   from the spring's own weight")
        if end == "pins":
            Ja = added_inertia(s, tab); q["added_inertia_mgcm2"] = [float(Ja(radians(d))) * 1e10 for d in (0, 270)]
            # kinetic energy J(theta) theta'^2/2 averaged: the first harmonic of I_eff over the swing with weight sin^2
            p = (np.arange(720) + .5) * 2 * pi / 720
            eff = [2 * np.mean(Ja(a * np.cos(p)) * np.sin(p)**2) for a in amps]; dl = [-43200 * (x - eff[5]) / s.I for x in eff]
            q["added_inertia_rate"] = dl
            print(" strip's mass " + "".join(f"{v:7.2f} " for v in dl) + f"  its moving mass, against 270 deg; whole effect {-43200*eff[5]/s.I:.0f} s/day, trimmed out at the index")
    old = HERE / "hairspring2.json"; old = json.loads(old.read_text()).get("fine") if old.exists() else None
    R["fine"] = fine(R["pins"]["e_mm"] * 1e-3) if "--fine" in sys.argv else old
    (HERE / "hairspring2.json").write_text(json.dumps(R, indent=1, default=float) + "\n"); print(f"\nwrote hairspring2.json in {time.time()-t0:.0f} s")


if __name__ == "__main__":
    main()
