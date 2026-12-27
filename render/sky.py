"""What really stands in the sky over the entry stone: a fisheye of part names from the impulse face. blender -b -P render/sky.py -- out.png [ms] [s w h: from the locking face, a tooth coming down]"""
import colorsys, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy, numpy as np
import scene as S
a = sys.argv[sys.argv.index("--") + 1:]; out = a[0]; ms = float(a[1]) if len(a) > 1 else 2.6
s = S.clear(); obs = S.build(); lock = [float(v) for v in a[2:5]]; p = S.landing_at(ms) if lock else S.pose_at(ms); S.pose(obs, p["theta"], p["phi"], p["psi"]); col = {}
for i, (k, o) in enumerate(sorted(obs.items())):
    c = colorsys.hsv_to_rgb((i * .618034) % 1, .55 + .45 * ((i * 7) % 3) / 2, .45 + .55 * ((i * 5) % 4) / 3); col[k] = c
    m = bpy.data.materials.new(k); m.use_nodes = True; n = m.node_tree; n.nodes.clear(); e = n.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*c, 1); q = n.nodes.new("ShaderNodeOutputMaterial"); n.links.new(e.outputs[0], q.inputs[0]); o.data.materials.append(m)
g = S.lockground(p["phi"]) if lock else S.ground(p["phi"]); eye, to = S.lie(g, *lock) if lock else (S.stand(g, .55, .2, .06), None); print("ground", {k: np.round(v, 3).tolist() if hasattr(v, "tolist") else v for k, v in g.items()}, "eye", eye.round(3))
c = S.camera(eye, eye + np.array([0, 0, 1.]) if to is None else to, up=(*g["n"], 0)); c.data.type = "PANO"; c.data.panorama_type = "FISHEYE_EQUIDISTANT"; c.data.fisheye_fov = 3.14159 * 1.0
s.render.resolution_x = s.render.resolution_y = 560; s.cycles.samples = 1; s.cycles.use_denoising = False; s.cycles.filter_width = .01; s.view_settings.view_transform = "Raw"; s.render.image_settings.file_format = "PNG"; s.render.filepath = out; bpy.ops.render.render(write_still=True)
im = bpy.data.images.load(out); im.colorspace_settings.name = "Non-Color"; w, h = im.size; A = np.array(im.pixels[:]).reshape(h, w, 4)[..., :3]; yy, xx = np.mgrid[0:h, 0:w]; r = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2)); inside = r < 1
tot = inside.sum(); left = inside.copy(); rows = []
for k, cc in col.items():
    m = inside & (np.abs(A - np.array(cc)).max(-1) < .01); left &= ~m
    if m.sum() > tot * .002: rows.append((m.sum() / tot, k, xx[m].mean() / w * 2 - 1, yy[m].mean() / h * 2 - 1, "#%02x%02x%02x" % tuple(int(255 * v) for v in cc)))
print("open sky %.1f %%" % (100 * left.sum() / tot))
for q in sorted(rows, reverse=True): print("%5.1f %%  %-24s centre (%.2f, %.2f) of the picture  %s" % (100 * q[0], *q[1:]))
