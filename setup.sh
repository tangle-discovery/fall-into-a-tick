#!/usr/bin/env bash
# The machine shop: CAD, meshing, two structural solvers, magnetics, flow, optics and rendering, with no root needed.
# Everything lands in ~/shop. Rerunning skips what is already there. `. ~/shop/env.sh` puts it on PATH.
set -euo pipefail
S=$HOME/shop; mkdir -p "$S/bin"; cd "$S"
export MAMBA_ROOT_PREFIX=$S/mamba
# Behind a proxy with its own certificate, curl reads it from the environment; mamba and pip must be told.
if [ -n "${CURL_CA_BUNDLE:-}" ]; then export MAMBA_SSL_VERIFY=$CURL_CA_BUNDLE PIP_CERT=$CURL_CA_BUNDLE REQUESTS_CA_BUNDLE=$CURL_CA_BUNDLE; fi
[ -x bin/micromamba ] || curl -fsSL https://conda.anaconda.org/conda-forge/linux-64/micromamba-2.0.5-0.tar.bz2 | tar xj -C "$S" bin/micromamba
cat > env.sh <<'V'
export MAMBA_ROOT_PREFIX=$HOME/shop/mamba
export PATH=$HOME/shop/mamba/envs/cad/bin:$HOME/shop/blender:$HOME/shop/bin:$PATH
export LD_LIBRARY_PATH=$HOME/shop/xlib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-4}
V
M="bin/micromamba create -y -q --channel-priority flexible -c conda-forge"
# cad: build123d on OpenCascade, gmsh, CalculiX and the scientific stack
[ -d mamba/envs/cad ] || $M -n cad python=3.12 ocp gmsh python-gmsh calculix numpy scipy pandas matplotlib meshio trimesh pyvista networkx shapely sympy numba pillow ffmpeg nodejs=22 openblas git-lfs zstd
# fem: FEniCSx, a second structural and field solver that shares no code with CalculiX
[ -d mamba/envs/fem ] || $M -n fem python=3.12 fenics-dolfinx mpich pyvista python-gmsh
mamba/envs/cad/bin/pip install -q build123d ezdxf manifold3d ngsolve bd_warehouse cantera CoolProp pymupdf pypdf beautifulsoup4 opencv-python-headless playwright
if [ ! -x blender/blender ]; then
  V=$(curl -fsSL https://download.blender.org/release/Blender4.2/ | grep -oE 'blender-4\.2\.[0-9]+-linux-x64\.tar\.xz' | sort -V | tail -1)
  mkdir -p blender && curl -fsSL "https://download.blender.org/release/Blender4.2/$V" | tar xJ -C blender --strip-components=1
fi
# Blender's download expects a desktop's X libraries, which a computer without a screen does not have
bin/micromamba install -y -q -n cad -c conda-forge xorg-libx11 xorg-libxi xorg-libxxf86vm xorg-libxfixes xorg-libxrender xorg-libsm xorg-libice libxkbcommon libgl libegl
# Only the graphics libraries go on the library path, so nothing else on the computer changes behaviour.
mkdir -p xlib; for l in GL GLX GLdispatch EGL X11 X11-xcb Xi Xxf86vm Xfixes Xrender Xext SM ICE xcb Xau Xdmcp xkbcommon uuid; do for f in mamba/envs/cad/lib/lib$l.so.*; do [ -e "$f" ] && ln -sf "$S/$f" xlib/; done; done
bin/micromamba clean -a -y -q || true
# look PAGE.html [OUTDIR]: what a visitor sees, on a phone and a large screen, while it moves; prints page errors and size
cat > bin/look <<'L'
#!/usr/bin/env python
import os, sys, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
page, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2] if len(sys.argv) > 2 else 'look'); out.mkdir(parents=True, exist_ok=True)
exe = shutil.which('chromium') or '/nix/profile/bin/chromium'
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=exe, args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
    for name, w, h, phone in (('phone', 390, 844, True), ('large', 1440, 900, False)):
        c = b.new_context(viewport={'width': w, 'height': h}, has_touch=phone, is_mobile=phone, ignore_https_errors=True, offline=True)
        t = c.new_page(); t.on('pageerror', lambda e, n=name: print(n, 'ERROR', e)); t.on('request', lambda r, n=name: r.url.startswith('http') and print(n, 'NETWORK', r.url))
        t.goto(page.as_uri(), wait_until='load')
        for s in (1, 3, 6): t.wait_for_timeout(1000 * (s - (0 if s == 1 else 1 if s == 3 else 3))); t.screenshot(path=out / f'{name}-{s}s.png')
        c.close()
    b.close()
print(f'{page.stat().st_size / 2**20:.2f} MB; pictures in {out}/')
L
chmod +x bin/look
. ./env.sh
python - <<'P'
import build123d, gmsh, scipy, trimesh, pyvista, ngsolve
b = build123d.Box(10, 20, 30); assert abs(b.volume - 6000) < 1e-6
print('build123d', build123d.__version__, 'gmsh', gmsh.__version__, 'ngsolve', ngsolve.__version__)
P
(ccx -v || true) | grep Version; mamba/envs/fem/bin/python -c "import dolfinx; print('dolfinx', dolfinx.__version__)"
echo '<h1>shop</h1>' > /tmp/look.html && look /tmp/look.html /tmp/look
blender --version | head -1; node --version; du -sh "$S"
