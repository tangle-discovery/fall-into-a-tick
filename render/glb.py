"""Reads build/movement.glb with numpy alone: {id: (vertices in the movement frame mm, triangles, origin, extras)}.

    python render/glb.py            lists every part with its extents
"""
import json, struct, sys
from pathlib import Path
import numpy as np
GLB = Path(__file__).resolve().parents[1] / "build" / "movement.glb"


def load(f=GLB):
    b = Path(f).read_bytes(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); data = b[20 + n + 8:]
    T = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; C = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
    def acc(i):
        a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; d = np.dtype(T[a["componentType"]]); c = C[a["type"]]
        o = v.get("byteOffset", 0) + a.get("byteOffset", 0); st = v.get("byteStride") or d.itemsize * c
        r = np.ndarray((a["count"], c), d, data, o, (st, d.itemsize)).copy()
        return r / {"b": 127, "h": 32767}.get(d.kind if d.itemsize > 2 else {1: "b", 2: "h"}[d.itemsize], 1) if a.get("normalized") else r
    out = {}
    for nd in j["nodes"]:
        if "mesh" not in nd: continue
        p = j["meshes"][nd["mesh"]]["primitives"][0]; V = acc(p["attributes"]["POSITION"]).astype(float) * np.array(nd.get("scale", [1, 1, 1])); t = np.array(nd.get("translation", [0, 0, 0]), float)
        out[nd["name"]] = (V + t, acc(p["indices"]).reshape(-1, 3).astype(int), t, nd.get("extras", {}))
    return out


def normals(f=GLB):
    """The file's own normal at every vertex, {id: (n, 3)}. Flat faces are exactly flat there; anything that averages them again bends the light on the bridges."""
    b = Path(f).read_bytes(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); data = b[20 + n + 8:]; out = {}
    for nd in j["nodes"]:
        if "mesh" not in nd: continue
        a = j["accessors"][j["meshes"][nd["mesh"]]["primitives"][0]["attributes"]["NORMAL"]]; v = j["bufferViews"][a["bufferView"]]; d = np.dtype({5120: np.int8, 5122: np.int16, 5126: np.float32}[a["componentType"]])
        N = np.ndarray((a["count"], 3), d, data, v.get("byteOffset", 0) + a.get("byteOffset", 0), (v.get("byteStride") or d.itemsize * 3, d.itemsize)).astype(float); out[nd["name"]] = N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
    return out


if __name__ == "__main__":
    P = load(*sys.argv[1:2])
    for k, (V, I, t, e) in P.items():
        print(f"{k:28s} {len(I):6d}  z {V[:,2].min():6.3f} {V[:,2].max():6.3f}  x {V[:,0].min():6.2f} {V[:,0].max():6.2f}  y {V[:,1].min():6.2f} {V[:,1].max():6.2f}  {e.get('group','')}")
    print(len(P), "parts")
