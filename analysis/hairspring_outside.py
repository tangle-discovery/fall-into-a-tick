"""Other people's springs in a rod of our own: Komaki 2002 and 2010, Patek Philippe EP 3 433 680 B1 and WO 2014/072781.
Run: python analysis/hairspring_outside.py, about a minute. Writes build/hairspring_outside.json. Prints misses beside hits.

The code shares nothing with engine/hairspring.js. A plane wire that can bend but not stretch, any thickness along it, both ends clamped. The moment
along it is M + F x (arm), three unknowns; three conditions at the stud. Weight acts as in edge.md: torque = weight x slope of the centre of gravity.
First check: the early spring of edge.md, runs A and B.

Published: every size and rate marked so below. ASSUMED: silicon 2330 kg/m3 and 169 GPa (130 to 188 by direction), the profile of the stiffened
parts (a smooth hump; the patents give its peak, width and place), and whatever a row says it assumes.
"""
import json, pathlib
import numpy as np

DAY, G, D = 86400.0, 9.80665, np.pi / 180


def j(n, x):
    t = np.pi * (np.arange(64) + 0.5) / 64
    return np.cos(n * t - x * np.sin(t)).mean()


class Wire:
    """r1, r2 in mm, `turns`; thick(turn angle from the collet, from the stud, in degrees) -> um"""

    def __init__(self, r1, r2, turns, thick, per_turn=160, inner=None):
        """inner: points in mm of a curve from the collet to where the spiral begins, at (r1, 0)"""
        n = int(turns * per_turn)
        phi = np.linspace(0, turns * 2 * np.pi, n + 1)
        a = (r2 - r1) / phi[-1]
        r = r1 + a * phi
        self.x0, self.y0 = r * np.cos(phi) * 1e-3, r * np.sin(phi) * 1e-3
        if inner is not None:
            self.x0, self.y0 = np.r_[inner[:-1, 0] * 1e-3, self.x0], np.r_[inner[:-1, 1] * 1e-3, self.y0]
        dx, dy = np.diff(self.x0), np.diff(self.y0)
        self.ds, self.p0 = np.hypot(dx, dy), np.unwrap(np.arctan2(dy, dx))        # straight pieces and their directions
        mid = (self.p0 - self.p0[0]) / D
        self.e = np.array([thick(q, mid[-1] - q) for q in mid]) * 1e-6
        self.L = self.ds.sum()
        en = np.concatenate([[self.e[0]], (self.e[1:] + self.e[:-1]) / 2, [self.e[-1]]])
        ls = np.concatenate([[self.ds[0] / 2], (self.ds[1:] + self.ds[:-1]) / 2, [self.ds[-1] / 2]])
        self.flex = ls / en ** 3                                                  # bend at each node per unit moment, E h / 12 left out
        self.stiff = 1 / self.flex.sum()                                          # K / (E h / 12)
        self.weigh = (self.e * self.ds).sum()                                     # mass / (rho h)
        self.stud_dir = np.arctan2(self.y0[-1], self.x0[-1])
        self.u = np.zeros(3)

    def shape(self, theta, start):
        """bent shape with the collet turned by theta; start = (x, y) of a neighbouring one"""
        x, y = start
        c, s = np.cos(theta), np.sin(theta)
        ax, ay = self.x0[0] * c - self.y0[0] * s, self.x0[0] * s + self.y0[0] * c
        for _ in range(60):
            X, Y = x - self.x0[-1], y - self.y0[-1]
            basis = np.array([self.flex, self.flex * Y, -self.flex * X])          # bend per unit M, Fx, Fy
            turn = np.cumsum(basis, axis=1)                                       # direction change after each node
            psi = self.p0 + theta + self.u @ turn[:, :-1]
            cx, cy = np.cos(psi) * self.ds, np.sin(psi) * self.ds
            nx, ny = ax + np.concatenate([[0], np.cumsum(cx)]), ay + np.concatenate([[0], np.cumsum(cy)])
            res = np.array([theta + self.u @ turn[:, -1], nx[-1] - self.x0[-1], ny[-1] - self.y0[-1]])
            J = np.array([turn[:, -1], -(turn[:, :-1] * cy).sum(1), (turn[:, :-1] * cx).sum(1)])
            move = max(abs(nx - x).max(), abs(ny - y).max())
            x, y = nx, ny
            if move < 1e-13 and abs(res[1:]).max() < 1e-13 and abs(res[0]) < 1e-11:
                return x, y
            sc = np.array([1, 1e3, 1e3])
            self.u = self.u - np.linalg.solve(J * sc[:, None], res * sc)
        raise RuntimeError('no shape at %.2f' % theta)

    def com(self, top=340, n=69):
        th = np.linspace(-top, top, n) * D
        w = self.e * self.ds / self.weigh
        out = np.zeros((n, 2))
        m = n // 2
        for way in (range(m, n), range(m, -1, -1)):
            self.u, start = np.zeros(3), (self.x0, self.y0)
            for i in way:
                start = self.shape(th[i], start)
                out[i] = [(w * (q[1:] + q[:-1]) / 2).sum() for q in start]
        return th, out

    def rate(self, swings, over_k):
        """s/day at each swing as a vector, along the stud and square to it. over_k = weight / K, 1/m"""
        from scipy.interpolate import CubicSpline
        th, c = self.com()
        sl = CubicSpline(th, c).derivative()
        u = 2 * np.pi * (np.arange(240) + 0.5) / 240
        v = np.array([-DAY / (240 * a * D) * over_k * (sl(a * D * np.sin(u)) * np.sin(u)[:, None]).sum(0) for a in swings])
        cs, sn = np.cos(self.stud_dir), np.sin(self.stud_dir)
        return np.stack([v[:, 0] * cs + v[:, 1] * sn, v[:, 1] * cs - v[:, 0] * sn], 1)


def weight_over_k(w, rho, E):          # the height of the strip and the balance drop out
    return rho * w.weigh * G * 12 / (E * w.stiff)


def split(make, swings, over_k, m=8):
    """what turns with the pinning point is the collet's, what stays is the stud's"""
    S, C = 0, 0
    for i in range(m):
        w, turns = make((i - m / 2) / m)
        v = w.rate(swings, over_k(w))
        z = v[:, 0] + 1j * v[:, 1]
        S, C = S + z / m, C + z * np.exp(2j * np.pi * turns) / m
    return S, C


def zeros(sw, f):
    k = np.nonzero(f[1:] * f[:-1] < 0)[0]
    return [float(sw[i] - f[i] * (sw[i + 1] - sw[i]) / (f[i + 1] - f[i])) for i in k]


def by_direction(sw, v):
    return {d: [round(q, 1) for q in zeros(sw, v[:, 0] * np.cos(d * D) + v[:, 1] * np.sin(d * D))] for d in (0, 45, 90, 135)}


out = {'src': 'computed', 'about': 'python analysis/hairspring_outside.py'}
fine = np.arange(100, 341, 2)
at = lambda v, a: float(np.interp(a, fine, v))

# ---- 0. the early spring of edge.md, by this other code
K = 63e-10 * (2 * np.pi * 2.5) ** 2
def early(d):
    w = Wire(0.65, 3.4, 13.5 + d, lambda a, b: 48.0)
    return w, 13.5 + d
def early_over(w):                      # thickness from the beat, height 0.15, 190 GPa, 8000 kg/m3
    e = (12 * K * w.L / (190e9 * 0.15e-3)) ** (1 / 3)
    return 8000 * 0.15e-3 * e * w.L * G / K
S, C = split(early, fine, early_over)
v = early(0)[0]; r = v.rate(fine, early_over(v))
f = np.real(C / C[60])
out['early'] = dict(stud=[abs(S[0]), abs(S[60])], collet_220=abs(C[60]), collet_zeros=zeros(fine, f), by_direction=by_direction(fine, r))
print('0. Early spring of edge.md, this code against engine/hairspring.js')
print('   stud part %.2f to %.2f (1.87 to 1.96), collet part at 220 %.2f (3.53), its zeros %s (163.8, 330.1)' % (abs(S).min(), abs(S).max(), abs(C[60]), ', '.join('%.1f' % q for q in zeros(fine, f))))
print('   crossings by direction', by_direction(fine, r), '(none; 141.3; 161.5; 182.3 and 303.9)')

# ---- 1. Komaki 2002, p. 73, figure 9: a man's wrist watch, his worked example. Published: 4.65 mm across, inner radius 0.725, 8 beats a second, spring 5 mg, balance
# 715 mg mm2. The pitch is not printed; his formula 23 and his figure (-11 s/day at swing 0 with k = 1/2) give it.
Kk, a0 = 715e-12 * (2 * np.pi * 4) ** 2, 11 / DAY
pitch = 2 * np.pi * a0 / (0.5 * 5e-6 * G / Kk * 2 * (0.725 / 2.325) ** 2)
nk = (2.325 - 0.725) / (pitch * 1e3)
sw = np.array([20, 100, 137.8, 164, 220, 300])
S, C = split(lambda d: (Wire(0.725, 2.325, nk + d, lambda a, b: 30.0), nk + d), fine, lambda w: 5e-6 * G / Kk)
f = np.real(C / C[60])
his = lambda a: -11.0 * j(0, a * D)             # his printed curve; the factor one half he puts in by hand is already in its -11
out['komaki_2002'] = dict(pitch_um=pitch * 1e6, turns=nk, collet_220=abs(C[60]), stud=abs(S[60]), collet_zeros=zeros(fine, f), his_220_with_half=his(220), his_220_without=2 * his(220))
print('\n1. Komaki 2002, his example: pitch %.0f um from his figure, %.1f coils' % (pitch * 1e6, nk))
print('   at 220 his curve with the factor one half %.1f, without it %.1f; ours: collet part %.1f, stud part %.1f s/day' % (his(220), 2 * his(220), abs(C[60]), abs(S[60])))
print('   zero: his 138, ours %s' % ', '.join('%.1f' % q for q in zeros(fine, f)))

# ---- 2. Komaki 2010, p. 7, figure 10: ten springs MEASURED at 220 degrees. x: how far the inner curve's centre of gravity is off, in percent of the pitch; y: largest
# difference between four hanging positions, s/day. Read off the scan, +/-3 and +/-0.3; nine points can be told apart.
pts = np.array([[27, 1.3], [46, 5.1], [78, 3.0], [82, 4.5], [85, 3.0], [130, 8.5], [155, 10.0], [185, 7.0], [205, 11.5]])
line = (pts[:, 0] * pts[:, 1]).sum() / (pts[:, 0] ** 2).sum()
left = pts[:, 1] - line * pts[:, 0]
b, a = np.polyfit(pts[:, 0], pts[:, 1], 1)
# our stud part for a spring like his. Published: pitch 0.12 mm. ASSUMED from his 2002 example: size, balance, beat; steel-like 8000 kg/m3, 200 GPa, 0.10 mm high
n10 = 1.6 / 0.12
def like(d):
    return Wire(0.725, 2.325, n10 + d, lambda a, b: 30.0), n10 + d
def like_over(w):
    e = (12 * Kk * w.L / (200e9 * 0.10e-3)) ** (1 / 3)
    return 8000 * 0.10e-3 * e * w.L * G / Kk
S, C = split(like, fine, like_over)
s220, c220 = abs(S[60]), abs(C[60])
# largest difference of four positions a right angle apart, for a vector of size 1: between 1.41 and 2, by how the watch is turned to it
out['komaki_2010'] = dict(points=pts.tolist(), slope_per_percent=line, scatter=float(left.std(ddof=1)), straight_line=dict(slope=b, at_zero=a), ours=dict(stud=s220, collet_220=c220, least_difference_with_a_perfect_inner_end=1.414 * s220, most=2 * s220))
print('\n2. Komaki 2010, ten springs measured at 220 degrees: %.3f s/day per percent through zero, scatter %.1f; a free straight line starts at %.1f s/day' % (line, left.std(ddof=1), a))
print('   ours for a spring like his (size, balance and beat ASSUMED): stud part %.1f, so with a perfect inner end %.1f to %.1f s/day should be left. His best spring has 1.3' % (s220, 1.414 * s220, 2 * s220))

# ---- 3. Patek Philippe EP 3 433 680 B1, paragraphs 20 to 30. Published: coils, pitch, inner radius, thickness, peak, width and place of the two stiffened parts.
hump = lambda q, mid, wide: np.cos(np.pi * (q - mid) / wide) ** 2 if abs(q - mid) < wide / 2 else 0.0
flat_top = lambda q, mid, wide: min(1.0, max(0.0, (wide / 2 - abs(q - mid)) / (wide / 6)))
E_SI, RHO_SI = 169e9, 2330
si = lambda w: weight_over_k(w, RHO_SI, E_SI)
out['patek'] = {}
print('\n3. Patek Philippe EP 3 433 680: silicon, their finite elements, no watch')
for name, r1, p, n, e0, (ed, td, ad), (ec, tc, ac), cross, spot in (
        ('figure 2, 14 coils', 0.545, 86.8, 14, 28.1, (73, 78, 82), (88, 94, 110), 218, 0.6),
        ('figure 7, 10 coils', 0.760, 96.5, 10, 25.9, (71, 78, 88), (86, 94, 90), 223, None)):
    r2 = r1 + p * n / 1e3
    rows = {}
    for kind, h, inner, outer in (('plain spiral', hump, 0, 0), ('both parts stiffened', hump, 1, 1), ('same, flat-topped', flat_top, 1, 1), ('inner part only', hump, 1, 0), ('outer part only', hump, 0, 1)):
        w = Wire(r1, r2, n, lambda a, b: e0 + inner * (ed - e0) * h(a, ad, td) + outer * (ec - e0) * h(b, ac, tc))
        v = w.rate(fine, si(w))
        size = np.hypot(v[:, 0], v[:, 1])
        k = int(size[25:75].argmin()) + 25 if inner else int(size.argmin())
        four = lambda q: max(abs(q @ np.array([np.cos(t), np.sin(t)])) for t in np.arange(0, 180, 15) * D) * 2
        rows[kind] = dict(by_direction=by_direction(fine, v), quietest=int(fine[k]), left=float(size[k]), worst_150_to_280=float(2 * size[25:91].max()), at_250=float(2 * size[75]))
        print('   %-22s %-22s crossings %s; quietest at %d, %.2f left; opposite positions at most %.1f apart from 150 to 280, %.1f at 250' % (name, kind, ' '.join('/'.join('%.0f' % q for q in z) or 'none' for z in by_direction(fine, v).values()), fine[k], size[k], 2 * size[25:91].max(), 2 * size[75]))
    print('      they print: %s, all positions cross at %d%s' % ('plain spiral 163.5 and 330.5 in every hanging position' if spot else 'nothing for the plain one', cross, '; with a spot of 0.6 ug cm under 0.7 s/day from 150 to 280' if spot else ''))
    out['patek'][name] = rows

# ---- 4. WO 2014/072781, figures 12 to 16: 14 coils, 32.2 um, inner radius 0.565 mm, spread of the hanging positions 3.2 s/day at 250; with 0.300 mm, "un pas et une epaisseur
# de spire adaptes en consequence", 1.1; with 0.300 mm and the inner coil bent to a Grossmann curve 0.6. Pitch not printed: 86.8 um ASSUMED (their other patent), stiffened
# outer coil left out, the curve's shape not printed. "Adapted" is run two ways: the same pitch and wire, or the same outer radius and the same stiffness.
def two_arcs(k1, l1, k2, l2, step=0.004):
    n1, n2 = max(8, int(l1 / step)), max(8, int(l2 / step))
    ds = np.r_[np.full(n1, l1 / n1), np.full(n2, l2 / n2)]
    psi = np.pi / 2 + np.cumsum(np.r_[0, np.r_[np.full(n1, k1), np.full(n2, k2)] * ds])
    m = (psi[1:] + psi[:-1]) / 2
    return np.r_[1, 1 + np.cumsum(np.cos(m) * ds)], np.r_[0, np.cumsum(np.sin(m) * ds)], ds


def grossmann(end, pitch, rng):
    """inner curves of two arcs that meet the two conditions of Phillips and Grossmann, all lengths over the radius where the spiral begins. They start there square to the
    radius, end on the collet, keep off it and off the first coil. One for each amount of turning, if there is one"""
    from scipy.optimize import least_squares
    found = []
    for turn in [t for t in np.arange(2.0, 7.6, 0.5) for _ in range(6)]:     # by how much the curve turns in all, rad
        if any(abs(q[0] * q[1] + q[2] * q[3] - turn) < 1e-3 for q in found):
            continue
        def miss(q):
            x, y, ds = two_arcs(*q, step=0.02)
            return [((x[1:] + x[:-1]) / 2 * ds).sum(), ((y[1:] + y[:-1]) / 2 * ds).sum() - 1, np.hypot(x[-1], y[-1]) - end, q[0] * q[1] + q[2] * q[3] - turn]
        got = least_squares(miss, [rng.uniform(0.3, 3), rng.uniform(0.2, 4), rng.uniform(0.3, 3), rng.uniform(0.2, 4)], bounds=([-1, 0.1, -1, 0.1], [4, 6, 4, 6]))
        if got.cost > 1e-16:
            continue
        x, y, ds = two_arcs(*got.x)
        rr, a = np.hypot(x, y), np.unwrap(np.arctan2(y, x))
        first = 1 + pitch * (1 - a / (2 * np.pi))                              # the spiral's first coil goes round the other way
        if rr.min() < end - 0.01 or (rr > first - 0.4 * pitch)[a > 0.5].any() or a[-1] > 2 * np.pi:
            continue
        found.append(got.x)
    return found


print('\n4. Patek Philippe WO 2014/072781: spread of the hanging positions at 250 degrees')
out['wo2014'], pictures = [], []
stiff0 = Wire(0.565, 0.565 + 0.0868 * 14, 14, lambda a, b: 32.2).stiff
def spread(w):
    v = w.rate(fine, si(w))[75]
    return min(max(abs(v @ [np.cos(t + q), np.sin(t + q)]) for q in (0, np.pi / 2)) * 2 for t in np.linspace(0, np.pi / 2, 91)), 2 * np.hypot(*v)
def note(label, w, said, **more):
    lo, hi = spread(w)
    out['wo2014'].append(dict(case=label, least=float(lo), most=float(hi), printed=said, **more))
    return lo, hi, said
def say(label, got):
    print('   %-62s ours %.2f to %.2f, they print %.1f' % (label, min(q[0] for q in got), max(q[1] for q in got), got[0][2]))
print('   (the range is over how the watch is turned, and over the curves tried)')
say('inner radius 0.565', [note('inner radius 0.565', Wire(0.565, 0.565 + 0.0868 * 14, 14, lambda a, b: 32.2), 3.2)])
rng = np.random.default_rng(1)
for how, pitch in (('same pitch and wire', 0.0868), ('same outer radius and stiffness', (0.565 + 0.0868 * 14 - 0.300) / 14)):
    keep = how.startswith('same outer')
    def cut(**k):
        w = Wire(thick=lambda a, b: 32.2, **k)
        e = 32.2 * (stiff0 / w.stiff) ** (1 / 3) if keep else 32.2
        return Wire(thick=lambda a, b: e, **k)
    say('0.300, ' + how, [note('0.300, ' + how, cut(r1=0.300, r2=0.300 + pitch * 14, turns=14), 1.1)])
    for join in (1, 1.5, 2, 2.5, 3):                                                # the curve takes the place of this many coils
        rho, got = 0.300 + pitch * join, []
        for q in grossmann(0.300 / rho, pitch / rho, rng):
            x, y, _ = two_arcs(*q)
            pts = np.c_[x, -y][::-1] * rho
            w = cut(r1=rho, r2=0.300 + pitch * 14, turns=14 - join, inner=pts)
            pictures.append((how, join, w))
            got.append(note('0.300 and an inner curve for %.1f coils, %s' % (join, how), w, 0.6, arcs=q.tolist(), begins_at_mm=rho))
        say('0.300, inner curve for %.1f coils, %s' % (join, how), got) if got else print('   0.300, inner curve for %.1f coils, %s: none found that keeps clear' % (join, how))
if '--picture' in __import__('sys').argv:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, max(1, (len(pictures) + 1) // 2), figsize=(18, 9), squeeze=False)
    for a, (how, join, w) in zip(ax.flat, pictures):
        a.plot(w.x0 * 1e3, w.y0 * 1e3, 'k', lw=0.6); a.add_patch(plt.Circle((0, 0), 0.3, fill=False, color='r')); a.set_aspect('equal'); a.set_xlim(-0.8, 0.8); a.set_ylim(-0.8, 0.8); a.set_title('%s, %.1f' % (how[:16], join), fontsize=8)
    fig.savefig('/tmp/inner.png', dpi=70)
(pathlib.Path(__file__).resolve().parent.parent / 'build' / 'hairspring_outside.json').write_text(json.dumps(out, indent=1, default=lambda q: float(q) if np.isscalar(q) else q.tolist()) + '\n')
