#!/usr/bin/env python3
"""Put the whole machine together out of build/crew/ and say what does not fit. One line a fault, worst first.

    python crew/assemble.py                 everything; writes build/crew/assembly.json
    python crew/assemble.py --of train      only the faults that concern one builder

1. every piece is read as kit.save() left it and set in its place; pairs whose boxes touch are cut against each other
2. who touches whom (a gap under 0.02 mm counts): what cannot be reached from the main plate floats
3. parts that keep a measured id are held against the measured solid: volume, and how far the box moved
4. kinds, pieces, triangles
A measured part nobody has made yet is replaced by the measured solid, so that its neighbours can be judged already.
The files show the watch caught at one moment (crew/pose.py: a tooth on the entry stone). Wheel, lever and balance are cut once more against each other
at rest on the exit stone.

    python crew/assemble.py --turn          also: does it clear while it runs (some minutes the first time)

Every turning part is swept all the way round its arbor into a body of revolution, and that body is cut against everything that stands still and against
the sweeps of the others. Wheel, lever and balance go through one beat on each stone, 12 places each, at the angles the engine gives. The balance turns
from 30 to 330 degrees both ways past the lever on its banking. Wheels in mesh turn over one tooth in 8 steps.
Not looked at even then: hairspring and mainspring as they breathe, and the keyless work (crew/keyless_moves.py does that).
"""
import argparse, fnmatch, glob, hashlib, json, math, os, struct, subprocess, sys, time
import numpy as np, manifold3d as m3
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; from scipy.spatial import cKDTree
from manifold3d import Manifold, Mesh64
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from crew.kit import AT, AXIS, pose

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = R + "/build/crew"; KNOWN = R + "/build/tmp/crew_pairs.json"; MESH = R + "/build/tmp/crew_mesh"; USED = set()
AXIS = {g: AT[a] for g, a in AXIS.items()}                 # group -> its arbor
LEAST, SKIN, TOUCH, MOVED = 2e-5, .002, .02, .02      # mm3 of overlap that counts; mean depth under which it is two polygons standing for one round; mm that still touch; mm a measured part may move

# Wanted fits: who, whom, why, and the most it may be deep on average (mm). The first list is cad/fits.json, the fits of the measured machine.
WANTED = [(r["a"], r["b"], r["fit"], r["max_depth"] + .001) for r in json.load(open(R + "/cad/fits.json"))]
WANTED += [("hour_hand_bush", "hour_wheel*", "hand pressed on the pipe", .005), ("minute_hand_bush", "cannon_pinion", "hand pressed on the pinion", .005), ("seconds_hand_tube", "fourth_pinion", "hand pressed on the long pivot", .008),
           ("cannon_pinion", "centre_pinion", "pinched, so that the hands can be set", .005), ("oil_*", "*", "a drop wets what it touches", .008), ("pallet_fork", "main_plate", "the fork rests on its banking", .004), ("case_screw", "main_plate", "true thread in a true thread", .004), ("incabloc_spring_*", "jewel_balance_cap_*", "the lyre presses on the stone", .010)]

# Parts that differ from the measured solid on purpose: how far (mm), and the builder's reason. Farther than that is a fault again.
MEANT = {"hour_wheel": (1.36, "its pipe is a part of its own, hour_wheel_tube"), "minute_wheel": (.51, "its pinion is a part of its own"),
         "setting_lever": (.50, "its two pins are parts of their own"), "click_spring": (.63, "foot bent down into the bridge, end bent up to the click, ETA 2016 p14"), "balance_wheel": (.51, "smaller rim with timing screws; inertia solved for 63.00 again"), "regulator_key": (.37, "ETA 2016 p1 and p16"),
         "regulator_pin_1": (.37, "ETA 2016 p16"), "regulator_pin_2": (.37, "ETA 2016 p16"), "incabloc_spring_lower": (.20, "outline of ETA 2016 part 28-5"), "incabloc_spring_upper": (.20, "outline of ETA 2016 part 28-5"), "hairspring_stud": (.18, "ETA 2016 p1 and p16"), "barrel_arbor": (.17, "it has its hook"),
         "mainspring": (.16, "wound to its true turns, with eye and bridle"), "guard_pin": (.14, "nose computed from the safety roller"), "stud_holder": (.12, "ETA 2016 part 28-2"), "regulator_index": (.10, "ETA 2016 part 28-4"), "barrel_cover": (.04, "snap rim"), "collet": (.03, "four lobes, ETA 2016 p16"),
         "screw_dial_1": (.09, "longer, so that it bites the foot of the dial"), "screw_dial_2": (.09, "longer, so that it bites the foot of the dial"), "screw_crown_wheel": (.021, "longer, so that three turns of its thread hold"),
         "jewel_balance_hole_lower": (.03, "domed toward the cap, as it should be"), "jewel_balance_hole_upper": (.03, "domed toward the cap, as it should be")}


# ---------------------------------------------------------------- reading
def solid(v, t):
    try: s = Manifold(Mesh64(vert_properties=np.ascontiguousarray(v, float), tri_verts=np.ascontiguousarray(t.astype(np.uint64))))
    except Exception: return None                                                 # manifold3d 4 raises where 3 gave a status
    return s if s.status() == m3.Error.NoError and not s.is_empty() else None


def closed(v, t, key=None):
    """The file rounds to 1e-5 and splits a point at every material: points nearer than that to each other are one point again. (solid, net used)"""
    f = f"{MESH}/{key}.npz"
    if key and os.path.exists(f):
        with np.load(f) as z: s = solid(z["v"], z["t"]); tol = float(z["tol"])
        if s: USED.add(f); return s, tol
    if s := solid(v, t): return s, 0.
    whole = lambda q: q[(q[:, 0] != q[:, 1]) & (q[:, 1] != q[:, 2]) & (q[:, 0] != q[:, 2])]; got = None
    k = np.round(v / 1e-5).astype(np.int64); u, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); w, inv = v[first], inv.reshape(-1); q = whole(inv[t]); s = solid(w, q); tol = 1e-5
    if not s:                                                                     # neighbours fell on two sides of the rounding: join whatever lies within reach
        w, inv = np.unique(v, axis=0, return_inverse=True); inv = inv.reshape(-1); tree = cKDTree(w)
        for tol in (1.2e-5, 1.8e-5, 2.5e-5, 4e-5, 1e-4):
            p = tree.query_pairs(tol, output_type="ndarray"); n, l = connected_components(coo_matrix((np.ones(len(p), bool), (p[:, 0], p[:, 1])), shape=(len(w),) * 2), directed=False); c = np.zeros((n, 3)); c[l] = w; q = whole(l[inv][t])
            if len(q) and (s := solid(c, q)): w = c; break
    if not s: return None, 0
    if key: os.makedirs(MESH, exist_ok=True); np.savez(f, v=w, t=q.astype(np.uint32), tol=tol); USED.add(f)
    return s, tol


def read_glb(path):
    """{part: (points, triangles)} in the movement frame, and [(node name, part, x, y, z, angle, moves)]."""
    b = open(path, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; g = json.loads(b[20:20 + n]); o = 28 + n; A, B = g["accessors"], g["bufferViews"]
    def arr(i): a = A[i]; w = 3 if a["type"] == "VEC3" else 1; q = np.frombuffer(b, "<f4" if a["componentType"] == 5126 else "<u4", a["count"] * w, o + B[a["bufferView"]]["byteOffset"]); return q.reshape(-1, 3)
    parts = {}
    for m in g["meshes"]:
        V, T, k = [], [], 0
        for p in m["primitives"]: v = arr(p["attributes"]["POSITION"]).astype(float); V.append(np.c_[v[:, 0], -v[:, 2], v[:, 1]]); T.append(arr(p["indices"]).astype(np.int64) + k); k += len(v)
        parts[m["name"]] = (np.concatenate(V), np.concatenate(T))
    N = []
    for d in g["nodes"]: t, q = d.get("translation", (0, 0, 0)), d.get("rotation", (0, 0, 0, 1)); N.append((d["name"], g["meshes"][d["mesh"]]["name"], t[0], -t[2], t[1], 2 * math.atan2(q[1], q[3]), d["extras"].get("moves", "fixed")))
    return parts, N


def read(s):
    """What kit.save() wrote: the exact solids of the .npz, or the picture file where there is none as new."""
    f, g = f"{OUT}/{s}.npz", f"{OUT}/{s}.glb"
    if not os.path.exists(f) or os.path.getmtime(f) < os.path.getmtime(g) - 5: return read_glb(g)
    with np.load(f) as z: D = {k: z[k] for k in z.files if not k.endswith(".m")}
    J = json.load(open(f"{OUT}/{s}.json"))["parts"]; names = [k[:-2] for k in D if k.endswith(".v")]
    return {p: (D[p + ".v"].astype(float), D[p + ".t"].astype(np.int64)) for p in names}, [(f"{s}.{p}.{j}", p, *map(float, q), J[p]["moves"]) for p in names for j, q in enumerate(D[p + ".at"])]


class Piece:
    def __init__(self, name, part, owner, solid, key, moves, islands): self.name, self.part, self.owner, self.solid, self.key, self.moves, self.islands = name, part, owner, solid, key, moves, islands; self.box = np.array(solid.bounding_box())
    def drawn(self):
        """Back at the drawn zero of its group."""
        return about(self.solid, -pose(self.moves), AXIS[self.moves]) if self.moves in AXIS else self.solid
    def turned(self, tag, a, c): return Piece(f"{self.name}@{tag}", self.part, self.owner, about(self.solid, a, c), f"{self.key}@{a:.7f}", self.moves, None)


def about(s, a, c): return s.translate((-c[0], -c[1], 0)).rotate((0, 0, math.degrees(a))).translate((c[0], c[1], 0))
def place(s, x, y, z, a): return (s.rotate((0, 0, math.degrees(a))) if a else s).translate((x, y, z)) if a or x or y or z else s


# ---------------------------------------------------------------- pairs
def near(B, C, gap=0.):
    """Index pairs of boxes that come within gap."""
    out = []
    for i, b in enumerate(B): k = np.flatnonzero((b[:3] < C[:, 3:] + gap).all(1) & (C[:, :3] < b[3:] + gap).all(1)); out += [(i, int(j)) for j in k]
    return out


class Known:
    """Results by the two solids and their places, so that a round costs only what changed."""
    def __init__(self):
        try: self.old = json.load(open(KNOWN))
        except (OSError, ValueError): self.old = {}
        self.new = {}
    def of(self, kind, a, b, make):
        k = hashlib.md5(f"{kind} {'|'.join(sorted((a, b)))}".encode()).hexdigest()[:20]
        if k not in self.new: self.new[k] = self.old[k] if k in self.old else make()
        return self.new[k]
    def save(self): os.makedirs(os.path.dirname(KNOWN), exist_ok=True); json.dump({**self.old, **self.new} if len(self.old) < 40000 else self.new, open(KNOWN + ".tmp", "w")); os.replace(KNOWN + ".tmp", KNOWN)


_tiles = {}
def tiles(s, key, most=12000):
    """A big solid sawn into blocks, [(solid, box)]: a pin is then cut against its own corner of the plate and not against all of it."""
    if key in _tiles: return _tiles[key]
    out, todo = [], [s]
    while todo:
        q = todo.pop(); x = q.bounding_box(); d = [x[i + 3] - x[i] for i in range(3)]; i = int(np.argmax(d))
        if q.num_tri() <= most or d[i] < .5: out.append((q, np.array(x))); continue
        n = [0, 0, 0]; n[i] = 1; todo += [h for h in q.split_by_plane(n, (x[i] + x[i + 3]) / 2) if not h.is_empty()]
    _tiles[key] = out; return out


def corners(s, ks, t, kt, gap=0.):
    """The blocks of two solids that come near each other."""
    S, T = tiles(s, ks), tiles(t, kt); return [(S[i][0], T[j][0]) for i, j in near(np.array([x for _, x in S]), np.array([x for _, x in T]), gap)]


def gap(s, ks, t, kt, reach):
    d = reach
    for p, q in corners(s, ks, t, kt, reach):
        d = min(d, float(p.min_gap(q, reach)))
        if d <= 0: break
    return d


def cut(a, b):
    """Volume two solids share, how deep on average the biggest lump is (a thin skin has volume = depth x area / 2), and where."""
    L = [q for q in (x ^ y for x, y in corners(a.solid, a.key, b.solid, b.key)) if q.volume() > 0]; v = sum(q.volume() for q in L)
    if v < LEAST: return [v, 0, None]
    w = max((q for c in L for q in c.decompose()), key=lambda q: q.volume()); x = w.bounding_box(); return [v, 2 * w.volume() / max(w.surface_area(), 1e-12), [round((x[i] + x[i + 3]) / 2, 2) for i in range(3)]]


def wanted(a, b):
    for p, q, why, deep in WANTED:
        if (fnmatch.fnmatch(a, p) and fnmatch.fnmatch(b, q)) or (fnmatch.fnmatch(b, p) and fnmatch.fnmatch(a, q)): return why, deep


# ---------------------------------------------------------------- while it runs
ARBOR = dict(centre="centre", third="third", fourth="fourth", escape="escape", balance="balance", barrel="barrel", winding="barrel", crown_wheel="crown_wheel", motion_cannon="centre", motion_hour="centre", motion_minute="minute_wheel", setting_wheel_1="setting_wheel_1", setting_wheel_2="setting_wheel_2")
MESH_ = [("barrel", "centre", "barrel_teeth", "centre_pinion"), ("centre", "third", "centre_wheel", "third_pinion"), ("third", "fourth", "third_wheel", "fourth_pinion"), ("fourth", "escape", "fourth_wheel", "escape_pinion"),
         ("motion_cannon", "motion_minute", "cannon_pinion", "minute_wheel"), ("motion_minute", "motion_hour", "minute_pinion", "hour_wheel"), ("setting_wheel_1", "setting_wheel_2", "setting_wheel_1", "setting_wheel_2"), ("setting_wheel_2", "motion_minute", "setting_wheel_2", "minute_wheel"), ("crown_wheel", "winding", "crown_wheel", "ratchet_wheel")]
# pairs that work on each other and so must not be swept: meshes, springs with what they are hooked to, click and ratchet, the escapement (it goes through its beat instead)
WORK = {frozenset(m[:2]) for m in MESH_} | {frozenset(p) for p in (("crown_wheel", "winding_pinion"), ("setting_wheel_1", "sliding_pinion"), ("winding", "click"), ("winding", "click_spring"), ("winding", "mainspring"), ("barrel", "mainspring"), ("balance", "hairspring"), ("escape", "lever"), ("balance", "lever"))}
WET = ("oil_", "grease", "cannon_grease")
BEATS = """import fs from 'node:fs'; import { createEngine } from './engine/engine.js'; const r = f => JSON.parse(fs.readFileSync('build/' + f));
const s = createEngine(r('params.json'), r('geometry.json'), { gravity: [0, 0, 9.80665], set: { trainRipple: false } }); s.settle(); s.events.length = 0; const out = [], half = 0.5 / s.settings.freq;
while (!s.events.some(e => e.kind === 'jewel_strikes_notch')) s.step(1e-4); const t = s.events.filter(e => e.kind === 'jewel_strikes_notch').pop().t;
for (const n of [1, 2]) { s.step(t + n * half - 0.001 - s.state.t); const rows = []; for (let i = 0; i < 1400; i++) { const q = s.state; rows.push([q.t, q.theta, q.phi, q.psi]); s.step(1e-5); } out.push({ stone: rows[0][2] < 0 ? 'exit' : 'entry', rows }); } console.log(JSON.stringify(out));"""


def beats(n=12):
    """[(stone, [(theta, phi, psi)] in n places along the way of lever and wheel)] for two beats of the engine."""
    k = hashlib.md5(b"".join(open(f"{R}/{f}", "rb").read() for f in ("build/params.json", "build/geometry.json", "engine/engine.js")) + BEATS.encode()).hexdigest()[:16]; f = f"{R}/build/tmp/beats_{k}.json"
    if not os.path.exists(f): t = subprocess.run(["node", "--input-type=module", "-e", BEATS], cwd=R, capture_output=True, text=True, check=True).stdout; json.loads(t); open(f, "w").write(t)
    out = []
    for b in json.load(open(f)):
        q = np.array(b["rows"])[:, 1:]; way = np.r_[0, np.cumsum(np.abs(np.diff(q[:, 1])) / .218 + np.abs(np.diff(q[:, 2])) / .21)]; out.append((b["stone"], q[np.searchsorted(way, np.linspace(0, way[-1], n)).clip(0, len(q) - 1)]))
    return out


def profile(p, dz=.01, less=.006):
    """Half section, as [outer, holes...] point lists, of the body a piece fills when it turns all the way round its arbor, less a skin for the steps it is built of. In every slice each connected patch fills one ring."""
    from shapely.geometry import Point, Polygon, box; from shapely.geometry.polygon import orient; from shapely.ops import unary_union
    x, y = AT[ARBOR[p.moves]]; s = p.solid.translate((-x, -y, 0)); b = s.bounding_box(); n = max(3, math.ceil((b[5] - b[2]) / dz)); e = (b[5] - b[2]) / n; O = Point(0, 0); B = []
    for i in range(n):
        q = Polygon()
        for c in s.slice(b[2] + (i + .5) * e).to_polygons():
            if len(c) > 2: q = q.symmetric_difference(Polygon(c).buffer(0))
        for g in getattr(q, "geoms", [q]):
            if g.area > 1e-8: B.append(box(0 if g.contains(O) else g.distance(O), b[2] + i * e, float(np.hypot(*np.array(g.exterior.coords).T).max()), b[2] + (i + 1) * e))
    q = unary_union(B).simplify(.002).buffer(-less, join_style="mitre"); return [[np.round(np.array(r.coords)[:-1], 6).tolist() for r in (g.exterior, *g.interiors)] for g in map(orient, getattr(q, "geoms", [q])) if not g.is_empty and g.area > 1e-6]


def sweep(p, K):
    out = Manifold()
    for g in K.of("profile", p.key, "", lambda: profile(p)): out += m3.CrossSection([np.array(r) for r in g]).revolve(360)
    x, y = AT[ARBOR[p.moves]]; return out.translate((x, y, 0))


def turning(ps, K, say):
    """Overlaps that only show while the watch runs."""
    dry = [p for p in ps if not p.part.startswith(WET)]; n = lambda p: p.part + (f" #{p.name.split('.')[-1].split('@')[0]}" if not p.name.split("@")[0].endswith(".0") else ""); size = 0
    def look(p, q, when, most=SKIN, tell=True):
        nonlocal size
        if (p.box[:3] >= q.box[3:]).any() or (q.box[:3] >= p.box[3:]).any() or p.solid.is_empty() or q.solid.is_empty(): return 0.
        size += 1; v, deep, where = K.of("cut", p.key, q.key, lambda: cut(p, q)); w = wanted(p.part, q.part); most = max(most, w[1] if w else 0)
        if v <= LEAST or deep <= most: return 0.
        if tell: say(10 + min(v, 50), [p.owner, q.owner], f"{when}: {n(p)} runs into {n(q)}, {v:.5f} mm3, about {deep:.3f} deep at {where}", kind="turning", a=p.name, b=q.name, mm3=round(v, 6), deep_mm=round(deep, 4), at=where)
        return deep
    # 1. all the way round
    S = []
    for p in dry:
        if p.moves in ARBOR: c = object.__new__(Piece); c.__dict__.update(p.__dict__); c.solid = sweep(p, K); c.of = p.name; c.key = f"sweep {p.key}"; c.box = np.array(c.solid.bounding_box()) if not c.solid.is_empty() else np.zeros(6); S.append(c)
    still = [p for p in dry if p.moves not in ARBOR and p.moves != "lever"]; free = lambda a, b: a != b and frozenset((a, b)) not in WORK
    for i, p in enumerate(S):
        for q in still:
            if free(p.moves, q.moves): look(p, q, "turned all the way round")
        for q in S[:i]:
            if free(p.moves, q.moves): look(p, q, "both turned all the way round")
    # 2. one beat on each stone, then the balance past the lever at rest
    bank = math.radians(json.load(open(R + "/build/geometry.json"))["escapement"]["angles_deg"]["bank"]); Z = {q.of: q for q in S}; hits = lambda p, q: not p.solid.is_empty() and near([p.box], np.array([q.box])) and K.of("cut", p.key, q.key, lambda: cut(p, q))[0] > 0
    L0 = [p for p in dry if p.moves == "lever"]; ways = [p.turned(t, a * bank - pose("lever"), AXIS["lever"]) for t, a in (("low", -1.05), ("mid", 0), ("high", 1.05)) for p in L0]      # only what can meet the lever at all goes through the steps
    E = {"lever": L0} | {g: [p for p in dry if p.moves == g and any(hits(Z[p.name], q) for q in ways)] for g in ("escape", "balance")}; put = lambda g, a, tag: [p.turned(tag, a - pose(g), AXIS[g]) for p in E[g]]
    for stone, way in beats():
        for i, (th, ph, ps_) in enumerate(way, 1):
            t = f"{stone}{i}"; when = f"beat on the {stone} stone, place {i} of {len(way)} (balance {math.degrees(th):+.1f}, lever {math.degrees(ph):+.2f} degrees)"; W, L, B = put("escape", ps_, t), put("lever", ph, t), put("balance", th, t)
            for p in L:
                for q in [*W, *B, *still]: look(p, q, when, .004)                # they push each other here: two polygons may share 0.004
    for a in np.radians(np.r_[np.linspace(-330, -30, 12), np.linspace(30, 330, 12)]):
        L, B = put("lever", -bank if a > 0 else bank, "bank"), put("balance", a, f"{math.degrees(a):.1f}")
        for p in L:
            for q in B: look(p, q, f"balance at {math.degrees(a):+.0f} degrees, lever on its banking")
    # 3. meshes over one tooth: the driven wheel may give way inside its backlash, as it does in the watch
    G = json.load(open(R + "/build/geometry.json"))["layout"]["gears"]; need = {}
    def crop(p, c, w=1.6):                                                        # the corner where the teeth meet; the rest was swept above
        q = object.__new__(Piece); q.__dict__.update(p.__dict__); q.solid = p.solid ^ Manifold.cube((2 * w, 2 * w, 20), True).translate((*c, 0)); q.key = f"{p.key} crop {c[0]:.5f} {c[1]:.5f}"; q.box = np.array(q.solid.bounding_box()) if not q.solid.is_empty() else np.zeros(6); return q
    for ga, gb, ta, tb in MESH_:
        ca, cb = AT[ARBOR[ga]], AT[ARBOR[gb]]; za, zb = G[ta]["z"], G[tb]["z"]; r = G[tb]["pitch_r"]; c = [ca[i] + (cb[i] - ca[i]) * za / (za + zb) for i in (0, 1)]
        P, Q = ([q for p in dry if p.moves == g and not (q := crop(p, c)).solid.is_empty()] for g in (ga, gb)); key = f"{ta} on {tb}"; need[key] = 0.
        for i in range(8):
            a = 2 * math.pi / za * i / 8; A = [p.turned("t", a, ca) for p in P]
            for off in (0, .004, -.004, .008, -.008, .014, -.014, .022, -.022, .032, -.032, None):
                B = [q.turned("t", -a * za / zb + (off or 0) / r, cb) for q in Q]; hit = [look(p, q, f"{key}, step {i} of 8 over one tooth", .003, tell=off is None) for p in A for q in B]
                if off is None or not any(hit): break
            if off is not None: need[key] = max(need[key], abs(off))
        if not P or not Q: need[key] = "no teeth found"
    return size, need


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--of", default=""); ap.add_argument("--turn", action="store_true", help="also look whether it clears while it runs"); ap.add_argument("--ref-only", action="store_true", help="put the measured solids together, to test this file"); ap.add_argument("-n", type=int, default=60, help="lines to print"); a = ap.parse_args(); t0 = time.time()
    lay = json.load(open(R + "/crew/layout.json")); geo = json.load(open(R + "/build/geometry.json")); own, ref = lay["own"], lay["parts"]; words = {r["moves"] for r in ref.values()}; K = Known(); ps, faults, count, moved, made, vol, loose = [], [], {}, [], {}, {}, []
    refv = {k: v["volume"] for k, v in json.load(open(R + "/crew/ref/ref.json"))["parts"].items()}; say = lambda size, who, what, **kw: faults.append(dict(size=size, who=sorted(set(who)), what=what, **kw))
    for f in [] if a.ref_only else sorted(glob.glob(OUT + "/*.glb")):
        s = os.path.basename(f)[:-4]
        if s not in own: continue                                                 # trial files
        try: parts, nodes = read(s)
        except Exception as e: say(99, [s], f"{s} cannot be read ({type(e).__name__}); written while I looked?", kind="file"); continue
        count[s] = dict(kinds=len(parts), pieces=len(nodes), triangles=int(sum(len(t) for _, t in parts.values())), triangles_set=int(sum(len(parts[n[1]][1]) for n in nodes))); solids = {}
        for p, (v, t) in parts.items():
            h = hashlib.md5(v.tobytes() + t.tobytes()).hexdigest()[:16]; q, tol = closed(v, t, h)
            if tol > 5e-5: loose.append(f"{p} {tol:g}")
            if q is None: say(90, [s], f"{p} does not close: no solid", kind="open", a=p); continue
            if q.volume() <= 0: say(90, [s], f"{p} is inside out", kind="open", a=p); continue
            solids[p] = (q, h, q.decompose())
            if p in made and p in ref: say(80, [s, made[p]], f"{p} is made twice, by {made[p]} and {s}", kind="twice", a=p)
            made.setdefault(p, s)
        for name, p, x, y, z, g, mv in nodes:
            if p not in solids: continue
            q, h, isl = solids[p]; ps.append(Piece(name, p, s, place(q, x, y, z, g), f"{h} {x:.6f} {y:.6f} {z:.6f} {g:.7f}", mv, [place(i, x, y, z, g) for i in isl] if len(isl) > 1 else None))
            if mv not in words and s != "bench": say(.5, [s], f"{p}: turns with '{mv}', no such word in LAYOUT.md", kind="word", a=p)
    stand = [i for i in ref if i not in made]; Z = np.load(R + "/crew/ref/ref.npz") if stand else None; t1 = time.time()
    for i in stand:
        q, tol = closed(Z[i + ".v"].astype(float), Z[i + ".t"].astype(np.int64), "ref_" + i)
        if q is None: say(1, [ref[i]["owner"]], f"measured solid of {i} does not close; it is missing until you make it", kind="open", a=i); continue
        mv = ref[i]["moves"]; g = pose(mv) if mv in AXIS else 0.; ps.append(Piece(f"ref.{i}.0", i, ref[i]["owner"], about(q, g, AXIS[mv]) if g else q, f"ref {i} {hashlib.md5(Z[i + '.v'].tobytes()).hexdigest()[:12]} {g:.7f}", mv, None))
    if not ps: sys.exit("nothing in build/crew yet")
    # 3. against the measured solids
    for i in ref:
        L = [p for p in ps if p.part == i and not p.name.startswith("ref.")]
        if not L: continue
        D = np.array([p.drawn().bounding_box() for p in L]); b = np.r_[D[:, :3].min(0), D[:, 3:].max(0)]; d = b - np.r_[ref[i]["lo"], ref[i]["hi"]]; k = int(np.abs(d).argmax()); v = sum(p.solid.volume() for p in L); vol[i] = dict(volume_percent=round(100 * (v / refv[i] - 1), 2), box_mm=round(float(d[k]), 4), side=["x low", "y low", "z low", "x high", "y high", "z high"][k])
        if i in MEANT: vol[i]["meant"] = MEANT[i][1]
        if abs(d[k]) > max(MOVED, MEANT.get(i, (0,))[0]): say(float(abs(d[k])) * 10, [L[0].owner], f"{i}: {vol[i]['side']} is {d[k]:+.3f} mm from the measured part (volume {vol[i]['volume_percent']:+.1f} %)", kind="moved", a=i, mm=round(float(d[k]), 4))
    # 1. overlaps
    B = np.array([p.box for p in ps]); pairs = [(ps[i], ps[j]) for i, j in near(B, B) if i < j]; g = geo["escapement"]; esc = dict(escape=g["stones"]["exit"]["psi_rest_bank"], lever=-math.radians(g["angles_deg"]["bank"]), balance=1.5)
    T = [p.turned("exit", esc[p.moves] - pose(p.moves), AXIS[p.moves]) for p in ps if p.moves in esc and not p.part.startswith("oil_")]; fx = [p for p in ps if p.moves not in esc]
    if T:
        BT = np.array([p.box for p in T]); pairs += [(T[i], T[j]) for i, j in near(BT, BT) if i < j and T[i].moves != T[j].moves]; L = [p for p in T if p.moves == "lever"]
        if L and fx: pairs += [(L[i], fx[j]) for i, j in near(np.array([p.box for p in L]), np.array([p.box for p in fx]))]
    fits, skins, joined = [], [], set()
    for p, q in pairs:
        v, deep, where = K.of("cut", p.key, q.key, lambda: cut(p, q))
        if v > 0: joined.add((p.name.split("@")[0], q.name.split("@")[0]))
        if v <= LEAST: continue
        w = wanted(p.part, q.part); row = dict(a=p.name, b=q.name, mm3=round(v, 6), deep_mm=round(deep, 4), at=where)
        if w and deep <= w[1]: fits.append(dict(row, fit=w[0])); continue
        if deep < SKIN: skins.append(row); continue
        alone = p.name.startswith("ref.") and q.name.startswith("ref.")
        if alone and not a.ref_only: continue
        n = lambda p: p.part + (f" #{p.name.split('.')[-1].split('@')[0]}" if not p.name.split("@")[0].endswith(".0") else "") + (f" ({p.owner}'s, measured solid)" if p.name.startswith("ref.") else "") + (f" at rest on the {p.name.split('@')[1]} stone" if "@" in p.name else "")
        say(10 + min(v, 50), [x.owner for x in (p, q) if not x.name.startswith("ref.")] or [p.owner, q.owner], f"{n(p)} runs into {n(q)}: {v:.5f} mm3, about {deep:.3f} deep at {where}" + (f"; {w[0]}, but that may be {w[1]:.3f} deep at most" if w else ""), kind="overlap", **row)
    t2 = time.time()
    # 2. floating
    N = [(p, i, s, f"{p.key} i{i}") for p in ps for i, s in enumerate(p.islands or [p.solid])]; up = list(range(len(N))); at = {}
    def root(i):
        while up[i] != i: up[i] = up[up[i]]; i = up[i]
        return i
    for k, (p, i, s, _) in enumerate(N): at.setdefault(p.name, []).append(k)
    BN = np.array([s.bounding_box() for _, _, s, _ in N]); cand = [(i, j) for i, j in near(BN, BN, TOUCH) if i < j]
    single = lambda i: N[i][0].islands is None
    cand.sort(key=lambda c: (not (single(c[0]) and single(c[1]) and ((N[c[0]][0].name, N[c[1]][0].name) in joined or (N[c[1]][0].name, N[c[0]][0].name) in joined)), N[c[0]][2].num_tri() + N[c[1]][2].num_tri()))
    for i, j in cand:
        if root(i) == root(j): continue
        sure = single(i) and single(j) and ((N[i][0].name, N[j][0].name) in joined or (N[j][0].name, N[i][0].name) in joined)
        if sure or K.of("gap", N[i][3], N[j][3], lambda: gap(N[i][2], N[i][3], N[j][2], N[j][3], .1)) < TOUCH: up[root(i)] = root(j)
    base = next((root(k) for k, n in enumerate(N) if n[0].part == "main_plate"), None); isl = {}
    for k in range(len(N)): isl.setdefault(root(k), []).append(k)
    apart = []
    for r, L in isl.items():
        if r == base: continue
        who = sorted({N[k][0].owner for k in L}); names = sorted({N[k][0].part for k in L})
        if who == ["bench"] and len(L) == max(len(q) for q in isl.values() if all(N[k][0].owner == "bench" for k in q)) > 5: apart.append(names); continue      # the bench itself may stand apart from the watch
        box = np.r_[BN[L][:, :3].min(0), BN[L][:, 3:].max(0)]; O = [k for k in range(len(N)) if root(k) != r]; best = (9., None)
        for i, j in near(np.array([BN[k] for k in L]), BN[O], .3)[:400]:
            d = K.of("far", N[L[i]][3], N[O[j]][3], lambda: gap(N[L[i]][2], N[L[i]][3], N[O[j]][2], N[O[j]][3], .3))
            if d < best[0] and d < .3: best = (d, N[O[j]][0].part)
        if all(N[k][0].name.startswith("ref.") for k in L) and not a.ref_only: continue
        what = names[0] + (f", island {N[L[0]][1]} of it" if N[L[0]][0].islands and len(L) < len(N[L[0]][0].islands) else "") + (f" and {len(names) - 1} more ({', '.join(names[1:5])})" if len(names) > 1 else "")
        say(5 + len(L) * .01, who, f"{what} floats: " + (f"nearest is {best[1]}, {best[0]:.3f} mm away" if best[1] else "nothing within 0.3 mm") + f", {sum(N[k][2].volume() for k in L):.4f} mm3 at {[round(float(v), 2) for v in (box[:3] + box[3:]) / 2]}", kind="floating", a=names[0], n=len(L), gap_mm=round(best[0], 4) if best[1] else None)
    ran = None
    if a.turn: t3 = time.time(); ran = turning(ps, K, say); print(f"turning: {ran[0]} cuts in {time.time() - t3:.0f} s; meshes over one tooth, how much the driven wheel had to give way (mm at the pitch circle):", ", ".join(f"{k} {v}" for k, v in ran[1].items()))
    K.save(); [os.remove(f) for f in glob.glob(MESH + '/*.npz') if f not in USED and time.time() - os.path.getmtime(f) > 3600]
    # one line where the same thing happens many times
    seen, F = {}, []
    for f in sorted(faults, key=lambda f: -f["size"]):
        k = (f["kind"], tuple(sorted((str(f.get("a", "")).split("@")[0].rsplit(".", 1)[0], str(f.get("b", "")).split("@")[0].rsplit(".", 1)[0]))) if f["kind"] in ("overlap", "turning") else f.get("a"), tuple(f["who"]))
        if k in seen: seen[k]["times"] += 1
        else: seen[k] = f; f["times"] = 1; F.append(f)
    late = [s for s in own if s not in count]; lack = {s: [i for i in L if i not in made] for s, L in own.items() if s in count}; lack = {s: L for s, L in lack.items() if L}
    for s, c in count.items(): c["faults"] = sum(s in f["who"] for f in F)
    tot = {k: sum(c[k] for c in count.values()) for k in ("kinds", "pieces", "triangles", "triangles_set")} | dict(faults=len(F), measured_made=len(ref) - len(stand), measured=len(ref))
    os.makedirs(OUT, exist_ok=True); json.dump(dict(about="made by crew/assemble.py; mm, mm3. triangles: in the files. triangles_set: with every piece in its place", total=tot, subsystems=count, not_delivered=late, measured_parts_missing=lack, faults=F, wanted_fits=fits, two_polygons_for_one_round=skins, against_measured=vol, bench_groups=apart, turning=ran and dict(cuts=ran[0], give_way_mm=ran[1])), open(OUT + "/assembly.json", "w"), indent=1)
    show = [f for f in F if not a.of or a.of in f["who"]]
    for f in show[:a.n]: print(f"{'+'.join(f['who']):22s} {f['what']}" + (f"  (and {f['times'] - 1} more like it)" if f["times"] > 1 else ""))
    if len(show) > a.n: print(f"... and {len(show) - a.n} more in build/crew/assembly.json")
    for s, L in lack.items(): print(f"{s:22s} has not made {', '.join(L)}; measured solids stand in")
    if loose: print("closed only with a wider net (mm):", ", ".join(loose))
    if late: print("not delivered:", ", ".join(late))
    print("  ".join(f"{s} {c['kinds']}/{c['pieces']}/{c['triangles'] // 1000}k" for s, c in count.items()))
    print(f"{len(count)} of {len(own)} subsystems, {tot['kinds']} kinds, {tot['pieces']} pieces, {tot['triangles']} triangles. {len(pairs)} pairs cut, {len(fits)} wanted fits, {len(skins)} skins under {SKIN}, {len(F)} faults" + (": " if F else "") + ", ".join(f"{n} {k}" for k in ("overlap", "turning", "floating", "moved", "open", "twice", "word", "file") if (n := sum(f["kind"] == k for f in F))) + f". {time.time() - t0:.0f} s (reading {t1 - t0:.0f}, cutting {t2 - t1:.0f}, touching {time.time() - t2:.0f})")
    return bool(F)


if __name__ == "__main__": sys.exit(main())
