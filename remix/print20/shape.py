#!/usr/bin/env python3
"""The watch's escapement at twenty times life size: numbers for the engine and outlines for the CAD.

    python remix/print20/shape.py            writes remix/print20/out/print20.json

movement.yaml + variants/print-20x.yaml go through watch/escapement_geometry.py, the code that draws the watch, in watch millimetres.
Then every length is multiplied by 20. Angles stay. Nothing else scales by itself: mass, inertia, spring, friction, air, beat and
drive are worked out again here from print20.yaml, with the reason beside each.
The shared build/ folder is neither read nor written.
"""
import copy, json, math, sys
from pathlib import Path
import numpy as np, yaml
from shapely.geometry import Polygon

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))
from watch import params as WP, escapement_geometry as EG   # noqa: E402

OUT = HERE / "out"
G0 = 9.80665
LENGTHS = {  # which numbers of geometry.json's escapement are lengths. Anything not named here or in KEEP stops the run
    "C_ep", "C_pb", "outline", "windows", "bore", "toe", "heel", "toe_radius", "heel_radius", "front_root", "tooth_width_mm", "rim_outer",
    "thickness", "locking_corner", "letoff_corner", "locking_face", "impulse_face", "letoff_face", "origin", "locking_radius", "letoff_radius",
    "rest_depth_mm", "arbor_boss_radius", "half_width", "mouth_y", "bottom_y", "first_touch_y", "inner_radius", "inner_centre", "inner", "tip_outer",
    "outer", "nose_centre", "nose_radius", "centre_of_mass", "table_radius", "table_outline", "safety_radius", "safety_outline", "centre", "radius",
    "centre_radius", "round_radius", "flat_offset", "half_chord", "face_radius", "outer_radius", "contact", "wall", "roller_jewel_radius", "lever_length"}
KEEP = {"about", "angles_deg", "teeth", "turns", "normal_plane", "normal_front", "direction", "push_direction", "normal_locking", "normal_impulse",
        "normal_letoff", "embrace_deg", "impulse_face_to_radius_deg", "psi_rest_bank", "draw_at_rest_deg", "tip_polar_deg", "half_angle_deg", "phi", "normal",
        "tooth_width_deg", "mass_mg", "inertia_mg_cm2"}


def times(x, k):
    if isinstance(x, dict):
        return {q: times(v, k) for q, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [times(v, k) for v in x]
    return x * k if isinstance(x, (int, float)) and not isinstance(x, bool) else x


def enlarge(node, k):
    out = {}
    for key, v in node.items():
        if key in LENGTHS:
            out[key] = times(v, k)
        elif key in KEEP:
            out[key] = copy.deepcopy(v)
        elif isinstance(v, dict):
            out[key] = enlarge(v, k)
        else:
            raise KeyError(f"shape.py does not know whether '{key}' is a length. Add it to LENGTHS or KEEP")
    return out


def plain(node):
    return node["v"] if isinstance(node, dict) and "v" in node else {k: plain(v) for k, v in node.items()} if isinstance(node, dict) else node


def numbers():
    return plain(yaml.safe_load((HERE / "print20.yaml").read_text()))


def variant():
    d = yaml.safe_load((ROOT / "variants" / "print-20x.yaml").read_text())
    d.pop("about", None)
    return d


def solid(poly, t, rho):
    """mass kg, polar inertia kg m2 about the origin, centre of mass mm, of a flat part: outline in mm, thickness mm, density g/cm3."""
    A, J, c = EG.second_moment(poly)
    return A * t * rho * 1e-6, J * t * rho * 1e-12, np.array(c)


def build(changes=None, N=None):
    N = N or numbers()
    k = N["scale"]
    P = WP.load({**variant(), **(changes or {})}, use_file=False)
    G1 = EG.build(P)
    rows, measured = EG.check(P, G1)
    x = enlarge(G1["escapement"], k)
    rho = N["plastic"]["density_pla"] * N["plastic"]["fill"]

    # --- weigh the printed parts from the enlarged outlines
    W = x["escape_wheel"]
    wheel = Polygon(W["outline"], [*W["windows"]])
    mw, Jw, _ = solid(wheel, N["wheel"]["thickness"], rho)
    fork = Polygon(x["fork"]["outline"])
    ml, Jl, cl = solid(fork, N["lever"]["thickness"], rho)
    cg = ml * cl
    for s in x["stones"].values():
        m, J, c = solid(Polygon(s["outline"]), N["stone"]["thickness"], N["plastic"]["density_petg"])
        ml, Jl, cg = ml + m, Jl + J, cg + m * c
        s["thickness"] = N["stone"]["thickness"]
    W.update(thickness=N["wheel"]["thickness"], mass_mg=mw * 1e6, inertia_mg_cm2=Jw * 1e10)
    x["fork"].update(thickness=N["lever"]["thickness"], mass_mg=ml * 1e6, inertia_mg_cm2=Jl * 1e10, centre_of_mass=list(cg / ml))

    # --- drive: a weight on a drum on the escape arbor
    d = N["drive"]
    torque = d["weight"] * G0 * d["drum_radius"] * 1e-3          # N m on the drum
    f = P["beat"]["beats_per_hour"] / 7200
    # weights from the drawn solids, once build.py has weighed them: outlines alone miss the hub, screws, rods and drum
    seen = OUT / "parts.json"
    solids = json.loads(seen.read_text())["moving"] if seen.exists() else None
    B = N["balance"]
    I, M = (solids["balance"]["inertia_kg_m2"], solids["balance"]["mass_kg"]) if solids else (B["inertia"], B["mass"])
    if solids:
        W.update(mass_mg=solids["wheel"]["mass_kg"] * 1e6, inertia_mg_cm2=solids["wheel"]["inertia_kg_m2"] * 1e10)
        L = solids["lever"]
        x["fork"].update(mass_mg=L["mass_kg"] * 1e6, inertia_mg_cm2=L["inertia_kg_m2"] * 1e10, centre_of_mass=L["com_mm"])
    params = copy.deepcopy(P)
    params["layout"]["line_of_centres"] = 90                     # our frame is the escapement frame: wheel below, balance above, gravity along -y
    params["train"] = {"escape_wheel": P["train"]["escape_wheel"]}   # no train: every ratio is one
    params["mainspring"] = {"torque_half_turn_let_down_max": torque * 1e3}
    params["balance"] = {"outer_diameter": P["balance"]["outer_diameter"] * k, "inertia": I * 1e10, "mass": M * 1e6, "poise_error": 0.0,
                         "pivot_diameter": 3.0, "jewel_hole_clearance": 0.1, "mu_oiled": 0.0, "mu_dry": 0.0,        # ball bearings: their drag is bearing_torque
                         "rim_width": B["outer_diameter"] / 2 - B["rim_inner_radius"], "rim_height": 12.0, "rim_gap": 20.0, "arms": 3, "arm_height": B["air_arm_height"]}
    params["escapement"]["pallet_pivot_diameter"] = 3.0
    params["escapement"].update(friction_ruby_steel=N["friction"]["stones"], restitution=N["friction"]["restitution"])
    options = dict(mu_jewel=N["friction"]["impulse_pin"], mu_guard=N["friction"]["impulse_pin"], mu_lever_pivot=N["friction"]["ball_bearing"], train_efficiency=d["efficiency"],
                   spring_loss_factor=N["hairspring"]["loss_factor"],
                   bearing_torque=N["balance"]["bearing_torque"] * 1e-3,
                   trainInertia=d["weight"] * (d["drum_radius"] * 1e-3) ** 2 * 1e10)
    return dict(about="Written by remix/print20/shape.py. Lengths in mm at full (printed) size.", scale=k, params=params, geometry={"escapement": x},
                options=options, numbers=N, drum_torque_Nm=torque, weighed="solids of build.py" if solids else "outlines and guesses",
                asked_and_measured_deg=[[a, b, c, round(e, 4)] for a, b, c, e in rows], measured=measured)


if __name__ == "__main__":
    try:
        D = build()
    except EG.CannotBeMade as e:
        sys.exit(f"print20/shape.py: {e}")
    OUT.mkdir(exist_ok=True)
    (OUT / "print20.json").write_text(json.dumps(EG.clean(D), separators=(",", ":")) + "\n")
    x = D["geometry"]["escapement"]
    print(f"escape wheel {2*x['escape_wheel']['heel_radius']:.1f} mm, {x['escape_wheel']['mass_mg']/1e3:.0f} g, {x['escape_wheel']['inertia_mg_cm2']*1e-10:.2e} kg m2")
    print(f"lever with stones {x['fork']['mass_mg']/1e3:.0f} g, {x['fork']['inertia_mg_cm2']*1e-10:.2e} kg m2, centre of mass {np.round(x['fork']['centre_of_mass'],1)} mm")
    print("wrote", OUT / "print20.json")
