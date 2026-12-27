"""Small finite element kit for the parts that ring: NGSolve, curved quadratic tetrahedra, units mm, N, s, tonne (so MPa and Hz)."""
import gzip, json, math, os, shutil
from pathlib import Path
import numpy as np
from netgen.occ import Glue, OCCGeometry
from ngsolve import (H1, BND, VOL, BilinearForm, CoefficientFunction, Grad, GridFunction, Id, InnerProduct, Integrate, Mesh, SetNumThreads, Sym, TaskManager, Trace, VectorH1, ds, dx, x, y, z)
import ngsolve as ngs
from scipy.sparse.linalg import LinearOperator, eigsh

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; OUT = HERE / "out"; MESH = HERE / "mesh"
SetNumThreads(int(os.environ.get("FE_THREADS", "2")))

# E in MPa, Poisson, density in tonne/mm3. Brass and steel: T. Irvine, Damping properties of materials, rev. D, table 1, after Cremer and Heckl 1988
# (https://www.vibrationdata.com/tutorials_alt/damping.pdf). Ruby ASSUMED from memory (corundum runs 345 to 435 with direction). Nivarox and all densities:
# movement.yaml. Free cutting brass is listed anywhere from 90 to 105: frequency goes as the root, so 2 to 5 percent of every brass mode is the alloy.
MAT = {"nickel_brass": (95e3, .33, 8.47e-9), "brass": (95e3, .33, 8.44e-9), "gilt_brass": (95e3, .33, 8.44e-9), "steel": (210e3, .31, 7.85e-9), "ruby": (400e3, .25, 3.98e-9), "nivarox": (190e3, .30, 8.0e-9)}


def load(names, info):
    S = []
    for n in names:
        s = OCCGeometry(str(HERE / "solids" / f"{n}.brep")).shape; m = info["parts"][n]["material"]
        for q in s.solids: q.mat(m)
        for q in s.faces: q.name = n
        S.append(s)
    return S


def glued(shapes, hold=None, sizes=None):
    """One body, equal nodes where parts meet. hold(face) names the faces that carry a support, sizes {part: element size}."""
    for s, h in zip(shapes, sizes or [None] * len(shapes)):
        if h: s.solids.maxh = h
    g = Glue(shapes) if len(shapes) > 1 else shapes[0]
    if hold:
        for f in g.faces:
            n = hold(f)
            if n: f.name = n[0]; f.maxh = n[1] if len(n) > 1 else 1e9
    return OCCGeometry(g)


def keep(ng, name):
    MESH.mkdir(exist_ok=True); p = MESH / f"{name}.vol"; ng.Save(str(p))
    if p.exists():
        with open(p, "rb") as a, gzip.open(str(p) + ".gz", "wb") as b: shutil.copyfileobj(a, b)
        p.unlink()


def mesh_of(geo, h, name=None, grading=.35, curv=1.5, order=2):
    ng = geo.GenerateMesh(maxh=h, grading=grading, curvaturesafety=curv, segmentsperedge=.6, optsteps3d=2)
    if name: keep(ng, name)
    m = Mesh(ng); m.Curve(order); return m


def mesh_gmsh(part, info, hold, h, hmin=.25, turn=10, name=None):
    """The same with gmsh, straight sided, for plate and bridges, whose slivers stop the first mesher."""
    import subprocess, sys, tempfile; import netgen.meshing as nm; from types import SimpleNamespace as NS
    with tempfile.TemporaryDirectory() as d:
        subprocess.run([sys.executable, str(HERE / "gmsh_mesh.py"), str(HERE / "solids" / f"{part}.brep"), f"{d}/m.npz", str(h), str(hmin), str(turn)], check=True); q = dict(np.load(f"{d}/m.npz"))
    ng = nm.Mesh(dim=3); P = [ng.Add(nm.MeshPoint(nm.Pnt(*p))) for p in q["xyz"].tolist()]; V = lambda v: NS(x=v[0], y=v[1], z=v[2])
    for i, b in enumerate(q["box"], 1):
        n = hold(NS(center=V((b[:3] + b[3:]) / 2), bounding_box=(V(b[:3] + 1e-7), V(b[3:] - 1e-7)), name=part)); fd = nm.FaceDescriptor(bc=i, domin=1, surfnr=i); fd.bcname = n[0] if n else part; ng.Add(fd); ng.SetBCName(i - 1, fd.bcname)
    ng.SetMaterial(1, info["parts"][part]["material"])
    for i, t in zip(q["face"].tolist(), q["tri"].tolist()): ng.Add(nm.Element2D(i + 1, [P[v] for v in t]))
    for t in q["tet"].tolist(): ng.Add(nm.Element3D(1, [P[v] for v in t]))
    if name: keep(ng, name)
    return Mesh(ng)


class Body:
    """Mass and stiffness of a glued body with springs that push only along the normal of the held faces: a pivot in its hole may turn and slide, not move aside."""
    def __init__(s, mesh, springs=None, fixed="", order=2, extra_mass=None):
        s.mesh = mesh; s.V = V = VectorH1(mesh, order=order, dirichlet=fixed) if fixed else VectorH1(mesh, order=order); u, v = V.TnT(); M = mesh.MaterialCF
        E = M({k: a[0] for k, a in MAT.items()}); nu = M({k: a[1] for k, a in MAT.items()}); s.rho = M({k: a[2] for k, a in MAT.items()}); s.mu = E / 2 / (1 + nu); s.la = E * nu / (1 + nu) / (1 - 2 * nu)
        eps = lambda w: Sym(Grad(w)); s.stress = lambda w: 2 * s.mu * eps(w) + s.la * Trace(eps(w)) * Id(3)
        s.springs = {}
        a = BilinearForm(V, symmetric=True); a += InnerProduct(s.stress(u), eps(v)) * dx
        for name, (K, at) in (springs or {}).items():                                               # K total N/mm in any one direction, spread over the whole pivot, so k = 2 K / area; at: axis of the arbor
            r = CoefficientFunction((x - at[0], y - at[1], 0)); n = r / ngs.sqrt(r * r); A = s.area(name); k = 2 * K / A; s.springs[name] = (k, n); a += k * (u * n) * (v * n) * ds(name)
        m = BilinearForm(V, symmetric=True); m += s.rho * u * v * dx
        for name, t in (extra_mass or {}).items(): m += t / s.area(name) * u * v * ds(name)          # tonne carried by that face, for parts left out of the mesh
        with TaskManager(): a.Assemble(); m.Assemble()
        s.a, s.m = a, m; s.ndof = sum(V.FreeDofs())

    def modes(s, n, shift_hz=3000.):
        """Lowest n modes, mass normalised, by Lanczos on the inverse shifted below zero, where the matrix is always positive. Free directions come out as 0 Hz."""
        sg = -(2 * math.pi * shift_hz) ** 2; k = s.a.mat.CreateMatrix(); k.AsVector().data = s.a.mat.AsVector() - sg * s.m.mat.AsVector()
        with TaskManager(): inv = k.Inverse(s.V.FreeDofs(), inverse="sparsecholesky")
        p, q = s.a.mat.CreateColVector(), s.a.mat.CreateColVector(); N = len(p) * p.entrysize if hasattr(p, "entrysize") else len(p.FV().NumPy().ravel())

        def op(A):
            def go(v):
                p.FV().NumPy()[:] = v.reshape(p.FV().NumPy().shape)
                with TaskManager(): q.data = A * p
                return q.FV().NumPy().ravel().copy()
            return LinearOperator((N, N), matvec=go, dtype=float)
        lam, X = eigsh(op(s.a.mat), k=n, M=op(s.m.mat), sigma=sg, OPinv=op(inv), which="LM", tol=1e-9, v0=np.random.default_rng(1).standard_normal(N)); o = np.argsort(lam)
        s.X = X[:, o]; s.f = np.sqrt(np.maximum(lam[o], 0)) / 2 / math.pi; return s.f

    def shape(s, i):
        u = GridFunction(s.V); w = u.vec.FV().NumPy(); w[:] = s.X[:, i].reshape(w.shape); return u

    def at(s, u, p, tol=.02):
        """Displacement at a point given on or near the surface; steps to the nearest point that is inside."""
        for r in (0, .004, .01, tol, 2 * tol, 4 * tol):
            for k in range(1 if r == 0 else 26):
                d = (0, 0, 0) if r == 0 else [(-1, 0, 1)[(k + 1) // 3 ** j % 3] * r for j in range(3)]
                try: return np.array(u(s.mesh(p[0] + d[0], p[1] + d[1], p[2] + d[2])))
                except Exception: pass
        raise RuntimeError(f"no material near {p}")

    def directions(s, u):
        """Share of the kinetic energy along x, y and z."""
        with TaskManager(): return [Integrate(s.rho * u[j] * u[j], s.mesh) for j in range(3)]

    def area(s, name): return Integrate(CoefficientFunction(1), s.mesh, BND, definedon=s.mesh.Boundaries(name))

    def mean(s, u, name):
        """Mean displacement of a face."""
        with TaskManager(): return np.array([Integrate(u[j], s.mesh, BND, definedon=s.mesh.Boundaries(name)) for j in range(3)]) / s.area(name)

    def push(s, u, name):
        """Force this shape puts on the support: N per unit of the mass normalised mode."""
        k, n = s.springs[name]
        with TaskManager(): return np.array([Integrate(k * (u * n) * n[j], s.mesh, BND, definedon=s.mesh.Boundaries(name)) for j in range(2)] + [0.])

    def mass(s): return Integrate(s.rho, s.mesh)
