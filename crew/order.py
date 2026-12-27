#!/usr/bin/env python3
"""The order in which the whole watch goes together, and the way each piece comes out again.

    python crew/order.py                  reads build.json and build/crew/*.npz, writes build/crew/order.json, then takes the watch apart backwards and says what sticks
    python crew/order.py --no-check       only the list, a few seconds
    python crew/order.py --of cock        check only the events whose name, set or piece holds this word
    python crew/order.py --jobs 3         workers for the check

One line of build.json that puts something in is an event. Events are numbered as they are done. Taken apart, the highest number goes first.
The check: at each event everything put in before it stands in its place, the unit goes along its way in small steps, and what the two share is cut out exactly.
More than LIMIT mm3 is a clash. A press fit may share as much as it does at rest. Springs that bend, snaps and rivets are named below, each with its reason, and their figures are printed.
Not looked at: hands, tools, the weight of anything, and springs in any shape but the drawn one."""
import argparse, fnmatch, glob, hashlib, json, math, os, re, sys, time, zipfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R)
import numpy as np
from manifold3d import Manifold
from crew.kit import whole, OUT, AT, PAR

LIMIT = 2e-4                                    # mm3 that two pieces may share on the way
LIQUID = ("oil", "grease", "engraving_ink")     # they give way, so they stop nothing
C, BAR, BAL, PAL = (np.array(AT[k]) for k in ("centre", "barrel", "balance", "pallet"))

# ---------------------------------------------------------------- what is never taken off again: it goes wherever its carrier goes
RIDES = [(r"bridge_ink", "barrel_bridge"), (r"train_bridge_ink.*", "train_bridge"), (r"cock_ink.*", "balance_cock"), (r"plate_ink_.*", "main_plate"),
         (r"oil_(centre|third|fourth|escape)_(lower|upper)", r"jewel_\1_\2"), (r"oil_capillary_(lower|upper)", r"jewel_balance_cap_\1"), (r"oil_(entry|exit)_.*", r"pallet_stone_\1"), (r"shellac_(entry|exit)", r"pallet_stone_\1"), (r"oil_tooth", "escape_wheel"),
         (r"oil_(lower|upper)", "barrel_arbor"), (r"grease_floor", "barrel"), (r"grease_lid", "barrel_cover"), (r"impulse_shellac", "impulse_jewel"), (r"collet_weld", "collet"), (r"stud_glue", "hairspring_stud"), (r"cannon_grease", "cannon_pinion"),
         (r"grease_stem_groove", "setting_lever_pin"), (r"grease_jumper_notch", "setting_lever_click_pin"), (r"grease_yoke_groove", "yoke"), (r"grease_ratchet_teeth", "sliding_pinion"), (r"crown_wheel_oil", "crown_wheel_core"), (r"click_post_oil", "click"),
         (r"dial_(enamel|back_enamel|foot|foot_solder|minute_track|minute_dot|figure_\d+)", "dial_copper"), (r"seconds_(track|figure_\d|dial_enamel|dial_solder)", "seconds_dial_copper")]
def carrier(kind): return next((m.expand(to) for p, to in RIDES if (m := re.fullmatch(p, kind))), None)

# pitch of the threads, mm
def pitch(kind):
    if re.match(r"screw_dial|screw_click", kind): return .15
    if re.match(r"timing_screw|mean_time_screw", kind): return RIM_PITCH
    return .25
RIM_PITCH = .09


class Piece:
    def __init__(s, sub, part, i, solid, meta):
        s.sub, s.part, s.i, s.name, s.solid, s.meta = sub, part, i, f"{sub}.{part}.{i}", solid, meta; s.place = None; b = solid.bounding_box(); s.lo, s.hi = np.array(b[:3]), np.array(b[3:]); s.key = hashlib.md5(np.round(np.array(b + (solid.volume(), solid.surface_area(), solid.num_tri())), 7).tobytes()).digest(); s.mid = (s.lo + s.hi) / 2


def read():
    """Every piece of the machine in its place, without the bench. {kind: [Piece, ...]}"""
    K = {}
    for f in sorted(glob.glob(f"{OUT}/*.npz")):
        sub = os.path.basename(f)[:-4]
        if sub == "bench": continue
        for go in range(6):                                                         # another builder may be writing this file at the moment
            try: meta = json.load(open(f"{OUT}/{sub}.json"))["parts"]; W = whole(sub); [meta[p] for p in W]; break
            except (EOFError, ValueError, OSError, zipfile.BadZipFile, KeyError):
                if go == 5: raise
                time.sleep(3)
        for part, (s, P) in W.items():
            K[part] = []
            for i, (x, y, z, a) in enumerate(P): q = Piece(sub, part, i, (s.rotate((0, 0, math.degrees(a))) if a else s).translate((x, y, z)), meta[part]); q.place = (x, y, z, a); K[part].append(q)
    return K


class Event:
    """One thing a hand does. unit: a piece or a set; pieces: all that moves; out: [[dx, dy, dz, turn], ...] to take it off again; axis: (point, direction) the turns go about, right handed."""
    def __init__(e, n, step, unit, pieces, onto, frm): e.n, e.step, e.unit, e.pieces, e.onto, e.frm, e.out, e.axis, e.gives, e.rides, e.note = n, step, unit, pieces, onto, frm, [], None, [], None, ""
    lo = property(lambda e: np.min([p.lo for p in e.pieces], 0)); hi = property(lambda e: np.max([p.hi for p in e.pieces], 0))


MISSING = []
def events(K, B):
    E, sets, n = [], {}, 0
    for s in B["steps"]:
        for m in s["moves"]:
            for name in m["put"]:
                if name[0] != "@" and name not in K: MISSING.append(name); continue
                for unit, L in [(name[1:], list(sets[name[1:]]))] if name[0] == "@" else [(p.name, [p]) for p in K[name]]:
                    n += 1; e = Event(n, s["n"], unit, L, m["onto"], m["from"]); E.append(e); sets.setdefault(m["onto"], []).extend(L)
                    if name[0] != "@": c = carrier(name); e.rides = min(K[c], key=lambda q: np.linalg.norm(q.mid - L[0].mid)).name if c else None
    return E


# ---------------------------------------------------------------- ways out
def ways(E, K):
    """The plain way for everything: straight off the side it came from, screws turning as they rise. Then the few that need more."""
    U = {e.unit: e for e in E}; by = lambda kind, i=0: U[K[kind][i].name]
    for e in E:
        if e.rides: continue
        P = [q for f in E if f.onto == e.onto and f.n < e.n for q in f.pieces]; k = e.pieces[0].part
        if not P: continue                                                          # the first piece of a set or of the watch: everything else leaves it
        top, low = np.max([q.hi for q in P], 0), np.min([q.lo for q in P], 0); d, far = {"bridge side": ((0, 0, 1), top[2] - e.lo[2]), "dial side": ((0, 0, -1), e.hi[2] - low[2]), "crown side": ((1, 0, 0), top[0] - e.lo[0]), "plate side": ((-1, 0, 0), e.hi[0] - low[0])}.get(e.frm, ((0, 0, 1), 0))
        if e.frm == "the rim": a = e.pieces[0].place[3]; d = (math.cos(a), math.sin(a), 0); far = 1.2
        if e.frm == "the end of the spring": v = e.pieces[0].mid[:2] - BAR; v = v / np.linalg.norm(v); d = (v[0], v[1], 0); far = 1.
        d = np.array(d, float); far = max(far, 0) + 2.
        if re.match(r"screw_|case_screw|timing_screw|mean_time_screw", k) or e.unit == "crown_set":
            rise, p, hand = threaded(e, d); e.axis = (np.array(e.pieces[0].place[:3]) if e.frm == "the rim" else e.pieces[0].mid * (d == 0), d); e.out = [[*(d * rise), hand * 2 * PI * rise / p], [*(d * max(far - rise, 2)), 0.]]
        else: e.out = [[*(d * far), 0.]]
    special(U, K); return U


def special(U, K):
    """The ones that do not come straight out. Each was looked for in the solids first, then cut."""
    def way(unit, *out, u=(1, 0), lean=None, at=None, gives=(), note=""):
        """out: (how far along the level direction u, how far up, degrees). The tilt goes about a level line through the point at, across u or across lean, far side up."""
        unit = unit if unit in U else K[unit][0].name if unit in K else unit
        if unit not in U: MISSING.append(unit); return
        u = np.array(u, float) / np.linalg.norm(u); e = U[unit]; e.out = [[u[0] * s, u[1] * s, z, math.radians(a)] for s, z, a in out]; e.gives = list(gives); e.note = note
        if at is not None: l = u if lean is None else lean; e.axis = (np.array(at, float), np.array([l[1], -l[0], 0.]))
    of = lambda *kinds: [p for k in kinds for p in K.get(k, [])]; unit = lambda name: U[name].pieces if name in U else []; u = BAR / np.linalg.norm(BAR); g = BAL / np.linalg.norm(BAL); v = np.array([g[0] * COS - g[1] * SIN, g[0] * SIN + g[1] * COS]); s = (of("hairspring_stud")[0].mid[:2] - BAL)
    t = np.array(AT["third"]) - AT["fourth"]; t /= np.linalg.norm(t)
    way("fourth_set", (0, 9, 0), gives=[("third_set", unit("third_set"), [[0, 0, .35, 0.], [*(t * .22), 0, math.radians(-3)]], (np.array([*AT["third"], -2.]), np.array([t[1], -t[0], 0.])), "its leaves reach over the fourth wheel: lifted out of its jewel and leaned aside")])
    way("barrel_set", (0, .25, 0), (0, 0, .4), (.2, 0, 2.6), (.1, 0, .6), (.1, -.05, .5), (.4, -.05, 1.4), (.7, 0, 1), (.9, 0, 1.5), (1.1, .1, 1), (1.1, .12, 1.3), (.8, .13, .7), (.4, .1, 0), (0, 6, 0), u=u, at=[*(BAR - u * 8), -1.79], gives=[("centre_set", unit("centre_set"), [[0, 0, .15, 0.]], None, "lifted by its play, so that the barrel passes under it")], note="tilted, outer side up, and drawn out from under the centre wheel")
    way("pallet_bridge_set", (0, .92, 0), (2.3, 0, 0), (0, 4, 0), u=(0, -1), note="up off its pins, then out from under the centre wheel")
    own = {id(p) for p in unit("balance_set")} - {id(p) for p in of("hairspring_stud", "stud_glue")}
    way("cock_set", (0, .33, 0), (0, 0, 1), (1, 0, .7), (.6, 0, 1.3), (.3, 0, 1.5), (.6, 0, .5), (0, 5, 0), u=v, lean=g, at=[*(BAL - g * 6.9), 0], gives=[("balance_cock", [p for p in unit("cock_set") if id(p) not in own], [[0, 0, 1.3, 0.]], None, "the cock rises off its pins while the balance still stands in its jewel: the spring stretches")], note="the balance hangs on its spring and is led out from under the centre wheel")
    way("balance_set", (0, -4, 0), gives=[("hairspring_stud", of("hairspring_stud", "stud_glue"), [[*(s / np.linalg.norm(s) * .95), 0, 0.]], None, "unclipped sideways out of its holder; the end of the spring goes with it")])
    way("winding_pinion", (0, 6, 0), gives=[("sliding_pinion", of("sliding_pinion", "grease_ratchet_teeth"), [[-.35, 0, 0, 0.]], None, "pushed back until the teeth are free")])
    way("winding_stem", (12, 0, 0), gives=[("screw_setting_lever", of("screw_setting_lever"), [[0, 0, .5, 4 * PI]], (of("screw_setting_lever")[0].mid * [1, 1, 0], np.array([0, 0, 1.])), "two turns back"), ("setting_lever_set", of("screw_setting_lever") + unit("setting_lever_set"), [[0, 0, -.5, 0.]], None, "pressed down with its screw until the pin is out of the groove of the stem")])
    way("dial_set", (0, -4, 0), gives=[(k, of(k), [[0, 0, .075, PI]], (of(k)[0].mid * [1, 1, 0], np.array([0, 0, 1.])), "half a turn back: the flat on its head lets the foot go") for k in ("screw_dial_1", "screw_dial_2") if of(k)])
COS, SIN = math.cos(math.radians(30)), math.sin(math.radians(30))
PI = math.pi


def threaded(e, d):
    """How far a screw must rise before its thread lets go, its pitch, and the hand of the thread."""
    q = e.pieces[0]; k = q.part
    if e.unit == "crown_set": return 2.6, .25, 1
    if re.match(r"timing|mean", k): return 1.1, pitch(k), 1
    s = q.solid; n = abs(d).argmax(); L = (q.hi - q.lo)[n]; return L * .92, pitch(k), -1 if k == "screw_crown_wheel" else 1


# ---------------------------------------------------------------- the picture of the whole thing apart
def blow(E, K, tall=110.):
    """One shift for each piece. First version: the stack of events on each side, set pieces spread within their set."""
    side = lambda e: -1 if e.frm == "dial side" else 1; B = {}; off = {}
    def spread(onto, base):
        up = down = 0.
        first = True
        for e in [f for f in E if f.onto == onto and not f.rides]:
            t = np.max([p.hi[2] for p in e.pieces]) - np.min([p.lo[2] for p in e.pieces]); s = side(e); isset = not (len(e.pieces) == 1 and e.unit == e.pieces[0].name)
            if first: d = 0.; first = False
            elif s > 0: up += 1.; d = up
            else: down += 1.; d = -down
            off[e.unit] = base + d
            if isset: spread(e.unit, base + d)
            else: B[e.unit] = [0., 0., base + d]
    spread("movement", 0.); z = [p.mid[2] + B[p.name][2] for L in K.values() for p in L if p.name in B]; f = tall / (max(z) - min(z)); B = {k: [0., 0., v[2] * f] for k, v in B.items()}
    for e in E:
        if e.rides: B[e.unit] = list(B[e.rides])
    return B


# ---------------------------------------------------------------- the check
def soft(p): return p.meta["material"].lower().startswith(("oil", "grease", "moebius")) or p.part.startswith(LIQUID) or "_oil" in p.part or "grease" in p.part or "ink" in p.part.split("_")


def shift(T, turn=0., axis=None, before=None):
    """4 x 4: turned about the axis, then moved by T; before: what was done to the piece already."""
    M = np.eye(4)
    if turn: q, u = np.asarray(axis[0], float), np.asarray(axis[1], float); X = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]]); M[:3, :3] = np.eye(3) + math.sin(turn) * X + (1 - math.cos(turn)) * X @ X; M[:3, 3] = q - M[:3, :3] @ q
    M[:3, 3] += T; return M @ before if before is not None else M


def along(out, axis, reach):
    """The way in small steps: 4 x 4 at each stop. Fine at first, wider once the piece is well on its way. A screw looks the same after each part of a turn, so it needs fewer stops. reach: how far from the axis the unit goes, for the length of a tilt."""
    T, t, gone, G = np.zeros(3), 0., 0., []
    for dx, dy, dz, a in out:
        d = np.array([dx, dy, dz], float); L = np.linalg.norm(d); screw = abs(a) > 7; far = max(L, 0 if screw else abs(a) * reach); done = 0.
        while done < far - 1e-9:
            h = min(far, done + (.085 if screw else .03 if gone < .15 else .06 if gone < 2 else .15 if gone < 6 else .4)); gone += h - done; done = h; G.append(shift(T + d * done / far, t + a * done / far, axis))
        T, t = T + d, t + a
    return G


BLOCK = 5000                                    # triangles in one block
_cut = {}
def blocks(p):
    """A solid sawn into blocks [(solid, lo, hi)], so that a pin is cut against its own corner of the plate and not against all of it."""
    if p.name not in _cut:
        out, todo = [], [p.solid]
        while todo:
            q = todo.pop(); x = np.array(q.bounding_box()); d = x[3:] - x[:3]; i = int(d.argmax())
            if q.num_tri() <= BLOCK or d[i] < .4: out.append((q, x[:3], x[3:])); continue
            n = [0, 0, 0]; n[i] = 1; todo += [h for h in q.split_by_plane(n, (x[i] + x[i + 3]) / 2) if not h.is_empty()]
        _cut[p.name] = (out, np.array([o[1] for o in out]), np.array([o[2] for o in out]))
    return _cut[p.name]


def moved(lo, hi, M):
    """Boxes after a move (n x 3 each)."""
    c, h = (lo + hi) / 2, (hi - lo) / 2; c = c @ M[:3, :3].T + M[:3, 3]; h = h @ abs(M[:3, :3]).T; return c - h, c + h


def corner(o, Bm, lo, hi):
    """What of piece o, moved by Bm, stands inside one box: [(solid, lo, hi)]. Cutting against this little is what makes the check quick."""
    Q, ql, qh = blocks(o); out = []; (ql, qh) = moved(ql, qh, Bm) if Bm is not None else (ql, qh); c = Manifold.cube(tuple(hi - lo + .02)).translate(tuple(lo - .01))
    for j in np.flatnonzero((ql < hi).all(1) & (lo < qh).all(1)):
        q = Q[j][0].transform(Bm[:3]) if Bm is not None else Q[j][0]; q = q if (ql[j] > lo).all() and (qh[j] < hi).all() else q ^ c
        if not q.is_empty(): x = np.array(q.bounding_box()); out.append((q, x[:3], x[3:]))
    return out


def share(a, A, near):
    """mm3 that piece a, moved by A, shares with what corner() left of another, and where."""
    P, pl, ph = blocks(a); pl, ph = moved(pl, ph, A); v = 0.; where = None
    for q, l, h in near:
        for i in np.flatnonzero((pl < h).all(1) & (l < ph).all(1)):
            c = P[i][0].transform(A[:3]) ^ q; w = c.volume()
            if w > 1e-9: v += w; where = np.round(np.array(c.bounding_box()).reshape(2, 3).mean(0), 2).tolist()
    return v, where


FITS = [(r["a"], r["b"]) for r in json.load(open(R + "/cad/fits.json"))] + [("hour_hand_bush", "hour_wheel*"), ("minute_hand_bush", "cannon_pinion"), ("seconds_hand_tube", "fourth_pinion"), ("cannon_pinion", "centre_pinion")]
def fits(a, b): return any(fnmatch.fnmatch(a, p) and fnmatch.fnmatch(b, q) or fnmatch.fnmatch(b, p) and fnmatch.fnmatch(a, q) for p, q in FITS)
def bends(a, b): return next(((most, w) for p, q, most, w in BENDS if fnmatch.fnmatch(a, p) and fnmatch.fnmatch(b, q) or fnmatch.fnmatch(b, p) and fnmatch.fnmatch(a, q)), (0, None))


# Pairs that part only because metal gives, or that were joined by moving metal: a, b, the most mm3 they may share on the way, why. More than that is a clash after all.
RIVET = "riveted: a rim of the one was spread over the other"; OWN = "its end goes with the stud, the coils bend"
BENDS = [(a, b, .07, RIVET) for a, b in (("centre_wheel", "centre_pinion"), ("third_wheel", "third_pinion"), ("fourth_wheel", "fourth_pinion"), ("escape_wheel", "escape_pinion"), ("minute_wheel", "minute_pinion"), ("hour_wheel", "hour_wheel_tube"), ("balance_wheel", "balance_staff"), ("pallet_fork", "pallet_arbor"), ("setting_lever", "setting_lever_pin"), ("setting_lever", "setting_lever_click_pin"),
    ("hour_hand", "hour_hand_bush"), ("minute_hand", "minute_hand_bush"), ("seconds_hand", "seconds_hand_tube"), ("bridle_rivet_*", "mainspring"), ("bridle_rivet_*", "bridle"))] + [
    ("incabloc_spring_*", "shock_block_*", .008, "the lyre spring is squeezed to hook it in"), ("regulator_key", "regulator_pin_holder", .045, "snaps in: the two sides of the slot spring on its neck"), ("shock_block_upper", "regulator_index", .11, "the ring is split: it opens over the block and drops into its groove"),
    ("barrel_arbor", "mainspring", .045, "the hook leaves the eye when the arbor is turned back; the first coil opens"), ("barrel_cover", "barrel", .07, "snaps into its groove"), ("cannon_pinion", "centre_pinion", .01, "the pinched tube springs over the neck of the arbor"), ("hairspring_stud", "stud_holder", .002, "clips in: the fork of the holder opens"),
    ("hairspring", "hairspring_stud", .004, OWN), ("hairspring", "stud_glue", .004, OWN), ("screw_dial_*", "dial_foot", .0012, "the edge of the head climbs with the thread and presses its notch wider: the foot is copper")]


def test(e, E):
    """One event: [(piece, stands in the way, mm3, at mm of the way, where)], and the same for pairs that bend."""
    M = [p for p in e.pieces if not soft(p)]; O = [p for f in E if f.onto == e.onto and f.n < e.n for p in f.pieces if not soft(p)]; pose = {}; bad, bent, cuts = {}, {}, 0
    def run(M, O, out, axis):
        nonlocal cuts
        if not M or not O: return
        reach = max(np.linalg.norm(np.maximum(abs(p.lo - axis[0]), abs(p.hi - axis[0]))) for p in M) if axis is not None else 0; G = along(out, axis, reach); c = np.append(M[0].mid, 1)
        ol, oh = (np.array(x) for x in zip(*((v[0] for v in moved(o.lo[None], o.hi[None], pose[o.name])) if o.name in pose else (o.lo, o.hi) for o in O)))
        for m in M:
            A0 = pose.get(m.name, np.eye(4)); X = [moved(m.lo[None], m.hi[None], A) for A in [A0] + [g @ A0 for g in G]]; l, h = (np.concatenate(x) for x in zip(*X))
            for j in np.flatnonzero((l.min(0) < oh).all(1) & (ol < h.max(0)).all(1)):
                o = O[j]; at = np.flatnonzero((l < oh[j]).all(1) & (ol[j] < h).all(1))
                if not len(at): continue
                near = corner(o, pose.get(o.name), l[at].min(0), h[at].max(0)); free = LIMIT + (share(m, A0, near)[0] * 1.05 if fits(m.part, o.part) else 0.); worst = (0,)
                for i in at[at > 0]:
                    v, w = share(m, G[i - 1] @ A0, near); cuts += 1
                    if v > max(worst[0], free): worst = (v, round(float(np.linalg.norm((G[i - 1] @ c - c)[:3])), 2), w)
                if worst[0]: (bent if worst[0] < bends(m.part, o.part)[0] else bad)[(m.name, o.name)] = worst
    for u, L, o, a, w in e.gives:                                                    # first the others make room, then the unit goes
        G = [p for p in L if not soft(p)]; run(G, [p for p in O + M if p not in G], o, a); t = np.zeros(3); r = 0.
        for m in o: t = t + m[:3]; r += m[3]
        for p in G: pose[p.name] = shift(t, r, a, pose.get(p.name))
    run(M, O, e.out, e.axis); return e.n, [(*k, *v) for k, v in bad.items()], [(*k, *v) for k, v in bent.items()], cuts


def _one(n): t = time.process_time(); return test(next(e for e in ALL if e.n == n), ALL) + (time.process_time() - t,)
def key(e, E):
    h = hashlib.md5(json.dumps([[list(map(float, m)) for m in e.out], [[float(x) for x in v] for v in e.axis] if e.axis is not None else 0, [(u, [list(map(float, m)) for m in o]) for u, L, o, a, w in e.gives], BENDS, LIMIT, 1]).encode())
    for p in e.pieces: h.update(p.key)
    h.update(b"|"); [h.update(p.key) for f in E if f.onto == e.onto and f.n < e.n for p in f.pieces]; return h.hexdigest()


def check(E, K, of="", jobs=3):
    """All events that have a way, beside each other. What has not changed since the last time is not cut again: each result is written down as it comes, so a stopped run loses nothing."""
    global ALL; import multiprocessing as mp
    ALL = E; f = R + "/build/tmp/order_check.jsonl"; os.makedirs(os.path.dirname(f), exist_ok=True); old = dict(json.loads(l) for l in open(f)) if os.path.exists(f) else {}
    todo = [e for e in E if e.out and re.search(of, " ".join([e.unit, e.onto] + [p.part for p in e.pieces[:1]]))]; keys = {e.n: key(e, E) for e in todo}; got = {n: old[k] for n, k in keys.items() if k in old}; run = [e for e in todo if e.n not in got]
    if run:
        with mp.get_context("fork").Pool(jobs, maxtasksperchild=12) as pool, open(f, "a") as out:
            for n, bad, bent, cuts, t in pool.imap_unordered(_one, [e.n for e in sorted(run, key=lambda e: -sum(p.solid.num_tri() for p in e.pieces))]):
                got[n] = [bad, bent, cuts, round(t, 1)]; print(json.dumps([keys[n], got[n]]), file=out, flush=True)
                if t > 20 or "-v" in sys.argv: print(f"  {n} {E[n - 1].unit}: {cuts} cuts, {t:.1f} s of one core", flush=True)
    if not of: open(f, "w").writelines(json.dumps([keys[n], got[n]]) + "\n" for n in got)
    return got, len(run)


# ---------------------------------------------------------------- writing
ABOUT = {
 "events": "in the order of assembly, n = 1 first. Take the watch apart from the highest n down. unit: a piece (subsystem.part.index, the node name in the glb) or a set; pieces: every piece that moves in this event; onto: 'movement' or the set it joins, which then moves as one in a later event",
 "out": "the way OUT, from its place to free air: straight moves one after another, [dx, dy, dz, turn], mm and radians. dx dy dz and turn run together, evenly, inside one move. The turn goes about axis, right handed; the axis travels with the piece. Read backwards with the signs changed it is the way in",
 "axis": "[[x, y, z], [ux, uy, uz]]: a point on the axis with the watch assembled, and its direction. Only where something turns",
 "gives": "what moves first, one after the other, each with its own out and axis, added to where the one before left it. Pieces of the unit itself then go on with the unit from there; others only make room and go back after it",
 "rides": "oil, ink, shellac, solder, enamel: never taken off again. It has no way of its own and goes wherever the named piece goes",
 "pieces": "the same by piece: n and out of its own event; set: what it arrives with (null when it goes on by itself), and then the way of that set's event comes first when the watch is taken apart. blow: shift in mm in the picture of everything apart",
 "frame": "movement frame of crew/LAYOUT.md: z up out of the back, crown at +x, 12 o'clock at -y"}


def write(E, K, B, check=None):
    r = lambda v, k=4: [round(float(x), k) + 0. for x in v]; ev = []; joins = {e.unit: e for e in E}; P = {}
    for e in E:
        d = dict(n=e.n, step=e.step, unit=e.unit, onto=e.onto, pieces=[p.name for p in e.pieces], out=[r(m) for m in e.out])
        if e.axis is not None: d["axis"] = [r(e.axis[0]), r(e.axis[1])]
        if e.gives: d["gives"] = [dict(unit=u, pieces=[p.name for p in L], out=[r(m) for m in o], **({"axis": [r(a[0]), r(a[1])]} if a is not None else {}), why=w) for u, L, o, a, w in e.gives]
        if e.rides: d["rides"] = e.rides
        if e.note: d["note"] = e.note
        ev.append(d)
        if e.unit in {p.name for p in e.pieces}: P[e.unit] = dict(n=e.n, step=e.step, set=None if e.onto == "movement" else e.onto, out=d["out"], **({"axis": d["axis"]} if "axis" in d else {}), **({"rides": e.rides} if e.rides else {}), blow=r(B[e.unit], 2))
    json.dump(dict(about="Made by crew/order.py out of build.json and the solids of the crew; do not edit by hand.", how_to_read=ABOUT, check=check or "not yet", sets={e.unit: e.n for e in E if e.unit not in P}, events=ev, pieces=P), open(f"{OUT}/order.json.tmp", "w"), indent=1); os.replace(f"{OUT}/order.json.tmp", f"{OUT}/order.json")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--no-check", action="store_true"); ap.add_argument("--of", default=""); ap.add_argument("--jobs", type=int, default=3); ap.add_argument("-v", action="store_true"); a = ap.parse_args()
    t0 = time.time(); K = read(); E = events(K, json.load(open(R + "/build.json"))); ways(E, K); B = blow(E, K); write(E, K, B); n = sum(map(len, K.values())); print(f"{len(E)} events, {n} pieces, {len(K)} kinds, {time.time() - t0:.1f} s")
    if a.no_check: return 0
    got, ran = check(E, K, a.of, a.jobs); bad = [(n, *b) for n in sorted(got) for b in got[n][0]]; bent = [(n, *b) for n in sorted(got) for b in got[n][1]]; short = lambda q: q.split(".", 1)[1][:-2] if q.endswith(".0") else q.split(".", 1)[1]
    for n, p, q, v, s, w in bad: print(f"event {n}, step {E[n - 1].step}: {short(p)} sticks on {short(q)}, {v:.5f} mm3, {s} mm on its way, at {w}")
    for n, p, q, v, s, w in bent: print(f"  gives way: {short(p)} and {short(q)}, {v:.5f} mm3 at {s} mm: {bends(p.split('.')[1], q.split('.')[1])[1]}")
    alone = sum(1 for e in E if e.out); rides = sum(1 for e in E if e.rides); C_ = dict(limit_mm3=LIMIT, events_checked=len(got), events_with_a_way=alone, riding=rides, clashes=[dict(event=n, piece=p, on=q, mm3=round(v, 6), at_mm=s, where=w) for n, p, q, v, s, w in bad], gives_way=[dict(event=n, piece=p, on=q, mm3=round(v, 6), why=bends(p.split(".")[1], q.split(".")[1])[1]) for n, p, q, v, s, w in bent], cuts=sum(g[2] for g in got.values()))
    if not a.of: write(E, K, B, C_)
    print(f"{len(got)} of {alone} ways gone, {rides} pieces ride with others, {C_['cuts']} cuts, {ran} events cut anew: {len(bad)} clashes, {len(bent)} pairs that bend or were riveted. {time.time() - t0:.0f} s"); return bool(bad)


if __name__ == "__main__": sys.exit(main())
