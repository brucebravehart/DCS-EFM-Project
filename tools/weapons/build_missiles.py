"""Builds the 3D models of the Su-57's own weapons (run inside Blender, after make_missile_textures.py):

    blender --background --python tools/weapons/build_missiles.py [-- --render <folder>]

Writes SU57/Shapes/su57_<weapon>.edm, a lighter _lod1 and the .lods list. --render draws a preview instead.
"""
import math, os, sys

import bmesh
import bpy
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import paths
from common.blender_edm import d2b, edm_type, link_image, new_material, prepare_scene
from weapons import missile_shapes as S

OUT = os.path.join(paths.MOD, "Shapes")


def image(name, data):
    i = bpy.data.images.load(os.path.join(paths.MOD_TEXTURES, name + ".dds"), check_existing=True)
    if data: i.colorspace_settings.name = "Non-Color"
    return i


def mesh(key, seg):
    m = S.build(key, seg); me = bpy.data.meshes.new(key); me.from_pydata([d2b(p) for p in m.v], [], m.f); me.uv_layers.new(name="UVMap").data.foreach_set("uv", [c for q in m.uv for c in q]); me.polygons.foreach_set("use_smooth", [not k for k in m.flat])
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.split_edges(bm, edges=[e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(2 if not (e.link_faces[0].smooth and e.link_faces[1].smooth) else 28)])
    for f in bm.faces: f.smooth = True
    bm.to_mesh(me); bm.free(); return me


def preview_material(n):
    """Cycles stand-in for the EDM material."""
    mt = bpy.data.materials.new(n); mt.use_nodes = True; nt = mt.node_tree; b = nt.nodes["Principled BSDF"]; T = {}
    for k in ("diff", "RoughMet", "nrm"): T[k] = nt.nodes.new("ShaderNodeTexImage"); T[k].image = image(f"{n}_{k}", k != "diff")
    s = nt.nodes.new("ShaderNodeSeparateColor"); x = nt.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = "MULTIPLY"; x.inputs[0].default_value = .8; q = nt.nodes.new("ShaderNodeNormalMap"); K = nt.links.new
    K(T["RoughMet"].outputs[0], s.inputs[0]); K(T["diff"].outputs[0], x.inputs[6]); K(s.outputs[0], x.inputs[7]); K(x.outputs[2], b.inputs["Base Color"]); K(s.outputs[1], b.inputs["Roughness"]); K(s.outputs[2], b.inputs["Metallic"]); K(T["nrm"].outputs[0], q.inputs[1]); K(q.outputs[0], b.inputs["Normal"])
    return mt


def preview_object(key):
    """The weapon as a renderable object (tools/exterior/render_photo.py hangs it on a station)."""
    n = "su57_" + S.DESIGNS[key].get("tex", key); me = mesh(key, S.SEG); me.materials.append(bpy.data.materials.get(n) or preview_material(n)); return bpy.data.objects.new("store_" + key, me)


def scene_for(key, seg, preview=False):
    bpy.ops.wm.read_factory_settings(use_empty=True) if preview else [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]
    sc = bpy.context.scene; prepare_scene(sc)
    me = mesh(key, seg); ob = bpy.data.objects.new("su57_" + key, me); sc.collection.objects.link(ob); n = "su57_" + S.DESIGNS[key].get("tex", key)
    if preview: mt = preview_material(n)
    else:
        mt, g = new_material(n)
        for k, sock in (("diff", "Base Color"), ("RoughMet", "RoughMet (Non-Color)"), ("nrm", "Normal (Non-Color)")): link_image(mt, g, image(f"{n}_{k}", k != "diff"), sock)
        lo, hi = [min(v.co[i] for v in me.vertices) for i in range(3)], [max(v.co[i] for v in me.vertices) for i in range(3)]
        for nm, kind in (("Bounding_Box", "BOUNDING_BOX"), ("User_Box", "USER_BOX")):
            e = bpy.data.objects.new(nm, None); e.empty_display_type = "CUBE"; e.location = [(a + b) / 2 for a, b in zip(lo, hi)]; e.scale = [(b - a) / 2 for a, b in zip(lo, hi)]; sc.collection.objects.link(e); edm_type(e, kind)
    me.materials.append(mt); return sc, ob


def export(key):
    for suf, seg in (("", S.SEG), ("_lod1", 14)):
        sc, ob = scene_for(key, seg); out = os.path.join(OUT, f"su57_{key}{suf}.edm"); sc.edm_export_path = out
        print("=== EDM export:", out, bpy.ops.edm.export(filepath=out), len(ob.data.polygons), "faces")
    with open(os.path.join(OUT, f"su57_{key}.lods"), "w", newline="\n") as f:
        f.write(f'model = {{\n\tlods = {{\n\t\t{{ "su57_{key}.edm", 120.0 }};\n\t\t{{ "su57_{key}_lod1.edm", 20000.0 }};\n\t}};\n}}\n')


def render(folder):
    from mathutils import Vector
    for key in S.DESIGNS:
        sc, ob = scene_for(key, S.SEG, True); L = S.DESIGNS[key]["L"]
        pr = bpy.context.preferences.addons["cycles"].preferences if "cycles" in bpy.context.preferences.addons else bpy.ops.preferences.addon_enable(module="cycles") and bpy.context.preferences.addons["cycles"].preferences
        pr.compute_device_type = "OPTIX"; pr.get_devices(); [setattr(d, "use", d.type == "OPTIX") for d in pr.devices]
        sc.render.engine = "CYCLES"; sc.cycles.device = "GPU"; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "AgX"
        w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree; sky = nt.nodes.new("ShaderNodeTexSky"); sky.sun_elevation = math.radians(38); sky.sun_rotation = math.radians(200); nt.links.new(sky.outputs[0], nt.nodes["Background"].inputs[0]); nt.nodes["Background"].inputs[1].default_value = .055
        c = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", c); sc.collection.objects.link(co); sc.camera = co
        for nm, loc, tgt, lens, size in (("side", (L * .62, -L * 1.12, .55), (L * .03, 0, -S.DESIGNS[key]["drop"]), 38, (1500, 560)), ("tail", (-L * .62, -L * .30, .30), (-L * .30, 0, -S.DESIGNS[key]["drop"]), 45, (900, 560))):
            co.location = loc; co.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); c.lens = lens; sc.render.resolution_x, sc.render.resolution_y = size
            sc.render.filepath = os.path.join(folder, f"m_{key}_{nm}.png"); bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--render" in a: render(a[a.index("--render") + 1])
    else:
        for k in (a or S.DESIGNS): export(k)
