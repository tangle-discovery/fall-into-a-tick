"""Sums behind the lines tagged "calculated" in this folder. Standard library only, one second.

    python crew/voice/sums.py        # writes crew/voice/sums.json

Everything is read from build/ and data already in the repository; the few constants that are not are named below."""
import json, math, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]; load = lambda p: json.loads((ROOT / p).read_text())
P, TICK, EFF = load("build/params.json"), load("build/run_tick.json"), load("build/run_efficiency.json")
FAIL = {r["what"]: r for r in load("build/run_failures.json")}
crew = lambda s: load(f"build/crew/{s}.json")
GOLD18, NIVAROX, RUBY, STEEL, OIL, G = 15.5, 8.0, 3.98, 7.85, 0.9, 9.81            # g/cm3; m/s2
PITCH_S035 = 0.09                                                                 # mm a turn, thread S 0.35 (NIHS)
out = {}


def put(name, value, how): out[name] = {"value": float(f"{value:.4g}"), "how": how}


def part(sub, pid):
    d = crew(sub); d = d.get("parts", d); d = d if isinstance(d, dict) else {p.get("id") or p.get("name"): p for p in d}
    return d[pid]


beats = P["beat"]["beats_per_hour"] * 24; swing = EFF[0]["amplitude_deg"]; I = P["balance"]["inertia"]; m_bal = P["balance"]["mass"]
put("beats_a_day", beats, "18000 an hour x 24"); put("beats_a_year", beats * 365, "x 365")
put("escape_wheel_turns_a_day", beats / 30, "30 beats a turn: 15 teeth, each lands on both stones")
put("landings_of_one_tooth_a_day", 2 * beats / 30, "twice a turn")
put("escape_wheel_turns_a_minute", beats / 30 / 1440, "the escape pinion turns with it")
r_rim = P["balance"]["outer_diameter"] / 2
put("rim_path_km_a_day", 2 * math.radians(swing) * r_rim * beats / 1e6, f"two times {swing:.1f} degrees each beat, at the heads of the screws, radius {r_rim} mm")
w = 2 * math.pi * 2.5 * math.radians(swing)
put("rim_speed_km_h", w * r_rim * 3.6e-3, "at the middle of the swing, same radius")
put("rim_pull_g", w * w * r_rim * 1e-3 / G, "outward pull at the rim there, in units of gravity")
put("balance_turns_a_day", 2 * swing / 360 * beats, "both ways added")

ev = TICK["events"]; first = next(e for e in ev if e["kind"] == "jewel_strikes_notch")["t"]; un = next(e for e in ev if e["kind"] == "unlock")["t"]
drop = next(e for e in ev if e["kind"] == "drop")["t"]; lock = next(e for e in ev if e["kind"] == "lock"); last = [e for e in ev if e["kind"] == "tooth_strikes" and e["stone"] == lock["stone"]]
put("first_noise_to_landing_ms", (lock["t"] - first) * 1e3, "build/run_tick.json"); put("fall_ms", (lock["t"] - drop) * 1e3, "drop to landing, one tooth free of both stones")
put("wheel_moves_share", (lock["t"] - un) / 0.2, "unlocking to landing over a beat of 0.2 s"); put("wheel_moves_minutes_a_day", (lock["t"] - un) / 0.2 * 1440, "of 1440")
put("touch_share", (lock["t"] - first) / 0.2, "the balance is touched at most this share of the time")
put("jewel_touch_a_beat", sum(e["kind"].startswith("jewel") for e in ev), "contacts of the jewel with the notch in one tick, the small bounces counted")
put("landing_bounces", len(last), "small bounces of the tooth after it lands"); put("landing_nJ", lock["energy_J"] * 1e9, "energy of the landing")

L = 189.3; sp = part("hairspring", "hairspring")
put("hairspring_mg", sp["volume"] * NIVAROX, "volume of the part x 8.0"); put("hairspring_length_mm", L, "engine/spring.js, as drawn")
put("rate_per_nm", 86400 * 1.5 / (P["hairspring"]["thickness"] * 1e6), "stiffness goes with the third power of the thickness, rate with its root, s/day for each nm")
put("nm_for_10_s", 10 / out["rate_per_nm"]["value"], "")
put("inner_end_share_of_length_um", L * 1e3 * 2 / 86400, "length that is worth a second a day: rate goes with the root of the length, um")
one = 2 * math.pi * P["hairspring"]["outer_radius"]
put("outer_turn_mm", one, ""); put("one_turn_stuck_hours_a_day", 24 * ((1 - one / L) ** -0.5 - 1), "outer turn laid against the next and no longer bending: spring that much shorter")
put("thirty_seconds_of_wire_mm", 30 * L * 2 / 86400, "length of wire worth thirty seconds a day")
put("hairspring_km_from_kg", 1000 / (sp["volume"] * NIVAROX / 1000) * L / 1e6, "one kilogram of this strip, km")

sc = part("balance", "timing_screw_1")["volume"] * GOLD18; ws = part("balance", "timing_washer")["volume"] * GOLD18
rs = 6.5; put("timing_screw_mg", sc, "gold, 15.5"); put("mean_time_pair_one_turn_s", 43200 * 2 * part("balance", "mean_time_screw_1")["volume"] * GOLD18 * 2 * rs * PITCH_S035 / 100 / I, "a pair screwed out one turn, radius 6.5 mm")
put("washer_mg", ws, ""); put("washer_pair_s", 43200 * 2 * ws * rs * rs / 100 / I, "two washers under opposite screws, slows by")
put("one_screw_out_ug_cm", sc * 1000 * rs / 10, "heavy spot left when one screw is missing")
put("quarter_turn_one_screw_ug_cm", sc * 1000 * PITCH_S035 / 4 / 10, "a quarter turn of one screw only")
put("staff_force_in_a_fall_g", 5000 * m_bal / 1000, "5000 g (Incabloc's figure for a fall of a metre) x 199 mg, in grams")
put("setting_gives_way_at_g_weight", 35, "Incabloc's figure read as grams on the bearing"); put("setting_gives_way_acceleration", 35 / (m_bal / 1000), "35 grams over 0.199 g, in units of gravity")
put("oil_stones_mm3", sum(part("escapement", k)["volume"] for k in ("oil_entry_locking", "oil_entry_impulse", "oil_exit_locking", "oil_exit_impulse")), "the four films")
put("watches_from_a_drop", 50 / out["oil_stones_mm3"]["value"], "a drop of 50 mm3")
put("oil_balance_pivot_mm3", part("shock", "oil_capillary_upper")["volume"], "one bearing"); put("stone_mg", part("escapement", "pallet_stone_entry")["volume"] * RUBY, "")
put("shellac_ug", part("escapement", "shellac_entry")["volume"] * 1.1 * 1000, "shellac taken at 1.1 g/cm3")

put("hour_wheel_ratio", P["train"]["minute_wheel"] / P["train"]["cannon_pinion"] * P["train"]["hour_wheel"] / P["train"]["minute_pinion"], "36/12 x 40/10")


def reach(pid, centre):
    p = part("motion", pid); lo, hi = p["lo"], p["hi"]
    return max(math.hypot(x - centre[0], y - centre[1]) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]))


wt = P["train"]; day = 24 / (wt["barrel"] / wt["centre_pinion"])
put("minute_hand_mm", reach("minute_hand", (0, 0)), "corner of its box, a touch more than the blade"); put("minute_hand_m_a_day", 2 * math.pi * reach("minute_hand", (0, 0)) * 24 / 1000, "24 turns")
put("hour_hand_mm_a_day", 2 * math.pi * reach("hour_hand", (0, 0)) * 2, "2 turns"); put("seconds_hand_m_a_day", 2 * math.pi * reach("seconds_hand", P["layout"]["fourth"]) * 1440 / 1000, "1440 turns")
put("hands_meet_a_day", 22, "the minute hand gains 11 turns in 12 hours"); put("hands_meet_after_one_min", 60 / 11, "minutes past one")
put("barrel_turns_a_day", day, "88/12: one turn in 7 h 20 min"); put("crown_turns_a_day", day * wt["ratchet_wheel"] / wt["winding_pinion"], "56/13 for each turn of the barrel")
put("crown_turns_a_year", out["crown_turns_a_day"]["value"] * 365, ""); put("minutes_a_crown_turn_sets", 11 / 12 * 60, "11 setting teeth of the sliding pinion pass 11 leaves of the cannon pinion's 12")
put("dead_after_s", FAIL["stones 0.05 mm too far in"]["broken"]["after_s"], "stones 0.05 mm too far in, build/run_failures.json")
phi = [r[TICK["columns"].index("phi")] for r in TICK["rows"]]; put("lever_travel_deg", math.degrees(max(phi) - min(phi)), "banking to banking, build/run_tick.json")
per = load("build/frontier_runs.json")["jobs"]["poise"]["rows"][0]; put("one_screw_out_s", per["per_ug_cm"] * out["one_screw_out_ug_cm"]["value"], f"heavy spot of one missing screw at a swing of {per['swing']:.0f}, one way hanging")
put("one_screw_out_lying_s", 43200 * sc * rs * rs / 100 / I, "one screw missing, lying flat: gains by the inertia that is gone")
put("jewel_mg", part("balance", "impulse_jewel")["volume"] * RUBY, ""); put("weld_degree_s", math.radians(1) * P["hairspring"]["collet_radius"] * 1000 / out["inner_end_share_of_length_um"]["value"], "the inner end welded one degree further round")
put("air_over_pivots", EFF[0]["balance_air"] / EFF[0]["balance_pivots"], "lying"); put("hanging_pivots_over_lying", EFF[1]["balance_pivots"] / EFF[0]["balance_pivots"], "")
(ROOT / "crew/voice/sums.json").write_text(json.dumps({"about": "python crew/voice/sums.py", "sums": out}, indent=1) + "\n")
for k, v in out.items(): print(f"{k:38} {v['value']:>12}  {v['how']}")
