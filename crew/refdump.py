#!/usr/bin/env python3
"""The solids of cad/ as fine closed meshes for the crew, plus every position cad/parts.py worked out. Writes crew/ref/ref.npz and crew/ref/ref.json.
    python crew/refdump.py"""
import json, sys, numpy as np
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / "cad"), str(R)]
import parts as P
from OCP.BRepMesh import BRepMesh_IncrementalMesh
w = P.Watch(geom=json.loads((R / "build/geometry.json").read_text())); sol = w.all(); out, rows = {}, {}
for i, p in sol.items():
    s = p["solid"]; BRepMesh_IncrementalMesh(s.wrapped, .004, False, .12, True)
    V, T = s.tessellate(.004, .12); out[i + ".v"] = np.array([(v.X, v.Y, v.Z) for v in V]); out[i + ".t"] = np.array(T, np.uint32); b = s.bounding_box()
    rows[i] = dict(name=p["name"], group=p["group"], material=p["material"], finish=p["finish"], process=p["process"], held=p["holds"], located=p["locates"], lo=[round(v, 4) for v in (b.min.X, b.min.Y, b.min.Z)], hi=[round(v, 4) for v in (b.max.X, b.max.Y, b.max.Z)], origin=[round(float(v), 4) for v in p["origin"]], volume=round(s.volume, 5))
def plain(v, d=0):
    if isinstance(v, (int, float, str)): return v
    if isinstance(v, np.generic): return v.item()
    if isinstance(v, np.ndarray): return v.tolist() if v.size < 4000 else None
    if isinstance(v, (list, tuple)): r = [plain(x, d + 1) for x in v[:400]]; return r if all(x is not None for x in r) else None
    if isinstance(v, dict) and d < 3: return {str(k): plain(x, d + 1) for k, x in v.items()}
attrs = {k: plain(v) for k, v in {**vars(w), **w.__dict__.get("made", {})}.items() if k not in ("parts", "units", "geom", "P", "made", "lay")}
np.savez_compressed(R / "crew/ref/ref.npz", **out); (R / "crew/ref/ref.json").write_text(json.dumps(dict(parts=rows, made={k: v for k, v in attrs.items() if v is not None}, steady=plain(P.STEADY), turned=plain(P.TURNED), dial_screws=plain(w.dial_screw_holes())), indent=1))
print(len(sol), "parts", {k: (str(v)[:160]) for k, v in attrs.items() if v is not None})
from watch import gears as G
(R / "crew/ref/gears.json").write_text(json.dumps({n: np.round(np.array(G.polyline(w.gear(n, (0., 0.)), 10)), 6).tolist() for n in w.lay["gears"]}))
