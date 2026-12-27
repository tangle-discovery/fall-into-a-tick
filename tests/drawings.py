"""Does every dimension on the ten sheets of drawings/ equal the data as it stands now? python tests/drawings.py [--quick]
Each number on a sheet carries, in the SVG, the name of the value it was filled from (data-t). Here every name is looked up again and the printed digits are held against
the value: no further off than half of the last digit. Plain rows of build/*.json are read straight from the file, not through drawings/data.py. Also: no dimension typed
by hand, the PDF from the same run as the SVG, the files a sheet names are there. --quick leaves out what has to be measured on the CAD solids."""
import html, json, re, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / "drawings"), str(R), str(R / "cad")]
from data import Data
from sheet import Sheet  # noqa: F401  the font and the geometry packages are there
quick = "--quick" in sys.argv; bad, seen, plain, left = [], 0, 0, 0
RAW = {k: json.loads((R / f).read_text()) for k, f in dict(P="build/params.json", G="build/geometry.json", T="tolerances/escapement_stack.json", W="build/mass.json").items()}
HAND = re.compile(r"(?<![\w./-])\d+\.\d+"); NAMES = re.compile(r"HV ?\d+\.\d+|S \d\.\d\d|UT 6\.1")      # a load, a thread and a page have a point in their name: not dimensions


def raw(e):
    """'G.escapement.stones.entry.lock' out of the file itself, or None when it is more than a row."""
    if not re.fullmatch(r"[PGTW](\.\w+)+", e): return None
    v = RAW[e[0]]
    for k in e[2:].split("."): v = v[k]
    return v


def parts(t):
    """'Ø{a:.2f} mm' -> ['Ø', ' mm'], [('a', '.2f')]"""
    lit = re.split(r"\{[^{}]*\}", t); f = []
    for e in re.findall(r"\{([^{}]*)\}", t): k = e.rfind(":"); f.append((e[:k], e[k + 1:]) if k >= 0 else (e, ""))
    return lit, f


d = Data(); names = d.names(); sheets = sorted((R / "drawings/sheets").glob("*.svg"))
if len(sheets) != 10: bad.append(f"{len(sheets)} sheets, ten expected")
for f in sheets:
    s = f.read_text(); issue = re.search(r"<!-- issue (\w+) ", s).group(1)
    import pymupdf
    p = f.with_suffix(".pdf")
    if not p.exists() or pymupdf.open(p).metadata.get("keywords") != issue: bad.append(f"{f.stem}: the PDF is not from the same run as the SVG")
    for a, body in re.findall(r"<text([^>]*)>(.*?)</text>", s, re.S):
        got = html.unescape(re.sub(r"<[^>]*>", "", body)); m = re.search(r'data-t="([^"]*)"', a); t = html.unescape(m.group(1)) if m else None
        for x in HAND.findall(NAMES.sub("", re.sub(r"\{[^{}]*\}", " ", t) if t else got)): bad.append(f"{f.stem}: {x} is typed, not looked up: '{got[:70]}'")
        for x in re.findall(r"\b(?:cad|tolerances|analysis|engine|drawings|validation)/[\w/.-]*\w", got):
            if not (R / x).exists() and (R / x).parent.exists(): bad.append(f"{f.stem} names {x}, which is not there")
        if not t: continue
        lit, F = parts(t); g = re.fullmatch(re.escape(lit[0]) + "".join((r"([−+-]?[\d.]+)" if h.endswith("f") else "(.*?)") + re.escape(q) for (_, h), q in zip(F, lit[1:])), got, re.S)
        if not g: bad.append(f"{f.stem}: '{got[:70]}' does not fit '{t[:70]}'"); continue
        for (e, how), x in zip(F, g.groups()):
            if quick and re.search(r"\bC\.", e): left += 1; continue
            seen += 1; v = raw(e); plain += v is not None
            if v is None:
                try: v = eval(e, names)
                except Exception as err: bad.append(f"{f.stem}: {e} cannot be looked up any more: {err!r}"); continue
            if how.endswith("f"):
                n = int(re.search(r"\.(\d+)f", how).group(1))
                if abs(float(x.replace("−", "-")) - v) > .5 * 10 ** -n + 1e-6: bad.append(f"{f.stem}: prints {x}, {e[:80]} is {v:.{n + 2}f}")
            elif x != str(v): bad.append(f"{f.stem}: prints '{x[:50]}', {e[:60]} is '{str(v)[:50]}'")
print(f"{len(sheets)} sheets, {seen} values looked up again, {plain} of them straight in the file" + (f", {left} from the CAD solids left out" if quick else ""))
for b in bad[:40]: print("  " + b)
if bad: print(f"{len(bad)} do not agree. Run python drawings/draw.py, then look at the sheets"); sys.exit(1)
