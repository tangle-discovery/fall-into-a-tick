"""The hairspring at rest, for the CAD: build/geometry.json, key `hairspring`. Run: python -m watch.hairspring_geometry
The shape is not drawn a second time here. It is asked from engine/hairspring.js, the solver that moves the live watch, so the part in
the STEP file and the wire on the page are the same wire. Size: movement.yaml, measured on ETA's drawing (validation/outside/hairspring_drawing.json).
Frame: movement axes seen from the bridge side, origin on the balance staff, mm. Do not turn it by the escapement angle.
"""
import json, math, shutil, subprocess, sys
from watch import params as WP
from watch.escapement_geometry import write

JS = """
import { makeHairspring } from %s;
const P = JSON.parse(await new Promise(r => { let s = ''; process.stdin.on('data', d => s += d).on('end', () => r(s)); }));
const s = makeHairspring(P), D = 180 / Math.PI, r = s.solve(0), far = [-330, 330].map(a => s.solve(a / D).coil_gap.gap_m * 1e3);
const at = v => ({ x: v[0] * 1e3, y: v[1] * 1e3, radius: Math.hypot(...v) * 1e3, angle_deg: (Math.atan2(v[1], v[0]) * D + 360) %% 360 });
console.log(JSON.stringify({ centreline: s.points(0, null, 3).map(p => [p[0] * 1e3, p[1] * 1e3]), thickness: s.thickness_m * 1e3, height: s.height_m * 1e3,
  length: s.length_m * 1e3, mass_mg: s.mass_kg * 1e6, turns: s.turns, stud: at(s.stud), pins: s.pins && { ...at(s.pins.mid), normal: s.pins.normal, clear_gap: s.pins.gap_m * 1e3 },
  coil_gap_at_rest: r.coil_gap.gap_m * 1e3, coil_gap_at_330: far }));
"""


def solve(P):
    node = shutil.which("node")
    if not node: raise RuntimeError("watch.hairspring_geometry needs node on the path: the shape comes from engine/hairspring.js")
    url = json.dumps((WP.ROOT / "engine" / "hairspring.js").as_uri())
    o = subprocess.run([node, "--input-type=module", "-e", JS % url], input=json.dumps(P), capture_output=True, text=True)
    if o.returncode: raise RuntimeError("the hairspring does not solve for these numbers:\n" + o.stderr[-800:])
    return json.loads(o.stdout)


def check(g, P):
    bad = []; C = g["centreline"]; L = sum(math.dist(a, b) for a, b in zip(C, C[1:]))
    if abs(L / g["length"] - 1) > 2e-3: bad.append(f"polyline {L:.2f} mm, wire {g['length']:.2f} mm")
    if abs(math.hypot(*C[0]) - P["hairspring"]["collet_radius"]) > 1e-3: bad.append("the inner end is not on the collet")
    if math.dist(C[-1], (g["stud"]["x"], g["stud"]["y"])) > 1e-3: bad.append("the outer end is not at the stud")
    if g["coil_gap_at_rest"] <= 0: bad.append("coils touch at rest")
    elif min(g["coil_gap_at_330"]) <= 0: bad.append("coils touch before 330 degrees of swing")
    if max(math.hypot(*p) for p in C) > P["balance"]["outer_diameter"] / 2: bad.append("the spring is wider than the balance")
    return bad


def main():
    P = WP.load(); g = solve(P); bad = check(g, P)
    g["about"] = "src: computed by engine/hairspring.js from movement.yaml. mm, movement axes, origin at the balance staff, seen from the bridge side, balance at rest. centreline runs collet to stud, every triple lies on one arc"
    if bad: sys.exit("watch.hairspring_geometry: " + "; ".join(bad))
    write({"hairspring": g})
    s, p = g["stud"], g["pins"]
    print(f"hairspring: {g['turns']} turns, {g['length']:.1f} mm of {g['thickness']*1e3:.1f} um by {g['height']} mm, {len(g['centreline'])} points; stud {s['angle_deg']:.1f} deg r {s['radius']:.2f}, pins {p['angle_deg']:.1f} deg r {p['radius']:.2f}; "
          f"room between coils {g['coil_gap_at_rest']:.3f} at rest, {min(g['coil_gap_at_330']):.3f} mm at 330 deg")


if __name__ == "__main__":
    main()
