#!/usr/bin/env python3
"""Rebuild everything from movement.yaml, or make another watch.

    python make.py                                    rebuild all: shapes, CAD, tables, page, checks
    python make.py --set beat.beats_per_hour=21600    another watch, same steps, same checks
    python make.py --variant variants/beat-21600.yaml another watch from a file of changes
    python make.py --only shapes,page                 some steps
    python make.py --list                             what the steps are

A step that fails stops the build and says why. Values passed with --set are written to build/overrides.json, so every
later step (and check.sh) sees the same watch. Run with --reset to go back to the published 6497-1.
"""
import argparse, json, os, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
PY = sys.executable
NODE = shutil.which("node") or "node"

STEPS = [
    # name, what it makes, commands
    ("shapes", "numbers and 2D profiles: build/params.json, build/geometry.json", [
        [PY, "-m", "watch.params"], [PY, "-m", "watch.escapement_geometry"],
        [PY, "-m", "watch.hairspring_geometry"], [PY, "-m", "watch.layout"]]),
    ("cad", "every part: STEP, GLB, STL, DXF, masses, parts.csv", [[PY, "cad/build.py"]]),
    ("crew", "the whole machine, every piece dense and closed: build/crew, crew/layout.json, parts.csv", [
        [PY, "crew/refdump.py"], [PY, "crew/layout.py"], [PY, "crew/build.py"], [PY, "crew/parts_list.py"], [PY, "crew/step.py"], [PY, "crew/keyless_moves.py"], [PY, "crew/order.py"], [PY, "crew/assemble.py"]]),
    ("drawings", "ten sheets for a shop, limits and finish on them: drawings/sheets", [[PY, "drawings/draw.py"]]),
    ("run", "the watch run in node: positions, winding, isochronism, efficiency, one tick", [
        [NODE, "engine/run.mjs", "--table", "all"]]),
    ("page", "page/index.html, one file", [[PY, "page/tools/pack_crew.py"], [NODE, "page/build.mjs"]]),
    ("check", "the headline numbers against validation/headlines.json", [["bash", "check.sh"]]),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", action="append", default=[], metavar="key=value")
    ap.add_argument("--variant", default="", metavar="FILE", help="a yaml file of key: value changes; starts from the published watch")
    ap.add_argument("--only", default="")
    ap.add_argument("--skip", default="")
    ap.add_argument("--reset", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.list:
        for n, what, _ in STEPS:
            print(f"{n:8s} {what}")
        return 0
    BUILD.mkdir(exist_ok=True)
    ov = BUILD / "overrides.json"
    if (a.reset or a.variant) and ov.exists():
        ov.unlink()
    if a.variant:
        import yaml
        d = yaml.safe_load(Path(a.variant).read_text()) or {}
        bad = [k for k, v in d.items() if isinstance(v, dict) and k != "about"]
        if bad:
            sys.exit(f"{a.variant}: write changes as dotted keys, one a line (beat.beats_per_hour: 21600), not as a block: {', '.join(bad)}")
        d.pop("about", None)
        ov.write_text(json.dumps(d, indent=1) + "\n")
    if a.set:
        d = json.loads(ov.read_text()) if ov.exists() else {}
        for kv in a.set:
            k, eq, v = kv.partition("=")
            if not eq:
                sys.exit(f"--set wants key=value, got {kv!r}")
            try:
                v = json.loads(v)
            except ValueError:
                pass
            d[k] = v
        ov.write_text(json.dumps(d, indent=1) + "\n")
    if ov.exists():
        print("this build differs from movement.yaml by:", ov.read_text().strip())
    only = {s for s in a.only.split(",") if s}
    skip = {s for s in a.skip.split(",") if s}
    unknown = (only | skip) - {s[0] for s in STEPS}
    if unknown:
        sys.exit(f"no such step: {', '.join(sorted(unknown))}. Try --list")
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    for name, what, cmds in STEPS:
        if (only and name not in only) or name in skip:
            continue
        t = time.time()
        print(f"\n== {name}: {what}", flush=True)
        for c in cmds:
            r = subprocess.run(c, cwd=ROOT, env=env)
            if r.returncode:
                print(f"\nSTOPPED at {name}: {' '.join(Path(x).name if '/' in x else x for x in c)} failed with code {r.returncode}.\n"
                      "The message above says which part cannot be made with these numbers. Nothing after this step was rebuilt.", file=sys.stderr)
                return r.returncode
        print(f"-- {name} done in {time.time()-t:.0f} s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
