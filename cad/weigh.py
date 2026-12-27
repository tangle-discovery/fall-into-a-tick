#!/usr/bin/env python3
"""Weigh every solid and turn it about its own axis: build/mass.json. Volume and second moments come from the kernel, density from movement.yaml.

    python cad/weigh.py

Inertia is in mg cm2 about the part's own axis (the node axis in the GLB). Groups are what turns together. Where somebody weighed a real one,
the difference is printed: it is a check on the drawing. One thing is fitted: the
width of the balance rim, solved so that the balance has the published inertia. Its weight is not fitted, nor is anything else.
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT)]
GROUPS = {"balance": (["balance_wheel", "balance_staff", "roller_table", "impulse_jewel", "collet"], "balance", "without hairspring"), "lever": (["pallet_fork", "pallet_stone_entry", "pallet_stone_exit", "guard_pin", "pallet_arbor"], "pallet", ""),
          "escape": (["escape_wheel", "escape_pinion"], "escape", ""), "fourth": (["fourth_wheel", "fourth_pinion"], "fourth", "without a seconds hand"), "third": (["third_wheel", "third_pinion"], "third", ""),
          "centre": (["centre_wheel", "centre_pinion", "cannon_pinion"], "centre", "without a minute hand"), "barrel": (["barrel", "barrel_cover"], "barrel", "drum and cover, spring and arbor apart"), "hairspring": (["hairspring"], "balance", "")}


def props(w, i, at=None, d=None):
    from parts import weigh
    p = w.parts[i]; o = at or p["origin"]; return weigh(p["solid"], w.P["materials"][p["material"]], o, d or p["axis_dir"], o[2] if len(o) > 2 else 0.0)


def groups(w):
    out = {}
    for g, (ids, arbor, note) in GROUPS.items():
        q = [props(w, i, w.at[arbor], (0, 0, 1)) for i in ids]; m = sum(x[0] for x in q); c = [sum(x[0] * x[2][j] for x in q) / m for j in range(3)]
        out[g] = {"parts": ids, "mass_mg": round(m, 4), "inertia_mg_cm2": round(sum(x[1] for x in q), 5), "off_axis_um": [round((c[j] - w.at[arbor][j]) * 1000, 2) for j in (0, 1)], "note": note}
    return out


def main(w=None):
    from parts import Watch
    w = w or Watch(geom=json.loads((ROOT / "build" / "geometry.json").read_text())); parts = w.parts or w.all(); rho = w.P["materials"]
    out = {"about": __doc__.split("\n\n")[2].replace("\n", " "), "parts": {}, "groups": {}}
    for i, p in parts.items():
        m, I, c = props(w, i); out["parts"][i] = {"mass_mg": round(m, 5), "inertia_mg_cm2": round(I, 6), "centre_mm": [round(v, 5) for v in c], "density_g_cm3": rho[p["material"]]}
    out["groups"] = groups(w)
    G, B, T = out["groups"], w.P["balance"], "Naperkoski 2022, validation/outside/thesis_6497.csv"
    out["against"] = [dict(what=n, drawn=round(a, 3), other=b, off_percent=round(100 * (a / b - 1), 1), source=s) for n, a, b, s in (
        ("balance, mass in mg", G["balance"]["mass_mg"], 199.0, "weighed, +/-0.2: " + T), ("pallet fork, mass in mg", G["lever"]["mass_mg"], 14.2, "weighed, +/-0.2: " + T), ("escape wheel with pinion, mass in mg", G["escape"]["mass_mg"], 20.1, "weighed, +/-0.2: " + T),
        ("balance, inertia in mg cm2", G["balance"]["inertia_mg_cm2"], B["inertia"], "published, 1981 sheet: movement.yaml balance.inertia"),
        ("pallet fork, inertia in mg cm2", G["lever"]["inertia_mg_cm2"], 0.51, "not measured, from the author's own drawing: " + T), ("escape wheel, inertia in mg cm2", G["escape"]["inertia_mg_cm2"], 0.77, "not measured, from the author's own drawing: " + T))]
    out["total_g"] = round(sum(p["mass_mg"] for p in out["parts"].values()) / 1000, 4)
    (ROOT / "build" / "mass.json").write_text(json.dumps(out, indent=1))
    for g, v in G.items(): print(f"{g:11s} {v['mass_mg']:9.3f} mg  {v['inertia_mg_cm2']:10.4f} mg cm2   centre off axis {v['off_axis_um']} um")
    for a in out["against"]: print(f"   {a['what']:38s} drawn {a['drawn']:8.3f}   other {a['other']:7.2f}   {a['off_percent']:+.1f} %")
    print(f"whole movement {out['total_g']:.2f} g")


if __name__ == "__main__":
    main()
