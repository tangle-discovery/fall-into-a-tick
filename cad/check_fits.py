#!/usr/bin/env python3
"""Do any two parts want the same place? Every pair of solids is cut against every other; what overlaps must be a fit somebody
chose (cad/fits.json, with the most it may overlap), or this fails.

    python cad/check_fits.py            exit 1 and a list if a pair overlaps that should not, or if a chosen fit is missing
"""
import fnmatch, inspect, json, math, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT)]
import cache
TINY = 2e-7      # mm3. A plate 0.02 x 0.02 x 0.0005 mm; the kernel's own noise is under 1e-8
WHEEL, LEVER, BALANCE = ("escape_wheel",), ("pallet_fork", "pallet_stone_entry", "pallet_stone_exit", "guard_pin", "pallet_arbor"), ("balance_wheel", "balance_staff", "roller_table", "impulse_jewel", "collet")


def pose(w):
    """The escapement is drawn with every angle at zero, which is no place it ever stands in. Here it rests: lever on a banking, a tooth on the stone, balance out of the notch.
    {part@side: (solid, what it was made from)}"""
    from build123d import Location
    g = w.geom["escapement"]; out = {i: (p["solid"], [p["hash"]]) for i, p in w.parts.items()}
    for n, sg in (("entry", 1), ("exit", -1)):
        turn = {**dict.fromkeys(WHEEL, ("escape", g["stones"][n]["psi_rest_bank"])), **dict.fromkeys(LEVER, ("pallet", sg * math.radians(g["angles_deg"]["bank"]))), **dict.fromkeys(BALANCE, ("balance", -sg * 1.5))}
        for i, (axis, a) in turn.items():
            x, y = w.at[axis]; p = w.parts[i]; out[f"{i}@{n}"] = p["solid"].moved(Location((x, y, 0)) * Location((0, 0, 0), (0, 0, math.degrees(a))) * Location((-x, -y, 0))), [p["hash"], x, y, a]
    return out


def pair(ab, S):
    import kit
    a, b = (S[i][0] for i in ab)
    try: c = kit._bool("common", a, [b])
    except Exception as e: return None, str(e)[:80]
    if not c.solids(): return 0.0, None
    v = sum(s.volume for s in c.solids()); worst = max(c.solids(), key=lambda s: s.volume); area = sum(f.area for f in worst.faces())
    return v, (2 * worst.volume / area if area else 0, [round((getattr(worst.bounding_box().min, q) + getattr(worst.bounding_box().max, q)) / 2, 3) for q in "XYZ"])      # a thin shell of thickness t: volume = t * area / 2


def main(W=None, known=None):
    t0 = time.time()
    if not W:
        from parts import Watch
        W = Watch(geom=json.loads((ROOT / "build" / "geometry.json").read_text())); W.all()
    S = pose(W); ids = list(W.parts); box = {i: s.bounding_box() for i, (s, _) in S.items()}
    near = lambda a, b: all(getattr(box[a].min, q) < getattr(box[b].max, q) - 1e-6 and getattr(box[b].min, q) < getattr(box[a].max, q) - 1e-6 for q in "XYZ")
    todo = [(a, b) for i, a in enumerate(ids) for b in ids[i + 1:] if near(a, b)]
    moving = {*WHEEL, *LEVER, *BALANCE}; side = {i: 0 if i in WHEEL else 1 if i in LEVER else 2 if i in BALANCE else 3 for i in ids}
    # two rest positions instead of the drawn one, against each other and against what stands still
    todo = [ab for ab in todo if side[ab[0]] == side[ab[1]] or 3 in (side[ab[0]], side[ab[1]]) and W.parts[ab[0]]["group"] in ("fixed", "escape", "lever", "balance", "hairspring", "regulator") or not {*ab} & moving]
    todo += [(a, b) for n in ("entry", "exit") for a in (f"{i}@{n}" for i in sorted(moving)) for b in [f"{i}@{n}" for i in sorted(moving)] + [i for i in ids if side[i] == 3] if ("@" not in b or a < b) and side[a.split("@")[0]] != side[b.split("@")[0]] and near(a, b)]
    known = known or cache.Table("fits"); import kit
    code = cache.digest([inspect.getsource(pair), inspect.getsource(kit._bool)]); key = {ab: cache.digest([code, S[ab[0]][1], S[ab[1]][1]]) for ab in todo}; new = [ab for ab in todo if known.get(key[ab]) is None]
    print(f"{len(ids)} parts, {len(ids)*(len(ids)-1)//2} pairs, {len(todo)} with boxes that touch, {len(todo) - len(new)} of those known from before", flush=True)
    for ab, r in cache.side_by_side(pair, new, S): known.set(key[ab], r)
    known.save()
    rules = json.loads((HERE / "fits.json").read_text()) if (HERE / "fits.json").exists() else []; used = set(); rows, bad = [], []
    def rule(a, b):
        a, b = a.split("@")[0], b.split("@")[0]
        for n, r in enumerate(rules):
            if (fnmatch.fnmatch(a, r["a"]) and fnmatch.fnmatch(b, r["b"])) or (fnmatch.fnmatch(b, r["a"]) and fnmatch.fnmatch(a, r["b"])): used.add(n); return r
    for ab in todo:
        v, info = known.get(key[ab])
        if v is None: bad.append((9, ab, f"the kernel gave up: {info}")); continue
        if v <= TINY: continue
        r = rule(*ab); depth, where = info; rows.append(dict(a=ab[0], b=ab[1], overlap_mm3=round(v, 7), depth_mm=round(depth, 4), at=where, fit=r and r["fit"]))
        if r is None: bad.append((v, ab, f"overlap {v:.6f} mm3, about {depth:.4f} mm deep at {where}"))
        elif depth > r["max_depth"]: bad.append((v, ab, f"{r['fit']}: {depth:.4f} mm deep at {where}, allowed {r['max_depth']}"))
    for n, r in enumerate(rules):
        if n not in used and not r.get("may_be_free"): bad.append((0, (r["a"], r["b"]), f"{r['fit']}: chosen as a fit, but nothing holds"))
    # what is drawn must be what is computed: the balance the engine runs on, within what a watchmaker could still poise away
    from weigh import groups
    g = groups(W)["balance"]; B = W.P["balance"]; same = []
    for what, drawn, want, most in (("inertia of the balance, mg cm2", g["inertia_mg_cm2"], B["inertia"], .03), ("weight of the balance, mg", g["mass_mg"], B["mass"], .05), ("rim width, mm", W.rim_width, W.P["stack"]["balance_rim_width"], .01)):
        same.append(f"{what}: drawn {drawn:.3f}, movement.yaml {want}, {100 * (drawn / want - 1):+.1f} %")
        if abs(drawn / want - 1) > most: bad.append((99, ("balance", "movement.yaml"), f"{same[-1]}, allowed {100 * most:.0f} %"))
    rows.sort(key=lambda r: -r["overlap_mm3"]); bad.sort(key=lambda r: -r[0])
    (ROOT / "build" / "fits.json").write_text(json.dumps({"pairs": len(ids) * (len(ids) - 1) // 2, "cut": len(todo), "overlaps": rows, "clashes": [dict(a=b[1][0], b=b[1][1], what=b[2]) for b in bad]}, indent=1))
    for _, ab, w in bad: print(f"  CLASH {ab[0]:24s} {ab[1]:24s} {w}")
    print(*(f"  {x}" for x in same), sep="\n"); print(f"{len(rows)} overlaps, {len(rows) - sum(1 for b in bad if b[0])} of them chosen fits, {len(bad)} clashes, {time.time()-t0:.0f} s")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
