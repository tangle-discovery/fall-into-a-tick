"""What the drawings may say. Everything a sheet prints comes through here: numbers from build/params.json, shapes from
build/geometry.json, limits from tolerances/ and drawings/limits.csv, and sizes measured on the CAD solids themselves.

    P.escapement.lock            a number of movement.yaml, as built
    G.escapement.stones.entry    the outlines
    C.staff.pivot_low.d          measured on the solid of cad/parts.py
    W.parts.collet.mass_mg       weight and inertia of the solids, build/mass.json
    D['70/7', 0.02].efficiency   what a mesh does with its centres so far apart, tolerances/train_depth.csv
    lo('id') up('id') src('id')  a limit and where it comes from
    s('escapement.lock')         P, M, C or A: published, measured, computed, assumed
    said('roller/hole', x, 'A')  P when the factory sheet of 1981 prints x to its last digit, else the letter given
    old('roller/hole')           what that sheet prints, validation/outside/factory_sheets.csv
"""
import csv, json, math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(ROOT / "cad")]
LETTER = {"published": "P", "measured": "M", "computed": "C", "assumed": "A"}


class Dot(dict):
    """A dict that also answers to dots, so that a sheet can write P.escapement.lock."""
    def __getattr__(self, k):
        try: return self[k]
        except KeyError: raise AttributeError(k)


def dot(x):
    if isinstance(x, dict): return Dot({k: dot(v) for k, v in x.items()})
    if isinstance(x, list) and x and isinstance(x[0], dict): return [dot(v) for v in x]
    return x


class Data:
    def __init__(self, cad=True):
        B = ROOT / "build"
        self.P = dot(json.loads((B / "params.json").read_text())); self.G = dot(json.loads((B / "geometry.json").read_text()))
        import yaml
        self.rows = yaml.safe_load((ROOT / "movement.yaml").read_text())
        self.changed = json.loads((B / "overrides.json").read_text()) if (B / "overrides.json").exists() else {}
        self.stack = {r["error"]: r for r in csv.DictReader(l for l in open(ROOT / "tolerances/escapement_stack.csv") if l[0] != "#")}
        self.W = dot(json.loads((B / "mass.json").read_text()))
        self.T = dot(json.loads((ROOT / "tolerances/escapement_stack.json").read_text()))
        self.lim = {}
        for r in csv.DictReader(l for l in open(HERE / "limits.csv") if l[0] != "#"):
            if r["same_as"]:                                        # the stack rules: a limit used there is not typed again here
                q = self.stack[r["same_as"]]; r["upper"], r["lower"], r["unit"] = q["limit"], "-" + q["limit"], q["unit"]
                r["src"] = "published" if q["limit_from"].startswith("published") else "assumed"; r["why"] = f"tolerances/escapement_stack.csv, {r['same_as']}"
            self.lim[r["id"]] = r
        self.parts = {r["id"]: Dot(r) for r in csv.DictReader(open(ROOT / "parts.csv"))}
        self.depth = {(r["mesh"], float(r["error_mm"])): Dot({k: (float(v) if k not in ("mesh", "state") else v) for k, v in r.items()}) for r in csv.DictReader(l for l in open(ROOT / "tolerances/train_depth.csv") if l[0] != "#")}
        self.printed = {f"{r['part']}/{r['what']}": r["printed"] for r in csv.DictReader(l for l in open(ROOT / "validation/outside/factory_sheets.csv") if l[0] != "#") if r["sheet"] == "A"}
        self._cad = None; self.want_cad = cad
        self.used = set()

    # ---- the names a template may use
    def lo(self, k): self.used.add(k); return float(self.lim[k]["lower"] or 0)
    def up(self, k): self.used.add(k); return float(self.lim[k]["upper"] or 0)
    def src(self, k): return LETTER[self.lim[k]["src"]]

    def old(self, k): return float(self.printed[k])

    def agrees(self, k, x):
        t = self.printed[k]; n = len(t.split(".")[1]) if "." in t else 0; return abs(x - float(t)) <= .5 * 10 ** -n + 1e-6

    def said(self, k, x, other): return "P" if self.agrees(k, x) else other

    def s(self, key):
        if key in self.changed: return "A"                          # a dial somebody turned is nobody's published number
        r = self.rows
        for k in key.split("."): r = r[k]
        return LETTER[r["src"]]

    @property
    def C(self):
        if self._cad is None:
            from measure import measure
            self._cad = dot(measure(self))
        return self._cad

    def names(self):
        class NS(dict):
            def __missing__(ns, k):
                if k == "C": return self.C
                raise KeyError(k)
        return NS(__builtins__={}, P=self.P, G=self.G, T=self.T, W=self.W, D=self.depth, lo=self.lo, up=self.up, src=self.src, stack=self.stack, s=self.s, old=self.old, said=self.said, part=lambda i: self.parts[i], math=math, hypot=math.hypot, pi=math.pi, abs=abs, max=max, min=min, sum=sum, round=round,
                  atan2=lambda y, x: math.degrees(math.atan2(y, x)), acos=lambda x: math.degrees(math.acos(x)), len=len, sin=lambda a: math.sin(math.radians(a)), cos=lambda a: math.cos(math.radians(a)))

    def fill(self, t):
        """'{P.balance.pivot_diameter:.3f} mm' -> '0.110 mm'. A minus sign is printed as one."""
        out, i, ns = [], 0, self.names()
        while True:
            a = t.find("{", i)
            if a < 0: out.append(t[i:]); return "".join(out)
            b = t.find("}", a); e = t[a + 1:b]; out.append(t[i:a]); i = b + 1
            k = e.rfind(":"); expr, f = (e[:k], e[k + 1:]) if k >= 0 else (e, "")
            v = eval(expr, ns); x = format(v, f)
            if f and float(x.replace("+", "") or 0) == 0: x = x.replace("-", "").replace("+", "")
            out.append(x.replace("-", "−") if f else x)
