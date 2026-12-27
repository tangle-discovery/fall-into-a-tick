#!/usr/bin/env python
"""Photograph the finish bench. shoot.py OUT.png [WxH] [hash], for example: shoot.py /tmp/a.png 1000x800 'scene=wall&level=1'"""
import subprocess, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
here = Path(__file__).resolve().parent; out = Path(sys.argv[1]); w, h = map(int, (sys.argv[2] if len(sys.argv) > 2 else '1000x750').split('x'))
src = 'bench.js'
for k in ('stone', 'fathom'):
    if '--' + k in sys.argv: sys.argv.remove('--' + k); src = k + '.js'
subprocess.run([here / '../node_modules/.bin/esbuild', here / src, '--loader:.glb=binary', '--target=es2022', '--bundle', '--format=esm', f'--outfile={here}/out.js', '--log-level=error', '--define:globalThis.WITHRUBY=1'], check=True)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/nix/profile/bin/chromium', args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--allow-file-access-from-files'])
    for i, hsh in enumerate(sys.argv[3:] or ['']):
        p = b.new_page(viewport={'width': w, 'height': h}); p.on('console', lambda m: print(m.type, m.text[:1500])); p.on('pageerror', lambda e: print('PAGE ERROR', e))
        p.goto(wait_until='commit', url=(here / 'index.html').as_uri() + '#' + hsh); p.wait_for_selector('body[data-done]', timeout=560000, state='attached')
        f = out if i == 0 else out.with_stem(out.stem + f'-{i}'); p.screenshot(path=f, timeout=120000); print(f); p.close()
    b.close()
