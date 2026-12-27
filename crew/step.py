#!/usr/bin/env python3
"""STEP files by subsystem and one of the whole: cad/step/<subsystem>.step.gz and cad/step/movement.step.gz, AP214, mm, names, colours, places.

    python crew/step.py

In them: the exact bodies of the 100 measured parts, from cad/parts.py, sorted by who builds them in crew/ (crew/layout.json).
Not in them: what only the crew's finer machine has (true threads, engraving, dial and hands, screws of the balance, shellac, oil). Those solids are closed
meshes in build/crew/*.npz, made by python crew/build.py, and no exact bodies. The head of every STEP file names the kinds it lacks. The bench has no file.
gunzip one of these before you open it. The single parts in cad/step/parts/ are plain .step files.
"""
import os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [R + "/cad", R]
import export
from watch.layout import CannotBeMade

if __name__ == "__main__":
    try: export.main(("step",))
    except CannotBeMade as e: sys.exit(f"crew/step.py: this watch cannot be made: {e}")
