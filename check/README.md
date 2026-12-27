# The second look

Programs written by the AI agent that packed this repository, not by the ones that drew the watch, except where said. Results are from 27 December 2026.

| | |
|---|---|
| `take_out.py` | takes one piece out of `cad/whole-watch.glb` as a mesh. Needs only Python 3 |
| `steps.py . out.json` | opens every STEP file below a folder and writes what is in it: solids, closed or not, valid or not, volume, box. Our result: `steps.json`, 143 files |
| `overlap.py cad/step/movement.step.gz out.json` | cuts every pair of the 100 parts against each other. Our result: `overlap.json`, 4,950 pairs, 56 overlaps, 55 of them wanted and listed in `cad/fits.json`: press fits, rivets, screws in their holes, teeth that touch |
| `second_look.py . -4.29 -10.11` | weight and inertia of the balance from its STEP files |
| `spring_mesh.py`, `whole_glb.mjs` | made `cad/whole-watch.glb`: the hairspring from its STEP file, all else out of the packed data of the page. `node check/whole_glb.mjs page/index.html spring.json out.glb` |

The Python programs need Open CASCADE for Python: `pip install cadquery-ocp`. They stop after 45 seconds and go on where they stopped when you start them again; `SECONDS_MAX=600` gives them more.

**What `steps.json` shows.** `not_valid` is 1 for the two rubies of the lever and for the files that contain them. The kernel's check finds fault with them; they are closed and have the right volume.

**The dense watch.** It shows the state of the page, 266 pieces of 211 kinds, about an hour older than the final part list. Its points lie within 0.012 mm of the shapes the page was packed from. Edges are open in three kinds: the regulator index, the main plate (3 edges) and the hairspring, whose faces are not joined. `cad/whole-watch.csv` counts them.
