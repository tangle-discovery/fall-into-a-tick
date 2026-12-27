#!/usr/bin/env python3
"""Files for other people's tools.

    python cad/export.py            cad/step/movement.step.gz (names, colours, places), one file a subsystem beside it, cad/step/parts/*.step,
                                    cad/dxf/*.dxf, cad/print/*.stl for the parts that make sense in plastic
    python crew/step.py             only the STEP files
    python cad/export.py dxf        only the flat parts

The STEP files hold the exact bodies of the 100 measured parts, drawn in cad/parts.py. The finer machine of crew/ (threads, engraving, dial, hands, oil,
screws of the balance) exists as closed meshes only and is not in them; the head of each file names the kinds that are missing.
STEP is AP214 in millimetres, every part where it stands in the movement. The assemblies are packed with gzip: most CAD programs open them after gunzip. The single parts are plain .step files.
DXF holds the flat parts as they would be cut: outline and holes, in the part's own frame, its axis at 0,0.
STL is in watch millimetres, foot on z = 0, axis at 0,0: scale it by 10 or 20 in the slicer. The play is a watch's play: at 20 times that is
0.2 to 1 mm. A machine meant to run in plastic needs its own numbers: remix/print20.
"""
import gzip, json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT)]
import cache
# part: where to cut it, as a share of its height; bridges are cut under their screw heads
FLAT = {"escape_wheel": .4, "pallet_fork": .4, "centre_wheel": .5, "third_wheel": .5, "fourth_wheel": .5, "ratchet_wheel": .3, "crown_wheel": .5, "click": .4, "click_spring": .5, "setting_lever_jumper": .9, "yoke": .6, "yoke_spring": .5,
        "stud_holder": .4, "regulator_pin_holder": .4, "incabloc_spring_upper": .5, "hairspring": .5, "setting_wheel_1": .5, "pallet_bridge": .8, "barrel_bridge": .25, "train_bridge": .8, "balance_cock": .15}

PRINT = ("escape_wheel", "pallet_fork", "pallet_stone_entry", "pallet_stone_exit", "roller_table", "balance_wheel", "main_plate", "barrel_bridge", "train_bridge", "balance_cock", "pallet_bridge", "centre_wheel", "centre_pinion", "third_wheel", "third_pinion",
         "fourth_wheel", "fourth_pinion", "escape_pinion", "barrel", "barrel_cover", "barrel_arbor", "ratchet_wheel", "crown_wheel", "click", "crown", "sliding_pinion", "winding_pinion")


def stl(p, path):
    """Binary STL, normals from the triangles, fine enough for twenty times life size (0.004 mm is 0.08 mm there)."""
    import numpy as np
    from kit import mesh
    V, _, T = mesh(p["solid"], .004, .35); V = V - np.array([p["origin"][0], p["origin"][1], V[:, 2].min()]); q = V[T].astype("<f4"); n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); l = np.linalg.norm(n, axis=1); q, n, l = q[l > 0], n[l > 0], l[l > 0]
    r = np.zeros(len(q), np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])); r["n"] = n / l[:, None]; r["v"] = q
    path.write_bytes(f"{p['id']}, watch mm".encode().ljust(80, b" ") + np.uint32(len(r)).tobytes() + r.tobytes()); return path.stat().st_size


def subsystems(P):
    """{subsystem: ([ids in cad/], [kinds only the crew has])}, from crew/layout.json and parts.csv."""
    import csv
    try: own = json.loads((ROOT / "crew" / "layout.json").read_text())["own"]
    except OSError: return {}
    more = [(r.get("subsystem"), r["id"]) for r in csv.DictReader(open(ROOT / "parts.csv"))]
    return {s: ([i for i in L if i in P], sorted(i for q, i in more if q == s and i not in P)) for s, L in own.items() if any(i in P for i in L)}


def about(ids, lack):
    """Text for the head of a STEP file, in lines of a length every reader takes."""
    import textwrap
    return textwrap.wrap(f"Exact bodies of {len(ids)} measured parts of the 6497-1, from cad/parts.py, mm, each where it stands in the movement: {', '.join(ids)}.", 200) + textwrap.wrap("Not in this file, meshes only, from crew/parts: " + (", ".join(lack) if lack else "nothing") + ".", 200)


def step(objs, path, name, words=()):
    """One STEP file with names and colours, gzipped with no clock in it, so the same watch gives the same bytes. words: lines for the head of the file."""
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.Interface import Interface_Static
    from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB
    from OCP.STEPCAFControl import STEPCAFControl_Controller, STEPCAFControl_Writer
    from OCP.STEPControl import STEPControl_AsIs
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDataStd import TDataStd_Name
    from OCP.TDocStd import TDocStd_Document
    from OCP.XCAFDoc import XCAFDoc_ColorSurf, XCAFDoc_DocumentTool
    from build import MATERIALS
    doc = TDocStd_Document(TCollection_ExtendedString("XmlOcaf")); st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    root = st.NewShape() if len(objs) > 1 else None
    if root: TDataStd_Name.Set_s(root, TCollection_ExtendedString(name))
    from OCP.TopLoc import TopLoc_Location
    for p in objs:
        l = st.AddShape(p["solid"].wrapped, False); TDataStd_Name.Set_s(l, TCollection_ExtendedString(p["id"])); ct.SetColor(l, Quantity_Color(*MATERIALS[p["material"]][0], Quantity_TOC_RGB), XCAFDoc_ColorSurf)
        if root: c = st.AddComponent(root, l, TopLoc_Location()); TDataStd_Name.Set_s(c, TCollection_ExtendedString(p["id"]))
    st.UpdateAssemblies(); STEPCAFControl_Controller.Init_s(); Interface_Static.SetCVal_s("write.step.schema", "AP214IS"); Interface_Static.SetCVal_s("write.step.unit", "MM"); Interface_Static.SetIVal_s("write.surfacecurve.mode", 0)
    w = STEPCAFControl_Writer(); w.SetNameMode(True); w.SetColorMode(True); w.Transfer(doc, STEPControl_AsIs); tmp = ROOT / "build" / "tmp" / f"{os.getpid()}.step"; tmp.parent.mkdir(parents=True, exist_ok=True)
    if w.Write(str(tmp)) != IFSelect_RetDone: raise RuntimeError(f"STEP writer failed on {name}")
    import re
    t = tmp.read_text(); t = re.sub(r"FILE_NAME\([^;]*;", f"FILE_NAME('{name}','2026-12-24T00:00:00',(''),(''),'Open CASCADE','cad/export.py','');", t, count=1, flags=re.S); tmp.unlink()
    if words: t = re.sub(r"FILE_DESCRIPTION\(.*?\);", lambda m: "FILE_DESCRIPTION((" + ",".join("'" + w.replace("'", "''") + "'" for w in words) + "),'2;1');", t, count=1, flags=re.S)
    if path.suffix != ".gz": path.write_bytes(t.encode()); return path.stat().st_size
    with open(path, "wb") as f, gzip.GzipFile("", "wb", 9, f, mtime=0) as z: z.write(t.encode())
    return path.stat().st_size


def dxf(p, share, path):
    """Section at one height: lines, arcs and circles stay what they are."""
    import ezdxf, math
    from build123d import GeomType, Plane
    from kit import one
    b = p["solid"].bounding_box(); z = b.min.Z + share * (b.max.Z - b.min.Z); s = p["solid"].intersect(Plane.XY.offset(z)); x0, y0 = p["origin"][:2]
    doc = ezdxf.new("R2010"); doc.units = ezdxf.units.MM; doc.header["$INSUNITS"] = 4; m = doc.modelspace(); n = 0
    doc.layers.add("CUT", color=7); doc.layers.add("AXIS", color=1)
    for e in s.edges():
        a, c = e.start_point(), e.end_point(); n += 1; L = {"layer": "CUT"}; q = lambda v: (v.X - x0, v.Y - y0)
        if e.geom_type == GeomType.LINE: m.add_line(q(a), q(c), dxfattribs=L)
        elif e.geom_type == GeomType.CIRCLE:
            o = e.arc_center; r = e.radius; o_ = q(o)
            if (a - c).length < 1e-7: m.add_circle(o_, r, dxfattribs=L); continue
            t = e.position_at(.5); ang = lambda v: math.degrees(math.atan2(v.Y - o.Y, v.X - o.X)); aa, tt, cc = ang(a), ang(t), ang(c)
            if (tt - aa) % 360 < (cc - aa) % 360: m.add_arc(o_, r, aa, cc, dxfattribs=L)
            else: m.add_arc(o_, r, cc, aa, dxfattribs=L)
        else: m.add_lwpolyline([q(e.position_at(i / 24)) for i in range(25)], dxfattribs=L)
    for u in ((1, 0), (0, 1)): m.add_line((-.5 * u[0], -.5 * u[1]), (.5 * u[0], .5 * u[1]), dxfattribs={"layer": "AXIS"})
    m.add_text(f"{p['name']}, mm, cut at z {z:.3f}, {p['material'].replace('_', ' ')}", dxfattribs={"height": .5, "layer": "AXIS"}).set_placement((0, b.min.Y - y0 - 1.2))
    doc.saveas(path); return n


def silent():
    """The kernel's STEP writer prints a page a file. Its return code is checked instead."""
    from OCP.Message import Message
    m = Message.DefaultMessenger_s(); [m.RemovePrinter(q) for q in list(m.Printers())]


def jobs(w, table, which=("dxf", "stl", "step")):
    """What has to be written again: a file is up to date when it was made from the same solid by the same code, and nobody has touched it since."""
    P = w.parts; code = cache.digest(Path(__file__).read_bytes()); todo = []; keep = set()
    def want(kind, i, path, *more):
        k = cache.digest([code, kind, *more]); keep.add(path); old = table.get(str(path.relative_to(ROOT)))
        if not (old and old[0] == k and path.exists() and cache.digest(path.read_bytes()) == old[1]): todo.append((kind, i, path, k))
    face = lambda p: [p["id"], p["hash"], p["name"], p["material"], p["origin"]]
    if "step" in which:
        sub = subsystems(P); want("assembly", None, HERE / "step" / "movement.step.gz", [face(p) for p in P.values()], sub)
        for s, (ids, lack) in sub.items(): want("subsystem", s, HERE / "step" / f"{s}.step.gz", [face(P[i]) for i in ids], lack)
        for i, p in P.items(): want("step", i, HERE / "step" / "parts" / f"{i}.step", face(p))
    if "stl" in which: [want("stl", i, HERE / "print" / f"{i}.stl", face(P[i])) for i in PRINT]
    if "dxf" in which: [want("dxf", i, HERE / "dxf" / f"{i}.dxf", face(P[i]), share) for i, share in FLAT.items()]
    for d in (("step", "step/parts") if "step" in which else ()) + (("print",) if "stl" in which else ()) + (("dxf",) if "dxf" in which else ()):
        (HERE / d).mkdir(parents=True, exist_ok=True); [f.unlink() for f in (HERE / d).iterdir() if f.is_file() and f not in keep]      # a part that is gone takes its files along
    return todo


def write(job, w):
    """One file. Returns what the table remembers: from what it was made, and what the file is."""
    kind, i, path, k = job; silent()
    if kind in ("assembly", "subsystem"):
        sub = subsystems(w.parts); ids, lack = sub[i] if kind == "subsystem" else (list(w.parts), [k for _, L in sub.values() for k in L])
        step([w.parts[k] for k in ids], path, f"6497, {i.replace('_', ' ')}" if i else "6497, open watch movement", about(ids, lack))
    elif kind == "step": step([w.parts[i]], path, i)
    elif kind == "stl": stl(w.parts[i], path)
    else: dxf(w.parts[i], FLAT[i], path)
    return [k, cache.digest(path.read_bytes())]


def main(which=(), w=None):
    from parts import Watch
    if not w: w = Watch(geom=json.loads((ROOT / "build" / "geometry.json").read_text())); w.all()
    t = cache.Table("exports"); todo = jobs(w, t, which or ("dxf", "stl", "step"))
    for job, row in cache.side_by_side(write, todo, w): t.set(str(job[2].relative_to(ROOT)), row)
    t.save(); print(f"{len(todo)} files for other tools written, {len(t.asked) - len(todo)} were up to date")


if __name__ == "__main__":
    main(sys.argv[1:])
