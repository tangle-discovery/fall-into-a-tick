"""Load movement.yaml, the only place a dimension is typed, and hand out plain values.

    python -m watch.params                                   writes build/params.json
    python -m watch.params --set beat.beats_per_hour=21600   another watch
    from watch.params import load;  P = load({"escapement.lock": 1.2});  P["escapement"]["lock"]

Every row in the yaml is {v, unit, src, ref}. Here only v survives, in the same unit. `rows()` keeps the rest.
build/overrides.json ({"a.b": value}, written by make.py) is applied every time anything loads, so every later step sees
the same watch. --set comes on top of it. An unknown name is an error: a silent typo would be a lie.
"""
import argparse, json, sys
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
YAML = ROOT / "movement.yaml"
BUILD = ROOT / "build"
OVERRIDES = BUILD / "overrides.json"


def rows(path=YAML):
    return yaml.safe_load(Path(path).read_text())


def _plain(node):
    if isinstance(node, dict):
        if "v" in node:
            return node["v"]
        return {k: _plain(v) for k, v in node.items()}
    return node


def parse_value(s):
    try:
        return yaml.safe_load(s)
    except yaml.YAMLError:
        return s


def file_overrides():
    """The changes make.py wrote for this build, or nothing."""
    if not OVERRIDES.exists():
        return {}
    try:
        d = json.loads(OVERRIDES.read_text())
    except ValueError as e:
        raise ValueError(f"{OVERRIDES}: not readable as JSON ({e})")
    if not isinstance(d, dict):
        raise ValueError(f"{OVERRIDES}: expected one object of dotted names")
    return d


def load(overrides=None, path=YAML, use_file=True):
    """Nested dict of plain values: movement.yaml, then build/overrides.json, then overrides {"a.b": value}.
    use_file=False gives the published watch whatever the build is set to."""
    P = _plain(rows(path))
    changes = {**(file_overrides() if use_file else {}), **(overrides or {})}
    for key, val in changes.items():
        node, parts = P, key.split(".")
        for p in parts[:-1]:
            if not isinstance(node, dict) or p not in node:
                raise KeyError(f"{key}: no group '{p}' in {YAML.name}")
            node = node[p]
        if parts[-1] not in node:
            near = ", ".join(sorted(node)) if isinstance(node, dict) else ""
            raise KeyError(f"{key}: no such number. This group has: {near}")
        old = node[parts[-1]]
        val = parse_value(val) if isinstance(val, str) else val
        if isinstance(old, (int, float)) and not isinstance(old, bool) and not isinstance(val, (int, float)):
            raise TypeError(f"{key}: expected a number like {old}, got {val!r}")
        node[parts[-1]] = val
    return P


def sets_from_argv(items):
    out = {}
    for it in items or []:
        if "=" not in it:
            raise SystemExit(f"--set wants name=value, got {it!r}")
        k, v = it.split("=", 1)
        out[k.strip()] = parse_value(v)
    return out


def write(P, out=None):
    out = Path(out) if out else BUILD / "params.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(P, indent=1, sort_keys=False) + "\n")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--set", action="append", default=[], metavar="a.b=value")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    P = load(sets_from_argv(a.set))
    print("wrote", write(P, a.out))


if __name__ == "__main__":
    try:
        main()
    except (KeyError, TypeError, ValueError) as e:
        sys.exit(f"watch.params: {e.args[0]}")
