#!/usr/bin/env python3
"""Checks on the repository itself: the page is one small file that asks the network for nothing, no private data, numbers agree."""
import json, re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
bad = []
def need(ok, what):
    print(("ok      " if ok else "FAILED  ") + what)
    if not ok: bad.append(what)

page = ROOT / "page/index.html"
html = page.read_text(errors="replace") if page.exists() else ""
need(page.exists() and page.stat().st_size < 7e6, f"page/index.html is one file under 7 MB ({page.stat().st_size/1e6 if page.exists() else 0:.2f} MB)")
need(not re.search(r"""(?:src|href)\s*=\s*["']?https?://[^"'>]+\.(?:js|css|png|jpe?g|webp|avif|woff2?|glb)""", html), "page loads no outside script, style, picture or font")
need(not re.search(r"(?:fetch|importScripts|XMLHttpRequest|WebSocket|EventSource)\s*\(\s*[\"'`](?:https?|wss?):", html), "page opens no connection")
need("data:image/" in html, "page carries its first picture inside itself")

files = subprocess.check_output(["git", "ls-files"], cwd=ROOT, text=True).split("\n")
mail = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}")
key = re.compile(r"(?:api[_-]?key|secret|token|passwd|password)\s*[=:]\s*[\"']?[A-Za-z0-9_\-]{16,}", re.I)
home = re.compile(r"/home/\w+/|/Users/\w+/")
hits = []
for f in files:
    p = ROOT / f
    if not f or not p.is_file() or p.suffix in {".step", ".glb", ".stl", ".3mf", ".npz", ".gz", ".zip", ".bin", ".mp4", ".png", ".webp", ".avif", ".jpg", ".pdf", ".woff2", ".blend"} or f.startswith("tests/repo_checks"): continue
    t = p.read_text(errors="replace")
    if f == "page/index.html" or f.endswith("package-lock.json"): t = t[:200000]
    hits += [f"{f}: mail address" for m in mail.findall(t) if not re.search(r"noreply\.invalid|@(?:media|keyframes|font-face|import)|\.(?:js|mjs|png)$", m)][:1]
    hits += [f"{f}: looks like a key" for m in key.findall(t)][:1]
    hits += [f"{f}: machine path" for m in home.findall(t)][:1]
for h in hits: print("        " + h)
need(not hits, "no mail addresses, keys or machine paths in tracked files")

for f in ("frontier.jsonl",):
    p = ROOT / f; n = 0; err = ""
    for i, line in enumerate(p.read_text().splitlines() if p.exists() else []):
        if not line.strip(): continue
        try: json.loads(line); n += 1
        except ValueError as e: err = f" line {i+1}: {e}"
    need(n > 0 and not err, f"{f} reads as one JSON object a line ({n} rows{err})")
rows = [json.loads(l) for l in (ROOT / "frontier.jsonl").read_text().splitlines() if l.strip()]
need(all(r.get("claim") and r.get("kind") in {"craft", "settled", "disputed", "lost", "open"} and r.get("source") and r.get("model") for r in rows), "every knowledge row has a claim, a kind, a source and what our model says")
need(not any("not run yet" in json.dumps(r.get("model")) for r in rows), "no knowledge row still says 'not run yet'")
print(f"\n{len(bad)} failed"); sys.exit(1 if bad else 0)
