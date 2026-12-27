"""Two factory papers against our own solids: python validation/factory_sheets.py [--quiet]
Reads validation/outside/factory_sheets.csv, measures the same sizes on build/movement.glb (or reads movement.yaml where the row says so) and writes
validation/FACTORY.md. Nothing is set to these numbers here; a row that differs is a thing to look at, not an error, so this never fails a build."""
import csv, json, struct, sys, pathlib
import numpy as np, yaml
R = pathlib.Path(__file__).resolve().parent.parent
b = (R / "build/movement.glb").read_bytes(); n0 = struct.unpack("<I", b[12:16])[0]; G = json.loads(b[20:20 + n0]); BIN = b[28 + n0:]
KIND = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
Y = yaml.safe_load((R / "movement.yaml").read_text()); AXIS = {r["id"]: (float(r["axis_x_mm"]), float(r["axis_y_mm"])) for r in csv.DictReader(open(R / "parts.csv"))}

def accessor(i):
    a = G["accessors"][i]; v = G["bufferViews"][a["bufferView"]]; w = {"SCALAR": 1, "VEC3": 3}[a["type"]]; t = np.dtype(KIND[a["componentType"]])
    o = v.get("byteOffset", 0) + a.get("byteOffset", 0); s = v.get("byteStride") or w * t.itemsize
    x = np.lib.stride_tricks.as_strided(np.frombuffer(BIN, t, offset=o, count=(s * (a["count"] - 1)) // t.itemsize + w), (a["count"], w), (s, t.itemsize)).astype(float)
    return np.maximum(x / np.iinfo(t).max, -1) if a.get("normalized") else x

def triangles(node):
    out = []
    for p in G["meshes"][node["mesh"]]["primitives"]:
        v = accessor(p["attributes"]["POSITION"]) * np.array(node.get("scale", [1, 1, 1])) + np.array(node.get("translation", [0, 0, 0])); out.append(v[accessor(p["indices"]).astype(int).ravel()].reshape(-1, 3, 3))
    return np.concatenate(out)

NODE = {n["name"]: n for n in G["nodes"] if "mesh" in n}; kept = {}
def T(p): return kept.setdefault(p, triangles(NODE[p])) if p not in kept else kept[p]
def V(p): return T(p).reshape(-1, 3)
def radius(p): return np.hypot(V(p)[:, 0] - AXIS[p][0], V(p)[:, 1] - AXIS[p][1])
def top(p): return V(p)[:, 2].max()
def bot(p): return V(p)[:, 2].min()
def h(p): return top(p) - bot(p)
def dx(p): return np.ptp(V(p)[:, 0])
def dy(p): return np.ptp(V(p)[:, 1])
def od(p): return 2 * radius(p).max()
def bore(p): return 2 * radius(p).min()
def far(p): return radius(p).max()
def beyond(p, r): z = V(p)[radius(p) > r][:, 2]; return z.min(), z.max()                 # heights of what lies further out than r
def dist(p, q): return float(np.hypot(AXIS[p][0] - AXIS[q][0], AXIS[p][1] - AXIS[q][1]))
def od_at(p, z):                                                                       # widest across, cut at height z
    t = T(p); out = []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        a, c = t[:, i], t[:, j]; m = (a[:, 2] - z) * (c[:, 2] - z) < 0; a, c = a[m], c[m]; s = ((z - a[:, 2]) / (c[:, 2] - a[:, 2]))[:, None]; q = a + s * (c - a); out.append(np.hypot(q[:, 0] - AXIS[p][0], q[:, 1] - AXIS[p][1]))
    return 2 * np.concatenate(out).max()
def zs(p, x, y):                                                                       # where an upright line at x, y goes in and out
    t = T(p); a = t[:, 0]; u = t[:, 1] - a; w = t[:, 2] - a; D = u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]; ok = abs(D) > 1e-12; a, u, w, D = a[ok], u[ok], w[ok], D[ok]
    X, Y_ = x + 1.23e-4 - a[:, 0], y + 2.34e-4 - a[:, 1]; s = (X * w[:, 1] - Y_ * w[:, 0]) / D; r = (Y_ * u[:, 0] - X * u[:, 1]) / D; m = (s >= 0) & (r >= 0) & (s + r <= 1)
    return sorted((a[:, 2] + s * u[:, 2] + r * w[:, 2])[m])
def thin(p, r):                                                                        # least thickness met going round at radius r: an arm and not the rim
    out = [];
    for k in range(360):
        q = zs(p, AXIS[p][0] + r * np.cos(np.radians(k)), AXIS[p][1] + r * np.sin(np.radians(k)))
        if len(q) >= 2: out.append(q[1] - q[0])
    return float(np.median(out))
def gap(lower, upper, r): q = zs(lower, AXIS[lower][0] + r, AXIS[lower][1]); return zs(upper, AXIS[upper][0] + r, AXIS[upper][1])[0] - q[1]
def mass(g): return json.loads((R / "build/mass.json").read_text())["groups"][g]["inertia_mg_cm2"]
def torque_full(): return next(t["model"] for t in json.loads((R / "build/validation.json").read_text())["tests"] if t["id"] == "torque_1981")
def y(path):
    v = Y
    for k in path.split("."): v = v[k] if k in v else next(g[k] for g in Y.values() if isinstance(g, dict) and k in g)
    return v["v"]

def main():
    rows = list(csv.DictReader(l for l in open(R / "validation/outside/factory_sheets.csv") if not l.startswith("#"))); see = {k: f for k, f in globals().items() if callable(f)}
    for r in rows:
        r["got"] = None if not r["ours"] else float(eval(r["ours"], {"__builtins__": {"max": max, "min": min}}, see)); r["off"] = None if r["got"] is None else r["got"] - float(r["printed"]); r["same_"] = r["off"] is not None and abs(r["off"]) <= float(r["same"]) + 5e-4
    apart = [r for r in rows if r["off"] is not None and not r["same_"]]; same = [r for r in rows if r["same_"]]; none = [r for r in rows if r["off"] is None]
    head = "| Part | What | Printed | Ours | Ours less printed | Sheet | Note |\n|---|---|---|---|---|---|---|"
    line = lambda r: f"| {r['part']} | {r['what']} | {r['printed']} {r['unit']} | " + ("" if r["got"] is None else f"{r['got']:.3f}".rstrip("0").rstrip(".")) + " | " + ("" if r["off"] is None else f"{r['off']:+.3f}") + f" | {r['sheet']} p{r['page']} | {r['note']} |"
    out = ["# Two factory papers against our solids", "", "Written by `python validation/factory_sheets.py` from build/movement.glb and movement.yaml. Do not edit by hand.", "",
           f"**{len(rows)} printed or drawn numbers: {len(same)} the same in ours, {len(apart)} different, {len(none)} with nothing to hold against them.**", "",
           "A is the [FHF/Unitas data sheet of 1981](http://www.clubderelojeria.com/comunicaciones/F/FHF/FHF%206497,%206498.pdf), sheet UT 6.1, read on the scan. B is [ETA IH 6497-1 version 10](http://www.files.masteroftime.ch/6497-1%20ETA%20Manufacturing%20information.pdf), 25.01.2012; its page 8 prints few numbers, so the heights there were measured on the drawing, to 0.02 mm. What counts as the same is our choice: 0.03 mm for sizes, 0.006 for holes and pivots, 0.05 for outlines and floors. Heights run from the face of the plate that carries the bridges. A number that is an input of the model agrees by itself and proves nothing.", "",
           "## Different", "", head, *map(line, sorted(apart, key=lambda r: -abs(r["off"]) / float(r["same"]))), "", "## The same", "", head, *map(line, same), "", "## Nothing to hold against them", "", head, *map(line, none), ""]
    (R / "validation/FACTORY.md").write_text("\n".join(out)); print(f"{len(rows)} numbers, {len(same)} the same, {len(apart)} different, {len(none)} without a counterpart; validation/FACTORY.md")
    if "--quiet" not in sys.argv:
        for r in sorted(apart, key=lambda r: -abs(r["off"]) / float(r["same"])): print(f"  {r['part']:14s}{r['what'][:58]:60s}{r['printed']:>8s}{r['got']:9.3f}{r['off']:+8.3f}")
if __name__ == "__main__": main()
