#!/usr/bin/env python3
"""The first picture of the page: a still of the page's own live view on the bench, one for tall screens and one for wide ones.
    python page/plate.py [tall] [wide]        reads page/index.html (or $PLATE_PAGE), writes page/src/plate/; then build again
The live camera keeps the short side of the screen, so the tall picture is taller than any phone and the wide one wider than any desk."""
import base64, io, json, os, shutil, sys
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
HERE = Path(__file__).resolve().parent; OUT = HERE / "src/plate"; PAGE = Path(os.environ.get("PLATE_PAGE", HERE / "index.html")); STRIP = 132
SHOTS = {"portrait": (390, 900, 2.0), "landscape": (1750, 700, float(os.environ.get("PX", "1.25")))}; want = sys.argv[1:] or ["tall", "wide"]; names = {"tall": "portrait", "wide": "landscape"}
meta = json.loads((OUT / "plate.json").read_text()) if (OUT / "plate.json").exists() else {}
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
    for w in want:
        n = names[w]; W, H, px = SHOTS[n]; t = b.new_context(viewport=dict(width=W, height=H + STRIP + (0 if W < 900 else 22)), offline=True).new_page(); t.on("pageerror", lambda e: print("ERROR", e)); t.set_default_timeout(1200000)
        t.goto(PAGE.as_uri() + f"#depth=0&t=.05&px={px}", wait_until="load"); t.wait_for_function("document.documentElement.dataset.ready==='1'")
        size, url = t.evaluate("() => { ONE_TICK.live.paint(); const c = document.getElementById('gl'); return [[c.width, c.height, ONE_TICK.view.W, ONE_TICK.view.H], c.toDataURL('image/png')]; }")
        im = Image.open(io.BytesIO(base64.b64decode(url.split(",")[1]))).convert("RGB"); im.save(OUT / f"{n}.webp", quality=80, method=6); meta[n] = dict(plate=f"{n}.webp", size=[im.width, im.height], view=[im.width, im.height], layers=[]); print(n, size, im.size, (OUT / f"{n}.webp").stat().st_size)
    b.close()
(OUT / "plate.json").write_text(json.dumps(meta, indent=1) + "\n")
