"""Workshop for the crew: closed solids, fast exact booleans, one material per face. Millimetres, movement frame, z up out of the back.

    from crew.kit import *            # run a part file from the repository root:  python crew/parts/NAME.py
    s = prism(outline('train_bridge'), 0, 1.95, top=.18, mat='nickel_striped')      # flat plate with a polished 45 degree bevel, inner corners sharp
    s -= at(cyl(.605, -1, 3, 'nickel_plain'), x, y)                                  # a cut face takes the material of the tool that cut it
    c = Crew('train_bridge'); c.add('bridge', s, what='...', material='...', ...); c.save()
"""
import json, math, os, struct, sys
import numpy as np, manifold3d as m3
from manifold3d import Manifold, CrossSection, Mesh64
from shapely.geometry import Polygon, MultiPolygon, Point, LineString, box as rect
from shapely.ops import unary_union
from shapely import affinity

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "build", "crew"); REFD = os.path.join(ROOT, "crew", "ref"); PI = math.pi
SEG = 0.004                                     # sagitta of a round, mm: a circle of radius r gets enough sides to stay this close
MATERIALS = "nickel_striped nickel_perlage nickel_plain nickel_grained bevel_polished steel_blued steel_black_polished steel_plain steel_grained steel_sunray steel_circular steel_thread brass_gilt brass_circular brass_plain glucydur gold rhodium hairspring spring_steel mainspring ruby ruby_pallet shellac engraving_ink engraving_gilt oil grease dial_enamel dial_ink lume wood leather felt glass rubber aluminium steel_blackened".split()
IDS = {}; _of = {}
GEO = json.load(open(os.path.join(ROOT, "build", "geometry.json"))); LAY = GEO["layout"]
REF = json.load(open(os.path.join(REFD, "ref.json")))["parts"]; PAR = json.load(open(os.path.join(ROOT, "build", "params.json")))      # REF: every measured part, where it is and what holds it. PAR: movement.yaml, every number
AT = {k: tuple(v) for k, v in LAY["arbors"].items()}; GEARS = LAY["gears"]; BAL = AT["balance"]; PAL = AT["pallet"]


def mid(mat):
    """The id that marks every face of one material."""
    if mat not in MATERIALS: raise ValueError(f"no material called {mat}; known: {' '.join(MATERIALS)}")
    if mat not in _of: i = Manifold.reserve_ids(1); _of[mat] = i; IDS[i] = mat
    return _of[mat]


def solid(v, t, mats):
    """Closed solid from vertices, triangles and a material per triangle (or one for all)."""
    v = np.asarray(v, float); t = np.asarray(t, int)
    if isinstance(mats, str): mats = [mats] * len(t)
    names = sorted(set(mats)); o = np.array([names.index(q) for q in mats]); k = np.argsort(o, kind="stable"); t = t[k]; o = o[k]
    ri = [0] + [int(3 * (o <= i).sum()) for i in range(len(names))]
    s = Manifold(Mesh64(vert_properties=np.ascontiguousarray(v), tri_verts=np.ascontiguousarray(t.astype(np.uint64)), run_index=np.array(ri, np.uint64), run_original_id=np.array([mid(n) for n in names], np.uint32)))
    if s.status() != m3.Error.NoError: raise ValueError(f"solid is not closed: {s.status()}")
    if s.volume() < 0: raise ValueError("solid is inside out")
    return s


# ---------------------------------------------------------------- flat shapes (shapely)
def nseg(r): return max(16, int(math.ceil(PI / math.acos(max(-1, 1 - SEG / max(r, SEG * 1.01))) / 4) * 4))
def circle(r, x=0, y=0, n=None): n = n or nseg(r); a = np.arange(n) * 2 * PI / n; return Polygon(np.c_[x + r * np.cos(a), y + r * np.sin(a)])
def ring(r0, r1, x=0, y=0): return circle(r1, x, y).difference(circle(r0, x, y))
def slot(p, q, w): return LineString([p, q]).buffer(w / 2, quad_segs=nseg(w / 2) // 4)
def arc_slot(r, a0, a1, w, x=0, y=0): n = max(8, int(abs(a1 - a0) * r / .05)); a = np.linspace(a0, a1, n); return LineString(np.c_[x + r * np.cos(a), y + r * np.sin(a)]).buffer(w / 2, quad_segs=8)
def turn2(p, a, x=0, y=0): return affinity.rotate(p, a, origin=(0, 0), use_radians=True) if not (x or y) else affinity.translate(affinity.rotate(p, a, origin=(0, 0), use_radians=True), x, y)
def move2(p, x, y): return affinity.translate(p, x, y)
def grow(p, d, sharp=True): return p.buffer(d, join_style="mitre" if sharp else "round", mitre_limit=8, quad_segs=24)
def soften(p, r_in=0, r_out=0):
    """Round the inner corners by r_in and the outer ones by r_out."""
    if r_in: p = p.buffer(r_in, quad_segs=16).buffer(-r_in, quad_segs=16)
    if r_out: p = p.buffer(-r_out, quad_segs=16).buffer(r_out, quad_segs=16)
    return p


def _loops(poly):
    polys = [poly] if poly.geom_type == "Polygon" else [g for g in poly.geoms if g.geom_type == "Polygon" and g.area > 1e-7]
    out = []
    for p in polys:
        for i, r in enumerate([p.exterior] + list(p.interiors)):
            c = np.array(r.coords)[:-1, :2]; keep = np.linalg.norm(c - np.roll(c, 1, 0), axis=1) > 1e-5; c = c[keep]
            if len(c) < 3: continue
            ccw = np.sum(c[:, 0] * np.roll(c[:, 1], -1) - np.roll(c[:, 0], -1) * c[:, 1]) > 0
            if ccw != (i == 0): c = c[::-1]
            out.append(c)
    return out


def _inset(c, d):
    """Loop moved to its left by d. Each corner keeps a partner, so a bevel is flat facets and every inner corner stays a crisp mitre. Edges that vanish are dropped."""
    n = len(c)
    if abs(d) < 1e-9: return c.copy()
    e = np.roll(c, -1, 0) - c; L = np.linalg.norm(e, axis=1); e = e / L[:, None]; nn = np.c_[-e[:, 1], e[:, 0]]; act = list(range(n))
    def corner(i, j):                           # meeting point of moved edges i and j, i before j
        if (i + 1) % n == j or n == len(act) and (i + 1) % n == j: p = c[j]
        cr = e[i, 0] * e[j, 1] - e[i, 1] * e[j, 0]; pi = c[(i + 1) % n] + d * nn[i]; pj = c[j] + d * nn[j]
        if abs(cr) < 1e-4: return (pi + pj) / 2
        w = pj - pi; s = (w[0] * e[j, 1] - w[1] * e[j, 0]) / cr; q = pi + e[i] * s
        return q if np.linalg.norm(q - (pi + pj) / 2) < 12 * abs(d) else (pi + pj) / 2
    while len(act) > 3:
        m = len(act); Q = np.array([corner(act[k - 1], act[k]) for k in range(m)]); R = np.roll(Q, -1, 0) - Q; g = (R * e[act]).sum(1); bad = [k for k in range(m) if g[k] < -1e-9]
        if not bad: break
        bad.sort(key=lambda k: g[k]); gone = set()
        for k in bad:
            if not ({k, (k - 1) % m, (k + 1) % m} & gone): gone.add(k)
        act = [a for k, a in enumerate(act) if k not in gone]
    m = len(act); Q = np.array([corner(act[k - 1], act[k]) for k in range(m)]); out = np.zeros_like(c); k = 0
    for i in range(n):                          # corner i sits before edge i: it goes to the corner before the next edge that is still there
        j = next((k for k in range(m) if act[k] >= i), 0); out[i] = Q[j]
    return out


def loft(poly, levels, mats, bot="nickel_plain", top="nickel_plain"):
    """Solid through levels [(z, inset), ...] from the bottom up; mats has one name per step between levels."""
    loops = _loops(poly); V = []; T = []; M = []; idx = {}
    def vid(p, z):
        k = (round(p[0], 6), round(p[1], 6), round(z, 6))
        if k not in idx: idx[k] = len(V); V.append(k)
        return idx[k]
    lev = [[_inset(c, d) for c in loops] for z, d in levels]
    ids = [[[vid(p, z) for p in l] for l in L] for (z, d), L in zip(levels, lev)]
    for k in range(len(levels) - 1):
        for l in range(len(loops)):
            a, b = ids[k][l], ids[k + 1][l]; n = len(a)
            for i in range(n):
                j = (i + 1) % n
                for t in ((a[i], a[j], b[j]), (a[i], b[j], b[i])):
                    if len(set(t)) == 3: T.append(t); M.append(mats[k])
    for k, up, mt in ((0, False, bot), (len(levels) - 1, True, top)):
        P = []; I = []
        for l, q in zip(lev[k], ids[k]):
            w = [i for i in range(len(q)) if q[i] != q[i - 1]]
            if len(w) > 2: P.append(np.array([V[q[i]][:2] for i in w], float)); I += [q[i] for i in w]
        for t in m3.triangulate(P, allow_convex=False):
            t = [I[x] for x in t]
            if len(set(t)) == 3: T.append(t if up else t[::-1]); M.append(mt)
    return solid(V, T, M)


def prism(poly, z0, z1, top=0., bottom=0., mat="nickel_plain", side=None, bot=None, bevel="bevel_polished", steep=1., rounded=0):
    """Plate between z0 and z1 with a bevel top and bottom (width in mm; its depth is width * steep). rounded=3 swells the bevel a little, as a hand polished one."""
    if isinstance(poly, (list, tuple)): poly = Polygon(poly)
    side = side or mat; bot = bot or mat; L = []; M = []
    def bev(w, z, up):
        if not rounded: return [(0, w * steep), (w, 0)]
        return [(w * s - .035 * w * math.sin(PI * s), w * steep * (1 - s) - .035 * w * math.sin(PI * s) * steep) for s in np.linspace(0, 1, rounded + 1)]
    if bottom: L += [(z0 + h, max(d, 0)) for d, h in bev(bottom, z0, 0)][::-1]; M += [bevel] * (len(L) - 1)
    else: L += [(z0, 0.)]
    M += [side]
    if top: b = bev(top, z1, 1); L += [(z1 - h, max(d, 0)) for d, h in b]; M += [bevel] * (len(b) - 1)
    else: L += [(z1, 0.)]
    return loft(poly, L, M, bot, mat)


# ---------------------------------------------------------------- round shapes
def lathe(profile, mat="steel_plain", x=0, y=0, n=None, mats=None):
    """Turned part from a closed outline [(r, z), ...] walked with the metal on the left (up the outside, down the inside or the axis). mats: one per edge."""
    p = [(max(0., float(r)), float(z)) for r, z in profile]; k = len(p); mats = mats or [mat] * k; n = n or nseg(max(r for r, z in p)); a = np.arange(n) * 2 * PI / n; V = []; I = []; T = []; M = []
    if sum(p[i][0] * p[(i + 1) % k][1] - p[(i + 1) % k][0] * p[i][1] for i in range(k)) < 0: p = p[::-1]; mats = [mats[(k - 2 - i) % k] for i in range(k)]
    for r, z in p:
        if r < 1e-7: I.append([len(V)] * n); V.append((x, y, z))
        else: I.append(list(range(len(V), len(V) + n))); V += [(x + r * c, y + r * s, z) for c, s in zip(np.cos(a), np.sin(a))]
    for i in range(k):
        A, B = I[i], I[(i + 1) % k]
        for q in range(n):
            w = (q + 1) % n
            for t in ((A[q], A[w], B[w]), (A[q], B[w], B[q])):
                if len(set(t)) == 3: T.append(t); M.append(mats[i % len(mats)])
    return solid(V, T, M)


def cyl(r, z0, z1, mat="steel_plain", x=0, y=0, top=0., bottom=0., bevel=None):
    b = bevel or mat; P = [(0, z0), (r - bottom, z0)] + ([(r, z0 + bottom)] if bottom else []) + [(r, z1 - top)] + ([(r - top, z1)] if top else []) + [(0, z1)]
    m = [mat] + ([b] if bottom else []) + [mat] + ([b] if top else []) + [mat, mat]; return lathe(P, x=x, y=y, mats=m)
def tube(r0, r1, z0, z1, mat="steel_plain", x=0, y=0, c=0.):
    return lathe([(r0 + c, z0), (r1 - c, z0), (r1, z0 + c), (r1, z1 - c), (r1 - c, z1), (r0 + c, z1), (r0, z1 - c), (r0, z0 + c)] if c else [(r0, z0), (r1, z0), (r1, z1), (r0, z1)], mat, x, y)
def cone(r0, r1, z0, z1, mat="bevel_polished", x=0, y=0): return lathe([(0, z0), (r0, z0), (r1, z1), (0, z1)], mat, x, y)
def ball(r, x, y, z, mat="steel_plain", n=48): a = np.linspace(-PI / 2, PI / 2, n // 2 + 1); return lathe([(r * math.cos(t), z + r * math.sin(t)) for t in a], mat, x, y, n)
def bar(x0, x1, y0, y1, z0, z1, mat="steel_plain", c=0.): return prism(rect(x0, y0, x1, y1), z0, z1, c, c, mat, bevel=mat)


def ribbon(pts, w, z0, z1, mat="spring_steel", bevel=0.):
    """Flat strip on edge along points [(x, y), ...], w thick, from z0 to z1. Open ends."""
    p = np.asarray(pts, float); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.c_[-t[:, 1], t[:, 0]] * np.asarray(w).reshape(-1, 1) / 2 if np.ndim(w) else np.c_[-t[:, 1], t[:, 0]] * w / 2
    return prism_strip(p + n, p - n, z0, z1, mat, bevel)


def prism_strip(a, b, z0, z1, mat, c=0.):
    """Strip between two lines of points with the same count: quads all along, so a thousand coils stay clean."""
    k = len(a); u = (b - a); L = np.linalg.norm(u, axis=1)[:, None]; u = u / L; S = [(a, z0 + c), (a, z1 - c)] + ([(a + u * c, z1), (b - u * c, z1)] if c else []) + [(b, z1 - c), (b, z0 + c)] + ([(b - u * c, z0), (a + u * c, z0)] if c else []); q = len(S)
    if not c: S = [(a, z0), (a, z1), (b, z1), (b, z0)]; q = 4
    V = np.concatenate([np.c_[p, np.full(k, z)] for p, z in S]); T = []
    for j in range(q):
        w = (j + 1) % q; i = np.arange(k - 1); A, B, C, D = j * k + i, j * k + i + 1, w * k + i + 1, w * k + i; T += [np.c_[A, B, C], np.c_[A, C, D]]
    T = np.concatenate(T); e = [j * k for j in range(q)]; f = [j * k + k - 1 for j in range(q)]
    T = np.concatenate([T, [[e[0], e[j], e[j + 1]] for j in range(1, q - 1)], [[f[0], f[j + 1], f[j]] for j in range(1, q - 1)]])
    x = V[T]; vol = np.einsum("ij,ij->i", x[:, 0], np.cross(x[:, 1], x[:, 2])).sum()
    return solid(V, T if vol > 0 else T[:, ::-1], mat)


def wire(pts, r, mat="spring_steel", n=16):
    """Round wire along points in space (n x 3), closed ends."""
    p = np.asarray(pts, float); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; k = len(p); r = np.broadcast_to(np.asarray(r, float), (k,)); u = np.cross(t[0], [0, 0, 1.]); u = np.cross(t[0], [0, 1., 0]) if np.linalg.norm(u) < .1 else u; u /= np.linalg.norm(u); V = []
    for i in range(k):
        u = u - t[i] * (u @ t[i]); u /= np.linalg.norm(u); w = np.cross(t[i], u); a = np.arange(n) * 2 * PI / n; V += list(p[i] + r[i] * (np.outer(np.cos(a), u) + np.outer(np.sin(a), w)))
    T = [t_ for i in range(k - 1) for j in range(n) for t_ in ((i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n), (i * n + j, (i + 1) * n + (j + 1) % n, (i + 1) * n + j))]
    V += [p[0], p[-1]]; T += [(k * n, (j + 1) % n, j) for j in range(n)] + [(k * n + 1, (k - 1) * n + j, (k - 1) * n + (j + 1) % n) for j in range(n)]
    x = np.array(V)[np.array(T)]; vol = np.einsum("ij,ij->i", x[:, 0], np.cross(x[:, 1], x[:, 2])).sum(); return solid(V, T if vol > 0 else np.array(T)[:, ::-1], mat)


def thread(r, pitch, z0, z1, mat="steel_thread", x=0, y=0, n=40, end=.25, core=None):
    """Outside thread (60 degree, flat crest and root), one start, point chamfered at z0. A closed solid you add to a head or a shank."""
    d = .55 * pitch; ri = r - d; H = z1 - z0; turns = H / pitch + 2; m = int(turns * n) + 1; P = [(0., d), (.38 * pitch, 0.), (.5 * pitch, 0.), (.88 * pitch, d)]; V = []; T = []
    a = np.arange(m) * 2 * PI / n; zz = z0 - pitch + a / (2 * PI) * pitch; q = 4
    for h, s in P: V += [((r - s) * math.cos(t), (r - s) * math.sin(t), z + h) for t, z in zip(a, zz)]
    V += [((ri - .3 * d) * math.cos(t), (ri - .3 * d) * math.sin(t), z + .88 * pitch) for t, z in zip(a, zz)] + [((ri - .3 * d) * math.cos(t), (ri - .3 * d) * math.sin(t), z) for t, z in zip(a, zz)]; q = 6
    for j in range(q):
        w = (j + 1) % q
        for i in range(m - 1): T += [(j * m + i, j * m + i + 1, w * m + i + 1), (j * m + i, w * m + i + 1, w * m + i)]
    T += [(0, j * m, (j + 1) * m) for j in range(1, q - 1)] + [(m - 1, (j + 1) * m + m - 1, j * m + m - 1) for j in range(1, q - 1)]
    X = np.array(V)[np.array(T)]; vol = np.einsum("ij,ij->i", X[:, 0], np.cross(X[:, 1], X[:, 2])).sum(); s = solid(V, T if vol > 0 else np.array(T)[:, ::-1], mat) + cyl(ri + .004, z0 - pitch, z1 + pitch, mat)
    keep = lathe([(0, z0), (r - d * 1.1, z0), (r + .02, z0 + end), (r + .02, z1), (0, z1)], mat); return at(s ^ keep, x, y)


# ---------------------------------------------------------------- moves, paint, reference
def at(s, x=0, y=0, z=0, a=0.): return (s.rotate((0, 0, math.degrees(a))) if a else s).translate((x, y, z))
def turn(s, a, x=0, y=0): return s.translate((-x, -y, 0)).rotate((0, 0, math.degrees(a))).translate((x, y, 0))
def along_x(s, x=0, y=0, z=0): """A part turned about +z laid along +x (its z becomes x)."""; return s.rotate((0, 90, 0)).translate((x, y, z))
def join(*s): s = [q for p in s for q in (p if isinstance(p, (list, tuple)) else [p])]; return Manifold.batch_boolean(s, m3.OpType.Add)
def minus(s, *t): t = [q for p in t for q in (p if isinstance(p, (list, tuple)) else [p])]; return Manifold.batch_boolean([s] + t, m3.OpType.Subtract) if t else s


def faces(s):
    """vertices, triangles, material name of each triangle."""
    m = s.to_mesh64(); v = np.array(m.vert_properties)[:, :3]; t = np.array(m.tri_verts).astype(int); mf, mt = np.array(m.merge_from_vert, int), np.array(m.merge_to_vert, int)
    r = np.arange(len(v)); r[mf] = mt; t = r[t]; ri = np.array(m.run_index, int) // 3; o = np.array(m.run_original_id, int); mats = np.empty(len(t), object)
    for a, b, i in zip(ri[:-1], ri[1:], o): mats[a:b] = IDS.get(i, "steel_plain")
    return v, t, mats


def paint(s, mat, where=None):
    """Give faces another material. where(c, n) gets the middle and the normal of every triangle (two n x 3 arrays) and returns a mask."""
    v, t, M = faces(s); X = v[t]; n = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-30)[:, None]
    M[np.ones(len(t), bool) if where is None else where(X.mean(1), n)] = mat; mid(mat); return solid(v, t, list(M))


_ref = None
def ref(id, mat="steel_plain"):
    """The solid of the measured machine (cad/parts.py), fits and all, as a closed solid in one material."""
    global _ref
    if _ref is None: _ref = np.load(os.path.join(REFD, "ref.npz"))
    v, t = _ref[id + ".v"].astype(float), _ref[id + ".t"].astype(int)
    for tol in (1e-6, 1e-5, 1e-4, 1e-3):
        k = np.round(v / tol).astype(np.int64); u, inv = np.unique(k, axis=0, return_inverse=True); inv = inv.reshape(-1); w = np.zeros((len(u), 3)); w[inv] = v; q = inv[t]; q = q[(q[:, 0] != q[:, 1]) & (q[:, 1] != q[:, 2]) & (q[:, 0] != q[:, 2])]
        try: return solid(w, q, mat)
        except ValueError: pass
    raise ValueError(f"{id}: the measured solid does not close; use section(id, z) and build it again")


def section(id, z, tidy=.0008):
    """Flat cut through the measured part at height z, as a shapely shape. This is where outlines, holes and pockets come from."""
    s = ref(id) if isinstance(id, str) else id; L = [np.array(p) for p in s.slice(z).to_polygons()]; out = Polygon()
    for p in L:
        if len(p) > 2: q = Polygon(p).buffer(0); out = out.symmetric_difference(q)
    return out.simplify(tidy)
def outline(id, z=None):
    """Outer edge only of the biggest piece, half way up the part unless you give z."""
    if z is None: b = ref(id).bounding_box(); z = (b[2] + b[5]) / 2
    q = section(id, z); q = max(q.geoms, key=lambda g: g.area) if q.geom_type != "Polygon" else q; return Polygon(q.exterior)
def gear2(name, extra=0.):
    """True tooth outline of a wheel or pinion of the train, about its own arbor at (0, 0), turned to mesh. names: GEARS."""
    return Polygon(np.array(json.load(open(os.path.join(REFD, "gears.json")))[name])).buffer(0) if not extra else turn2(gear2(name), extra)


def letters(text, h, x=0, y=0, a=0., stroke=None, middle=True, font="DejaVu Sans"):
    """Words as a flat shape, capitals h high, ends rounded as a cutter leaves them. crew/letters.py gives single stroke letters when it is there."""
    try: from crew.letters import words; q = words(text, h, stroke)
    except ImportError:
        from matplotlib.textpath import TextPath; from matplotlib.font_manager import FontProperties
        q = Polygon()
        for p in TextPath((0, 0), text, size=100, prop=FontProperties(family=font)).to_polygons(closed_only=True): q = q.symmetric_difference(Polygon(p).buffer(0))
        q = affinity.scale(q, h / 72.9, h / 72.9, origin=(0, 0)); q = q.buffer(-h * .02).buffer(h * .02, quad_segs=6)
    b = q.bounds; q = move2(q, -(b[0] + b[2]) / 2 if middle else -b[0], -h / 2 if middle else 0); return move2(turn2(q, a), x, y)
def arc_letters(text, h, r, a_mid, x=0, y=0, inside=False, stroke=None, space=.18):
    """Words along a circle, read from the middle outward, or from outside with inside=True."""
    G = [letters(c, h, stroke=stroke, middle=True) if c != " " else None for c in text]; W = [(g.bounds[2] - g.bounds[0] if g is not None else h * .35) + h * space for g in G]; tot = sum(W); s = 1 if inside else -1; t = -tot / 2; out = []
    for g, w in zip(G, W):
        ang = a_mid + s * (t + w / 2) / r; t += w
        if g is not None: out.append(move2(turn2(g, ang + (PI / 2 if inside else -PI / 2)), x + r * math.cos(ang), y + r * math.sin(ang)))
    return unary_union(out)


# ---------------------------------------------------------------- parts that come in many places
def screw(head_r, head_h, r, length, pitch=.12, slot_w=None, slot_d=None, mat="steel_blued", bevel=.05, a=.4, dome=0., thread_len=None, neck=0.):
    """Screw standing head up at the origin: underside of the head at z = 0. Head flat and polished, fine bevel, slot with walls and floor, true thread, pointed end."""
    slot_w = slot_w or head_r / 4; slot_d = slot_d or head_h * .5; tl = thread_len or length * .8; k = 10
    top = [(head_r, 0), (head_r, head_h - bevel), (head_r - bevel, head_h)] + ([(head_r * (1 - i / k) - bevel * (1 - i / k), head_h + dome * (1 - (1 - i / k) ** 2)) for i in range(1, k)] if dome else []) + [(0, head_h + dome)]
    mt = [mat, "steel_black_polished" if mat == "steel_plain" else mat, "bevel_polished" if mat != "steel_blued" else "steel_blued"]
    h = lathe([(0, -.02)] + [(r * .96, -.02), (r * .96, 0)] + top, mats=["steel_plain", "steel_plain", "steel_plain", mat, mt[2]] + [mat] * (len(top) - 2) + ["steel_plain"])
    s = join(h, cyl(r * .97, -(length - tl), 0.01, "steel_plain"), thread(r, pitch, -length, -(length - tl) + .02)); w = slot_w / 2; c = min(.02, slot_w * .1)
    sl = prism(rect(-head_r * 2, -w, head_r * 2, w), head_h - slot_d, head_h + 1, mat="steel_plain") + prism(rect(-head_r * 2, -w - c, head_r * 2, w + c), head_h + dome, head_h + 1, mat="bevel_polished", bevel="bevel_polished")
    wedge = loft(rect(-head_r * 2, -w - c, head_r * 2, w + c), [(head_h + dome - c, c), (head_h + dome, 0), (head_h + 1, 0)], ["bevel_polished"] * 2); return at(minus(s, sl, wedge), a=a)


def jewel(r, hole, z0, z1, sink_r, sink_d, up=True, mat="ruby", c=.04, x=0, y=0, dome=0.):
    """Pressed jewel: olive hole, round oil sink on the outer side (up or down), bevelled rim."""
    h = hole / 2; H = z1 - z0; o = .35 * (H - sink_d); zz = lambda z: z0 + z if up else z1 - z; ol = [(h + .12 * o * (2 * t - 1) ** 2, t * (H - sink_d)) for t in np.linspace(0, 1, 9)]
    R = (sink_r ** 2 + sink_d ** 2) / (2 * sink_d); th1 = math.asin(min(1, sink_r / R)); th0 = math.asin(min(1, ol[-1][0] / R)); zc = H - sink_d + R * math.cos(th0) ; cup = [(R * math.sin(t), H - (R - R * math.cos(th1)) + (R - R * math.cos(t)) - 0) for t in np.linspace(th0, th1, 14)]; cup[0] = ol[-1]
    P = [(ol[0][0], 0), (r - c, 0), (r, c), (r, H - c), (r - c, H)] + cup[::-1] + ol[::-1][1:-1]
    return lathe([(q[0], zz(q[1])) for q in P], mat, x, y)


# ---------------------------------------------------------------- the crew book: names, reasons, files
def smooth_normals(v, t, M=None, deg=32):
    """Corner normals: faces that meet at less than deg share a normal, weighted by corner angle; sharper edges stay sharp, and so does every line where the finish changes."""
    X = v[t]; fn = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]); fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-30)[:, None]; w = np.zeros((len(t), 3))
    for k in range(3): a, b = X[:, (k + 1) % 3] - X[:, k], X[:, (k + 2) % 3] - X[:, k]; w[:, k] = np.arccos(np.clip((a * b).sum(1) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-30), -1, 1))
    c = t.reshape(-1); f = np.repeat(np.arange(len(t)), 3); o = np.argsort(c, kind="stable"); c, f = c[o], f[o]; W = w.reshape(-1)[o]; st = np.r_[0, np.flatnonzero(np.diff(c)) + 1, len(c)]; N = np.zeros((len(c), 3)); cs = math.cos(math.radians(deg)); g = np.unique(M.astype(str), return_inverse=True)[1].reshape(-1) if M is not None else np.zeros(len(t), int)
    for a, b in zip(st[:-1], st[1:]): F = fn[f[a:b]]; G = g[f[a:b]]; N[a:b] = ((F @ F.T > cs) * (G[:, None] == G[None, :]) * W[a:b][None, :]) @ F
    out = np.zeros_like(N); out[o] = N / np.maximum(np.linalg.norm(N, axis=1), 1e-30)[:, None]; return out.reshape(-1, 3, 3)


AXIS = dict(escape="escape", fourth="fourth", third="third", centre="centre", barrel="barrel", mainspring="barrel", lever="pallet", balance="balance")
def pose(group):
    """How far a turning group stands from its drawn angle, in radians: crew/pose.py works it out (a tooth locked on a stone, the balance on its way). Nothing else needs to know: save() turns every part with moves=group."""
    try: from crew.pose import POSE
    except ImportError: return 0.
    return POSE.get(group, 0.)
def posed(moves, p):
    a = pose(moves) if moves in AXIS else 0.
    if not a: return p
    (cx, cy), (x, y, z, b) = AT[AXIS[moves]], p; c, s = math.cos(a), math.sin(a); return (cx + c * (x - cx) - s * (y - cy), cy + s * (x - cx) + c * (y - cy), z, b + a)


def whole(name):
    """The exact closed solids of a finished subsystem, as saved: {part: (solid, [(x, y, z, angle), ...])}. Use this for cutting and checking, not the glb, whose points are split and rounded."""
    z = np.load(f"{OUT}/{name}.npz"); return {k[:-2]: (solid(z[k], z[k[:-2] + ".t"], [MATERIALS[i] for i in z[k[:-2] + ".m"]]), [tuple(p) for p in z[k[:-2] + ".at"]]) for k in z.files if k.endswith(".v")}


class Crew:
    """Everything one builder makes. add() each part once, save() writes build/crew/<name>.glb and .json and prints what is wrong."""
    def __init__(self, name): self.name = name; self.parts = {}
    def add(self, name, s, what="", material="", process="", located="", held="", moves="fixed", places=None, basis="ours", blow=(0, 0, 0)):
        """what: the job it does. material, process, located, held: real words. moves: fixed, or the thing it turns with (see LAYOUT.md).
        places: [(x, y, z, angle), ...] to set the same part many times. basis: published, measured, computed or assumed, and from where. blow: way it goes in the exploded picture, mm."""
        if name in self.parts: raise ValueError(f"two parts called {name}")
        self.parts[name] = dict(s=s, what=what, material=material, process=process, located=located, held=held, moves=moves, places=[(tuple(p) + (0, 0, 0, 0))[:4] for p in places] if places else [(0, 0, 0, 0)], basis=basis, blow=blow); return s
    def world(self, name): p = self.parts[name]; return [at(p["s"], *posed(p["moves"], q)) for q in p["places"]]
    def save(self, overlaps=True, allow=()):
        """allow: pairs of names that press into each other on purpose, ('pin', 'bridge')."""
        os.makedirs(OUT, exist_ok=True); meta = {}; bad = []; n = 0; tris = 0; W = []
        for k, p in self.parts.items():
            s = p["s"]; q = s.decompose()
            if s.is_empty() or s.volume() <= 0: bad.append(f"{k}: empty"); continue
            if len(q) > 1 and not set(faces(s)[2]) <= {"engraving_ink", "engraving_gilt", "dial_ink", "dial_enamel", "lume", "oil", "grease", "shellac", "bevel_polished"}: bad.append(f"{k}: {len(q)} loose pieces, volumes {[round(z.volume(), 6) for z in q][:6]}")
            w = self.world(k); b = np.array([z.bounding_box() for z in w]); W += [(k, z, z.bounding_box()) for z in w]; n += len(w); tris += s.num_tri()
            meta[k] = {i: p[i] for i in ("what", "material", "process", "located", "held", "moves", "places", "basis", "blow")} | dict(volume=round(s.volume(), 6), closed=True, triangles=s.num_tri(), lo=b[:, :3].min(0).round(4).tolist(), hi=b[:, 3:].max(0).round(4).tolist())
            for i in ("what", "material", "process", "located", "held"):
                if not p[i]: bad.append(f"{k}: no word for {i}")
        if overlaps:
            for i in range(len(W)):
                for j in range(i):
                    (a, A, x), (c, B, y) = W[i], W[j]
                    if all(x[d] < y[d + 3] and y[d] < x[d + 3] for d in range(3)) and (a, c) not in allow and (c, a) not in allow:
                        o = (A ^ B).volume()
                        if o > 2e-5: bad.append(f"{a} runs into {c}: {o:.5f} mm3")
        json.dump(dict(subsystem=self.name, parts=meta), open(f"{OUT}/{self.name}.json", "w"), indent=1); self.glb(f"{OUT}/{self.name}.glb"); Z = {}
        for k, p in self.parts.items(): v, t, M = faces(p["s"]); Z[k + ".v"], Z[k + ".t"], Z[k + ".m"] = v, t.astype(np.uint32), np.array([MATERIALS.index(q) for q in M], np.uint8); Z[k + ".at"] = np.array([posed(p["moves"], q) for q in p["places"]], float)
        np.savez(f"{OUT}/{self.name}.npz", **Z)
        print(f"{self.name}: {len(meta)} kinds, {n} pieces, {tris} triangles, {os.path.getsize(f'{OUT}/{self.name}.glb') / 1e6:.2f} MB"); [print("  !", b) for b in bad]; return meta
    def glb(self, path):
        bin_ = bytearray(); acc = []; views = []; meshes = []; nodes = []; mats = []; mi = {}
        def buf(a, target, typ, comp):
            while len(bin_) % 4: bin_.append(0)
            views.append(dict(buffer=0, byteOffset=len(bin_), byteLength=a.nbytes, target=target)); bin_.extend(a.tobytes()); d = dict(bufferView=len(views) - 1, componentType=comp, count=len(a) if typ != "SCALAR" else a.size, type=typ)
            if typ == "VEC3" and target == 34962: d |= dict(min=a.min(0).tolist(), max=a.max(0).tolist())
            acc.append(d); return len(acc) - 1
        for k, p in self.parts.items():
            v, t, M = faces(p["s"]); N = smooth_normals(v, t, M); pr = []
            for mt in sorted(set(M)):
                w = M == mt; pos = v[t[w]].reshape(-1, 3); no = N[w].reshape(-1, 3); key = np.c_[np.round(pos, 5), np.round(no, 2)]; u, i, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); flip = lambda q: np.c_[q[:, 0], q[:, 2], -q[:, 1]].astype(np.float32)
                if mt not in mi: mi[mt] = len(mats); mats.append(dict(name=mt, pbrMetallicRoughness=dict(baseColorFactor=[.7, .7, .7, 1], metallicFactor=1., roughnessFactor=.3)))
                pr.append(dict(attributes=dict(POSITION=buf(flip(pos[i]), 34962, "VEC3", 5126), NORMAL=buf(flip(no[i]), 34962, "VEC3", 5126)), indices=buf(inv.reshape(-1).astype(np.uint32), 34963, "SCALAR", 5125), material=mi[mt]))
            meshes.append(dict(name=k, primitives=pr))
            for j, (x, y, z, a) in enumerate(posed(p["moves"], q) for q in p["places"]): nodes.append(dict(name=f"{self.name}.{k}.{j}", mesh=len(meshes) - 1, translation=[x, z, -y], rotation=[0, math.sin(a / 2), 0, math.cos(a / 2)], extras=dict(moves=p["moves"], blow=list(p["blow"]))))
        while len(bin_) % 4: bin_.append(0)
        g = dict(asset=dict(version="2.0", generator="crew/kit.py"), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=meshes, materials=mats, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(bin_))]); j = json.dumps(g, separators=(",", ":")).encode(); j += b" " * (-len(j) % 4)
        open(path, "wb").write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(j) + 8 + len(bin_)) + struct.pack("<II", len(j), 0x4E4F534A) + j + struct.pack("<II", len(bin_), 0x004E4942) + bin_)
