"""Sheets 8 to 10: main plate, layout of the escapement with its worst cases, balance bearings with their shock settings."""
from common import *


# ------------------------------------------------------------------------------------------------ 8
def main_plate(d):
    s = Sheet(d, 8, "main_plate", "Main plate", "2:1, 4:1, 10:1"); rn = s.dim_runs; K = d.C.holes; A = d.G.layout.arbors; e = d.C.ends.main_plate; P = d.P.size; up = M.floors(d, True); dn = M.floors(d, False)
    v = View(s, (103, 97), 4); rings(v, up, MID); R = P.overall_diameter / 2; v.poly([(-R - .8, 0), (R + .8, 0)], THIN, "axis", False, layer="axis"); v.poly([(0, -R - .8), (0, R + .8)], THIN, "axis", False, layer="axis"); v.circle((0, 0), P.casing_diameter / 2, THICK)
    [v.circle((q.x, q.y), q.r, THICK) for q in K]; label(s, 103, 181, "Bridge side, 4:1", "x points to the crown, numbers as in the table")
    path = [A.fourth, A.escape, A.pallet, A.balance]; ext = lambda a, b, l: (a[0] + (a[0] - b[0]) / math.dist(a, b) * l, a[1] + (a[1] - b[1]) / math.dist(a, b) * l); pts = [ext(path[0], path[1], 1.7), *path, ext(path[3], path[2], 2.0)]; v.poly(pts, MID, "axis", False, layer="axis")
    for q, w_ in ((pts[0], (-3, -1.5)), (pts[-1], (2, 4))): c = v.p(q); s.text(c[0] + w_[0], c[1] + w_[1], "S", 3.6, "middle", free=True)
    for i, q in enumerate(K): beside(s, *v.p((q.x, q.y)), q.r * 4, str(i + 1))
    s.leader(v.p(pol(R, 122)), (56, 21), rn("Ø{P.size.overall_diameter:.2f}", "size.overall_diameter", "mp_thick", digits=2), side=-1); s.leader(v.p(pol(P.casing_diameter / 2, 58)), (149, 21), rn("Ø{P.size.casing_diameter:.2f}", "size.casing_diameter", "mp_thick", digits=2), side=1)
    # table of holes
    f = {"jewel": ("mp_bore_jewel", "mp_train"), "shock": ("mp_bore_jewel", "mp_escapement"), "arbor": ("mp_bore_pin", "mp_train"), "pin": ("mp_bore_pin", "mp_pin"), "thread": ("mp_bore_thread", "mp_rest"), "other": ("mp_bore_rest", "mp_rest")}
    row = lambda i, q: (str(i + 1), "{C.holes[%d].x:.3f}" % i, "{C.holes[%d].y:.3f}" % i, "{C.holes[%d].d:.3f}" % i, "{C.holes[%d].z0:.2f}" % i, "{C.holes[%d].z1:.2f}" % i, "", (q.who or "drawn by ETA, use not named"))
    s.table(186, 20, [("", 6, "start"), ("x", 13.5, "end"), ("y", 13.5, "end"), ("Ø", 10.5, "end"), ("from", 10, "end"), ("to", 10, "end"), ("", 2.5, "start"), ("for", 36, "start")], [row(i, q) for i, q in enumerate(K)], size=2.45, lead=3.52)
    # unfolded section
    k = 10; y = 209; x = 34 + 17; zc = -1.125; prev = None
    for j, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        L = math.dist(a, b); ang = math.atan2(b[1] - a[1], b[0] - a[0]); w = View(s, (x if j else 34, y), k, o=(0, zc)); x0 = x if j else 34; win = box(x0, y - 30, x0 + L * k, y + 30); ps = M.section(d, "main_plate", ang, (a[0], a[1], 0)); w.shape(ps, 45, 1.5, clip=win); x = x0 + L * k
    X = [34 + 17]; [X.append(X[-1] + math.dist(a, b) * k) for a, b in zip(path[:-1], path[1:])]; Y = lambda z: y - (z - zc) * k
    for xx, n in zip(X, ("fourth", "escape", "pallet", "balance")): s.line((xx, Y(.45)), (xx, Y(-2.75)), THIN, "axis", layer="axis"); s.text(xx, Y(.62), n, SMALL, "middle")
    v = View(s, (0, y), k, o=(0, zc)); num = lambda a: next(i for i, q in enumerate(K) if math.dist((q.x, q.y), a) < .01 and q.kind in ("jewel", "shock"))
    for a, xx in zip(path, X): i = num(a); v.dim((xx / k - K[i].r, e.z0), (xx / k + K[i].r, e.z0), -4, [], "x"); s.rich(xx, Y(e.z0) + 8.6, rn("Ø{C.holes[%d].d:.3f}" % i, "C", "mp_bore_jewel"), "middle")
    s.line((X[0] - 17 - 4, Y(0)), (X[0] - 17 - .7, Y(0)), THIN, layer="ext"); s.datum((X[0] - 17 - 2.5, Y(0)), -math.pi / 2, "A", 4); v.dim((3.4, e.z0), (3.4, e.z1), -5.5, rn("{C.ends.main_plate.h:.2f}", "stack.plate_thickness"), "y", t=-1)
    label(s, 103, 238, "S-S, 10:1, unfolded through four arbors")
    # floors, fits
    fl = sorted({round(q["z"], 3): sum(p["area"] for p in up if abs(p["z"] - q["z"]) < 1e-3) for q in up}.items(), key=lambda t: -t[0]); names = {}
    for key, n in (("balance_seat", "balance sink"), ("pallet_bridge_seat", "seat of the pallet bridge"), ("barrel_floor", "under the barrel"), ("roller_floor", "under the safety roller")): names[round(d.P.stack[key], 3)] = (n, key)
    idx = {round(q["z"], 3): i for i, q in enumerate(up)}; names.setdefault(next(z for z, a in fl if abs(z - (d.P.stack.train_jewel_low + .01)) < .002), ("over the train jewels", "train_jewel_low")); big = [(z, a) for z, a in fl if z in names]
    s.table(28, 247, [("Floors, height from A", 46, "start"), ("", 14, "end"), ("area mm²", 16, "end")], [(names[z][0], "{C.floors[%d].z:.3f}" % idx[z], "{sum(f.area for f in C.floors if abs(f.z-C.floors[%d].z)<.001):.0f}" % idx[z]) for z, a in big], size=2.6, lead=3.9)
    s.table(114, 247, [("Holes", 34, "start"), ("on Ø", 24, "end"), ("place Ø", 16, "end"), ("on", 14, "end")], [
        ("Escape, pallet, balance", "{up('mp_bore_jewel'):.0f} / {lo('mp_bore_jewel'):.3f}", "{up('mp_escapement'):.3f}", "A B C"), ("Centre, third, fourth, barrel", "{up('mp_bore_jewel'):.0f} / {lo('mp_bore_jewel'):.3f}", "{2*up('mp_train'):.3f}", "A B C"), ("Steady pins and posts", "+{up('mp_bore_pin'):.3f} / {lo('mp_bore_pin'):.0f}", "{2*up('mp_pin'):.3f}", "A B C"),
        ("Threads, core", "+{up('mp_bore_thread'):.2f} / {lo('mp_bore_thread'):.0f}", "{2*up('mp_rest'):.2f}", "A B C"), ("Rest", "±{up('mp_bore_rest'):.2f}", "{2*up('mp_rest'):.2f}", "A B C")], size=2.6, lead=3.9)
    s.frame(28, 275.5, ["flat", "{up('mp_flat'):.2f}"]); s.text(46, 279.4, "A", SMALL); s.frame(52, 275.5, ["parallel", "{up('mp_parallel'):.2f}", "A"]); s.text(76, 279.4, "pallet seat", SMALL); s.frame(96, 275.5, ["square", "{up('mp_upright'):.3f}", "A"]); s.text(123, 279.4, "escapement bores", SMALL)
    x, w_ = 296, 108; y = s.notes(x, 19, w_, "Where to hold it", [
        "A: the face the bridges stand on, z = 0. B: centre bore. C: fourth bore, which sets y = 0. Rest the plate on A, a pin in B, a flat pin in C. All three exist on the finished part and a jig can hold them.",
        "Heights count from A toward the balance side; the dial side is at {C.ends.main_plate.z0:.2f}. Bore B, C and the escapement in one setting."])
    y = s.notes(x, y, w_, "What matters", [
        "Escape to pallet, {hypot(G.layout.arbors.escape[0]-G.layout.arbors.pallet[0],G.layout.arbors.escape[1]-G.layout.arbors.pallet[1]):.3f}: {up('mp_escapement'):.2f} wrong takes up to {abs(T.change_for_each_limit.lock_exit.wheel_pallet):.2f}° of a lock of {G.escapement.angles_deg.lock:.1f}°. No other error in the watch costs as much. Zone Ø{up('mp_escapement'):.3f} on each bore keeps the pair inside it.",
        "Bore after plating, or allow {2*lo('ni_plate'):.0f} to {2*up('ni_plate'):.0f} µm on every diameter (assumed)."])
    y = s.notes(x, y, w_, "Surface and edges", [
        "Whole plate {part('main_plate').finish}. Bores Ra {up('ra_seat'):.1f}, no graining on A inside the bridge seats. Edges broken {lo('edge_break'):.2f} to {up('edge_break'):.2f}; no burr into a jewel bore."])
    y = s.notes(x, y, w_, "How to measure it", ["Coordinates on a measuring microscope, A down, zero in B, x axis through C. Expect {up('jig_reading'):.3f} mm (assumed). Bores with pin gauges in steps of {up('ew_bore'):.3f}."])
    y = s.notes(x, y, w_, "Open", ["Places are read off ETA's drawing, about {up('eta_reading'):.2f}. {len([q for q in C.holes if q.kind=='other'])} holes have a place and size there but no use we know. Whole plate: cad/step/parts/main_plate.step.gz."])
    k = 2; c = (350, 238 - R * k - 5.5); v = View(s, c, k, mirror=True); rings(v, dn, THIN * 1.4); v.circle((0, 0), R, MID); v.cross((0, 0), R + .6); s.text(350, 238.4, "Dial side, 2:1, crown to the left", 3.0, "middle")
    return s, ["{part('main_plate').material}", "none", "{part('main_plate').finish}", "broken {lo('edge_break'):.2f} to {up('edge_break'):.2f}, bores free of burr", GEN]


# ------------------------------------------------------------------------------------------------ 9
def escapement_layout(d):
    s = Sheet(d, 9, "escapement", "Escapement, layout and worst cases", "10:1, 50:1"); rn = s.dim_runs; X = d.G.escapement; W_, F, St, Ro, J = X.escape_wheel, X.fork, X.stones, X.roller, X.impulse_jewel; cw, cb = X.C_ep, X.C_pb; bank = rad(X.angles_deg.bank); th = rad(X.angles_deg.theta_first_touch)
    def state(v, phi, psi, theta, win=None, wt=THICK, fine=False):
        z = dict(clip=win); v.smooth(turned(W_.outline, psi, cw), w=wt, corner=22, **z)
        if win is None: [v.smooth(turned(w, psi, cw), w=MID) for w in W_.windows]
        v.smooth(turned(F.outline, phi), w=wt, corner=18, **z); [v.poly(turned(St[n].outline, phi), wt, fill=None if win is not None else "#ffffff", **z) for n in ("entry", "exit")]
        v.poly(turned(F.guard_pin.outline, phi), MID, "hidden", layer="line" if win is None else "ghost", **z); v.smooth(turned(Ro.safety_outline, theta, cb), w=MID if win is None else wt, corner=30, **z); v.poly(turned(J.outline, theta, cb), wt, **z)
        for b in ("left", "right"): v.poly(X.bankings[b].wall, wt, close=False, **z)
    v = View(s, (97, 55), 10, turn=-90); state(v, bank, St.entry.psi_rest_bank, th); v.circle(cb, Ro.table_radius, MID, "ghost", layer="ghost"); v.circle(cw, .35, MID); v.circle((0, 0), .19, MID); v.circle(cb, .24, MID)
    v.axis((0, cw[1] - 3.4), (0, cb[1] + 1.9)); [v.axis((-.8, c[1]), (.8, c[1])) for c in (cw, (0, 0), cb)]; label(s, 98, 103, "Tooth at rest on the entry stone, 10:1", "from the balance side; lever on its banking, jewel about to come back into the notch")
    v.dim(cw, (0, 0), -39, rn("{P.escapement.centre_distance_ep:.2f}", "1981:escapement/wheel to pallets|escapement.centre_distance_ep", "mp_escapement", digits=2), "x"); v.dim((0, 0), cb, -39, rn("{P.escapement.centre_distance_pb:.2f}", "1981:escapement/pallets to balance|escapement.centre_distance_pb", "mp_escapement", digits=2), "x")
    pv = v.p(turned([St.entry.locking_corner], bank)[0]); s.circle(pv, 5.5, MID, watch=False); s.text(pv[0] - 7, pv[1] - 4, "E", 3.8, "middle", free=True); bl = X.bankings.left.contact; c = v.p(bl); s.leader(c, (108, 21), [dict(t="banking", size=DIM)], side=-1); s.text(v.p(cb)[0] - 9.5, 76, "roller table", SMALL, "middle"); s.text(v.p(cw)[0] - 2, 91, "escape wheel", SMALL, "end")
    # stones, 50:1
    for n, x0, sg, let in (("entry", 170, 1, "E"), ("exit", 230, -1, "X")):
        win = frame_box(s, x0, 18, x0 + 57, 92); q = St[n]; phi = sg * bank; psi = q.psi_rest_bank; lc = np.array(turned([q.locking_corner], phi)[0]); toe = min((np.array(t) for t in (turned([W_.toe], psi + 2 * math.pi * i / W_.teeth, cw)[0] for i in range(int(W_.teeth)))), key=lambda t: np.hypot(*(t - lc)))
        w = View(s, (x0 + (24 if n == "entry" else 33), 58), 50, o=tuple(lc)); state(w, phi, psi, 0, win); s.text(x0 + 2, 24, let, HEAD); label(s, x0 + 28.5, 98, ("Entry" if n == "entry" else "Exit") + " stone, 50:1")
        w.dim(tuple(lc), tuple(toe), (-6 if n == "entry" else 6), []); a, b = np.array(w.p(tuple(lc))), np.array(w.p(tuple(toe))); u = (b - a) / np.hypot(*(b - a)); m = (a + b) / 2 + np.array([u[1], -u[0]]) * (-6 if n == "entry" else 6)
        s.leader(tuple(m), (x0 + 6, 48), rn("{G.escapement.stones.%s.rest_depth_mm:.3f}" % n, "C"), side=1) if n == "entry" else s.leader(tuple(m), (x0 + 16, 47), rn("{G.escapement.stones.%s.rest_depth_mm:.3f}" % n, "C"), side=-1)
    # guard pin and jewel, 50:1
    win = frame_box(s, 170, 108, 227, 172); nose = np.array(turned([(0, F.guard_pin.nose_centre[1] + F.guard_pin.nose_radius)], bank)[0]); w = View(s, (196, 144), 50, o=tuple(nose)); state(w, bank, St.entry.psi_rest_bank, th + math.pi, win); label(s, 198.5, 178, "Guard pin, 50:1", "jewel away, safety roller round")
    pin = LineString(turned(F.guard_pin.outline, bank)); rol = LineString([(cb[0] + Ro.safety_radius * math.cos(t), cb[1] + Ro.safety_radius * math.sin(t)) for t in np.linspace(math.pi, 2 * math.pi, 721)]); from shapely.ops import nearest_points; a, b = nearest_points(pin, rol); s.leader(w.p((a.x, a.y)), (192, 151), rn("{T.drawn.guard_shake:.2f}°", "escapement.guard_shake") + [dict(t="shake", size=SMALL, gap=1.2)], side=-1)
    win = frame_box(s, 230, 108, 287, 172); jc = (0, cb[1] - J.centre_radius); w = View(s, (258.5, 134), 50, o=jc); state(w, 0, 0, 0, win); w.axis((0, jc[1] - .7), (0, jc[1] + .5)); label(s, 258.5, 178, "Jewel in the notch, 50:1", "on the line of centres")
    N = F.notch; w.dim((-N.half_width, N.bottom_y + .02), (N.half_width, N.bottom_y + .02), -7, rn("{2*G.escapement.fork.notch.half_width:.3f}", "escapement.notch_width"), "x", clear=True); w.dim((-J.round_radius, jc[1]), (J.round_radius, jc[1]), 19, rn("{2*G.escapement.impulse_jewel.round_radius:.3f}", "escapement.roller_jewel_diameter"), "x", clear=True)
    # what may go wrong
    t = lambda n, k, u="°", z=2: (n, *("{T.%s.%s:.%df}%s" % (c, k, z, u) for c in ("drawn", "worst_solved", "root_sum_square")), "{T.short_share.%s*1e6:.0f}" % k)
    s.table(28, 116, [("What must stay above zero", 56, "start"), ("drawn", 17, "end"), ("worst case", 20, "end"), ("likely", 17, "end"), ("short, per million", 28, "end")], [
        t("Lock, entry stone", "lock_entry"), t("Lock, exit stone", "lock_exit"), t("Run to the banking, entry", "run_entry"), t("Run to the banking, exit", "run_exit"), t("Lock left after a knock, entry", "safe_entry"), t("Lock left after a knock, exit", "safe_exit"), t("Shake of the guard pin", "guard_shake"), t("Room between jewel and horn", "horn_room"),
        t("Drop, entry to exit, wheel angle", "drop_to_exit"), t("Drop, exit to entry, wheel angle", "drop_to_entry"), t("Jewel free in the notch, mm", "jewel_free", "", 3)], lead=4.0)
    s.para(28, 168.5, 138, "Worst case: every error at its limit at once, in the worst direction. Likely: root of the sum of squares, limits taken as three standard deviations. Short: watches in a million, straight off the bench, before anyone sets the stones (tolerances/escapement_stack.json).")
    L = ("lock_entry", "lock_exit", "run_entry", "run_exit", "drop_to_exit", "drop_to_entry"); words = {"wheel_pallet": "Centres, wheel to pallets", "pallet_balance": "Centres, pallets to balance", "entry_stone": "Entry stone out", "exit_stone": "Exit stone out", "stone_width": "Width of the stones", "stone_angle": "Tilt of the stones", "tooth_landing": "Landing tooth long", "tooth_leaving": "Leaving tooth long", "tooth_pitch": "Tooth pitch", "bankings": "Banking walls back", "fork_skew": "Notch out of line", "play_pallet": "Play of the pallet arbor", "play_escape": "Play of the escape arbor"}
    s.table(28, 190, [("Each error at its limit, degrees", 46, "start"), ("limit", 17, "end"), ("lock entry", 19, "end"), ("lock exit", 18, "end"), ("run entry", 18, "end"), ("run exit", 17, "end"), ("drop to exit", 21, "end"), ("drop to entry", 23, "end")], [
        (n, "±{stack['%s']['limit']}%s" % (k, "°" if d.stack[k]["unit"] == "deg" else " mm"), *("{T.change_for_each_limit.%s.%s:+.2f}" % (l, k) for l in L)) for k, n in words.items()], lead=3.75)
    s.text(212, 190, "In height, mm", SMALL); s.line((212, 191.2), (287, 191.2), MID, watch=False)
    for i, (n, q) in enumerate((("Tooth stands inside the stone by", "tooth_inside_the_stone_mm"), ("used by endshake and tilt", "used_by_endshake_and_tilt_mm"), ("Guard pin may miss the roller by", "guard_pin_may_miss_the_roller_by_mm"), ("used", "used_mm"))): s.text(212.6, 195.8 + 4 * i, n, SMALL); s.text(286.5, 195.8 + 4 * i, "{T.heights.%s:.3f}" % q, SMALL, "end")
    x, w_ = 296, 108; y = s.notes(x, 19, w_, "Reading the table", [
        "The distance between escape wheel and pallet arbor decides. {up('mp_escapement'):.2f} mm on it moves lock by {abs(T.change_for_each_limit.lock_entry.wheel_pallet):.2f}° and {abs(T.change_for_each_limit.lock_exit.wheel_pallet):.2f}° out of {T.drawn.lock_entry:.1f}°.",
        "What runs out first is not lock but the run to the banking: {T.drawn.run_entry:.1f}° drawn, below zero when the errors add up, and then the watch stands. So the banking walls stay {up('bk_stock'):.2f} proud (assumed), and are opened by hand once the stones are set.",
        "{T.any_short_share*100:.1f} percent of watches would fail untouched. After a watchmaker sets stones and pin, {T.any_short_after_setting*100:.0f} percent do (tolerances/README.md). This escapement is made to be set, not to drop together."])
    y = s.notes(x, y, w_, "The angles", [
        "Lever: lock {G.escapement.angles_deg.lock:.2f}°, run {G.escapement.angles_deg.run_to_bank:.2f}°, whole swing between bankings {2*G.escapement.angles_deg.bank:.1f}°. Lift {G.escapement.angles_deg.lever_lift:.1f}° of the lever for {P.beat.lift_angle:.0f}° of the balance (ETA prints {P.beat.lift_angle:.0f}°).",
        "Wheel: drop {G.escapement.angles_deg.drop:.2f}°, tooth {G.escapement.angles_deg.tooth_width:.2f}° wide, pitch {G.escapement.angles_deg.pitch:.0f}°.",
        "Depth at rest: {G.escapement.stones.entry.rest_depth_mm:.3f} mm on the entry stone, {G.escapement.stones.exit.rest_depth_mm:.3f} on the exit stone, lock and run together."])
    y = s.notes(x, y, w_, "On the bench", [
        "Set the stones until each tooth just drops with the lever {G.escapement.angles_deg.run_to_bank:.1f}° short of its banking. Shellac by heat, {up('st_out'):.3f} at a time.",
        "Turn the wheel through all {G.escapement.escape_wheel.teeth:.0f} teeth on both stones. One tight tooth is the wheel, all tight on one stone is the stone.",
        "Then the guard pin: free on the roller all round, lever let go must fall back to its banking.",
        "Draw: push the lever off its banking by a hair at every tooth. It must return on its own."])
    s.notes(x, y, w_, "Open", ["Limits marked in tolerances/escapement_stack.csv: {len([1 for q in stack.values() if q['limit_from'].startswith('ASSUMED')])} of {len(stack)} are assumed. Lock and run themselves are assumed: ETA publishes neither."])
    return s, ["see sheets 1, 2 and 4", "see sheets 1, 2 and 4", "assembled dry, then oiled: {P.oil.pallet_stones} on the stones, none on the notch", "locking corners whole at 100×", GEN]


# ------------------------------------------------------------------------------------------------ 10
def shock_setting(d):
    s = Sheet(d, 10, "balance_bearings", "Balance bearings and shock settings", "20:1, 50:1, 200:1"); rn = s.dim_runs; at = d.G.layout.arbors.balance; e = d.C.ends; O = d.C.oil; ang = 1.0; raw = d.C.raw; sf = d.C.staff
    def stack(v, tag, clip=None, g=1.0, lyre=True):
        for i, h, k in ((f"shock_block_{tag}", 45, 1.3), (f"shock_setting_{tag}", -45, .9), (f"jewel_balance_hole_{tag}", 60, .6), (f"jewel_balance_cap_{tag}", 30, .6)): v.shape(M.section(d, i, ang, at), h, k * g, clip=clip, fill="#ffffff")
        if lyre: v.shape(M.section(d, f"incabloc_spring_{tag}", ang, at), -30, .4, clip=clip, fill="#ffffff")
        v.shape(M.section(d, "balance_staff", ang, at), None, clip=clip, fill="#ffffff")
    b = e.shock_block_upper; c0 = d.P.stack.balance_cap_high; w0 = box(24, 16, 136, 56); v = View(s, (80, 38), 20, o=(0, (b.z0 + b.z1) / 2)); stack(v, "upper", w0, 1.1); v.poly([(0, b.z0 - .1), (0, b.z1 + .15)], THIN, "axis", False, clip=w0, layer="axis"); label(s, 80, 85, "Upper setting, 20:1", "pressed in the balance cock; watch lying dial down on this end")
    l = e.shock_block_lower; w1 = box(180, 16, 290, 66); u = View(s, (232, 38), 20, o=(0, (l.z0 + l.z1) / 2)); stack(u, "lower", w1, 1.1); u.poly([(0, l.z0 - .05), (0, l.z1 + .4)], THIN, "axis", False, clip=w1, layer="axis"); label(s, 232, 85, "Lower setting, 20:1", "pressed in the main plate; watch lying dial up on this end")
    U = max(raw.shock_block_upper, key=lambda q: q.r); nk = min(raw.shock_block_upper, key=lambda q: abs(q.r - 1.245)); v.dim((-U.r, U.z0), (U.r, U.z0), -21, rn("Ø{2*max(q.r for q in C.raw.shock_block_upper):.2f}", "M"), "x"); v.dim((-nk.r, nk.z0), (nk.r, nk.z0), -11.6, rn("Ø{2*C.raw.shock_block_upper[%d].r:.3f}" % list(raw.shock_block_upper).index(nk), "A", "sh_block"), "x", clear=True)
    v.dim((U.r, b.z0), (U.r, b.z1), 8, rn("{C.ends.shock_block_upper.h:.2f}", "M", "general", digits=2), "y", t=-1)
    lb = max(raw.shock_block_lower, key=lambda q: q.r); u.dim((-lb.r, l.z0), (lb.r, l.z0), -6, rn("Ø{2*max(q.r for q in C.raw.shock_block_lower):.2f}", "1981:jewels/balance, block driven in the plate|A", "sh_block"), "x"); u.dim((lb.r, l.z0), (lb.r, l.z1), 8, rn("{C.ends.shock_block_lower.h:.2f}", "M", "general", digits=2), "y", t=-1); s.datum(u.p((-lb.r, l.z0 + .3)), math.pi, "A", 6)
    s.leader(v.p((.45, e.jewel_balance_cap_upper.z1 - .05)), (140, 24), [dict(t="cap stone", size=DIM)], side=1); s.leader(v.p((.36, e.jewel_balance_hole_upper.z0 + .05)), (140, 32), [dict(t="hole jewel", size=DIM)], side=1); s.leader(v.p((.78, e.shock_setting_upper.z1 - .1)), (140, 40), [dict(t="setting", size=DIM)], side=1); s.leader(v.p((1.6, U.z0 + .25)), (140, 48), [dict(t="block", size=DIM)], side=1)
    # jewels, 50:1
    hj, cj = e.jewel_balance_hole_upper, e.jewel_balance_cap_upper; win = frame_box(s, 28, 98, 124, 162); w = View(s, (76, 124), 50, o=(0, c0)); stack(w, "upper", win, 1.6, False); w.poly([(0, c0 - .7), (0, c0 + .45)], THIN, "axis", False, clip=win, layer="axis"); label(s, 76, 176, "Hole jewel and cap stone, 50:1, upper", "the lower one is the same, turned over")
    ro = max(q.r for q in raw.jewel_balance_hole_upper); co = max(q.r for q in raw.jewel_balance_cap_upper); w.dim((-ro, hj.z0), (ro, hj.z0), -36, rn("Ø{2*max(q.r for q in C.raw.jewel_balance_hole_upper):.2f}", "A", "general", digits=2), "x"); w.dim((-co, cj.z1), (co, cj.z1), 7, rn("Ø{2*max(q.r for q in C.raw.jewel_balance_cap_upper):.2f}", "A", "general", digits=2), "x"); w.dim((ro, hj.z0), (ro, hj.z1), 19, rn("{C.ends.jewel_balance_hole_upper.h:.2f}", "A"), "y", t=-1); w.dim((co, cj.z0), (co, cj.z1), 9.5, rn("{C.ends.jewel_balance_cap_upper.h:.2f}", "A"), "y", t=1)
    # the pivot in its oil, 200:1
    win = frame_box(s, 132, 98, 287, 196); w = View(s, (196, 124), 200, o=(0, O.face))
    oil_ = [Polygon([(sg * r, z) for r, z in p]) for sg in (1, -1) for p in [oil_shape(d)]]
    for q in oil_: w.shape([q], None, w=THIN, clip=win, fill="#dddddd")
    for i, h, k in (("jewel_balance_hole_upper", 60, 2.2), ("jewel_balance_cap_upper", 30, 2.2)): w.shape(M.section(d, i, ang, at), h, k, clip=win, fill="#ffffff")
    w.shape(M.section(d, "balance_staff", ang, at), None, clip=win, fill="#ffffff"); w.poly([(0, O.face - .5), (0, O.face + .16)], THIN, "axis", False, clip=win, layer="axis"); label(s, 209, 202, "Pivot, hole and cap, 200:1, upper", "grey: room for oil out to a radius of {C.oil.r[1]:.1f}; staff in the middle of its endshake")
    zh = raw.jewel_balance_hole_upper[0]; s.leader(w.p((O.hole, (zh.z0 + zh.z1) / 2)), (236, 177), rn("Ø{2*C.oil.hole:.3f}", "balance.jewel_hole_clearance", "sh_hole"), side=1); s.leader(w.p((sf.high.r, hj.z0 - .02)), (234, 188), rn("Ø{2*C.staff.high.r:.3f}", "balance.pivot_diameter", "bs_pivot"), side=1)
    w.dim((-.25, sf.end_high), (-.25, O.face), -4, rn("{C.oil.face-C.staff.end_high:.3f}", "C"), "y", t=1); s.leader(w.p((.24, O.face - .002)), (254, 166), rn("{C.oil.gap:.3f}", "A", "sh_gap"), side=1)
    s.rough(w.p((.2, O.face)), "Ra {up('ra_cap'):.3f}", 0, "{src('ra_cap')}", lead=(252, 112)); s.rough(w.p((-O.hole, (zh.z0 + zh.z1) / 2)), "Ra {up('ra_stone'):.3f}", 0, "{src('ra_stone')}", lead=(166, 176), flip=True)
    # tables
    dens = "up('oil_density')"
    s.table(28, 189, [("Oil, one bearing", 40, "start"), ("room, nl", 18, "end"), ("a third to a half, µg", 34, "end")], [("Out to radius {C.oil.r[%d]:.1f} mm" % i, "{C.oil.v[%d]*1000:.2f}" % i, "{C.oil.v[%d]*1000*lo('oil_low')*%s:.1f} to {C.oil.v[%d]*1000*up('oil_low')*%s:.1f}" % (i, dens, i, dens)) for i in range(4)], lead=4.0)
    s.table(28, 215, [("Heights and shake, mm", 58, "start"), ("", 17, "end"), ("", 17, "end")], [("Cap stone to cap stone", "{C.ends.jewel_balance_cap_upper.z0-C.ends.jewel_balance_cap_lower.z1:.3f}"), ("Staff", "{C.staff.end_high-C.staff.end_low:.3f}"), ("Endshake, both ends together", "{C.ends.jewel_balance_cap_upper.z0-C.ends.jewel_balance_cap_lower.z1-C.staff.end_high+C.staff.end_low:.3f}"), ("Endshake movement.yaml asks for (fits)", "{P.fits.endshake_balance:.3f}"), ("Side play in the hole, on the diameter", "{2*(C.oil.hole-C.staff.high.r):.3f}"), ("Length of hole the pivot bears on", "{C.raw.jewel_balance_hole_upper[0].h:.3f}")], lead=4.0)
    s.frame(132, 214, ["coaxial", "Ø{2*up('sh_centre'):.2f}", "A"]); s.text(132, 222.6, "hole of the jewel to its block, at rest", SMALL); s.frame(196, 214, ["flat", "{up('sh_cap_flat'):.3f}"]); s.text(196, 222.6, "cap stone, face to the pivot", SMALL); s.frame(246, 214, ["coaxial", "Ø{2*up('sh_cone'):.2f}", "A"]); s.text(246, 222.6, "cones of setting and block", SMALL)
    x, w_ = 296, 108; y = s.notes(x, 19, w_, "How it works", [
        "The pivot runs in the hole and stands on the cap. Both stones sit in a setting that rests on a cone. A knock lifts the setting against its spring, and the thick part of the staff meets the block before the pivot bends.",
        "Clear way at the neck of the block: {C.raw.shock_block_upper[0].r-C.raw.balance_staff[1].r:.2f} mm between staff and hole. The pivot must be free to move at least that far."])
    y = s.notes(x, y, w_, "What matters", [
        "Hole {2*C.oil.hole:.2f} for a pivot of {2*C.staff.high.r:.2f}: both printed on the 1981 Unitas sheet (movement.yaml, balance). Hole olive shaped, mouths rounded {lo('sh_olive'):.2f} to {up('sh_olive'):.2f} (assumed); the solid has a short cylinder of {C.raw.jewel_balance_hole_upper[0].h:.3f}.",
        "The gap between the stones, {C.oil.gap:.3f} where they come nearest, holds the oil by its own pull. Order the hole jewel domed toward the cap, so that the gap is smallest at the pivot and the drop stays there (after Fried, Bench Practices, 1954, seen through a drawing on Wikimedia Commons). The view shows the solid as it is.",
        "Oil: {P.oil.balance_pivots}, between {lo('oil_low')*100:.0f} and {up('oil_low')*100:.0f} percent of the room out to {C.oil.r[1]:.1f} mm, which is {C.oil.v[1]*1000*lo('oil_low'):.1f} to {C.oil.v[1]*1000*up('oil_low'):.1f} nl. Seen through the cap the drop is a ring about {2*C.oil.r[1]:.1f} across. More runs out over the setting and leaves the pivot dry."])
    y = s.notes(x, y, w_, "Making and buying", [
        "Buy the setting complete. ETA fits Novodiac in its standard grade and Incabloc in the better one (IH 6497-1, section 8); ask for the maker's own drawing. NIHSG 42-01 to 42-04 are the standards for shock settings, NIHSG 41-11 for jewels: titles seen, texts not.",
        "Epilame the cap before oiling, so the drop stays put. Clean both stones in petrol, never wipe the hole with fibre."])
    y = s.notes(x, y, w_, "How to measure it", ["Hole with a pin gauge or by light through it, {up('pivot_reading'):.4f} mm to expect (assumed). Coming home: lift the setting ten times with a pegwood, the hole must return within {up('sh_cone'):.3f}. Endshake with a lever gauge on the rim side of the staff."])
    s.notes(x, y, w_, "Open", ["Block, neck and heights come off ETA's drawing or are assumed; the inside of a real Incabloc is its maker's. Oil volume is computed from the solids here, no maker publishes a figure."])
    return s, ["jewels {part('jewel_balance_hole_upper').material}; setting brass, gilt; block {part('shock_block_upper').material}", "block hardened by its maker; jewels none", "jewels polished Ra {up('ra_stone'):.3f}, cap Ra {up('ra_cap'):.3f}, epilame on the cap", "mouths of the hole rounded {lo('sh_olive'):.2f} to {up('sh_olive'):.2f}", GEN]


def oil_shape(d):
    """Outline (r, z) of the oil on one side: cap face, hole jewel and pivot, out to the second radius of C.oil."""
    at = d.G.layout.arbors.balance; h, c, st = (unary_union(M.section(d, i, 1.0, at)) for i in ("jewel_balance_hole_upper", "jewel_balance_cap_upper", "balance_staff")); O = d.C.oil; lo = h.bounds[1]
    room = box(0, lo, O.r[1], O.face).difference(h).difference(st).difference(c); g = max(room.geoms, key=lambda q: q.area) if hasattr(room, "geoms") else room; return list(g.exterior.coords)
