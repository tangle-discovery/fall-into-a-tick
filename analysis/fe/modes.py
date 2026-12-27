"""Natural modes of the parts that ring, free and mounted, on three meshes, with a hand sum beside each.

    . ~/shop/env.sh; python analysis/fe/modes.py [part ...] [--coarse]      writes analysis/fe/out/<part>.json and mesh/<part>_<h>.vol.gz
"""
import json, math, sys, time
from fe import *

INFO = json.loads((HERE / "solids.json").read_text()); G = json.loads((ROOT / "build/geometry.json").read_text())["escapement"]; P = json.loads((ROOT / "build/params.json").read_text())
AT = {"fork": (0, 0), "escape": tuple(G["C_ep"]), "balance": tuple(G["C_pb"])}; C_PB = G["C_pb"][1]


def line_contact(d, L, E1, n1, E2, n2, F=5e-3):
    """N/mm for a pivot of diameter d lying along L of its hole (play 0.01 mm), secant at F newton. Half width by Hertz, approach after Johnson, Contact Mechanics, eq. 5.58 (flat side taken d deep)."""
    Es = 1 / ((1 - n1 ** 2) / E1 + (1 - n2 ** 2) / E2); R = d / 2 * (d / 2 + .005) / .005; p = F / L; a = math.sqrt(4 * p * R / math.pi / Es)
    return F / (p / math.pi * sum((1 - n * n) / E * (2 * math.log(2 * d / a) - n / (1 - n)) for E, n in ((E1, n1), (E2, n2))))


def pivots(at, r, holes):
    """Names the two pivot cylinders: faces on the axis, straight, longer than wide."""
    def hold(f):
        c, b = f.center, f.bounding_box; lo, hi = b
        if math.hypot(c.x - at[0], c.y - at[1]) < 1e-3 and hi.x - lo.x < 2.4 * r and hi.z - lo.z > .10 and abs(f.mass - math.pi * (hi.x - lo.x) * (hi.z - lo.z)) < .02 * f.mass and (c.z < holes[0] or c.z > holes[1]): return ("pivot_low" if c.z < 0 else "pivot_up", r)
    return hold


PARTS = {   # name: (solids, arbor, pivot radius, heights between which nothing is a pivot, three meshes as size, grading, curvature, number of modes)
    "fork": (["fork", "stone_entry", "stone_exit", "guard_pin", "pallet_arbor"], "fork", .055, (-.45, .3), ((.20, .35, 1.5), (.11, .35, 1.5), (.07, .35, 1.5)), 20),
    "escape": (["escape_wheel", "escape_pinion"], "escape", .079, (-.6, 2.0), ((.20, .5, 1.0), (.16, .35, 1.2), (.11, .3, 1.8)), 34),
    "balance": (["balance_wheel", "balance_staff", "roller_table", "impulse_jewel"], "balance", .055, (-.5, 1.4), ((.70, .35, 1.5), (.40, .3, 2.0), (.22, .3, 2.0)), 30),
}


def run(name, coarse=False):
    solids, arbor, r, gap, hs, n = PARTS[name]; geo = glued(load(solids, INFO), pivots(AT[arbor], r, gap)); out = {"solids": solids, "materials_E_nu_rho": {INFO["parts"][s]["material"]: MAT[INFO["parts"][s]["material"]] for s in solids}, "runs": []}
    K = line_contact(2 * r, .14, *MAT["steel"][:2], *MAT["ruby"][:2]); out["pivot_stiffness_N_per_mm"] = K
    for h, grade, curv in hs[:1] if coarse else hs:
        t = time.time(); m = mesh_of(geo, h, None if coarse else f"{name}_{h}", grade, curv)
        for support, k in (("free", 0), ("held", K), *((("held, spring x 0.1", K / 10), ("held, spring x 10", K * 10)) if h == hs[0][0] else ())):
            B = Body(m, {"pivot_low": (k, AT[arbor]), "pivot_up": (k, AT[arbor])}); f = B.modes(n); row = {"h_mm": h, "support": support, "elements": m.ne, "unknowns": B.ndof, "mass_mg": B.mass() * 1e9, "f_Hz": [round(v, 1) for v in f]}
            if support in ("free", "held") and h == (hs[0] if coarse else hs[-1])[0]:
                row["shapes"] = []
                for i in range(n):
                    u = B.shape(i); c = {"f": round(f[i], 1), "dir": [round(v, 3) for v in B.directions(u)], "pivot_low": B.mean(u, "pivot_low").tolist(), "pivot_up": B.mean(u, "pivot_up").tolist(), "points": {q: [round(v, 2) for v in B.at(u, p)] for q, p in POINTS[name].items()}}
                    if k: c.update(push_low=B.push(u, "pivot_low").tolist(), push_up=B.push(u, "pivot_up").tolist())
                    row["shapes"].append(c)
            out["runs"].append(row); print(f"{name} h={h} {support:20s} {B.ndof:7d} unknowns {time.time() - t:5.0f} s  " + " ".join(f"{v:.0f}" for v in f[:14]), flush=True)
    if not coarse: OUT.mkdir(exist_ok=True); (OUT / f"{name}.json").write_text(json.dumps(out, indent=None, separators=(",", ":")) + "\n")
    return out


def rot(a, p, c=(0, 0)): return (c[0] + math.cos(a) * (p[0] - c[0]) - math.sin(a) * (p[1] - c[1]), c[1] + math.sin(a) * (p[0] - c[0]) + math.cos(a) * (p[1] - c[1]))


# ---- where the engine's blows land, in the frame of each part (sound.py reads the shapes there)
def points():
    s = G["stones"]; w = G["escape_wheel"]; toe, heel = w["toe"], w["heel"]; J = G["impulse_jewel"]; c = AT["escape"]; bank = G["bankings"]["left"]
    F = {"notch_right": (.2515 + .01, 3.95, 0), "notch_left": (-.2515 - .01, 3.95, 0), "notch_right_in": (.2515 + .01, 3.85, 0), "horn": (.5, 4.17, 0), "outer_right": (.503, 3.93, 0), "outer_left": (-.503, 3.93, 0), "bank_right": (*rot(bank["phi"], (-bank["contact"][0], bank["contact"][1])), 0), "bank_left": (*[v for v in rot(-bank["phi"], bank["contact"])], 0), "guard": (0, 4.35, -.22)}
    for n in ("entry", "exit"):
        a, b = np.array(s[n]["locking_corner"]), np.array(s[n]["letoff_corner"]); d = np.array(s[n]["locking_face"][1]) - a; d /= np.linalg.norm(d); i = (b - a) / np.linalg.norm(b - a)
        F[f"{n}_lock"] = (*(a + d * .06 + i * .01), 0); F[f"{n}_impulse"] = (*(a + i * .06 + d * .01), 0); F[f"{n}_letoff"] = (*(b - i * .02 + d * .01), 0)
    W = {}
    for k in range(w["teeth"]):
        q = lambda p: (*rot(2 * math.pi * k / w["teeth"], (p[0], p[1] + c[1]), c), 0); W[f"toe_{k}"] = q((toe[0] - .02, toe[1] - .02)); W[f"plane_{k}"] = q(((toe[0] + heel[0]) / 2, (toe[1] + heel[1]) / 2 - .02))
    y = C_PB - J["centre_radius"]; Bp = {"jewel_right": (J["round_radius"] - .01, y, 0), "jewel_left": (-J["round_radius"] + .01, y, 0), "jewel_back": (0, C_PB - J["outer_radius"] + .06, 0)}
    return {"fork": F, "escape": W, "balance": Bp}


POINTS = points()
if __name__ == "__main__":
    a = [q for q in sys.argv[1:] if not q.startswith("--")] or list(PARTS)
    for q in a: run(q, "--coarse" in sys.argv)
