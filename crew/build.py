#!/usr/bin/env python3
"""Make every crew part, all builders at once.  python crew/build.py [names]"""
import glob, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); names = sys.argv[1:] or sorted(os.path.basename(f)[:-3] for f in glob.glob(R + "/crew/parts/[a-z]*.py"))
def one(n): t = time.time(); p = subprocess.run([sys.executable, f"crew/parts/{n}.py"], cwd=R, capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=R, OPENBLAS_NUM_THREADS="1")); return n, p.returncode, (p.stdout + ("" if p.returncode == 0 else p.stderr[-900:])).strip(), time.time() - t
bad = 0; kinds = pieces = 0
with ThreadPoolExecutor(int(os.environ.get("JOBS", max(2, min(16, os.cpu_count()))))) as ex:
    for n, rc, txt, t in ex.map(one, names):
        print(f"[{t:5.1f} s] {txt or n}"); bad += rc != 0
        if rc: print(f"  FAILED {n}")
        else: P = json.load(open(f"{R}/build/crew/{n}.json"))["parts"]; kinds += len(P); pieces += sum(len(p["places"]) for p in P.values())
print(f"{len(names) - bad} of {len(names)} subsystems, {kinds} kinds of part, {pieces} pieces"); sys.exit(bool(bad))
