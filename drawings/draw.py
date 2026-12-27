#!/usr/bin/env python3
"""Ten sheets a shop can work from, drawn from the numbers of the watch as it stands.

    python drawings/draw.py            all sheets: drawings/sheets/*.svg and *.pdf
    python drawings/draw.py 1 3        some of them
    python drawings/draw.py --png DIR  pictures as well, to look at

Moving a dial in movement.yaml (or make.py --set) and running this again redraws every view and every number. Outlines come from
build/geometry.json and from the CAD solids, limits from tolerances/ and drawings/limits.csv. No dimension is typed here.
"""
import argparse, datetime, hashlib, json, logging, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT), str(ROOT / "cad")]
from data import Data
from escapement_parts import balance_staff, escape_wheel, pallet_fork
from balance_parts import balance, hairspring
from train_parts import barrel, fourth_wheel
from movement_parts import escapement_layout, main_plate, shock_setting

OUT = HERE / "sheets"; logging.getLogger("fontTools").setLevel(logging.ERROR)      # it wants to say that it does not know one table of the font


SHEETS = {1: escape_wheel, 2: pallet_fork, 3: balance_staff, 4: balance, 5: hairspring, 6: barrel, 7: fourth_wheel, 8: main_plate, 9: escapement_layout, 10: shock_setting}


def finish(d, s, rows):
    """Border, title block, date. The date only moves when something on the sheet has moved."""
    who = ", ".join(f"{k} = {v}" for k, v in d.changed.items()); rows = list(zip(("Material", "Heat treatment, hardness", "Finish", "Edges", "General tolerance"), rows)) + [("Watch", "movement.yaml as it stands" if not who else "changed: " + (who if len(who) < 58 else who[:55] + "..."))]
    s.border(); n = len(s.items); h = hashlib.sha256((s.body() + json.dumps(rows) + s.title).encode()).hexdigest()[:8]; f = OUT / f"{s.n:02d}_{s.part}.svg"; date = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    if f.exists():
        m = re.search(r"<!-- issue (\w+) (\S+) -->", f.read_text())
        if m and m.group(1) == h: date = m.group(2)
    s.title_block(rows, date, h[:6]); s.issue = h; return h, date


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("which", nargs="*", type=int); ap.add_argument("--png", default=""); a = ap.parse_args()
    d = Data(); OUT.mkdir(exist_ok=True); bad = 0
    for n in a.which or sorted(SHEETS):
        s, rows = SHEETS[n](d); name = f"{n:02d}_{s.part}"; h, date = finish(d, s, rows)
        for w in s.check(): print(f"  sheet {n}: {w}"); bad += 1
        (OUT / f"{name}.svg").write_text(s.svg().replace("<rect", f"<!-- issue {h} {date} -->\n<rect", 1)); s.pdf(OUT / f"{name}.pdf")
        if a.png:
            import pymupdf
            Path(a.png).mkdir(parents=True, exist_ok=True); pymupdf.open(OUT / f"{name}.pdf")[0].get_pixmap(dpi=110).save(Path(a.png) / f"{name}.png")
        print(f"sheet {n}: {name}, {len(s.items)} strokes and words", flush=True)
    if bad: print(f"{bad} places where words and lines meet")


if __name__ == "__main__":
    main()
