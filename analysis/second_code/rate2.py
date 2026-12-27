#!/usr/bin/env python3
"""Second code for the rate: amplitude and rate in six positions by averaging, not by stepping through time.

Amplitude: energy the escapement gives per beat (map from escapement2.py) = energy the balance loses per beat.
Rate: the balance runs on a spring with small disturbances, so the first averaging (Krylov and Bogoliubov) adds them up:
    spring     43200 (K(A)/k - 1),  K(A) = first harmonic of the elastica torque over the swing, weight of the strip included
    poise      86400 (P g / k) J1(A)/A cos(beta),  beta = direction of gravity less direction of the heavy spot
    escapement -(delay per beat) x 86400 / (time per beat)
    staff      the pivot lies on the low side of its hole, so the spring's side force does a little work with the angle
The conservative part is then done again exactly: period between turning points by Gauss-Chebyshev quadrature.

Losses are not in movement.yaml. Laws that were run, none tuned to a measured 6497:
    "Q 200"      the whole loss lying flat at 300 deg is that of Q = 200 (Thalmann et al. 2020, p. 1: watch oscillators barely pass 200)
    "spin-down"  the speed-dependent loss measured on a real 6497-1 balance (validation/outside/spin_down_6497.csv) with pivot friction at 0.12
    "solved"     the air solved by air2.py round the watch's own walls, with pivot friction at 0.12: no measured watch and nothing of the engine in it
    "engine"     the live engine's own constants, read from live.json; used only to find out which difference makes which gap
"as first written" is Q 200 with the escapement table of commit 13b8424, before the outside files and the engine were opened: the train pushes back
no harder than it pushes on. All others use the table with the train's friction turned round (escapement2.py).

    python rate2.py        writes rate2.json. Reads the committed tables of escapement2.json, and live.json for the last part
"""
import json, sys, time
from math import pi, radians, degrees
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import brentq
from scipy.special import j1
from inputs import si, G, stamp, live_mark
import escmap
from hairspring2 import swept, harmonic, day, VERT

HERE = Path(__file__).resolve().parent
POS = {"CH dial up": None, "FH dial down": None, **VERT}


class Watch:
    def __init__(w, end="play", heavy_deg=0.0, poise=None, dog_deg=7.0):
        w.P = si(); B = w.P["balance"]
        w.hand = {k: v["value"] for k, v in json.loads((HERE / "hand.json").read_text()).items()}
        w.eta, w.ratio = w.hand["train_efficiency"], w.hand["ratio_barrel_escape"]; w.om = pi * w.P["beat"]["beats_per_hour"]
        ms = w.P["mainspring"]; w.M0, w.M24 = ms["torque_half_turn_let_down_max"], ms["torque_24h_min"]
        w.beatT = pi / w.om
        w.s, w.tab = swept(end, dog_deg); w.k = w.s.k0; w._load = {}
        w.mg = B["mass"] * G; w.rp = B["pivot_diameter"] / 2; w.drop = B["jewel_hole_clearance"] / 2
        w.p = B["poise_error"] if poise is None else poise; w.heavy = radians(heavy_deg)
        w.mu = 0.12; w.lever = escmap.load("map_back"); w.strip = None; w.engine = None
        w.air = json.loads((HERE / "air2.json").read_text())["swing_watch"]["whole circle"]

    def moving_strip(w):
        """Count the strip's own moving mass, zero at 270 deg because the index trims it out there (hairspring2.json, held at the pins)."""
        q = json.loads((HERE / "hairspring2.json").read_text())["pins"]; w.strip = CubicSpline(np.radians(q["amps_deg"]), q["added_inertia_rate"])

    def torque(w, M): return M / w.ratio * w.eta

    def load(w, A, pos):
        """Mean over the swing of the push on the pivots: the balance's weight and what the strip does to the staff (t.F; part of the strip's weight is in it).
        Until 2026-12-24 the strip's push had a minus sign here; the comparison with the engine found it."""
        t = w.tab[pos]
        if id(t) not in w._load:
            g = np.zeros(2) if pos is None else np.array(VERT[pos]) / G * w.mg; at = np.radians(np.linspace(150, 330, 13))
            u, c = np.polynomial.legendre.leggauss(60); u = np.r_[(u - 1) / 2, (u + 1) / 2]; c = np.r_[c, c] / 4
            w._load[id(t)] = CubicSpline(at, [float(c @ np.hypot(g[0] + t.Fx(a * u), g[1] + t.Fy(a * u))) for a in at])
        return float(w._load[id(t)](A))

    def pivot_loss(w, A, pos):
        """mu r |load| over the path of one beat, both pivots together, plus the end friction when lying."""
        return 2 * A * (w.mu * w.rp * w.load(A, pos) + (w.hand["friction_flat_nNm"] * 1e-9 if pos is None else 0))

    def loss(w, A, pos, law):
        a3 = radians(300); air = w.hand["air_loss_karman_uJ"] * 1e-6 * (A / a3)**2.5
        if law == "spin-down": return w.pivot_loss(A, pos) + w.s.I * w.hand["spin_c1"] * (A * w.om)**2 * w.beatT / 2
        if law == "solved":
            r, a = w.air; V = A * w.om       # the rim's drag goes with the speed, the arms' with its power 1.6 (their drag number falls with speed)
            return w.pivot_loss(A, pos) + (r + a * (A / radians(270))**0.6) * V**2 * w.beatT / 2
        if law == "engine": return sum(w.engine_loss(A, pos).values())
        whole = pi * 0.5 * w.k * a3**2 / law
        rest = whole - w.pivot_loss(a3, None) - w.hand["air_loss_karman_uJ"] * 1e-6
        return w.pivot_loss(A, pos) + air + rest * (A / a3)**2          # rest: what nobody has named, taken as viscous

    def engine_loss(w, A, pos):
        """One beat's loss with the live engine's constants (engine/positions.js, its hot loop), integrated over my own motion."""
        c, V = w.engine, A * w.om
        return dict(pivot=2 * A * (c["side_m"] * w.load(A, pos) + (c["end_Nm_per_N"] * w.mg if pos is None else 0)),
                    pivot_oil=c["viscous"] * V**2 * w.beatT / 2, air=c["air_linear"] * V**2 * w.beatT / 2 + c["air_square"] * V**3 * 4 / 3 / w.om, wire=pi * 0.5 * w.k * A**2 * c["wire_per_radian"])

    def amplitude(w, M, pos, law):
        T = w.torque(M); f = lambda A: float(w.lever.dE(T, A)) - w.loss(A, pos, law)
        lo, hi = radians(161), radians(359)
        if f(hi) > 0: return None, "over 360"
        if f(lo) < 0: return None, f"under {degrees(lo):.0f}"
        return brentq(f, lo, hi, xtol=1e-6), ""

    def rate(w, A, M, pos):
        t = w.tab[pos]; pins = getattr(t, "pins", ())
        parts = {"spring": day(w.s, w.tab[None], A)}
        if pos is not None:
            parts["spring weight"] = day(w.s, t, A) - parts["spring"]
            gd = np.arctan2(VERT[pos][1], VERT[pos][0])
            parts["poise"] = 86400 * w.p * G / w.k * j1(A) / A * np.cos(gd - w.heavy)
            d = w.drop * np.array([np.cos(gd), np.sin(gd)])
            if w.drop: parts["staff in its hole"] = 43200 * (-harmonic(lambda x: t.Fx.d(x) * d[0] + t.Fy.d(x) * d[1], A, pins)) / w.k
        parts["escapement"] = -float(w.lever.delay(w.torque(M), A)) * 86400 / w.beatT
        if w.strip is not None: parts["moving mass of the strip"] = float(w.strip(A))
        return sum(parts.values()), parts

    def exact(w, A, pos):
        """Rate of the conservative part (spring, its weight, poise) by exact quadrature of the period."""
        t = w.tab[pos]; pins = getattr(t, "pins", ())
        gd = 0 if pos is None else np.arctan2(VERT[pos][1], VERT[pos][0]); Pg = 0 if pos is None else w.p * G
        # energy tables: U already holds the weight; its slope is minus the torque
        V = lambda x: t.U(x) - Pg * np.cos(gd - w.heavy - x)
        E = V(np.array(A)); B = brentq(lambda x: float(V(x) - E), -1.05 * A, -0.95 * A, xtol=1e-14)
        # use the torque, not the energy fits, near the turning points: dt integral in the angle p, x = m + r cos p
        gx, gw = np.polynomial.legendre.leggauss(64); m, r = (A + B) / 2, (A - B) / 2
        cut = sorted({0.0, pi, *(float(np.arccos((b - m) / r)) for b in pins)}); T = 0.0
        for lo, hi in zip(cut[:-1], cut[1:]):
            p = (lo + hi) / 2 + (hi - lo) / 2 * gx; x = m + r * np.cos(p)
            T += (hi - lo) / 2 * np.sum(gw * r * np.sin(p) / np.sqrt(2 * (E - V(x)) / w.s.I))
        return 86400 * (w.beatT / T - 1), degrees(r)


STAND = tuple(VERT)


def gap(w, M, law, amps=None):
    """Lying, standing (mean of four): amplitude, rate, and lying less standing. amps: impose these amplitudes instead of solving for them."""
    z = {}
    for nm in ("CH dial up",) + STAND:
        pos = None if nm == "CH dial up" else nm
        A = radians(amps[nm]) if amps else w.amplitude(M, pos, law)[0]
        r, p = w.rate(A, M, pos); z[nm] = (degrees(A), r, p)
    st = [z[k] for k in STAND]; mean = lambda f: float(np.mean([f(x) for x in st]))
    names = sorted({k for x in z.values() for k in x[2]})
    return dict(lying=z["CH dial up"][0], standing=mean(lambda x: x[0]), gap=z["CH dial up"][1] - mean(lambda x: x[1]),
                parts={k: z["CH dial up"][2].get(k, 0.0) - mean(lambda x: x[2].get(k, 0.0)) for k in names}, rates={k: v[1] for k, v in z.items()})


def switches(w, live):
    """Lying less standing, one named difference after another moved from my side to the engine's."""
    out = {}
    for hr, M in (("0", w.M0), ("24", w.M24)):
        E = live["positions"][hr]; est = [E[k] for k in STAND]; amps = {k: v["amp_deg"] for k, v in E.items()}
        rows = []; add = lambda nm, g: rows.append([nm, g])
        w.engine, w.strip, w.lever, keep = live["loss_constants"], None, escmap.load("map"), (w.mu, w.eta, w.drop, w.heavy, w.tab, w.s)
        add("mine as first written (Q 200)", gap(w, M, 200))
        w.mu = live["loss_constants"]["side_m"] / w.rp; add("  aside: with the engine's pivot friction only", gap(w, M, 200)); w.mu = keep[0]
        add("  aside: with the engine's amplitudes imposed", gap(w, M, 200, amps))
        add("1 the engine's losses: pivots, air, oil, wire", gap(w, M, "engine"))
        w.lever = escmap.load(back=live["train"]["back_ratio"]); add("2 the train pushes back harder than it pushes on", gap(w, M, "engine"))
        w.eta = live["train"]["efficiency"]; M = E["CH dial up"]["barrel_Nmm"] * 1e-3; add("3 the engine's train efficiency and its barrel", gap(w, M, "engine"))
        w.drop = 0.0; add("4 the staff centred in its holes", gap(w, M, "engine"))
        w.moving_strip(); add("5 the strip's moving mass counted", gap(w, M, "engine"))
        w.tab, w.s = w.soft.tab, w.soft.s; add("6 dogleg over 14 deg in place of 7", gap(w, M, "engine"))
        w.heavy = radians(live["jewel_deg"]); add("7 heavy spot toward the jewel, not the crown", gap(w, M, "engine"))
        add("8 the engine's amplitudes imposed", gap(w, M, "engine", amps))
        w.mu, w.eta, w.drop, w.heavy, w.tab, w.s = keep; w.strip = None; w.lever = escmap.load("map_back")
        mean = lambda k: float(np.mean([x[k] for x in est]))
        out[hr] = dict(rows=rows, engine=dict(lying=E["CH dial up"]["amp_deg"], standing=mean("amp_deg"), gap=E["CH dial up"]["rate"] - mean("rate"), rates={k: v["rate"] for k, v in E.items()}))
    return out


def main():
    t0 = time.time(); R = {"stamp": stamp()}; lv = HERE / "live.json"; live = json.loads(lv.read_text()) if lv.exists() else None
    R["live_mark"] = live_mark(live) if live else None
    w = Watch(end="play")
    print(f"barrel {w.M0*1e3:.2f} N mm half a turn down, {w.M24*1e3:.2f} at 24 h; train {w.eta:.3f}; poise {w.p*1e11:.1f} ug cm with the heavy spot toward the crown at rest (direction assumed: nothing published)")
    CASES = (("as first written", 200, "map"), ("Q 200", 200, "map_back"), ("spin-down", "spin-down", "map_back"), ("solved", "solved", "map_back"))
    for name, law, which in CASES:
        R[name] = {}; w.lever = escmap.load(which)
        for when, M in (("full wind", w.M0), ("24 h", w.M24)):
            print(f"\n{name}, {when}:   amplitude   rate = spring + its weight + poise + staff + escapement (s/day)")
            rows = {}
            for nm, pos in ((n, None if v is None else n) for n, v in POS.items()):
                A, why = w.amplitude(M, pos, law)
                if A is None: print(f"  {nm:14s} {why} deg"); rows[nm] = why; continue
                r, p = w.rate(A, M, pos); rows[nm] = dict(amp_deg=degrees(A), rate=r, **{k.replace(' ', '_'): v for k, v in p.items()})
                print(f"  {nm:14s} {degrees(A):6.1f}  {r:+7.2f} = " + " ".join(f"{p.get(k, 0):+7.2f}" for k in ("spring", "spring weight", "poise", "staff in its hole", "escapement")))
            R[name][when] = rows
    w.lever = escmap.load("map_back")
    # a timing machine hears the first knock and the loudest, the tooth landing after the drop, and works the amplitude out from the 44 degrees between them
    t = [next(e["t_ms"] for e in escmap.read()["tick_270_back"][s]["events"] if e["event"] == "next tooth lands on the other stone") for s in ("entry", "exit")]
    R["machine_over_true"] = mt = degrees(radians(22) / np.sin(w.om * np.mean(t) * 1e-3 / 2)) / 270
    print(f"\nAt a true 270 deg the loudest knock comes {np.mean(t):.2f} ms after the first, so a timing machine prints {270*mt:.0f}: it reads {1-mt:.1%} low. Below, my amplitudes are given as it would print them.")
    print("Against real 6497s read by others (validation/outside/bench_readings.csv; lift angle corrected to 44; nothing here was tuned to them):")
    import csv
    rd = list(csv.DictReader(l for l in open(HERE.parents[1] / "validation/outside/bench_readings.csv") if not l.startswith("#"))); R["outside"] = []
    for W in ("W01", "W02"):
        for hr, when in (("0", "full wind"), ("24", "24 h"), ("not said", "full wind")):
            z = [r for r in rd if r["watch"] == W and r["hours_since_winding"] == hr and r["amplitude_at_44"]]
            fl, vt = [r for r in z if r["position"] in ("DU", "DD")], [r for r in z if r["position"] in ("CU", "CD", "CL", "CR")]
            if not fl or not vt: continue
            m = lambda q, k: float(np.mean([float(r[k]) for r in q]))
            real = [m(fl, "amplitude_at_44"), m(vt, "amplitude_at_44"), m(fl, "rate_s_per_day") - m(vt, "rate_s_per_day"), np.ptp([float(r["rate_s_per_day"]) for r in z])]
            print(f"  {W}, winding {hr:8s}   real watch: lying {real[0]:.0f}, standing {real[1]:.0f} deg, lying less standing {real[2]:+.1f} s/day, spread of six {real[3]:.1f}")
            for name in ("Q 200", "spin-down", "solved"):
                q = R[name][when]; st = [q[k] for k in VERT]
                if isinstance(q["CH dial up"], str) or any(isinstance(x, str) for x in st): print(f"      {name:32s} over 360 deg"); continue
                al = [q[k]["rate"] for k in POS]; mine = [mt * q["CH dial up"]["amp_deg"], mt * np.mean([x["amp_deg"] for x in st]), q["CH dial up"]["rate"] - np.mean([x["rate"] for x in st]), np.ptp(al)]
                R["outside"].append([W, hr, name, real, mine]); print(f"      {name:32s} lying {mine[0]:.0f}, standing {mine[1]:.0f} deg, lying less standing {mine[2]:+.1f}, spread {mine[3]:.1f}")
    print("\nHow far the unknown direction of the heavy spot moves the four standing positions (Q 200, full wind):")
    R["heavy_spot"] = {}
    for h in range(0, 360, 45):
        w.heavy = radians(h); v = []
        for nm in VERT:
            A, _ = w.amplitude(w.M0, nm, 200); v.append(w.rate(A, w.M0, nm)[0])
        R["heavy_spot"][h] = v; print(f"  heavy spot at {h:3d} deg: " + "  ".join(f"{n.split()[0]} {x:+6.2f}" for n, x in zip(VERT, v)) + f"   spread {max(v)-min(v):5.2f}")
    w.heavy = 0.0
    print("\nAveraging against exact quadrature, conservative part only (s/day):"); R["exact"] = []
    for pos in (None, "3H crown up", "12H"):
        for d in (180, 250, 300):
            e, a = w.exact(radians(d), pos); A = radians(a); t = w.tab[pos]
            av = day(w.s, t, A) + (0 if pos is None else 86400 * w.p * G / w.k * j1(A) / A * np.cos(np.arctan2(VERT[pos][1], VERT[pos][0]) - w.heavy))
            R["exact"].append([str(pos), d, av, e]); print(f"  {str(pos or 'lying'):12s} {d} deg: averaging {av:+8.3f}  exact {e:+8.3f}")
    print("\nIsochronism lying flat, by letting the spring down (Q 200):"); R["isochronism"] = []
    for fr in (1.1, 1.0, 0.9, 0.8, 0.7, 0.6):
        A, why = w.amplitude(w.M0 * fr, None, 200)
        if A is None: continue
        r, p = w.rate(A, w.M0 * fr, None); R["isochronism"].append([w.M0 * fr * 1e3, degrees(A), r, p["spring"], p["escapement"]])
        print(f"  {w.M0*fr*1e3:6.2f} N mm  {degrees(A):6.1f} deg  {r:+7.2f}  (spring {p['spring']:+7.2f}, escapement {p['escapement']:+7.2f})")
    if live:
        w.soft = Watch(end="play", dog_deg=14.0); R["lying_minus_standing"] = L = switches(w, live)
        print("\nLying less standing: one named difference after another taken over from the engine (each row keeps the ones numbered above it)")
        for hr, q in L.items():
            print(f"{hr:>3s} h                                                lying  standing   lying less standing, s/day    of it: spring  escapement")
            for nm, g in q["rows"]: print(f"  {nm:50s}{g['lying']:7.1f} {g['standing']:8.1f} {g['gap']:12.2f}   {g['parts']['spring']:+28.2f} {g['parts']['escapement']:+10.2f}")
            e = q["engine"]; print(f"  {'the live engine':50s}{e['lying']:7.1f} {e['standing']:8.1f} {e['gap']:12.2f}")
            print("  last row against the engine, position by position: " + "  ".join(f"{k.split()[0]} {q['rows'][-1][1]['rates'][k]:+.2f}/{e['rates'][k]:+.2f}" for k in q["rows"][-1][1]["rates"]))
    (HERE / "rate2.json").write_text(json.dumps(R, indent=1, default=float) + "\n"); print(f"\nwrote rate2.json in {time.time()-t0:.0f} s")


if __name__ == "__main__":
    main()
