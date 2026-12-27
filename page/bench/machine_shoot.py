#!/usr/bin/env python
"""Photograph page/bench/machine.html without a graphics card. machine_shoot.py OUT.png WxH 'hash' ['hash' ...]: OUT-0.png, OUT-1.png ... One browser, closed at the end."""
import base64, http.server, subprocess, sys, tempfile, threading, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
R = Path(__file__).resolve().parents[2]; out = Path(sys.argv[1]); w, h = map(int, sys.argv[2].split("x")); tmp = Path(tempfile.mkdtemp(prefix="mbench")); html = (R / "page/bench/machine.html").read_text(); a, b = html.split("<script type=module>"); js, tail = b.rsplit("</script>", 1)
(R / "page/bench/.machine_entry.js").write_text(js)
try: subprocess.run([R / "page/node_modules/.bin/esbuild", R / "page/bench/.machine_entry.js", "--bundle", "--format=esm", "--target=es2022", f"--outfile={tmp}/m.js", "--log-level=error", f"--alias:#hairspring={R}/engine/hairspring.js"], check=True, cwd=R / "page")
finally: (R / "page/bench/.machine_entry.js").unlink(missing_ok=True)
(tmp / "index.html").write_text(a + '<script type=module src="/m.js"></script>' + tail)
class H(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, p): p = p.split("?")[0]; return str(R / p[1:]) if p.startswith("/build/") else str(tmp / (p[1:] or "index.html"))
    def log_message(self, *a): pass
s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=s.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=shutil.which("chromium") or "/nix/profile/bin/chromium", args=["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
    try:
        for i, k in enumerate(sys.argv[3:] or [""]):
            p = b.new_page(viewport=dict(width=w, height=h)); p.on("console", lambda m: print(m.type, m.text[:1800], flush=True)); p.on("pageerror", lambda e: print("PAGE ERROR", e, flush=True)); p.goto(f"http://127.0.0.1:{s.server_port}/#" + k, wait_until="commit")
            try: p.wait_for_selector("body[data-done]", timeout=600000, state="attached")
            except Exception as e: print("not done", str(e)[:200])
            f = out.with_stem(f"{out.stem}-{i}"); f.write_bytes(base64.b64decode(p.evaluate("document.querySelector('canvas').toDataURL('image/png').split(',')[1]"))); print(f, flush=True); p.close()
    finally: b.close(); shutil.rmtree(tmp, ignore_errors=True)
