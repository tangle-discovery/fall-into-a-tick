#!/usr/bin/env python3
"""Read the shapes of the flat parts off ETA's sheet CT 6497-1 FDE 482160 10 (08.02.2016), pages 6 and 7.

    python cad/measure_sheet.py PATH/eta6497-1_CT_2016.pdf      writes cad/measured/outlines.json

The sheet is a vector drawing, so a corner is read from a number and not from a pixel. The PDF is ETA's and is not in this
repository; what is kept is a table of points, in mm, in the movement frame of CONTRIBUTING.md.

Scale of pages 6 and 7: 0.27795 mm per PDF point. Three things agree on it:
  - the arbor positions read on page 1 by another script (validation/outside/arbor_positions.csv): fourth wheel 10.249 mm there, 36.873 pt here;
  - the plate drawn on page 6 is then 37.195 mm across its flange (published 37.20) and 36.62 mm across its casing diameter (published 36.60);
  - the turned parts come out round: stem thread 1.20, cannon pinion 1.15, seconds pivot 0.27, ratchet wheel 0.50 thick, screw heads 1.90 and 3.20.
Error: the grid of the file is 0.001 mm, the scale is good to about 0.2 percent, and a drawing for watchmakers is not a pointing
plan: take +/-0.03 mm on a position and +/-0.05 mm on an outline until a real plate is measured.
"""
import json, sys
from pathlib import Path
import numpy as np

S = 0.27795
CX, CY = 139.083, 150.894          # centre wheel jewel on page 6 = centre of the plate
OUT = Path(__file__).resolve().parent / "measured" / "outlines.json"


def subpaths(items):
    """Split a PDF path into closed loops of ('l', p) and ('c', p1, p2, p3) steps."""
    loops, cur, last = [], None, None
    for it in items:
        if it[0] == "re":
            r = it[1]; loops.append([(r.x0, r.y0), ("l", (r.x1, r.y0)), ("l", (r.x1, r.y1)), ("l", (r.x0, r.y1)), ("l", (r.x0, r.y0))]); last = None; continue
        if it[0] == "qu":
            q = it[1]; loops.append([(q.ul.x, q.ul.y), ("l", (q.ur.x, q.ur.y)), ("l", (q.lr.x, q.lr.y)), ("l", (q.ll.x, q.ll.y)), ("l", (q.ul.x, q.ul.y))]); last = None; continue
        P = [(q.x, q.y) for q in it[1:]]
        if last is None or abs(P[0][0] - last[0]) + abs(P[0][1] - last[1]) > 1e-3:
            cur = [P[0]]; loops.append(cur)
        cur.append(("l", P[1]) if it[0] == "l" else ("c", P[1], P[2], P[3]))
        last = P[-1]
    return loops


def bez(a, b, c, d, t):
    a, b, c, d = map(np.asarray, (a, b, c, d))
    return (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d


def circ3(p, q, r):
    ax, ay, bx, by, cx, cy = *p, *q, *r
    D = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(D) < 1e-12:
        return None
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / D
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / D
    return ux, uy, float(np.hypot(ax - ux, ay - uy))


def arcs(p0, st, tol, depth=0):
    """A cubic as three point arcs: [xm, ym, x, y] within tol (mm, in part units)."""
    p1, p2, p3 = st
    m = bez(p0, p1, p2, p3, 0.5); c = circ3(p0, m, p3)
    dev = 0 if c else 0
    if c:
        for t in (0.15, 0.3, 0.7, 0.85):
            q = bez(p0, p1, p2, p3, t); dev = max(dev, abs(np.hypot(q[0] - c[0], q[1] - c[1]) - c[2]))
    if c is None or c[2] > 400:
        return [[float(p3[0]), float(p3[1])]]
    if dev > tol and depth < 4:
        a, b, cc, d = map(np.asarray, (p0, p1, p2, p3))
        ab, bc, cd = (a + b) / 2, (b + cc) / 2, (cc + d) / 2; abc, bcd = (ab + bc) / 2, (bc + cd) / 2; mid = (abc + bcd) / 2
        return arcs(a, (ab, abc, mid), tol, depth + 1) + arcs(mid, (bcd, cd, d), tol, depth + 1)
    return [[float(m[0]), float(m[1]), float(p3[0]), float(p3[1])]]


def loop_mm(loop, T, tol=0.004, short=0.012):
    """One loop in mm: {'circle': [x, y, r]} or {'pts': [[x, y], [x, y] or [xm, ym, x, y], ...]} closed."""
    p0 = T(loop[0]); out = [[p0[0], p0[1]]]; last = p0
    for st in loop[1:]:
        if st[0] == "l":
            p = T(st[1])
            if np.hypot(p[0] - last[0], p[1] - last[1]) < short:
                continue
            out.append([p[0], p[1]]); last = p
        else:
            c = [T(q) for q in st[1:]]
            if np.hypot(c[2][0] - last[0], c[2][1] - last[1]) < short:
                continue
            out += arcs(last, c, tol); last = c[2]
    E = np.array([q[-2:] for q in out])
    M = np.array([q[:2] for q in out if len(q) == 4] or [[0, 0]])
    if all(len(q) == 4 for q in out[1:]) and len(out) >= 3:
        c = circ3(E[0], M[0], E[1])
        if c and np.abs(np.hypot(E[:, 0] - c[0], E[:, 1] - c[1]) - c[2]).max() < 0.006 and np.abs(np.hypot(M[:, 0] - c[0], M[:, 1] - c[1]) - c[2]).max() < 0.006 and np.hypot(*(E[0] - E[-1])) < 0.02:
            return {"circle": [round(float(v), 4) for v in c]}
    if np.hypot(*(E[0] - E[-1])) < short and len(out) > 2:
        out[-1][-2:] = out[0][-2:]
    return {"pts": [[round(float(v), 4) for v in q] for q in out]}


def plate_frame(p):
    return (-(p[1] - CY) * S, -(p[0] - CX) * S)


def rigid(src, dst):
    """Best rotation and shift taking page points (mirrored to the movement's hand) onto movement points, and its worst miss."""
    A = np.array([(-y * S, -x * S) for x, y in src]); B = np.array(dst, float)
    ca, cb = A.mean(0), B.mean(0); U, _, Vt = np.linalg.svd((A - ca).T @ (B - cb)); d = np.sign(np.linalg.det(Vt.T @ U.T))
    R = Vt.T @ np.diag([1, d]) @ U.T
    miss = np.hypot(*((R @ (A - ca).T).T + cb - B).T).max()
    return (lambda p: tuple(R @ (np.array([-p[1] * S, -p[0] * S]) - ca) + cb)), float(miss)


def main(pdf):
    import pymupdf
    doc = pymupdf.open(pdf); D6, D7, D10 = doc[5].get_drawings(), doc[6].get_drawings(), doc[9].get_drawings()
    out = {"source": "ETA CT 6497-1 FDE 482160 10, 08.02.2016, pages 6, 7 and 10; read by cad/measure_sheet.py", "src": "measured",
           "scale_mm_per_pt": S, "error_mm": 0.05, "unit": "mm",
           "form": "loops of points; [x, y] is a straight step, [xm, ym, x, y] is an arc through the middle point; circle is [x, y, r]", "parts": {}}

    def put(name, D, idx, T, note, **k):
        loops = [loop_mm(l, T) for l in subpaths(D[idx]["items"])]
        loops = [l for l in loops if "circle" in l or len(l["pts"]) > 2]
        def size(l):
            if "circle" in l: return l["circle"][2] * 2
            E = np.array([q[-2:] for q in l["pts"]]); return float(np.hypot(*(E.max(0) - E.min(0))))
        loops.sort(key=size, reverse=True)
        out["parts"][name] = {"note": note, **k, "loops": loops}

    def strokes(D, box, T, rmin=0.05, rmax=9.0):
        """All full circles drawn inside a box, once each."""
        seen = {}
        for x in D:
            r = x["rect"]
            if not (r.x0 >= box[0] and r.y0 >= box[1] and r.x1 <= box[2] and r.y1 <= box[3]): continue
            for l in subpaths(x["items"]):
                m = loop_mm(l, T)
                if "circle" in m and rmin < m["circle"][2] < rmax:
                    c = m["circle"]; seen[(round(c[0], 2), round(c[1], 2), round(c[2], 2))] = c
        return sorted(seen.values(), key=lambda c: (round(c[0], 1), round(c[1], 1), c[2]))

    put("main_plate", D6, 5, plate_frame, "part 1, bridge side", circles=strokes(D6, (60, 70, 215, 225), plate_frame))
    # bridges are drawn upright on page 6: shift by a known bore
    def shift(px, py, at):
        return lambda p: (-(p[1] - py) * S + at[0], -(p[0] - px) * S + at[1])
    def centre_of(D, idx):
        r = D[idx]["rect"]; return (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2
    J = {"third": plate_frame((130.544, 173.510)), "fourth": plate_frame((139.083, 187.766)), "escape": plate_frame((154.908, 189.312)),
         "pallet": plate_frame((163.592, 179.606)), "balance": plate_frame((175.464, 166.339)), "barrel": plate_frame((108.975, 134.727))}
    out["arbors"] = {k: [round(v[0], 4), round(v[1], 4)] for k, v in {"centre": (0, 0), **J}.items()}
    T = shift(*centre_of(D6, 2392), (0, 0)); put("barrel_bridge", D6, 2379, T, "part 18", circles=strokes(D6, (413, 395, 522, 512), T))
    T = shift(*centre_of(D6, 2071), J["fourth"]); put("train_bridge", D6, 2050, T, "part 16", circles=strokes(D6, (200, 425, 300, 495), T))
    out["parts"]["train_bridge"]["check"] = {"third jewel lands": [round(v, 4) for v in T(centre_of(D6, 2064))], "escape jewel lands": [round(v, 4) for v in T(centre_of(D6, 2057))]}
    # pallet bridge: drawn turned; jewel and the two steady pin holes fix it
    pins = [plate_frame((160.969, 165.674)), plate_frame((177.752, 180.681))]
    # find the two pin holes and the jewel on the bridge
    c0 = centre_of(D6, 2708)
    k = 60 / 900; h1, h2 = (470 + 320 * k, 585 + 256.5 * k), (470 + 320 * k, 585 + 594 * k)
    best = min(((rigid([c0, h1, h2], [J["pallet"], a, b])) for a, b in (pins, pins[::-1])), key=lambda t: t[1])
    put("pallet_bridge", D6, 2700, best[0], "part 26", fit_miss_mm=round(best[1], 3), circles=strokes(D6, (470, 585, 530, 640), best[0]))
    # cock: balance bore and screw hole
    cb = [c for c in (circ_centre(D7[i]) for i in range(133, 152)) if c]
    big = max(cb, key=lambda c: 0 if c[2] > 9 else c[2])
    bore = min(cb, key=lambda c: abs(c[2] - 4.5) + abs(c[0] - 258.9)); scr = min(cb, key=lambda c: abs(c[0] - 296.3) + abs(c[1] - 106.6))
    screw_at = plate_frame((194.302, 138.412))
    T, miss = rigid([bore[:2], scr[:2]], [J["balance"], screw_at])
    put("balance_cock", D7, 133, T, "part 28-1", fit_miss_mm=round(miss, 3), circles=strokes(D7, (250, 78, 320, 120), T))
    # Small parts: own frame (origin at the pivot, page x right, page y up), then turned and shifted into the movement where the
    # assembled views of pages 1 and 10 show them. The angles were fitted to those views by nearest points; mean miss 0.01 mm on
    # the keyless parts and the click, 0.03 to 0.06 mm on the regulator, which the cock partly hides.
    def own(px, py): return lambda p: np.array([(p[0] - px) * S, -(p[1] - py) * S])
    def ring(D, idx, rmin, rmax):
        """Centre of an open ring, or of the largest bore, from the arcs of the outline (page points)."""
        acc = []
        for l in subpaths(D[idx]["items"]):
            q = l[0]
            for st in l[1:]:
                if st[0] == "c":
                    c = circ3(q, bez(q, *st[1:], 0.5), st[3])
                    if c and rmin < c[2] * S < rmax: acc.append((*c, np.hypot(st[3][0] - q[0], st[3][1] - q[1])))
                q = st[-1]
        near = lambda a: [b for b in acc if np.hypot(b[0] - a[0], b[1] - a[1]) * S < 0.08]
        g = near(max(acc, key=lambda a: sum(b[3] for b in near(a)))); w = [b[3] for b in g]
        return float(np.average([b[0] for b in g], weights=w)), float(np.average([b[1] for b in g], weights=w))
    def placed(centre, at, rot, mirror=False):
        f = own(*centre); a = np.radians(rot); R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]); m = np.array([-1.0 if mirror else 1.0, 1.0])
        return lambda p: tuple(R @ (f(p) * m) + np.asarray(at))
    B = J["balance"]
    pins_yoke, pivot_lever, post2, click_at = (13.389, -8.357), (16.986, 2.188), (7.656, -2.490), (-2.812, 12.308)
    out["pivots"] = {"yoke": pins_yoke, "setting_lever": pivot_lever, "setting_wheel_1": (10.186, 0.0), "setting_wheel_2": post2, "click": click_at}
    put("setting_lever", D6, 417, placed(ring(D6, 417, 0.3, 0.7), pivot_lever, 267.96, True), "part 2, placed as on page 10")
    put("yoke", D6, 833, placed(ring(D6, 833, 0.5, 0.9), pins_yoke, 263.81, True), "part 6, placed as on page 10")
    put("click", D6, 2498, placed(ring(D6, 2498, 0.5, 0.75), click_at, 317.79), "part 22, placed as on page 1")
    put("click_spring", D6, 2496, placed(ring(D6, 2496, 1.8, 2.3), click_at, 0.0), "part 21, own angle, centred on the click screw")
    # 28-2 carries the block with curved ends that is drawn at the end of the spring on part 27: it is the stud holder. 28-3 carries the turning key with the pins.
    w = np.array([own(*ring(D7, 152, 1.8, 2.8))(l[0]) for l in subpaths(D7[152]["items"]) if len(l) < 9]).mean(0)
    put("stud_holder", D7, 152, placed(ring(D7, 152, 1.8, 2.8), B, 203.5 - np.degrees(np.arctan2(w[1], w[0]))), "part 28-2, arm turned to the stud of page 1, 203.5 deg")
    put("regulator_pin_holder", D7, 163, placed(ring(D7, 163, 1.8, 2.8), B, 144.0), "part 28-3, arm turned to the pins of page 1, 144 deg")
    put("regulator_index", D7, 172, placed(ring(D7, 172, 1.8, 2.6), B, 325.99), "part 28-4, placed as on page 1")
    for name, D, idx, c, note in (("pallet_fork", D6, 2691, (435.119, 611.853), "part 25"), ("pallet_stone_a", D6, 2692, (435.119, 611.853), "part 25"),
                                  ("pallet_stone_b", D6, 2693, (435.119, 611.853), "part 25"), ("escape_wheel", D6, 1054, (441.56, 328.50), "part 12"),
                                  ("third_wheel", D6, 1205, (504.97, 324.33), "part 13"), ("fourth_wheel", D6, 1526, (87.28, 483.75), "part 14"),
                                  ("centre_wheel", D6, 1689, (153.01, 482.19), "part 15"), ("balance_wheel", D7, 5, (95.19, 99.12), "part 27"),
                                  ("incabloc_spring", D7, 212, (80.05, 233.0), "part 28-5"), ("minute_wheel", D6, 889, (304.23, 325.0), "part 10")):
        put(name, D, idx, lambda p, f=own(*c): tuple(f(p)), note + ", own frame: origin at the pivot, x right and y up on the page")
    # page 10: the dial side drawn assembled. Mirrored view, crown up.
    s10 = 37.20 / (1724 * 212 / 1800)
    low = lambda p: (-(p[1] - 565 - 910 * 212 / 1800) * s10, (p[0] - 68 - 889 * 212 / 1800) * s10)
    upp = lambda p: (-(p[1] - 218 - 905.5 * 212 / 1800) * s10, (p[0] - 68 - 888 * 212 / 1800) * s10)
    put("setting_lever_jumper", D6, 1046, placed(ring(D6, 1046, 0.5, 0.75), post2, 270.0, True), "part 11, placed as on page 10")
    for i, x in enumerate(D10):
        f = x.get("fill"); r = x["rect"]
        if f and f[0] < 0.4 and r.x0 > 110 and r.x1 < 170 and r.y0 > 595 and r.y1 < 635 and r.width > 20:
            put("yoke_spring", D10, i, low, "part 7, read assembled on page 10")
    # dial side, page 10 upper left: the view is mirrored, crown up
    dial = upp
    out["dial_side"] = {"note": "page 10, dial side view, turned into the movement frame", "circles": strokes(D10, (68, 218, 280, 430), dial, 0.1, 9)}
    out["turned"] = {"note": "side views: [z from the bottom end, z to, diameter at z from, diameter at z to]; up on the page is the bridge side"}
    for name, D, idx, lie in (("barrel", D6, 2103, 0), ("centre", D6, 1796, 0), ("third", D6, 1265, 0), ("fourth", D6, 1568, 0), ("escape", D6, 1094, 0),
                              ("cannon_pinion", D6, 2633, 0), ("minute_wheel", D6, 966, 0), ("setting_wheel", D6, 841, 0), ("crown_wheel", D6, 2446, 0), ("ratchet_wheel", D6, 2506, 0),
                              ("crown_wheel_core", D6, 2438, 0), ("hour_wheel", D7, 237, 0), ("shock_upper", D7, 216, 0), ("shock_lower", D6, 370, 0), ("casing_screw", D6, 398, 0),
                              ("setting_lever_screw", D7, 314, 0), ("jumper_screw", D7, 328, 0), ("bridge_screw", D7, 338, 0), ("crown_wheel_screw", D7, 345, 0),
                              ("click_screw", D7, 354, 0), ("ratchet_screw", D7, 365, 0), ("pallet_bridge_screw", D7, 375, 0), ("setting_lever", D6, 421, 0),
                              ("winding_pinion", D6, 425, 1), ("sliding_pinion", D6, 464, 1), ("stem", D6, 628, 1)):
        out["turned"][name] = side(D[idx]["items"], lie)
    OUT.parent.mkdir(exist_ok=True)
    txt = json.dumps(out)
    # one loop a line keeps the table readable and the diff small
    txt = txt.replace('{"pts"', '\n{"pts"').replace('{"circle"', '\n{"circle"').replace('"circles"', '\n"circles"').replace('{"note"', '\n{"note"')
    OUT.write_text(txt + "\n"); print("wrote", OUT, f"{OUT.stat().st_size/1e3:.0f} kB")
    for k, v in out["parts"].items():
        print(f"{k:22s} loops {len(v['loops']):3d}", {a: b for a, b in v.items() if a in ("fit_miss_mm", "check")})


def side(items, lying):
    """Steps of a turned part from its side view."""
    P = []
    for l in subpaths(items):
        q = l[0]; P.append(q)
        for st in l[1:]:
            P += [st[1]] if st[0] == "l" else [tuple(bez(q, *st[1:], t)) for t in np.linspace(0.1, 1, 10)]
            q = st[-1]
    P = np.array(P)
    if lying: P = P[:, ::-1]
    zb = P[:, 1].max(); zs = np.linspace(P[:, 1].min() + .004, zb - .004, 900); W = []
    for z in zs:
        xs = [a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) for a, b in zip(P[:-1], P[1:]) if (a[1] - z) * (b[1] - z) < 0]
        W.append(max(xs) - min(xs) if xs else (P[:, 0].max() - P[:, 0].min() if len(P) < 9 else 0))
    W = np.array(W) * S; Z = (zb - zs) * S; out, s0 = [], 0
    for i in range(1, len(W) + 1):
        if i == len(W) or abs(W[i] - W[i - 1]) > 0.012:
            if Z[s0] - Z[i - 1] > 0.02 and max(W[s0], W[i - 1]) > 0: out.append([round(float(v), 3) for v in (Z[i - 1], Z[s0], W[i - 1], W[s0])])
            s0 = i
    return out[::-1]


def circ_centre(x):
    P = []
    for it in x["items"]:
        if it[0] == "c": P += [bez(*[(q.x, q.y) for q in it[1:5]], t) for t in (0, .25, .5, .75, 1)]
        elif it[0] == "l": P += [(it[1].x, it[1].y), (it[2].x, it[2].y)]
    P = np.array(P)
    if len(P) < 5: return None
    A = np.c_[2 * P, np.ones(len(P))]; s = np.linalg.lstsq(A, (P ** 2).sum(1), rcond=None)[0]; r = np.sqrt(max(0, s[2] + s[0] ** 2 + s[1] ** 2))
    if np.abs(np.hypot(P[:, 0] - s[0], P[:, 1] - s[1]) - r).max() > 0.02: return None
    return float(s[0]), float(s[1]), float(r)


if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    main(sys.argv[1])
