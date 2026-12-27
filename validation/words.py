#!/usr/bin/env python3
"""Numbers inside sentences. In README.md, edge.md and faults.md a number that is one of our claims stands between two marks,
    <!--n true swing, dial up, wound-->296<!--/-->
and this keeps it equal to validation/headlines.json, so no page can say an old number.
    python validation/words.py           compare, exit 1 on a difference
    python validation/words.py --write   put the claimed numbers in
"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
claims = {r["name"]: r for r in json.loads((ROOT / "validation/headlines.json").read_text())}
bad = n = 0
for f in ["README.md", "edge.md", "faults.md", "CONTRIBUTING.md"]:
    p = ROOT / f; text = p.read_text()
    def put(m):
        global bad, n
        name, digits, old = m[1].strip(), m[2], m[3]; n += 1
        if name not in claims: print(f"{f}: no claim named '{name}'"); bad += 1; return m[0]
        v = claims[name].get("value")
        if isinstance(v, (int, float)) and digits is not None: v = f"{v:.{int(digits)}f}"
        new = str(v)
        if new != old and "--write" not in sys.argv: print(f"{f}: '{name}' says {old}, the claim is {new}"); bad += 1
        return f"<!--n {name}{'|' + digits if digits is not None else ''}-->{new}<!--/-->"
    new = re.sub(r"<!--n ([^|>]+?)(?:\|(\d))?-->(.*?)<!--/-->", put, text)
    if "--write" in sys.argv and new != text: p.write_text(new); print("wrote", f)
print(f"{n} numbers in sentences, {bad} wrong"); sys.exit(1 if bad else 0)
