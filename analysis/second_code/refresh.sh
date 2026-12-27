#!/bin/sh
# Run the second code again after movement.yaml, build/geometry.json or engine/ has changed, and compare it with the live engine.
#   sh refresh.sh           about 20 s of work, a minute or more when the machine is shared. Tables whose inputs have not changed are kept
#   sh refresh.sh --fine    also the slow questions: finer steps, finer meshes, denser tables, other friction. Several minutes
cd "$(dirname "$0")" || exit 1
said=$(node live.mjs 2>&1) || { echo "$said" | tail -n 8; echo "live.mjs stopped"; exit 1; }
echo "$said" | tail -n 1
# one process, so that the libraries load once; each script can also be run by itself
python - "$@" <<'PY' || exit 1
import contextlib, io, runpy, sys, time
sys.path.insert(0, ".")
for m in ("hand", "escapement2", "hairspring2", "rate2", "hand"):      # hand.md quotes one number of escapement2.py, so it is written again at the end
    t, out = time.time(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out): runpy.run_path(m + ".py", run_name="__main__")
    except (Exception, SystemExit) as e:
        print("\n".join(out.getvalue().splitlines()[-8:])); print(f"{m}.py stopped: {type(e).__name__} {e}"); sys.exit(1)
    print(f"{m}.py  {time.time()-t:.0f} s", flush=True)
PY
python compare.py
