#!/usr/bin/env bash
# The heavy runs, one after another: about 25 min on two idle cores. Everything else reads what they leave in analysis/fe/out.
#   analysis/fe/run.sh            all
#   analysis/fe/run.sh cock movement    only these
cd "$(dirname "$0")/../.."; . "$HOME/shop/env.sh"; export OMP_NUM_THREADS=2
[ $# = 0 ] && { python analysis/fe/solids.py; set -- fork escape balance pallet_bridge cock train_bridge barrel_bridge plate movement hairspring blows knock; }
for p in "$@"; do case $p in
  fork|escape|balance) python analysis/fe/modes.py $p;; hairspring|knock) python analysis/fe/$p.py;; blows) node analysis/fe/blows.mjs;; *) python analysis/fe/plates.py $p;; esac; done
