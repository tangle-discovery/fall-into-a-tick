#!/usr/bin/env python3
"""Compare freshly computed numbers with the ones this repository claims (validation/headlines.json).

Each claim names the file and the path the number comes from, how far it may drift, and where that allowance comes from.
    python validation/check_headlines.py            compare, exit 1 on any drift
    python validation/check_headlines.py --print    show what the files say now, never fail
    python validation/check_headlines.py --freeze   write today's numbers and allowances into headlines.json; the only way they should change
A variant (build/overrides.json present) is a different watch: its numbers are allowed to differ from the claims, and only
the rows marked "always" (does it run at all, does it lock, does it fit) are enforced.

Path: keys joined by "/"; "position=CH&hours=24" picks a row of a list. For files that are not JSON: "#bytes", "#rows" (lines of a table under
its head) and "#sum:count" (a column added up). "scale" multiplies, to print nJ or MB. Allowance ("from"): "exact", or a path in build/numerics.json, how
far the number moves when every grid behind it is made twice as fine (node validation/numerics.mjs), or a plain number with the reason in "why".
To each comes half of the last decimal shown ("digits"). A limit instead of a value: "min", "max".
"""
import csv, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def pick(d, k):
    want = [p.split("=", 1) for p in k.split("&")]
    hit = [r for r in d if all(str(r.get(a)) == b for a, b in want)]
    if not hit: raise KeyError(k)
    return hit[0]

def dig(d, path):
    for k in path.split("/"):
        d = (pick(d, k) if "=" in k else d[int(k)]) if isinstance(d, list) else d[k]
    return d

def read(r, cache):
    f = ROOT / r["file"]
    if r["path"] == "#bytes": now = f.stat().st_size
    elif r["path"].startswith("#"):
        rows = list(csv.DictReader(l for l in f.open() if not l.startswith("#")))
        now = len(rows) if r["path"] == "#rows" else sum(int(x[r["path"][5:]] or 0) for x in rows)
    else:
        if f not in cache: cache[f] = json.loads(f.read_text())
        now = dig(cache[f], r["path"])
    return now * r["scale"] if "scale" in r else now

def allowance(r, cache):
    a = r.get("from", "exact")
    if a == "exact": return 0
    if isinstance(a, str):
        f = ROOT / "build/numerics.json"; cache.setdefault(f, json.loads(f.read_text())); a = dig(cache[f], a) * r.get("scale", 1)
    return float(f"{a + 0.5 * 10 ** -r.get('digits', 0):.2g}")

def main():
    path = ROOT / "validation/headlines.json"; rows = json.loads(path.read_text()); cache = {}; bad = 0
    freeze = "--freeze" in sys.argv; variant = (ROOT / "build/overrides.json").exists()
    if freeze and variant: sys.exit("build/overrides.json is there: this is a variant, its numbers are not the claims")
    for r in rows:
        try: now = read(r, cache)
        except (OSError, KeyError, IndexError, ValueError, TypeError) as e:
            print(f"MISSING  {r['name']}: {r['file']} {r['path']} ({type(e).__name__}: {e})"); bad += 1; continue
        number = isinstance(now, (int, float)) and not isinstance(now, bool); limit = "min" in r or "max" in r
        if freeze and not limit: r["value"] = round(now, r["digits"]) if number and "digits" in r else now; r["tol"] = allowance(r, cache) if number else None
        if limit: ok = r.get("min", -1e99) <= now <= r.get("max", 1e99); want = f"{r.get('min', '')} to {r.get('max', '')}"
        elif number and "value" in r: ok = abs(now - r["value"]) <= r["tol"] + 1e-12; want = f"{r['value']} +/- {r['tol']}"
        else: ok = now == r.get("value"); want = repr(r.get("value", "not frozen yet"))
        enforce = not variant or r.get("always")
        shown = f"{now:.{r['digits'] + 1}f}" if number and "digits" in r else now
        print(f"{'ok     ' if ok else 'DRIFTED' if enforce else 'differs'}  {r['name']}: {shown} {r.get('unit', '')}  (claimed {want})")
        bad += (not ok) and bool(enforce)
    if freeze: path.write_text("[\n" + ",\n".join(" " + json.dumps(r, ensure_ascii=False) for r in rows) + "\n]\n"); print("wrote validation/headlines.json")
    print(f"\n{len(rows)} claims, {bad} failed" + (" (variant: only the must-hold rows are enforced)" if variant else ""))
    sys.exit(1 if bad and "--print" not in sys.argv else 0)

if __name__ == "__main__": main()
