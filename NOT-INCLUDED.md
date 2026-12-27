# What is not in this repository

## Never made

- The watch. There is no hardware, and we measured none.
- A case, a strap and a glass. The dial and hands are drawn, as meshes only.
- STEP files of 106 of the 206 kinds of part: dial, hands, screws of the balance, bridle of the mainspring, setting lever pins, drops of oil, inks. `parts-and-files.csv` says which.
- Workshop drawings of the bridges, screws, winding and setting parts, and of the centre and third wheel.
- `remix/print20/numbers.md`, a list of every number of the printed version with its source.
- Finite element runs of the last lever, and a calculated sound.

## Left out

- The recordings and conversations of the agents, the task they were given, their working rules, their diary (`making/`) and their list of choices (`decisions.jsonl`). Where a text still names one of these, it means a file that is not here.
- The history of the work as single commits. The short hashes in `faults.md`, in `crew/faults-of-the-dense-model.md` and in a few reports belong to it. Several texts say that a prediction was committed before its run. Without the history you cannot check that here: the order is the team's own word.
- ETA's and Unitas's sheets, the books, the photographs. Links are in [`THIRD-PARTY.md`](THIRD-PARTY.md), [`analysis/SOURCES.md`](analysis/SOURCES.md) and [`LOOK.md`](LOOK.md).
- Files that the programs write again: `build/crew/` (the dense parts, `python crew/build.py`), `build/page/`, `node_modules/`, the STEP files of the printed escape wheel and of the whole printed machine (19 MB, `python remix/print20/build.py`).

## Changed

- `page/index.html` is the team's last page. Two packed blocks inside it were packed again as ordinary gzip, because some sites cannot read raw deflate. Unpacked they are the same, byte for byte. One character in the code of its first picture is written as `%2F` instead of `/`; the picture is the same. The notices of the libraries stand at its end. Its name in the browser tab was "One tick", which is the name of another repository of ours; it is "Fall into a tick" now. In two sources a person's forum name was taken out. Nothing else a visitor sees was touched. The programs that build it write gzip now too: `page/build.mjs`, `page/src/pack.js`, `page/src/machine.js`, `page/tools/apart.mjs`, `page/tools/pack_crew.mjs`, `page/tools/section_check.mjs`. They were checked for syntax only. The page was not built again.
- The 100 single STEP parts are unpacked, so that each opens directly. `cad/export.py` writes them that way.
- New: `README.md`, `THIRD-PARTY.md`, this file, `parts-and-files.csv`, `cad/whole-watch.glb` and `.csv`, `check/`, `pictures/`, the two licence files. `pictures/the-tooth-lands.jpg` was one of the team's working pictures.
- Renamed: `crew/ATTACK.md` is now `crew/faults-of-the-dense-model.md`, `validation/outside/brief_check.md` is `validation/outside/common_statements.md`.
- In these files we took out remarks about who works on what, private paths and names of files that are not here, or put plain words for working ones. No number and no other program step was changed: `CONTRIBUTING.md`, `faults.md`, `crew/faults-of-the-dense-model.md`, `crew/LAYOUT.md`, `crew/layout.py`, `crew/parts/fixings.py`, `crew/voice/train_bridges.json`, `movement.yaml` (one reference), `page/README.md`, `page/src/main.js` (a comment), `page/src/shell.html` (the name in the tab), `setup.sh` (comments), `tests/repo_checks.py`, `crew/voice/barrel_bridge.json`, `crew/voice/SOURCES_power.md`, `remix/print20/print20.yaml` (two references), `render/README.md`, `analysis/edge_controls_spring.patch` (its first lines), `analysis/wear/README.md` (one link), `analysis/fe/README.md`, `analysis/hairspring_regleur.md`, `analysis/hand.md`, `analysis/second_code/hand.py`, `validation/outside/README.md`, `validation/outside/arbor_positions.csv`, `validation/outside/common_statements.md`.
- Where the notes say "somebody", "the second code" or "a stranger", they mean AI agents and their programs, not people.

`make.py` and `check.sh` were not run on this copy. `tests/repo_checks.py` needs a git clone, not a downloaded zip.
