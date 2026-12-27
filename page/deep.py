#!/usr/bin/env python
"""The last fathom as pictures, for machines without a graphics card and for the seconds the shader needs to compile: page/src/deep/.
The same ray tracer (src/fathom.js) at eighteen places of the tooth over the entry stone, taken from the running engine: it falls,
lands, is drawn from under the stone, slides over the corner and goes. src/deep.js shows them by where the engine's tooth is now.
    python page/deep.py [tall] [wide]        then node page/build.mjs again"""
import base64, io, json, math, os, shutil, sys
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
here = Path(__file__).resolve().parent; out = here / 'src/deep'; out.mkdir(exist_ok=True)
VIEWS = {'tall': (390, 712), 'wide': (780, 404)}; ONLY = [a for a in sys.argv[1:] if a in VIEWS] or list(VIEWS)
# seconds from the landing, then from the jewel strike that ends the rest
POSES = [('land', t) for t in (-.00078, -.00053, -.00036, -.00024, -.00016, -.0001, -.00005, -.00002, .0012)] + [('strike', t) for t in (.0005, .0009, .0012, .0015, .0017, .0026, .0045, .0075, .0104)]
JS = r"""async ([poses, w, h, tall, keep, level]) => {
  const W = ONE_TICK, L = W.live, V = W.view, R = L.renderer, S = W.sim, F = L.deepest.createFathom({ geometry: globalThis.WATCH.geometry, level, scale: 1 }); V.shape(w, h, tall); L.size(w, h, 1); let land = null, strike = null; const eat = () => { for (const e of S.events.splice(0)) { if (e.kind === 'lock' && e.stone === 'entry' && !(e.t - land < .1)) land = e.t; if (e.kind === 'jewel_strikes_notch' && e.stone === 'entry') strike = e.t; } };
  while (S.state.t < 1.2 || land == null || strike == null) { S.step(.001); eat(); } const T = 2 * 3600 / globalThis.WATCH.params.beat.beats_per_hour, f = [];
  let base = land + T; while (base < S.state.t + .002) base += T; let hit = strike; while (hit < base) hit += T;
  const take = flare => { F.render(R, V.camera, { mix: 0 }); for (let i = 0; i < keep; i++) { R.clear(); F.render(R, V.camera, { mix: 1, phi: S.state.phi, psi: S.state.psi, landing: { energy_J: flare ? 1.2e-7 : 0, since: flare ? 0 : 1, gap: Math.max(V.toe().h, 0) }, root: L.move, keep }); } return R.domElement.toDataURL('image/png').slice(22); };
  for (const [k, t] of poses) { const go = (k === 'land' ? base : hit) + t; while (S.state.t < go - 1e-9) { S.step(Math.min(.0005, go - S.state.t)); eat(); } V.jolt = 0; V.place(1); const q = V.toe(); f.push({ s: q.s, h: q.h, png: take(false) }); if (k === 'land' && t > 0) f.push({ flare: true, png: take(true) }); console.log(k, t, q.s.toFixed(4), q.h.toFixed(4)); await new Promise(r => setTimeout(r, 20)); }
  return f; }"""
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=shutil.which('chromium') or '/nix/profile/bin/chromium', args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
    t = b.new_page(viewport={'width': 800, 'height': 700}); t.set_default_timeout(7200000); t.on('pageerror', lambda e: print('ERROR', e, flush=True)); t.on('console', lambda m: print(m.type, m.text[:300], flush=True))
    t.goto(Path(os.environ.get('PLATE_PAGE', here / 'index.html')).as_uri() + '#depth=1&t=0.05&px=0.1&soft=1&fathom=0', wait_until='load'); t.wait_for_function("document.documentElement.dataset.ready==='1'")
    meta = json.loads((out / 'deep.json').read_text()) if (out / 'deep.json').exists() else {}
    for name in ONLY:
        w, h = VIEWS[name]; f = t.evaluate(JS, [POSES, w, h, name == 'tall', int(os.environ.get('KEEP', 3)), int(os.environ.get('LEVEL', 0))]); cols = 6; S = Image.new('RGB', (w * cols, h * math.ceil(len(f) / cols)))
        for i, x in enumerate(f): S.paste(Image.open(io.BytesIO(base64.b64decode(x['png']))).convert('RGB'), (i % cols * w, i // cols * h))
        S.save(out / f'{name}.webp', quality=74, method=6); meta[name] = {'sheet': f'{name}.webp', 'cell': [w, h], 'cols': cols, 'flare': next(i for i, x in enumerate(f) if x.get('flare')), 'at': [None if x.get('flare') else [round(x['s'], 5), round(x['h'], 5)] for x in f]}; print(name, (out / f'{name}.webp').stat().st_size // 1024, 'kB', flush=True)
        (out / 'deep.json').write_text(json.dumps(meta) + '\n')
    b.close()
