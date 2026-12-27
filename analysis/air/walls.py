"""What stands round the balance: the solid parts of build/movement.glb cut by vertical lines on circles about the staff.
    python analysis/air/walls.py       writes analysis/air/walls.json and analysis/air/walls.png
For every direction and radius: where solid begins and ends in height. The balance, its staff, roller, spring and stud side are left out;
two sets of parts are cut: the watch (everything fixed, wheels too) and the bench of the thesis (plate, balance cock and what it carries, no more)."""
import json, sys
from pathlib import Path
import numpy as np, trimesh
ROOT = Path(__file__).resolve().parents[2]
P, L = json.loads((ROOT / "build/params.json").read_text()), json.loads((ROOT / "build/geometry.json").read_text())["layout"]
at = L["arbors"]["balance"]; at = at.get("at", at.get("xy", at)) if isinstance(at, dict) else at
at = np.array(at[:2], float)
MOVES = ("balance_wheel", "balance_staff", "roller_table", "impulse_jewel", "collet", "hairspring")
BENCH = ("main_plate", "balance_cock", "screw_balance_cock", "pin_balance_cock", "incabloc", "shock", "jewel_balance", "regulator", "stud_holder", "jewel_pallet_lower", "jewel_escape_lower", "jewel_third_lower", "jewel_fourth_lower", "jewel_centre")
R = np.arange(0.25, 13.01, 0.25); TH = np.arange(0, 360, 5.0)

def triangles(keep):
    s = trimesh.load(ROOT / "build/movement.glb"); out, names = [], []
    for node in s.graph.nodes_geometry:
        M, g = s.graph.get(node)
        if not keep(node): continue
        t = trimesh.transform_points(s.geometry[g].vertices / 32767.0, M)[          # whole numbers in the file: KHR_mesh_quantization
            s.geometry[g].faces]
        near = (np.abs(t[:, :, 0] - at[0]).min(1) < 13.5) & (np.abs(t[:, :, 1] - at[1]).min(1) < 13.5)
        if near.any(): out.append(t[near]); names.append(node)
    return np.concatenate(out), names

def cut(T, TH=TH, R=R):
    a, b, c = T[:, 0], T[:, 1], T[:, 2]; d = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    ok = np.abs(d) > 1e-12; a, b, c, d = a[ok], b[ok], c[ok], d[ok]; rows = []
    for th in TH:
        row = []
        for r in R:
            x, y = at + r * np.array([np.cos(np.radians(th)), np.sin(np.radians(th))]) + 1.3e-5
            u = ((x - a[:, 0]) * (c[:, 1] - a[:, 1]) - (y - a[:, 1]) * (c[:, 0] - a[:, 0])) / d; v = ((b[:, 0] - a[:, 0]) * (y - a[:, 1]) - (b[:, 1] - a[:, 1]) * (x - a[:, 0])) / d
            hit = (u >= 0) & (v >= 0) & (u + v <= 1); z = a[hit, 2] + u[hit] * (b[hit, 2] - a[hit, 2]) + v[hit] * (c[hit, 2] - a[hit, 2]); up = np.sign(d[hit])
            o = np.argsort(z); z, up = z[o], up[o]; spans, depth, start = [], 0, None   # outward normal up = leaving solid
            for zz, s in zip(z, up):
                if s < 0:
                    if depth == 0: start = zz
                    depth += 1
                else:
                    depth -= 1
                    if depth <= 0 and start is not None: spans.append([round(float(start), 3), round(float(zz), 3)]); start = None; depth = 0
            row.append(spans)
        rows.append(row)
    return rows

SETS = dict(watch=lambda n: not n.startswith(MOVES), bench=lambda n: n.startswith(BENCH))

def fine(name, step=15, dr=0.05, reach=11.0):
    """The same cut every `step` degrees and dr in radius, kept in build/tmp until the solids change."""
    glb, f = ROOT / "build/movement.glb", ROOT / f"build/tmp/walls_{name}_{step}.json"
    if f.exists() and f.stat().st_mtime > max(glb.stat().st_mtime, Path(__file__).stat().st_mtime): return json.loads(f.read_text())
    th, r = np.arange(0, 360, step), np.arange(dr / 2, reach, dr); d = dict(theta=th.tolist(), r=r.tolist(), dr=dr, spans=cut(triangles(SETS[name])[0], th, r))
    f.parent.mkdir(exist_ok=True); f.write_text(json.dumps(d)); return d

def section(d, k, lid=None):
    """Slice k of fine(): solid(r, z) for air.Section, and the lines its grid should have."""
    r0, dr, spans = np.array(d["r"]), d["dr"], d["spans"][k]; n = max(len(s) for s in spans) or 1
    lo, hi = np.full((len(r0), n), 9e9), np.full((len(r0), n), -9e9)
    for i, sp in enumerate(spans):
        for j, (a, b) in enumerate(sp): lo[i, j], hi[i, j] = a, b
    def solid(r, z):
        i = np.minimum((r / dr).astype(int), len(r0) - 1); s = ((z[..., None] > lo[i]) & (z[..., None] < hi[i])).any(-1)
        return s if lid is None else s | (z > lid)
    # heights that hold over at least 0.4 mm of radius near the rim, and radii where the solid jumps by more than 0.15 mm
    near = [(i, round(z, 2)) for i, sp in enumerate(spans) if 4.5 < r0[i] < 9.0 for ab in sp for z in ab if -1.6 < z < 2.6]; zs = [z for _, z in near]
    marks_z = sorted({z for z in zs if zs.count(z) >= 8}); marks_z = [z for i, z in enumerate(marks_z) if i == 0 or z - marks_z[i - 1] > 0.02]
    top = lambda i, z0=0.2: max([b for a, b in spans[i] if a < z0], default=-9); marks_r = [round(dr * (i + 1), 3) for i in range(len(r0) - 1) if 5.0 < r0[i] < 9.0 and abs(top(i + 1) - top(i)) > 0.15]
    return solid, marks_r, marks_z

if __name__ == "__main__":
    out = dict(at=at.tolist(), r=R.tolist(), theta=TH.tolist())
    for name, keep in SETS.items():
        T, names = triangles(keep); out[name] = cut(T); print(name, len(T), "triangles:", ", ".join(sorted(names)))
    (ROOT / "analysis/air/walls.json").write_text(json.dumps(out) + "\n")
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    S = P["stack"]; zb, hr, wr, Ro = S["balance_rim_bottom"], S["balance_rim_height"], S["balance_rim_width"], P["balance"]["outer_diameter"] / 2
    fig, ax = plt.subplots(2, 6, figsize=(26, 9))
    for i, name in enumerate(("watch", "bench")):
        for j, th in enumerate(range(0, 360, 60)):
            q = ax[i, j]; row = out[name][int(th / 5)]
            for r, sp in zip(R, row):
                for a, b in sp: q.add_patch(plt.Rectangle((r - .125, a), .25, b - a, color="#999"))
            q.add_patch(plt.Rectangle((Ro - wr, zb), wr, hr, color="#c33")); q.add_patch(plt.Rectangle((0.6, zb), Ro - wr - .6, S["balance_arm_thickness"], color="#e99")); q.set_xlim(0, 13); q.set_ylim(-2.4, 3); q.set_title(f"{name}, {th} deg")
    fig.tight_layout(); fig.savefig(ROOT / "analysis/air/walls.png", dpi=45)
