"""Sizes read off the CAD solids, so that a sheet can never print a dimension the part does not have.

Only the groups the sheets need are built, and they come out of the cache of cad/parts.py when it is fresh. A turned part is cut
through its axis: every step of the profile is a cylinder (r, z0, z1), a face or a cone, and the names below go by their order.
"""
import json, math
import numpy as np

NEED = ("escapement", "train", "barrel", "plate_and_bridges", "jewels", "shocks", "balance", "regulator")
_W = None


def watch(data):
    global _W
    if _W is None:
        from parts import Watch
        w = Watch(P=json.loads(json.dumps(data.P)), geom=json.loads(json.dumps(data.G)))
        w.GROUPS = tuple(g for g in w.GROUPS if g[0] in NEED); w.all(); _W = w
    return _W


def _edges(solid, plane, to2, n=24):
    from build123d import GeomType
    s = solid.intersect(plane); out = []
    if s is None: return out
    for e in (s.edges() if hasattr(s, "edges") else [x for q in s for x in q.edges()]):
        k = 1 if e.geom_type == GeomType.LINE else n if e.geom_type != GeomType.CIRCLE else max(8, int(e.length / e.radius / .05))       # a circle: a point every 3 degrees
        out.append([to2(e.position_at(i / k)) for i in range(k + 1)])
    return out


def _loops(lines):
    """Closed shapes out of loose edges: polygons with holes, from shapely."""
    from shapely.geometry import LineString
    from shapely.ops import polygonize, unary_union
    L = [LineString([(round(x, 6), round(y, 6)) for x, y in l]) for l in lines if len(l) > 1]
    ps = list(polygonize(unary_union(L))); return ps


def section(data, id, angle=0.0, at=None):
    """Cut through the axis of a part: polygons in (r, z), r to the right along `angle`. Material only."""
    from build123d import Plane, Vector
    w = watch(data); p = w.parts[id]; o = at or p["origin"]; c, s = math.cos(angle), math.sin(angle)
    ps = _loops(_edges(p["solid"], Plane(origin=(o[0], o[1], 0), x_dir=(c, s, 0), z_dir=(s, -c, 0)), lambda v: ((v.X - o[0]) * c + (v.Y - o[1]) * s, v.Z)))
    inside = lambda q: (lambda r: p["solid"].is_inside(Vector(o[0] + r.x * c, o[1] + r.x * s, r.y), 1e-6))(q.representative_point())
    return [q for q in ps if inside(q)]


def plan(data, id, z, turn=0.0, at=None):
    """Cut square to the axis at height z: polygons in the part's own frame, turned back by `turn`."""
    from build123d import Plane, Vector
    w = watch(data); p = w.parts[id]; o = at or p["origin"]; c, s = math.cos(-turn), math.sin(-turn)
    f = lambda v: (c * (v.X - o[0]) - s * (v.Y - o[1]), s * (v.X - o[0]) + c * (v.Y - o[1]))
    ps = _loops(_edges(p["solid"], Plane.XY.offset(z), f)); ci, si = math.cos(turn), math.sin(turn)
    def inside(q): r = q.representative_point(); return p["solid"].is_inside(Vector(o[0] + ci * r.x - si * r.y, o[1] + si * r.x + ci * r.y, z), 1e-6)
    return [q for q in ps if inside(q)]


def right(ps):
    """The half of a profile right of the axis, outer edge from bottom to top as (r, z)."""
    from shapely.geometry import box
    from shapely.ops import unary_union
    u = unary_union(ps).intersection(box(0, -99, 99, 99)); u = max(u.geoms, key=lambda g: g.area) if hasattr(u, "geoms") else u
    return u


def cylinders(ps, least=0.012):
    """Every upright step of the outside of a turned part: r, d, z0, z1, h, from the bottom up."""
    u = right(ps); c = np.array(u.exterior.coords); out = []
    for a, b in zip(c[:-1], c[1:]):
        if abs(a[0] - b[0]) < 1e-5 and a[0] > 1e-4 and abs(a[1] - b[1]) > least: out.append((a[0], min(a[1], b[1]), max(a[1], b[1])))
    out.sort(key=lambda q: (q[1], q[0])); m = []
    for r, a, b in out:
        if m and abs(m[-1][0] - r) < 1e-5 and abs(m[-1][2] - a) < 1e-5: m[-1] = (r, m[-1][1], b)
        else: m.append((r, a, b))
    return [dict(r=float(r), d=2 * float(r), z0=float(a), z1=float(b), h=float(b - a)) for r, a, b in m]


def bores(solid, data=None):
    """Every upright cylindrical face that is a hole: x, y, d, z0, z1."""
    from build123d import GeomType, Vector
    out = {}
    for f in solid.faces():
        if f.geom_type != GeomType.CYLINDER: continue
        ax = f.axis_of_rotation
        if ax is None or abs(abs(ax.direction.Z) - 1) > 1e-6: continue
        r = f.radius; x, y = ax.position.X, ax.position.Y; b = f.bounding_box(); q = f.position_at(.5, .5); n = f.normal_at(q)
        if (n.X * (q.X - x) + n.Y * (q.Y - y)) > 0: continue        # a boss, not a hole
        k = (round(x, 4), round(y, 4), round(r, 5)); o = out.get(k); area = f.area + (o[2] if o else 0)
        out[k] = (min(b.min.Z, o[0]) if o else b.min.Z, max(b.max.Z, o[1]) if o else b.max.Z, area)
    return [dict(x=k[0], y=k[1], r=k[2], d=2 * k[2], z0=v[0], z1=v[1], share=v[2] / (2 * math.pi * k[2] * max(1e-9, v[1] - v[0]))) for k, v in out.items()]


def M_at(w, n): return w.lay["escapement_frame"]["angle_rad"]


def bevel_of(ps):
    """Height of the slanted edges at the top of a flat part, 0 when the corners are sharp."""
    top = max(q.bounds[3] for q in ps); h = 0.0
    for q in ps:
        c = list(q.exterior.coords)
        for a, b in zip(c[:-1], c[1:]):
            if max(a[1], b[1]) > top - 1e-6 and abs(a[1] - b[1]) > 1e-4 and abs(a[0] - b[0]) > 1e-4: h = max(h, abs(a[1] - b[1]))
    return h


def measure(data):
    """The named sizes of the parts that are drawn."""
    w = watch(data); P = w.parts; C = {}; sec = lambda i, a=0.0: section(data, i, a)
    name = lambda i, names, a=0.0: dict(zip(names, cylinders(sec(i, a))))
    def ends(i): b = P[i]["solid"].bounding_box(); return dict(z0=b.min.Z, z1=b.max.Z, h=b.max.Z - b.min.Z)
    C["raw"] = {i: cylinders(sec(i, a)) for i, a in (("balance_staff", 0), ("pallet_arbor", 0), ("escape_pinion", .2), ("barrel_arbor", math.pi / 2), ("jewel_balance_hole_upper", 0), ("jewel_balance_hole_lower", 0), ("jewel_pallet_lower", 0), ("jewel_escape_lower", 0), ("jewel_escape_upper", 0), ("balance_wheel", w.lay["escapement_frame"]["angle_rad"] + math.pi / 2), ("roller_table", w.lay["escapement_frame"]["angle_rad"] + math.pi / 2), ("collet", 1.0),
        ("barrel", 1.0), ("barrel_cover", 1.0), ("fourth_wheel", .3), ("fourth_pinion", .3), ("jewel_balance_cap_upper", 1.0), ("jewel_balance_cap_lower", 1.0), ("shock_setting_upper", 1.0), ("shock_setting_lower", 1.0), ("shock_block_upper", 1.0), ("shock_block_lower", 1.0))}
    C["ends"] = {i: ends(i) for i in P}
    b = min(bores(P["escape_wheel"]["solid"]), key=lambda q: math.dist((q["x"], q["y"]), P["escape_wheel"]["origin"][:2])); q = M_at(w, "escape"); C["wheel"] = dict(bore=b, thick=C["ends"]["escape_wheel"]["h"], bevel=bevel_of(section(data, "escape_wheel", q)))
    cy = C["raw"]["pallet_arbor"]; pv = [q for q in cy if abs(q["r"] - min(z["r"] for z in cy)) < 1e-6]; mid = [q for q in cy if q["z0"] < w.lay["escape_plane_z"] < q["z1"]][0]
    sh = sorted(z for q in right(sec("pallet_arbor")).exterior.coords for z in [q[1]] if abs(q[0] - pv[0]["r"]) < 1e-6)      # where a pivot meets its shoulder
    C["arbor"] = dict(pivot=pv[0], seat=mid, shoulder_low=pv[0]["z1"], shoulder_high=pv[-1]["z0"], pivot_top_z=(pv[-1]["z0"] + pv[-1]["z1"]) / 2)
    from shapely.geometry import Polygon, box
    from shapely.ops import unary_union
    z = w.lay["escape_plane_z"]; fk = unary_union(plan(data, "pallet_fork", z)); C["fork"] = dict(shellac=min(fk.distance(q) for n in ("entry", "exit") for q in plan(data, f"pallet_stone_{n}", z, at=P["pallet_fork"]["origin"])))
    cy = C["raw"]["escape_pinion"]; C["pinion"] = dict(seat=max((q for q in cy if q["z0"] < z < q["z1"] + .1 and q["h"] > .05), key=lambda q: q["r"]))
    cy = C["raw"]["balance_staff"]; e = C["ends"]["balance_staff"]; zmid = lambda i: (C["ends"][i]["z0"] + C["ends"][i]["z1"]) / 2      # each seat is the longest step inside the part it carries
    seat = lambda i, big=False: max((q for q in cy if min(q["z1"], C["ends"][i]["z1"]) - max(q["z0"], C["ends"][i]["z0"]) > 0), key=lambda q: min(q["z1"], C["ends"][i]["z1"]) - max(q["z0"], C["ends"][i]["z0"]))
    C["staff"] = dict(low=cy[0], high=cy[-1], flange=max(cy, key=lambda q: q["r"]), roller=seat("roller_table"), collet=seat("collet"), end_low=e["z0"], end_high=e["z1"])
    C["staff"]["balance"] = max((q for q in cy if C["staff"]["flange"]["z1"] - 1e-6 <= q["z0"] < C["staff"]["collet"]["z0"]), key=lambda q: q["h"])
    if len({q["z0"] for q in (C["staff"][k] for k in ("low", "roller", "flange", "balance", "collet", "high"))}) != 6: raise RuntimeError("the balance staff no longer has the six cylinders the sheets name")
    hole = lambda i, at=None: min((q for q in bores(P[i]["solid"]) if math.dist((q["x"], q["y"]), (at or P[i]["origin"])[:2]) < 1e-3), key=lambda q: q["r"])
    b = C["raw"]["balance_wheel"]; big = max(b, key=lambda q: q["r"]); inn = [q for q in b if 1 < q["r"] < big["r"] - 1e-3][0]; C["balance"] = dict(bore=hole("balance_wheel")["d"], r=big["r"], rim_in=inn["r"], arm=inn["z0"] - C["ends"]["balance_wheel"]["z0"], z_arm=inn["z0"])
    r = C["raw"]["roller_table"]; C["roller"] = dict(bore=hole("roller_table")["d"], safety=r[1], hub=r[2], table=r[3], z=list(w.z_table), h_table=w.z_table[1] - w.z_table[0], h_safety=r[2]["z0"] - r[1]["z0"])
    C["collet"] = dict(bore=hole("collet")["d"])
    b = C["raw"]["barrel"]; big = max(b, key=lambda q: q["r"]); near = lambda L, r: min(L, key=lambda q: abs(q["r"] - r)); drum = max((q for q in b if q["r"] < big["r"] - .1), key=lambda q: q["r"]); bore = max((q for q in b if q["r"] < drum["r"] - .1 and q["h"] > 1), key=lambda q: q["r"]); e = C["ends"]
    C["barrel"] = dict(hole=min(b, key=lambda q: q["r"]), bore=bore, drum=drum, teeth=big, recess=max((q for q in b if q["r"] < drum["r"] - .1), key=lambda q: q["r"]), room=e["barrel_cover"]["z0"] - bore["z0"], floor=bore["z0"] - unary_union(sec("barrel", 1.0)).intersection(box(4.9, -9, 5, 9)).bounds[1])
    a = [q for q in C["raw"]["barrel_arbor"] if q["r"] > .4]; core = max(a, key=lambda q: q["r"]); C["barrel_arbor"] = dict(core=core, low=a[0], high=max((q for q in a if q["z0"] > core["z1"]), key=lambda q: q["h"]), square=max(a, key=lambda q: q["z1"] * (q["r"] > .5)))
    g = data.G.layout.gears; C["loops"] = {n: w.gears[n]["loop"] for n in ("barrel_teeth", "fourth_wheel", "escape_pinion", "fourth_pinion")}
    for n in ("fourth", "escape"):
        u = right(sec(f"{n}_pinion", g[f"{n}_pinion"]["phase"])); low, high = pivot(u, 1), pivot(u, -1); wh = e[f"{n}_wheel"]; m = (wh["z0"] + wh["z1"]) / 2; tip = [q for q in cylinders([u]) if abs(q["r"] - g[f"{n}_pinion"]["tip_r"]) < .003][0]
        C[n] = dict(low=low, high=high, between=high["shoulder"] - low["shoulder"], seat=radius_at(u, m), leaves=tip, z0=u.bounds[1], z1=u.bounds[3], wheel_z=m)
    w_ = P["fourth_wheel"]; C["fourth_wheel"] = dict(bore=hole("fourth_wheel")["d"], h=e["fourth_wheel"]["h"], hub=bores_out(P["fourth_wheel"]["solid"], w_["origin"])[1], rim_in=bores_out(P["fourth_wheel"]["solid"], w_["origin"])[-1])
    C["holes"] = holes(data); C["floors"] = [dict(z=f["z"], area=f["area"]) for f in floors(data)]; C["oil"] = oil(data)
    C["spring"] = spring(data); C["pins"] = regulator(w)
    return C


def spring(data):
    """The places along the hairspring's middle line a workshop has to hit: radius, angle, how much wire from the collet."""
    c = np.array(data.G.hairspring.centreline, float); r = np.hypot(*c.T); s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; a = np.unwrap(np.arctan2(c[:, 1], c[:, 0])); s *= data.G.hairspring.length / s[-1]     # the chords are a hair short of the arcs
    g = np.diff(r) / np.diff(a); body = np.median(g[: len(g) // 2]); out = data.G.hairspring.pins.radius; dog = int(np.argmax(np.abs(g) > 3 * abs(body))); on = int(np.argmax(r > out - 1e-4))
    at = lambda i: dict(r=float(r[i]), a=float(math.degrees(a[i]) % 360), s=float(s[i]), turn=float((a[i] - a[0]) / 2 / math.pi), x=float(c[i, 0]), y=float(c[i, 1])); ip = int(np.argmin(np.hypot(*(c - [data.G.hairspring.pins.x, data.G.hairspring.pins.y]).T)))
    half = next(i for i in range(len(r)) if r[i] > r[dog] - 2 * math.pi * abs(body) * .999)
    return dict(first=at(0), last_coil=at(half), dogleg=at(dog), arc=at(on), pins=at(ip), stud=at(len(r) - 1), pitch=float(2 * math.pi * body), i=dict(dogleg=dog, arc=on, pins=ip))


def holes(data):
    """Round holes of the main plate, each with the part of parts.csv that stands in it. Milled sinks are not holes: they are in floors()."""
    w = watch(data); at = lambda q, p: math.dist((q["x"], q["y"]), (float(p["axis_x_mm"]), float(p["axis_y_mm"]))) < .03; out = []
    kinds = (("shock_block_lower", "shock"), ("jewel_", "jewel"), ("barrel_arbor", "arbor"), ("pin_", "pin"), ("screw_", "thread")); post = {n: data.G.layout.arbors[n] for n in ("minute_wheel", "setting_wheel_1", "setting_wheel_2")}
    for q in bores(w.parts["main_plate"]["solid"]):
        if q["share"] < .7 or q["d"] > 2.6: continue
        who, kind = "", "other"
        for pre, k in kinds:
            r = next((p for i, p in data.parts.items() if i.startswith(pre) and not i.endswith("_upper") and at(q, p)), None)
            if r: who, kind = r["name"], k; break
        for n, a in post.items():
            if math.dist(a, (q["x"], q["y"])) < .03: who, kind = "Post, " + n.replace("_", " "), "pin"
        if kind == "thread": who += ", " + next((x.split("thread ")[1] for x in [r["held_by"]] if "thread " in x), "")
        if who.startswith("Setting lever"): who, kind = "Setting lever screw, turns here", "pin"
        out.append(dict(q, who=who.replace(" with hook", ""), kind=kind))
    order = ["jewel", "shock", "arbor", "pin", "thread", "other"]; out.sort(key=lambda q: (order.index(q["kind"]), q["who"], round(q["d"], 2), round(q["x"], 2), q["y"])); return out


def floors(data, up=True, id="main_plate"):
    """Every flat face that looks up (or down): height, area and outline rings. Together they are what one sees of a milled part from that side."""
    from build123d import GeomType
    w = watch(data); out = []
    for f in w.parts[id]["solid"].faces():
        if f.geom_type != GeomType.PLANE: continue
        n = f.normal_at(f.center())
        if n.Z * (1 if up else -1) < .999: continue
        rings = []
        for wire in f.wires():
            pts = []
            for e in wire.order_edges():
                k = 1 if e.geom_type == GeomType.LINE else 24 if e.geom_type != GeomType.CIRCLE else max(6, int(e.length / e.radius / .08)); p = [e.position_at(i / k) for i in range(k + 1)]; p = [(v.X, v.Y) for v in p]
                if pts and math.dist(pts[-1], p[0]) > math.dist(pts[-1], p[-1]): p = p[::-1]
                pts += p if not pts else p[1:]
            rings.append(pts)
        out.append(dict(z=float(f.center().Z), area=float(f.area), rings=rings))
    out.sort(key=lambda q: -q["z"]); return out


def oil(data, tag="upper"):
    """Room for oil round a balance pivot, mm3, out to several radii: between cap stone and hole jewel, less the pivot. Sliced in rings of a micron."""
    from shapely.geometry import LineString
    from shapely.ops import unary_union
    a = 1.0; h, c, s = (unary_union(section(data, i, a, watch(data).parts["balance_staff"]["origin"])) for i in (f"jewel_balance_hole_{tag}", f"jewel_balance_cap_{tag}", "balance_staff")); sg = 1 if tag == "upper" else -1; dr = .001; V, tot = {}, 0.0
    face = c.bounds[1] if sg > 0 else c.bounds[3]; inner = min(p[0] for g in [h] for q in (g.geoms if hasattr(g, "geoms") else [g]) for p in q.exterior.coords if p[0] > 0); far = h.bounds[1] if sg > 0 else h.bounds[3]
    for i in range(int(.45 / dr)):
        r = (i + .5) * dr; L = LineString([(r, face - sg * 1.0), (r, face)]); jh = L.intersection(h); js = L.intersection(s)
        top = (jh.bounds[3] if sg > 0 else jh.bounds[1]) if not jh.is_empty else far                   # the jewel's own surface, or the far mouth of its hole
        pv = 0.0 if js.is_empty else max(0.0, (js.bounds[3] - top) if sg > 0 else (top - js.bounds[1])); tot += 2 * math.pi * r * dr * max(0.0, abs(face - top) - pv); V[round((i + 1) * dr, 3)] = tot
    return dict(face=face, r=[.1, .2, .3, .4], v=[float(V[x]) for x in (.1, .2, .3, .4)], gap=float(abs(face - (h.bounds[3] if sg > 0 else h.bounds[1]))), hole=float(inner))


def radius_at(u, z):
    from shapely.geometry import LineString
    return float(u.intersection(LineString([(0, z), (99, z)])).bounds[2])


def pivot(u, way):
    """From the end of an arbor inward: the pivot's radius half way along, and where its shoulder stands."""
    z = u.bounds[1] if way > 0 else u.bounds[3]; r0 = radius_at(u, z + way * .08); s = .08
    while radius_at(u, z + way * s) < r0 + .025: s += .001
    return dict(r=radius_at(u, z + way * s / 2), shoulder=float(z + way * s), length=float(s))


def bores_out(solid, at):
    """Upright round faces about `at` that are not holes, smallest first."""
    from build123d import GeomType
    R = sorted({round(f.radius, 5) for f in solid.faces() if f.geom_type == GeomType.CYLINDER and f.axis_of_rotation and math.dist((f.axis_of_rotation.position.X, f.axis_of_rotation.position.Y), at[:2]) < 1e-3}); return R


def regulator(w):
    P = [i for i in w.parts if i.startswith("regulator_pin_") and i[-1] in "12"]; A = w.at["balance"]; o = []
    for i in P: q = max(cylinders(section_of(w, i)), key=lambda q: q["r"]); b = w.parts[i]["solid"].bounding_box(); o.append(dict(x=(b.min.X + b.max.X) / 2 - A[0], y=(b.min.Y + b.max.Y) / 2 - A[1], r=q["r"], z0=b.min.Z, z1=b.max.Z))
    return o


def section_of(w, i):
    from build123d import Plane, Vector
    s = w.parts[i]["solid"]; b = s.bounding_box(); x, y = (b.min.X + b.max.X) / 2, (b.min.Y + b.max.Y) / 2; ps = _loops(_edges(s, Plane(origin=(x, y, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)), lambda v: (v.X - x, v.Z)))
    return [q for q in ps if (lambda r: s.is_inside(Vector(x + r.x, y, r.y), 1e-6))(q.representative_point())]


if __name__ == "__main__":
    import time
    from data import Data
    t = time.time(); d = Data(); C = d.C; print(f"{time.time()-t:.1f} s")
    print({k: C[k] for k in ("balance", "roller", "spring", "pins")})
    for i, L in C["raw"].items(): print(i, {k: round(v, 3) for k, v in C["ends"][i].items()}); [print("   ", {k: round(v, 4) for k, v in q.items()}) for q in L]
