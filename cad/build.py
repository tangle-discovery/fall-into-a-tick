#!/usr/bin/env python3
"""Build every part, place it, and write the files the rest of the watch lives on.

    python cad/build.py                 all: build/movement.glb, parts.csv, build/mass.json, cad/step, cad/dxf, cad/print
    python cad/build.py --only glb      only what the page needs, and the masses

A second build makes only what changed (cad/cache.py); a fresh clone starts from cad/warm.zip.

Reads movement.yaml through watch/params.py (with build/overrides.json) and the outlines in build/geometry.json.
"""
import argparse, csv, inspect, json, os, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT)]
import numpy as np
import cache, export, kit, weigh
from kit import mesh, write_glb
from parts import Watch
from watch import layout as LY, params as WP

# base colour (linear), metal, roughness: only a start, the page paints its own
MATERIALS = {"nickel_brass": ((.72, .70, .66), 1, .32), "brass": ((.80, .58, .26), 1, .30), "gilt_brass": ((.88, .62, .27), 1, .22), "steel": ((.56, .57, .58), 1, .22), "steel_bright": ((.66, .67, .68), 1, .14),
             "steel_screw": ((.55, .56, .58), 1, .18), "ruby": ((.55, .01, .05), 0, .05), "nivarox": ((.50, .52, .56), 1, .20), "spring_steel": ((.42, .43, .45), 1, .25), "gilt_spring": ((.90, .64, .28), 1, .18)}
WORDS = {"nickel_brass": "brass CuZn39Pb3, nickel plated", "brass": "brass CuZn37", "gilt_brass": "brass, gilt", "steel": "20AP free cutting carbon steel, hardened", "steel_bright": "tool steel, hardened, polished",
         "steel_screw": "steel, hardened, polished", "ruby": "synthetic ruby Al2O3", "nivarox": "Nivarox", "spring_steel": "spring alloy (Nivaflex type)", "gilt_spring": "spring alloy, gilt"}
# where the visitor stands gets the fine mesh: (chord error mm, largest angle rad). A round edge that catches light gets 0.15 rad, 42 sides.
ROUND = (.010, .15)
FINE = {"pallet_stone_entry": (.0002, .15), "pallet_stone_exit": (.0002, .15), "impulse_jewel": (.0003, .15), "roller_table": (.0010, .15), "escape_wheel": (.0010, .25), "pallet_fork": (.0010, .22), "hairspring": (.0025, .30),
        "balance_staff": (.0020, .26), "balance_wheel": (.006, .12), "main_plate": (.02, .34), "barrel_bridge": (.02, .16), "train_bridge": (.02, .16), "balance_cock": (.02, .16), "pallet_bridge": (.015, .22),
        "escape_pinion": (.0015, .5), "centre_wheel": (.010, .8), "third_wheel": (.012, 1.1), "fourth_wheel": (.012, 1.1), "ratchet_wheel": (.012, .8), "crown_wheel": (.012, .8), "centre_pinion": (.010, .7), "third_pinion": (.006, .8), "fourth_pinion": (.006, .8),
        # seen only when the watch is opened, or not at all
        "barrel": (.03, 1.6), "mainspring": (.05, .6), "minute_wheel": (.03, 1.6), "hour_wheel": (.03, 1.6), "setting_wheel_1": (.02, 1.6), "setting_wheel_2": (.02, 1.6), "cannon_pinion": (.02, .9), "crown": (.03, .5), "winding_pinion": (.02, .8), "sliding_pinion": (.02, .8)}
HIDDEN = (.02, .5)
SEEN = ("screw_", "jewel_", "shock_block_upper", "shock_setting_upper", "incabloc_spring", "regulator", "stud_holder", "click", "winding_stem")


def fineness(id):
    if id in FINE: return FINE[id]
    if id in ("screw_jumper", "jewel_balance_hole_lower", "jewel_balance_hole_upper"): return HIDDEN
    return ROUND if id.startswith(SEEN) else HIDDEN


# how far a surface may move when triangles are taken out again (mm)
NEAR = {"pallet_stone_entry", "pallet_stone_exit", "impulse_jewel", "roller_table", "escape_wheel", "pallet_fork", "balance_staff", "escape_pinion", "guard_pin", "pallet_arbor"}


def slack(id):
    if id in NEAR: return .0004
    if id == "hairspring": return .006      # the page draws its own from the physics; this one is for the other readers
    if id in ("main_plate", "barrel_bridge", "train_bridge", "balance_cock", "balance_wheel", "pallet_bridge"): return .0045
    if fineness(id) == ROUND: return .0015
    return .006 if id in ("centre_wheel", "third_wheel", "fourth_wheel", "ratchet_wheel", "crown_wheel") else .010


def lighten(parts):
    """cad/lighten.mjs, with the meshoptimizer the page already uses. Without node or npm install the file is only bigger, not wrong."""
    import subprocess
    d = ROOT / "build" / "tmp" / "light"; d.mkdir(parents=True, exist_ok=True); jobs, raw, off = [], [], 0
    for id, (V, N, T) in parts.items():
        c = V.mean(0); j = {"id": id, "nv": len(V), "nt": len(T), "err": slack(id), "turn": .15}
        for k, a, t in (("v", V - c, "<f4"), ("n", N, "<f4"), ("t", T, "<u4")): r = a.astype(t).tobytes(); j[k] = off; off += len(r); raw.append(r)
        jobs.append(j)
    (d / "in.bin").write_bytes(b"".join(raw)); (d / "jobs.json").write_text(json.dumps(jobs))
    try: subprocess.run(["node", str(HERE / "lighten.mjs"), str(d)], check=True, capture_output=True, text=True)
    except (OSError, subprocess.CalledProcessError) as e:
        print("  ! triangles not taken out (needs node, and npm install in page/): " + str(getattr(e, "stderr", e))[:200]); return False
    t = np.frombuffer((d / "out.bin").read_bytes(), "<u4")
    for o in json.loads((d / "out.json").read_text()): V, N, _ = parts[o["id"]]; parts[o["id"]] = (V, N, t[o["at"]:o["at"] + o["count"]].reshape(-1, 3).astype(np.uint32))
    return True


def work(job, w):
    """Beside the others: the mesh of a part, or a file for somebody else's tools."""
    if job[0] != "mesh":
        import export; return export.write(job, w)
    return mesh(w.parts[job[1]]["solid"], *fineness(job[1]))


def meshes(w, others=()):
    """{part: (V, N, T)}, kept by solid and fineness. The other jobs run in the same go, the longest first."""
    code = cache.digest([inspect.getsource(mesh), (HERE / "lighten.mjs").read_text()]); f = {i: ROOT / "build" / "tmp" / "mesh" / f"{cache.digest([code, p['hash'], fineness(i), slack(i)])}.npz" for i, p in w.parts.items()}
    new, rows = {}, []; f_ = [("mesh", i) for i in f if not f[i].exists()]
    for job, r in cache.side_by_side(work, [*others[:1], *f_, *others[1:]], w):
        if job[0] == "mesh": new[job[1]] = r
        else: rows.append((job, r))
    if new:
        new = {i: new[i] for i in f if i in new}; light = lighten(new); d = ROOT / "build" / "tmp" / "mesh"; d.mkdir(parents=True, exist_ok=True)
        for i, (V, N, T) in new.items():
            if light: np.savez(d / f"{os.getpid()}.npz", V=V, N=N, T=T); (d / f"{os.getpid()}.npz").replace(f[i])
        for old in sorted(d.glob("*.npz"), key=lambda q: -q.stat().st_mtime)[600:]: old.unlink(missing_ok=True)
    def get(i):
        if i in new: return new[i]
        os.utime(f[i])
        with np.load(f[i]) as z: return z["V"], z["N"], z["T"]
    return {i: get(i) for i in w.parts}, rows


def write_parts(parts):
    """parts.csv: the measured parts are written here. Rows and columns that crew/parts_list.py added for the rest of the machine stay as they are."""
    f = ROOT / "parts.csv"; end = "\r\n" if f.exists() and b"\r\n" in f.read_bytes() else "\n"; old = list(csv.DictReader(open(f))) if f.exists() else []; cols = ["id", "name", "count", "moving_group", "material", "finish", "process", "located_by", "held_by", "axis_x_mm", "axis_y_mm", "axis_z_mm", "axis_dir", "volume_mm3"]
    had = {r["id"]: r for r in old}; more = [c for c in (old[0] if old else {}) if c not in cols]; rows = []
    for p in parts.values():
        r = dict(zip(cols, [p["id"], p["name"], had.get(p["id"], {}).get("count", 1), p["group"], WORDS[p["material"]], p["finish"], p["process"], p["locates"], p["holds"], *(round(float(v), 4) for v in p["origin"]), " ".join(str(v) for v in p["axis_dir"]), f"{p['solid'].volume:.5f}"]))
        rows.append(r | {c: had.get(p["id"], {}).get(c, "") for c in more})
    with open(f, "w", newline="") as g: w = csv.DictWriter(g, cols + more, lineterminator=end); w.writeheader(); w.writerows(rows + ([r for r in old if r["id"] not in parts] if "subsystem" in more else []))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--only", default=""); ap.add_argument("--ship", action="store_true", help="also write cad/warm.zip, the solids a fresh clone starts from"); a = ap.parse_args()
    t0 = time.time(); took = lambda what: print(f"  {time.time()-t0:5.0f} s  {what}", flush=True); (ROOT / "build").mkdir(exist_ok=True)
    LY.write(); geom = json.loads((ROOT / "build" / "geometry.json").read_text())
    if "escapement" not in geom: sys.exit("cad/build.py: build/geometry.json has no escapement. Run python -m watch.escapement_geometry first")
    if a.ship and WP.file_overrides(): sys.exit("cad/build.py: --ship is for the published watch, and build/overrides.json changes it. Run python make.py --reset first")
    w = Watch(geom=geom); parts = w.all(); took(f"{len(parts)} parts")
    files = cache.Table("exports"); todo = [] if a.only == "glb" else export.jobs(w, files)
    M, rows = meshes(w, todo); [files.set(str(j[2].relative_to(ROOT)), r) for j, r in rows]
    if a.only != "glb": files.save()
    took(f"meshes, and {len(todo)} STEP, DXF and STL files that had changed")
    out = [dict(id=i, V=M[i][0], N=M[i][1], T=M[i][2], origin=p["origin"], material=p["material"], extras={"name": p["name"], "group": p["group"], "axis": list(p["axis_dir"])}) for i, p in parts.items()]
    size = write_glb(ROOT / "build" / "movement.glb", out, MATERIALS, {"units": "mm", "frame": "CONTRIBUTING.md: z out of the back, crown at +x", "seconds_per_turn": w.lay["seconds_per_turn"], "turns": w.lay["turns"]})
    print(f"movement.glb {size/1e6:.2f} MB, {sum(p['tris'] for p in out)} triangles, {len(out)} nodes; most in", ", ".join(f"{p['id']} {p['tris']}" for p in sorted(out, key=lambda p: -p["tris"])[:6]))
    write_parts(parts)
    weigh.main(w); took("weighed")
    if a.ship:
        import check_fits
        fits = cache.Table("fits"); bad = check_fits.main(w, fits); files = cache.Table("exports"); export.jobs(w, files)
        if bad: sys.exit("cad/build.py: parts clash, nothing shipped")
        print(f"cad/warm.zip {cache.ship(w.units, (fits, files))/1e6:.2f} MB")
    print(f"done in {time.time()-t0:.0f} s, {len(kit.WARN)} bevels refused")


if __name__ == "__main__":
    try:
        main()
    except (LY.CannotBeMade, LY.G.CannotMesh) as e:
        sys.exit(f"cad/build.py: this watch cannot be made: {e}")
