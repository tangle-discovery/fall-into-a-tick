"""Sheets 1 to 3: escape wheel, pallet fork with its stones, balance staff."""
from common import *


# ------------------------------------------------------------------------------------------------ 1
def escape_wheel(d):
    s = Sheet(d, 1, "escape_wheel", "Escape wheel", "20:1, 50:1, 100:1"); E = d.G.escapement.escape_wheel; T = 360 / E.teeth; rn = s.dim_runs; W_ = "G.escapement.escape_wheel."; sh = d.P.escapement_shape
    v = View(s, (99, 87), 20); v.smooth(E.outline); [v.smooth(w) for w in E.windows]                     # plan
    r = d.C.wheel.bore.r; v.circle((0, 0), r); v.cross((0, 0), E.heel_radius + .2); v.circle((0, 0), E.heel_radius, THIN, "ghost", layer="ghost")
    label(s, 99, 160, "Plan", "20:1, seen from the balance side; turns clockwise")
    v.angle((0, 0), 20 * E.heel_radius + 6, 90, 90 + T, rn("{G.escapement.escape_wheel.teeth:.0f} × {360/G.escapement.escape_wheel.teeth:.0f}°", "train.escape_wheel"), ext=20 * E.heel_radius + 1.5)
    s.leader(v.p(pol(r, -47)), (140, 149), rn("Ø{2*C.wheel.bore.r:.3f}", "1981:escape wheel/hole|A", "ew_bore")); s.datum(v.p(pol(r, 222)), rad(138), "B", 8)
    s.leader(v.p(pol(sh.hub_radius, 118)), (84, 69), rn("R{P.escapement_shape.hub_radius:.2f}", "escapement_shape.hub_radius"), side=-1)
    q = sh.arm_width / 2; v.dim((-q, -1.45), (q, -1.45), 0, rn("{P.escapement_shape.wheel_arms:.0f} × {P.escapement_shape.arm_width:.2f}", "escapement_shape.arm_width"), "x", t=-1)
    s.leader(v.p(pol(E.rim_outer - sh.rim_width, 152)), (75, 77), rn("R{G.escapement.escape_wheel.rim_outer-P.escapement_shape.rim_width:.2f}", "C"), side=1)
    zoom(s, v, (E.toe[0] - .12, E.toe[1] - .28), .5, "D", (v.p(E.toe)[0] + 11.5, v.p(E.toe)[1] - 1)); cutmark(s, (30, 87), (168, 87), "C", (0, -1))
    # one tooth at 100:1
    x0, y0, x1, y1 = 173, 20, 287, 113; w = View(s, (241, 111), 100, o=(E.toe[0], E.rim_outer - .07)); win = box(x0, y0, x1, y1); w.smooth(E.outline, clip=win); s.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], THIN, watch=False)
    toe, heel = E.toe, E.heel; f = sh.tooth_front_angle; label(s, 230, 119, "D", "100:1, every tooth alike")
    for R in (E.toe_radius, E.heel_radius): w.poly([pol(R, 90 + t) for t in np.linspace(-14, 14, 41)], THIN, "ghost", False, clip=win, layer="ghost")
    w.poly([(0, 2.44), (0, 3.33)], THIN, "axis", False, clip=win, layer="axis")
    w.angle(toe, 40, 270 - f, 270, rn("{P.escapement_shape.tooth_front_angle:.1f}°", "escapement_shape.tooth_front_angle", "ew_front", digits=0, deg=True), at=281, side="start")
    w.dim(heel, toe, 7, rn("{hypot(G.escapement.escape_wheel.toe[0]-G.escapement.escape_wheel.heel[0],G.escapement.escape_wheel.toe[1]-G.escapement.escape_wheel.heel[1]):.3f}", "C"))
    e = s.leader(w.p(pol(E.toe_radius, 87.6)), (256, 73), rn("R{G.escapement.escape_wheel.toe_radius:.3f}", "C", "ew_toe")); s.leader(w.p(pol(E.heel_radius, 97.6)), (201, 29), rn("R{G.escapement.escape_wheel.heel_radius:.3f}", "1981:escape wheel/diameter*2|escapement.escape_wheel_diameter", "ew_heel"), side=-1)
    s.leader(w.p(pol(E.rim_outer, 82)), (268, 100), rn("R{G.escapement.escape_wheel.rim_outer:.2f}", "C"))
    m = ((toe[0] * .62 + heel[0] * .38), (toe[1] * .62 + heel[1] * .38)); s.rough(w.p(m), "Ra {up('ra_working'):.2f}", 0, "{src('ra_working')}", lead=(247, 34))
    m = (toe[0] - math.sin(rad(f)) * .24, toe[1] - math.cos(rad(f)) * .24); s.rough(w.p(m), "Ra {up('ra_working'):.2f}", 0, "{src('ra_working')}", lead=(267, 86))
    s.text(177, 66, "Back and gullet", SMALL); s.text(177, 70, "Ra {up('ra_rest'):.1f}", SMALL)
    s.frame(256, 55, ["position", "{2*up('ew_pitch'):.3f}", "A", "B"]); s.text(256, 63.8, "{G.escapement.escape_wheel.teeth:.0f} × toe, along the rim", SMALL); point(s, w.p(toe), (256, 57.6))
    # section through two arms, and its two ends at 100:1
    a = d.G.layout.escapement_frame.angle_rad; ps = M.section(d, "escape_wheel", a); zm = d.G.layout.escape_plane_z; b = View(s, (99, 183), 20, o=(0, zm)); b.shape(ps, gap=.9); b.axis((0, zm - .3), (0, zm + .3)); label(s, 99, 174, "C-C, 20:1"); th = d.C.wheel.thick
    win = box(24, 200, 98, 232); c = View(s, (61, 213), 50, o=(0, zm)); c.shape(ps, clip=win, gap=1.2); c.axis((0, zm - .16), (0, zm + .16)); label(s, 61, 237, "Hub, 50:1")
    c.dim((-r, zm - th / 2), (r, zm - th / 2), -5, rn("Ø{2*C.wheel.bore.r:.3f}", "1981:escape wheel/hole|A", "ew_bore"), "x", clear=True); s.datum(c.p((r + .1, zm + th / 2)), -math.pi / 2, "A", 3.2)
    win = box(112, 200, 160, 232); R = E.rim_outer; c = View(s, (142, 213), 100, o=(R, zm)); c.shape(ps, clip=win, gap=1.6); label(s, 126, 237, "Rim, 100:1")
    c.dim((R - .05, zm - th / 2), (R - .05, zm + th / 2), 14, rn("{C.wheel.thick:.2f}", "escapement.escape_wheel_thickness", "ew_thick"), "y", t=-1)
    t = s.table(173, 140, [("Working points, mm", 34, "start"), ("x", 17, "end"), ("y", 17, "end"), ("radius", 18, "end"), ("angle", 18, "end")], [
        ("Toe, locking corner", *("{G.escapement.escape_wheel.toe[%d]:.4f}" % i for i in (0, 1)), "{G.escapement.escape_wheel.toe_radius:.4f}", "{atan2(G.escapement.escape_wheel.toe[1],G.escapement.escape_wheel.toe[0]):.3f}°"),
        ("Heel, last corner", *("{G.escapement.escape_wheel.heel[%d]:.4f}" % i for i in (0, 1)), "{G.escapement.escape_wheel.heel_radius:.4f}", "{atan2(G.escapement.escape_wheel.heel[1],G.escapement.escape_wheel.heel[0]):.3f}°"),
        ("Foot of the front face", *("{G.escapement.escape_wheel.front_root[%d]:.4f}" % i for i in (0, 1)), "{hypot(*G.escapement.escape_wheel.front_root):.4f}", "{atan2(G.escapement.escape_wheel.front_root[1],G.escapement.escape_wheel.front_root[0]):.3f}°")])
    s.para(173, t + 1, 112, "Tooth with its toe at 90°. Turn by {360/G.escapement.escape_wheel.teeth:.0f}° for the next. The whole outline is in cad/dxf/escape_wheel.dxf, true size.")
    y = t + 12
    for f_, w_ in ((["flat", "{up('ew_thick'):.3f}"], "both faces"), (["runout", "{up('ew_wobble'):.2f}", "B"], "face near the rim, wheel riveted on its pinion, pinion held by its pivots")): X = s.frame(173, y, f_); s.para(X + 2, y + 2.6, 287 - X - 2, w_); y += 8.4
    # words
    x, w_ = 296, 108; y = s.notes(x, 19, w_, "What matters", [
        "The toe lands and rests on ruby, the heel lets go. Those two circles decide lock and drop. Measure both on all {G.escapement.escape_wheel.teeth:.0f} teeth from the bore, and give the shop's list with the wheel.",
        "{up('ew_toe'):.3f} mm on the toe is {abs(T.change_for_each_limit.lock_entry.tooth_landing):.2f}° of lock on the entry stone and {abs(T.change_for_each_limit.lock_exit.tooth_landing):.2f}° on the exit stone, out of {G.escapement.angles_deg.lock:.1f}°. The same on the heel is {abs(T.change_for_each_limit.lock_exit.tooth_leaving):.2f}°. Pitch: {up('ew_pitch'):.3f} mm takes {abs(T.change_for_each_limit.drop_to_exit.tooth_pitch):.2f}° of a drop of {G.escapement.angles_deg.drop:.1f}°.",
        "The front face is cut back {P.escapement_shape.tooth_front_angle:.1f}°, more than the draw, so only the corner touches."])
    y = s.notes(x, y, w_, "Edges", [
        "Locking corner (toe): no burr, corner radius {up('ew_corner'):.3f} at most. Do not break it by hand: tumble or polish in a stack. Heel the same.",
        "One bevel, on the side away from the stones' oil. ETA orders one bevel; its size is not published. {C.wheel.bevel:.2f} high on the solid: 0 means the CAD leaves it out.",
        "All other edges broken {lo('edge_break'):.2f} to {up('edge_break'):.2f}, no loose burr under a loupe. ISO 13715 for the terms."])
    y = s.notes(x, y, w_, "Heat and surface", [
        "Harden, temper to {lo('hv_wheel'):.0f} to {up('hv_wheel'):.0f} HV0.1, lap flat, polish the working faces last. Epilame on the finished wheel, then the working faces run in with Lubrifar as ETA does (IH 6497-1, section 8).",
        "Blank and grind, or wire cut and lap. Wire cutting leaves a white layer: take off {up('edm_skin'):.3f} (assumed) all round before polishing."])
    y = s.notes(x, y, w_, "How to measure it", [
        "Flat on the stage on A, centre by B on a tapered pin. Read toe and heel with a 20× objective, turning {360/G.escapement.escape_wheel.teeth:.0f}° at a time. Expect {up('centre_reading'):.3f} mm on a radius (assumed; ask for the certificate).",
        "Corner radius: shadow at 200×, or a SEM on one wheel in each batch.",
        "Outline without pinion weighs {G.escapement.escape_wheel.mass_mg:.2f} mg in steel."])
    y = s.notes(x, y, w_, "Open", [
        *otherwise(d, [("escape wheel/hole", "2*C.wheel.bore.r", "a hole of"), ("escape wheel/diameter", "2*G.escapement.escape_wheel.heel_radius", "a diameter of")]),
        "Ask first which pinion seat the wheel is for: ours is {C.pinion.seat.d:.2f}.",
        "A real wheel weighs more than ours (movement.yaml, escape_wheel_inertia). Its rim may be thicker than ETA draws it."])
    return s, ["{part('escape_wheel').material}", "{lo('hv_wheel'):.0f} to {up('hv_wheel'):.0f} HV0.1 (assumed)", "{part('escape_wheel').finish}", "toe and heel: no burr, R {up('ew_corner'):.3f} at most", GEN]


# ------------------------------------------------------------------------------------------------ 2
def pallet_fork(d):
    s = Sheet(d, 2, "pallet_fork", "Pallet fork with its stones", "20:1, 50:1"); X = d.G.escapement; F, S = X.fork, X.stones; rn = s.dim_runs; sh = d.P.escapement_shape; N = F.notch; turn = d.G.layout.escapement_frame.angle_rad
    o = (75, 112); v = View(s, o, 20); v.smooth(F.outline, corner=18); hub = d.C.arbor
    for n in ("entry", "exit"): v.poly(S[n].outline, THICK, fill="#ffffff")
    gp = F.guard_pin; v.poly(gp.outline, MID, "hidden", clip=box(0, 0, 420, v.p((0, N.bottom_y))[1])); v.circle((0, 0), hub.seat.r); v.circle((0, 0), hub.pivot.r); v.cross((0, 0), .75); v.axis((0, .8), (0, 4.62))
    label(s, 70, 152, "Fork, 20:1", "seen from the balance side")
    for n, side in (("entry", -1), ("exit", 1)):
        L = S[n].locking_corner; v.poly([(0, 0), L], THIN, "ghost", False)
    v.dim((0, 0), (0, N.mouth_y), 30, rn("{G.escapement.fork.notch.mouth_y:.3f}", "C", "fk_horn"), "y"); v.dim((0, 0), (0, gp.nose_centre[1] + gp.nose_radius), 39, rn("{G.escapement.fork.guard_pin.nose_centre[1]+G.escapement.fork.guard_pin.nose_radius:.3f}", "C", "fk_guard"), "y")
    v.dim((0, 0), (0, S.entry.locking_corner[1]), -42, rn("{-G.escapement.stones.entry.locking_corner[1]:.3f}", "C"), "y", t=1); v.dim((S.entry.locking_corner[0], -1.25), (0, 0), -8, rn("{-G.escapement.stones.entry.locking_corner[0]:.3f}", "C"), "x"); v.dim((0, 0), (S.exit.locking_corner[0], -1.25), -8, rn("{G.escapement.stones.exit.locking_corner[0]:.3f}", "C"), "x")
    s.datum(v.p(pol(hub.seat.r, 248)), rad(112), "B", 14); s.text(v.p((-1.3, 2.6))[0], v.p((-1.3, 2.6))[1], "Entry side", SMALL, "end"); s.text(v.p((.9, 2.6))[0], v.p((0, 2.6))[1], "Exit side", SMALL)
    IM = []                                                                                              # stones, 50:1
    for n, (x0, x1), cx in (("entry", (147, 215), 177), ("exit", (219, 287), 236)):
        q = S[n]; L, D, u, f = (np.array(z) for z in (q.locking_corner, q.letoff_corner, q.slot_axis.direction, q.push_direction)); y0, y1 = 18, 98; win = box(x0, y0, x1, y1); w = View(s, (cx, 80), 50, o=L); w.smooth(F.outline, w=THIN, dash="ghost", corner=18, clip=win, layer="ghost"); w.poly(q.outline, THICK, clip=win); s.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], THIN, watch=False)
        g = -L / np.hypot(*L); nrm = np.array([-g[1], g[0]]) * (1 if n == "entry" else -1); ar = lambda z: deg(math.atan2(z[1], z[0]))
        w.poly([L, L + g * .95], THIN, "ghost", False, clip=win, layer="ghost"); w.poly([L, L + nrm * 1.12], THIN, "axis", False, clip=win, layer="axis"); w.poly([L, L + (D - L) @ f * f], THIN, "axis", False, clip=win, layer="axis")
        w.angle(L, 46, ar(u), ar(nrm), rn("{P.escapement.draw_%s:.1f}°" % n, "escapement.draw_%s" % n, "st_draw", digits=0, deg=True), pos=(149, 50) if n == "entry" else (236, 33), clear=True)
        wd = "abs((G.escapement.stones.{0}.letoff_corner[0]-G.escapement.stones.{0}.locking_corner[0])*G.escapement.stones.{0}.push_direction[0]+(G.escapement.stones.{0}.letoff_corner[1]-G.escapement.stones.{0}.locking_corner[1])*G.escapement.stones.{0}.push_direction[1])".format(n)
        im = "abs(atan2(G.escapement.stones.{0}.letoff_corner[1]-G.escapement.stones.{0}.locking_corner[1],G.escapement.stones.{0}.letoff_corner[0]-G.escapement.stones.{0}.locking_corner[0])-atan2(G.escapement.stones.{0}.push_direction[1],G.escapement.stones.{0}.push_direction[0]))".format(n)
        w.angle(L, 13, ar(D - L), ar(f), rn("{%s:.1f}°" % im, "C"), side="start", pos=(199, 81) if n == "entry" else (225, 92))
        P0 = L + u * .45; w.dim(P0, P0 + f * d.P.escapement.stone_width, 0, rn("{%s:.3f}" % wd, "escapement.stone_width", "st_width"), t=1 if n == "entry" else -1, clear=True); IM.append(im)
        s.text(x1 - 5.5 if n == "entry" else x0 + 2, y0 + 5, "E" if n == "entry" else "X", HEAD); s.text((x0 + x1) / 2, 103, ("Entry" if n == "entry" else "Exit") + " stone, 50:1", 3.3, "middle")
    # notch and horns, 50:1
    x0, y0, x1, y1 = 147, 110, 215, 172; win = box(x0, y0, x1, y1); w = View(s, (181, 155), 50, o=(0, N.bottom_y)); w.smooth(F.outline, corner=18, clip=win); w.poly(gp.outline, MID, "hidden", clip=win, layer="ghost"); w.axis((0, N.bottom_y - .25), (0, 4.5)); s.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], THIN, watch=False); s.text(x0 + 2, y0 + 4.2, "N", HEAD); s.text(181, 177, "Notch and horns, 50:1", 3.3, "middle")
    yb = N.bottom_y + .07; w.dim((-N.half_width, yb), (N.half_width, yb), 0, rn("{2*G.escapement.fork.notch.half_width:.3f}", "escapement.notch_width", "fk_notch", size=2.8), "x", clear=True); ti = F.horn.inner[-1]
    w.dim((-ti[0], ti[1]), (ti[0], ti[1]), 14.5, rn("{2*G.escapement.fork.horn.inner[8][0]:.2f}", "escapement_shape.fork_width"), "x", clear=True)
    w.dim((N.half_width, N.bottom_y), (N.half_width, N.mouth_y), 16.2, rn("{G.escapement.fork.notch.mouth_y-G.escapement.fork.notch.bottom_y:.2f}", "C"), "y")
    s.rough(w.p((N.half_width, N.mouth_y - .05)), "Ra {up('ra_notch'):.1f}", 0, "{src('ra_notch')}", lead=(187, 125))
    # section on the line of centres, 20:1
    zm = d.G.layout.escape_plane_z; a = turn + math.pi / 2; c = View(s, (53, 178), 20, o=(0, zm))
    c.shape(M.section(d, "pallet_fork", a), gap=1.2); c.shape(M.section(d, "guard_pin", a, at=d.G.layout.escapement_frame.origin), ang=-45, gap=.8); c.shape(M.section(d, "pallet_arbor", a), ang=None); c.axis((0, zm - 1.05), (0, zm + .85)); label(s, 82, 208, "Section on the line of centres, 20:1")
    b = d.C.ends.pallet_fork; c.dim((1.2, b.z0), (1.2, b.z1), 25, rn("{C.ends.pallet_fork.h:.2f}", "escapement_shape.lever_thickness", "fk_thick"), "y", t=1); g_ = d.C.ends.guard_pin; s.datum(c.p((1.9, b.z1)), -math.pi / 2, "A", 5)
    A = d.C.arbor; c.dim((0, A.shoulder_low), (0, A.shoulder_high), -17, rn("{C.arbor.shoulder_high-C.arbor.shoulder_low:.2f}", "stack.pallet_arbor_shoulders", "pa_shoulder"), "y", t=-1)
    s.leader(c.p((A.pivot.r, A.pivot_top_z)), (68, 166), rn("2 × Ø{C.arbor.pivot.d:.3f}", "escapement.pallet_pivot_diameter", "pa_pivot"))
    s.frame(105, 192, ["square", "{up('pa_square'):.2f}", "A"]); s.text(105, 200.5, "arbor to the fork", SMALL)
    # the two stones and the angles they make
    e = lambda q: [q.format("entry"), q.format("exit")]; R = lambda name, q, z="": (name, *e(q), z)
    s.table(28, 220, [("Each stone in its place", 47, "start"), ("entry", 21, "end"), ("exit", 21, "end"), ("allowed", 22, "end"), ("", 4, "start")], [
        R("Locking corner x, mm", "{{G.escapement.stones.{0}.locking_corner[0]:.4f}}", "±{up('st_out'):.3f}"), R("Locking corner y, mm", "{{G.escapement.stones.{0}.locking_corner[1]:.4f}}", "±{up('st_out'):.3f}"),
        R("Let-off corner x, mm", "{{G.escapement.stones.{0}.letoff_corner[0]:.4f}}"), R("Let-off corner y, mm", "{{G.escapement.stones.{0}.letoff_corner[1]:.4f}}")], lead=3.9)
    s.table(147, 184, [("What the angles do", 56, "start"), ("entry", 21, "end"), ("exit", 21, "end"), ("worst case", 24, "end")], [
        R("Draw at the corner", "{{P.escapement.draw_{0}:.1f}}°", "±{up('st_draw'):.0f}°"), R("Draw with the lever on its banking", "{{G.escapement.stones.{0}.draw_at_rest_deg:.1f}}°"),
        ("Lock at drop, lever angle", *["{G.escapement.angles_deg.lock:.2f}°"] * 2, "{T.worst_solved.lock_entry:.2f}, {T.worst_solved.lock_exit:.2f}"), ("Run to the banking", *["{G.escapement.angles_deg.run_to_bank:.2f}°"] * 2, "{T.worst_solved.run_entry:.2f}, {T.worst_solved.run_exit:.2f}"),
        ("Drop after this stone, wheel angle", *["{G.escapement.angles_deg.drop:.2f}°"] * 2, "{T.worst_solved.drop_to_exit:.2f}, {T.worst_solved.drop_to_entry:.2f}"),
        R("Locking radius, mm", "{{G.escapement.stones.{0}.locking_radius:.3f}}"), ("Stone out of the slot, mm", *["{P.escapement_shape.stone_proud:.2f}"] * 2, "±{up('st_out'):.3f}"), ("Impulse face to the square end", *("{%s:.1f}°" % q for q in IM), "±{up('st_impulse'):.2f}°"), ("Length of the locking edge, mm", *["{P.escapement.stone_length:.2f}"] * 2, "±{up('st_length'):.2f}"), ("Height of the stone, mm", *["{P.escapement.stone_thickness:.2f}"] * 2, "±{up('st_thick'):.3f}")], lead=3.9)
    x, w_ = 296, 108; y = s.notes(x, 19, w_, "What matters", [
        "Stones first, fork second. A stone {up('st_out'):.3f} out of its place moves lock by {abs(T.change_for_each_limit.lock_entry.entry_stone):.2f}° and the run to the banking by as much. Set both under a depth tool, then flow the shellac.",
        "Draw: each stone may tilt {up('st_tilt'):.0f}° in its slot. It changes lock by {abs(T.change_for_each_limit.lock_entry.stone_angle):.2f}° and must never fall under {lo('draw_least'):.0f}°, or a knock leaves the lever off its banking (assumed).",
        "Notch {2*G.escapement.fork.notch.half_width:.3f} for a jewel of {2*G.escapement.impulse_jewel.round_radius:.3f}: {T.drawn.jewel_free:.3f} free. Its middle plane passes through B within {up('fk_skew'):.2f} at the notch.",
        "The guard pin must stop at the roller before the jewel can meet a horn: shake {T.drawn.guard_shake:.2f}° against {G.escapement.angles_deg.horn_shake:.2f}°."])
    y = s.notes(x, y, w_, "Fork", [
        "Blank: {part('pallet_fork').material}. Chemical nickel {up('ni_fork'):.1f} µm (ETA IH 6497-1, section 8). Notch and horns after plating: burnish, Ra {up('ra_notch'):.1f}.",
        "Slots {P.escapement.stone_width:.3f} plus {C.fork.shellac:.3f} each side for shellac, square to A. Mill both in one setting from B.",
        "Edges broken {lo('edge_break'):.2f} to {up('edge_break'):.2f}; the notch mouth rounded, never sharp, no burr toward the jewel."])
    y = s.notes(x, y, w_, "Stones", [
        "Synthetic ruby, corundum. Locking, impulse and side faces Ra {up('ra_stone'):.3f}. Locking corner whole at 100×, radius {up('st_corner'):.3f} at most, no chip on either working corner.",
        "Epilame on the working faces (ETA). Oil: {P.oil.pallet_stones}, on the stones only."])
    y = s.notes(x, y, w_, "How to measure it", [
        "Fork on A, arbor hole B on a pin, the notch squared to the stage. Read the four working corners of the table; {up('centre_reading'):.3f} mm is the repeat to expect (assumed).",
        "Draw by the goniometer eyepiece along the locking face: {up('gonio'):.1f}° over the length of the face (assumed).",
        "Whole fork with stones, pin and arbor: {P.escapement.fork_mass:.1f} mg, weighed on a real one."])
    s.notes(x, y, w_, "Open", [
        "Lock, run and stone height are assumed in movement.yaml. Worst case is every error of tolerances/escapement_stack.csv at its limit at once: below zero means the watch needs its stones set by hand, which is how it is done."])
    return s, ["{part('pallet_fork').material}; stones {part('pallet_stone_entry').material}", "none; arbor 20AP, {lo('hv_staff'):.0f} to {up('hv_staff'):.0f} HV0.05 (assumed)", "{part('pallet_fork').finish}; stones polished, epilame", "locking corners R {up('st_corner'):.3f} at most, whole at 100×", GEN]


# ------------------------------------------------------------------------------------------------ 3
def balance_staff(d):
    s = Sheet(d, 3, "balance_staff", "Balance staff", "50:1, 200:1"); rn = s.dim_runs; S = d.C.staff; ps = M.section(d, "balance_staff"); z0, z1 = S.end_low, S.end_high; mid = (z0 + z1) / 2
    v = View(s, (156, 72), 50, o=(mid, 0)); turned_view(s, v, ps); v.axis((z0 - .1, 0), (z1 + .1, 0)); label(s, 156, 136.5, "Staff, 50:1, lower end at the left")
    f = lambda k, r=None: (S[k].z0 + S[k].z1) / 2
    dia = lambda k, y, src, lim, extra="": s.leader(v.p((S[k].z0 + (S[k].z1 - S[k].z0) * .5, S[k].r)), y, rn("Ø{2*C.staff.%s.r:.3f}" % k, src, lim), side=1)
    dia("roller", (118, 30), "A", "bs_seat_roller"); s.text(118.8, 34, "roller", SMALL); dia("balance", (184, 24), "A", "bs_seat_balance"); s.text(184.8, 28, "balance, riveted", SMALL); dia("collet", (206, 36), "A", "bs_seat_collet"); s.text(206.8, 40, "collet", SMALL); dia("flange", (150, 18), "A", "general"); s.text(150.8, 22, "seat of the balance", SMALL)
    top = lambda z, r: (z, -r)
    lv = [("{C.staff.roller.z1-C.staff.end_low:.2f}", S.roller.z1, 8), ("{C.staff.balance.z0-C.staff.end_low:.2f}", S.balance.z0, 14.5), ("{C.staff.end_high-C.staff.end_low:.3f}", z1, 21)]
    for t, z, at in lv: r = max(p[0] for q in ps for p in q.exterior.coords if abs(p[1] - z) < 1e-6) if z != z1 else 0; v.dim((z0, -S.flange.r), (z, -S.flange.r), -at, rn(t, "stack.staff_length" if z == z1 else "A", "bs_length" if z == z1 else "general", digits=3 if z == z1 else 2), "x")
    v.dim((S.balance.z0, -S.flange.r), (S.balance.z1, -S.flange.r), -8, rn("{C.staff.balance.z1-C.staff.balance.z0:.2f}", "A"), "x"); v.dim((S.collet.z0, -S.flange.r), (S.collet.z1, -S.flange.r), -14.5, rn("{C.staff.collet.z1-C.staff.collet.z0:.2f}", "A"), "x")
    t = d.C.raw.balance_staff[1]; s.leader(v.p(((t.z0 + t.z1) / 2, -t.r)), (72, 101), rn("2 × Ø{2*C.raw.balance_staff[1].r:.2f}", "1981:staff/thin parts behind the pivots (tigerons)|A"), side=-1)
    s.datum(v.p((f("low"), S.low.r)), rad(-90), "A", 10); s.datum(v.p((f("high"), S.high.r)), rad(-90), "B", 10)
    X = s.frame(40, 26, ["runout", "{up('bs_runout'):.3f}", "A-B"]); s.text(40, 34.6, "roller, balance and collet seats", SMALL); X = s.frame(40, 41, ["runout", "{up('bs_flange'):.3f}", "A-B"]); s.text(40, 49.6, "face of the flange", SMALL); s.frame(228, 92, ["round", "{up('bs_round'):.3f}"]); s.text(228, 100.6, "both pivots, all along", SMALL)
    zoom(s, v, (z0 + .13, 0), .19, "L", (v.p((z0, 0))[0] - 6, v.p((0, 0))[1] - 7)); zoom(s, v, (z1 - .13, 0), .19, "U", (v.p((z1, 0))[0] + 6, v.p((0, 0))[1] - 7))
    # pivots at 200:1
    for k, x0, e, sg, nm in (("low", 30, z0, 1, "L, lower pivot"), ("high", 162, z1, -1, "U, upper pivot")):
        q = S[k]; x1 = x0 + 124; y0, y1 = 142, 214; win = box(x0, y0, x1, y1); at = (x0 + 14, 180) if sg > 0 else (x1 - 14, 180); w = View(s, at, 200, o=(e, 0)); turned_view(s, w, ps, win); w.poly([(e - sg * .05, 0), (e + sg * .56, 0)], THIN, "axis", False, clip=win, layer="axis"); s.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], THIN, watch=False); s.text((x0 + x1) / 2, 219.5, nm + ", 200:1", 3.6, "middle")
        m = q.z0 if sg > 0 else q.z1; w.dim((m, -q.r), (m, q.r), -14 * sg, rn("Ø{2*C.staff.%s.r:.3f}" % k, "balance.pivot_diameter", "bs_pivot", size=3.0), "y")
        a, b = (q.z0, q.z1); w.dim((a, -q.r), (b, -q.r), -13, rn("{C.staff.%s.h:.2f}" % k, "A"), "x")
        foot = b if sg > 0 else a; s.leader(w.p((foot, q.r)), (w.p((foot, 0))[0] + 28 * sg, 163), rn("R {lo('bs_root'):.2f} to {up('bs_root'):.2f}", "A"), side=sg)
        s.text(w.p((foot, 0))[0] + 29 * sg, 167, "trumpet, rolled", SMALL, "start" if sg > 0 else "end")
        s.rough(w.p((a + q.h * (.3 if sg > 0 else .7), q.r)), "Ra {up('ra_pivot'):.2f}", 0, "{src('ra_pivot')}"); s.text(w.p((e, 0))[0] + (-11 if sg > 0 else 11) * .9, 208.6, "end domed, flat", SMALL, "start" if sg > 0 else "end"); s.text(w.p((e, 0))[0] + (-11 if sg > 0 else 11) * .9, 212.2, "{lo('bs_flat'):.2f} to {up('bs_flat'):.2f} across", SMALL, "start" if sg > 0 else "end")
    st = lambda k, n, c: (n, "{C.staff.%s.z0-C.staff.end_low:.3f}" % k, "{C.staff.%s.z1-C.staff.end_low:.3f}" % k, "{2*C.staff.%s.r:.3f}" % k, "", c)
    s.table(30, 232, [("Cylinders, measured from the lower end, mm", 62, "start"), ("from", 17, "end"), ("to", 17, "end"), ("diameter", 21, "end"), ("", 4, "start"), ("carries", 50, "start")], [st("low", "Lower pivot", "hole jewel, cap jewel"), st("roller", "Roller seat", "double roller, pressed"), st("flange", "Flange", "the balance rests on it"), st("balance", "Balance seat", "balance, riveted"), st("collet", "Collet seat", "collet, by friction"), st("high", "Upper pivot", "hole jewel, cap jewel")])
    x, w_ = 296, 108; y = s.notes(x, 19, w_, "What matters", [
        "The two pivots are the datum: in the watch the staff turns on nothing else. Hold it by both in ruby V jaws and read every seat while it turns.",
        "Pivot {2*C.staff.low.r:.3f} in a hole of {2*C.staff.low.r+P.balance.jewel_hole_clearance:.3f}, both printed on the 1981 Unitas sheet. {up('bs_pivot'):.0f} up and {-lo('bs_pivot'):.3f} down keeps at least the printed play.",
        "Length sets the endshake, {P.fits.endshake_balance:.2f}. A staff short by {-lo('bs_length'):.3f} adds that much shake, no more.",
        "Three seats, three presses: balance {C.staff.balance.d-C.balance.bore:.3f}, roller {C.staff.roller.d-C.roller.bore:.3f}, collet {C.staff.collet.d-C.collet.bore:.3f} smaller than the staff."])
    y = s.notes(x, y, w_, "Making it", [
        "Turn from 20AP bar between the centres of the bar itself, leaving {lo('bs_stock'):.2f} to {up('bs_stock'):.2f} on the pivots. Harden in a neutral atmosphere, temper to {lo('hv_staff'):.0f} to {up('hv_staff'):.0f} HV.",
        "Then roll both pivots, the trumpet with them, to size and Ra {up('ra_pivot'):.2f}. Rolling gives the finish and the last of the hardness; steel softer than {up('hv_roll'):.0f} HV hardly takes it (EP 2757423 A1).",
        "Round the ends on the lantern, polish. Epilame the finished staff, as ETA does."])
    y = s.notes(x, y, w_, "Edges", ["No corner between pivot and trumpet at 200×. Rim of the flange and rivet edge broken {lo('edge_break'):.2f}. The balance seat keeps a sharp lip to rivet over."])
    y = s.notes(x, y, w_, "How to measure it", [
        "Pivots: laser micrometer or a comparator with flat ruby jaws, three heights, two turns. Expect {up('pivot_reading'):.4f} mm (assumed).",
        "Runout: ruby V jaws on both pivots, lever probe of {up('probe'):.1f} N or less, or the shadow at 100×. Push the staff into the jaws, never out of them: it weighs {W.parts.balance_staff.mass_mg:.1f} mg.",
        "Hardness on the end of a cut staff, HV0.05, not on the pivot. Ra from a white light microscope, along the axis."])
    s.notes(x, y, w_, "Open", [
        "The solid has a short cone where this sheet asks for a trumpet. The sheet rules.",
        "Length, pivots and collet bore are printed on the 1981 Unitas sheet (movement.yaml, stack). The steps between are ours, to fit the parts around them.",
        *otherwise(d, [("staff/pivots", "2*C.staff.low.r", "pivots of"), ("staff/length", "C.staff.end_high-C.staff.end_low", "a length of"), ("staff/thin parts behind the pivots (tigerons)", "2*C.raw.balance_staff[1].r", "behind the pivots")]),
        "Tolerances follow a staff of another watch, printed by its maker: see drawings/limits.csv."])
    return s, ["{part('balance_staff').material}", "{lo('hv_staff'):.0f} to {up('hv_staff'):.0f} HV, pivots rolled after (assumed)", "pivots and ends rolled Ra {up('ra_pivot'):.2f}, seats Ra {up('ra_seat'):.1f}, epilame", "no edge at the pivot root; rest {lo('edge_break'):.2f} to {up('edge_break'):.2f}", GEN]
