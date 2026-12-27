#!/bin/bash
# The light install: what `python make.py` and `./check.sh quick` need, in this folder only, no root.
#   bash setup_light.sh && . .venv/bin/activate && python make.py --variant variants/beat-21600.yaml
# Needs Python 3.11 to 3.13 with venv, Node 20 or newer, and a network once. setup.sh is the full one (Blender, solvers, browser).
set -e; cd "$(dirname "$0")"
command -v node >/dev/null || { echo "Node 20 or newer is missing: https://nodejs.org"; exit 1; }
[ -d .venv ] || python3 -m venv .venv
. .venv/bin/activate
python -c 'import sys; v=sys.version_info[:2]; sys.exit(0 if (3,11)<=v<=(3,13) else f"Python {v[0]}.{v[1]}: the CAD library has wheels for 3.11 to 3.13")'
pip install -q -r requirements.txt
(cd page && npm ci --no-audit --no-fund --loglevel=error)
# A machine without a screen has no libGL and no libX11. The CAD kernel asks for them when it loads and never draws with them here,
# so give it empty ones: every function they lack, doing nothing.
if ! python -c 'import build123d' 2>/dev/null; then
  pip install -q pyelftools; command -v cc >/dev/null || pip install -q ziglang
  python - <<'P'
import importlib.util, pathlib, shutil, subprocess, sys, tempfile
from elftools.elf.elffile import ELFFile
root = pathlib.Path(importlib.util.find_spec("OCP").origin).parent.parent
home = next(root.glob("cadquery_ocp*.libs")); want, have, need = set(), set(), set()
for lib in [*home.glob("*.so*"), *root.glob("OCP/*.so")]:
    with open(lib, "rb") as f:
        e = ELFFile(f); need |= {t.needed for t in e.get_section_by_name(".dynamic").iter_tags("DT_NEEDED")}
        for y in e.get_section_by_name(".dynsym").iter_symbols():
            (want if y["st_shndx"] == "SHN_UNDEF" else have).add(y.name)
gone = [n for n in need if n.startswith(("libGL", "libEGL", "libX", "libxcb", "libOpenGL")) and not (home / n).exists()
        and subprocess.run([sys.executable, "-c", f"import ctypes; ctypes.CDLL('{n}')"], capture_output=True).returncode]
names = sorted(n for n in want - have if n.startswith(("X", "gl", "egl", "_X")))
code = "".join(f"long {n}(void){{return 0;}}\n" for n in names)
cc = ["cc"] if shutil.which("cc") else [sys.executable, "-m", "ziglang", "cc"]
with tempfile.TemporaryDirectory() as t:
    c = pathlib.Path(t) / "none.c"; c.write_text(code)
    for n in gone: subprocess.run([*cc, "-shared", "-fPIC", "-w", "-fno-builtin", f"-Wl,-soname,{n}", "-o", home / n, c], check=True); print("no", n, "here: an empty one stands in, the CAD does not draw")
P
  python -c 'import build123d'
fi
echo "ready. next:  . .venv/bin/activate && python make.py --list"
