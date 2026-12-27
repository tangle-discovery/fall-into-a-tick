#!/usr/bin/env python
"""Small test pieces for the finishes of render/crew.py, in the shape the crew hands parts over: build/tmp/pieces/pieces.glb, millimetres, y up in the file, one material a face.
    python render/pieces.py        then  blender -b --factory-startup -P render/crew.py -- views=pieces
Also a worked example for builders: finish() gives every face its material from the way it looks, and write() makes the file."""
import json, math, struct, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / "cad")]


def finish(solid, top="nickel_striped", wall="steel_grained", bevel="bevel_polished", low=None, pick=None, lin=.002, ang=.12):
    """[(material, V, N, T)] of a build123d solid. top: the highest flat faces, low: every other flat face lying level, wall: upright faces, bevel: everything that slopes. pick(face) may name another."""
    import kit
    zt = solid.bounding_box().max.Z; out = {}
    V, N, T = kit.mesh(solid, lin, ang); k = 0; from OCP.BRep import BRep_Tool; from OCP.TopLoc import TopLoc_Location; t0 = 0
    for f in solid.faces():
        tri = BRep_Tool.Triangulation_s(f.wrapped, TopLoc_Location())
        if tri is None: continue
        n = N[k:k + tri.NbNodes()]; nz = float(np.abs(n[:, 2]).mean()); z = float(V[k:k + tri.NbNodes(), 2].mean())
        m = (pick and pick(f)) or (wall if nz < .15 else bevel if nz < .985 else top if abs(z - zt) < 1e-3 and n[:, 2].mean() > 0 else low or "nickel_plain")
        out.setdefault(m, []).append((V[k:k + tri.NbNodes()], n, T[t0:t0 + tri.NbTriangles()] - k)); k += tri.NbNodes(); t0 += tri.NbTriangles()
    R = []
    for m, L in out.items():
        o = np.cumsum([0] + [len(l[0]) for l in L]); R.append((m, np.concatenate([l[0] for l in L]), np.concatenate([l[1] for l in L]), np.concatenate([l[2] + o[i] for i, l in enumerate(L)])))
    return R


def write(path, objects):
    """objects: [(name, [(material, V, N, T)], extras)]. Plain floats, nothing packed."""
    bufs, views, acc, meshes, nodes, mats, off = [], [], [], [], [], [], 0
    def add(a, kind, target):
        nonlocal off
        raw = a.tobytes(); views.append(dict(buffer=0, byteOffset=off, byteLength=len(raw), target=target)); bufs.append(raw); off += len(raw)
        acc.append(dict(bufferView=len(views) - 1, componentType=5126 if a.dtype == np.float32 else 5125, count=len(a) if kind == "VEC3" else a.size, type=kind, **(dict(min=a.min(0).tolist(), max=a.max(0).tolist()) if kind == "VEC3" else {}))); return len(acc) - 1
    for name, prims, extras in objects:
        P = []
        for m, V, N, T in prims:
            if m not in mats: mats.append(m)
            flip = lambda q: np.c_[np.asarray(q)[:, 0], np.asarray(q)[:, 2], -np.asarray(q)[:, 1]].astype(np.float32)      # glTF stands y up
            P.append(dict(attributes=dict(POSITION=add(flip(V), "VEC3", 34962), NORMAL=add(flip(N), "VEC3", 34962)), indices=add(np.asarray(T, np.uint32).reshape(-1), "SCALAR", 34963), material=mats.index(m)))
        meshes.append(dict(name=name, primitives=P)); nodes.append(dict(name=name, mesh=len(meshes) - 1, extras=extras or {}))
    js = json.dumps(dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=meshes, accessors=acc, bufferViews=views, buffers=[dict(byteLength=off)], materials=[dict(name=m) for m in mats])).encode()
    js += b" " * (-len(js) % 4); b = b"".join(bufs); Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(b)) + struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(b), b"BIN\0") + b)


def main():
    from build123d import Align, Axis, BuildLine, BuildPart, BuildSketch, Box, CenterArc, Circle, Cone, Cylinder, Face, Location, Polygon, Polyline, Pos, Rot, Text, Wire, chamfer, extrude, make_face, fillet
    UP = (Align.CENTER, Align.CENTER, Align.MIN); O = []
    def put(name, solid, extras=None, **k): O.append((name, finish(solid, **k), extras))
    slab = lambda pts, z0, z1: extrude(Face(Wire.make_polygon([(x, y, z0) for x, y in pts], close=True)), z1 - z0, dir=(0, 0, 1))
    cyl = lambda r, z0, z1, x=0, y=0: Pos(x, y, z0) * Cylinder(r, z1 - z0, align=UP); cone = lambda r0, r1, z0, z1, x=0, y=0: Pos(x, y, z0) * Cone(r0, r1, z1 - z0, align=UP)
    def edged(s, w, z): return chamfer(s.edges().filter_by(lambda e: abs(e.bounding_box().min.Z - z) < 1e-5 and abs(e.bounding_box().max.Z - z) < 1e-5), w)
    # 1 the bridge: stripes, bevels that meet at a sharp inner corner, grained walls, a blued screw in a polished sink, a jewel, letters
    ax, ay = -9.5, 5.5; pts = [(ax - 9, ay - 5), (ax + 1.5, ay - 5), (ax + 1.5, ay - .6), (ax + 8.6, ay - .6), (ax + 8.6, ay + 5), (ax - 6, ay + 5), (ax - 9, ay + 2.5)]
    b = edged(slab(pts, 0, 1.6), .20, 1.6); sx, sy, jx, jy = ax - 5.6, ay - 1.6, ax + 4.9, ay + 2.1
    b = b - cone(1.02, 1.42, 1.2, 1.6, sx, sy) - cyl(1.02, .9, 1.6, sx, sy) - cone(.86, 1.12, 1.34, 1.6, jx, jy) - cyl(.80, -1, 2, jx, jy)
    txt = extrude(Pos(ax - .9, ay + 1.9, 1.54) * Text("SEVENTEEN", font_size=1.25), .2); b = b - txt
    def pk(f):
        c = f.center(); n = f.normal_at(c) if f.geom_type.name == "PLANE" else None
        if n is not None and abs(n.Z) > .9 and abs(c.Z - 1.54) < 1e-3: return "engraving_ink"
        if math.hypot(c.X - sx, c.Y - sy) < 1.5 or math.hypot(c.X - jx, c.Y - jy) < 1.2: return "bevel_polished" if f.geom_type.name in ("CONE", "PLANE", "CYLINDER") and c.Z > 0 and (n is None or f.area < 5) else None
    put("pieces.bridge.1", b, pick=pk, wall="steel_grained")
    head = edged(cyl(.98, .92, 1.52, sx, sy), .07, 1.52) - Pos(sx, sy, 1.36) * Rot(0, 0, 25) * Box(3, .24, .5, align=(Align.CENTER, Align.CENTER, Align.MIN)); put("pieces.screw.1", head, dict(axis=[sx, sy]), top="steel_blued", wall="steel_blued", bevel="steel_blued", low="steel_blued")
    jw = lambda x, y, z, r, h, hole: edged(cyl(r, z - h, z, x, y), .05, z) - cone(hole, r * .62, z - .24, z + .001, x, y) - cyl(hole, z - 2, z + 1, x, y)
    put("pieces.jewel.1", jw(jx, jy, 1.36, .795, .62, .13), dict(axis=[jx, jy]), top="ruby", wall="ruby", bevel="ruby", low="ruby")
    put("pieces.pivot.1", edged(cyl(.115, .2, 1.42, jx, jy), .03, 1.42), top="steel_black_polished", wall="steel_black_polished", bevel="steel_black_polished", low="steel_black_polished")
    # 2 perlage
    px, py = 7.6, 6.2; put("pieces.plate.1", edged(Pos(px, py, 0) * Box(11, 8.6, 1.2, align=UP), .15, 1.2) - cyl(.8, -1, 3, px + 3, py + 2) - cone(.8, 1., 1., 1.2, px + 3, py + 2), top="nickel_perlage")
    # 3 the ratchet: sunray, polished tooth edges, black polished screw
    rx, ry, n, ra, rf = -12.6, -5.8, 56, 5.35, 4.95; P = [(rx + r * math.cos(2 * math.pi * (i + f) / n), ry + r * math.sin(2 * math.pi * (i + f) / n)) for i in range(n) for f, r in ((0, rf), (.12, ra * .985), (.2, ra), (.45, ra), (.53, ra * .985), (.72, rf))]
    r = slab(P, 1.0, 1.75) - cyl(1.45, 0, 3, rx, ry); r = r & (cone(5.35, 5.20, 1.45, 1.75, rx, ry) + cyl(5.35, 1.0, 1.45, rx, ry)); put("pieces.ratchet.1", edged(r, .04, 1.75) if False else r, dict(axis=[rx, ry]), top="steel_sunray", wall="steel_plain")
    h = edged(cyl(2.0, 1.76, 2.35, rx, ry), .10, 2.35) - Pos(rx, ry, 2.12) * Rot(0, 0, -20) * Box(6, .38, .5, align=UP); put("pieces.screw.2", h, dict(axis=[rx, ry]), top="steel_black_polished", wall="steel_black_polished", low="steel_black_polished")
    # 4 a gilt wheel on a steel pinion
    wx, wy, n = -1.2, -6.4, 72; P = [(wx + r * math.cos(2 * math.pi * (i + f) / n), wy + r * math.sin(2 * math.pi * (i + f) / n)) for i in range(n) for f, r in ((0, 4.25), (.08, 4.52), (.2, 4.66), (.27, 4.68), (.34, 4.66), (.46, 4.52), (.54, 4.25))]
    ring = slab(P, .9, 1.18) - cyl(3.62, 0, 3, wx, wy); arms = [Pos(wx, wy, .9) * Rot(0, 0, 36 + 72 * i) * Pos(1.9, 0, 0) * Box(3.9, .52, .28, align=UP) for i in range(5)]; w = ring + cyl(1.15, .9, 1.18, wx, wy) + arms - cyl(.45, 0, 3, wx, wy) - cone(.45, .78, 1.02, 1.18, wx, wy)
    put("pieces.wheel.1", w, dict(axis=[wx, wy]), top="brass_gilt", wall="brass_gilt")
    put("pieces.pinion.1", edged(cyl(.44, -.6, 1.75, wx, wy), .06, 1.75) + cyl(.14, 1.7, 2.6, wx, wy), top="steel_black_polished", wall="steel_black_polished", low="steel_black_polished")
    # 5 a balance with its hairspring
    bx, by = 9.2, -5.6; rim = edged(cyl(5.0, .9, 1.7, bx, by) - cyl(4.35, 0, 3, bx, by), .07, 1.7); arms = Pos(bx, by, 1.05) * Rot(0, 0, 28) * Box(8.9, .8, .3, align=UP)
    put("pieces.balance.1", rim + arms - cyl(.4, 0, 3, bx, by), dict(axis=[bx, by]), top="glucydur", wall="glucydur", bevel="glucydur", low="glucydur")
    put("pieces.staff.1", edged(cyl(.42, .2, 2.4, bx, by), .06, 2.4), top="steel_black_polished", wall="steel_black_polished", low="steel_black_polished")
    a = np.linspace(0, 2 * math.pi * 9, 1800); rr = .62 + a / a[-1] * 2.3; c = np.c_[bx + rr * np.cos(a), by + rr * np.sin(a)]; t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; q = np.c_[-t[:, 1], t[:, 0]]; hh, th = .11, .018; z0 = 1.95; Vs, Ns, Ts = [], [], []
    for d, z, nn in ((1, None, 1), (-1, None, -1), (None, 1, 0), (None, -1, 0)):
        k = sum(map(len, Vs)); A, B = (np.c_[c + d * q * th, np.full(len(c), z0 - hh)], np.c_[c + d * q * th, np.full(len(c), z0 + hh)]) if d else (np.c_[c - q * th * z, np.full(len(c), z0 + z * hh)], np.c_[c + q * th * z, np.full(len(c), z0 + z * hh)]); nv = np.c_[d * q, np.zeros(len(c))] if d else np.tile([0, 0, z], (len(c), 1))
        Vs.append(np.concatenate([A, B])); Ns.append(np.concatenate([nv, nv])); i = np.arange(len(c) - 1) + k; m = len(c); Ts += [np.c_[i, i + 1, i + m], np.c_[i + 1, i + m + 1, i + m]]
    O.append(("pieces.hairspring.1", [("hairspring", np.concatenate(Vs), np.concatenate(Ns), np.concatenate(Ts))], dict(axis=[bx, by])))
    # 6 a pallet stone held with shellac in a steel slot, a drop of oil on it; a brass block, a plain steel block, a strip of spring
    fx, fy = 3.4, .55; put("pieces.fork.1", edged(Pos(fx, fy, 0) * Box(3.4, 1.8, .9, align=UP), .06, .9) - Pos(fx + 1.1, fy, .2) * Box(2.2, .66, 2, align=UP), top="steel_plain", low="steel_plain")
    put("pieces.stone.1", edged(Pos(fx + 1.6, fy, .22) * Box(2.6, .60, .8, align=UP), .02, 1.02), top="ruby_pallet", wall="ruby_pallet", bevel="ruby_pallet", low="ruby_pallet")
    from build123d import Sphere
    put("pieces.shellac.1", (Pos(fx + .35, fy, .75) * Sphere(.36)) & Pos(fx, fy, .55) * Box(6, 6, 2, align=UP), top="shellac", wall="shellac", bevel="shellac", low="shellac")
    put("pieces.oil.1", (Pos(fx + 2.35, fy, .55) * Sphere(.53)) & Pos(fx, fy, 1.021) * Box(8, 6, 2, align=UP), top="oil", wall="oil", bevel="oil", low="oil")
    gx = 14.6; put("pieces.strip.1", edged(Pos(gx, 3.2, 0) * Box(2.4, 7, .5, align=UP), .08, .5), top="spring_steel"); put("pieces.block.1", edged(Pos(gx, 9.2, 0) * Box(2.4, 3.4, 1.0, align=UP), .1, 1.0), top="brass_plain", wall="brass_plain", bevel="brass_plain")
    out = ROOT / "build/tmp/pieces/pieces.glb"; write(out, O); print(out, round(out.stat().st_size / 1e6, 2), "MB", len(O), "parts", sorted({m for _, p, _ in O for m, *_ in p}))


if __name__ == "__main__": main()
