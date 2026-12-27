"""Build only what changed. Every unit (a part, or a few made together) is stored with a list of the numbers it really read; it is built
again only when its own code or one of those numbers has moved. So a stiffer hairspring costs a hairspring, not a main plate.

Two places: build/tmp (yours, the last eight versions of each unit) and cad/warm.zip (the published watch, shipped, so a fresh clone starts warm).
Nothing in either is executed: solids are OpenCascade binary shapes, meshes are plain arrays, the rest is JSON.
CAD_CORES=1 keeps everything in one process, CAD_TRACE=1 shows the kernel's own error instead of the short one.
"""
import hashlib, json, multiprocessing, os, zipfile
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MINE, SHIPPED, KEEP = ROOT / "build" / "tmp", ROOT / "cad" / "warm.zip", 8
FIXED = (1980, 1, 1, 0, 0, 0)
_memo, _ship, _ctx = {}, None, None


def tidy(v):
    """Numbers to 0.1 nm, so that the last bit of another machine's floating point does not count as a change."""
    if isinstance(v, float): return round(float(v), 7) + 0.0
    if isinstance(v, dict): return {str(k): tidy(dict.get(v, k)) for k in dict.keys(v)}
    if isinstance(v, (list, tuple)): return [tidy(q) for q in v]
    if hasattr(v, "tolist"): return tidy(v.tolist())
    return v


def digest(v):
    return hashlib.sha256(v if isinstance(v, bytes) else json.dumps(tidy(v), sort_keys=True).encode()).hexdigest()[:20]


# ---- what a unit has read
class Log(dict):
    """path -> digest of the value that stood there. Writes only while a unit is being built."""
    on = False

    def note(self, path, value):
        if self.on: self.setdefault("/".join(map(str, path)), digest(value))


class Seen(dict):
    """A dict that notes every value taken from it, leaf by leaf. Going through all of it notes the whole."""
    def __init__(self, d, path, log):
        super().__init__(d); self._path, self._log = path, log
        for k, v in d.items():
            if type(v) is dict: super().__setitem__(k, Seen(v, (*path, k), log))

    def __getitem__(self, k):
        v = super().__getitem__(k)
        if not isinstance(v, Seen): self._log.note((*self._path, k), v)
        return v

    def get(self, k, default=None):
        if super().__contains__(k): return self[k]
        self._log.note((*self._path, k), None); return default

    def __contains__(self, k):
        self._log.note((*self._path, k, "?"), super().__contains__(k)); return super().__contains__(k)

    def _all(self): self._log.note((*self._path, "*"), self)
    def items(self): self._all(); return super().items()
    def values(self): self._all(); return super().values()
    def keys(self): self._all(); return super().keys()
    def __iter__(self): self._all(); return super().__iter__()


def look_up(path, roots):
    """The digest of what stands at a noted path today."""
    if path not in _memo:
        p = path.split("/"); end = p[-1] if p[-1] in "*?" else ""; v = roots; there = True
        for k in p[:-1] if end else p:
            there = isinstance(v, dict) and dict.__contains__(v, k); v = dict.get(v, k) if there else None
        _memo[path] = digest(there if end == "?" else v)
    return _memo[path]


def fresh(): _memo.clear()


# ---- the stores
def pack(z, name, raw): z.writestr(zipfile.ZipInfo(name, FIXED), raw, zipfile.ZIP_DEFLATED, 6)      # no clock: same watch, same bytes


def put(path, files):
    path.parent.mkdir(parents=True, exist_ok=True); tmp = path.with_suffix(f".{os.getpid()}.tmp")
    with zipfile.ZipFile(tmp, "w") as z:
        for n, raw in files.items(): pack(z, n, raw)
    tmp.replace(path)


def shipped(name):
    """A file out of cad/warm.zip, or None."""
    global _ship
    if _ship is None: _ship = zipfile.ZipFile(SHIPPED) if SHIPPED.exists() else False
    if not _ship: return None
    try: return _ship.read(name)
    except KeyError: return None


def find(unit, code, roots):
    """(meta, {part: bytes}) of a stored build of this unit that read exactly what stands there today, or None."""
    good = lambda m: m["code"] == code and all(look_up(p, roots) == d for p, d in m["read"].items()); u = unit.replace(":", "-")
    for f in sorted((MINE / "solids").glob(f"{u}~*.zip"), key=lambda f: -f.stat().st_mtime):
        try:
            with zipfile.ZipFile(f) as z:
                m = json.loads(z.read("meta.json"))
                if good(m): os.utime(f); return m, {i: z.read(f"{i}.bin") for i in m["parts"]}
        except (OSError, KeyError, ValueError, zipfile.BadZipFile): continue
    raw = shipped(f"{u}/meta.json")
    if raw and good(m := json.loads(raw)): return m, {i: shipped(f"{u}/{i}.bin") for i in m["parts"]}
    return None


def keep(unit, code, meta, solids):
    u = unit.replace(":", "-"); meta = {"unit": unit, "code": code, **meta, "read": dict(sorted(meta["read"].items()))}
    put(MINE / "solids" / f"{u}~{digest([code, meta['read']])}.zip", {"meta.json": json.dumps(meta, sort_keys=False).encode(), **{f"{i}.bin": s for i, s in solids.items()}})
    for f in sorted((MINE / "solids").glob(f"{u}~*.zip"), key=lambda f: -f.stat().st_mtime)[KEEP:]: f.unlink(missing_ok=True)
    return meta


class Table:
    """Small results by key in one JSON file (does this pair touch, which export is already on disk). What is not asked for any more is dropped after 20,000 rows."""
    def __init__(self, name):
        self.name, self.path = name, MINE / f"{name}.json"; self.asked = {}
        try: self.rows = json.loads(self.path.read_text())
        except (OSError, ValueError): self.rows = json.loads(shipped(f"{name}.json") or b"{}")

    def get(self, k):
        if k in self.rows: self.asked[k] = self.rows[k]; return self.rows[k]

    def set(self, k, v): self.rows[k] = self.asked[k] = v

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True); rows = self.rows if len(self.rows) < 20000 else self.asked; tmp = self.path.with_suffix(f".{os.getpid()}.tmp"); tmp.write_text(json.dumps(rows)); tmp.replace(self.path)


def ship(units, tables=()):
    """Write cad/warm.zip. Only for the published watch: python cad/build.py --ship"""
    files = {}
    for u, (meta, solids) in units.items(): u = u.replace(":", "-"); files[f"{u}/meta.json"] = json.dumps(meta).encode(); files.update({f"{u}/{i}.bin": s for i, s in solids.items()})
    for t in tables: files[f"{t.name}.json"] = json.dumps(dict(sorted(t.asked.items()))).encode()
    put(SHIPPED, files); return SHIPPED.stat().st_size


# ---- the cores
def _run(job): return _ctx[0](job, _ctx[1])


def side_by_side(fn, jobs, ctx=None):
    """(job, fn(job, ctx)) as they come in, on every core. The workers are forks, so they see ctx, solids and all, without a copy."""
    global _ctx
    n = min(len(jobs), int(os.environ.get("CAD_CORES", 0)) or os.cpu_count() or 1)
    if n < 2 or "fork" not in multiprocessing.get_all_start_methods():
        for j in jobs: yield j, fn(j, ctx)
        return
    _ctx = (fn, ctx); ex = ProcessPoolExecutor(n, mp_context=multiprocessing.get_context("fork")); left = {ex.submit(_run, j): j for j in jobs}
    try:
        while left:
            done, _ = wait(left, return_when=FIRST_COMPLETED)
            for f in done: yield left.pop(f), f.result()
    finally: ex.shutdown(cancel_futures=True); _ctx = None
