"""The microphone stand in Blender, the same shapes as the page: from stand import add_stand; add_stand(osl_text) after finish.dress().
Needs node render/stand.mjs > build/stand.json. Metals wear render/finish.osl, the casting is blue wrinkle enamel, the bench dark oiled wood."""
import json
import bpy, numpy as np
import scene as S, finish as F


def add_stand(text=None):
    text = text or F.osl(); out = {}
    for p in json.loads((S.ROOT / "build/stand.json").read_text()):
        o = S.add_mesh("stand_" + p["id"], np.array(p["v"], float).reshape(-1, 3), np.array(p["i"]).reshape(-1, 3), 30); out[p["id"]] = o; V = np.array(p["v"]).reshape(-1, 3); c = (V.min(0) + V.max(0)) / 2
        if p["F"]: o.data.materials.append(F.metal("stand_" + p["id"], p["F"], p["id"], (0, 0), 9, text)); continue
        m = bpy.data.materials.new(p["finish"]); m.use_nodes = True; n = m.node_tree; b = n.nodes["Principled BSDF"]; t = n.nodes.new("ShaderNodeTexNoise"); g = n.nodes.new("ShaderNodeNewGeometry"); n.links.new(g.outputs["Position"], t.inputs[0])
        if p["finish"] == "enamel":
            b.inputs["Base Color"].default_value = (.012, .030, .082, 1); b.inputs["Roughness"].default_value = .28; b.inputs["Coat Weight"].default_value = .6; b.inputs["Coat Roughness"].default_value = .06; t.inputs["Scale"].default_value = 1.1; t.inputs["Detail"].default_value = 3
            u = n.nodes.new("ShaderNodeBump"); u.inputs["Strength"].default_value = .5; u.inputs["Distance"].default_value = .12; n.links.new(t.outputs[0], u.inputs["Height"]); n.links.new(u.outputs[0], b.inputs["Normal"]); n.links.new(u.outputs[0], b.inputs["Coat Normal"])
        else:
            q = n.nodes.new("ShaderNodeMapping"); q.inputs["Scale"].default_value = (.012, .16, 1); n.links.new(g.outputs["Position"], q.inputs[0]); n.links.new(q.outputs[0], t.inputs[0]); t.inputs["Scale"].default_value = 1; t.inputs["Detail"].default_value = 6
            r = n.nodes.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color = (.035, .018, .010, 1); r.color_ramp.elements[1].color = (.15, .082, .045, 1); n.links.new(t.outputs[0], r.inputs[0]); n.links.new(r.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .45
        o.data.materials.append(m)
    return out
