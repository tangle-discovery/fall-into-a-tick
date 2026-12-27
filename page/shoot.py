#!/usr/bin/env python
"""Pictures of page/index.html that can be repeated: python page/shoot.py [OUT] [--only depth1] [--live]
Stills use #depth=D&t=S: the watch is run in, then stopped S seconds after the unlocking of the entry stone.
--live also records what a visitor gets: first frame time, frames in six seconds, triangles, draw calls."""
import sys, json, shutil, argparse
from pathlib import Path
from playwright.sync_api import sync_playwright
a = argparse.ArgumentParser(); a.add_argument('out', nargs='?', default='look/page'); a.add_argument('--only', default=''); a.add_argument('--live', action='store_true'); a.add_argument('--size', default=''); a.add_argument('--hash', default=''); a = a.parse_args()
page = Path(__file__).resolve().parent / 'index.html'; out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
SHOTS = {'depth0': 'depth=0&t=0.05', 'depth035': 'depth=0.35&t=0.02', 'depth05': 'depth=0.5&t=0.004', 'depth065': 'depth=0.65&t=0.004', 'depth08': 'depth=0.8&t=0.004', 'depth1': 'depth=1&t=0.004', 'arrive': 'depth=1&t=-0.189'}
if a.hash: SHOTS = {a.only or 'shot': a.hash}
exe = shutil.which('chromium') or '/nix/profile/bin/chromium'
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=exe, args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
    for name, w, h, phone in (('phone', 390, 844, True), ('large', 1440, 900, False)):
        if a.size and a.size != name: continue
        c = b.new_context(viewport={'width': w, 'height': h}, has_touch=phone, is_mobile=phone, offline=True)
        for shot, frag in SHOTS.items():
            if a.only and shot not in a.only.split(','): continue
            t = c.new_page(); t.on('pageerror', lambda e: print(name, shot, 'ERROR', e)); t.on('console', lambda m: m.type in ('error', 'warning') and print(name, shot, m.type, m.text[:600]))
            t.goto(page.as_uri() + '#' + frag, wait_until='load')
            try: t.wait_for_function("document.documentElement.dataset.ready==='1'", timeout=240000)
            except Exception as e: print(name, shot, 'not ready', str(e)[:200])
            t.wait_for_timeout(700); t.screenshot(path=out / f'{name}-{shot}.png', timeout=120000)
            print(name, shot, t.evaluate("JSON.stringify(globalThis.PERF||{})")); t.close()
        if a.live:
            t = c.new_page(); t.on('pageerror', lambda e: print(name, 'live ERROR', e)); t.goto(page.as_uri(), wait_until='load'); t.wait_for_timeout(6000); print(name, 'live', t.evaluate("JSON.stringify(globalThis.PERF||{})")); t.close()
        c.close()
    b.close()
