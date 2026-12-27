"""Sheets 4 and 5: the balance with its roller and jewel, the hairspring with its collet."""
from common import *


# ------------------------------------------------------------------------------------------------ 4
def balance(d):
    s = Sheet(d, 4, "balance_wheel", "Balance with roller and jewel", "5:1 to 100:1"); rn = s.dim_runs; X = d.G.escapement; J, Ro = X.impulse_jewel, X.roller; B, R = d.C.balance, d.C.roller; a = d.G.layout.escapement_frame.angle_rad; bal = d.G.layout.arbors.balance; e = d.C.ends
    zr = e.balance_wheel; v = View(s, (62, 57), 5)                                                       # plan
    for q in M.plan(d, "balance_wheel", (zr.z0 + B.z_arm) / 2, a): [v.smooth(list(r.coords), corner=12) for r in q.interiors]
    v.circle((0, 0), B.r); v.circle((0, 0), B.rim_in); v.cross((0, 0), B.r + .5); label(s, 62, 107, "Balance, 5:1", "from the bridge side, line of centres upright, pallets below")
    cutmark(s, v.p((0, B.r + .75)), v.p((0, -B.r - .75)), "C", (-1, 0)); s.leader(v.p(pol(B.r, 38)), (97, 20), rn("Ø{2*C.balance.r:.2f}", "balance.outer_diameter", "bw_outer", digits=2)); s.leader(v.p(pol(B.bore / 2, -40)), (90, 93), rn("Ø{C.balance.bore:.3f}", "1981:balance/hole for the staff|A", "bw_bore"), side=1); s.datum(v.p(pol(B.bore / 2, 150)), rad(-150), "A", 8)
    # roller from above, 20:1
    v = View(s, (151, 56), 20); v.poly(Ro.table_outline); v.smooth(Ro.safety_outline, w=MID, dash="hidden"); v.circle((0, 0), R.bore / 2); v.circle((0, 0), R.hub.r, MID, "hidden"); v.poly(J.outline); v.cross((0, 0), Ro.table_radius + .15); label(s, 151, 107, "Roller, 20:1", "from the bridge side, safety roller hidden under the table")
    s.leader(v.p(pol(Ro.table_radius, 62)), (174, 21), rn("Ø{2*G.escapement.roller.table_radius:.2f}", "C", "ro_table", digits=2)); s.leader(v.p(pol(Ro.safety_radius, 40)), (182, 32), rn("Ø{2*G.escapement.roller.safety_radius:.3f}", "C", "ro_safety")); s.leader(v.p(pol(R.bore / 2, 15)), (184.5, 44), rn("Ø{C.roller.bore:.3f}", "1981:roller/hole|A", "ro_bore"))
    cr = Ro.crescent; s.leader(v.p((cr.centre[0] - cr.radius * .72, cr.centre[1] + cr.radius * .69)), (117, 79), rn("R{G.escapement.roller.crescent.radius:.2f}", "C", "ro_crescent", digits=2), side=-1); s.datum(v.p(pol(R.bore / 2, 100)), rad(-100), "B", 5)
    v.dim((0, 0), (0, -J.face_radius), 40, rn("{G.escapement.impulse_jewel.face_radius:.3f}", "C", "ij_place"), "y", t=1)
    # the jewel, 100:1
    win = frame_box(s, 215, 18, 287, 100); c = -(J.face_radius + J.centre_radius - J.round_radius) / 2; w = View(s, (248, 58), 100, o=(0, c)); w.smooth(J.outline, corner=30, clip=win); g = list(Polygon(J.outline).buffer(.004).exterior.coords); w.smooth(g, w=THIN, dash="ghost", corner=30, clip=win, layer="ghost"); w.axis((0, c + .33), (0, c - .33)); label(s, 251, 107, "Jewel, 100:1", "chain line: hole in the table, shellac between")
    ch = J.half_chord; back = -(J.centre_radius - J.round_radius); w.dim((-J.round_radius, -J.centre_radius), (J.round_radius, -J.centre_radius), -26, rn("{2*G.escapement.impulse_jewel.round_radius:.3f}", "escapement.roller_jewel_diameter", "ij_size"), "x")
    w.dim((.0, -J.face_radius), (.0, back), 31, rn("{G.escapement.impulse_jewel.face_radius-G.escapement.impulse_jewel.centre_radius+G.escapement.impulse_jewel.round_radius:.3f}", "C", "ij_size"), "y", clear=True); s.leader(w.p((-J.round_radius * math.cos(rad(40)), -J.centre_radius + J.round_radius * math.sin(rad(40)))), (231, 32), rn("R{G.escapement.impulse_jewel.round_radius:.3f}", "C"), side=-1)
    s.rough(w.p((-.12, -J.face_radius)), "Ra {up('ra_stone'):.3f}", 0, "{src('ra_stone')}", lead=(229, 85)); s.text(250, 25, "staff this way", SMALL); s.arrow((248, 21), -math.pi / 2)
    # section C-C through everything
    ang = a - math.pi / 2; v = View(s, (100, 141), 10)
    parts = lambda v, clip=None, gaps=1.0: [v.shape(M.section(d, i, ang, bal), h, g * gaps, clip=clip, fill="#ffffff") for i, h, g in (("balance_wheel", 45, 1.2), ("roller_table", -45, .9), ("collet", 45, .7), ("impulse_jewel", 60, .6))] + [v.shape(M.section(d, "balance_staff", ang, bal), None, fill="#ffffff", clip=clip)]
    [v.poly([(-B.rim_in, z), (B.rim_in, z)], MID, close=False) for z in (zr.z0, zr.z1)]; parts(v); v.axis((0, e.balance_staff.z0 - .2), (0, e.balance_staff.z1 + .2)); label(s, 100, 167, "C-C, 10:1", "wheel, roller, jewel and collet on the staff; pallets to the right")
    v.dim((B.r, zr.z0), (B.r, zr.z1), 7, rn("{C.ends.balance_wheel.h:.2f}", "stack.balance_rim_height", "bw_height", digits=2), "y", t=-1); v.dim((-4.4, zr.z0), (-4.4, B.z_arm), -6, rn("{C.balance.arm:.2f}", "stack.balance_arm_thickness"), "y", t=1)
    zoom(s, v, (-B.r + .27, zr.z0 + zr.h / 2), .62, "R", (24.5, 137)); zoom(s, v, (0, -.62), 1.35, "S", (118, 157))
    # roller and jewel, 20:1
    win = frame_box(s, 192, 118, 287, 172); zt = R.z; w = View(s, (232, 138), 20, o=(0, -.62)); parts(w, win, 1.4); w.poly([(0, -1.6), (0, .3)], THIN, "axis", False, clip=win, layer="axis"); s.text(281, 169.5, "S", HEAD); label(s, 240, 178, "Roller and jewel, 20:1")
    w.dim((Ro.table_radius, zt[0]), (Ro.table_radius, zt[1]), 7, rn("{C.roller.h_table:.2f}", "A"), "y", t=1); w.dim((-R.safety.r, R.safety.z0), (-R.safety.r, R.hub.z0), -7, rn("{C.roller.h_safety:.2f}", "A"), "y", t=-1); w.dim((J.face_radius, e.impulse_jewel.z0), (J.face_radius, zt[0]), 27, rn("{C.roller.z[0]-C.ends.impulse_jewel.z0:.2f}", "A"), "y", t=-1)
    # rim, 50:1
    win = frame_box(s, 28, 178, 111, 236); w = View(s, (68, 209), 50, o=(-B.r + (B.r - B.rim_in) / 2, zr.z0 + zr.h / 2)); parts(w, win, 1.6); s.text(30, 184, "R", HEAD); label(s, 69, 241.5, "Rim, 50:1")
    w.dim((-B.r, zr.z1), (-B.rim_in, zr.z1), 5, rn("{C.balance.r-C.balance.rim_in:.3f}", "stack.balance_rim_width", "bw_rim"), "x", t=1)
    s.text(88, 208, "arm", SMALL); s.text(30, 227, "drill for poise here,", SMALL); s.text(30, 230.6, "from below", SMALL); point(s, w.p((-B.r + .2, zr.z0)), (50, 231))
    X0 = 116; y = s.frame(X0, 184, ["runout", "{up('bw_round'):.2f}", "A"]) and 184; s.text(X0, 192.6, "rim, in the round", SMALL); s.frame(X0 + 36, y, ["runout", "{up('bw_flat'):.2f}", "A"]); s.text(X0 + 36, 192.6, "rim, in the flat", SMALL); s.frame(X0 + 72, y, ["position", "{2*up('ij_place'):.2f}", "B"]); s.text(X0 + 72, 192.6, "middle of the jewel", SMALL); s.frame(X0 + 110, y, ["square", "{up('ij_upright'):.3f}", "B"]); s.text(X0 + 110, 192.6, "jewel in its height", SMALL)
    # weights
    row = lambda n, i, c="": (n, "{W.parts.%s.mass_mg:.2f}" % i, "{W.parts.%s.inertia_mg_cm2:.3f}" % i, "", c)
    s.table(X0, 201, [("Weight and inertia of the solids", 62, "start"), ("mg", 20, "end"), ("mg cm²", 22, "end"), ("", 4, "start"), ("", 66, "start")], [
        row("Balance wheel", "balance_wheel", "the rim width is solved for the sum"), row("Staff", "balance_staff"), row("Roller", "roller_table"), row("Jewel", "impulse_jewel"), row("Collet", "collet"),
        ("Together, drawn", "{W.groups.balance.mass_mg:.1f}", "{W.groups.balance.inertia_mg_cm2:.2f}", "", "without hairspring"), ("Together, a real one", "{P.balance.mass:.1f}", "{P.balance.inertia:.0f}", "", "weighed 2022; inertia printed 1981 (movement.yaml)")], lead=4.0)
    s.table(28, 254, [("Safety, lever degrees", 70, "start"), ("drawn", 18, "end"), ("worst case", 24, "end"), ("", 4, "start"), ("", 76, "start")], [
        ("Guard pin to safety roller", "{T.drawn.guard_shake:.2f}°", "{T.worst_solved.guard_shake:.2f}°", "", "every error at its limit at once; the pin is stoned to suit"), ("Room left before the jewel can meet a horn", "{T.drawn.horn_room:.2f}°", "{T.worst_solved.horn_room:.2f}°", "", "must stay above zero"),
        ("Jewel free in the notch, mm", "{T.drawn.jewel_free:.3f}", "{T.worst_solved.jewel_free:.3f}", "", ""), ("Crescent, half its opening", "{G.escapement.roller.crescent.half_angle_deg:.1f}°", "", "", "centre {hypot(*G.escapement.roller.crescent.centre):.3f} from the staff")], lead=4.0)
    x, w_ = 296, 108; y = s.notes(x, 19, w_, "What matters", [
        "Inertia sets the beat. {up('bw_rim'):.3f} of rim width is {2*pi*W.parts.balance_wheel.density_g_cm3*C.ends.balance_wheel.h*C.balance.rim_in**3*up('bw_rim')/100:.2f} mg cm², {43200*2*pi*W.parts.balance_wheel.density_g_cm3*C.ends.balance_wheel.h*C.balance.rim_in**3*up('bw_rim')/100/P.balance.inertia:.0f} s a day. No lathe holds that, so sort finished balances and pair each with a spring.",
        "Poise. As drawn, roller, jewel and collet slot leave the whole {hypot(*W.groups.balance.off_axis_um)*W.groups.balance.mass_mg/10:.0f} µg cm out. Take {hypot(*W.groups.balance.off_axis_um)*W.groups.balance.mass_mg/(C.balance.r+C.balance.rim_in)*2:.0f} µg from under the rim: a {up('poise_drill'):.1f} drill {hypot(*W.groups.balance.off_axis_um)*W.groups.balance.mass_mg/(C.balance.r+C.balance.rim_in)*2/1000/W.parts.balance_wheel.density_g_cm3/(pi*up('poise_drill')**2/4):.3f} deep. Leave {up('poise_left'):.0f} µg cm at most (assumed).",
        "Safety roller to {up('ro_safety'):.3f}: it is all that stands between a knock and a stopped watch. It moves the guard shake by {abs(T.change_for_each_limit.guard_shake.safety_roller):.2f}° of {T.drawn.guard_shake:.2f}°.",
        "Jewel {up('ij_place'):.2f} off its place is {abs(T.change_for_each_limit.horn_room.jewel_place):.2f}° of the room before a horn."])
    y = s.notes(x, y, w_, "Making it", [
        "Wheel: stamp, turn rim and bore in one chucking, gild, rivet on the staff, true, then roller and jewel, then poise. The hairspring comes last.",
        "Roller: turn bore, hub and safety roller in one chucking, mill the crescent and the jewel hole from the same centre, harden to {lo('hv_roller'):.0f} to {up('hv_roller'):.0f} HV0.1 (assumed), polish the edge of the safety roller black.",
        "Jewel: grown ruby, flat {G.escapement.impulse_jewel.flat_offset:.3f} from the middle of its round. Shellac, no glue."])
    y = s.notes(x, y, w_, "Edges", ["Jewel: both working corners polished round, R {up('ij_corner'):.3f} at most, no chip at 100×. Safety roller: corners to the crescent rounded and polished; the pin passes over them. Rest broken {lo('edge_break'):.2f} to {up('edge_break'):.2f}."])
    y = s.notes(x, y, w_, "How to measure it", [
        "On the staff's own pivots in ruby V jaws. Rim by eye against the calliper, or lever probe. Safety roller by laser micrometer.",
        "Jewel place under the microscope, staff upright, from the bore of the table; {up('centre_reading'):.3f} mm to expect (assumed).",
        "Inertia by swinging it on a known spring. Poise on ruby edges, then on the timing machine in four hanging positions."])
    s.notes(x, y, w_, "Open", [*otherwise(d, [("balance/hole for the staff", "C.balance.bore", "a hole of"), ("roller/height", "C.ends.roller_table.h", "a roller"), ("roller/hole", "C.roller.bore", "a roller hole of"), ("roller/distance of the jewel (distance de cheville)", "G.escapement.impulse_jewel.face_radius", "staff to jewel, not saying to which point,")]), "Rim width is computed, to reach the printed inertia. The drawn balance is {P.balance.mass-W.groups.balance.mass_mg:.1f} mg lighter than one that was weighed: the real rim is not quite this section."])
    return s, ["{part('balance_wheel').material}; roller {part('roller_table').material}; jewel ruby", "wheel none; roller {lo('hv_roller'):.0f} to {up('hv_roller'):.0f} HV0.1 (assumed)", "{part('balance_wheel').finish}; roller edge black polished", "working corners of the jewel R {up('ij_corner'):.3f} at most", GEN]


# ------------------------------------------------------------------------------------------------ 5
def hairspring(d):
    s = Sheet(d, 5, "hairspring", "Hairspring with its collet", "10:1 to 200:1"); rn = s.dim_runs; H_ = d.G.hairspring; Q = d.C.spring; e = d.C.ends; bal = d.G.layout.arbors.balance; th = H_.thickness; C = H_.centreline
    ro = d.C.raw.collet[1].r; rb = d.C.collet.bore / 2; st = H_.stud; pn = H_.pins
    def wire(i0, i1):
        """A piece of the wire as an area, its middle line filled in between the points of build/geometry.json."""
        r, a = np.hypot(*np.array(C[i0:i1]).T), np.unwrap(np.arctan2(*np.array(C[i0:i1]).T[::-1])); t = np.arange(a[0], a[-1], .01); q = np.interp(t, a, r); return LineString(np.c_[q * np.cos(t), q * np.sin(t)]).buffer(th / 2, cap_style=2)
    v = View(s, (84, 76), 10); v.smooth(C, w=th * 10, close=False, corner=60); v.circle((0, 0), ro); v.circle((0, 0), rb); v.cross((0, 0), 4.6); label(s, 84, 126, "Free spring, 10:1", "from the bridge side, wire drawn at its true thickness, x points to the crown")
    for q in M.plan(d, "hairspring_stud", e.hairspring.z0 - .03, 0, bal): v.poly(list(q.exterior.coords)[:-1], MID)
    [v.circle((q.x, q.y), q.r, MID) for q in d.C.pins]
    for g, r in ((pn.angle_deg, 4.95), (st.angle_deg, 5.7)): v.axis(pol(3.3, g), pol(r, g))
    v.angle((0, 0), 47.5, 0, pn.angle_deg, rn("{G.hairspring.pins.angle_deg:.1f}°", "hairspring.pins_angle"), ext=46); v.angle((0, 0), 55, 0, st.angle_deg, rn("{G.hairspring.stud.angle_deg:.1f}°", "hairspring.stud_angle", "hs_stud", digits=1, deg=True), ext=46, at=52)
    s.leader(v.p(pol(pn.radius, 122)), (37, 20), rn("R{G.hairspring.pins.radius:.2f}", "hairspring.outer_arc_radius"), side=-1); i = Q.i.dogleg - 40; s.leader(v.p(C[i]), (124, 112), rn("R{C.spring.dogleg.r:.2f}", "hairspring.outer_radius"), side=1); s.text(124.8, 116, "last full coil", SMALL)
    # collet, 50:1
    win = frame_box(s, 146, 18, 216, 96); w = View(s, (181, 80), 50); w.shape([wire(0, 60)], None, clip=win); w.shape(M.plan(d, "collet", (e.collet.z0 + e.collet.z1) / 2, 0, bal), 45, 1.6, clip=win); w.poly([(-.7, 0), (.7, 0)], THIN, "axis", False, clip=win, layer="axis"); w.poly([(0, -.3), (0, 1.2)], THIN, "axis", False, clip=win, layer="axis"); label(s, 181, 102, "Collet and weld, 50:1")
    p = pol(ro, Q.first.a); s.leader(w.p(p), (160, 27), [dict(t="weld", size=DIM)], side=-1); w.angle((0, 0), 14.5, 0, Q.first.a, rn("{C.spring.first.a:.1f}°", "C"), side="start", clear=True, pos=(171, 72))
    # between the pins, 100:1
    win = frame_box(s, 221, 18, 287, 96); w = View(s, (254, 57), 100, o=(pn.x, pn.y), turn=90 - pn.angle_deg); L = lambda q: [pol(pn.radius + q, x) for x in np.linspace(pn.angle_deg - 6, pn.angle_deg + 6, 25)]; [w.smooth(L(q), clip=win, close=False) for q in (-th / 2, th / 2)]; [w.circle((q.x, q.y), q.r) for q in d.C.pins]; label(s, 254, 102, "At the pins, 100:1", "wire midway, balance at rest")
    n = np.array(pn.normal); t = np.array([-n[1], n[0]]); o = np.array([pn.x, pn.y]); g = (th + pn.clear_gap) / 2; w.dim(o - n * g, o + n * g, 23, rn("{G.hairspring.thickness+G.hairspring.pins.clear_gap:.3f}", "hairspring.pin_gap", "hs_pin_gap"), "y", t=1); q = d.C.pins[0]
    s.leader(w.p((d.C.pins[1].x + q.r * t[0] * .7 + n[0] * q.r * .7, d.C.pins[1].y + q.r * t[1] * .7 + n[1] * q.r * .7)), (247, 28), rn("2 × Ø{2*C.pins[0].r:.2f}", "A"), side=-1); w.poly([o - n * .35, o + n * .35], THIN, "axis", False, clip=win, layer="axis"); s.text(224, 92, "outward is up", SMALL)
    # wire, 200:1
    zc = e.hairspring.z0 + e.hairspring.h / 2; w = View(s, (158, 141), 200, o=(0, zc)); w.shape([box(-th / 2, e.hairspring.z0, th / 2, e.hairspring.z1)], 45, 1.4); w.dim((-th / 2, e.hairspring.z0), (th / 2, e.hairspring.z0), -5, rn("{G.hairspring.thickness:.4f}", "C", "hs_thick", digits=4), "x", t=1); w.dim((-th / 2, e.hairspring.z0), (-th / 2, e.hairspring.z1), -6, rn("{C.ends.hairspring.h:.2f}", "hairspring.height", "hs_height"), "y"); label(s, 168, 178, "Wire, 200:1")
    # collet and spring from the side, 50:1
    zc = e.collet.z0 + e.collet.h / 2; v = View(s, (76, 160), 50, o=(0, zc)); v.shape(M.section(d, "collet", math.pi / 2, bal), 45, 1.4); win = box(26, 130, 128, 190); hs = M.section(d, "hairspring", math.pi / 2, bal); v.shape([q for q in hs if abs(q.centroid.x) < 1.05], None, clip=win); v.axis((0, zc - .34), (0, zc + .34)); label(s, 76, 193, "Collet, 50:1", "section, first coils beside it")
    v.dim((ro, e.collet.z0), (ro, e.collet.z1), 21, rn("{C.ends.collet.h:.2f}", "stack.collet_height"), "y", t=-1); v.dim((-ro, e.collet.z0), (-ro, e.hairspring.z0), -5, rn("{C.ends.hairspring.z0-C.ends.collet.z0:.2f}", "stack.collet_under_spring", "hs_plane"), "y", t=-1)
    v.dim((-rb, e.collet.z0), (rb, e.collet.z0), -5.5, rn("Ø{C.collet.bore:.3f}", "1981:collet/hole|A", "co_bore"), "x", clear=True); v.dim((-ro, e.collet.z1), (ro, e.collet.z1), 6, rn("Ø{2*C.raw.collet[1].r:.2f}", "hairspring.collet_radius", "co_outer", digits=2), "x"); s.datum(v.p((rb, zc + .1)), math.pi, "A", 5)
    # tables
    r = lambda n, k: (n, "{C.spring.%s.r:.3f}" % k, "{C.spring.%s.a:.1f}°" % k, "{C.spring.%s.turn:.2f}" % k, "{C.spring.%s.s:.2f}" % k)
    s.table(192, 118, [("Along the middle of the wire", 36, "start"), ("radius", 14, "end"), ("angle", 15, "end"), ("turns", 13, "end"), ("wire", 16, "end")], [r("Leaves the collet", "first"), r("One turn before the bend", "last_coil"), r("Outward bend begins", "dogleg"), r("On the arc of the pins", "arc"), r("Between the pins", "pins"), r("In the stud", "stud")], lead=4.0)
    y = 154
    for f_, t_ in ((["runout", "{up('hs_centre'):.2f}", "A"], "first coil, while the collet turns on the staff"), (["runout", "{up('hs_flat'):.2f}", "A"], "all coils, seen from the side")): X = s.frame(203, y, f_); s.para(X + 2, y + 3.4, 287 - X - 2, t_); y += 8
    k = "(1.5*lo('hs_step')/G.hairspring.thickness*86400)"
    s.table(28, 208, [("What a small error does to the rate", 84, "start"), ("s a day", 20, "end")], [
        ("Wire {lo('hs_step'):.3f} thicker", "{1.5*lo('hs_step')/G.hairspring.thickness*86400:+.0f}"), ("Wire {lo('hs_step'):.3f} higher", "{.5*lo('hs_step')/G.hairspring.height*86400:+.0f}"), ("Wire {up('hs_step'):.0f} mm longer, collet to pins", "{-.5*up('hs_step')/C.spring.pins.s*86400:+.0f}"),
        ("Regulator pins one degree toward the stud", "{-.5*pi/180*G.hairspring.pins.radius/C.spring.pins.s*86400:+.0f}")], lead=4.0)
    s.table(146, 208, [("The spring as a whole", 88, "start"), ("", 20, "end")], [
        ("Wire from collet to stud, mm", "{G.hairspring.length:.2f}"), ("Turns, collet to stud", "{G.hairspring.turns:.1f}"), ("Space between coils at rest, mm", "{G.hairspring.coil_gap_at_rest:.3f}"), ("Weight, mg", "{G.hairspring.mass_mg:.2f}"),
        ("Strength from the section, collet to pins, µN m per radian", "{P.hairspring.young*1000*C.ends.hairspring.h*G.hairspring.thickness**3/12/C.spring.pins.s*1000:.3f}"), ("Strength the beat asks for, a third of the spring's inertia in", "{(P.balance.inertia+W.parts.hairspring.inertia_mg_cm2/3)*(pi*P.beat.beats_per_hour/3600)**2/10000:.3f}")], lead=4.0)
    x, w_ = 296, 108; y = s.notes(x, 19, w_, "What matters", [
        "Nobody rolls a wire well enough to order this spring by its size: {lo('hs_step'):.3f} mm of thickness is {1.5*lo('hs_step')/G.hairspring.thickness*86400/60:.0f} minutes a day. Order it by strength, for a balance of {P.balance.inertia:.0f} mg cm² at {P.beat.beats_per_hour:.0f} beats an hour, then count it to the beat and cut.",
        "Wound anticlockwise going outward, seen from the bridge side. {G.hairspring.turns:.1f} turns; the angle between the two ends, {(C.spring.stud.a-C.spring.first.a)%360:.0f}°, decides how the hanging positions differ. Do not move it to correct the length: change the wire.",
        "The bend that lifts the last coil out to the pins turns within {C.spring.arc.s-C.spring.dogleg.s:.1f} mm of wire. From there to the stud the wire lies on one circle about the staff, so the pins can travel without pushing it."])
    y = s.notes(x, y, w_, "Making it", [
        "{P.hairspring.alloy} (ETA IH 6497-1, section 8), drawn, rolled, wound four together, heat set. Etastable is ETA's name for its treatment; the recipe is not public. Elastic modulus here: {P.hairspring.young:.0f} GPa.",
        "Inner end laser welded to the collet, spot {lo('co_spot'):.2f} to {up('co_spot'):.2f} wide (assumed), no spatter toward the next coil: only {G.hairspring.coil_gap_at_rest:.2f} is free there.",
        "Collet split once, bored {C.staff.collet.d-C.collet.bore:.3f} under the staff. ETA names Nivatronic for the collet; parts.csv lists {part('collet').material}."])
    y = s.notes(x, y, w_, "Edges", ["No burr on the wire, no twist at the bend. Collet edges broken, slot free of burrs on the staff side."])
    y = s.notes(x, y, w_, "How to measure it", [
        "Spring free, collet on a staff, under a 10× profile projector with this view as the overlay. Radius to {up('hs_centre'):.2f}.",
        "Wire from shadow pictures at ten places, never by contact. The free spring must come back to the same picture after a full swing."])
    s.notes(x, y, w_, "Open", [*otherwise(d, [("collet/diameter", "2*C.raw.collet[1].r", "a collet of"), ("collet/hole", "C.collet.bore", "a collet hole of"), ("collet/height", "C.ends.collet.h", "a collet height of"), ("collet/height under the spring", "C.ends.hairspring.z0-C.ends.collet.z0", "under the spring")]), "Pin gap is the free play of the wire, both sides together, plus the wire. The curve is computed (engine/hairspring.js) after the shape on ETA's page; no table of ETA's coil exists in public."])
    return s, ["{P.hairspring.alloy}; collet {part('collet').material}", "heat set after winding (Etastable at ETA, recipe not public)", "{part('hairspring').finish}", "no burr, no twist", GEN]
