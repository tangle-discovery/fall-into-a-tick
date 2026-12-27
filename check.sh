#!/usr/bin/env bash
# Recompute the headline numbers from source and fail when one has drifted. Under ten minutes on four cores.
#   ./check.sh          everything
#   ./check.sh quick    no CAD, no tolerance runs, second code compared but not worked out again
# On a clean clone it makes its own small Python environment first (setup_light.sh, needs a network once).
set -uo pipefail
cd "$(dirname "$0")"
quick=0; [ "${1:-}" = quick ] && quick=1
have() { python -c 'import numpy, scipy, shapely, yaml, build123d' >/dev/null 2>&1; }
if [ -d .venv ]; then . .venv/bin/activate; elif [ -f "$HOME/shop/env.sh" ]; then . "$HOME/shop/env.sh"; fi
if ! have; then echo "Python packages are missing: running setup_light.sh"; bash setup_light.sh && . .venv/bin/activate || { echo "setup_light.sh failed, nothing was checked"; exit 1; }; fi
export PYTHONPATH="$PWD" OMP_NUM_THREADS=1
t0=$SECONDS; tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT; n=0; names=(); jobs_max=$(( $(nproc 2>/dev/null || echo 2) ))
one() { local i=$1; shift; local t=$SECONDS; "$@" >"$tmp/$i.out" 2>&1; echo "$? $((SECONDS-t))" >"$tmp/$i.rc"; }
run() { local what=$1; shift; n=$((n+1)); names[n]=$what; while [ "$(jobs -rp | wc -l)" -ge "$jobs_max" ]; do wait -n 2>/dev/null || sleep .2; done; one $n "$@" & }
shown=0; fail=0
join() { wait; while [ $shown -lt $n ]; do shown=$((shown+1)); read -r rc sec <"$tmp/$shown.rc" || { rc=99; sec=0; }
  if [ "$rc" = 0 ]; then printf 'ok      %-68s %4ds\n' "${names[shown]}" "$sec"; else printf 'FAILED  %-68s %4ds\n' "${names[shown]}" "$sec"; tail -25 "$tmp/$shown.out" | sed 's/^/        /'; fail=1; fi; done; }
if1() { [ -f "$1" ]; }

# 1. shapes, one after the other: each reads what the last one wrote
run "numbers load, train ratio closes on the beat"             python -m watch.params; join
run "the escapement solves: lock, drop, draw, lift"            python -m watch.escapement_geometry; join
for m in hairspring_geometry layout; do run "shapes: $m" python -m watch.$m; join; done
[ $fail = 0 ] || { echo; echo "STOPPED: these numbers do not make a watch, see above"; exit 1; }
# 2. the runs, side by side
run "the watch runs: positions, winding, tick, efficiency"     node engine/run.mjs --table all
for t in tests/*.mjs; do if1 "$t" && run "test $(basename "$t")" node "$t"; done
if1 analysis/edge_run.mjs && run "the edge question"           node analysis/edge_run.mjs
if [ $quick = 0 ]; then
  run "the filmed watch, taken apart"                          node validation/filmed_watch.mjs
  for t in tolerances/*_stack.py; do if1 "$t" && run "tolerances: $(basename "$t")" python "$t"; done
  run "tolerances: 8, 23, 38 C and air pressure, engine against hand" node tolerances/climate.mjs
  run "tolerances: a knock on the wrist, with and without guard pin"  node tolerances/shock.mjs
  run "gear train: drawn teeth, live module, analysis/train/README"   python -m analysis.train.train
  if1 cad/check_fits.py && run "every pair of parts: fits and clearances" python cad/check_fits.py
fi
join
if [ $quick = 0 ]; then
  run "the whole machine: every piece made again, closed"      python crew/build.py; join
  run "the whole machine: no clash, nothing floats"            python crew/assemble.py
  run "the whole machine: comes apart piece by piece"          python crew/order.py
  join
fi
# 3. what reads those runs
[ $quick = 1 ] && run "second code against the live engine, as last run" python analysis/second_code/compare.py
if [ $quick = 0 ]; then
  run "second code worked out again, against the live engine"  sh analysis/second_code/refresh.sh
  run "wear: what goes first, analysis/wear/README"            python -m analysis.wear.wear
  run "wear: mainspring, a fall, click spring"                 python -m analysis.wear.fatigue
  run "wear: ten years of oil, year by year"                   node analysis/wear/oil.mjs
  if1 analysis/fe/check.py && run "finite elements: hand formula and coarse mesh against the stored table" python analysis/fe/check.py
fi
run "against outside measurements: report and page rows"       node validation/compare_outside.mjs
if1 tests/build_order.py && run "every part goes in once, and in a possible order" python tests/build_order.py
if1 tests/drawings.py && run "every dimension on the drawings equals the data"      python tests/drawings.py $([ $quick = 1 ] && echo --quick)
join
run "claims against fresh numbers"                             python validation/check_headlines.py
run "numbers inside sentences"                                 python validation/words.py
run "the repository itself: page, sources, privacy"            python tests/repo_checks.py
join
python validation/check_headlines.py | tail -45
echo; [ $fail = 0 ] && echo "ALL GOOD in $((SECONDS-t0)) s" || echo "SOMETHING FAILED, see above ($((SECONDS-t0)) s)"
exit $fail
