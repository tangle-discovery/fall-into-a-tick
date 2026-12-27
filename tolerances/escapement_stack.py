"""The tolerance stack of the escapement: what a hundredth of a millimetre does to lock, drop, run, guard pin, horns, swing and rate.

    . ~/shop/env.sh; python tolerances/escapement_stack.py            under a minute: the static stack, and the live engine at the corners against the stored run
    . ~/shop/env.sh; python tolerances/escapement_stack.py --all      some minutes: the live engine at every limit; writes escapement_stack.csv and .json
    . ~/shop/env.sh; python tolerances/escapement_stack.py --outline  some minutes: one bent watch measured back by brute contact search (escapement_geometry.measure)

The parts come from watch/escapement_geometry.py as drawn. Then they are bent the way a workshop bends them: a hole bored a hundredth off, a
stone set a little proud, a banking wall milled too deep. Nothing is solved again: the parts stay what they are. The angles are read off by
closed formulas; the live engine gets the same bent parts. Wheel, stones and fork as in that file: lever angle + leans the fork left, entry stone down.
"""
import copy, json, math, subprocess, sys, tempfile, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from watch import escapement_geometry as EG, params as WP
D = math.pi / 180

# name: (limit each way, unit, what it is in plain words, where the limit comes from)
LIMITS = {
    "wheel_pallet":   (0.010, "mm", "distance escape wheel to pallet arbor", "ASSUMED: two jewel holes, one in a pinned bridge"),
    "pallet_balance": (0.010, "mm", "distance pallet arbor to balance", "ASSUMED: same"),
    "entry_stone":    (0.005, "mm", "entry stone out of its slot", "half a division of the setting tool, which reads hundredths (rio-uhren.de)"),
    "exit_stone":     (0.005, "mm", "exit stone out of its slot", "same"),
    "stone_width":    (0.005, "mm", "width of both stones", "ASSUMED"),
    "stone_angle":    (1.0, "deg", "both stones tilted in their slots, more draw", "ASSUMED; ETA's drawing gives the draw no better than this"),
    "tooth_landing":  (0.005, "mm", "the tooth that lands is long, or the wheel runs out of round", "ASSUMED; the same half hundredth rio-uhren.de tries"),
    "tooth_leaving":  (0.005, "mm", "the tooth that lets go is long", "ASSUMED, same"),
    "tooth_pitch":    (0.005, "mm", "one tooth out of its place round the rim", "ASSUMED"),
    "bankings":       (0.010, "mm", "both banking walls set back", "ASSUMED, milled in the plate"),
    "fork_skew":      (0.010, "mm", "notch out of line with the stones, at the notch", "ASSUMED"),
    "guard_pin":      (0.010, "mm", "length of the guard pin", "ASSUMED, stoned by hand"),
    "safety_roller":  (0.005, "mm", "radius of the safety roller", "ASSUMED, turned"),
    "jewel_place":    (0.010, "mm", "impulse jewel further from the staff", "ASSUMED"),
    "jewel_size":     (0.003, "mm", "impulse jewel thicker", "ASSUMED"),
    "notch_size":     (0.003, "mm", "notch wider", "ASSUMED"),
    "horns":          (0.010, "mm", "horns further from the jewel", "ASSUMED"),
    "play_pallet":    (0.005, "mm", "pallet pivot in its hole, along the line", "published: 0.13 in 0.14, FHF/Unitas sheet 1981"),
    "play_pallet_x":  (0.005, "mm", "the same, across the line", "same"),
    "play_escape":    (0.0075, "mm", "escape pivot in its hole, along the line", "fits.side_shake, assumed"),
    "play_balance":   (0.005, "mm", "balance pivot in its hole, along the line", "published: 0.11 in 0.12, same sheet"),
    "play_balance_x": (0.005, "mm", "the same, across the line", "same"),
}
KEYS = list(LIMITS); T = np.array([LIMITS[k][0] for k in KEYS])
WORDS = {"lock_entry": "tooth on the entry stone at drop", "lock_exit": "tooth on the exit stone at drop", "run_entry": "run to the banking, entry", "run_exit": "run to the banking, exit",
         "safe_entry": "lock left when the guard pin touches, entry", "safe_exit": "lock left when the guard pin touches, exit", "guard_shake": "shake of the guard pin", "drop_to_exit": "drop, entry to exit",
         "drop_to_entry": "drop, exit to entry", "jewel_free": "jewel free in the notch, mm", "horn_room": "horn shake less guard shake"}


def spread(d, P):
    """Many errors into the few moves the parts can make. d: dict of arrays or numbers."""
    e = P["escapement"]; g = lambda k: d.get(k, 0.0); Ce, Cb = e["centre_distance_ep"], e["centre_distance_pb"]
    return dict(cep=g("wheel_pallet") + g("play_pallet") + g("play_escape"), cpb=g("pallet_balance") - g("play_pallet") + g("play_balance"),
                skew=g("fork_skew") / 4.0 + g("play_pallet_x") * (1 / Ce + 1 / Cb) + g("play_balance_x") / Cb, bank=g("bankings") / P["escapement_shape"]["banking_arm"],
                entry=g("entry_stone"), exit=g("exit_stone"), width=g("stone_width"), tilt=g("stone_angle") * D, toe=g("tooth_landing"), heel=g("tooth_leaving"), pitch=g("tooth_pitch"),
                guard=g("guard_pin"), roller=g("safety_roller"), jr=g("jewel_place"), jewel=g("jewel_size"), notch=g("notch_size"), horn=g("horns"))


def stone(X, side, m):
    """Locking corner, let-off corner and the way up the locking face, bent, in the fork's frame."""
    s = X["stones"][side]; L, De, f, u = (np.array(s[k] if k != "u" else s["slot_axis"]["direction"], float) for k in ("locking_corner", "letoff_corner", "push_direction", "u"))
    w = (De - L) @ f; De = De[:, None] + (De - L)[:, None] / w * np.atleast_1d(m["width"]); c, z = np.cos(-m["tilt"]), np.sin(-m["tilt"])      # wider: the end face runs on; tilted about the locking corner
    q = De - L[:, None]; De = L[:, None] + np.array([c * q[0] - z * q[1], z * q[0] + c * q[1]]); u = np.array([c * u[0] - z * u[1], z * u[0] + c * u[1]])
    a = L[:, None] - u * m[side]; b = De - u * m[side]; k = -m["skew"]; c, z = np.cos(k), np.sin(k); R = lambda p: np.array([c * p[0] - z * p[1], z * p[0] + c * p[1]])
    return R(a), R(b), R(u)


def read(X, m):
    """Every angle a watchmaker checks, in degrees of the lever (drop: of the wheel), for one bent watch or many at once."""
    m = {k: np.atleast_1d(np.asarray(v, float)) for k, v in m.items()}; n = max(len(v) for v in m.values()); m = {k: np.broadcast_to(v, n) for k, v in m.items()}
    A, W = X["angles_deg"], X["escape_wheel"]; C = -X["C_ep"][1] + m["cep"]; B = X["C_pb"][1] + m["cpb"]; Rt, Rh = W["toe_radius"] + m["toe"], W["heel_radius"] + m["heel"]; bank = A["bank"] * D + m["bank"]
    tau = A["tooth_width"] * D + m["pitch"] / Rh                                             # the tooth that lets go late, or the next one early: the drop shrinks
    rot = lambda p, a: np.array([np.cos(a) * p[0] - np.sin(a) * p[1], np.sin(a) * p[0] + np.cos(a) * p[1]])
    def at_radius(p, R, near):                                                                # lever angle at which corner p stands R from the wheel's centre
        r = np.hypot(*p); s = np.arcsin((R * R - r * r - C * C) / (2 * C * r)); a = np.arctan2(p[1], p[0]); c = np.stack([s - a, np.pi - s - a]); c = (c + np.pi) % (2 * np.pi) - np.pi
        return np.take_along_axis(c, np.abs(c - near).argmin(0)[None], 0)[0]
    out, S = {}, {s: stone(X, s, m) for s in ("entry", "exit")}
    un = {"entry": at_radius(S["entry"][0], Rt, A["unlock_at"] * D), "exit": at_radius(S["exit"][0], Rt, -A["unlock_at"] * D)}
    off = {"entry": at_radius(S["entry"][1], Rh, -A["letoff_at"] * D), "exit": at_radius(S["exit"][1], Rh, A["letoff_at"] * D)}
    for side, other, sg in (("entry", "exit", 1), ("exit", "entry", -1)):
        out["lock_" + side] = sg * (off[other] - un[side]) / D; out["run_" + side] = (bank - sg * off[other]) / D
        phi = off[side]; h = rot(S[side][1], phi); he = np.arctan2(h[1] + C, h[0]); l = rot(S[other][0], phi); u = rot(S[other][2], phi); l = np.array([l[0], l[1] + C]); b = l[0] * u[0] + l[1] * u[1]
        t = -b + np.sqrt(b * b - (l[0] ** 2 + l[1] ** 2 - Rt * Rt)); toe = np.arctan2(l[1] + t * u[1], l[0] + t * u[0]); x = he - tau - toe; pitch = A["pitch"] * D; nom = A["drop"] * D
        out["drop_to_" + other] = (x - np.round((x - nom) / pitch) * pitch) / D
    N = X["fork"]["guard_pin"]["nose_centre"][1] + m["guard"]; stop = X["roller"]["safety_radius"] + m["roller"] + X["fork"]["guard_pin"]["nose_radius"]
    pg = np.arccos(np.clip((N * N + B * B - stop ** 2) / (2 * N * B), -1, 1)); out["guard_shake"] = (bank - pg) / D
    out["safe_entry"], out["safe_exit"] = (pg - un["entry"]) / D, (pg + un["exit"]) / D
    out["jewel_free"] = 2 * X["fork"]["notch"]["half_width"] - 2 * X["impulse_jewel"]["round_radius"] + m["notch"] - m["jewel"]
    Rj = X["impulse_jewel"]["outer_radius"] + m["jr"]; mo = X["fork"]["horn"]["inner"][0]; bl = X["fork"]["horn"]["inner_centre"]; am = math.atan2(mo[0] - bl[0], bl[1] - mo[1])   # horn: gap over the lever arm of a sideways push
    gap = lambda R, dB: (X["fork"]["horn"]["inner_radius"] - X["impulse_jewel"]["outer_radius"]) + m["horn"] - (R - X["impulse_jewel"]["outer_radius"]) + dB
    out["horn_room"] = A["horn_shake"] + (gap(Rj, m["cpb"] * math.cos(am)) - gap(X["impulse_jewel"]["outer_radius"], 0) + m["horn"]) / (X["C_pb"][1] * math.sin(am)) / D + m["bank"] / D - out["guard_shake"]
    return {k: np.broadcast_to(v, n) for k, v in out.items()}


def bend(X, m):
    """The same bent watch as an outline file, for the engine and for the brute measurement."""
    Y = copy.deepcopy(X); k = {a: float(b) for a, b in m.items()}; R = lambda a: np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]); lst = lambda v: [float(x) for x in v]
    Y["C_ep"][1] -= k["cep"]; Y["C_pb"][1] += k["cpb"]
    for side in ("entry", "exit"):
        s, t = Y["stones"][side], X["stones"][side]; L0, D0, f, u = (np.array(v) for v in (t["locking_corner"], t["letoff_corner"], t["push_direction"], t["slot_axis"]["direction"])); a, b, up = (v[:, 0] for v in stone(X, side, {q: np.atleast_1d(v) for q, v in k.items()}))
        turn = R(-k["tilt"] - k["skew"]); s["push_direction"], s["slot_axis"]["direction"] = lst(turn @ f), lst(up)
        for n in ("normal_locking", "normal_impulse", "normal_letoff"): s[n] = lst(turn @ np.array(t[n]))
        top, h = np.linalg.norm(np.array(t["outline"][1]) - L0), np.linalg.norm(np.array(t["locking_face"][1]) - L0); w = (D0 - L0) @ f + k["width"]
        s["outline"] = [lst(a), lst(a + top * up), lst(a + w * (turn @ f) + top * up), lst(b)]; s["locking_corner"], s["letoff_corner"] = lst(a), lst(b)
        s["locking_face"], s["impulse_face"], s["letoff_face"] = [lst(a), lst(a + h * up)], [lst(a), lst(b)], [lst(b), lst(a + w * (turn @ f) + h * up)]
    W = Y["escape_wheel"]; toe, heel = np.array(W["toe"]), np.array(W["heel"]); grow = lambda p, d: p * (1 + d / np.hypot(*p)); h2 = grow(R(k["pitch"] / W["heel_radius"]) @ heel, k["heel"]); t2 = grow(toe, k["toe"])
    pts = []; n = W["teeth"]; pit = 2 * math.pi / n
    for p in W["outline"]:                                                                      # move the working points of every tooth, leave the rest
        p = np.array(p); j = round((math.atan2(p[1], p[0]) - math.pi / 2) / pit); q = R(-j * pit) @ p; q = t2 if np.hypot(*(q - toe)) < 1e-6 else h2 if np.hypot(*(q - heel)) < 1e-6 else q; pts.append(lst(R(j * pit) @ q))
    nn = np.array([(h2 - t2)[1], -(h2 - t2)[0]]); nn = nn / np.hypot(*nn) * (1 if nn[1] > 0 else -1); W.update(outline=pts, toe=lst(t2), heel=lst(h2), normal_plane=lst(nn), toe_radius=float(np.hypot(*t2)), heel_radius=float(np.hypot(*h2)))
    A = Y["angles_deg"]; A["bank"] += k["bank"] / D
    for name, s in (("left", 1), ("right", -1)): b = Y["bankings"][name]; b["phi"] += s * k["bank"]
    F = Y["fork"]; F["notch"]["half_width"] += k["notch"] / 2; F["guard_pin"]["nose_centre"][1] += k["guard"]; F["guard_pin"]["outline"] = [[p[0], p[1] + k["guard"]] for p in F["guard_pin"]["outline"]]
    mo = np.array(F["horn"]["inner"][0]) - np.array(F["horn"]["inner_centre"]); dn = lst(k["horn"] * mo / np.hypot(*mo)); sh = lambda p: [p[0] + dn[0], p[1] + dn[1]]
    F["outline"] = [sh(p) if min(math.dist(p, w) for w in X["fork"]["horn"]["inner"]) < 1e-6 else [p[0] - dn[0], p[1] + dn[1]] if min(math.dist([-p[0], p[1]], w) for w in X["fork"]["horn"]["inner"]) < 1e-6 else p for p in F["outline"]]
    F["horn"]["inner"] = [sh(p) for p in F["horn"]["inner"]]; F["horn"]["outer"][0] = sh(F["horn"]["outer"][0]); F["horn"]["tip_outer"] = sh(F["horn"]["tip_outer"]); F["notch"]["mouth_y"] += dn[1]
    Y["roller"]["safety_radius"] += k["roller"]
    J = Y["impulse_jewel"]; r0 = J["centre_radius"]; big = 1 + k["jewel"] / 2 / J["round_radius"]; J["outline"] = [[p[0] * big, (p[1] + r0) * big - r0 - k["jr"]] for p in J["outline"]]; J["round_radius"] += k["jewel"] / 2; J["half_chord"] = math.sqrt(J["round_radius"] ** 2 - J["flat_offset"] ** 2); J["centre_radius"] += k["jr"]; J["face_radius"] += k["jr"]; J["outer_radius"] = math.hypot(J["face_radius"], J["half_chord"])
    for side, sg in (("entry", 1), ("exit", -1)):                                               # where the tooth rests with the lever on its banking
        s = Y["stones"][side]; r = R(sg * A["bank"] * D); l = r @ np.array(s["locking_corner"]) - np.array(Y["C_ep"]); u = r @ np.array(s["slot_axis"]["direction"]); b = l @ u; q = l + (-b + math.sqrt(max(0, b * b - l @ l + W["toe_radius"] ** 2))) * u
        s["psi_rest_bank"] = float(math.atan2(q[1], q[0]) - math.pi / 2)
    return Y


def engine(jobs, seconds=3):
    """jobs: [{name, x: bent escapement}] through tolerances/escapement_engine.mjs, one after the other."""
    with tempfile.TemporaryDirectory() as t:
        p = Path(t) / "jobs.json"; p.write_text(json.dumps(jobs)); r = subprocess.run(["node", str(ROOT / "tolerances/escapement_engine.mjs"), str(p), str(seconds)], capture_output=True, text=True)
    if r.returncode: sys.exit(r.stderr[-2000:])
    return {x["name"]: x for x in json.loads(r.stdout)}


def main():
    t0 = time.time(); P = WP.load(use_file=False); X = EG.build(P)["escapement"]; one = lambda d: spread(d, P); base = {k: float(v[0]) for k, v in read(X, one({})).items()}
    want = {"lock_entry": X["angles_deg"]["lock"], "run_exit": X["angles_deg"]["run_to_bank"], "drop_to_exit": X["angles_deg"]["drop"], "guard_shake": X["angles_deg"]["guard_shake"]}
    bad = {k: (v, base[k]) for k, v in want.items() if abs(v - base[k]) > 1e-4}
    if bad: sys.exit(f"the closed formulas do not give the drawn angles back: {bad}")
    E = np.eye(len(KEYS)) * T; many = lambda M: read(X, one({k: M[:, i] for i, k in enumerate(KEYS)})); hi, lo = many(E), many(-E); s = {q: (hi[q] - lo[q]) / 2 for q in base}      # change for each limit
    worst = {q: base[q] - np.abs(s[q]).sum() for q in base}; rss = {q: base[q] - math.sqrt((s[q] ** 2).sum()) for q in base}
    corner = {q: -np.sign(s[q]) * T for q in base}; likely = {q: -s[q] * T / math.sqrt((s[q] ** 2).sum()) for q in base}; true = {q: float(many(corner[q][None])[q][0]) for q in base}
    rng = np.random.default_rng(1); M = rng.normal(size=(200000, len(KEYS))) * T / 3; mc = many(M); fail = {q: float((mc[q] <= 0).mean()) for q in base}; anyf = float(np.any([mc[q] <= 0 for q in base], axis=0).mean())
    print(f"{'lever degrees (drop: wheel)':46s} drawn  worst sum  worst solved  root sum sq  short of nothing, in a million | three biggest")
    for q in base: top = np.argsort(-np.abs(s[q]))[:3]; print(f"{WORDS[q]:46s} {base[q]:6.3f} {worst[q]:9.3f} {true[q]:12.3f} {rss[q]:12.3f} {1e6*fail[q]:12.0f}  | " + ", ".join(f"{KEYS[i]} {s[q][i]:+.3f}" for i in top))
    short = lambda q: float(np.any([v <= 0 for v in q.values()], axis=0).mean()); print(f"any of them short, in a thousand watches put together and not touched: {1e3*anyf:.1f}")
    without = {}
    for i, k in enumerate(KEYS): N = M.copy(); N[:, i] = 0; without[k] = short(many(N))         # which single error, taken away, saves the most watches
    order = sorted(KEYS, key=without.get); print("the same if one error were nothing: " + ", ".join(f"{k} {1e3*without[k]:.1f}" for k in order[:6]))
    A = M.copy(); q = mc; ie, ix, ig = (KEYS.index(k) for k in ("entry_stone", "exit_stone", "guard_pin")); step = lambda v, h: np.round(v / h) * h      # then a watchmaker: he looks at the run and moves the stones by steps of 0.005, then stones the pin by steps of 0.01 until its shake is about half of what the horns allow
    for _ in range(2):
        A[:, ie] += step((q["run_exit"] - base["run_exit"]) / (-s["run_exit"][ie] / T[ie]), 0.005); A[:, ix] += step((q["run_entry"] - base["run_entry"]) / (-s["run_entry"][ix] / T[ix]), 0.005)
        q = many(A); A[:, ig] += step((q["guard_shake"] - 0.55 * (q["guard_shake"] + q["horn_room"])) / (-s["guard_shake"][ig] / T[ig]), 0.010); q = many(A)
    mended = short(q); print(f"after a watchmaker has set both stones and the pin: {1e3*mended:.2f}; of those the horns {1e3*float((q['horn_room']<=0).mean()):.2f}; stones moved by {1e3*A[:, ie].std()*3:.0f} um at the most")
    # the same sums for another workshop's 3D model
    for n, d, w in (("exit stone out 0.01", {"exit_stone": 0.01}, "+0.26 / +0.32 / -0.26"), ("entry stone in 0.01", {"entry_stone": -0.01}, "-0.30 / -0.36 / +0.36 (run exit)"), ("tooth long 0.005", {"tooth_landing": 0.005}, "+0.15 both locks")):
        r = {k: float(v[0]) - base[k] for k, v in read(X, one(d)).items()}; print(f"   {n:22s} lock entry {r['lock_entry']:+.2f}, lock exit {r['lock_exit']:+.2f}, run entry {r['run_entry']:+.2f}, run exit {r['run_exit']:+.2f}   rio-uhren.de, another watch: {w}")
    if "--outline" in sys.argv:
        d = {k: v / 3 for k, v in zip(KEYS, likely["run_exit"])}; y = bend(X, one(d)); r = EG.measure({"escapement": y}); c = {k: float(v[0]) for k, v in read(X, one(d)).items()}
        for n in ("jewel_place", "horns", "pallet_balance"): v = one({n: LIMITS[n][0]}); h = EG.horn_shake({"escapement": bend(X, v)}) / D; q = read(X, v); print(f"   horn shake by brute search, {n}: {h:.3f} (formula {float(q['horn_room'][0] + q['guard_shake'][0]):.3f})", flush=True)
        for side, o in (("entry", "exit"), ("exit", "entry")): print(f"   brute search on the bent outlines, {side}: lock {r[side]['lock']:.3f} (formula {c['lock_'+side]:.3f}), run {r[side]['run_to_bank']:.3f} ({c['run_'+side]:.3f}), drop to the other {r[side]['drop']:.3f} ({c['drop_to_'+o]:.3f})")
        return
    e, F, S = P["escapement"], P["fits"], P["stack"]; tilt = 2 * T[KEYS.index("play_pallet")] / (S["pallet_high"] - S["pallet_low"]); loose = (F["endshake_train"] + F["endshake_pallet"]) / 2; both = (F["endshake_pallet"] + F["endshake_balance"]) / 2
    heights = {"tooth_inside_the_stone_mm": (e["stone_thickness"] - e["escape_wheel_thickness"]) / 2, "used_by_endshake_and_tilt_mm": float(loose + tilt * 1.83), "guard_pin_may_miss_the_roller_by_mm": 0.16, "used_mm": float(both + tilt * 4.36)}     # 0.16: half of a pin 0.12 and a roller 0.20 high, cad/parts.py
    print("heights:", {k: round(v, 3) for k, v in heights.items()})
    if heights["tooth_inside_the_stone_mm"] < heights["used_by_endshake_and_tilt_mm"] or heights["guard_pin_may_miss_the_roller_by_mm"] < heights["used_mm"]: sys.exit("endshake can take a tooth off its stone or the guard pin off its roller")
    f = ROOT / "tolerances/escapement_stack.json"; J = {"drawn": base, "worst_sum": worst, "worst_solved": true, "root_sum_square": rss, "short_share": fail, "any_short_share": anyf, "any_short_without": without, "any_short_after_setting": mended, "heights": heights, "change_for_each_limit": {q: dict(zip(KEYS, map(float, s[q]))) for q in base}}
    jobs = [{"name": "drawn", "x": X, "knock": True}]
    for q in ("lock_entry", "lock_exit", "run_entry", "run_exit", "safe_entry", "safe_exit", "drop_to_exit", "drop_to_entry", "horn_room"):
        jobs += [{"name": f"{q} likely", "knock": True, "x": bend(X, one(dict(zip(KEYS, likely[q]))))}, {"name": f"{q} worst", "knock": True, "x": bend(X, one(dict(zip(KEYS, corner[q]))))}]
    if "--all" in sys.argv:
        for i, k in enumerate(KEYS): jobs += [{"name": f"{k} {n}", "x": bend(X, one({k: v}))} for n, v in (("+", T[i]), ("-", -T[i]))]
        J["more_run"] = []
        for run in (0.5, 0.75, 1.0, 1.25, 1.5, 1.75):                                           # the same watch drawn with its walls further back, the pin and the horns moved with them
            Q = copy.deepcopy(P); Q["escapement"]["run_to_bank"] = run
            try: x = EG.build(Q)["escapement"]
            except EG.CannotBeMade as err: J["more_run"].append({"run": run, "why_not": str(err)}); continue
            q = read(x, one({k: M[:, i] for i, k in enumerate(KEYS)})); J["more_run"].append({"run": run, "short_share": {k: float((v <= 0).mean()) for k, v in q.items()}, "any": float(np.any([v <= 0 for v in q.values()], axis=0).mean())}); jobs += [{"name": f"run {run}", "x": x}]
        for v in np.arange(-0.040, 0.0401, 0.005): jobs += [{"name": f"both stones {1e3*v:+.0f} um", "knock": True, "x": bend(X, one({"entry_stone": v, "exit_stone": v}))}]
    else: jobs = [j for j in jobs if j["name"] in ("drawn", "run_exit likely", "lock_exit worst")]
    res = engine(jobs); J["engine"] = res
    for n, r in res.items(): print(f"   {n:24s} swing {r['swing'] if r['swing'] is None else round(r['swing'],1)}  rate {r['rate'] if r['rate'] is None else round(r['rate'],2)}  {r['fate']}  {r.get('knocks', '')} hanging after a day: {r.get('weakest', '')}")
    if "--all" in sys.argv:
        for q in J["more_run"]: print("   ", q["run"], q.get("why_not") or f"short in a thousand: {1e3*q['any']:.1f}", res.get(f"run {q['run']}"))
        f.write_text(json.dumps(J, indent=1) + "\n"); d0 = res["drawn"]
        with open(ROOT / "tolerances/escapement_stack.csv", "w") as c:
            c.write("# computed by tolerances/escapement_stack.py --all. Change for each error at plus its limit; lever degrees, drop in wheel degrees; swing and rate from the live engine, dial up, half a turn down, against the drawn watch\n")
            c.write("error,limit,unit,lock_entry,lock_exit,run_entry,run_exit,safe_entry,safe_exit,drop_to_exit,drop_to_entry,swing_plus_deg,swing_minus_deg,rate_plus_s_day,rate_minus_s_day,limit_from\n")
            num = lambda a, b: "stops" if a is None else f"{a-b:.2f}"
            for i, k in enumerate(KEYS): a, b = res[k + " +"], res[k + " -"]; c.write(f"{k},{T[i]},{LIMITS[k][1]}," + ",".join(f"{s[q][i]:.4f}" for q in ("lock_entry", "lock_exit", "run_entry", "run_exit", "safe_entry", "safe_exit", "drop_to_exit", "drop_to_entry")) + f",{num(a['swing'],d0['swing'])},{num(b['swing'],d0['swing'])},{num(a['rate'],d0['rate'])},{num(b['rate'],d0['rate'])},\"{LIMITS[k][3]}\"\n")
    elif f.exists():
        old = json.loads(f.read_text()); miss = [q for q in base if abs(old["worst_solved"][q] - true[q]) > 0.02] + [n for n, r in res.items() if n in old["engine"] and (old["engine"][n]["fate"] != r["fate"] or (r["swing"] and abs(old["engine"][n]["swing"] - r["swing"]) > 3))]
        if miss: sys.exit(f"drifted from the stored run, run with --all: {miss}")
        print("same as the stored run")
    print(f"{time.time()-t0:.0f} s")
    from analysis.train.mesh import claims
    claims("tolerances/README.md", [("a hundredth of centre distance, lock", s["lock_exit"][0], -0.61, 0.02), ("short in a thousand", 1e3 * anyf, 17, 3), ("the first of them", KEYS.index(order[0]), 0, 0), ("after setting", 1e3 * mended, 0, 0.5), ("run, root sum square", rss["run_exit"], -0.145, 0.02)])


if __name__ == "__main__":
    main()
