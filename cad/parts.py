"""Every part of the movement as a solid in the movement frame. Numbers come from movement.yaml through watch/, shapes from
cad/measured/outlines.json, the escapement from build/geometry.json. A bare number below is a small shape choice (a bevel, a
relief) and says so where it matters."""
import hashlib, inspect, json, math, os, sys
from pathlib import Path
import numpy as np
from build123d import Axis, Edge, Face, Location, Plane, Solid, Vector, Wire
from watch import gears as G, params as WP, layout as LY
import cache as C, kit
from kit import *

M = MEASURED["parts"]; TURNED = MEASURED["turned"]
# holes of ETA's plate (cad/measured/outlines.json, main_plate): steady pins of each bridge, the two pins under the pallet bridge, the sinks of the dial screws
STEADY = {"barrel_bridge": ((-6.999, 14.998), (14.998, -6.999)), "train_bridge": ((-13.598, -10.499), (-11.498, 5.999)), "balance_cock": ((0.700, -16.798), (8.319, -13.999))}      # of four and three drawn, the pair farthest apart: assumed
PB_PINS = ((-8.279, -10.748), (-4.108, -6.083)); DIAL_SINKS = ((9.969, -11.588), (-11.148, 10.749))


class Watch:
    def __init__(self, P=None, geom=None):
        P = P or WP.load(); lay, gears = LY.solve(P); S = dict(P["stack"]); F = P["fits"]
        S["balance_cap_high"] = S["balance_cap_low"] + S["staff_length"] + F["endshake_balance"]; S["pallet_high"] = S["pallet_low"] + S["pallet_arbor_shoulders"] + F["endshake_pallet"]
        self.log = C.Log(); self.plain = (P, geom); self.roots = {n: C.Seen(d, (n,), self.log) for n, d in dict(P=P, lay=lay, gears=gears, geom=geom or {}, S=S, at={n: tuple(v) for n, v in lay["arbors"].items()}).items()}
        self.parts = {}; self.memo = {}; self.made = {}

    # what the methods below read, always through the log
    P, lay, gears, geom, S, at = (property(lambda self, n=n: self.roots[n]) for n in ("P", "lay", "gears", "geom", "S", "at"))
    k = property(lambda self: self.lay["scale"]); z = property(lambda self: self.lay["z"]); F = property(lambda self: self.P["fits"]); rho = property(lambda self: self.P["materials"])
    top = property(lambda self: self.lay["top_z"]); zd = property(lambda self: -self.S["plate_thickness"])

    # ---- bookkeeping
    def add(self, id, solid, name, material, group="fixed", axis=None, at=None, z=None, finish="", process="", holds="", locates="", axis_dir=(0, 0, 1), **kw):
        s = one(solid)
        if s is None or s.volume <= 0: raise RuntimeError(f"{id}: empty solid")
        a = at if at is not None else (self.at[axis] if axis else s.center()[:2] if hasattr(s.center(), "__getitem__") else (s.center().X, s.center().Y))
        zz = z if z is not None else round((s.bounding_box().min.Z + s.bounding_box().max.Z) / 2, 4)
        self.parts[id] = dict(id=id, solid=s, name=name, material=material, group=group, origin=(a[0], a[1], zz), axis_dir=axis_dir, finish=finish, process=process, holds=holds, locates=locates, **kw)
        return s

    def L(self, part, i=0, about=None, to=None):
        """Measured loop i, scaled with the case; about/to moves it from a drawn arbor to the arbor of this watch. Small bores keep their size."""
        l = M[part]["loops"][i]; k = self.k; dx = dy = 0.0
        if about:
            a = MEASURED["arbors"][about]; b_ = self.at[to or about]; dx, dy = b_[0] - k * a[0], b_[1] - k * a[1]
        if "circle" in l:
            x, y, r = l["circle"]; return {"circle": [x * k + dx, y * k + dy, r if r < 1.35 else r * k]}
        return [[q[j] * k + (dx if j % 2 == 0 else dy) for j in range(len(q))] for q in l["pts"]]

    def esc(self, pts, fit=True):
        """Escapement frame to movement frame."""
        f = self.lay["escapement_frame"]; a = f["angle_rad"]; l = fit_arcs(pts) if fit else [list(p) for p in pts]
        return G.turn(l, a, f["origin"])

    def gear(self, n, at, extra=0.0):
        g = self.gears[n]; return G.turn(g["loop"], self.lay["gears"][n]["phase"] + extra, at)

    # Groups, and the units they are made of. A unit is built again only when its own code or a number it read has moved (cad/cache.py).
    GROUPS = (("escapement", ("escape_wheel", "lever")), ("train", tuple("arbor_and_wheel:" + n for n in ("centre_wheel", "third_wheel", "fourth_wheel", "centre_pinion", "third_pinion", "fourth_pinion", "escape_pinion"))),
              ("barrel", ("drum", "mainspring")), ("plate_and_bridges", ("main_plate", "barrel_bridge", "train_bridge", "pallet_bridge", "balance_cock")), ("jewels", ("jewels_",)), ("shocks", ("shocks_",)), ("balance", ("staff_and_wheel", "hairspring")),
              ("regulator", ("regulator_",)), ("motion", ("cannon_pinion", "minute_work", "hour_wheel")), ("keyless", ("stem", "crown", "clutch", "levers", "setting_wheel:1", "setting_wheel:2")), ("winding", ("crown_wheel", "ratchet_wheel", "click")), ("fasteners", ("screws", "pins")))

    def unit(self, u):
        """Build one unit here and now, and return what it read and what it made."""
        m, _, arg = u.partition(":"); self.memo.clear(); self.log.clear(); self.made = {}; had = set(self.parts); self.log.on = True
        try: getattr(self, "u_" + m)(*([arg] if arg else []))
        except (LY.CannotBeMade, G.CannotMesh): raise
        except Exception as e:
            if os.environ.get("CAD_TRACE"): raise
            raise LY.CannotBeMade(f"{u.replace('_', ' ').replace(':', ', ').strip()}: the CAD kernel cannot build it with these numbers ({type(e).__name__}: {e})")
        finally: self.log.on = False
        return dict(self.log), {k: v for k, v in self.parts.items() if k not in had}, self.made

    def group(self, g):
        for u in dict(self.GROUPS)[g]: self.unit(u)
    escapement, train, barrel, plate_and_bridges, jewels, shocks, balance, regulator, motion, keyless, winding, fasteners = (lambda self, g=g: self.group(g) for g, _ in GROUPS)

    def all(self, cache=True, quiet=False):
        """Every unit of GROUPS: from the cache when nothing it reads has moved, the others side by side on the cores there are."""
        src = inspect.getsource(sys.modules[__name__]); own = {m: inspect.getsource(f) for m, f in vars(Watch).items() if m.startswith("u_")}
        for t in own.values(): src = src.replace(t, "")
        common = C.digest([src, Path(kit.__file__).read_text().split("# ------------------------------------------------------------------ mesh and GLB")[0], G.__file__ and Path(G.__file__).read_text(), MEASURED])
        units = [u for _, us in self.GROUPS for u in us]; code = {u: C.digest([common, own["u_" + u.partition(":")[0]]]) for u in units}; C.fresh()
        got = {u: C.find(u, code[u], self.roots) for u in units} if cache else dict.fromkeys(units); todo = [u for u in units if not got[u]]; names = lambda us: ", ".join(u.partition(":")[2] or u.strip("_") for u in us).replace("_", " ")
        if todo and not quiet: print(f"  {len(units) - len(todo)} of {len(units)} units from the cache. To build: {names(todo) if len(todo) < len(units) else 'all'}", flush=True)
        for u, (meta, solids) in C.side_by_side(make, todo, self): got[u] = (C.keep(u, code[u], meta, solids), solids)
        for u in units:
            meta, solids = got[u]
            for i, p in meta["parts"].items(): self.parts[i] = dict(p, solid=brep_load(solids[i]))
            self.made.update(meta["made"])
            for x in meta["warn"]: warn(x)
        self.units = got; return self.parts

    def __getattr__(self, n):
        """Sizes a unit found out on the way (rim_width, jumper_bend) are kept with its solids and read as attributes."""
        if n != "made" and n in self.__dict__.get("made", {}): return self.made[n]
        raise AttributeError(n)

    # ---- going train
    def wheel(self, id, name, gear, on, z0, z1, arms, r_rim, r_hub, w_arm, bore, material="brass", w_tip=None, **kw):
        at = self.at[on]; k = 1.0; g = self.gears[gear]; inner = []
        r_rim = min(r_rim, g["root_r"] - 0.25)
        for i in range(arms):
            inner.append(arm_window(r_hub, r_rim, w_arm, 2 * math.pi * i / arms, 2 * math.pi * (i + 1) / arms, 0.12))
        # bevel the arms on a plain disc first, then let the cutter make the teeth: the kernel bevels 90 edges and not 900
        c = min(0.045, (z1 - z0) / 4); rr = g["root_r"] - 0.05
        s = plate({"circle": [*at, g["tip_r"] + 0.5]}, z0, z1, [G.turn(l, 0, at) for l in inner])
        s = bevel(s, c, lambda q: [e for e in rim_edges(z0)(q) + rim_edges(z1)(q) if e.bounding_box().size.X < 2 * rr], id)
        s = one(cut(s & plate(self.gear(gear, at), z0 - 1, z1 + 1), disc(bore, z0 - 1, z1 + 1, at)))
        return self.add(id, s, name, material, on if on != "centre" else "centre", axis=on, **kw)

    def u_arbor_and_wheel(self, which):
        T = TURNED; Z = self.z; brass = dict(finish="gilt, circular grained, bevelled arms", process="stamped, teeth hobbed, arms broached, gilded")
        steel = dict(finish="hardened, leaves and pivots burnished", process="turned and hobbed from 20AP steel bar, hardened, pivots rolled")
        if which == "centre_wheel": self.wheel("centre_wheel", "Centre wheel", "centre_wheel", "centre", Z["centre"] + 4.406, Z["centre"] + 4.636, 5, 5.05, 2.25, 0.62, 1.04 - self.F["rivet_press"] / 2, holds="riveted on the centre pinion", **brass)
        if which == "third_wheel": self.wheel("third_wheel", "Third wheel", "third_wheel", "third", Z["third"] + 0.853, Z["third"] + 1.148, 5, 3.25, 1.51, 0.52, 0.295 - self.F["rivet_press"] / 2, holds="riveted on the third pinion", **brass)
        if which == "fourth_wheel": self.wheel("fourth_wheel", "Fourth wheel, carries the seconds hand", "fourth_wheel", "fourth", Z["fourth"] + 2.852, Z["fourth"] + 3.148, 5, 3.18, 1.47, 0.50, 0.28 - self.F["rivet_press"] / 2, holds="riveted on the fourth pinion", **brass)
        def arbor(id, name, n, gear, leaves, group, seat, bev=0.02):
            """leaves: [(za, zb)] of the drawn side view that are pinion, seat: what the wheel rides on."""
            at = self.at[n]; z0 = Z[n]; g = self.gears[gear]; rr = g["root_r"] * 0.98; st = T[n]
            most = [self.P["jewels"][f"{n}_{e}"][1] - .01 for e in ("lower", "upper")]; mid_ = (st[0][0] + st[-1][1]) / 2      # drawn as thick as the hole in places: 0.01 of play at least, as printed for pallets and balance
            st = [[a, c, *(min(d, m) if d < m + .03 else d for d in (da, db))] for a, c, da, db in st for m in [most[a > mid_]]]
            core = [s for s in st if not (abs(s[2] - 2 * g["tip_r"]) < 0.12 or s[2] > 5)]; wheels = [s for s in st if s[2] > 5]; fill = [core[0]]
            for s in core[1:]:                                    # what the side view hides: the pinion's core, and the seat its wheel is riveted on
                zz, a = fill[-1][1], s[0]
                if a - zz < .06: fill[-1] = [*fill[-1][:1], a, *fill[-1][2:]]
                else:
                    cuts = sorted({zz, a, *(v for l in leaves for v in l if zz < v < a)})
                    for u, v in zip(cuts, cuts[1:]):
                        on = not any(l[0] <= (u + v) / 2 <= l[1] for l in leaves) and any(u < w[1] and v > w[0] for w in wheels); fill.append([u, v, *([2 * seat] * 2 if on else [2 * rr] * 2)])
                fill.append(list(s))
            s = revolve(turned(fill, z0, bev), at)
            for a, c in leaves:
                l = plate(self.gear(gear, at), z0 + a, z0 + c) & revolve([(0, z0 + a), (g["tip_r"] - .10, z0 + a), (g["tip_r"] + .02, z0 + a + .06), (g["tip_r"] + .02, z0 + c - .06), (g["tip_r"] - .10, z0 + c), (0, z0 + c)], at)
                s = s + one(l)
            return self.add(id, s, name, "steel", group, axis=n, holds="runs between two jewels", locates="pivots in jewels", **steel)
        if which == "centre_pinion": arbor("centre_pinion", "Centre pinion and arbor", "centre", "centre_pinion", [(3.010, 4.400)], "centre", 1.04, 0.03)
        if which == "third_pinion": arbor("third_pinion", "Third pinion and arbor", "third", "third_pinion", [(1.150, 1.556), (2.642, 3.348)], "third", 0.295)
        if which == "fourth_pinion": arbor("fourth_pinion", "Fourth pinion and arbor, long pivot for the seconds hand", "fourth", "fourth_pinion", [(1.553, 2.850)], "fourth", 0.28)
        if which == "escape_pinion": arbor("escape_pinion", "Escape pinion and arbor", "escape", "escape_pinion", [(1.012, 2.605)], "escape", self.P["escapement_shape"]["wheel_bore"] / 2)

    # ---- escapement, all outlines from the physicist
    def u_escape_wheel(self):
        g = self.geom["escapement"]; zm = self.lay["escape_plane_z"]; a = self.lay["escapement_frame"]["angle_rad"]; at = self.at["escape"]
        E = g["escape_wheel"]; t = E["thickness"]; o = G.turn(fit_arcs(E["outline"]), a, at); win = [G.turn(fit_arcs(w), a, at) for w in E["windows"]]
        s = plate(o, zm - t / 2, zm + t / 2, win) - disc(E["bore"] / 2 - self.F["rivet_press"] / 2, zm - 1, zm + 1, at)
        # one bevel, as ETA orders it: the back of the teeth is thinned from below so the oil stays on the impulse face
        s = bevel(one(s), 0.02, lambda q: [e for e in rim_edges(zm + t / 2)(q) if math.dist((e.center().X, e.center().Y), at) < E["rim_outer"] * 0.99], "escape_wheel")
        self.add("escape_wheel", s, "Escape wheel, 15 club teeth", "steel", "escape", axis="escape", finish="polished faces, one bevel, epilame", process="fine blanked and ground, hardened, lapped", holds="riveted on the escape pinion", locates="seat on the pinion")

    def u_lever(self):
        g = self.geom["escapement"]; zm = self.lay["escape_plane_z"]; O = self.lay["escapement_frame"]["origin"]
        F = g["fork"]; tf = F["thickness"]; zf = zm
        fk = plate(self.esc(F["outline"]), zf - tf / 2, zf + tf / 2)
        for n in ("entry", "exit"):
            fk = fk - plate(self.esc(grow(g["stones"][n]["outline"], 0.004), False), zf - 1, zf + 1)
        gp_at = tuple(self.esc([[0, 3.40]], False)[0]); fk = one(fk) - disc(0.19 - self.F["rivet_press"] / 2, zf - 1, zf + 1, O) - disc(0.10 - self.F["rivet_press"] / 2, zf - 1, zf + 1, gp_at)
        fk = bevel(one(fk), 0.03, lambda q: [e for e in rim_edges(zf + tf / 2)(q) if e.length > 0.12], "pallet_fork")
        self.add("pallet_fork", fk, "Pallet fork", "nickel_brass", "lever", axis="pallet", finish="nickel plated, bevelled", process="stamped brass, milled slots, 1.5 um chemical nickel (IH 6497-1 sec. 8)", holds="pressed on the pallet arbor", locates="arbor seat", axis_at=O)
        for n, nm in (("entry", "Entry stone"), ("exit", "Exit stone")):
            S = g["stones"][n]; h = S["thickness"]; st = plate(self.esc(S["outline"], False), zm - h / 2, zm + h / 2)
            st = bevel(one(st), 0.012, None, f"pallet_stone_{n}")
            self.add(f"pallet_stone_{n}", st, nm + ", ruby", "ruby", "lever", axis="pallet", finish="polished to a mirror, corners broken", process="sawn from grown corundum, lapped, polished", holds="shellac in its slot", locates="slot of the fork")
        gp = F["guard_pin"]; zg = zf - tf / 2 - 0.10
        self.add("guard_pin", bevel(one(plate(self.esc(gp["outline"]), zg - 0.05, zg + 0.05) + disc(0.10, zg, zf + tf / 2, gp_at)), 0.012, lambda q: rim_edges(zg - .05)(q), "guard_pin"), "Guard pin (dart)", "brass", "lever", axis="pallet", process="turned and flattened brass", holds="pressed in the fork", locates="hole behind the notch")
        jl, jh = self.S["pallet_low"], self.S["pallet_high"]; e = self.F["endshake_pallet"] / 2; r = self.P["escapement"]["pallet_pivot_diameter"] / 2
        self.add("pallet_arbor", revolve([(0, jl - .26), (r - .01, jl - .26), (r, jl - .24), (r, jl + e), (.16, jl + e), (.18, jl + e + .02), (.18, zf - tf / 2 - .05), (.30, zf - tf / 2 - .05), (.30, zf - tf / 2), (.19, zf - tf / 2), (.19, zf + tf / 2 + .03), (.16, jh - e - .02), (.14, jh - e), (r, jh - e), (r, jh + .24), (r - .01, jh + .26), (0, jh + .26)], O),
                 "Pallet arbor", "steel", "lever", axis="pallet", finish="burnished pivots", process="turned and hardened steel", holds="between two jewels", locates="pivots")

    @property
    def z_table(self):
        """Heights of the roller table, under the arms of the balance."""
        za = self.S["balance_rim_bottom"]; return (za - 0.25, za - 0.05)

    @property
    def z_spring(self):
        """Heights of the hairspring: arms, then the collet, then the step of the collet under the spring."""
        z = self.S["balance_rim_bottom"] + self.S["balance_arm_thickness"] + 0.02 + self.S["collet_under_spring"]; return (z, z + self.P["hairspring"]["height"])

    def u_staff_and_wheel(self):
        B = self.P["balance"]; at = self.at["balance"]; zb = self.S["balance_rim_bottom"]; h = self.S["balance_rim_height"]; R = B["outer_diameter"] / 2; f = self.lay["escapement_frame"]; a = f["angle_rad"]
        za, zc = zb, zb + self.S["balance_arm_thickness"]         # arms flush with the foot of the rim, so the spring lies half inside it
        lo, hi = self.S["balance_cap_low"] + self.F["endshake_balance"] / 2, self.S["balance_cap_high"] - self.F["endshake_balance"] / 2; r = B["pivot_diameter"] / 2; cb = self.S["collet_bore"] / 2; ch = self.S["collet_height"]
        g = self.geom["escapement"]; J = g["impulse_jewel"]; Ro = g["roller"]; zm = self.lay["escape_plane_z"]; zs = (za - 0.05 - 1.00, zm - 0.11 - 0.05 + .03)
        P = [(0, lo), (r * .5, lo), (r, lo + .04), (r, lo + .16), (r + .05, lo + .21), (.17, lo + .27), (.17, zs[0] - .06), (.24, zs[0] - .02), (.24, za - .05), (.70, za - .05), (.72, za - .03), (.72, za), (.55, za), (.55, zc), (.57, zc + .01), (.56, zc + .02), (cb, zc + .02), (cb, zc + ch), (cb - .04, zc + ch + .03), (.17, zc + ch + .06), (.17, hi - .32), (r + .05, hi - .26), (r, hi - .20), (r, hi - .04), (r * .5, hi), (0, hi)]
        self.add("balance_staff", revolve(P, at), "Balance staff", "steel", "balance", axis="balance", finish="burnished, conical pivots, epilame", process="turned from 20AP bar, hardened to 700 HV, pivots rolled", holds="between two sprung jewel sets", locates="pivots in hole jewels")
        t0, t1 = self.z_table
        tab = plate(self.fr(fit_arcs(Ro["table_outline"]), at, a), t0, t1) if Ro.get("table_outline") else disc(Ro["table_radius"], t0, t1, at)
        hub = disc(0.46, zs[0], t1, at); saf = plate(self.fr(fit_arcs(Ro["safety_outline"]), at, a), zs[0], zs[1])
        hole = plate(self.fr(grow(J["outline"], 0.004), at, a), t0 - 1, t1 + 1)
        s = one(tab + hub + saf) - disc(0.24 - self.F["rivet_press"] / 2, zs[0] - 1, t1 + 1, at)
        s = one(s - hole); s = bevel(s, 0.025, lambda q: [e for e in rim_edges(t0)(q) + rim_edges(t1)(q) if math.dist((e.center().X, e.center().Y), at) > 1.2 or e.length > 6], "roller_table")
        self.add("roller_table", s, "Double roller", "steel", "balance", axis="balance", finish="black polished edge", process="turned, hardened, crescent milled", holds="pressed on the staff", locates="staff seat")
        jt = J["thickness"]; zj0 = zm - 0.11 - 0.02
        self.add("impulse_jewel", bevel(one(plate(self.fr(J["outline"], at, a), zj0, t1 - 0.01)), 0.012, lambda q: rim_edges(zj0)(q), "impulse_jewel"), "Impulse jewel, D shaped ruby", "ruby", "balance", axis="balance", finish="polished", process="drawn ruby rod, flat lapped", holds="shellac in the roller table", locates="D hole in the table")
        # collet and hairspring stand on the staff above the arms
        c0, c1 = zc + 0.02, zc + 0.02 + ch; rc = self.P["hairspring"]["collet_radius"]
        co = one(ring(cb - .002, rc, c0, c1, at)) - slab(at[0], at[0] + rc + 1, at[1] - .03, at[1] + .03, c0 - 1, c1 + 1)
        self.add("collet", bevel(one(co), 0.02, lambda q: [e for e in rim_edges(c0)(q) + rim_edges(c1)(q) if e.length > 1], "collet"), "Collet", "nivarox", "balance", axis="balance", process="turned Nivatronic, spring laser welded", holds="friction on the staff", locates="staff")
        # the wheel last: its rim is as wide as it must be for the whole balance to have the published inertia
        def wheel(w):
            Ri = R - w; rim = one(turn_ring(Ri, R, zb, zb + h, 0.05, at))
            arms = one(plate([[Ri + .1, 0], [0, Ri + .1, -Ri - .1, 0], [0, -Ri - .1, Ri + .1, 0]], za, zc, [arm_window(1.35, Ri - .01, 0.80, 2 * math.pi * i / 3, 2 * math.pi * (i + 1) / 3, 0.25, taper=0.62) for i in range(3)]).moved(Location((at[0], at[1], 0), (0, 0, math.degrees(a) + 90))))
            arms = bevel(arms, 0.03, lambda q: [e for e in rim_edges(zc)(q) if math.dist((e.center().X, e.center().Y), at) < Ri - .06 and max(math.dist((v.X, v.Y), at) for v in e.vertices()) < Ri], "balance_wheel")
            return one(one(rim + arms) - disc(0.55 - self.F["rivet_press"] / 2, zb - 1, zc + 1, at))
        I = lambda s, m: weigh(s, self.rho[m], at)[1]; rest = sum(I(self.parts[i]["solid"], self.parts[i]["material"]) for i in ("balance_staff", "roller_table", "impulse_jewel", "collet")); want = B["inertia"]
        w0, w1 = .50, .54; y0, y1 = (I(wheel(w), "gilt_brass") + rest - want for w in (w0, w1))
        for _ in range(3):
            w0, w1, y0 = w1, w1 - y1 * (w1 - w0) / (y1 - y0), y1; s = wheel(w1); y1 = I(s, "gilt_brass") + rest - want
            if abs(y1) < 1e-3: break
        if not .15 < w1 < R - 2 or abs(y1) > .05: raise LY.CannotBeMade(f"no rim width gives a balance {2*R} mm across an inertia of {want} mg cm2 (tried {w1:.3f} mm)")
        self.made["rim_width"] = float(w1)
        self.add("balance_wheel", s, "Balance wheel, three arms, smooth rim", "gilt_brass", "balance", axis="balance", finish="gilt, turned rim, bevelled arms", process="stamped, turned, poised by drilling under the rim, gilded", holds="riveted on the staff", locates="staff seat")

    def u_hairspring(self):
        hs = self.hairspring_outline(self.at["balance"])
        self.add("hairspring", plate(hs, *self.z_spring), "Hairspring", "nivarox", "hairspring", axis="balance", finish="blued tone of heat treated Nivarox", process="drawn, rolled, coiled in fours, heat set", holds="collet inside, stud outside", locates="between the regulator pins")

    def fr(self, loop, at, a):
        return G.turn([list(p) for p in loop], a, at)

    def hairspring_outline(self, at):
        """The wire at rest as watch/hairspring_geometry.py solved it, already in movement axes: every triple of points is one arc."""
        g = self.geom.get("hairspring")
        if not g: raise RuntimeError("build/geometry.json has no hairspring. Run python -m watch.hairspring_geometry first")
        C = np.array(g["centreline"], float); th = g["thickness"]; n = []
        for i in range(len(C)):                                  # normal of the arc each point lies on
            j = min(max(1, i | 1), len(C) - 2); A, M_, B_ = C[j - 1], C[j], C[j + 1]
            f = lambda q: q / (q @ q); u, v, w = f(M_ - A), f(B_ - M_), f(B_ - A)      # inversion about a point turns its circle into a line along the tangent
            t_ = (u - w, u + v, v - w)[i - j + 1]
            t_ = t_ / np.hypot(*t_); n.append((-t_[1], t_[0]))
        n = np.array(n); k = slice(2, len(C) - 2, 2)
        o, i_ = C + n * th / 2, (C - n * th / 2)[::-1]
        arcs = lambda Q: [list(Q[0])] + [list(Q[j + 1]) + list(Q[j + 2]) for j in range(0, len(Q) - 2, 2)]
        return G.turn(arcs(o) + arcs(i_), 0.0, at)

    # ---- barrel
    def u_drum(self):
        at = self.at["barrel"]; z0 = self.z["barrel"]; k = self.k; r = 7.849 * k; g = self.gears["barrel_teeth"]; bore = self.P["mainspring"]["barrel_bore"] / 2 * k
        zt0, zt1 = z0 + 1.940, z0 + 2.707; zb = z0 + 0.493; zf = zt1 - 0.215 - 1.65      # 1.65 high inside, 1981 sheet
        if bore > r - 0.2: raise LY.CannotBeMade("barrel wall under 0.2 mm")
        s = one(disc(r, zb, zt1, at) + plate(self.gear("barrel_teeth", at), zt0, zt1)) - disc(bore, zf, zt1 + 1, at) - disc(1.02, z0, zt1, at) - disc(bore + 0.18, zt1 - 0.22, zt1 + 1, at)
        s = one(s + disc(1.18, z0 + .43, zf, at) - disc(0.505, z0, zt1, at))
        s = bevel(s, 0.05, lambda q: [e for e in rim_edges(zb)(q) if e.length > 20], "barrel")
        self.add("barrel", s, "Barrel drum, 88 teeth", "brass", "barrel", axis="barrel", finish="gilt, turned", process="turned brass, teeth hobbed", holds="on the barrel arbor, between plate and barrel bridge", locates="arbor")
        zc0 = zt1 - 0.215; c = one(ring(1.11, bore + 0.175, zc0, zt1 + 0.0, at) + ring(1.11, 1.40, zc0, z0 + 2.80, at)); c = c - slab(at[0] + bore - .25, at[0] + bore + 1, at[1] - .5, at[1] + .5, zc0 - 1, zt1 + 1)
        self.add("barrel_cover", one(c), "Barrel cover", "brass", "barrel", axis="barrel", finish="circular grained", process="turned, snapped in", holds="snap in the undercut of the drum", locates="recess in the drum")
        rc = self.P["mainspring"]["arbor_core_diameter"] / 2
        prof = [(0, z0), (.44, z0), (.485, z0 + .05), (.485, zf - .0 + .02), (1.0, zf + .02), (rc - .05, zf + .03), (rc, zf + .08), (rc, zc0 - .08), (rc - .05, zc0 - .03), (1.09, zc0 - .02), (1.09, z0 + 3.56), (1.05, z0 + 3.598), (.90, z0 + 3.598), (.90, z0 + 3.90), (.86, z0 + 3.918), (0, z0 + 3.918)]
        s = revolve(prof, at); q = .74; box = slab(at[0] - q, at[0] + q, at[1] - q, at[1] + q, z0 + 3.599, z0 + 5); s = one(s & (box + disc(9, z0 - 1, z0 + 3.599, at)))
        s = one(s - disc(0.374, z0 + 2.5, z0 + 5, at) - slab(at[0] + rc - .28, at[0] + rc + .4, at[1] - .35, at[1] + .02, zf + .35, zc0 - .35))
        self.add("barrel_arbor", s, "Barrel arbor with hook", "steel", "winding", axis="barrel", finish="hardened, bearings polished", process="turned, square milled", holds="between plate and barrel bridge", locates="bearings")

    def u_mainspring(self):
        at = self.at["barrel"]; z0 = self.z["barrel"]; bore = self.P["mainspring"]["barrel_bore"] / 2 * self.k; rc = self.P["mainspring"]["arbor_core_diameter"] / 2; zc0 = z0 + 2.707 - .215; zf = zc0 - 1.65
        ms = self.P["mainspring"]; w, t, Ln = ms["width"], ms["thickness"], ms["length"]
        pts = wound(rc, bore, t, Ln, 0.55); zs = zf + (zc0 - zf - w) / 2
        if zc0 - zf < w + 0.03: raise LY.CannotBeMade(f"mainspring {w} mm wide does not fit the barrel's {zc0-zf:.3f} mm")
        self.add("mainspring", plate(G.turn(pts, 0, at), zs, zs + w), "Mainspring", "spring_steel", "mainspring", axis="barrel", finish="bright rolled alloy", process="rolled strip, S set, bridle welded", holds="hooked on the arbor, slipping no: hooked in the drum", locates="barrel bore")

    # ---- plate and bridges
    # where the drawn holes of the bridges are, in this watch; screws and pins ask for the same places
    def drawn(self, part, about=None):
        """Circles of a part as (x, y, drawn radius), moved with the arbor they were drawn beside."""
        k = self.k; a, b_ = (MEASURED["arbors"][about], self.at[about]) if about else ((0, 0), (0, 0)); return [(l["circle"][0] * k + b_[0] - k * a[0], l["circle"][1] * k + b_[1] - k * a[1], l["circle"][2]) for l in M[part]["loops"] if "circle" in l]
    bridge_screws = property(lambda self: {n: [(x, y) for x, y, r in self.drawn(n) if .64 < r < .68] for n in ("barrel_bridge", "train_bridge")})
    lever_screw_at = property(lambda self: next((x, y) for x, y, r in self.drawn("barrel_bridge") if .60 < r < .64))
    pb_screws = property(lambda self: [(x, y) for x, y, r in self.drawn("pallet_bridge", "pallet") if .62 < r < .68])
    pb_pins = property(lambda self: [self.near_pallet(p) for p in PB_PINS])
    cock_screw = property(lambda self: min(self.drawn("balance_cock", "balance"), key=lambda c: c[2])[:2])
    sink_r = property(lambda self: max(7.48 * self.k, self.P["balance"]["outer_diameter"] / 2 + 0.2))      # the sink of the balance

    def mid(self):
        """Names the plate and the bridges share: arbors, scale, heights, press fit of the jewels, and the direction from pallets to balance turned square."""
        A = self.at; k = self.k; return A, k, self.S, (lambda r: r * k), self.P["jewels"], self.F["jewel_press"] / 2, LY.unit(self.lay["escapement_frame"]["angle_rad"] + math.pi / 2)

    def u_main_plate(self):
        A, k, S, rk, JW, jw, u = self.mid(); zd = self.zd; f, b_ = S["flange_height"], S["band_height"]; case = self.P["size"]["casing_diameter"] / 2
        s = one(plate(self.L("main_plate", 0), zd, zd + f) + one(revolve([(0, zd + .1), (case, zd + .1), (case, zd + f + b_ - .13), (case - .13, zd + f + b_), (case - .30, zd + f + b_), (case - .30, -.12), (case - .42, 0), (0, 0)])))
        # bridge side, milled from above
        c_, t_, q_, e_, p_, bal, bar = (A[n] for n in ("centre", "third", "fourth", "escape", "pallet", "balance", "barrel"))
        T = [disc(rk(8.95), -.55, 1, bar), disc(rk(8.10), S["barrel_floor"], 1, bar), disc(rk(2.45), -.67, 1, c_),
             plate(hull(t_, q_, rk(4.57)), -1.32, 1), plate(hull(q_, e_, rk(3.50)), S["train_jewel_low"] + .01, 1), disc(1.87, S["train_jewel_low"] + .01, 1, t_),
             disc(self.sink_r, S["balance_seat"], 1, bal), disc(rk(5.99), S["pallet_bridge_seat"], 1, bal)]
        zpal = self.lay["escape_plane_z"] - .42
        T += [plate(hull((p_[0] - u[0] * 1.2, p_[1] - u[1] * 1.2), (p_[0] + u[0] * 1.6, p_[1] + u[1] * 1.6), 2.9), zpal, 1), plate(hull((p_[0] + u[0] * 2.5, p_[1] + u[1] * 2.5), bal, 1.95), self.S["roller_floor"], 1)]
        # dial side, milled from below
        mw, s1, s2 = A["minute_wheel"], A["setting_wheel_1"], A["setting_wheel_2"]
        T += [disc(rk(4.60), zd - 1, -1.70, c_), disc(1.81, zd - 1, S["centre_jewel_low"] - .45, c_), disc(rk(4.30), zd - 1, S["minute_wheel_ring"] + .05, mw), disc(2.18, zd - 1, S["setting_wheel_ring"] + .04, s1), disc(2.18, zd - 1, S["setting_wheel_ring"] + .04, s2), plate(self.keyless_pocket(), zd - 1, S["jumper_seat"]), plate(self.lever_pocket(), zd - 1, S["lever_floor"])]
        s = one(cut(s, *T)); T = []
        for c, zr, a, b, h in ((s1, S["setting_wheel_ring"], 1.09, 1.31, .04), (s2, S["setting_wheel_ring"], 1.09, 1.31, .04), (mw, S["minute_wheel_ring"], 2.80, 3.20, .05)):      # the rings the wheels run on
            s = one(s + (cone(b, b + h, zr, zr + h, c) + disc(b + h, zr + h, zr + h + .02, c) - cone(a, a - h, zr, zr + h, c) - disc(a - h, zr - 1, zr + 1, c)))
        T += [plate(hull(self.nose(), (self.nose()[0] + .95, self.nose()[1]), .47), zd - 1, -.80)]
        T += [plate(self.L("main_plate", self.slot_loop()), -9, 9), Solid.make_cylinder(0.71, 6, Plane((13.0 * k, 0, S["stem_axis"]), z_dir=(1, 0, 0))), Solid.make_cylinder(0.265, 5, Plane((8.55 * k, 0, S["stem_axis"]), z_dir=(1, 0, 0))),
              Solid.make_cone(.265, .665, .45, Plane((self.nose()[0] - 7.944 + 2.327, 0, S["stem_axis"]), z_dir=(1, 0, 0)))]      # the mouth of the pilot bore opens as the shoulder of the stem does: assumed
        # bores
        for n in ("centre", "third", "fourth", "escape", "pallet"): T.append(disc(JW[n + "_lower"][0] / 2 - jw, -9, 9, A[n]))
        for n in ("third", "fourth", "escape", "pallet"): T.append(cone(1.0, .60, zd - .01, zd + .22, A[n]))
        T += [disc(self.S["shock_lower_r"] - jw, -9, 9, bal), disc(.505, -9, 9, bar)]
        # posts and pins pressed into the plate, screws of the dial feet with the sinks their heads turn in
        rp = self.F["rivet_press"] / 2
        T += [disc(.702 - rp, -2, -.94, A[n]) for n in ("setting_wheel_1", "setting_wheel_2")] + [disc(.3946 - rp, -2, -.68, mw), disc(self.yoke_r() - rp, -2, -.54, self.L("yoke", 1)["circle"][:2])]
        T += [disc(.50 - rp, -1.76, 1, self.near_pallet(p)) for p in PB_PINS]
        for p, c in zip(self.dial_screw_holes(), DIAL_SINKS): T += [disc(1.8538, -.70, 1, (c[0] * k, c[1] * k)), disc(.2118, -1.52, 1, p)]
        for l in M["main_plate"]["loops"][1:]:
            if "circle" in l:
                x, y, r = l["circle"]; x, y = x * k, y * k
                if min(math.dist((x, y), A[n]) for n in A) < 0.25: continue
                T.append(disc(r, -9, 9, (x, y)))
                if r > .84: T += [cone(r + .20, r, zd - .001, zd + .2, (x, y)), cone(r, r + .1, -.1, .001, (x, y))]
                else: T += [cone(r + .15, r, zd - .001, zd + .15, (x, y)), cone(r, r + .12, -.12, .001, (x, y))]
        s = one(cut(s, *T))
        self.add("main_plate", s, "Main plate", "nickel_brass", finish="nickel plated, fine circular graining in the sinks, bevelled edges", process="stamped brass blank, milled, jig bored, plated", holds="two casing screws hold it in the case", locates="the datum of the movement", at=(0, 0), z=0.0)

    def u_barrel_bridge(self):
        A, k, S, rk, JW, jw, u = self.mid(); c_, bar = A["centre"], A["barrel"]
        h = S["bridge_thickness"]; rf = S["ratchet_floor"]; cw = A["crown_wheel"]
        s = plate(self.L("barrel_bridge", 0), 0, h)
        s = bevel(one(s), 0.12, rim_edges(h), "barrel_bridge")
        T = [disc(rk(8.95), -1, self.z["barrel"] + 2.707 + .13, bar), ring(1.75, rk(6.45), -1, S["centre_jewel_high"] + .03, c_), disc(1.8, -1, S["centre_jewel_high"] - .02, c_),
             disc(self.gears["ratchet_wheel"]["tip_r"] + .20, rf, 9, bar), disc(rk(5.96), rf - .10, 9, bar) & disc(rk(5.96), rf - .10, 9, bar), disc(self.gears["crown_wheel"]["tip_r"] + .20, S["crown_wheel_floor"], 9, cw),
             disc(2.60, .95, 9, A["click"]), disc(1.10, -9, 9, bar), Solid.make_cylinder(1.95, 1.45, Plane((14.70 * k, 0, S["stem_axis"]), z_dir=(1, 0, 0))), Solid.make_cylinder(1.35, 4.4, Plane((11.0 * k, 0, S["stem_axis"]), z_dir=(1, 0, 0))), Solid.make_cylinder(0.71, 6, Plane((13 * k, 0, S["stem_axis"]), z_dir=(1, 0, 0)))]
        s = cut(s, *T); s = one(s) + disc(.94, S["crown_wheel_floor"] - .05, S["crown_wheel_floor"] + .79, cw) + disc(.95, .9, rf + .01, A["click"]) + disc(.695, .9, rf + .47, A["click"])
        for x, y, r in self.drawn("barrel_bridge"):
            if .64 < r < .68: s = cut(s, disc(.605, -9, 9, (x, y)), disc(1.0, h - 1.02, 9, (x, y)), cone(1.0, 1.28, h - .14, h + .001, (x, y)))
            elif .60 < r < .64: s = cut(s, disc(r, -9, 9, (x, y)), disc(.825, -9, .92, (x, y)), cone(r, .7747, h - .15, h + .001, (x, y)))
            elif r < .5: s = cut(s, disc(r, -9, 9, (x, y)))
        cs = plate(grow_loop(self.click_spring_outline(), .06), .96, 1.24); s = cut(s, cs)
        s = cut(s, disc(JW["centre_upper"][0] / 2 - jw, -9, 9, c_), cone(1.10, 1.55, h - .24, h + .001, c_), disc(1.12, S["centre_jewel_high"] + .45, 9, c_), *self.pin_holes("barrel_bridge"))
        self.add("barrel_bridge", one(s), "Barrel bridge", "nickel_brass", finish="nickel plated, striped top, polished anglage", process="stamped brass, milled, bored, plated", holds="three screws", locates="two steady pins", at=(0, 0), z=0.0, screws=3)

    def u_train_bridge(self):
        A, k, S, rk, JW, jw, u = self.mid(); c_, t_, q_, e_, bal = (A[n] for n in ("centre", "third", "fourth", "escape", "balance")); h = S["bridge_thickness"]
        s = bevel(one(plate(self.L("train_bridge", 0), 0, h)), 0.12, rim_edges(h), "train_bridge"); u_ = 1.30
        T = [plate(hull(t_, q_, rk(4.60)), -1, u_), plate(hull(q_, e_, rk(2.6), rk(2.6)), -1, u_), disc(rk(6.45), -1, u_, c_), disc(self.sink_r, -1, S["balance_rim_bottom"] + S["balance_rim_height"] + .11, bal)]
        s = cut(s, *T)
        for x, y in self.bridge_screws["train_bridge"]: s = cut(s, disc(.605, -9, 9, (x, y)), disc(1.0, h - 1.02, 9, (x, y)), cone(1.0, 1.28, h - .14, h + .001, (x, y)))
        for n in ("third", "fourth", "escape"): r = JW[n + "_upper"][0] / 2; s = cut(s, disc(r - jw, -9, 9, A[n]), cone(r, r + .36, h - .22, h + .001, A[n]))
        s = cut(s, *self.pin_holes("train_bridge")); self.add("train_bridge", one(s), "Train bridge", "nickel_brass", finish="nickel plated, striped top, polished anglage", process="stamped brass, milled, bored, plated", holds="two screws", locates="two steady pins", at=(0, 0), z=0.0, screws=2)

    def u_pallet_bridge(self):
        A, k, S, rk, JW, jw, u = self.mid(); p_ = A["pallet"]; z0 = S["pallet_bridge_seat"]; z1 = z0 + S["pallet_bridge_thickness"]; zr = z1 - S["pallet_bridge_relief"]
        pb = [i for i, l in enumerate(M["pallet_bridge"]["loops"]) if "circle" not in l]
        s = plate(self.L("pallet_bridge", pb[0], "pallet"), z0, z1, [self.L("pallet_bridge", pb[1], "pallet")])
        s = bevel(one(s), 0.06, rim_edges(z1), "pallet_bridge")
        s = cut(s, plate(hull((p_[0] - u[0] * 1.5, p_[1] - u[1] * 1.5), (p_[0] + u[0] * 2.6, p_[1] + u[1] * 2.6), 2.35), z0 - 1, zr), disc(JW["pallet_upper"][0] / 2 - jw, -9, 9, p_), cone(JW["pallet_upper"][0] / 2, .62, z1 - .1, z1 + .001, p_))
        for x, y in self.pb_screws: s = cut(s, disc(.605, -9, 9, (x, y)), disc(.84, z1 - .39, 9, (x, y)))
        for p in self.pb_pins: s = cut(s, disc(.5022, -9, 9, p))
        self.add("pallet_bridge", one(s), "Pallet bridge", "nickel_brass", finish="nickel plated, straight grained, bevelled", process="stamped brass, milled, plated", holds="two screws", locates="two steady pins", at=(0, 0), z=0.0, screws=2)

    def u_balance_cock(self):
        """Thick foot on the plate, thinner arm over the balance, a low ring where the shock setting and the regulator sit."""
        A, k, S, rk, JW, jw, u = self.mid(); bal = A["balance"]; h = S["bridge_thickness"]; zt = S["cock_ring_top"]; za = self.z_spring[1] + .17      # over the spring
        o = self.L("balance_cock", 0, "balance"); s = one(bevel(one(plate(o, 0, h)), 0.12, rim_edges(h), "balance_cock"))
        s = cut(s, disc(self.sink_r + .05, -1, za, bal), disc(3.10, zt, 9, bal), disc(1.245 - jw, -9, 9, bal))
        # a fan shaped sink climbs from the ring to the top of the arm, 7.1 out, so the pointer of the index can lie over it (cock drawn on page 7, 28-1)
        ip = self.index_angle(); fan = [[bal[0] + r * k * math.cos(ip + math.radians(d)), bal[1] + r * k * math.sin(ip + math.radians(d))] for r, d in ((2.2, -34), (2.79, -32.7), (7.6, -25), (7.6, 21), (2.72, 29), (2.2, 34))]
        s = one(cut(s, plate(fan, 0, 9) & cone(3.05, 7.10 * k, zt, h, bal)))
        x, y = self.cock_screw
        s = cut(s, disc(.605, -9, 9, (x, y)), disc(1.0, h - 1.02, 9, (x, y)), cone(1.0, 1.28, h - .14, h + .001, (x, y)))
        s = cut(s, *self.pin_holes("balance_cock")); self.add("balance_cock", one(s), "Balance cock", "nickel_brass", finish="nickel plated, striped, polished anglage", process="stamped brass, milled, bored, plated", holds="one screw", locates="two steady pins", at=(0, 0), z=0.0, screws=1)

    def index_angle(self):
        a = MEASURED["arbors"]["balance"]; q = max((q[-2:] for q in M["regulator_index"]["loops"][0]["pts"]), key=lambda q: math.dist(q, a)); return math.atan2(q[1] - a[1], q[0] - a[0])

    def near_pallet(self, p):
        """A point drawn near the pallet arbor, moved with it."""
        a, b_ = MEASURED["arbors"]["pallet"], self.at["pallet"]; return ((p[0] - a[0]) * self.k + b_[0], (p[1] - a[1]) * self.k + b_[1])

    def pin_holes(self, bridge):
        """Blind bores for the two steady pins, pressed in the bridge from below."""
        return [disc(.50 - self.F["rivet_press"] / 2, -1, .92, (x * self.k, y * self.k)) for x, y in STEADY[bridge]]

    def yoke_r(self): return self.L("yoke", 1)["circle"][2] - .013

    def nose(self):
        """Middle of the setting lever's round end, where its pin stands in the groove of the stem: 0.850 wide as drawn, the groove 0.846."""
        from shapely.geometry import Polygon, box
        b_ = Polygon(G.polyline(self.L("setting_lever", 0), 8)).intersection(box(0, -.02, 30, .02)).bounds; return ((b_[0] + b_[2]) / 2, 0.0)

    def click_spring_outline(self):
        cl = self.at["click"]; return G.turn([[v - cl[i % 2] for i, v in enumerate(q_)] for q_ in self.L("click_spring", 0)], math.radians(self.S["click_spring_turn"]), cl)

    def slot_loop(self):
        """Which loop of the plate is the stem slot: the longest one on the +x axis inside the rim."""
        best = None
        for i, l in enumerate(M["main_plate"]["loops"][1:], 1):
            if "pts" not in l: continue
            E = np.array([q[-2:] for q in l["pts"]])
            if E[:, 0].min() > 10 and abs(E[:, 1].mean()) < 1 and (best is None or np.ptp(E[:, 0]) > best[1]): best = (i, np.ptp(E[:, 0]))
        return best[0]

    def keyless_pocket(self):
        """Outline of the shallow sink the setting lever jumper lies in: its own shape grown by 0.12."""
        from shapely.geometry import Polygon
        q = Polygon(G.polyline(self.jumper_outline(self.lever_pin()), 6)).buffer(0.12).buffer(0.3).buffer(-0.3); return fit_arcs(np.array(q.exterior.coords)[:-1], 0.008, 25)

    def lever_pocket(self):
        """The deeper sink for setting lever, yoke and yoke spring, with room for them to swing."""
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        P = [Polygon(G.polyline(self.L(n, 0), 48)) for n in ("setting_lever", "yoke", "yoke_spring")]; h = P[2].convex_hull.buffer(.008)      # the spring leans on the wall: 0.017 apart on CT 2016 p10
        q = unary_union([p.buffer(0.35) for p in P[:2]] + [h]).buffer(.5).buffer(-.5)
        q = q if q.geom_type == "Polygon" else max(q.geoms, key=lambda g: g.area)
        return fit_arcs(np.array(q.exterior.coords)[:-1], 0.003, 25)

    # ---- jewels: ring, hole, oil sink, all friction set
    def jewel(self, id, name, at, z0, z1, r, hole, sink_up, sink_r, sink_d, group="fixed"):
        """sink_up: the oil sink faces +z. Bevelled rim, olive hole drawn as a short cylinder with rounded mouths."""
        a, b_ = (z0, z1) if sink_up else (z1, z0); q = 1 if sink_up else -1; m = .018
        P = [(hole + m, a), (r - .04, a), (r, a + q * .04), (r, b_ - q * .05), (r - .05, b_), (sink_r, b_), (sink_r * .72, b_ - q * sink_d * .62), (hole + .06, b_ - q * sink_d), (hole + m, b_ - q * (sink_d + .004)), (hole, b_ - q * (sink_d + .02)), (hole, a + q * m)]
        w = Wire([Edge.make_line((p[0], 0, p[1]), (s[0], 0, s[1])) for p, s in zip(P, P[1:] + P[:1])]); s = Solid.revolve(Face(w), 360, Axis.Z).moved(Location((at[0], at[1], 0)))
        return self.add(id, s, name, "ruby", group, at=at, finish="polished, bevelled", process="grown corundum, drilled, lapped", holds=f"friction, {self.F['jewel_press']*1000:.0f} um press", locates="reamed bore", jewel=True)

    def u_jewels_(self):
        S, A, Q = self.S, self.at, self.P["jewels"]; low = {"centre": S["centre_jewel_low"], "pallet": S["pallet_low"]}; high = {"centre": S["centre_jewel_high"], "pallet": S["pallet_high"]}
        hole = self.P["escapement"]["pallet_jewel_hole"]
        if abs(Q["pallet_lower"][1] - hole) > 1e-6 or abs(Q["pallet_upper"][1] - hole) > 1e-6: raise LY.CannotBeMade(f"escapement.pallet_jewel_hole is {hole}, jewels.pallet_* say {Q['pallet_lower'][1]} and {Q['pallet_upper'][1]}")
        for n in ("centre", "third", "fourth", "escape", "pallet"):
            for up in (False, True):
                o, h, th = Q[f"{n}_{'upper' if up else 'lower'}"]; z = high.get(n, S["train_jewel_high"]) if up else low.get(n, S["train_jewel_low"]); r = o / 2
                sink = min(r - .14, max(h / 2 + .17, r * .72)); where = {"centre": "barrel bridge", "pallet": "pallet bridge"}.get(n, "train bridge") if up else "plate"
                self.jewel(f"jewel_{n}_{'upper' if up else 'lower'}", f"{n.capitalize()} jewel, {where}", A[n], z if up else z - th, z + th if up else z, r, h / 2, up, sink, min(.16, th * .42))

    # ---- shock settings
    def u_shocks_(self):
        A = self.at["balance"]; S = self.S
        def setting(tag, cap, sgn, r_out, z_out, z_in, flange=None):
            """One Incabloc set. cap: face of the cap stone the pivot runs on; sgn +1 when the outside of the watch is +z."""
            Z = lambda d: cap + sgn * d                          # d outward from the pivot's face
            def rv(P): P = [(r, Z(d)) for r, d in P]; return loop_rev(P, A)
            rh = (self.P["balance"]["pivot_diameter"] + self.P["balance"]["jewel_hole_clearance"]) / 2
            hj = [(rh + .015, -.17), (.42, -.17), (.45, -.14), (.45, -.03), (.42, 0), (.20, 0), (.12, -.05), (rh, -.085), (rh, -.15)]
            self.add(f"jewel_balance_hole_{tag}", rv(hj), f"Balance hole jewel, {tag}", "ruby", at=A, jewel=True, finish="olive hole, polished", process="grown corundum, drilled, lapped", holds="pressed in the setting", locates="setting")
            self.add(f"jewel_balance_cap_{tag}", rv([(0, 0.004), (.60, 0.004), (.64, .04), (.64, .17), (.52, .24), (0, .24)]), f"Balance cap stone, {tag}", "ruby", at=A, jewel=True, finish="flat face polished, back domed", process="grown corundum, lapped", holds="lyre spring", locates="setting")
            self.add(f"shock_setting_{tag}", rv([(.452, -.17), (.55, -.17), (.90, .0), (.90, .20), (.86, .23), (.80, .23), (.70, .20), (.645, .19), (.645, 0.002), (.452, 0.0)]), f"Jewel setting (chaton), {tag}", "gilt_brass", at=A, finish="gilt", process="turned brass", holds="lyre spring", locates="cone in the block")
            zo, zi = z_out, z_in; P = [(.30, zi), (.62, zi), (.70, zi + .04), (r_out if not flange else 1.245, zi + (.18 if not flange else .22))]
            if flange:
                r1, base = flange; P += [(1.245, base), (r1, base), (r1, base + .74), (r1 - .07, base + .74), (r1 - .07, base + .85), (r1 - .03, base + .85), (r1 - .03, zo - .04), (r1 - .07, zo), (1.42, zo), (1.26, zo - .06), (1.02, zo - .06), (1.02, Z(.0) + .02)]
                P += [(.92, Z(.0) - .02), (.57, Z(-.18) - .02), (.30, Z(-.18) - .02)]
                self.add(f"shock_block_{tag}", loop_rev(P, A), f"Incabloc block, {tag}", "steel_bright", at=A, finish="polished flange", process="turned", holds="pressed in the cock", locates="cock bore")
            else:
                P = [(r, z) for r, z in P if r != r_out] + [(r_out - .8, zi + .19), (r_out, zi + .20), (r_out, zo + .0 - .03 * 0), (r_out - .05, zo), (1.10, zo), (1.02, zo + sgn * -.10)]
                P = [(.30, zi), (.45, zi), (.47, zi - .15), (.85, zi - .15), (.85, zi - .20), (r_out, zi - .20), (r_out, zo + .04), (r_out - .04, zo), (1.12, zo), (1.02, zo + .10), (1.02, Z(.10)), (.92, Z(0) + .02), (.57, Z(-.18) + .02), (.30, Z(-.18) + .02)]
                self.add(f"shock_block_{tag}", loop_rev(P, A), f"Incabloc block, {tag}", "steel_bright", at=A, finish="polished", process="turned", holds="pressed in the plate", locates="plate bore")
            z_s = Z(.245) if sgn > 0 else Z(.245) - .07; ang = 0 if sgn > 0 else 180; b_ = self.parts[f"shock_block_{tag}"]
            b_["solid"] = one(cut(b_["solid"], plate(G.turn([[.95, -.12], [1.13, -.12], [1.13, .12], [.95, .12]], math.radians(ang + 90), A), z_s - .02, z_s + .09)))
            sp = lyre(); self.add(f"incabloc_spring_{tag}", plate(G.turn(sp, math.radians(ang + 90), A), z_s, z_s + .07), f"Incabloc lyre spring, {tag}", "gilt_spring", at=A, finish="gilt", process="stamped spring alloy, gilded", holds="hinged in the block", locates="slots of the block")
        setting("lower", S["balance_cap_low"], -1, S["shock_lower_r"], self.zd, self.zd + .85)
        setting("upper", S["balance_cap_high"], 1, 2.325, self.top, S["cock_ring_top"] - .375, flange=(2.325, S["cock_ring_top"]))

    def u_regulator_(self):
        A = self.at["balance"]; zt = self.S["cock_ring_top"]; h = .20
        z = {"stud_holder": zt + .02, "regulator_pin_holder": zt + .24, "regulator_index": zt + .46}
        g = self.geom["hairspring"]; zs = self.z_spring; st = (A[0] + g["stud"]["x"], A[1] + g["stud"]["y"]); a = math.radians(g["stud"]["angle_deg"])
        q = g["pins"]; n_ = q["normal"]; rp = .07; off = (g["thickness"] + q["clear_gap"]) / 2 + rp; mid = (A[0] + q["x"], A[1] + q["y"])
        block = [[-.20, -.30], [.20, -.30], [.26, 0, .20, .30], [-.20, .30], [-.26, 0, -.20, -.30]]         # curved ends, as drawn on part 27
        for n, nm in (("regulator_pin_holder", "Regulator with its pins (Etachron)"), ("stud_holder", "Stud holder (Etachron)"), ("regulator_index", "Regulator index")):
            flat_ = n != "regulator_index"; s = plate(self.L(n, 0, "balance"), z[n], z[n] + (h if flat_ else .85), [self.L(n, 1, "balance")] if flat_ else [])
            if flat_: s = one(s - disc(2.33, -9, 9, A)); s = bevel(s, .03, rim_edges(z[n] + h), n)
            else:                                                # the pointer is bent up: 0.12 per mm from the ring on, as it stands on page 16
                up = lambda d: [(2.33, z[n] + d), (2.90, z[n] + d), (8, z[n] + d + .12 * 5.1)]; s = one(s & loop_rev(up(0) + up(h)[::-1], A)); mid_z = lambda r: z[n] + h + .12 * max(0, r - 2.90)
                s = bevel(s, .03, lambda q_: [e for e in q_.edges() if abs(e.center().Z - mid_z(math.dist((e.center().X, e.center().Y), A))) < .02], n)
            if n == "stud_holder": s = one(s - plate(G.turn(grow(G.polyline(block, 8), .004), a, st), z[n] - 1, z[n] + 1))
            if n == "regulator_pin_holder": s = one(s - disc(.295, z[n] - 1, z[n] + 1, mid))
            self.add(n, s, nm, "steel_bright", "regulator", axis="balance", finish="polished, bevelled", process="stamped steel", holds="spring grip on the Incabloc block", locates="groove of the block")
        stud = bevel(one(plate(G.turn(block, a, st), zs[0] - .05, z["stud_holder"] + h + .12)), .03, None, "stud")
        stud = one(cut(stud, plate(self.hairspring_outline(A), *self.z_spring)))                                              # the wire sits in its slot, glued
        self.add("hairspring_stud", stud, "Hairspring stud", "steel_bright", "regulator", axis="balance", process="milled steel, spring glued", holds="clipped in the stud holder", locates="fork of the stud holder")
        key = one(revolve([(0, z["regulator_pin_holder"] - .12), (.26, z["regulator_pin_holder"] - .12), (.30, z["regulator_pin_holder"] - .08), (.30, z["regulator_pin_holder"] + h + .06), (.26, z["regulator_pin_holder"] + h + .10), (0, z["regulator_pin_holder"] + h + .10)], mid))
        key = one(key - slab(mid[0] - 1, mid[0] + 1, mid[1] - .05, mid[1] + .05, z["regulator_pin_holder"] + h + .02, 9))
        self.add("regulator_key", key, "Regulator key, turns to close the pins", "steel_bright", "regulator", axis="balance", process="turned, slotted", holds="spring fit in the regulator arm", locates="slot of the arm")
        for i, sg in ((1, -1), (2, 1)):
            p = (mid[0] + sg * n_[0] * off, mid[1] + sg * n_[1] * off)
            self.add(f"regulator_pin_{i}", revolve([(0, zs[0] - .08), (rp * .6, zs[0] - .08), (rp, zs[0] - .04), (rp, z["regulator_pin_holder"] - .12), (0, z["regulator_pin_holder"] - .12)], p), f"Regulator pin {i}", "brass", "regulator", axis="balance", process="turned with the key", holds="one piece with the key", locates="the key")

    # ---- motion work, dial side
    def u_cannon_pinion(self):
        c = self.at["centre"]; z1 = -1.40
        t = self.gears["cannon_pinion"]["tip_r"]
        s = plate(self.gear("cannon_pinion", c), z1 - .50, z1)
        s = one(s + revolve([(0, z1 - 2.65), (.56, z1 - 2.58), (.575, z1 - 2.54), (.575, z1 - 2.20), (.69, z1 - 2.20), (.69, z1 - .40), (0, z1 - .40)], c)) - disc(.375, z1 - 2.20, z1 + 1, c)
        self.add("cannon_pinion", one(s), "Cannon pinion", "steel", "motion_cannon", axis="centre", finish="polished", process="turned and hobbed, pinched to 0.75 mm for friction", holds="friction on the centre arbor", locates="centre arbor")

    def u_minute_work(self):
        self.wheel_flat("minute_wheel", "Minute wheel and pinion", "minute_wheel", "minute_wheel", -1.71, -1.36, "minute_pinion", -2.21, .4054, [(1.09 * 2, .73, a) for a in (0, 2.094, 4.189)], "motion_minute")
        self.add("minute_wheel_post", revolve([(0, -2.24), (.2948, -2.24), (.3946, -2.14), (.3946, -.70), (0, -.70)], self.at["minute_wheel"]), "Minute wheel post", "steel", at=self.at["minute_wheel"], process="turned", holds="pressed in the plate", locates="plate bore")

    def u_hour_wheel(self):
        c = self.at["centre"]; zh = -2.20; s = plate(self.gear("hour_wheel", c), zh, zh + .30); s = one(s + revolve([(0, zh - 1.35), (.97, zh - 1.35), (1.0, zh - 1.31), (1.0, zh - .40), (.95, zh - .35), (.95, zh + .1), (0, zh + .1)], c)) - disc(.70, zh - 9, zh + 9, c)
        self.add("hour_wheel", bevel(one(s), .03, None if False else (lambda q: [e for e in rim_edges(zh - 1.35)(q)]), "hour_wheel"), "Hour wheel", "brass", "motion_hour", axis="centre", finish="gilt", process="stamped, hobbed", holds="dial washer and dial", locates="cannon pinion pipe")

    def wheel_flat(self, id, name, gear, on, z0, z1, pin=None, zp=None, bore=.3, holes=(), group="motion", material="brass"):
        at = self.at[on]; s = plate(self.gear(gear, at), z0, z1)
        for r, rh, a in holes: s = s - disc(rh, z0 - 1, z1 + 1, (at[0] + r * math.cos(a), at[1] + r * math.sin(a)))
        if pin: s = one(s) + plate(self.gear(pin, at), zp, z0 + .02)
        s = one(one(s) - disc(bore, -9, 9, at)); self.add(id, s, name, material, group, axis=on, finish="gilt" if material == "brass" else "polished", process="stamped, hobbed", holds="under the jumper plate", locates="its post")

    # ---- keyless work, dial side
    def u_stem(self):
        k, S = self.k, self.S; zs = S["stem_axis"]
        x1 = self.nose()[0] - 7.944                              # the groove, 7.944 from the inner tip, stands over the nose of the setting lever; the 1.40 journal then falls inside the winding pinion by itself
        P = [(0, 0), (.177, 0), (.249, .20), (.249, 2.370), (.60, 2.719), (.60, 5.95), (.475, 5.985), (.475, 6.36), (.70, 6.40), (.70, 7.49), (.40, 7.515), (.40, 8.373), (.70, 8.40), (.70, 8.90), (.60, 9.0), (.60, 25.7), (0, 25.7)]
        s = revolve(P, (x1, 0, zs), "x")
        q = .47; round_ = one(slab(2.72, 5.99, -2, 2, -2, 2) - slab(2.6, 6.1, -q, q, -q, q)); s = one(cut(s, round_.moved(Location((x1, 0, zs), (math.degrees(self.stem_phase()), 0, 0)))))      # the square stands as the pinions on it do
        s = one(s & slab(-50, self.P["size"]["overall_diameter"] / 2 * k + 1.75 + 2.3, -9, 9, -9, 9))
        self.add("winding_stem", s, "Winding stem, threaded S 1.20", "steel", "stem", at=(x1, 0), z=zs, axis_dir=(1, 0, 0), finish="polished", process="turned, square milled, threaded", holds="setting lever in its groove", locates="bore in plate and bridge")

    def u_crown(self):
        # a case crown on the cut stem, not the handling knob ETA ships on the supply stem (part 5 is drawn uncut, 27.9 long)
        k = self.k; zs = self.S["stem_axis"]; xc = self.P["size"]["overall_diameter"] / 2 * k + 1.75; Rc = 3.25; n = 36
        c = revolve([(0, 0), (1.9, 0), (2.0, .10), (2.0, .55), (2.95, .60), (Rc - .05, .72), (Rc, .90), (Rc, 2.95), (Rc - .10, 3.20), (Rc - .45, 3.42), (1.9, 3.62), (0, 3.68)], (xc, 0, zs), "x")
        c = one(cut(c, [Solid.make_cylinder(.19, 2.75, Plane((xc + .58, (Rc + .06) * math.cos(2 * math.pi * i / n), zs + (Rc + .06) * math.sin(2 * math.pi * i / n)), z_dir=(1, 0, 0))) for i in range(n)], Solid.make_cylinder(.61, 2.6, Plane((xc - .1, 0, zs), z_dir=(1, 0, 0)))))
        self.add("crown", c, "Crown, 6.5 mm", "steel_bright", "stem", at=(xc, 0), z=zs, axis_dir=(1, 0, 0), finish="polished, fluted", process="turned, fluted", holds="screwed on the stem", locates="stem thread")

    def u_clutch(self):
        """Winding pinion and sliding pinion share a ratchet face (Breguet teeth)."""
        zs = self.S["stem_axis"]; X = lambda x: x * self.k
        T13 = self.P["train"]["winding_pinion"]; cwt = self.gears["crown_wheel"]; m = cwt["m"]; pin = G.pinion(T13, 2 * 1.45 / T13, 1.1, thickness=1.35, head=1.15, clearance=.25)
        xw = X(15.100); wp = Solid.extrude(face([[q_[i] for i in range(len(q_))] for q_ in pin["loop"]]), Vector(0, 0, .738)); wp = one(wp + revolve([(0, -.35), (1.15, -.35), (1.15, .01), (0, .01)]) + revolve([(0, .73), (1.15, .73), (1.0, .889), (0, .889)]))
        def on_stem(s, x): return s.moved(Location((x, 0, zs), (0, 90, 0)) * Location((0, 0, 0), (0, 0, math.degrees(self.stem_phase()))))
        wp = one(wp - revolve([(0, -2), (.71, -2), (.71, 3), (0, 3)])); wp = one(cut(wp, *saw_cutters(1.2, .60, -.35, 12, up=False)))
        self.add("winding_pinion", on_stem(wp, xw), "Winding pinion", "steel", "winding_pinion", at=(xw, 0), z=zs, axis_dir=(1, 0, 0), finish="hardened, polished flanks", process="turned, hobbed, Breguet teeth milled", holds="between plate and bridge", locates="round part of the stem")
        sp = revolve([(0, 0), (1.19, 0), (1.19, .90), (1.13, .95), (.795, .95), (.795, 1.96), (1.13, 1.96), (1.19, 2.01), (1.19, 2.709), (0, 2.709)]); sp = one(sp - Solid.make_box(.96, .96, 6, Plane((-.48, -.48, -1)))); sp = one(cut(sp, *saw_cutters(1.3, .67, 2.709, 12, up=True, turn=-1))); sp = one(cut(sp, *crown_cutters(1.3, .60, 0, 13), revolve([(0, 2.709 - .27), (1.02, 2.709 - .27), (1.02, 3), (0, 3)])))      # hollow inside the teeth: room for the journal of the stem
        xsl = X(13.748) - 1.456;                # its groove round the drawn end of the yoke
        self.add("sliding_pinion", on_stem(sp, xsl), "Sliding pinion", "steel", "sliding_pinion", at=(xsl, 0), z=zs, axis_dir=(1, 0, 0), finish="hardened, polished", process="turned, square broached, both ends milled", holds="yoke in its groove", locates="square of the stem")

    def u_levers(self):
        zs = self.S["stem_axis"]; L_ = lambda n, i=0: self.L(n, i)
        p = self.L("setting_lever", 1)["circle"]; zj = self.S["jumper_seat"] - .005; zl = zj + .03       # lever 0.49 thick, pin 0.79 across up into the stem, pin 0.57 across and 0.428 down through the jumper. ETA draws the upper pin 0.49 high: jumper, lever and stem then leave 0.01 in all, so it ends 0.04 short of the stem here
        s = bevel(one(plate(L_("setting_lever"), zl, zl + .49)), .04, rim_edges(zl), "setting_lever")
        pin = self.lever_pin()
        s = one(cut(one(s + disc(.285, zl - .428, zl + .1, pin) + disc(.395, zl + .3, zs - .44, self.nose())), disc(p[2], -9, 9, p[:2])))
        self.add("setting_lever", s, "Setting lever", "steel", "setting_lever", at=(p[0], p[1]), finish="straight grained, bevelled", process="stamped steel, hardened", holds="setting lever screw", locates="screw stud")
        c = self.L("yoke", 1)["circle"]; zy = (zj + self.S["lever_floor"] - self.S["yoke_thickness"]) / 2; s = bevel(one(plate(L_("yoke"), zy, zy + self.S["yoke_thickness"], [self.L("yoke", 1)])), .03, rim_edges(zy), "yoke")
        self.add("yoke", s, "Yoke", "steel", "yoke", at=tuple(c[:2]), finish="straight grained, bevelled", process="stamped steel, hardened", holds="under the jumper plate", locates="its post")
        self.add("yoke_post", disc(self.yoke_r(), zd_(self) + .02, -.55, c[:2]), "Yoke post", "steel", at=tuple(c[:2]), process="turned", holds="pressed in the plate", locates="plate bore")
        zy = (zj + self.S["lever_floor"] - self.S["yoke_spring_height"]) / 2; self.add("yoke_spring", plate(L_("yoke_spring"), zy, zy + self.S["yoke_spring_height"]), "Yoke spring", "spring_steel", finish="polished wire", process="bent spring steel", holds="its own tension in the sink", locates="sink wall")
        n = len(M["setting_lever_jumper"]["loops"]); bores = [self.L("setting_lever_jumper", i) for i in range(1, n)]
        z0 = zj - self.S["jumper_thickness"]; s = bevel(one(plate(self.jumper_outline(pin), z0, zj, bores)), .035, rim_edges(z0), "setting_lever_jumper"); js = min(bores, key=lambda c: c["circle"][2])["circle"]
        s = one(cut(s, disc(.96, z0 - .1, z0, js[:2]), cone(.96, .52, z0, z0 + .352, js[:2])))
        self.add("setting_lever_jumper", s, "Setting lever jumper", "steel_bright", finish="straight grained, bevelled", process="stamped spring steel", holds="one screw", locates="two posts", at=(0, 0), z=0.0)

    def u_setting_wheel(self, i):
        n = f"setting_wheel_{i}"; zw = (self.S["jumper_seat"] - .005 + self.S["setting_wheel_ring"] - .50) / 2; self.wheel_flat(n, f"Setting wheel {i}", n, n, zw, zw + .50, bore=.71, group=n, material="steel")
        at = self.at[n]; z0 = self.zd + .01 if i == "1" else self.S["jumper_seat"] + .005      # the first goes through the jumper up to the dial face, the second ends under it
        self.add(f"setting_wheel_post_{i}", disc(.702, z0, -.95, at), f"Setting wheel post {i}", "steel", at=at, process="turned", holds="pressed in the plate", locates="plate bore")

    def stem_phase(self):
        """Turn of the winding pinion (and of stem and sliding pinion with it) that lays its top tooth in a gap of the crown wheel."""
        g = self.lay["gears"]["crown_wheel"]; n = g["z"]; a = g["phase"] + self.wind_phase()[1]; gap = (a + math.pi / n) % (2 * math.pi / n); gap -= 2 * math.pi / n if gap > math.pi / n else 0
        return math.pi - math.asin(4.2 * self.k * gap / 1.5)

    def wind_phase(self):
        """Turn of ratchet and crown wheel until the beak of the click lies against a tooth. The ratchet pulls that way under the spring."""
        from shapely import affinity
        from shapely.geometry import Polygon
        if "wind" not in self.memo:
            g = self.gears["ratchet_wheel"]; at = self.at["barrel"]; c = Polygon(G.polyline(self.L("click", 0), 10)).buffer(0); w = Polygon(G.polyline(self.gear("ratchet_wheel", at), 6)).buffer(0); p = 2 * math.pi / g["z"]
            hit = lambda a: affinity.rotate(w, a, origin=at, use_radians=True).distance(c); n = 240; d = [hit(p * i / n) for i in range(n)]
            if max(d) <= 0: raise LY.CannotBeMade("the click finds no room between the teeth of the ratchet wheel")
            i = next(i for i in range(n) if d[i] > 0 and d[i - 1] <= 0); lo, hi = p * (i - 1) / n, p * i / n
            for _ in range(30): m = (lo + hi) / 2; lo, hi = (lo, m) if hit(m) > 1e-4 else (m, hi)
            self.memo["wind"] = (hi, -hi * g["z"] / self.gears["crown_wheel"]["z"])
        return self.memo["wind"]

    def jumper_outline(self, pin):
        """The jumper is drawn at rest on page 6 with its first notch 0.47 from where the lever's pin stands on page 10: in the watch its arm is
        bent, and that is what holds the stem. Bent here as a beam fixed at the root of the arm, just until the pin fits its notch."""
        from shapely.geometry import Point, Polygon
        l = self.L("setting_lever_jumper", 0); k = self.k; root = np.array([11.9, -3.5]) * k; notch = np.array([15.41, 4.83]) * k; u = (notch - root) / np.hypot(*(notch - root)); n = np.array([-u[1], u[0]]); Ln = float(np.hypot(*(notch - root)))
        def bent(d, c=0.0):
            def f(x, y):
                p = np.array([x, y]) - root; s = p @ u
                if s <= 0 or x < 10.9 * k: return [x, y]
                e = min(s, Ln) / Ln; w = d * (e * e * (3 - e) / 2 + 1.5 * max(0, s / Ln - 1)); return [x + n[0] * w + u[0] * c * e, y + n[1] * w + u[1] * c * e]
            return [[v for i in range(0, len(q_), 2) for v in f(q_[i], q_[i + 1])] for q_ in l]
        free = lambda d, c: Polygon(G.polyline(bent(d, c), 10)).buffer(0).distance(Point(pin)) - .285
        ok = [(abs(c), d, c) for c in np.linspace(-.14, .14, 57) for d in np.linspace(.30, .62, 65) if free(d * k, c * k) > 1e-4]
        if not ok: raise LY.CannotBeMade("the setting lever jumper cannot reach the pin of the setting lever")
        d = self.made["jumper_bend"] = tuple(float(v) for v in min(ok)[1:]); return bent(*(v * k for v in d))

    def lever_pin(self):
        """The pin of the setting lever that the jumper holds: small circle in the lever's outline table, near its far end."""
        c = [x for x in MEASURED["dial_side"]["circles"] if 14.4 < x[0] < 15.4 and 4.2 < x[1] < 5.6 and x[2] < .35]
        o = MEASURED["dial_side"]["circles"]; o = min(o, key=lambda q: math.hypot(q[0], q[1])); x = c[0]; return ((x[0] - o[0]) * self.k, (x[1] - o[1]) * self.k)      # page 10 is read about its own centre

    # ---- winding work, bridge side
    def u_crown_wheel(self):
        cw = self.at["crown_wheel"]; z0 = self.S["crown_wheel_floor"] + .04; g = self.gears["crown_wheel"]
        s = plate(self.gear("crown_wheel", cw, self.wind_phase()[1]), z0, z0 + 1.0) - disc(1.21, -9, 9, cw); s = one(s) & revolve([(0, z0), (g["tip_r"] - .22, z0), (g["tip_r"] + .05, z0 + .25), (g["tip_r"] + .05, z0 + .93), (g["tip_r"] - .05, z0 + 1.0), (0, z0 + 1.0)], cw)
        s = one(cut(s, disc(1.65, z0 + .77, 9, cw))); self.add("crown_wheel", s, "Crown wheel", "steel_bright", "crown_wheel", axis="crown_wheel", finish="sunburst top, bevelled teeth", process="stamped, hobbed, hardened", holds="crown wheel screw, left hand thread", locates="crown wheel core")
        self.add("crown_wheel_core", one(ring(.95, 1.19, z0 - .03, z0 + .77, cw)), "Crown wheel core ring", "steel", axis="crown_wheel", process="turned", holds="under the crown wheel screw", locates="boss on the bridge")

    def u_ratchet_wheel(self):
        ba = self.at["barrel"]; zr = self.S["ratchet_floor"] + .03; g = self.gears["ratchet_wheel"]; q = .75
        s = plate(self.gear("ratchet_wheel", ba, self.wind_phase()[0]), zr, zr + .5) & revolve([(0, zr), (g["tip_r"] + .05, zr), (g["tip_r"] + .05, zr + .43), (g["tip_r"] - .06, zr + .5), (0, zr + .5)], ba)
        s = one(cut(one(s), slab(ba[0] - q, ba[0] + q, ba[1] - q, ba[1] + q, -9, 9), disc(1.66, zr + .34, 9, ba))); self.add("ratchet_wheel", s, "Ratchet wheel", "steel_bright", "winding", axis="barrel", finish="sunburst top, bevelled teeth", process="stamped, hobbed, hardened", holds="ratchet screw", locates="square of the barrel arbor")

    def u_click(self):
        cl = self.at["click"]; zr = self.S["ratchet_floor"] + .03; s = one(plate(self.L("click", 0), zr, zr + .42) - disc(.713, -9, 9, cl)); self.add("click", bevel(s, .05, lambda q_: [e for e in rim_edges(zr + .42)(q_)], "click"), "Click", "steel_bright", "click", at=cl, finish="straight grained, bevelled", process="stamped steel, hardened", holds="click screw", locates="boss on the bridge")
        s = plate(self.click_spring_outline(), .98, 1.18)
        self.add("click_spring", s, "Click spring", "spring_steel", "click_spring", at=cl, finish="polished", process="bent spring wire", holds="one end in the bridge, one on the click", locates="round the boss")

    # ---- screws, pins, dial screws
    def u_screws(self):
        S = self.S; h = S["bridge_thickness"]; A = self.at
        scr = lambda id, nm, s, at, thread, **kw: self.add(id, s, nm, "steel_screw", at=at, finish=kw.pop("finish", "polished head, bevelled slot"), process="turned, threaded, slotted, hardened, blued or polished", holds="thread " + thread, locates="its hole", thread=thread, screw=True, **kw)
        for i, at in enumerate(self.bridge_screws["barrel_bridge"], 1): scr(f"screw_barrel_bridge_{i}", f"Barrel bridge screw {i}", screw(.95, .97, .55, 2.0, h - .02, at), at, "S 1.10", tq="e")
        for i, at in enumerate(self.bridge_screws["train_bridge"], 1): scr(f"screw_train_bridge_{i}", f"Train bridge screw {i}", screw(.95, .97, .55, 2.0, h - .02, at), at, "S 1.10", tq="e")
        scr("screw_balance_cock", "Balance cock screw", screw(.95, .97, .55, 2.0, h - .02, self.cock_screw), self.cock_screw, "S 1.10", tq="e")
        z1 = S["pallet_bridge_seat"] + S["pallet_bridge_thickness"]
        for i, at in enumerate(self.pb_screws, 1): scr(f"screw_pallet_bridge_{i}", f"Pallet bridge screw {i}", screw(.80, .38, .55, 1.0, z1 - .01, at, turn=28), at, "S 1.10", tq="e")
        cw = A["crown_wheel"]; z0 = S["crown_wheel_floor"] + .04
        scr("screw_crown_wheel", "Crown wheel screw, left hand", screw(1.60, .35, .55, .85, z0 + 1.122, cw, chamfer=.08), cw, "S 1.10 left", tq="c")
        ba = A["barrel"]; zr = S["ratchet_floor"] + .03
        scr("screw_ratchet_wheel", "Ratchet wheel screw", screw(1.60, .39, .50, 1.40, zr + .732, ba, chamfer=.08), ba, "S 1.00", tq="b", group="winding")
        cl = A["click"]; scr("screw_click", "Click screw", screw(1.10, .32, .325, 1.2, S["ratchet_floor"] + .47 + .322, cl, turn=90), cl, "0.65 as drawn", tq="a")
        # part 1: thread, neck, bearing in the plate, a flange that stays captive under the bridge, a slotted end to reach through it
        ls = self.lever_screw_at; zf = .002; d = TURNED["setting_lever_screw"]; zz = zf - d[3][0]; P = [(0, zz + .137)]
        for a_, c_, da, db in d: P += [(da / 2, zz + a_), (db / 2, zz + c_)]
        s = revolve(P + [(0, P[-1][1])], ls); top = P[-1][1]
        s = one(s - slab(ls[0] - 2, ls[0] + 2, ls[1] - .1, ls[1] + .1, top - .30, 9)); scr("screw_setting_lever", "Setting lever screw, stays captive", s, ls, "S 1.00", tq="b")
        jl = [self.L("setting_lever_jumper", i)["circle"] for i in range(1, len(M["setting_lever_jumper"]["loops"]))]; j = min(jl, key=lambda c: c[2])
        zt = S["jumper_seat"] - .005 - S["jumper_thickness"] - .031; s = one(revolve([(0, zt), (.125, zt), (.80, zt + .047), (.80, zt + .10), (.50, zt + .40), (.50, zt + 1.711), (.05, zt + 1.97), (0, zt + 1.999)], j[:2]) - slab(j[0] - 2, j[0] + 2, j[1] - .125, j[1] + .125, zt - 1, zt + .25))      # CT 2016 p7, side view; its cone bears on the lower edge of the sink
        scr("screw_jumper", "Jumper screw", s, tuple(j[:2]), "S 1.00", tq="d")
        # dial foot screws: slotted, set in from the bridge side beside each dial foot hole
        for i, l in enumerate(self.dial_screw_holes(), 1):
            scr(f"screw_dial_{i}", f"Dial foot screw {i}", screw(.60, .44, .278, .74, -.25, l, turn=35, slot=.16), l, "S 0.60")

    def u_pins(self):
        z1 = self.S["pallet_bridge_seat"] + self.S["pallet_bridge_thickness"]
        for i, at in enumerate(self.pb_pins, 1): self.add(f"pin_pallet_bridge_{i}", revolve([(0, -1.75), (.45, -1.75), (.50, -1.70), (.50, z1 - .08), (.4437, z1 - .02), (0, z1 - .02)], at), f"Pallet bridge steady pin {i}", "steel", at=at, process="turned", holds="pressed in the plate", locates="plate bore")
        for n, pts in STEADY.items():
            for i, (x, y) in enumerate(pts, 1):
                at = (x * self.k, y * self.k); self.add(f"pin_{n}_{i}", revolve([(0, -1.10), (.42, -1.10), (.50, -.98), (.50, .86), (.45, .90), (0, .90)], at), f"{n.replace('_', ' ').capitalize()} steady pin {i}", "steel", at=at, process="turned", holds="pressed in the bridge", locates="bore of the bridge, slides in the plate")

    def dial_screw_holes(self):
        k = self.k
        return [(( -(113.39 - 150.894) * .27795) * k, (-(179.681 - 139.083) * .27795) * k), ((-(189.76 - 150.894) * .27795) * k, (-(98.899 - 139.083) * .27795) * k)]


def zd_(w): return w.zd


def make(u, w):
    """Runs beside the others: one unit as plain data and OpenCascade bytes."""
    had = list(kit.WARN); kit.WARN.clear(); kit.QUIET = True
    try: read, parts, made = w.unit(u)
    finally: new = list(kit.WARN); kit.WARN[:] = had; kit.QUIET = False
    solids = {i: brep_dump(p["solid"]) for i, p in parts.items()}; meta = {"read": read, "parts": {i: {k: v for k, v in p.items() if k != "solid"} | {"hash": C.digest(solids[i])} for i, p in parts.items()}, "made": made, "warn": new}
    return json.loads(json.dumps(meta, default=float)), solids


def loop_rev(P, at):
    Q = []
    for q in P:
        if not Q or math.dist(q, Q[-1]) > 1e-6: Q.append(q)
    w = Wire([Edge.make_line((p[0], 0, p[1]), (s[0], 0, s[1])) for p, s in zip(Q, Q[1:] + Q[:1])])
    return Solid.revolve(Face(w), 360, Axis.Z).moved(Location((at[0], at[1], 0)))


def turn_ring(r0, r1, z0, z1, c, at):
    return loop_rev([(r0 + c * .6, z0), (r1 - c, z0), (r1, z0 + c), (r1, z1 - c), (r1 - c, z1), (r0 + c * .6, z1), (r0, z1 - c * .6), (r0, z0 + c * .6)], at)


def grow(poly, d):
    from shapely.geometry import Polygon
    q = Polygon(poly).buffer(d, join_style=2); return [list(p) for p in q.exterior.coords]


def grow_loop(loop, d):
    from shapely.geometry import Polygon
    return fit_arcs(np.array(Polygon(G.polyline(loop, 8)).buffer(d).exterior.coords)[:-1], 0.004, 25)


def arm_window(r0, r1, w, a0, a1, rf, taper=1.0):
    """The hole between two arms: arcs at hub and rim, sides along the arms, four round corners. Eight steps, all tangent, so it takes a bevel.
    w: arm width at the axis, taper: width at the rim over width at the axis."""
    def corners(a, side):
        """On one arm (at angle a, window on its +side), the fillet touch points: rim side then hub side."""
        th = side * -math.atan(w / 2 * (1 - taper) / r1); d = np.array([math.cos(th), math.sin(th)]); n = np.array([-d[1], d[0]]) * side; p = np.array([0, side * w / 2])
        out = []
        for R, rr in ((r1 - rf, r1), (r0 + rf, r0)):
            q = p + n * rf; bq = q @ d; c = q + d * (-bq + math.sqrt(bq * bq - q @ q + R * R)); on_line = c - n * rf; on_circle = c * rr / np.hypot(*c)
            mid = c + rf * unitv((on_line - c) / rf + (on_circle - c) / rf); out.append((on_line, mid, on_circle))
        ca, sa = math.cos(a), math.sin(a); rot = lambda v: [ca * v[0] - sa * v[1], sa * v[0] + ca * v[1]]
        return [[rot(v) for v in o] for o in out]
    (L1, M1, C1), (L0, M0, C0) = corners(a0, 1); (R1, N1, D1), (R0, N0, D0) = corners(a1, -1)
    def mid_arc(r, p, q):
        a, c = math.atan2(p[1], p[0]), math.atan2(q[1], q[0]); c += 2 * math.pi if c < a else 0; return [r * math.cos((a + c) / 2), r * math.sin((a + c) / 2)]
    return [C0, M0 + L0, L1, M1 + C1, mid_arc(r1, C1, D1) + D1, N1 + R1, R0, N0 + D0, mid_arc(r0, C0, D0) + C0]


def unitv(v):
    return np.asarray(v) / np.hypot(*v)


def wound(ri, ro, t, L, wind):
    """Mainspring strip as a loop: a share of its length tight on the arbor, the rest against the barrel wall, one loose turn between. wind 0..1.
    The coils of a pack lie 3 percent of a thickness apart, so the strip never runs through itself and has the length it says."""
    p = t * 1.03; c0, c1 = ri + t / 2 + .01, ro - t / 2 - .01; La = L * wind; jump = 1.25 * math.pi; ra = math.sqrt(c0 * c0 + La * p / math.pi); rb = c1
    for _ in range(30): rb = math.sqrt(max(1e-6, c1 * c1 - (L - La - jump * (ra + rb) / 2) * p / math.pi))
    if rb < ra + 2 * p: raise LY.CannotBeMade(f"mainspring {L} mm long does not fit: the coils on the arbor reach {ra:.2f} mm, those at the wall begin at {rb:.2f}")
    na, nb = (ra - c0) / p, (c1 - rb) / p; a = np.linspace(0, 2 * math.pi * na, int(24 * na)); r1 = c0 + p * a / (2 * math.pi)
    aj = a[-1] + np.linspace(0, jump, 14)[1:]; u = (aj - a[-1]) / jump; rj = ra + (rb - ra) * (3 * u ** 2 - 2 * u ** 3)
    b_ = aj[-1] + np.linspace(0, 2 * math.pi * nb, int(24 * nb))[1:]; r2 = rb + p * (b_ - aj[-1]) / (2 * math.pi)
    A = np.r_[a, aj, b_]; R = np.r_[r1, rj, r2]
    if len(A) % 2 == 0: A, R = A[:-1], R[:-1]
    P = lambda R: np.c_[R * np.cos(A), R * np.sin(A)]; o, i = P(R + t / 2), P(R - t / 2)[::-1]
    arcs = lambda Q: [list(Q[0])] + [list(Q[j + 1]) + list(Q[j + 2]) for j in range(0, len(Q) - 2, 2)]
    return arcs(o) + arcs(i)


def lyre():
    """The lyre spring of the shock setting: a U of flat wire with two waists that press on the cap stone."""
    from shapely.geometry import LineString
    P = []
    for t in np.linspace(-150, 150, 61):
        r = .90 - .40 * math.exp(-((abs(t) - 88) / 16) ** 2); P.append((r * math.cos(math.radians(t)), r * math.sin(math.radians(t))))
    g = LineString(P).buffer(.055, 8).union(LineString([(.88, 0), (1.10, 0)]).buffer(.10, cap_style=2))
    return fit_arcs(np.array(g.exterior.coords)[:-1], 0.003, 25.0)


def saw_cutters(r_out, depth, z, n, up, turn=1):
    """Wedges that leave Breguet teeth on an end face at z."""
    out = []; s = 1 if up else -1; d = depth * .75
    for i in range(n):
        a0 = 2 * math.pi * i / n; a1 = a0 + turn * 2 * math.pi / n * .92; R = r_out * 1.25; p0 = (R * math.cos(a0), R * math.sin(a0)); p1 = (R * math.cos(a1), R * math.sin(a1))
        lo, hi = z - s * d, z + s * .02
        # tetra like prism: deep at a0, nothing at a1
        F = [Face(Wire.make_polygon([(0, 0, hi), (*p0, hi), (*p1, hi)], close=True)), Face(Wire.make_polygon([(0, 0, hi), (*p0, lo), (*p0, hi)], close=True)), Face(Wire.make_polygon([(0, 0, hi), (*p1, hi), (*p0, lo)], close=True)), Face(Wire.make_polygon([(*p0, lo), (*p1, hi), (*p0, hi)], close=True))]
        from build123d import Shell
        try: sol = Solid(Shell(F)); out.append(sol if sol.volume > 0 else Solid.cast(sol.wrapped.Reversed()))
        except Exception as e: warn(f"saw tooth {i}: {e}"); break
    return out


def crown_cutters(r_out, depth, z, n):
    """Round gullets on the inner end of the sliding pinion, for the setting wheel."""
    return [Solid.make_cylinder(.155, r_out * 1.3, Plane((0, 0, z), z_dir=(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n), 0))) + slab(0, r_out * 1.3, -.155, .155, z - .5, z + .001).moved(Location((0, 0, 0), (0, 0, 360 * i / n))) for i in range(n)]


def weigh(solid, rho, at, d=(0, 0, 1), z=0.0):
    """Mass in mg, inertia in mg cm2 about the axis through at along d, centre of mass. rho in g/cm3 = mg/mm3."""
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.gp import gp_Ax1, gp_Dir, gp_Pnt
    g = GProp_GProps(); BRepGProp.VolumeProperties_s(solid.wrapped, g); c = g.CentreOfMass()
    return g.Mass() * rho, g.MomentOfInertia(gp_Ax1(gp_Pnt(at[0], at[1], z), gp_Dir(*d))) * rho / 100, (c.X(), c.Y(), c.Z())
