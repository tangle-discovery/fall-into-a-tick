#!/usr/bin/env python
"""Cuts the machine open along one upright plane, for the cutaway picture: build/crew/*.glb -> build/tmp/cut/*.glb. The opened faces get the bare metal of the part.
    python render/cut.py [nx ny d]        keeps what lies at nx x + ny y < d. Without numbers the plane runs through the axes of the barrel and the balance.
Parts that turn on thin arbors stay whole, as in a workshop drawing: see WHOLE."""
import glob, json, struct, sys
from pathlib import Path
import manifold3d as m3, numpy as np
from manifold3d import Manifold, Mesh64
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path.insert(0, str(HERE)); from pieces import write; sys.path.insert(0, str(ROOT))
PLACE = {}
WHOLE = ("balance.", "hairspring.", "escapement.", "shock.", "train.", "barrel.barrel_arbor")
def stays(name): return any(w in name for w in WHOLE) or (name.startswith("bench.") and "holder" not in name.split(".")[1])      # the mat and the tools behind stay whole, the holder is cut with the watch


def load(path):
    b = Path(path).read_bytes(); n = struct.unpack("<I", b[12:16])[0]; g = json.loads(b[20:20 + n]); o = 28 + n; A, B = g["accessors"], g["bufferViews"]; w3 = lambda q: np.c_[q[:, 0], -q[:, 2], q[:, 1]].astype(float)
    def arr(i): a = A[i]; return np.frombuffer(b, "<f4" if a["componentType"] == 5126 else "<u4", a["count"] * (3 if a["type"] == "VEC3" else 1), o + B[a["bufferView"]]["byteOffset"]).reshape(-1, 3)
    for d in g["nodes"]:
        t, q = d.get("translation", (0, 0, 0)), d.get("rotation", (0, 0, 0, 1)); a = 2 * np.arctan2(q[1], q[3]); c, s = np.cos(a), np.sin(a); R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]); at = np.array([t[0], -t[2], t[1]]); PLACE[d["name"]] = (R, at)
        yield d["name"], [(g["materials"][p["material"]]["name"], w3(arr(p["attributes"]["POSITION"])) @ R.T + at, w3(arr(p["attributes"]["NORMAL"])) @ R.T, arr(p["indices"]).astype(np.int64)) for p in g["meshes"][d["mesh"]]["primitives"]], d.get("extras", {})


def middle(P):
    P = P[:: max(1, len(P) // 4000), :2]; c = (P.min(0) + P.max(0)) / 2
    for i in range(1, 300): d = P - c; k = np.argmax((d * d).sum(1)); c = c + d[k] / (i + 1)
    return c


def opened(sets, n, d, cap):
    """The same sets with everything beyond the plane gone and the hole closed with `cap`."""
    names = sorted({s[0] for s in sets}); V, T, M, k = [], [], [], 0
    for m, v, _, t in sets: V.append(v); T.append(t + k); M.append(np.full(len(t), names.index(m))); k += len(v)
    V, T0, M0 = np.concatenate(V), np.concatenate(T), np.concatenate(M); base = Manifold.reserve_ids(len(names)); s = None
    for tol in (0, 2e-5, 1e-4, 4e-4):      # the files hold single precision, and two materials may keep the same point a hair apart
        if tol: g = connected_components(coo_matrix((np.ones(len(Q)), (Q[:, 0], Q[:, 1])), shape=(len(V), len(V))), directed=False)[1] if len(Q := cKDTree(V).query_pairs(tol, output_type="ndarray")) else np.arange(len(V))
        else: g = np.unique(np.round(V, 5), axis=0, return_inverse=True)[1].reshape(-1)
        _, first, inv = np.unique(g, return_index=True, return_inverse=True); W = V[first]; T = inv.reshape(-1)[T0]; ok = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2]); T, M = T[ok], M0[ok]; o = np.argsort(M, kind="stable"); T, M = T[o], M[o]
        try: s = Manifold(Mesh64(vert_properties=np.ascontiguousarray(W), tri_verts=np.ascontiguousarray(T.astype(np.uint64)), run_index=np.array([0] + [3 * int((M <= i).sum()) for i in range(len(names))], np.uint64), run_original_id=np.array([base + i for i in range(len(names))], np.uint32)))
        except Exception: s = None; continue
        if s.status() == m3.Error.NoError: break
        s = None
    if s is None: return None
    s = s.trim_by_plane((-n[0], -n[1], 0.0), -d)
    if s.is_empty(): return []
    q = s.to_mesh64(); P = np.asarray(q.vert_properties)[:, :3]; F = np.asarray(q.tri_verts).astype(np.int64); ri = np.asarray(q.run_index).astype(int); ids = np.asarray(q.run_original_id); lab = np.zeros(len(F), int)
    for i, j in enumerate(ids): lab[ri[i] // 3:ri[i + 1] // 3] = j - base if base <= j < base + len(names) else -1
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); L = np.linalg.norm(fn, axis=1); F, lab, fn = F[L > 1e-12], lab[L > 1e-12], fn[L > 1e-12] / L[L > 1e-12][:, None]
    flat = (fn @ np.array([*n, 0.0]) > .9999) & (np.abs(P[F].mean(1)[:, :2] @ n - d) < 1e-4); lab[flat] = len(names); out = []
    near = {}      # smooth normals: faces of one material that share a point and lean less than 32 degrees apart, as crew/kit.py does it
    for m in np.unique(lab):
        w = np.nonzero(lab == m)[0]; c = F[w].reshape(-1); f = np.repeat(np.arange(len(w)), 3); g = fn[w]; ar = L[L > 1e-12][w]; o = np.argsort(c, kind="stable"); cs = c[o]; st = np.r_[0, np.nonzero(np.diff(cs))[0] + 1, len(cs)]; N = np.zeros((len(c), 3))
        for a, b in zip(st[:-1], st[1:]):
            r = o[a:b]; h = g[f[r]]; N[r] = ((h @ h.T > .848)[..., None] * (h * ar[f[r]][:, None])[None]).sum(1)
        N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]; name = cap if m == len(names) else names[m] if m >= 0 else cap; out.append((name, P[c], N, np.arange(len(c)).reshape(-1, 3)))
    return out


KIT = {}
def exact(sub, part, R, at, n, d, cap):
    """The same from the crew's exact solids (build/crew/<sub>.npz, written by crew/kit.py), when they are there: the tool that cuts leaves its material on the face it makes."""
    f = ROOT / f"build/crew/{sub}.npz"; g = f.with_suffix(".glb")
    if not f.exists() or f.stat().st_mtime < g.stat().st_mtime - 120: return None
    from crew import kit
    if sub not in KIT: KIT[sub] = kit.whole(sub)
    if part not in KIT[sub]: return None
    s = KIT[sub][part][0].transform(np.c_[R, at]); a = np.degrees(np.arctan2(n[1], n[0])); box = Manifold.cube((400.0, 400.0, 400.0)).translate((d, -200.0, -200.0)).rotate((0.0, 0.0, float(a))).as_original(); kit.IDS[box.original_id()] = cap
    s = s - box
    if s.is_empty(): return []
    v, t, M = kit.faces(s); N = kit.smooth_normals(v, t, M); return [(str(m), v[t[M == m]].reshape(-1, 3), N[M == m].reshape(-1, 3), np.arange(3 * int((M == m).sum())).reshape(-1, 3)) for m in np.unique(M.astype(str))]


def main():
    v = [float(x) for x in sys.argv[1:4]]; arb = json.loads((ROOT / "crew/layout.json").read_text())["arbors"]
    if len(v) == 3: n, d = np.array(v[:2]) / np.hypot(*v[:2]), v[2]
    else: a, b = np.array(arb["barrel"][:2]), np.array(arb["balance"][:2]); t = (a - b) / np.linalg.norm(a - b); n = np.array([t[1], -t[0]]); d = float(a @ n)
    out = ROOT / "build/tmp/cut"; out.mkdir(parents=True, exist_ok=True); [f.unlink() for f in out.glob("*.glb")]; count = [0, 0, 0]; how = 0
    for f in sorted(glob.glob(str(ROOT / "build/crew/*.glb"))):
        meta = json.loads(Path(f).with_suffix(".json").read_text()).get("parts", {}) if Path(f).with_suffix(".json").exists() else {}; O = []
        for name, sets, X in load(f):
            V = np.concatenate([s[1] for s in sets]); e = V[:, :2] @ n; X = {**X, "axis": [float(x) for x in middle(V)]}
            if e.max() > d and not stays(name):
                if e.min() > d: count[1] += 1; continue
                word = (meta.get(name.split(".")[1], {}).get("material") or "").lower(); ms = [s[0] for s in sets]; cap = ms[0] if any(m.startswith(("ruby", "shellac", "oil", "leather", "rubber", "grease", "dial")) for m in ms) else "steel_blackened" if name.startswith("bench.") else "cut_nickel" if "nickel silver" in word else "cut_brass" if any(w in word for w in ("brass", "copper", "bronze")) else "cut_steel" if "steel" in word else "cut_brass" if any(m.startswith(("nickel", "brass")) for m in ms) else "cut_steel"
                r = exact(Path(f).stem, name.split(".")[1], *PLACE[name], n, d, cap); how += r is not None; r = opened(sets, n, d, cap) if r is None else r
                if r is None: print("not closed, left whole:", name)
                elif r: sets = r; count[0] += 1
            elif e.max() > d: count[2] += 1
            O.append((name, sets, X))
        if O: write(out / Path(f).name, O)
    print(f"plane {n[0]:.4f} x + {n[1]:.4f} y < {d:.3f}: {count[0]} parts cut, {count[1]} taken away, {count[2]} left whole across the plane; {how} from the exact solids")


if __name__ == "__main__": main()
