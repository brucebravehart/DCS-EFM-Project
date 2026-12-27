"""Ambient occlusion of the closed-up airframe (run inside Blender after build_exterior.py, before make_textures.py):

    blender --background SU57/Shapes/Source/su57_edm_setup.blend --python tools/exterior/bake_ao.py

Writes Source/bake/ao_{airframe,wings}.png; make_textures.py works them into the RoughMet and colour sheets.
"""
import os, sys
import bpy
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import paths

sc = bpy.context.scene; sc.frame_set(100); OUT = os.path.join(paths.SHAPES_SRC, "bake"); os.makedirs(OUT, exist_ok=True); jobs = {"airframe": [], "wings": []}
for o in list(bpy.data.objects):
    if o.type != "MESH": continue
    n = o.data.materials[0].name.lower() if o.data.materials else ""
    if not n or n.startswith("su57_light") or "glass" in n or any(c.name == "Collision" for c in o.users_collection) or o.name.startswith(("Damage", "Hole", "Dmg", "Drag_Chute", "Probe", "LOD", "AB_", "WingPylon")) or "amage" in o.name or "hole" in n: bpy.data.objects.remove(o); continue
    for k in jobs:
        if n == "su57_" + k: jobs[k].append(o)
pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices(); [setattr(d, "use", d.type == "OPTIX") for d in pr.devices]
sc.render.engine = "CYCLES"; sc.cycles.device = "GPU"; sc.cycles.samples = 96; sc.cycles.use_denoising = False
w = sc.world or bpy.data.worlds.new("w"); sc.world = w; w.light_settings.distance = 1.6; bk = sc.render.bake; bk.margin = 6; bk.use_clear = True
for k, obs in jobs.items():
    im = bpy.data.images.new("ao_" + k, 2048, 2048); im.colorspace_settings.name = "Non-Color"
    for m in {o.data.materials[0] for o in obs}:
        m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); b = nt.nodes.new("ShaderNodeBsdfDiffuse"); o_ = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(b.outputs[0], o_.inputs[0]); t = nt.nodes.new("ShaderNodeTexImage"); t.image = im; nt.nodes.active = t; t.select = True
    bpy.context.view_layer.update(); bpy.ops.object.select_all(action="DESELECT")
    for o in obs: o.hide_render = False; o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.bake(type="AO"); im.filepath_raw = os.path.join(OUT, f"ao_{k}.png"); im.file_format = "PNG"; im.save(); print("AO", k, len(obs), "objects")
