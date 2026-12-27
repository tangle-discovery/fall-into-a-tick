"""Small CAD kit over build123d / OpenCascade: faces from the point tables, turned parts, screws, gears, a quantised GLB writer."""
import json, math, struct
from pathlib import Path
import numpy as np
import build123d as b
from build123d import Axis, Edge, Face, Location, Plane, Solid, Vector, Wire

ROOT = Path(__file__).resolve().parent.parent
MEASURED = json.loads((ROOT / "cad" / "measured" / "outlines.json").read_text())
WARN = []; QUIET = False


def warn(msg):
    WARN.append(msg)
    if not QUIET: print("  !", msg)


# ------------------------------------------------------------------ outlines
def wire(loop, z=0.0):
    if isinstance(loop, dict):
        if "circle" in loop:
            x, y, r = loop["circle"]; return Wire([Edge.make_circle(r, Plane((x, y, z)))])
        loop = loop["pts"]
    E, last = [], loop[0][-2:]
    for q in list(loop[1:]) + ([loop[0][-2:]] if math.dist(loop[0][-2:], loop[-1][-2:]) > 1e-6 else []):
        end = q[-2:]
        if math.dist(last, end) < 1e-6:
            continue
        if len(q) == 4:
            m = q[:2]; cr = (m[0] - last[0]) * (end[1] - last[1]) - (m[1] - last[1]) * (end[0] - last[0])
            if abs(cr) > 1e-9 * max(1.0, math.dist(last, end)):
                E.append(Edge.make_three_point_arc((last[0], last[1], z), (m[0], m[1], z), (end[0], end[1], z))); last = end; continue
        E.append(Edge.make_line((last[0], last[1], z), (end[0], end[1], z))); last = end
    return Wire(E)


def face(outer, inner=(), z=0.0):
    return Face(wire(outer, z), [wire(l, z) for l in inner])


def plate(outer, z0, z1, inner=()):
    return Solid.extrude(face(outer, inner, z0), Vector(0, 0, z1 - z0))


def disc(r, z0, z1, at=(0, 0)):
    return Solid.make_cylinder(r, z1 - z0, Plane((at[0], at[1], z0)))


def ring(r0, r1, z0, z1, at=(0, 0)):
    return disc(r1, z0, z1, at) - disc(r0, z0 - 1, z1 + 1, at)


def cone(r0, r1, z0, z1, at=(0, 0)):
    return Solid.make_cone(r0, r1, z1 - z0, Plane((at[0], at[1], z0)))


def slab(x0, x1, y0, y1, z0, z1):
    return Solid.make_box(x1 - x0, y1 - y0, z1 - z0, Plane((x0, y0, z0)))


def hull(c1, c2, r1, r2=None):
    """Loop around two circles: the shape a milling cutter leaves between two points."""
    r2 = r1 if r2 is None else r2; d = math.dist(c1, c2); a = math.atan2(c2[1] - c1[1], c2[0] - c1[0]); t = math.acos((r1 - r2) / d)
    P = lambda c, r, u: [c[0] + r * math.cos(u), c[1] + r * math.sin(u)]
    return [P(c1, r1, a + t), P(c1, r1, a + math.pi) + P(c1, r1, a - t), P(c2, r2, a - t), P(c2, r2, a) + P(c2, r2, a + t), P(c1, r1, a + t)]


def revolve(rz, at=(0, 0), axis="z"):
    """Turned part from a profile [(r, z), ...] that starts and ends on the axis."""
    P = [(rz[0][0], rz[0][1])]
    for q in rz[1:]:
        if math.dist(q, P[-1]) > 1e-7: P.append(q)
    if P[0][0] > 0: P.insert(0, (0, P[0][1]))
    if P[-1][0] > 0: P.append((0, P[-1][1]))
    w = Wire([Edge.make_line((p[0], 0, p[1]), (q[0], 0, q[1])) for p, q in zip(P, P[1:] + P[:1]) if math.dist(p, q) > 1e-7])
    s = Solid.revolve(Face(w), 360, Axis.Z)
    if axis == "x":
        s = s.moved(Location((0, 0, 0), (0, 90, 0)))
    return s.moved(Location((at[0], at[1], at[2] if len(at) > 2 else 0)))


def turned(steps, z0, bevel=0.03, skip=()):
    """Profile of an arbor from the drawn steps [za, zb, da, db], standing at height z0, each shoulder with a small bevel."""
    P = []
    for i, (a, c, da, db) in enumerate(steps):
        if i in skip: continue
        a, c = z0 + a, z0 + c; ra, rb = da / 2, db / 2; k = min(bevel, (c - a) / 3)
        lo = P[-1][0] if P else 0
        if P: P.append((P[-1][0], a))
        P += [(max(ra - k, 0.005) if ra > lo else ra, a), (ra, a + k)] if ra > lo else [(ra, a)]
        nxt = steps[i + 1][2] / 2 if i + 1 < len(steps) else 0
        P += [(rb, c - k), (max(rb - k, 0.005), c)] if rb > nxt else [(rb, c)]
    return P


def bevel(s, w, pick=None, name=""):
    """Chamfer. If the kernel refuses the whole set, try edge by edge and say how many were left sharp."""
    es = pick(s) if pick else s.edges()
    es = [e for e in es if e.length > w * 0.5]
    if not es: return s
    try:
        r = s.chamfer(w, None, es)
        if r.is_valid and r.volume > 0: return r
    except Exception:
        pass
    warn(f"{name}: bevel {w} refused on {len(es)} edges, left sharp")
    return s


def rim_edges(z, tol=1e-4):
    return lambda s: [e for e in s.edges() if abs(e.bounding_box().min.Z - z) < tol and abs(e.bounding_box().max.Z - z) < tol]


def one(s):
    """The one solid of a boolean result. Crumbs are swept away; a cut that parts the piece is an error (it once cost the stem its inner half)."""
    if hasattr(s, "solids"):
        S = sorted(s.solids(), key=lambda q: -q.volume)
        if len(S) > 1 and S[1].volume > 1e-4: raise RuntimeError(f"a cut has parted this piece: {len(S)} solids of {', '.join(f'{q.volume:.4f}' for q in S[:4])} mm3")
        if len(S) > 1: return S[0]
        if len(S) == 1: return S[0]
    return s


def _bool(kind, a, tools):
    """One boolean with all tools at once: far quicker than one after another, and the kernel sees every coincidence together."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
    from OCP.collections import List_TopoDS_Shape as TopTools_ListOfShape
    A, B = TopTools_ListOfShape(), TopTools_ListOfShape()
    A.Append(a.wrapped)
    for t in tools: B.Append(t.wrapped)
    op = {"cut": BRepAlgoAPI_Cut, "fuse": BRepAlgoAPI_Fuse, "common": BRepAlgoAPI_Common}[kind]()
    op.SetArguments(A); op.SetTools(B); op.SetRunParallel(False); op.SetNonDestructive(True); op.Build()
    if not op.IsDone(): raise RuntimeError(f"boolean {kind} failed")
    if kind == "fuse": op.SimplifyResult(True, True, 1e-3)
    r = b.Compound(op.Shape()); S = r.solids()
    return S[0] if len(S) == 1 else r


def flat(ts):
    out = []
    for t in ts: out += flat(t) if isinstance(t, (list, tuple)) else [t]
    return out


def cut(s, *tools):
    return _bool("cut", s, flat(tools))


b.Shape.__sub__ = lambda a, t: _bool("cut", a, flat([t]))
b.Shape.__add__ = lambda a, t: _bool("fuse", a, flat([t]))
b.Shape.__and__ = lambda a, t: _bool("common", a, flat([t]))


def screw(head_r, head_h, shank_r, length, top, at, slot=0.2, slot_deep=None, thread_r=None, tip=True, up=True, turn=0.0, chamfer=0.06):
    """Slotted screw: top of the head at height `top`, shank downward. Bevelled head, bevelled slot, plain cylinder for the thread."""
    c = min(chamfer, head_h / 3); z1 = top - head_h; z0 = z1 - length
    P = [(0, z0), (shank_r * 0.55, z0), (shank_r, z0 + shank_r * 0.45), (shank_r, z1)] if tip else [(0, z0), (shank_r, z0), (shank_r, z1)]
    P += [(head_r - c * 0.5, z1), (head_r, z1 + c * 0.5), (head_r, top - c), (head_r - c, top), (0, top)]
    s = revolve(P); d = slot_deep or head_h * 0.45; L = head_r * 3
    v = c * 0.6                                                 # the slot is broken at its edges, as a good screw is
    prof = Wire.make_polygon([(-L, -slot / 2, top - d), (-L, slot / 2, top - d), (-L, slot / 2, top - v), (-L, slot / 2 + v, top + 1e-3), (-L, -slot / 2 - v, top + 1e-3), (-L, -slot / 2, top - v)], close=True)
    s = one(s - Solid.extrude(Face(prof), Vector(2 * L, 0, 0)).moved(Location((0, 0, 0), (0, 0, turn))))
    if not up: s = s.mirror(Plane.XY)
    return s.moved(Location((at[0], at[1], 0)))


def fit_arcs(pts, tol=0.0006, corner=22.0):
    """Turn a dense polygon into straight and arc steps within tol, keeping corners. An edge that is long beside its neighbours was meant
    straight and stays so; an arc may only replace edges that are short and alike, the chords of a round."""
    P = np.asarray(pts, float)
    if np.hypot(*(P[0] - P[-1])) < 1e-9: P = P[:-1]
    n = len(P); v = np.roll(P, -1, 0) - P; a = np.arctan2(v[:, 1], v[:, 0]); d = np.abs((a - np.roll(a, 1) + np.pi) % (2 * np.pi) - np.pi)
    s = int(d.argmax()); P = np.roll(P, -s, 0); d = np.roll(d, -s); Q = np.vstack([P, P[:1]]); is_c = np.r_[d > math.radians(corner), True]
    out = [list(Q[0])]; i = 0
    while i < n:
        best = (i + 1, None); j = i + 2
        while j <= n and not is_c[j - 1]:
            A, M, B = Q[i], Q[(i + j) // 2], Q[j]; run = Q[i:j + 1]; ch = B - A; L = np.hypot(*ch)
            if L < 1e-9: break
            off = np.abs((run - A) @ np.array([-ch[1], ch[0]])) / L
            if off.max() < tol: best = (j, None)
            else:
                D = 2 * (A[0] * (M[1] - B[1]) + M[0] * (B[1] - A[1]) + B[0] * (A[1] - M[1]))
                if abs(D) < 1e-15: break
                ux = ((A @ A) * (M[1] - B[1]) + (M @ M) * (B[1] - A[1]) + (B @ B) * (A[1] - M[1])) / D; uy = ((A @ A) * (B[0] - M[0]) + (M @ M) * (A[0] - B[0]) + (B @ B) * (M[0] - A[0])) / D
                r = math.hypot(A[0] - ux, A[1] - uy)
                e = np.hypot(*np.diff(run, axis=0).T); bow = e * e / (8 * r)
                if np.abs(np.hypot(run[:, 0] - ux, run[:, 1] - uy) - r).max() < tol and ((bow < tol) | (e <= 3 * e.min()) & (bow < .004)).all(): best = (j, list(M))
                else: break
            j += 1
        j, M = best; out.append((M if M else []) + list(Q[j])); i = j
    return out


def brep_dump(s):
    import io
    from OCP.BinTools import BinTools
    f = io.BytesIO(); BinTools.Write_s(s.wrapped, f); return f.getvalue()


def brep_load(raw):
    import io
    from OCP.BinTools import BinTools
    from OCP.TopoDS import TopoDS_Shape
    sh = TopoDS_Shape(); BinTools.Read_s(sh, io.BytesIO(raw)); return b.Shape.cast(sh)


# ------------------------------------------------------------------ mesh and GLB
def mesh(solid, lin=0.004, ang=0.35):
    """Triangles with the surface's own normals, so a bevel reads as a bevel and a cylinder as round."""
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.BRepTools import BRepTools
    from OCP.BRepLib import BRepLib_ToolTriangulatedShape
    from OCP.TopLoc import TopLoc_Location
    from OCP.BRep import BRep_Tool
    from OCP.TopAbs import TopAbs_REVERSED
    sh = solid.wrapped; BRepTools.Clean_s(sh); BRepMesh_IncrementalMesh(sh, lin, False, ang, True)
    V, N, T, n0 = [], [], [], 0
    for f in solid.faces():
        loc = TopLoc_Location(); tri = BRep_Tool.Triangulation_s(f.wrapped, loc)
        if tri is None: continue
        BRepLib_ToolTriangulatedShape.ComputeNormals_s(f.wrapped, tri)
        trsf = loc.Transformation(); ident = loc.IsIdentity(); rev = f.wrapped.Orientation() == TopAbs_REVERSED; k = tri.NbNodes()
        for i in range(1, k + 1):
            p, q = tri.Node(i), tri.Normal(i)
            if not ident: p, q = p.Transformed(trsf), q.Transformed(trsf)
            V.append((p.X(), p.Y(), p.Z())); N.append((-q.X(), -q.Y(), -q.Z()) if rev else (q.X(), q.Y(), q.Z()))
        for i in range(1, tri.NbTriangles() + 1):
            a, c, d = tri.Triangle(i).Get()
            T.append((n0 + a - 1, n0 + d - 1, n0 + c - 1) if rev else (n0 + a - 1, n0 + c - 1, n0 + d - 1))
        n0 += k
    return np.array(V, np.float64), np.array(N, np.float64), np.array(T, np.uint32)


def write_glb(path, parts, materials, extras):
    """parts: list of dict(id, V, N, T, origin, material, extras). Positions int16 and normals int8 (KHR_mesh_quantization), one named node a part.
    Node translation is the part's own axis; node scale undoes the quantisation, so a page turns the node and nothing else."""
    bufs, views, acc, meshes, nodes, off = [], [], [], [], [], 0
    def add(raw, target, stride=None):
        nonlocal off
        pad = (-len(raw)) % 4; bufs.append(raw + b"\0" * pad); v = {"buffer": 0, "byteOffset": off, "byteLength": len(raw), "target": target}
        if stride: v["byteStride"] = stride
        views.append(v); off += len(raw) + pad; return len(views) - 1
    mats = list(materials)
    for p in parts:
        V = p["V"] - np.array(p["origin"]); s = float(np.abs(V).max()) or 1.0
        q = np.round(V / s * 32767).astype(np.int16); n = np.round(p["N"] * 127).astype(np.int8)
        rec = np.zeros(len(q), np.dtype([("p", "<i2", 3), ("a", "<i2"), ("n", "i1", 3), ("b", "i1")])); rec["p"] = q; rec["n"] = n
        uni, inv = np.unique(rec, return_inverse=True); t = inv.reshape(-1)[p["T"]]
        t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
        # order vertices by first use: better for the cache and for gzip
        order, first = np.unique(t.reshape(-1), return_index=True); rank = np.argsort(np.argsort(first)); remap = np.zeros(len(uni), np.uint32); remap[order] = rank
        uni = uni[order[np.argsort(first)]]; t = remap[t]; small = len(uni) < 65535
        v = add(uni.tobytes(), 34962, 12); i = add(t.astype("<u2" if small else "<u4").tobytes(), 34963)
        mn = uni["p"].min(0) / 32767; mx = uni["p"].max(0) / 32767
        acc.append({"bufferView": v, "byteOffset": 0, "componentType": 5122, "normalized": True, "count": len(uni), "type": "VEC3", "min": [max(-1.0, float(x)) for x in mn], "max": [float(x) for x in mx]})
        acc.append({"bufferView": v, "byteOffset": 8, "componentType": 5120, "normalized": True, "count": len(uni), "type": "VEC3"})
        acc.append({"bufferView": i, "componentType": 5123 if small else 5125, "count": int(t.size), "type": "SCALAR"})
        k = len(acc); meshes.append({"name": p["id"], "primitives": [{"attributes": {"POSITION": k - 3, "NORMAL": k - 2}, "indices": k - 1, "material": mats.index(p["material"])}]})
        nodes.append({"name": p["id"], "mesh": len(meshes) - 1, "translation": [round(float(c), 6) for c in p["origin"]], "scale": [s, s, s], "extras": p["extras"]}); p["tris"] = len(t); p["verts"] = len(uni)
    doc = {"asset": {"version": "2.0", "generator": "cad/build.py"}, "extensionsUsed": ["KHR_mesh_quantization"], "extensionsRequired": ["KHR_mesh_quantization"], "scene": 0,
           "scenes": [{"name": "movement", "nodes": list(range(len(nodes))), "extras": extras}], "nodes": nodes, "meshes": meshes, "accessors": acc, "bufferViews": views, "buffers": [{"byteLength": off}],
           "materials": [{"name": m, "pbrMetallicRoughness": {"baseColorFactor": [*materials[m][0], 1.0], "metallicFactor": materials[m][1], "roughnessFactor": materials[m][2]}} for m in mats]}
    js = json.dumps(doc, separators=(",", ":")).encode(); js += b" " * ((-len(js)) % 4); bn = b"".join(bufs)
    Path(path).write_bytes(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(js) + 8 + len(bn)) + struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(bn), b"BIN\0") + bn)
    return Path(path).stat().st_size
