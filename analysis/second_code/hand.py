#!/usr/bin/env python3
"""The governing numbers, one line of arithmetic each. Writes ../hand.md and hand.json.

Inputs are movement.yaml rows and the table ASSUMED below. Nothing here integrates anything.
"""
import json
from math import pi, sqrt, sin, cos, tan, asin, atan, degrees, radians, log
from pathlib import Path
import numpy as np
from scipy.special import j1, kv
from inputs import si, raw, G

HERE = Path(__file__).resolve().parent
P, R = si(), raw()
L, J = [], {}


def say(s=""):
    L.append(s)


def row(name, formula, value, unit, digits=4, key=None):
    say(f"| {name} | {formula} | **{value:.{digits}g}** {unit} |")
    if key:
        J[key] = {"value": value, "unit": unit}
    return value


def table():
    say(); say("| quantity | sum | result |"); say("|---|---|---|")


def y(g, k):
    r = R[g][k]
    return f"{r['v']} {r.get('unit', '')}".strip() + f" [{r['src']}]"


# Inputs that movement.yaml does not hold. Every one is mine, with its reason.
A = {
    "mu_pivot": (0.12, "", "assumed, balance pivots, steel on ruby with 9010; same as the stones"),
    "pivot_end_radius": (0.15, "mm", "assumed, dome on the end of a balance pivot"),
    "pivot_flat_radius": (0.035, "mm", "assumed, polished flat most watchmakers leave on the end, about 2/3 of the pivot"),
    "brass_density": (8500.0, "kg/m3", "handbook value, for the rim"),
    "rim_share": (0.93, "", "assumed, share of the inertia that sits in the rim, the rest in arms, staff and roller"),
    "barrel_tooth_width": (0.40, "mm", "assumed, thickness of the barrel's toothed edge"),
    "ogive_factor": (2.0, "", "assumed, radius of the wheel tooth's rounded flank in modules, as in BS 978 type teeth"),
    "E_brass": (105.0, "GPa", "handbook value"),
    "E_steel": (210.0, "GPa", "handbook value"),
    "E_ruby": (400.0, "GPa", "handbook value for corundum, 380 to 420"),
    "air_density": (1.20, "kg/m3", "dry air, 20 C, 1013 hPa"),
    "air_viscosity": (1.81e-5, "Pa s", "air at 20 C"),
}
a = {k: v[0] for k, v in A.items()}

bph = P["beat"]["beats_per_hour"] * 3600
beats = bph / 3600
f = beats / 2
w = 2 * pi * f
T = {k: int(v) if float(v).is_integer() else v for k, v in P["train"].items()}
ms, B, H, E = P["mainspring"], P["balance"], P["hairspring"], P["escapement"]
I, m = B["inertia"], B["mass"]
rp = B["pivot_diameter"] / 2
A300 = radians(300)

say("# The governing numbers, by hand")
say()
say("Written by `analysis/second_code/hand.py` from `movement.yaml`, so the sums follow the file. Run it again after any change.")
say("Every input carries its label: published, measured, computed or assumed. SI units inside, bench units in the results.")
say("The author had not read `engine/` when this was written.")
say()
say("## Inputs that are not in movement.yaml"); say()
say("| input | value | why |"); say("|---|---|---|")
for k, (v, u, why) in A.items():
    say(f"| {k} | {v} {u} | {why} |")

say(); say("## 1. Train and beat")
table()
r1 = T["barrel"] / T["centre_pinion"]; r2 = T["centre_wheel"] / T["third_pinion"]
r3 = T["third_wheel"] / T["fourth_pinion"]; r4 = T["fourth_wheel"] / T["escape_pinion"]
row("hours for one barrel turn", f"{T['barrel']}/{T['centre_pinion']} (centre wheel turns once an hour)", r1, "h", key="barrel_turn_h")
row("centre to fourth", f"{T['centre_wheel']}/{T['third_pinion']} x {T['third_wheel']}/{T['fourth_pinion']}", r2 * r3, "(60 = seconds hand)", key="centre_to_fourth")
i = row("barrel to escape wheel", f"{r1:.4g} x {r2:.4g} x {r3:.4g} x {r4:.4g}", r1 * r2 * r3 * r4, "", 6, key="ratio_barrel_escape")
bh = row("beats an hour", f"{r2*r3:.4g} x {r4:.4g} x 2 x {T['escape_wheel']}", r2 * r3 * r4 * 2 * T["escape_wheel"], "1/h", 6, key="beats_per_hour")
row("angular frequency of the balance", f"2 pi x {f:.4g} Hz", w, "rad/s", key="omega")
if abs(bh / bph - 1) > 1e-6:
    say(); say(f"**The train gives {bh:.6g} beats an hour but the balance is asked for {bph:.6g}. This is not one watch.**")

say(); say("## 2. Barrel to escape wheel")
S = ms["length"] * ms["thickness"]
Rb, ra = ms["barrel_bore"] / 2, ms["arbor_core_diameter"] / 2
n_un = (Rb - sqrt(Rb**2 - S / pi)) / ms["thickness"]
n_wd = (sqrt(ra**2 + S / pi) - ra) / ms["thickness"]
table()
turns = row("turns the spring can give", f"coils wound {n_wd:.2f} minus coils against the wall {n_un:.2f}, from length x thickness = {S*1e6:.1f} mm2", n_wd - n_un, "turns", 3, "barrel_turns")
row("so it runs at most", f"{turns:.2f} x {r1:.3f} h", turns * r1, "h (published minimum %g)" % (ms["power_reserve_min_h"] / 3600), 3, "reserve_h")
M0, M24 = ms["torque_half_turn_let_down_max"], ms["torque_24h_min"]
sig = 6 * M0 / (ms["width"] * ms["thickness"]**2)
row("bending stress in the mainspring at that torque", "6 M / (b h^2), elastic", sig / 1e6, "MPa (a plastic section reads 2/3 of this)", 3, "mainspring_stress_MPa")
t24 = 24 / r1
slope = (M0 - M24) / (t24 - 0.5)
t_res = ms["power_reserve_min_h"] / 3600 / r1
Mend = M0 - slope * (t_res - 0.5)
row("fall of torque per barrel turn", f"({M0*1e3:.2f} - {M24*1e3:.2f}) / ({t24:.2f} - 0.5) turns", slope * 1e3, "N mm/turn", 3)
Wst = 2 * pi * t_res * (M0 + slope * 0.5 + Mend) / 2
row("energy given in the published reserve", f"2 pi x {t_res:.2f} turns x mean of {(M0+slope*0.5)*1e3:.1f} and {Mend*1e3:.1f} N mm (straight line, assumed)", Wst, "J", 3, "mainspring_energy_J")
row("mean power leaving the barrel", "energy / reserve", Wst / ms["power_reserve_min_h"] * 1e6, "uW", 3, "mean_power_uW")
import csv
pos = {r[0]: (float(r[1]), float(r[2])) for r in csv.reader(l for l in open(HERE.parents[1] / "validation/outside/arbor_positions.csv") if not l.startswith("#")) if r[0] != "arbor"}
cdist = lambda p, q: sqrt((pos[p][0] - pos[q][0])**2 + (pos[p][1] - pos[q][1])**2) * 1e-3
TP = P["train_pivots"]; mt, mp = TP["friction_teeth"], TP["friction_pivots"]
eta_tr, parts, back = 1.0, [], 1.0
arb = ("barrel", "centre", "third", "fourth", "escape")
teeth = ((T["barrel"], T["centre_pinion"]), (T["centre_wheel"], T["third_pinion"]), (T["third_wheel"], T["fourth_pinion"]), (T["fourth_wheel"], T["escape_pinion"]))
for n_, (z1, z2) in enumerate(teeth):
    rpn = cdist(arb[n_], arb[n_ + 1]) * z2 / (z1 + z2)              # pitch radius of the driven pinion
    rpv = (TP[arb[n_ + 1]][0] + TP[arb[n_ + 1]][1]) / 4 * 1e-3      # mean pivot radius of that arbor
    lt = mt * pi * (1 / z1 + 1 / z2); lp = mp * rpv / rpn
    if n_ == 0: lp += mp * TP["barrel"][0] / 2 * 1e-3 / (rpn * z1 / z2)
    parts.append(f"{1-lt-lp:.3f}"); eta_tr *= 1 - lt - lp; back *= (1 + lt + lp) / (1 - lt - lp)
row("train efficiency", f"each mesh loses mu pi (1/z1 + 1/z2) at the teeth (mu {mt}) and mu r_pivot/r_pinion at the pivots (mu {mp}, radii from train_pivots and the arbor positions): " + " x ".join(parts), eta_tr, "", 3, "train_efficiency")
row("the lever pushing the train back, over the train pushing on", "same friction, turned round: product of (1 + loss) / (1 - loss) over the meshes. Added on 2026-12-24 after the comparison with the live engine asked for it", back, "", 3, "train_back_ratio")
Te0 = row("escape torque, half a turn down, no loss", f"{M0*1e3:.2f} N mm / {i:.0f}", M0 / i, "N m", 4, "escape_torque_ideal")
Te = row("escape torque with that train", f"x {eta_tr:.3f}", Te0 * eta_tr, "N m", 4, "escape_torque")
beta = 2 * pi / T["escape_wheel"] / 2
Eb0 = row("work per beat at the escape wheel, no loss", f"x {degrees(beta):.0f} deg", Te0 * beta * 1e6, "uJ", 4, "work_per_beat_ideal_uJ") * 1e-6
Eb = row("work per beat with that train", "", Te * beta * 1e6, "uJ", 4, "work_per_beat_uJ") * 1e-6

say(); say("## 3. What the balance needs")
_e = json.loads((HERE / "escapement2.json").read_text()) if (HERE / "escapement2.json").exists() else None
eff2, eff0, heard = 0.445, 0.495, 11.2
if _e:
    eff2, eff0 = [(_e[k]["entry"]["eff"] + _e[k]["exit"]["eff"]) / 2 for k in ("tick_270_back", "tick_270")]
    heard = sum(next(x["t_ms"] for x in _e["tick_270_back"][s_]["events"] if x["event"] == "next tooth lands on the other stone") for s_ in ("entry", "exit")) / 2
k = I * w * w
E300 = 0.5 * k * A300**2
table()
row("hairspring stiffness k", f"I w^2 = {I*1e10:.4g} mg cm2 [{R['balance']['inertia']['src']}] x {w:.3f}^2", k, "N m/rad", 4, "k")
row("the same in CGS", "k x 1e7", k * 1e7, "dyn cm/rad", 4)
row("balance energy at 300 deg", "k A^2 / 2", E300 * 1e6, "uJ", 4, "E300_uJ")
qn = pi * E300 / Eb
row("Q x lever efficiency at 300 deg", "pi E300 / (work per beat with train loss)", qn, "", 4, "Q_times_eta")
for eta in (0.25, 0.30, 0.35, 0.40):
    row(f"Q if the lever passes {eta:.0%}", f"{qn:.1f} / {eta}", qn / eta, "", 3, f"Q_eta{int(eta*100)}")
A320 = radians(320)
row("Q x efficiency at ETA's upper limit, 320 deg", "same sum at 320 deg", qn * (A320 / A300)**2, "", 4)
say()
q320 = qn * (A320 / A300)**2
say(f"**Is that Q believable? Only just.** At ETA's highest torque and highest amplitude the watch needs Q x efficiency = {q320:.0f}. With Q = 300 the lever must pass {q320/300:.0%},")
say(f"with Q = 200 it must pass {q320/200:.0%}. Published lever efficiencies (25% to 50%) allow the first and not the second; escapement2.py, which leaves out")
say(f"the lever's own pivots, oil drag and worn corners, gives {eff2:.0%} (and gave {eff0:.0%} before it knew that the train pushes back harder than it pushes on). A train better than {eta_tr:.0%} asks for less of both.")
say()
say("Sources for Q. \"The quality factor of classical balance spring oscillators barely surpasses 200\" (Thalmann, Kahrobaiyan, Vardi, Henein, Flexure Pivot")
say("Oscillator With Intrinsically Tuned Isochronism, J. Mech. Design 142, 075001, 2020, p. 1). Without air \"it was increased from 300 to 450 for a balance and")
say("hairspring in 99.8% vacuum\" (Thalmann and Henein, Design of a Flexure Rotational Time Base With Varying Inertia, J. Mech. Design, 2021, footnote 3, which")
say("quotes a Cartier press release of 2012). SJX, Quantifying Performance and Trade-Offs in Movement Design, 2020, takes 200 standing and 300 lying flat, and found")
say("published lever efficiencies from 25% to 50%.")
say()
say("**What was predicted and what was not.** On 2026-12-24, with `balance.inertia` still 16 mg cm2, this sum gave Q = 50 and a wanted inertia of")
say("45 to 63 mg cm2 (assumed: Q = 200, lever 25 to 35%, train 85%, 300 deg). It was sent before its author had read the 1981 Unitas sheet,")
say("which prints 63. But it stood on two wrong inputs: a guessed barrel of 78 teeth, and a torque of 21.08 N mm that ETA corrected to 19.13 in 2012.")
lo, hi = [200 * 19.13e-3 / 4400 * radians(12) * 0.85 * e_ / pi / (0.5 * (5 * pi)**2 * A300**2) * 1e10 for e_ in (0.25, 0.35)]
say(f"With both put right the same sum, same assumptions, gives {lo:.0f} to {hi:.0f}, and 63 lies above that range. So the sum killed 16 fairly, but it did not find 63.")
say(f"The guess that was off is the lever: escapement2.py gives a clean lever at friction 0.12 {eff2:.0%}, not 25 to 35%, and with that Q = 200 asks for")
mid = 200 * 19.13e-3 / 4400 * radians(12) * eta_tr * eff2 / pi / (0.5 * (5 * pi)**2 * A300**2) * 1e10
say(f"{mid:.0f} mg cm2 with the train efficiency above. That was worked out after 63 was known, so it explains and does not predict.")
say("Read the other way, the published 63 fixes only the product above: Q and lever efficiency together, not either alone.")
say("A second watch makes 63 plausible: the Minerva 16.29 (18000, balance 14.5 mm) is listed at 59 mg cm2")
say("(masterhorologer.com, 2021, seen in a search excerpt, not on the maker's page).")
J["inertia_predicted_v0_mgcm2"] = {"value": [45, 63], "unit": "mg cm2"}
J["inertia_predicted_counted_train_mgcm2"] = {"value": [lo, hi], "unit": "mg cm2"}

say(); say("## 4. Hairspring")
table()
rm = (H["outer_radius"] + H["collet_radius"]) / 2
Ls = row("active length", f"2 pi x {H['turns']} x mean radius {rm*1e3:.3f} mm", 2 * pi * H["turns"] * rm * 1e3, "mm", 4, "spring_length_mm") * 1e-3
e = (12 * k * Ls / (H["young"] * H["height"]))**(1 / 3)
row("thickness that gives k", "(12 k L / (E h))^(1/3)", e * 1e3, "mm", 4, "spring_thickness_mm")
row("one micron of thickness is worth", "86400 x 3/2 x (1 um / e)", 86400 * 1.5 * 1e-6 / e, "s/day", 3, "s_per_day_per_um")
row("one hundredth of a millimetre of active length", "86400 x 1/2 x (0.01 / L)", 43200 * 1e-5 / Ls, "s/day", 3, "s_per_day_per_10um_length")
msp = H["density"] * Ls * H["height"] * e
row("spring mass", "density x L x h x e", msp * 1e6, "mg", 3, "spring_mass_mg")
row("bending stress at 300 deg", "E e A / (2 L)", H["young"] * e * A300 / 2 / Ls / 1e6, "MPa", 3, "spring_stress_MPa")
pitch = (H["outer_radius"] - H["collet_radius"]) / H["turns"]
row("gap between coils at rest", "pitch minus thickness", (pitch - e) * 1e3, "mm", 3, "coil_gap_mm")

say(); say("## 5. One tick, and the speed of things")
table()
Om = A300 * w
row("peak speed of the balance at 300 deg", "A w", Om, "rad/s", 4, "omega_peak")
Ro = B["outer_diameter"] / 2
U = row("peak rim speed", f"x {Ro*1e3:.2f} mm", Om * Ro, "m/s", 3, "rim_speed")
la = P["beat"]["lift_angle"]
row("time to cross the 44 deg lift at 300 deg", "(2/w) asin(22/300)", 2 / w * asin(la / 2 / A300) * 1e3, "ms", 3, "tick_ms_300")
row("the same at 270 deg", "", 2 / w * asin(la / 2 / radians(270)) * 1e3, "ms", 3, "tick_ms_270")
row("the same at 180 deg", "", 2 / w * asin(la / 2 / radians(180)) * 1e3, "ms", 3, "tick_ms_180")
say()
A5 = degrees(la / 2 / sin(w * 2.5e-3))
say(f"We had started from a tick of five thousandths of a second. For this watch the lift takes about nine: a 5 ms crossing would need {A5:.0f} deg of amplitude.")

say(); say("## 6. Loads at the balance pivots")
W = m * G
Es = 1 / ((1 - 0.3**2) / a["E_steel"] + (1 - 0.27**2) / a["E_ruby"]) * 1e9
Rd = a["pivot_end_radius"] * 1e-3
aH = (3 * W * Rd / 4 / Es)**(1 / 3)
table()
row("weight on the lower cap jewel", f"{m*1e6:.0f} mg [{R['balance']['mass']['src']}] x 9.81", W * 1e3, "mN", 3, "balance_weight_mN")
row("contact radius of a domed end", "(3 W R / 4 E*)^(1/3)", aH * 1e6, "um", 3, "cap_contact_um")
row("Hertz peak pressure, domed end", "3 W / (2 pi a^2)", 1.5 * W / pi / aH**2 / 1e6, "MPa", 3, "cap_hertz_MPa")
rf = a["pivot_flat_radius"] * 1e-3
row("mean pressure on a polished flat instead", "W / (pi r^2)", W / pi / rf**2 / 1e6, "MPa", 3)
Tf = 2 / 3 * a["mu_pivot"] * W * rf
Td = 3 * pi / 16 * a["mu_pivot"] * W * aH
Tv = a["mu_pivot"] * W * rp
row("friction torque lying, flat end", "2/3 mu W r", Tf * 1e9, "nN m", 3, "friction_flat_nNm")
row("friction torque lying, domed end", "3 pi/16 mu W a", Td * 1e9, "nN m", 3)
row("friction torque standing", "mu W r_pivot", Tv * 1e9, "nN m", 3, "friction_vertical_nNm")

say(); say("## 7. Air")
nu = a["air_viscosity"] / a["air_density"]
hr = P["stack"]["balance_rim_height"]; wr = 0.5e-3
for _ in range(40):
    wr = a["rim_share"] * I / (2 * pi * a["brass_density"] * hr * (Ro - wr / 2)**3)
rmid = Ro - wr / 2
area = 4 * pi * rmid * (hr + wr)
Um = Om * rmid
table()
row("radial width of the rim that gives the inertia", f"{a['rim_share']} I / (2 pi rho h r^3), h = {hr*1e3:.2f} mm [measured]", wr * 1e3, "mm", 3, "rim_width_mm")
row("Reynolds number on the rim height", "U h / nu", U * hr / nu, "", 3, "Re_rim")
row("Reynolds number of the disc", "A w R^2 / nu", Om * Ro**2 / nu, "", 3, "Re_disc")
ds = row("oscillating (Stokes) layer", "sqrt(2 nu / w)", sqrt(2 * nu / w) * 1e3, "mm", 3, "stokes_layer_mm") * 1e-3
row("layer at full speed (rotating disc)", "sqrt(nu / (A w))", sqrt(nu / Om) * 1e3, "mm", 3)
tauS = a["air_viscosity"] / ds * Um
lossS = tauS * Um * area * (1 / beats) * 0.5
tauK = 0.616 * a["air_density"] * rmid * sqrt(nu * Om**3)
lossK = tauK * Um * area * (1 / beats) * 0.4577
row("loss per beat, thin Stokes layer all round the rim", "(mu/delta) U^2 x wetted area x half a beat", lossS * 1e6, "uJ", 3, "air_loss_stokes_uJ")
row("loss per beat, von Karman disc layer", "0.616 rho r sqrt(nu Omega^3) x U x area x 0.458 beat", lossK * 1e6, "uJ", 3, "air_loss_karman_uJ")
row("the same sum as a torque, turning steadily at 100 rad/s", "0.616 rho r^2 sqrt(nu 100^3) x area", 0.616 * a["air_density"] * rmid**2 * sqrt(nu * 1e6) * area, "N m", 3, "air_torque_100")
row("Q from air alone, the larger of the two", "pi E300 / loss", pi * E300 / max(lossS, lossK), "", 3, "Q_air")
say()
say("Outside check: Q going from 300 to 450 when the air is pumped out means air alone is worth 1/(1/300 - 1/450) = 900 for that (different) watch.")
say("The rim is thin beside the layer (1.4 mm), so the flat plate sum reads low, and the arms, the spring and the near plate are left out.")

say(); say("## 8. Where the energy goes at 300 degrees, per beat")
table()
sw = 2 * A300
lf, lv = Tf * sw, Tv * sw
air = max(lossS, lossK)
row("supply, lever at 30%", "0.30 x work per beat", 0.30 * Eb * 1e6, "uJ", 3, "supply30_uJ")
row("air", "above", air * 1e6, "uJ", 3)
row("pivot end, lying", "flat end torque x 600 deg", lf * 1e6, "uJ", 3, "loss_flat_uJ")
row("pivot sides, standing", "standing torque x 600 deg", lv * 1e6, "uJ", 3, "loss_vertical_uJ")
row("Q lying by this budget", "pi E300 / (air + end)", pi * E300 / (air + lf), "", 3, "Q_flat_budget")
row("Q standing by this budget", "pi E300 / (air + sides)", pi * E300 / (air + lv), "", 3, "Q_vertical_budget")


def amp(M, fr, eta):
    s = M / i * eta_tr * beta * eta
    g = lambda x: air * (x / A300)**2.5 + fr * 2 * x - s
    lo_, hi_ = 0.0, 20.0
    for _ in range(80):
        mid = (lo_ + hi_) / 2
        lo_, hi_ = (mid, hi_) if g(mid) < 0 else (lo_, mid)
    return degrees(lo_)


for nm, M, fr, lim, key in (("amplitude lying, full wind", M0, Tf, "ETA: at most 320", "amp_flat_full"), ("amplitude standing, after 24 h", M24, Tv, "ETA: at least 180", "amp_vert_24h")):
    lo_, hi_ = amp(M, fr, .25), amp(M, fr, .35)
    say(f"| {nm} | supply = air + friction, lever 25 to 35% | **{lo_:.0f} to {hi_:.0f}** deg ({lim}) |")
    J[key] = {"value": [lo_, hi_], "unit": "deg"}

say()
say("**This budget does not close.** The losses counted here are too small: they give more amplitude lying flat than ETA allows, and a Q above the published")
say(f"values. At 300 deg a Q of 300 loses {pi*E300/300*1e6:.3f} uJ a beat, and air plus pivot end add to {(air+lf)*1e6:.3f}. Either the lever passes less than 25%,")
say("or there is loss not counted: near walls, arms and spring in the air, pivot sides rubbing while lying flat, more friction than 0.12, oil, the spring metal.")
say("A model that reaches 300 deg does so by choosing one of these. It must say which.")

say()
say("### The same budget with a measured balance")
say()
say("Opened on 2026-12-24 after the predictions in rate2.json had been committed (13b8424). Naperkoski (Virginia Tech, 2022, printed p. 69, Table 6) filmed the balance of a")
say("real 6497-1 running down without its spring: `validation/outside/spin_down_6497.csv`. The balance lay with its dial side down (PDF p. 69 and 70).")
sd = np.array([[float(x) for x in l.split(",")] for l in open(HERE.parents[1] / "validation/outside/spin_down_6497.csv") if l[0].isdigit()])
c1, c0 = np.polyfit(sd[:, 1], sd[:, 2], 1)
table()
row("slowing down per speed, and at rest", f"straight line through the rows: {c1:.4f} /s x speed + {c0:.3f} rad/s2", c1, "1/s", 3, "spin_c1"); J["spin_c0"] = {"value": c0, "unit": "rad/s2"}
row("friction torque that remains at rest", f"I x {c0:.3f}", I * c0 * 1e9, "nN m (flat pivot end above: %.2f)" % (Tf * 1e9), 3)
vs_ = lambda x: I * c1 * (x * w)**2 / beats / 2
fr_ = lambda x: I * c0 * 2 * x
row("loss that grows with speed, at 300 deg", "I c1 (A w)^2 x half a beat", vs_(A300) * 1e6, "uJ a beat (air sum above: %.3f)" % (air * 1e6), 3, "loss_spin_viscous_uJ")
qs = row("Q lying flat at 300 deg from the measurement", "pi E300 / (both losses)", pi * E300 / (vs_(A300) + fr_(A300)), "", 3, "Q_spin_down")
need = (vs_(A320) + fr_(A320)) / Eb0
row("share of the barrel's work that may reach the balance at ETA's 320 deg", "losses at 320 / work per beat without loss", need * 100, "%", 3, "share_needed_320_pct")
row("which leaves the lever", f"divided by the train's {eta_tr:.3f}", need / eta_tr * 100, "%", 3, "lever_needed_320_pct")
say()
say(f"**Said in the open: the thin layer sum catches {air/vs_(A300):.0%} of the loss that grows with speed, and misses {1-air/vs_(A300):.0%}.** That balance turned without hairspring and without lever, so")
say("the missing part is neither spring metal nor lever, and oil sheared in the pivots is a fiftieth of it. It is air.")
_a = json.loads((HERE / "air2.json").read_text()) if (HERE / "air2.json").exists() else None
if _a:
    _s = _a["steady_total"]; _o = _a["steady"]["open"]["rows"][0][1]
    say(f"**Found since, by calculation:** air2.py solves the air round the ring. At 100 rad/s the ring in the open takes {_o*1e9:.1f}, with the plate and cock beside it {_s[0][1]*1e9:.1f},")
    say(f"with the three arms {(_s[0][1]+_s[0][2])*1e9:.1f}e-9 N m, against {_s[0][3]*1e9:.1f} measured: {(_s[0][1]+_s[0][2])/_s[0][3]:.0%}. At 60 and 20 rad/s it is {(_s[1][1]+_s[1][2])/_s[1][3]:.0%} and {(_s[2][1]+_s[2][2])/_s[2][3]:.0%}. I had predicted 70%, 55 to 90, and was too low.")
    say("What is still short below 60 rad/s does not fade with speed, about 3 nN m, so it is rubbing at the pivot end and not air.")
    say(f"A second solver by another worker (`analysis/air`) agrees within a few percent, both steady and swinging: {sum(_a['swing_watch']['whole circle'])*1e10:.2f}e-10 N m s here for the watch at 270 deg, {_a['movement_yaml_air']*1e10:.2f}e-10 there.")
say()
read_low = degrees(radians(22) / np.sin(w * heard * 1e-3 / 2)) / 270; At = A320 / read_low; need2 = (vs_(At) + fr_(At)) / Eb0
table()
row("what a timing machine prints, over the true swing", f"it takes {heard:.2f} ms (first knock to the loudest, escapement2.py at 270 deg) for 44 deg", read_low, "", 3, "machine_over_true")
row("true swing when it prints ETA's 320 deg", f"320 / {read_low:.3f}", degrees(At), "deg", 3, "true_at_320")
row("share the lever must then pass", "losses at that swing / work per beat / train", need2 / eta_tr * 100, "%", 3, "lever_needed_true_pct")
say()
say(f"So with the measured loss a lever that passes {need/eta_tr:.0%} to {need2/eta_tr:.0%} reaches ETA's limit, near the 36, 40 and 43% others state (`validation/outside/losses.csv`).")
say(f"escapement2.py gives {eff2:.0%} at friction 0.12. With a measured balance the budget closes, and no friction above 0.12 is needed for it.")

say(); say("## 9. Barrel tooth on centre pinion")
cd = cdist("barrel", "centre") * 1e3
mod = 2 * cd / (T["barrel"] + T["centre_pinion"])
rbp = mod * T["barrel"] / 2 * 1e-3
F = M0 / rbp
Eb_ = 1 / ((1 - 0.3**2) / a["E_steel"] + (1 - 0.34**2) / a["E_brass"]) * 1e9
Rc = a["ogive_factor"] * mod * 1e-3
bw = a["barrel_tooth_width"] * 1e-3
table()
row("module", f"2 x {cd:.3f} mm / {T['barrel']+T['centre_pinion']} [centre distance measured, validation/outside/arbor_positions.csv]", mod, "mm", 4, "module_barrel")
row("tooth force, half a turn down", f"torque / {rbp*1e3:.3f} mm", F, "N", 3, "tooth_force_N")
row("Hertz line pressure", "sqrt(F E* / (pi b R)), radial pinion flank", sqrt(F * Eb_ / pi / bw / Rc) / 1e6, "MPa", 3, "tooth_hertz_MPa")
say()
say("Hard brass begins to yield below the surface at about 1.7 times its yield strength, near 700 to 800 MPa. The width and the flank radius are assumed, so read this as: close to the limit, one tooth pair carrying everything.")

say(); say("## 10. What moves the rate")
say()
say("A small torque -P sin(theta - g) from gravity shifts the rate by 86400 (P/k) J1(A)/A x cos(g): the first harmonic of the disturbance over the first harmonic of the spring.")
table()
Pu = 1e-11 * G
for d in (180, 220, 270, 300):
    x = radians(d)
    row(f"1 ug cm of poise error at {d} deg", f"86400 x {Pu/k:.3g} x J1({x:.3f})/{x:.3f}", 86400 * Pu / k * j1(x) / x, "s/day, largest position", 3, f"poise_{d}")
pe = B["poise_error"]
row("offset of the centre of mass that the file's poise error means", f"{pe*1e11:.3g} ug cm / {m*1e6:.0f} mg", pe / m * 1e9, "nm", 3, "poise_offset_nm")
Ps = msp * H["collet_radius"]**2 / Ls
row("spring's own weight, ideal spiral, as a poise error", "m_s r_i^2 / L (only the inner end turns)", Ps * 1e11, "ug cm", 3, "spring_poise_ugcm")
for d in (180, 300):
    x = radians(d)
    row(f"which at {d} deg is worth", "as above", 86400 * Ps * G / k * j1(x) / x, "s/day, largest position", 3, f"spring_weight_{d}")
row("1 C, per 1e-6/C left uncancelled in the alloy", "86400 x 1/2 x 1e-6, of (dE/E + 3 a_spring - 2 a_balance)", 0.0432, "s/day/C", 3, "temp_per_ppm")
row("1 C, plain steel spring on a brass balance", "43200 x (-240 + 3x11.5 - 2x19) e-6", 43200 * (-240 + 34.5 - 38) * 1e-6, "s/day/C", 3, "temp_steel")
dI = a["air_viscosity"] / ds * area * rmid**2 / w
row("air dragged round with the balance", "Stokes layer: (mu/delta) A r^2 / w", dI * 1e10, "mg cm2", 3, "air_inertia_mgcm2")
row("1 hPa more pressure", "-86400 x 1/2 x dI/I x 1/2 x 1/1013", -86400 / 4 * dI / I / 1013, "s/day/hPa", 3, "rate_per_hPa")
say()
say("Outside checks. Pressure: US patent 11347187 gives \"0.01 to 0.02 seconds per day and per mm Hg\", that is 0.0075 to 0.015 s/day per hPa, and adds that a larger")
say("balance feels it less. Temperature: Nivarox grade 1 is said to stay within 0.5 s/day/C (forum and retail pages only); no figure for grade 2 was found.")

say(); say("## 11. Rows in movement.yaml that these sums turned down"); say()
re_ = E["escape_wheel_diameter"] / 2
disc = pi * re_**2 * E["escape_wheel_thickness"] * 7800
say(f"First guesses of 2026-12-24 01:44, all since replaced: balance 16 mg cm2 (now {I*1e10:.0f}); escape wheel 0.05 mg cm2, which is half a milligram of steel at the rim")
say(f"(now {E['escape_wheel_inertia']*1e10:.2f}; a quarter of a full disc of {disc*1e6:.0f} mg gives {0.25*disc*(0.75*re_)**2*1e10:.2f}); lever 0.10 (now {E['lever_inertia']*1e10:.2f}); poise error 0.4 ug cm, a centre of mass 26 nm off the axis")
say(f"(now {pe*1e11:.1f}, which is {pe/m*1e6:.3f} um); hairspring 0.035 mm thick (the sum above asks {e*1e3:.3f}, the drawing shows {H['thickness']*1e3:.3f}).")
say()
say("Still open: no row in movement.yaml says what the balance loses to air, oil and its pivots, though that number sets the amplitude (section 8).")

(HERE.parent / "hand.md").write_text("\n".join(L) + "\n")
(HERE / "hand.json").write_text(json.dumps(J, indent=1) + "\n")
print(f"wrote hand.md, {len(J)} numbers")
