"""Stress, in a second code: gmsh meshes, CalculiX solves, decks kept in analysis/fe/decks. Balance pivot in a fall, one escape tooth, the stem of the fork.

    . ~/shop/env.sh; python analysis/fe/stress.py [--coarse]     about 3 min (coarse 10 s); reads out/knock.json for the force of each blow; writes out/stress.json
Every run is for a force of 1 newton; steel and brass are taken elastic, so the rest is multiplication.
"""
import gzip, json, math, os, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
import gmsh

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; P = json.loads((ROOT / "build/params.json").read_text()); G = json.loads((ROOT / "build/geometry.json").read_text())["escapement"]
STEEL, BRASS = (210e3, .31), (95e3, .33)
E_ = P["escapement"]; D = P["balance"]["pivot_diameter"]; ARM = .12           # arm to the foot of the pivot, the wear page's figure, ASSUMED there
DRAWN = .16 - (.1175 - P["fits"]["endshake_balance"] / 2)      # the same as cad/parts.py draws it: foot 0.16 above the pivot's end, hole of the jewel 0.085 to 0.15 above the cap stone


def tets(name, build, h, fine):
    """Quadratic tetrahedra of what build() leaves. fine: [(x, y, z, radius, size)] balls of small elements."""
    gmsh.initialize(); g = gmsh.model; gmsh.option.setNumber("General.Verbosity", 1); build(g.occ); g.occ.synchronize(); F = g.mesh.field; ids = []
    for x, y, z, r, s in fine:
        i = F.add("Ball")
        for k, v in dict(XCenter=x, YCenter=y, ZCenter=z, Radius=r, Thickness=3 * r, VIn=s, VOut=h).items(): F.setNumber(i, k, v)
        ids.append(i)
    m = F.add("Min"); F.setNumbers(m, "FieldsList", ids); F.setAsBackgroundMesh(m)
    for k, v in dict(MeshSizeExtendFromBoundary=0, MeshSizeFromPoints=0, MeshSizeFromCurvature=0, ElementOrder=2, HighOrderOptimize=1, SecondOrderLinear=0).items(): gmsh.option.setNumber("Mesh." + k, v)
    g.mesh.generate(3); t, x, _ = g.mesh.getNodes(); at = np.zeros(int(t.max()) + 1, int); at[t] = np.arange(len(t)); T = at[g.mesh.getElementsByType(11)[1]].reshape(-1, 10)[:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]; X = x.reshape(-1, 3)
    skin = np.unique(np.concatenate([at[g.mesh.getElementsByType(9, s)[1]] for _, s in g.getEntities(2)])); gmsh.finalize(); used = np.unique(T); new = np.zeros(len(X), int); new[used] = np.arange(len(used)); return X[used], new[T], new[np.intersect1d(skin, used)]


def solve(name, X, T, mat, fixed, load):
    """fixed: [(nodes, directions 1..3)], load: (nodes, weights, force vector). Returns node stresses (xx yy zz xy yz zx) and displacements."""
    n, w, f = load; w = np.asarray(w, float); w = w / w.sum(); L = ["*NODE, NSET=ALL"] + [f"{i + 1},{x:.7g},{y:.7g},{z:.7g}" for i, (x, y, z) in enumerate(X)] + ["*ELEMENT, TYPE=C3D10, ELSET=BODY"] + [f"{i + 1}," + ",".join(str(v + 1) for v in t) for i, t in enumerate(T)]
    L += ["*MATERIAL, NAME=M", "*ELASTIC", f"{mat[0]},{mat[1]}", "*SOLID SECTION, ELSET=BODY, MATERIAL=M", "*BOUNDARY"] + [f"{i + 1},{d},{d}" for ns, ds in fixed for i in ns for d in ds]
    L += ["*STEP", "*STATIC", "*CLOAD"] + [f"{i + 1},{d + 1},{q * f[d]:.8g}" for i, q in zip(n, w) for d in range(3) if f[d]] + ["*NODE FILE", "U", "*EL FILE", "S", "*END STEP", ""]; text = "\n".join(L)
    (HERE / "decks").mkdir(exist_ok=True); (HERE / "decks" / f"{name}.inp.gz").write_bytes(gzip.compress(text.encode(), 9, mtime=0))
    with tempfile.TemporaryDirectory() as d:
        Path(d, "j.inp").write_text(text); r = subprocess.run(["ccx", "-i", "j"], cwd=d, capture_output=True, text=True, env={**os.environ, "OMP_NUM_THREADS": os.environ.get("OMP_NUM_THREADS", "1")}); out = Path(d, "j.frd").read_text().splitlines() if Path(d, "j.frd").exists() else sys.exit(r.stdout[-800:])
    blocks, cur = {}, None
    for l in out:
        if l.startswith(" -4"): cur = blocks.setdefault(l.split()[1], [])
        elif l.startswith(" -1") and cur is not None: cur.append([float(l[13 + 12 * i:25 + 12 * i]) for i in range((len(l) - 13) // 12)])
        elif l.startswith(" -3"): cur = None
    return np.array(blocks["STRESS"]), np.array(blocks["DISP"])


def largest(S):
    """Largest principal stress by size at each node."""
    A = np.empty((len(S), 3, 3)); A[:, 0, 0], A[:, 1, 1], A[:, 2, 2] = S[:, 0], S[:, 1], S[:, 2]; A[:, 0, 1] = A[:, 1, 0] = S[:, 3]; A[:, 1, 2] = A[:, 2, 1] = S[:, 4]; A[:, 0, 2] = A[:, 2, 0] = S[:, 5]; return np.abs(np.linalg.eigvalsh(A)).max(1)


def staff(sizes, foot, arm, tag):
    """Lower end of the staff, held where it is thick. The jewel pushes sideways on a band of the pivot 0.06 mm long, its middle `arm` below the foot."""
    r = D / 2; prof = [(0, 0), (r * .5, 0), (r, .04), (r, foot), (r + .05, foot + .05), (.17, foot + .11), (.17, .55), (0, .55)]; out = []        # cad/parts.py balance()
    def build(o):
        p = [o.addPoint(a, 0, z) for a, z in prof]; l = [o.addLine(a, b) for a, b in zip(p, p[1:] + p[:1])]; s = o.addPlaneSurface([o.addCurveLoop(l)]); o.revolve([(2, s)], 0, 0, 0, 0, 0, 1, 2 * math.pi)
    for s in sizes:
        X, T, skin = tets("staff", build, .06, [(0, 0, foot, .08, s), (0, 0, foot - arm, .05, max(s, .014))]); band = skin[(abs(X[skin, 2] - (foot - arm)) < .031) & (X[skin, 0] > r * .3) & (np.hypot(X[skin, 0], X[skin, 1]) > r * .97)]; w = X[band, 0]; mid = float((w * X[band, 2]).sum() / w.sum())
        S, U = solve(f"staff_{tag}_{s}", X, T, STEEL, [(np.nonzero(X[:, 2] > .5499)[0], (1, 2, 3))], (band, w, (-1, 0, 0))); hand = lambda q: 32 * (q - mid) / (math.pi * D ** 3)
        # stress in the skin a fifth of the diameter below the foot, away from the corner, carried up the straight line of the bending moment: what a hand sum means by the stress at the foot
        q = foot - .2 * D; ring = skin[(abs(X[skin, 2] - q) < s) & (np.hypot(X[skin, 0], X[skin, 1]) > r * .97)]; fit = np.linalg.lstsq(X[ring][:, [0]] * (X[ring][:, [2]] - mid), S[ring, 2], rcond=None)[0][0]
        near = skin[(abs(X[skin, 2] - foot) < 1.1 * s)]; out.append(dict(size_mm=s, unknowns=3 * len(X), arm_mm=foot - mid, foot_MPa=abs(float(fit)) * r * (foot - mid), hand_foot_MPa=hand(foot), corner_MPa=float(largest(S)[near].max()), tip_moves_um=float(np.abs(U[band, 0]).mean() * 1e3))); print("staff", tag, out[-1], flush=True)
    return out


def flat(outline, t, windows=()):
    def build(o):
        def loop(pts): pts = [q for q, r in zip(pts, pts[1:] + pts[:1]) if math.dist(q, r) > 1e-6]; p = [o.addPoint(a, b, -t / 2) for a, b in pts]; return o.addCurveLoop([o.addLine(a, b) for a, b in zip(p, p[1:] + p[:1])])
        s = o.addPlaneSurface([loop(outline)] + [loop(w) for w in windows]); return o.extrude([(2, s)], 0, 0, t)
    return build


def tooth(sizes):
    """One tooth on its piece of rim, cut from the wheel, the cut ends held. The stone pushes on the toe square to the locking face."""
    from shapely.geometry import Polygon, box
    W = G["escape_wheel"]; whole = Polygon(W["outline"], W["windows"]); toe = np.array(W["toe"]); a = math.radians(11.5); piece = whole.intersection(Polygon([(0, 1.0)] + [(4 * math.sin(q), 4 * math.cos(q)) for q in np.linspace(-a * 1.0, a, 9)]).buffer(0)).intersection(box(-2, W["rim_outer"] - .35, 2, 5)); piece = max(getattr(piece, "geoms", [piece]), key=lambda q: q.area).simplify(.0008); t = W["thickness"]; n = -np.array(W["normal_front"]); out = []
    root = np.array(W["front_root"]); L = float(abs((toe - root) @ np.array([-n[1], n[0]]))); wide = 0
    for s in sizes:
        X, T, skin = tets("tooth", flat(list(piece.exterior.coords)[:-1], t), .09, [(root[0], root[1], 0, .16, s), (*toe, 0, .05, s)]); ang = np.arctan2(X[:, 0], X[:, 1]); held = np.nonzero((abs(ang) > a - 1e-4) | (np.hypot(X[:, 0], X[:, 1]) < W["rim_outer"] - .30))[0]; tip = skin[np.hypot(X[skin, 0] - toe[0], X[skin, 1] - toe[1]) < .02]
        S, U = solve(f"tooth_{s}", X, T, STEEL, [(held, (1, 2, 3))], (tip, np.ones(len(tip)), (*n, 0))); d = np.hypot(X[skin, 0] - toe[0], X[skin, 1] - toe[1]); far = skin[(d > .12) & (np.hypot(X[skin, 0], X[skin, 1]) > W["rim_outer"] - .02)]; p = largest(S); i = far[np.argmax(p[far])]
        out.append(dict(size_mm=s, unknowns=3 * len(X), worst_MPa=float(p[i]), at=[round(float(v), 3) for v in X[i]], tip_moves_um=float((U[tip] @ np.array([*n, 0])).mean() * 1e3))); print("tooth", out[-1], flush=True)
    # hand: a wedge bent about its root; at a distance x from the toe the tooth is b(x) wide: read off the outline square to the front
    dn = -n if (np.array([0, 2.7]) - toe) @ n > 0 else n; front = (root - toe) / np.linalg.norm(root - toe); h = []
    from shapely.geometry import LineString
    side = np.array([-front[1], front[0]]); c = Polygon(W["outline"]).centroid
    for x in np.linspace(.08, L * .98, 12):
        q = toe + front * x; cut = whole.intersection(LineString([q - side * .9, q + side * .9])); cut = min(getattr(cut, "geoms", [cut]), key=lambda k: k.distance(__import__("shapely").geometry.Point(*q))); h.append((6 * x / (t * cut.length ** 2), x, cut.length))
    m = max(h); return dict(runs=out, hand=dict(MPa_per_N=m[0], at_mm_from_toe=m[1], tooth_is_mm_wide=m[2]))


def stem(sizes):
    """The lever leaning on its wall, arbor in its hole, pushed at the outside of the prong (the knocking jewel). Also pushed in the notch with nothing at the wall: the arbor's press fit takes it all, the worst that can be thought of."""
    F = G["fork"]; t = F["thickness"]; o = F["outline"]; b = np.array(G["bankings"]["left"]["contact"]); out = []; ph = -G["bankings"]["left"]["phi"]; bk = np.array([math.cos(ph) * b[0] - math.sin(ph) * b[1], math.sin(ph) * b[0] + math.cos(ph) * b[1]])
    def build(oc): flat(o, t)(oc); oc.synchronize(); v = [q for q in oc.getEntities(3)]; c = oc.addCylinder(0, 0, -1, 0, 0, 2, .19); oc.cut(v, [(3, c)])
    for s in sizes:
        X, T, skin = tets("stem", build, .13, [(bk[0], bk[1], 0, .25, s), (bk[0] + .3, bk[1], 0, .25, s), (0, .75, 0, .4, s * 1.4)]); hole = np.nonzero(np.hypot(X[:, 0], X[:, 1]) < .1905)[0]; wall = skin[(abs(X[skin, 1] - bk[1]) < .05) & (abs(X[skin, 0] - X[skin][abs(X[skin, 1] - bk[1]) < .05][:, 0].min()) < .012)]; prong = skin[(abs(X[skin, 1] - 3.93) < .06) & (X[skin, 0] > .49)]; p = lambda S, q: float(largest(S)[q].max())
        S, U = solve(f"stem_{s}", X, T, BRASS, [(hole, (1, 2, 3)), (wall, (1,))], (prong, np.ones(len(prong)), (-1, 0, 0))); d = np.hypot(X[skin, 0] - bk[0], X[skin, 1] - bk[1]); zone = skin[(d > .10) & (X[skin, 1] > .7) & (X[skin, 1] < 3.5)]; pr = largest(S); i = zone[np.argmax(pr[zone])]
        S2, U2 = solve(f"stem_free_{s}", X, T, BRASS, [(hole, (1, 2, 3))], (prong, np.ones(len(prong)), (-1, 0, 0))); z2 = skin[(X[skin, 1] > .45) & (X[skin, 1] < 3.5)]; j = z2[np.argmax(largest(S2)[z2])]
        out.append(dict(size_mm=s, unknowns=3 * len(X), leaning_on_the_wall_MPa=float(pr[i]), at=[round(float(v), 3) for v in X[i]], prong_moves_um=float(-U[prong, 0].mean() * 1e3), nothing_at_the_wall_MPa=float(largest(S2)[j]), there=[round(float(v), 3) for v in X[j]])); print("stem", out[-1], flush=True)
    def width(y):
        from shapely.geometry import LineString, Polygon
        c = Polygon(o).intersection(LineString([(-3, y), (3, y)])); c = min(getattr(c, "geoms", [c]), key=lambda k: abs(k.centroid.x)); return c.length
    H = lambda y0: max((6 * (3.93 - y) / (t * width(y) ** 2), y, width(y)) for y in np.linspace(y0, 3.5, 60)); a, c = H(bk[1]), H(.75); return dict(runs=out, hand=dict(leaning_MPa_per_N=a[0], at_y=a[1], width=a[2], nothing_at_the_wall_MPa_per_N=c[0], there_y=c[1], width_there=c[2]))


def fall(g, ms, spring=None, play=P["balance"]["jewel_hole_clearance"] / 2, steps=200000):
    """The balance in its bearings while the case is stopped: one mass on the bending of two pivots, which it meets only after crossing the play. Peak force on one pivot, N.
    spring: N at which a sprung setting gives way (it then pushes back with just that)."""
    m = P["balance"]["mass"] * 1e-6; EI = STEEL[0] * 1e6 * math.pi * (D * 1e-3) ** 4 / 64; k = 2 * 3 * EI / (ARM * 1e-3) ** 3; x = v = 0.; T = ms * 1e-3; dt = 1.6 * T / steps; top = 0.; slip = 0.; w = math.sqrt(k / m)
    for i in range(steps):
        t = i * dt; a = g * 9.81 * math.sin(math.pi * t / T) if t < T else 0.; d = x - slip - play * 1e-3 if x > 0 else 0.; f = k * d if d > 0 else 0.
        if spring and f > 2 * spring: f = 2 * spring; slip = x - play * 1e-3 - f / k
        v += dt * (a - f / m - .02 * w * v * (d > 0)); x += dt * v; top = max(top, f)
    return top / 2, k / 2e3, w / 2 / math.pi, slip * 1e3


def main(coarse=False):
    fine = (.022,) if coarse else (.022, .014, .009); a, b, c = {"arm of the hand sum": staff(fine, .20, ARM, "hand"), "as drawn": staff(fine, .16, DRAWN, "drawn")}, tooth((.05,) if coarse else (.05, .03, .02)), stem((.09,) if coarse else (.09, .06, .04)); out = {"staff_per_newton": a, "tooth_per_newton": b, "stem_per_newton": c}
    out["fall"] = {}
    for name, g, ms in (("ISO 1413 hammer, 3100 g, 0.35 ms", 3100, .35), ("Incabloc's figure for a metre, 5000 g, 0.35 ms", 5000, .35)):
        still = P["balance"]["mass"] * 1e-6 * g * 9.81 / 2; bare, k, f, _ = fall(g, ms); tight = fall(g, ms, play=0)[0]; soft, _, _, s = fall(g, ms, .035 * 9.81); out["fall"][name] = dict(as_a_dead_weight_N=still, no_play_N=tight, with_play_N=bare, with_setting_N=soft, setting_moves_mm=s, pivot_stiffness_N_per_mm=k, first_beat_Hz=f)
    print(json.dumps(out["fall"], indent=1)); return out


if __name__ == "__main__":
    o = main("--coarse" in sys.argv)
    if "--coarse" not in sys.argv: (HERE / "out/stress.json").write_text(json.dumps(o, indent=1) + "\n")
