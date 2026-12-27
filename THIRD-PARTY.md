# Whose work is in here

Our own work is `MIT OR Apache-2.0`. What is listed below is not ours, is not relicensed by us, and keeps its own terms. Earlier texts of the team named other licences (CERN-OHL-P-2.0 for the shapes, CC BY 4.0 for the words); both are replaced by MIT or Apache-2.0.

## The watch itself

The movement is designed by ETA SA and, before that, Unitas and FHF. We drew our own copy from numbers and drawings they have published. **We claim no right to their design, names or drawings,** and they have nothing to do with this. If you want to make or sell something after it, ask yourself first what is still protected where you live. None of their sheets is in this repository; here is where to read them:

| Sheet | Where |
|---|---|
| FHF/Unitas data sheet 6497, 6498, sheet UT 6.1, 1981 | [clubderelojeria.com](http://www.clubderelojeria.com/comunicaciones/F/FHF/FHF%206497,%206498.pdf) |
| ETA Manufacturing Information IH 6497-1, version 10, 2012 | [masteroftime.ch](http://www.files.masteroftime.ch/6497-1%20ETA%20Manufacturing%20information.pdf) |
| ETA Technical Communication CT 6497-1 FDE 482160, version 10, 2016 | [horotec.ch](https://horotec.ch/medias/article/documents/6966b2f308bb3_TECH_ETA.6497-1.pdf), later issue at [ETA](https://portal.eta.ch/en/technicaldocuments/index/pdf/id/1792/) |

`cad/measured/outlines.json` holds points in millimetres that a program read off the drawings of the last sheet. `cad/measure_sheet.py` is that program; give it the sheet and it reads them again. `validation/outside/*.csv` and `*.json` hold sizes read the same way, each file with its source in the first lines.

## Measurements of real watches

Numbers only, each with its link in the file. No picture or text page is copied.

- B. Naperkoski, *Exploring the dynamics of a mechanical watch lever escapement*, Virginia Tech, 2022 ([thesis](https://vtechworks.lib.vt.edu/server/api/core/bitstreams/de16823f-d950-46e5-997c-22a892498e8f/content)): weights, a balance spinning down, a filmed watch.
- Owners and repairers who posted readings of their own watches on [watchrepairtalk.com](https://www.watchrepairtalk.com/) and other forums; [17jewels.info](https://17jewels.info/).
- [watchmaking.io](https://www.watchmaking.io/2022/02/2-taking-measurements-6498-calibre.html), measurements of a 6498 (page under CC BY-SA 4.0; we took counts and sizes).
- Witschi Electronic, training course and handbook; Rolex SA, US 11392091 B2; and the others named in `validation/outside/` and `validation/REPORT.md`.

## Words of others

- `frontier.jsonl`, `edge.md`, `faults.md` and `analysis/SOURCES.md` quote short passages from books, papers, patents and letters from 1845 to today. They belong to their authors, and each stands with author, title, year and page. Patents by Patek Philippe, Rolex, ETA and others are named as earlier work; nothing here is a licence to use them.
- `LOOK.md` describes surfaces from photographs. It links them. None is in this repository.
- The test of the printed version uses sizes measured on [Jacques Favre's printed lever clock](https://jacprog.github.io/swissLever/mov.xhtml). His model is not here.

## In the page

`page/index.html` carries these inside itself; their notices stand at its end.

- **[three.js](https://threejs.org) 0.188**, Copyright © 2010-2026 three.js authors, MIT.
- **[meshoptimizer](https://github.com/zeux/meshoptimizer) 1.3**, the decoder, Copyright (c) 2016-2026 Arseny Kapoulkine, MIT. `check/whole_glb.mjs` uses the copy inside the page.
- **[Routed Gothic](https://webonastick.com/fonts/routed-gothic/)**, Copyright (c) 2017 Darren Embry, SIL Open Font License 1.1. The three files are in `page/fonts/` with the licence, [`LICENSE-routed-gothic.md`](page/fonts/LICENSE-routed-gothic.md). The page holds a smaller set of its letters.

`esbuild` (MIT) builds the page and is not in it.

## Programs you need to build it again

Not in this repository, each under its own licence: Open CASCADE through [build123d](https://github.com/gumyr/build123d), manifold3d, shapely, numpy, scipy, numba, ezdxf, Pillow, PyMuPDF (AGPL-3.0), gmsh (GPL), CalculiX (GPL), Blender (GPL). `requirements.txt` and `setup.sh` name them.
