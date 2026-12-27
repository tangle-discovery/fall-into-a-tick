#!/usr/bin/env python3
"""Hand sums, second code and live model side by side. A gap over 10 percent must be closed by a run: one named difference is switched over
and the number is worked out again. Exits 1 when a gap stays open, 2 when a result is older than the inputs or the engine (run refresh.sh).

    python compare.py        reads hand.json, escapement2.json, hairspring2.json, rate2.json, air2.json and live.json, a few seconds. When the text of
                             the engine has changed it asks the engine again (live.mjs, ten seconds of work): same answers to one part in a thousand, and the rest still stands
"""
import hashlib, json, subprocess, sys
from pathlib import Path
import numpy as np
import escmap
from inputs import ROOT, live_mark, stamp

HERE = Path(__file__).resolve().parent
LIMIT = 10.0          # percent
FLOOR = 0.5           # s/day: a rate that differs by less than this is not a gap, whatever the percentage
day = lambda s: -s * 86400 / 0.2
load = lambda n: json.loads((HERE / n).read_text()) if (HERE / n).exists() else None


def leaves(x):
    if isinstance(x, dict): return [y for k in sorted(x) for y in leaves(x[k])]
    if isinstance(x, list): return [y for v in x for y in leaves(v)]
    return [x]


def ask_again(old):
    """The engine's source is not the one live.json was made with. Run it: if nothing moved, keep the old numbers under the new marks. Says whether they stand."""
    r = subprocess.run(["node", str(HERE / "live.mjs")], capture_output=True, text=True)
    if r.returncode: print(r.stderr[-800:]); return False
    new = load("live.json"); a, b = (leaves({k: v for k, v in d.items() if k != "engine"}) for d in (old, new))
    same = len(a) == len(b) and all(x == y if isinstance(x, str) or isinstance(y, str) or x is None or y is None else abs(x - y) <= 1e-3 * max(abs(x), abs(y)) + 1e-6 for x, y in zip(a, b))
    if same: (HERE / "live.json").write_text(json.dumps({**old, "engine": new["engine"]}, indent=1) + "\n")
    print("The engine's source has changed since live.json was made; asked again, its answers " + ("have not moved." if same else "have moved.")); return same


def main():
    subprocess.run([sys.executable, str(HERE / "hand.py")], check=True, stdout=subprocess.DEVNULL)
    H = {k: v["value"] for k, v in load("hand.json").items()}; E, S, Q, L, Air = (load(n) for n in ("escapement2.json", "hairspring2.json", "rate2.json", "live.json", "air2.json"))
    now = stamp(); old = [n for n, d in (("escapement2", E), ("hairspring2", S), ("rate2", Q), ("live", L)) if d is None or d.get("stamp") != now]
    if not old and any(hashlib.sha1((ROOT / "engine" / f).read_bytes()).hexdigest()[:12] != h for f, h in L["engine"].items()) and not ask_again(L): old.append("rate2 (the engine answers differently now)")
    if not old and Q.get("live_mark") != live_mark(L): old.append("rate2 (live.json is newer)")
    if old:
        print("STALE: " + ", ".join(old) + ". Run analysis/second_code/refresh.sh, about a minute."); return 2

    pins, play, sp, W = S["pins"], S["play"], L["spring"], L["positions"]
    row = lambda q, d: next(r for r in q["rows"] if r[0] == d); side = lambda r: float(np.hypot(*r[-2:]))
    both = lambda t, f: (f(t["entry"]) + f(t["exit"])) / 2; tk = E["tick_270_back"]
    lands = both(tk, lambda s: next(e["t_ms"] for e in s["events"] if e["event"] == "next tooth lands on the other stone"))
    at = lambda q, d: q[q_amps.index(d)]; q_amps = [round(a) for a in play["amps_deg"]]; l270 = L["spring"]["amps_deg"].index(270)
    stand = ("3H crown up", "9H crown down", "12H", "6H"); mean = lambda f: float(np.mean([f(k) for k in stand]))
    # the engine's own operating point nearest 270 deg, and my table read at the same swing, torque and push back of the train
    op = min(L["escapement"], key=lambda r: abs(r["amp_deg"] - 270)); T, A = op["escape_torque_uNm"] * 1e-6, np.radians(op["amp_deg"])
    first, mine = escmap.load("map"), escmap.load(back=L["train"]["back_ratio"])
    tick_live = float(np.interp(270, [r["amp_deg"] for r in L["escapement"]], [r["tick_ms"] * r["amp_deg"] for r in L["escapement"]])) / 270
    sw = {h: Q["lying_minus_standing"][h] for h in ("0", "24")}
    step = lambda h, i, f: [(n.strip(), f(g)) for n, g in sw[h]["rows"] if not n.startswith("  ")][i]
    chain = lambda h, f: [step(h, i, f) for i in range(1, 9)]          # row 0 is mine as first written
    m0, m24 = Q["solved"]["full wind"], Q["solved"]["24 h"]
    # air: a run-down at 100 rad/s, and the drag that loses the same while swinging 270 deg
    ring = {k: v["rows"][0] for k, v in Air["steady"].items()}; st = Air["steady_total"][0]; c, V = L["loss_constants"], np.radians(270) * 5 * np.pi
    thin = H["air_torque_100"] * 1e9

    # key, name, unit, hand, second, live, {pair: runs that move the first of the pair toward the second}
    rows = [
        ("train", "share of the torque the train passes", "", H["train_efficiency"], None, L["train"]["efficiency"], {}),
        ("back", "lever pushing the train back, over train pushing on", "", H["train_back_ratio"], None, L["train"]["back_ratio"], {}),
        ("escape_torque", "torque at the escape wheel, half a turn down", "uN m", H["escape_torque"] * 1e6, None, W["0"]["CH dial up"]["escape_torque_uNm"], {}),
        ("k", "hairspring stiffness E I / L", "uN m/rad", H["k"] * 1e6, pins["EI_over_L"] * 1e6, sp["EI_over_L"] * 1e6, {}),
        ("e", "hairspring thickness for the beat", "mm", H["spring_thickness_mm"], play["e_mm"], sp["thickness_mm"], {}),
        ("torque_270", "spring torque at 270 deg", "uN m", H["k"] * 1e6 * 4.71239, abs(row(play, 270)[1]), abs(row(sp, 270)[1]), {}),
        ("side_270", "side force of the spring on the staff at 270 deg", "uN", None, side(row(play, 270)), side(row(sp, 270)), {}),
        ("iso_180", "spring alone, rate at 180 less at 270 deg", "s/day", None, at(play["iso_s_per_day"], 180), sp["iso"][sp["amps_deg"].index(180)] - sp["iso"][l270], {}),
        ("weight_3H", "spring's own weight, crown up, 270 deg", "s/day", None, at(play["gravity"]["3H crown up"], 270), sp["weight"]["3H crown up"][l270], {}),
        ("weight_worst", "spring's own weight, worst position, 270 deg", "s/day", 86400 * H["spring_poise_ugcm"] * 9.81e-11 / H["k"] * 0.0595, max(abs(at(v, 270)) for v in play["gravity"].values()),
         max(abs(v[l270]) for v in sp["weight"].values()), {"hand-second": [("of the elastica, held fast at the pins, only the part that turns with the collet", 86400 * pins["turning_ugcm"] * 9.81e-11 / H["k"] * 0.0595)]}),
        ("tick", "first knock to drop at 270 deg", "ms", H["tick_ms_270"], both(tk, lambda x: x["tick_ms"]), None, {}),
        ("tick_loud", "first knock to the loudest at 270 deg", "ms", None, lands, tick_live, {}),
        ("lift", "lift angle read from the run", "deg", 44.0, both(tk, lambda x: x["lift_deg"]), op["lift_deg"], {}),
        ("eff_first", f"lever passes, {op['amp_deg']:.0f} deg, {T*1e6:.2f} uN m, as first written", "", None, first.eff(T, A), op["passes"], {"live-second": [("the train pushes back harder than it pushes on", mine.eff(T, A))]}),
        ("eff", "the same, my code now", "", None, mine.eff(T, A), op["passes"], {}),
        ("delay_first", "rate shift of the escapement there, as first written", "s/day", None, day(first.delay(T, A)), op["rate"], {"live-second": [("the train pushes back harder than it pushes on", day(mine.delay(T, A)))]}),
        ("delay", "the same, my code now", "s/day", None, day(mine.delay(T, A)), op["rate"], {}),
        ("air_steady", "air on the balance turning steadily, 100 rad/s", "nN m", thin, (st[1] + st[2]) * 1e9, None, {"hand-second": [
            ("solved: the ring in open air, with its edges and what it throws outward", ring["open"][1] * 1e9), ("solved: and the plate and cock beside it", st[1] * 1e9),
            ("solved: and the three arms", (st[1] + st[2]) * 1e9)], "of": "hand"}),
        ("air_swing", "air, drag that loses the same swinging 270 deg", "pN m s", None, sum(Air["swing_watch"]["whole circle"]) * 1e12, (c["air_linear"] + c["air_square"] * V * 8 / (3 * np.pi)) * 1e12, {}),
    ]
    for h, q in (("0", m0), ("24", m24)):
        when = "full wind" if h == "0" else "24 h"; e = W[h]
        rows += [(f"amp_flat_{h}", f"swing lying, {when}, second: my own air", "deg", None, q["CH dial up"]["amp_deg"], e["CH dial up"]["amp_deg"], {"live-second": chain(h, lambda g: g["lying"])}),
                 (f"amp_stand_{h}", f"swing standing, mean of four, {when}", "deg", None, mean(lambda k: q[k]["amp_deg"]), mean(lambda k: e[k]["amp_deg"]), {"live-second": chain(h, lambda g: g["standing"])}),
                 (f"gap_{h}", f"rate lying less standing, {when}", "s/day", None, q["CH dial up"]["rate"] - mean(lambda k: q[k]["rate"]), e["CH dial up"]["rate"] - mean(lambda k: e[k]["rate"]), {"live-second": chain(h, lambda g: g["gap"])})]

    f = lambda x: f"{x:10.4g}" if x is not None else "         -"; pc = lambda a, b: (a - b) / abs(b) * 100 if b else 0.0
    print(f"{'quantity':60s}{'unit':>9s} {'hand':>10s} {'second':>10s} {'live':>10s} {'hand-2nd':>9s} {'live-2nd':>9s}"); left, told = 0, []
    for key, name, unit, h, s, lv, runs in rows:
        ref = s if s is not None else h; g1, g2 = (pc(h, s) if None not in (h, s) else None), (pc(lv, ref) if None not in (lv, ref) else None)
        p = lambda g: f"{g:+8.1f}%" if g is not None else "        -"
        print(f"{name:60s}{unit:>9s} {f(h)} {f(s)} {f(lv)} {p(g1)} {p(g2)}")
        for pair, g, a, b in (("hand-second", g1, h, s), ("live-second", g2, lv, ref)):
            wide = lambda x, y: abs(pc(x, y)) > LIMIT and not (unit == "s/day" and abs(x - y) < FLOOR)
            if g is None or not wide(a, b): continue
            aim = b if runs.get("of") == "hand" else a          # the runs move the hand sum toward the second code, or the second code toward the other side
            lines = [f"   {name}: {pair} {g:+.0f}%, {a if aim is b else b:.4g} against {aim:.4g} {unit}"]; ok = False
            for nm, v in runs.get(pair, []):
                ok = not wide(aim, v); lines.append(f"      {nm:82s} {v:9.4g}   {pc(aim, v):+6.1f}%{'   closed' if ok else ''}")
                if ok: break
            if not ok: lines.append("      NOT CLOSED BY ANY RUN"); left += 1
            told.append("\n".join(lines))
    print("\nGaps over 10 percent, and the run that closes each. Every line keeps the switches above it:"); print("\n".join(told) or "   none")

    print("\nRate lying less mean of four standing (s/day): which difference makes the gap?")
    print(f"{'':54s}{'full wind: lying  standing  rate':>36s}{'24 h: lying  standing  rate':>36s}")
    for (n, a), (_, b) in zip(sw["0"]["rows"], sw["24"]["rows"]): print(f"   {n:51s}" + "".join(f"{x['lying']:18.1f}{x['standing']:9.1f}{x['gap']:+9.2f}" for x in (a, b)))
    print(f"   {'the live engine':51s}" + "".join(f"{sw[h]['engine']['lying']:18.1f}{sw[h]['engine']['standing']:9.1f}{sw[h]['engine']['gap']:+9.2f}" for h in ("0", "24")))
    last = [abs(sw[h]["rows"][-1][1]["rates"][k] - sw[h]["engine"]["rates"][k]) for h in ("0", "24") for k in ("CH dial up",) + stand]
    print(f"   With every switch on the engine's side the two codes differ by at most {max(last):.2f} s/day in any of ten readings.")
    if max(last) > 2.0: print("   THAT IS OVER 2 s/day AND HAS NO REASON"); left += 1
    print(f"\n{left} gap{'s' if left != 1 else ''} without a run that closes {'them' if left != 1 else 'it'}.")
    return 1 if left else 0


if __name__ == "__main__":
    sys.exit(main())
