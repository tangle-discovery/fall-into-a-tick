"""Can the watch be put together in the order build.json gives? python tests/build_order.py [--why]
Four questions, answered on the solids of the whole machine (build/crew/*.npz):
  1. every part of parts.csv is put in once and once only, and nothing else;
  2. waits_for points at real steps and has no loop;
  3. nothing goes in under a part that is already there. Each part is lowered along its own way in, seen as a height map of square cells: where a part already in
     place stands higher than the underside of the new one, the way is blocked. Two parts on one spot make a pair, and the one that must go first has to be among
     the steps the other waits for, so any order that respects waits_for can be built, not just the one printed;
  4. crew/order.py took this very list apart, piece by piece along its real way, and nothing stuck. That is the exact test; this one is the quick look at every other order.
A part that has to slide in sideways under another is named in the step, `slides_under`, with its reason. Pairs that snap or are riveted are named in crew/order.py. What this cannot see: hands, tools, springs under load."""
import csv, json, sys, pathlib
import numba, numpy as np
R = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R))
from crew import order
CELL, DEEP, AREA, THREAD = 0.08, 0.03, 0.20, 0.55      # mm, mm, mm2, mm2. Press fits overlap by a few hundredths at an edge and threads by their depth; that is not a wall
FROM = {"bridge side": (2, 1), "dial side": (2, -1), "crown side": (0, 1), "plate side": (0, -1)}      # axis of the movement frame, and which end the part comes from. In from the rim or at the end of the spring: crew/order.py alone looks at those
kept = {}; K = order.read()
def none(p): return p not in K or order.carrier(p) or order.soft(K[p][0])                             # oil, ink and glue stop nothing and come along with their carrier

@numba.njit(cache=True)
def fill(P, H, lo, hi):
    """Lowest and highest metal over each cell, from the triangles."""
    for k in range(len(P)):
        ax, ay = P[k, 0]; bx, by = P[k, 1, 0] - ax, P[k, 1, 1] - ay; cx, cy = P[k, 2, 0] - ax, P[k, 2, 1] - ay; D = bx * cy - by * cx
        if abs(D) < 1e-9: continue
        for i in range(int(np.ceil(P[k, :, 1].min() - .5)), int(np.floor(P[k, :, 1].max() - .5)) + 1):
            for j in range(int(np.ceil(P[k, :, 0].min() - .5)), int(np.floor(P[k, :, 0].max() - .5)) + 1):
                x, y = j + .5 - ax, i + .5 - ay; s = (x * cy - y * cx) / D; r = (y * bx - x * by) / D
                if s < 0 or r < 0 or s + r > 1: continue
                h = H[k, 0] + s * (H[k, 1] - H[k, 0]) + r * (H[k, 2] - H[k, 0]); lo[i, j] = min(lo[i, j], h); hi[i, j] = max(hi[i, j], h)

def height_map(part, axis):
    if (part, axis) in kept: return kept[part, axis]
    T = []
    for p in K[part]: m = p.solid.to_mesh(); T.append(np.asarray(m.vert_properties)[:, :3][np.asarray(m.tri_verts)].astype(float))
    t = np.concatenate(T); u, w = [k for k in range(3) if k != axis]; P = t[:, :, [u, w]] / CELL; o = np.floor(P.min((0, 1))).astype(int) - 1; n = np.ceil(P.max((0, 1))).astype(int) + 1 - o
    lo = np.full(n[::-1], np.inf); hi = np.full(n[::-1], -np.inf); fill(P - o, t[:, :, axis], lo, hi); kept[part, axis] = (o, lo, hi); return kept[part, axis]

def in_the_way(there, coming, way):
    """mm2 of `there` that `coming` would have to pass through"""
    if way not in FROM or none(there) or none(coming) or order.bends(there, coming)[0]: return 0.0
    axis, end = FROM[way]; (oa, la, ha), (ob, lb, hb) = height_map(there, axis), height_map(coming, axis); p = np.maximum(oa, ob); q = np.minimum(oa + la.shape[::-1], ob + lb.shape[::-1])
    if (q <= p).any(): return 0.0
    cut = lambda m, o: m[p[1] - o[1]:q[1] - o[1], p[0] - o[0]:q[0] - o[0]]; d = cut(ha, oa) - cut(lb, ob) if end > 0 else cut(hb, ob) - cut(la, oa)
    return float((d > DEEP).sum()) * CELL ** 2

def limit(p): return THREAD * len(K[p]) if p.startswith("screw_") or p in ("case_screw", "crown_core") else AREA

def main():
    B = json.loads((R / "build.json").read_text()); steps = B["steps"]; bad = []; need = ("n", "do", "parts", "tool", "waits_for", "how_long_min", "time_from", "who_says", "what_goes_wrong", "check", "hand_alone", "room")
    rows = [r["id"] for r in csv.DictReader(open(R / "parts.csv"))]
    # 1 fields and parts
    for i, s in enumerate(steps):
        if s.get("n") != i + 1: bad.append(f"step {i + 1} is numbered {s.get('n')}")
        for k in need:
            if k not in s: bad.append(f"step {i + 1}: no {k}")
        if sorted(s["parts"]) != sorted(p for m in s.get("moves", []) for p in m["put"] if p[0] != "@"): bad.append(f"step {s['n']}: parts and moves do not name the same things")
    placed = [p for s in steps for p in s["parts"]]
    for p in sorted(set(rows) | set(placed)):
        c = placed.count(p)
        if p not in rows: bad.append(f"{p} is in build.json and not in parts.csv")
        elif c != 1: bad.append(f"{p} is put in {c} times")
    # 2 waits_for
    waits = {s["n"]: {w["step"] for w in s["waits_for"]} for s in steps}; before, state = {}, {}
    def ancestors(n, path=()):
        if n in path: bad.append("waits_for runs in a circle: " + " > ".join(map(str, path[path.index(n):] + (n,)))); return set()
        if n not in before:
            out = set()
            for w in waits[n]:
                if w not in waits: bad.append(f"step {n} waits for step {w}, which is not there"); continue
                out |= {w} | ancestors(w, path + (n,))
            before[n] = out
        return before[n]
    for n in waits: ancestors(n)
    for n, w in waits.items():
        for k in w:
            if k >= n: bad.append(f"step {n} waits for step {k}, which comes later")
    # 3 the way in
    groups, moves, seen, used = {"movement": []}, [], {}, set()
    for s in steps:
        for j, m in enumerate(s.get("moves", [])):
            onto = m.get("onto", "movement"); g = groups.setdefault(onto, []); put = []
            for p in m["put"]: put += groups[p[1:]] if p[0] == "@" else [p]
            for t, (n, k) in [(t, seen[onto, t]) for t in g]:
                for p in put:
                    a = in_the_way(t, p, m["from"])
                    if a <= limit(p): continue
                    if any(u["part"] == t for u in m.get("slides_under", [])): used.add((s["n"], t)); continue
                    bad.append(f"step {s['n']}: {p} from the {m['from']} runs into {t}, in since step {n} ({a:.2f} mm2)")
            for p in put: g.append(p); seen[onto, p] = (s["n"], j)
            moves.append((s["n"], j, onto, put, m))
    pairs = 0
    for i, (n, j, onto, put, m) in enumerate(moves):                    # would the later one have blocked the earlier one? then the later one must wait for it
        free = {u["part"] for u in m.get("slides_under", [])}
        for n2, j2, onto2, put2, m2 in moves[i + 1:]:
            if onto2 != onto or n2 == n: continue
            hit = [(p, t, a) for p in put for t in put2 if t not in free for a in [in_the_way(t, p, m["from"])] if a > limit(p)]
            if hit:
                pairs += 1
                if n not in before[n2]: p, t, a = max(hit, key=lambda x: x[2]); bad.append(f"step {n2} must wait for step {n}: with {t} in place, {p} cannot get in ({a:.2f} mm2)")
                elif "--why" in sys.argv: print(f"  step {n2} after step {n}: {max(hit, key=lambda x: x[2])}")
    left = [p for p in rows if p not in groups["movement"]]
    if left: bad.append("never reaches the movement: " + ", ".join(left))
    for s in steps:
        for m in s.get("moves", []):
            for u in m.get("slides_under", []):
                if (s["n"], u["part"]) not in used: print(f"note: step {s['n']} slides under {u['part']}, and the drawing no longer asks for it")
    # 4 the exact test
    f = R / "build/crew/order.json"; C = json.loads(f.read_text()) if f.exists() else {}; got = [(e["step"], e["unit"]) for e in C.get("events", [])]; want = [(e.step, e.unit) for e in order.events(K, B)]
    if got != want: bad.append("build/crew/order.json was made from another list: run python crew/order.py")
    elif not isinstance(C["check"], dict): bad.append("nobody has taken this list apart yet: run python crew/order.py")
    else: bad += [f"step {next(e['step'] for e in C['events'] if e['n'] == c['event'])}: taken apart, {c['piece']} sticks on {c['on']} ({c['mm3']} mm3)" for c in C["check"]["clashes"]]
    # 5 the minutes
    for b in B["time_budgets"]:
        if b.get("split_over"):
            t = sum(s["how_long_min"] or 0 for s in steps if s["n"] in b["split_over"])
            if abs(t - b["minutes_split"]) > 1e-6: bad.append(f"the steps under '{b['what']}' add up to {t} minutes, not {b['minutes_split']}")
    print("\n".join(dict.fromkeys(bad)) if bad else f"ok: {len(steps)} steps, {len(rows)} parts each put in once, no loop, {len(moves)} moves with a free way in, {pairs} pairs where only one order works, all in waits_for; taken apart by crew/order.py, {C['check']['events_with_a_way']} ways out, nothing sticks"); sys.exit(bool(bad))
main()
