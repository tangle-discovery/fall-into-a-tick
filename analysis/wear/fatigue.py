"""Mainspring at full wind, balance pivots in a fall, click spring. Hand sums in code, numpy only.

    . ~/shop/env.sh; python -m analysis.wear.fatigue        under 10 s; writes analysis/wear/fatigue.json
"""
import json, math, subprocess
import numpy as np
from analysis.train.mesh import ROOT, claims
from watch.params import load


def coils(n):
    return json.loads(subprocess.run(["node", str(ROOT / "analysis/wear/coils.mjs"), str(n)], capture_output=True, text=True, timeout=60, check=True).stdout)


def mainspring(P):
    M = P["mainspring"]; b, h = M["width"], M["thickness"]; c = coils(220); fine = coils(880)
    T = c["torque_full"]; el = 6 * T / (b * h * h); a = M["arbor_core_diameter"] / 2 + h / 2
    # one number exists: a Nivaflex spring broke after 1269 windings between 10 and 90 percent (EP 2447387 A1). Carried over by strain range with a
    # power between 1/0.6 (ductile, Coffin and Manson) and 1/0.1 (elastic, Basquin); both powers are textbook values.
    n = {k: sorted(1269 * (c["test"]["range"] / c[k]["range"]) ** q for q in (1 / 0.6, 1 / 0.1)) for k in ("daily", "full")}
    return {"torque_full_Nmm": T, "stress_if_elastic_MPa": el, "stress_if_all_yielded_MPa": el * 2 / 3, "tightest_strain_computed": c["full"]["tightest"], "tightest_strain_by_hand": h / 2 / a, "strain_range_daily_winding": c["daily"]["range"],
            "strain_range_from_run_down": c["full"]["range"], "strain_range_in_the_published_test": c["test"]["range"], "windings_to_break_daily": n["daily"], "windings_to_break_from_run_down": n["full"], "winds_in_40_years": 14600,
            "strain_ranges_with_4_times_the_pieces": {k: fine[k]["range"] for k in ("daily", "full", "test")}}


def staff(P):
    """Bending of a balance pivot when the watch is stopped sideways, and the dent in its end when it lands flat. Static: the balance is a weight of so many g."""
    m = P["balance"]["mass"] * 1e-6; d = P["balance"]["pivot_diameter"] * 1e-3; g = 9.81; arm = 0.12e-3; H = 700 * g * 1e6; sy = H / 3; Z = math.pi * d ** 3 / 32      # arm to the foot of the pivot 0.12 mm, 700 HV: ASSUMED
    out = {"mass_mg": m * 1e6, "yield_MPa": sy / 1e6}; spring = 0.035 * g                                                                              # 35 grams, incabloc.ch
    dent = lambda F: max(P["balance"].get("end_flat_radius", 0.012), 1e3 * math.sqrt(F / (math.pi * H)))                                                 # mm: the flat grows until the steel's hardness carries the push
    for name, a in (("ISO 1413 hammer", 3100), ("one metre, Incabloc's figure", 5000)):
        F = m * a * g / 2; out[name] = {"g": a, "push_on_each_pivot_N": F, "bending_bare_MPa": F * arm / Z / 1e6, "bending_with_setting_MPa": min(F, spring) * arm / Z / 1e6, "flat_after_landing_on_its_end_bare_mm": dent(2 * F), "with_setting_mm": dent(spring)}
    out["setting_lifts_at_g"] = 2 * spring / (m * g); out["bare_pivot_yields_at_g"] = 2 * sy * Z / arm / (m * g); out["the_same_for_a_foot_at_0.16_and_0.09_mm"] = [2 * sy * Z / l / (m * g) for l in (0.16e-3, 0.09e-3)]
    out["speed_given_by_3100g_for_0.35ms_m_per_s"] = 3100 * g * 2 / math.pi * 0.35e-3; out["speed_of_the_hammer_m_per_s"] = math.sqrt(2 * g * 1.0)
    return out


def click(P):
    """The click spring is a ring of strip 0.20 x 0.20 round the click screw, read on ETA's drawing (cad/measured/outlines.json). One leg stands in the bridge, the click pushes the other."""
    o = json.loads((ROOT / "cad/measured/outlines.json").read_text())["parts"]["click_spring"]["loops"][0]["pts"]; pts = np.array([q[-2:] for q in o]); c = np.array(P["layout"]["click"]); r = np.linalg.norm(pts - c, axis=1)
    area = 0.5 * abs(np.dot(pts[:, 0], np.roll(pts[:, 1], 1)) - np.dot(pts[:, 1], np.roll(pts[:, 0], 1))); t = 0.20; L = area / t
    lift = 0.45; arm = 1.8; turn = lift / arm                                              # mm the click climbs a ratchet tooth, at the arm of its beak. ASSUMED from tooth height 0.58
    dk = turn / L; swing = 210e3 * dk * t / 2; pre = 0.5 * swing; n = 24 / (P["train"]["barrel"] / P["train"]["centre_pinion"]) * P["train"]["ratchet_wheel"] * 365.25
    strong = 2500                                                                          # MPa, hard spring steel or cobalt alloy strip; stands 0.4 of it to and fro for ever. ASSUMED
    use = lambda k: (k * swing / 2) / (0.4 * strong) + k * (pre + swing / 2) / strong           # Goodman: 1 is the edge of what it stands for ever
    I = t ** 4 / 12; torque = 210e3 * I * dk
    return {"strip_mm": t, "active_length_mm": L, "mean_radius_mm": float(r.mean()), "click_turns_rad": turn, "stress_swing_MPa": swing, "stress_swing_at_twice_bent_place_MPa": 2 * swing, "top_stress_with_preload_MPa": 2 * (swing + pre), "share_of_endless_life_even_bending_and_at_the_worst_place": [use(1), use(2)], "push_at_the_beak_N": 1.5 * torque / arm, "clicks_per_year": n, "clicks_in_40_years": 40 * n}


if __name__ == "__main__":
    P = load(use_file=False); out = {"mainspring": mainspring(P), "balance_pivots": staff(P), "click_spring": click(P)}
    (ROOT / "analysis/wear/fatigue.json").write_text(json.dumps(out, indent=1) + "\n"); print(json.dumps(out, indent=1))
    m, b, c = out["mainspring"], out["balance_pivots"], out["click_spring"]
    claims("analysis/wear/README.md", [("full wind, MPa", m["stress_if_all_yielded_MPa"], 1925, 15), ("strain range of a run down", 100 * m["strain_range_from_run_down"], 1.48, 0.02), ("bare pivot, MPa", b["ISO 1413 hammer"]["bending_bare_MPa"], 2780, 20), ("with the setting, MPa", b["ISO 1413 hammer"]["bending_with_setting_MPa"], 315, 3),
        ("setting lifts, g", b["setting_lifts_at_g"], 350, 5), ("click spring, MPa", c["stress_swing_MPa"], 520, 5)])
