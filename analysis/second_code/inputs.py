"""Read movement.yaml (and build/overrides.json) for the second code. Own reader on purpose: nothing here is shared with watch/ or engine/.

Everything comes back in SI units: m, rad, kg, s, N, Pa.
"""
import json
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[2]
G = 9.81  # m/s2


def raw(use_overrides=True):
    d = yaml.safe_load((ROOT / "movement.yaml").read_text())
    ov = ROOT / "build" / "overrides.json"
    if use_overrides and ov.exists():
        for key, val in json.loads(ov.read_text()).items():
            node = d
            *path, last = key.split(".")
            for p in path:
                node = node[p]
            node[last]["v"] = val
    return d


UNIT = {"mm": 1e-3, "deg": 3.141592653589793 / 180, "mg*cm2": 1e-10, "N*mm": 1e-3, "GPa": 1e9, "mg": 1e-6,
        "ug*cm": 1e-11, "g/cm3": 1e3, "1/h": 1 / 3600, "h": 3600.0, "N*m*s": 1.0, "N*m*s2": 1.0, None: 1.0}


def si():
    out = {}
    for g, rows in raw().items():
        out[g] = {}
        for k, r in rows.items():
            v, u = r["v"], r.get("unit")
            if isinstance(v, (int, float)) and u not in UNIT:
                if g not in GROUPS: continue                    # a row nobody here reads; using it is then a KeyError
                raise KeyError(f"movement.yaml {g}.{k}: unit {u!r} not known to the second code")
            out[g][k] = v * UNIT[u] if isinstance(v, (int, float)) else v
    return out


def src(group, key):
    r = raw()[group][key]
    return r["src"]


GROUPS = ("beat", "mainspring", "train", "train_pivots", "escapement", "balance", "hairspring")


def _mark(d):
    import hashlib
    geo = json.loads((ROOT / "build" / "geometry.json").read_text())["escapement"]
    num = lambda v: float(v) if isinstance(v, int) and not isinstance(v, bool) else [num(x) for x in v] if isinstance(v, list) else v
    return hashlib.sha1(json.dumps([{g: {k: num(r["v"] if isinstance(r, dict) else r) for k, r in d[g].items()} for g in GROUPS}, geo], sort_keys=True).encode()).hexdigest()[:12]


def stamp():
    """Short mark of every number the second code depends on, kept in each result file so an old result is noticed."""
    return _mark(raw())


def stamp_params():
    """The same mark taken from build/params.json, which is what the live engine reads. Different: python -m watch.params has not been run."""
    return _mark(json.loads((ROOT / "build" / "params.json").read_text()))


def live_mark(live):
    """Mark of the live engine's answers, whatever source text gave them."""
    import hashlib
    return hashlib.sha1(json.dumps({k: v for k, v in live.items() if k != "engine"}, sort_keys=True).encode()).hexdigest()[:12]


if __name__ == "__main__":
    import sys
    print(stamp_params() if "--params" in sys.argv else stamp())
