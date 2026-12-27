"""Second code for the edge question: J. Haag, Bull. Soc. math. France 58 (1930), formula 43, p. 76. Run: python analysis/haag43.py
One integral along the UNBENT spring. No solver, nothing imported from engine/. First order in weight and in the end reactions.

  Z = (1/L^2) int_A^B OM s [ (j - s/L) J0(A s/L) - J1(A s/L)/A ] ds       A(point) = stud, s = 0;  B = collet, s = L;  A in J = swing, rad
  j = h^2/k^2,  L k^2 = int r^2 ds,  L^2 h^2 = int s r^2 ds                (eq. 29 p. 71, eq. 32 p. 72)
  period change dT/T = (m L / E I) g . Z                                   (eq. 42 p. 75)
Before it is used here it must give back three things Haag printed: his U table (p. 172), L = 60 pi and 2.85 s/day of his example
(p. 162 and 163), and it must equal the average of the derivative of his eq. 35 (p. 74), done numerically.
"""
import json, math, pathlib
import numpy as np
from scipy.special import j0, j1
from scipy.optimize import fsolve, brentq
G = 9.81
trap = lambda y, x: np.sum((y[1:] + y[:-1]) / 2 * np.diff(x))

def spiral(r1, r2, turns, n=60001):
    """points from collet to stud, stud on the +x axis, mm"""
    f = np.linspace(0, 2 * np.pi * turns, n); r = r1 + (r2 - r1) * f / f[-1]
    a = (r2 - r1) / f[-1]; ds = np.hypot(r, a); s = np.concatenate([[0], np.cumsum((ds[1:] + ds[:-1]) / 2 * np.diff(f))])
    return s, r * np.exp(1j * (f - f[-1])), a

def outer_phillips(r1, r2, turns, end=0.55):
    """own solution of the two arc curve: end radius, end square to its radius, centre of mass of the curve at i R^2/l"""
    s, z, a = spiral(r1, r2, turns); psi0 = np.pi / 2 - math.atan2(a, r2); m = 4000
    def curve(v):
        k = np.concatenate([np.full(m, v[0]), np.full(m, v[2])]); d = np.concatenate([np.full(m, v[1] / m), np.full(m, v[3] / m)])
        p = psi0 + np.concatenate([[0], np.cumsum(k * d)]); pm = (p[1:] + p[:-1]) / 2; c = np.sinc(k * d / 2 / np.pi)
        return np.concatenate([[r2], r2 + np.cumsum(d * c * np.exp(1j * pm))]), np.concatenate([[0], np.cumsum(d)]), p[-1]
    def cond(v):
        q, t, p = curve(v); g = trap(q, t)
        return [abs(q[-1]) - end * r2, (q[-1] * np.exp(-1j * p)).real, g.real / r2, (g.imag - r2 ** 2) / r2]
    v = fsolve(cond, [1.2 / r2, 3.3 * r2, 12 / r2, 0.28 * r2], xtol=1e-13)   # started near the root the rod model uses, there are several
    assert max(map(abs, cond(v))) < 1e-8 and min(v) > 0, (v, cond(v))
    q, t, _ = curve(v); zz = np.concatenate([z, q[1:]]); ss = np.concatenate([s, s[-1] + t[1:]])
    return ss, zz * np.exp(-1j * np.angle(zz[-1]))

def Z(s, z, A):
    """s, z listed from collet to stud; Haag's s runs the other way"""
    L = s[-1]; u = (L - s)[::-1]; w = z[::-1]; r2 = abs(w) ** 2; j = trap(u * r2, u) / L ** 2 / (trap(r2, u) / L)
    x = A * u / L
    return trap(w * u * ((j - u / L) * j0(x) - j1(x) / A), u) / L ** 2, j

def Z_from_35(s, z, A, n=720):
    """the same thing from the path of the centre of gravity, eq. 35, differentiated and averaged over a swing"""
    L = s[-1]; u = (L - s)[::-1]; w = z[::-1]; _, j = Z(s, z, A)
    dzeta = lambda th: trap(w * np.exp(1j * th * u / L) * (1j * u / L * (1 + 1j * th * (u / L - j)) + 1j * (u / L - j)), u) / L
    v = 2 * np.pi * (np.arange(n) + .5) / n
    return sum(dzeta(A * math.sin(q)) * math.sin(q) for q in v) / n / A

U = lambda x: 2 / 3 * j0(x) + j1(x) / x
rad = math.radians
if __name__ == '__main__':
    out = {'src': 'computed', 'formula': 'Haag 1930 eq. 43', 'printed': {}}
    print('1. his own numbers\n   U table, p. 172:  deg  printed  here')
    tab = {100: .580, 150: .105, 160: .030, 170: -.044, 200: -.213, 240: -.282, 270: -.235, 300: -.130}
    for d, p in tab.items(): print(f'   {d:20d} {p:8.3f} {U(rad(d)):8.3f}')
    s, z, _ = spiral(1, 4, 12); K = 24e6 * .22 * .08 ** 3 / 12 / s[-1]; m = 8e-3 * s[-1] * .22 * .08   # gram weight, mm
    M88 = 86400 * m * 1 / s[-1] * abs(U(rad(240))) / K
    print(f'   example p. 162: L {s[-1]:.2f} (60 pi = {60*math.pi:.2f}); inner end alone at 240 deg {M88:.2f} s/day, he prints 2.85')
    whole = 86400 * m * abs(Z(s, z, rad(240))[0]) / K
    print(f'   the same spring with formula 43 whole, stud end included: {whole:.2f} s/day')
    out['printed'] = {'U_worst_gap': max(abs(U(rad(d)) - p) for d, p in tab.items()), 'example_L': s[-1], 'example_240_inner': M88, 'example_240_inner_printed': 2.85, 'example_240_whole': whole}
    f = pathlib.Path(__file__).resolve().parent.parent / 'build' / 'edge.json'; rod = json.loads(f.read_text())['cases']
    amps = list(range(10, 331, 10)); dirs = [0, 45, 90, 135, 180, 225, 270, 315]; out['cases'] = {}
    for name, geo in {'A_plain': spiral(.65, 3.4, 13.5)[:2], 'B_outer': outer_phillips(.65, 3.4, 13.5)}.items():
        s, z = geo; sp = rod[name]['spring']; K = 63e-10 * (5 * math.pi) ** 2; mass = 8000 * s[-1] * 1e-3 * .15e-3 * sp['thickness_um'] * 1e-6
        rate = lambda A, d: -86400 * mass * G * 1e-3 * (Z(s, z, A)[0] * np.exp(-1j * rad(d))).real / K
        a = rad(200); t1, t2 = Z(s, z, a)[0], Z_from_35(s, z, a); j = Z(s, z, a)[1]
        zero = []
        for d in dirs[:4]:
            v = [rate(rad(q), d) for q in range(20, 331, 2)]; zero.append([round(math.degrees(brentq(lambda x: rate(x, d), rad(20 + 2 * i), rad(22 + 2 * i))), 1) for i in range(len(v) - 1) if v[i] * v[i + 1] < 0])
        gap = [max(abs(rate(rad(q), d) - rod[name]['rates'][dirs.index(d)][amps.index(q)]) for d in dirs) for q in amps]
        big = [max(abs(rod[name]['rates'][i][amps.index(q)]) for i in range(8)) for q in amps]
        print(f"\n2. {name}: L {s[-1]:.1f} (rod {sp['length_mm']:.1f}), j {j:.4f}, eq. 43 against averaged eq. 35: {abs(t1-t2)/abs(t1):.1e}")
        print('   direction   zeros here          zeros of the bent rod'); [print(f"   {d:5d}       {str(zero[i]):20s}{[round(q,1) for q in rod[name]['zeros'][i]]}") for i, d in enumerate(dirs[:4])]
        print('   swing   largest gap to the rod, s/day   largest rate'); [print(f'   {q:5d}   {gap[amps.index(q)]:8.2f} {big[amps.index(q)]:20.2f}') for q in (20, 100, 150, 220, 270, 300, 330)]
        out['cases'][name] = {'j': j, 'zeros': zero, 'amplitudes': amps, 'gap_to_rod_s_per_day': gap, 'largest_rate': big, 'rates': [[rate(rad(q), d) for q in amps] for d in dirs], 'eq35_relative_gap': abs(t1 - t2) / abs(t1)}
    (f.parent / 'haag43.json').write_text(json.dumps(out, indent=1, default=float))
