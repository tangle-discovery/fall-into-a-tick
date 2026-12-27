"""Natural modes of main plate, bridges and balance cock, alone, clamped, and screwed together: the way from the jewels to the crown.

    . ~/shop/env.sh; python analysis/fe/plates.py [plate|cock|pallet_bridge|barrel_bridge|train_bridge ...]     finite elements, writes analysis/fe/out/<part>.json
    python analysis/fe/plates.py movement        joins the free modes of the five parts at their screws and pins, 1 s, writes out/movement.json

Movement frame. The assembly is a sum of free modes held together by stiff springs where a screw presses a bridge on the plate and where a steady pin stands.
"""
import json, math, sys, time
import numpy as np
from pathlib import Path

HERE = Path(__file__).resolve().parent; INFO = json.loads((HERE / "solids.json").read_text()); A = INFO["arbors"]; Z = INFO["z"]; OUT = HERE / "out"
JEWELS = {"main_plate": ("escape", "pallet", "balance", "fourth", "third"), "train_bridge": ("escape", "fourth", "third"), "pallet_bridge": ("pallet",), "balance_cock": ("balance",), "barrel_bridge": ("centre",)}
SHOCK_MASS = 45e-9   # tonne: shock setting, regulator and stud holder that ride on the cock. ASSUMED +/- 15 mg
FOOT = {"barrel_bridge": 0., "train_bridge": 0., "balance_cock": 0., "pallet_bridge": Z["pallet_bridge_seat"]}
SCREWS = {**INFO["bridge_screws"], "pallet_bridge": INFO["pb_screws"], "balance_cock": [INFO["cock_screw"]]}; PINS = {**INFO["pins"], "pallet_bridge": INFO["pb_pins"]}
PARTS = {"plate": ("main_plate", (2.6, 1.9, 1.4), 66), "cock": ("balance_cock", (1.5, .9, .6), 26), "pallet_bridge": ("pallet_bridge", (.8, .5, .32), 26), "barrel_bridge": ("barrel_bridge", (1.6,), 46), "train_bridge": ("train_bridge", (1.6,), 46)}


def hold(f):
    """Names jewel holes, the bore of the stem, screw seats and pin holes, feet of the bridges."""
    c, (lo, hi), p = f.center, f.bounding_box, f.name; dx, dy, dz = hi.x - lo.x, hi.y - lo.y, hi.z - lo.z; near = lambda qs: any(math.hypot(c.x - q[0], c.y - q[1]) < .02 for q in qs)
    if p == "main_plate" and abs(c.y) < .8 and abs(dy - 1.42) < .03 and c.x > 9: return ("stem",)
    if dx < 2.6 and abs(dx - dy) < .05 * dx and dz > .1:
        for n in JEWELS.get(p, ()):
            if near([A[n]]): return (f"{p}@{n}",)
        if near(SCREWS.get(p, ())): return (f"{p}@screw",)
        if near(PINS.get(p, ())): return (f"{p}@pin",)
    if p in FOOT and dz < 1e-3 and abs(c.z - FOOT[p]) < 1e-3: return (f"{p}@foot",)


def joints():
    """Where bridge and plate are pressed together: eight points 1.5 mm from the axis of each screw. Where they are pinned: one point a pin."""
    J = []
    for b, z in FOOT.items():
        for q in SCREWS[b]: J += [(b, "screw", (q[0] + 1.5 * math.cos(t), q[1] + 1.5 * math.sin(t)), z) for t in np.arange(8) * math.pi / 4]
        for q in PINS[b]: J += [(b, "pin", (q[0] + .7, q[1]), z)]
    return J


def rim(): return [(18.2 * math.cos(t), 18.2 * math.sin(t), -Z["plate_thickness"] + .2) for t in np.arange(24) * math.pi / 12 + .06]


def solve(name, coarse=False):
    from fe import Body, mesh_gmsh
    part, hs, n = PARTS[name]; out = {"part": part, "runs": []}
    for h in hs[:1] if coarse else hs:
        t = time.time(); m = mesh_gmsh(part, INFO, hold, h, max(.15, h / 7), 8 if h == hs[0] else 12, None if coarse else f"{part}_{h}"); names = sorted({b for b in m.GetBoundaries() if "@" in b or b == "stem"}); last = h == hs[-1] or coarse
        for sup, fixed in {"free": "", **({"held at screws and pins": f"{part}@screw|{part}@pin", "held at the whole foot": f"{part}@foot"} if part in ("balance_cock", "pallet_bridge") else {})}.items():
            B = Body(m, fixed=fixed, extra_mass={"balance_cock@balance": SHOCK_MASS} if part == "balance_cock" else None); f = B.modes(n if last and not fixed else 16)
            row = {"h_mm": h, "support": sup, "elements": m.ne, "unknowns": B.ndof, "mass_mg": B.mass() * 1e9, "f_Hz": [round(v, 1) for v in f]}; out["runs"].append(row)
            print(f"{name} h={h} {sup:24s} {B.ndof:7d} unknowns {time.time() - t:5.0f} s  " + " ".join(f"{v:.0f}" for v in f[:16]), flush=True)
            if last and not fixed:
                shapes = [B.shape(i) for i in range(n)]; row["dir"] = [[round(v, 3) for v in B.directions(u)] for u in shapes]; row["at"] = {b: [B.mean(u, b).round(3).tolist() for u in shapes] for b in names}; row["joints"] = {}
                pts = {f"{i}": (*q, z + (.03 if b == part else -.03)) for i, (b, k, q, z) in enumerate(joints()) if part in (b, "main_plate")}
                if part == "main_plate": pts.update({f"rim{i}": q for i, q in enumerate(rim())}); pts["bank"] = bank()
                for k, p in pts.items():
                    try: row["joints"][k] = [B.at(u, p, .06).round(3).tolist() for u in shapes]
                    except RuntimeError: pass
        if not coarse: OUT.mkdir(exist_ok=True); (OUT / f"{name}.json").write_text(json.dumps(out, separators=(",", ":")) + "\n")
    return out


def bank():
    """The wall the lever leans on, in the plate, movement frame: the nearest solid to the engine's point of contact."""
    G = json.loads((HERE.parents[1] / "build/geometry.json").read_text())["escapement"]; f = INFO["frame"]; a = math.radians(f["angle_deg"]); p = G["bankings"]["left"]["contact"]; d = 2.9 / math.hypot(*p)      # the pocket the lever swings in is cut 2.9 wide round this line
    q = (p[0] * 1, p[1] * d); return (f["origin"][0] + math.cos(a) * q[0] - math.sin(a) * q[1], f["origin"][1] + math.sin(a) * q[0] + math.cos(a) * q[1], f["escape_plane_z"] - .5)


def assembly(grip=None, k=1e5, share=1.0):
    """Free modes of all five parts, tied by k N/mm at every joint; grip: N/mm to the ground at 24 points round the edge, a case. share: part of the modes kept, to see what leaving them out costs."""
    D = {}
    for name, (part, _, _) in PARTS.items():
        r = [r for r in json.loads((OUT / f"{name}.json").read_text())["runs"] if "joints" in r][0]; n = int(len(r["f_Hz"]) * share); D[part] = dict(w2=(2 * math.pi * np.array(r["f_Hz"][:n])) ** 2, at={q: np.array(v)[:n] for q, v in r["at"].items()}, j={q: np.array(v)[:n] for q, v in r["joints"].items()}, n=n)
    off, N = {}, 0
    for p in D: off[p] = N; N += D[p]["n"]
    K = np.diag(np.concatenate([D[p]["w2"] for p in D])); tied = 0
    for i, (b, kind, _, _) in enumerate(joints()):
        if str(i) not in D[b]["j"] or str(i) not in D["main_plate"]["j"]: continue
        u, v = D[b]["j"][str(i)], D["main_plate"]["j"][str(i)]; tied += 1
        for a in range(3 if kind == "screw" else 2): r = np.zeros(N); r[off[b]:off[b] + len(u)] = u[:, a]; r[:len(v)] -= v[:, a]; K += k * np.outer(r, r)
    if grip:
        for q, v in D["main_plate"]["j"].items():
            if q.startswith("rim"):
                for a in range(3): r = np.zeros(N); r[:len(v)] = v[:, a]; K += grip * np.outer(r, r)
    w2, X = np.linalg.eigh(K); f = np.sqrt(np.maximum(w2, 0)) / 2 / math.pi
    at = {q: X[off[p]:off[p] + D[p]["n"]].T @ v for p in D for q, v in D[p]["at"].items()}; at["bank"] = X[:D["main_plate"]["n"]].T @ D["main_plate"]["j"]["bank"] if "bank" in D["main_plate"]["j"] else at["main_plate@pallet"]
    return f, at, tied


def movement():
    out = {"tied_points": 0, "cases": {}}
    for name, a in {"free": {}, "free, half of the modes": {"share": .5}, "free, joints 10 times softer": {"k": 1e4}, "edge gripped by a case": {"grip": 3e3}}.items():
        f, at, t = assembly(**a); out["tied_points"] = t; keep = f < 45e3; out["cases"][name] = {"f_Hz": f[keep].round(1).tolist(), **({"at": {q: v[keep].round(3).tolist() for q, v in at.items()}} if not a or "grip" in a else {})}
        print(f"movement {name:30s} " + " ".join(f"{v:.0f}" for v in f[:22]))
    (OUT / "movement.json").write_text(json.dumps(out, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    for q in [q for q in sys.argv[1:] if not q.startswith("--")] or [*PARTS, "movement"]: movement() if q == "movement" else solve(q, "--coarse" in sys.argv)
