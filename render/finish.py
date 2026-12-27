"""Dresses the Blender parts with render/finish.osl, using the finishes of the page itself (build/finishes.json)."""
import json, subprocess, zlib
import bpy, numpy as np
import scene as S
ID = {"polish": 0}


def seed(p):
    h = 2166136261
    for c in p: h = ((h ^ ord(c)) * 16777619) & 0xffffffff
    return h / 4294967296


def osl():
    f = json.loads((S.ROOT / "build/finishes.json").read_text())["film"]; t = (S.ROOT / "render/finish.osl").read_text()
    for i, k in enumerate(("TABLE_R", "TABLE_G", "TABLE_B")): t = t.replace("{" + k + "}", "{" + ", ".join(f"{c[i]:.4f}" for c in f) + "}")
    x = bpy.data.texts.new("finish.osl"); x.from_string(t); return x


def metal(name, F, part, centre, radius, text, fine=40):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree; n.nodes.clear(); s = n.nodes.new("ShaderNodeScript"); s.mode = "INTERNAL"; s.script = text; q = n.nodes.new("ShaderNodeOutputMaterial"); sd = seed(part)
    if "BSDF" not in s.outputs: raise RuntimeError("finish.osl did not compile")
    top = F["top"]; o = (F["stripe"] + [0, 0]) if top == 1 else [.62, 0, 0, 0] if top == 2 else ([*F["spiral"], F["ring"], 9] if F["spiral"][0] == 0 else [*F["spiral"], .99, F["ring"]]) if top == 3 else [0, .6 + sd * 2, 0, 0]
    for k, v in dict(Top=top, Wall=F["wall"], F0=(*F["f0"], 1), A=F["a"], S=F["s"], Lo=F["f"][0], Hi=F["f"][1], Bevel=F["bevel"], Centre=(centre[0], centre[1], 0), Radius=radius, Seed=sd, O1=o[0], O2=o[1], O3=o[2], O4=o[3], Film=F.get("film", 0), Fine=fine).items(): s.inputs[k].default_value = v
    n.links.new(s.outputs["BSDF"], q.inputs[0]); return m


def ruby(name="ruby", sigma=None, oil=None):
    """Corundum: n 1.762, absorption per mm fitted at 0.3 mm to the page's spectral table."""
    T = np.array(dict((d, c) for d, c in json.loads((S.ROOT / "build/finishes.json").read_text())["ruby"])[.3]); s = -np.log(np.clip(T, .002, .98)) / .3 if sigma is None else np.array(sigma); d = float(s.max()) * 1.0001
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree; n.nodes.clear(); g = n.nodes.new("ShaderNodeBsdfGlass"); g.inputs["IOR"].default_value = 1.762; g.inputs["Roughness"].default_value = 0.004; g.inputs["Color"].default_value = (1, 1, 1, 1)
    v = n.nodes.new("ShaderNodeVolumeAbsorption"); v.inputs["Density"].default_value = d; v.inputs["Color"].default_value = (*(1 - s / d), 1); q = n.nodes.new("ShaderNodeOutputMaterial"); n.links.new(g.outputs[0], q.inputs["Surface"]); n.links.new(v.outputs[0], q.inputs["Volume"]); return m


def stone(g, name="pallet stone", glow=.35, frost=.32, deep=1.0):
    """A pallet stone seen from close by. The two working faces are polished, the others ground (assumed): light that gets in does not leave them again as a picture, it fills the stone.
    g: scene.lockground(). glow: scattering per mm, for the fine bubbles and growth lines of flame grown ruby (assumed)."""
    T = np.array(dict((d, c) for d, c in json.loads((S.ROOT / "build/finishes.json").read_text())["ruby"])[.3]); m = ruby(name, sigma=deep * -np.log(np.clip(T, .002, .98)) / .3); n = m.node_tree; gl = next(x for x in n.nodes if x.type == "BSDF_GLASS"); L = np.array(S.ESC["stones"]["entry"]["impulse_face"]); geo = n.nodes.new("ShaderNodeNewGeometry"); keep = None
    for v in (np.array([*g["n"], 0.]), np.array([*g["impulse"], 0.])):
        d = n.nodes.new("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"; d.inputs[1].default_value = v; n.links.new(geo.outputs["True Normal"], d.inputs[0]); a = n.nodes.new("ShaderNodeMath"); a.operation = "ABSOLUTE"; n.links.new(d.outputs["Value"], a.inputs[0]); c = n.nodes.new("ShaderNodeMath"); c.operation = "GREATER_THAN"; c.inputs[1].default_value = .995; n.links.new(a.outputs[0], c.inputs[0])
        if keep is None: keep = c
        else: mx = n.nodes.new("ShaderNodeMath"); mx.operation = "MAXIMUM"; n.links.new(keep.outputs[0], mx.inputs[0]); n.links.new(c.outputs[0], mx.inputs[1]); keep = mx
    # the let-off face is parallel to the locking face: tell them apart by height
    h = n.nodes.new("ShaderNodeVectorMath"); h.operation = "DOT_PRODUCT"; h.inputs[1].default_value = np.array([*g["n"], 0.]); n.links.new(geo.outputs["Position"], h.inputs[0]); low = n.nodes.new("ShaderNodeMath"); low.operation = "GREATER_THAN"; low.inputs[1].default_value = float(np.dot(g["n"], g["lock"])) - .30; n.links.new(h.outputs["Value"], low.inputs[0]); al = n.nodes.new("ShaderNodeMath"); al.operation = "MULTIPLY"; n.links.new(keep.outputs[0], al.inputs[0]); n.links.new(low.outputs[0], al.inputs[1])
    r = n.nodes.new("ShaderNodeMapRange"); r.inputs[3].default_value = frost; r.inputs[4].default_value = .004; n.links.new(al.outputs[0], r.inputs[0]); n.links.new(r.outputs[0], gl.inputs["Roughness"])
    # grain of the ground faces, and the lap's last strokes on the polished ones
    t = n.nodes.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = 420; t.inputs["Detail"].default_value = 6; n.links.new(geo.outputs["Position"], t.inputs[0]); b = n.nodes.new("ShaderNodeBump"); b.inputs["Distance"].default_value = .0004; st = n.nodes.new("ShaderNodeMapRange"); st.inputs[3].default_value = .8; st.inputs[4].default_value = .004; n.links.new(al.outputs[0], st.inputs[0]); n.links.new(st.outputs[0], b.inputs["Strength"]); n.links.new(t.outputs[0], b.inputs["Height"]); n.links.new(b.outputs[0], gl.inputs["Normal"])
    ab = next(x for x in n.nodes if x.type == "VOLUME_ABSORPTION"); sc = n.nodes.new("ShaderNodeVolumeScatter"); sc.inputs["Color"].default_value = (1, .25, .22, 1); sc.inputs["Density"].default_value = glow; ad = n.nodes.new("ShaderNodeAddShader"); q = next(x for x in n.nodes if x.type == "OUTPUT_MATERIAL"); n.links.new(ab.outputs[0], ad.inputs[0]); n.links.new(sc.outputs[0], ad.inputs[1]); n.links.new(ad.outputs[0], q.inputs["Volume"]); return m


def dress(obs, fine=40):
    d = json.loads((S.ROOT / "build/finishes.json").read_text()); t = osl(); red = ruby()
    for k, o in obs.items():
        f = d["parts"].get(k, "steel_ground"); o.data.materials.clear()
        if f == "ruby": o.data.materials.append(red); continue
        V = np.array([v.co[:] for v in o.data.vertices]); lo, hi = V.min(0), V.max(0); own = o.get("group", "") in S.ROT; c = (0, 0) if own else ((lo + hi) / 2)[:2]
        F = d["finishes"].get(f) or d["finishes"]["steel_ground"]
        if F["top"] in (1, 2, 5, 6): c = (0, 0)
        o.data.materials.append(metal(k, F, k, c, float(max(hi - lo)) / 2 if F.get("film") is None else float(min(hi[0] - lo[0], hi[1] - lo[1])) / 2, t, fine))
