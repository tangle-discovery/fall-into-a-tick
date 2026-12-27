#!/usr/bin/env python3
"""Pack build/crew/*.glb for the page: build/page/coarse.bin and build/page/fine.bin.  python page/tools/pack_crew.py [--fresh]   (PACK_TO=0: only the far level)
The work is in pack_crew.mjs (meshoptimizer speaks JavaScript); this only finds node and the angles crew/pose.py turned each group by."""
import json, os, subprocess, sys
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, R)
from crew.pose import POSE
env = dict(os.environ, POSE=json.dumps(POSE)); env.setdefault("PACK_WORKERS", "3"); env.setdefault("PACK_RAYS", "20")
# the far level first and written at once, then the fine ones: the page has something to show early. Parts that have not changed come out of build/tmp/pack.
for to in ([env["PACK_TO"]] if "PACK_TO" in env else ["0", "2"]):
    r = subprocess.run(["node", "--max-old-space-size=12000", os.path.join(R, "page/tools/pack_crew.mjs"), *sys.argv[1:]], env=dict(env, PACK_TO=to), cwd=R).returncode
    if r: sys.exit(r)
    if "--fresh" in sys.argv: sys.argv.remove("--fresh")
