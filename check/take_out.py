#!/usr/bin/env python3
"""Take one piece of the dense watch out of cad/whole-watch.glb.   python check/take_out.py                          lists the pieces
                                                                python check/take_out.py escape_wheel out.stl    writes one as STL, in mm
                                                                python check/take_out.py escape_wheel out.stl 20 the same, twenty times larger
Needs nothing but Python 3. The piece stands where it stands in the watch: z = 0 on the bridge side of the plate, z up out of the back, crown at +x.
These are meshes, good for looking and for a model print. For exact surfaces take cad/step/parts/NAME.step, a simpler set of 100 parts."""
import json, math, struct, sys
from pathlib import Path
B = (Path(__file__).resolve().parent.parent / "cad/whole-watch.glb").read_bytes(); n = struct.unpack_from("<I", B, 12)[0]; G = json.loads(B[20:20 + n]); D = 28 + n
def read(i):
    a = G["accessors"][i]; o = D + G["bufferViews"][a["bufferView"]]["byteOffset"]; k = a["count"] * (3 if a["type"] == "VEC3" else 1)
    return struct.unpack_from(f"<{k}{'f' if a['componentType'] == 5126 else 'I'}", B, o)
P = {x["name"]: x for x in G["nodes"] if "mesh" in x}
if len(sys.argv) < 3:
    for g in G["scenes"][0]["nodes"]: print(G["nodes"][g]["name"] + ":", ", ".join(G["nodes"][c]["name"] for c in G["nodes"][g]["children"]))
    print(len(P), "pieces"); sys.exit()
if sys.argv[1] not in P: sys.exit(f"no piece called {sys.argv[1]}; run without arguments for the list")
x = P[sys.argv[1]]; q = G["meshes"][x["mesh"]]["primitives"][0]; V = read(q["attributes"]["POSITION"]); I = read(q["indices"]); t = x.get("translation", [0, 0, 0]); r = x.get("rotation", [0, 0, 0, 1])
a = 2 * math.atan2(r[2], r[3]); c, s = math.cos(a), math.sin(a); f = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
W = [(f * (c * V[k] - s * V[k + 1] + t[0]), f * (s * V[k] + c * V[k + 1] + t[1]), f * (V[k + 2] + t[2])) for k in range(0, len(V), 3)]
out = [sys.argv[1].encode().ljust(80), struct.pack("<I", len(I) // 3)]
for k in range(0, len(I), 3):
    u, v, w = W[I[k]], W[I[k + 1]], W[I[k + 2]]; e = [v[j] - u[j] for j in range(3)]; g = [w[j] - u[j] for j in range(3)]
    m = [e[1] * g[2] - e[2] * g[1], e[2] * g[0] - e[0] * g[2], e[0] * g[1] - e[1] * g[0]]; h = math.sqrt(sum(z * z for z in m)) or 1.0
    out.append(struct.pack("<12fH", *[z / h for z in m], *u, *v, *w, 0))
Path(sys.argv[2]).write_bytes(b"".join(out)); S = [max(p[j] for p in W) - min(p[j] for p in W) for j in range(3)]
print(sys.argv[2], len(I) // 3, "triangles,", " x ".join(f"{z:.3f}" for z in S), "mm")
