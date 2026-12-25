"""Cycles bake of the cockpit parts (runs inside Blender, called by build_cockpit.py). Procedural materials in world space
-> colour, normal, RoughMet (R occlusion, G roughness, B metal) and glow images in Shape/Source/bake."""
import math
import os

import bpy
import numpy as np

from common import paths
from cockpit import meshlib

ART, OUT = os.path.join(paths.COCKPIT_SRC, "tex"), os.path.join(paths.COCKPIT_SRC, "bake")
B = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)                           # DCS -> Blender axes (row vectors: v @ B.T)

# colour (sRGB), roughness, metal, options: grain = (kind, size m, height mm), edge = (colour, amount) of worn edges,
# mott = colour variation, cloth = darker between the threads, glow = lit with the panels
TEAL, STEEL = (74, 99, 112), (150, 152, 150)
MATS = {
    "teal":    (TEAL, .54, 0, dict(grain=("noise", .0016, .030), edge=((150, 164, 166), .85), mott=.12)),
    "tealdk":  ((61, 84, 95), .55, 0, dict(grain=("noise", .0018, .035), edge=((146, 158, 160), .8), mott=.14)),
    "frame":   ((83, 108, 121), .48, 0, dict(grain=("noise", .0022, .030), edge=((160, 172, 174), .5), mott=.05)),
    "deck":    ((36, 44, 50), .50, 0, dict(grain=("noise", .0018, .035), edge=((128, 138, 142), .7), mott=.16)),
    "black":   ((30, 31, 33), .66, 0, dict(grain=("noise", .0011, .10), edge=((74, 76, 78), .35), mott=.10)),
    "shroud":  ((66, 72, 78), .32, 0, dict(grain=("cells", .0013, .035), edge=((74, 76, 78), .35), mott=.10)),
    "blackin": ((15, 15, 16), .85, 0, dict(grain=("noise", .0020, .06), mott=.15)),
    "plastic": ((27, 28, 30), .47, 0, dict(grain=("noise", .0008, .035), edge=((92, 94, 96), .55), mott=.08)),
    "keycap":  ((25, 26, 28), .52, 0, dict(grain=("noise", .0006, .020), edge=((70, 72, 74), .4), mott=.05)),
    "grip":    ((26, 26, 28), .56, 0, dict(grain=("noise", .0012, .09), edge=((84, 84, 86), .5), mott=.10)),
    "leather": ((26, 25, 26), .55, 0, dict(grain=("cells", .0042, .32), edge=((66, 62, 60), .3), mott=.12)),
    "pouch":   ((23, 23, 25), .50, 0, dict(grain=("cells", .0016, .07), edge=((72, 72, 74), .5), mott=.10)),
    "rubber":  ((24, 24, 25), .72, 0, dict(grain=("noise", .0015, .05), mott=.16)),
    "hosepink": ((168, 98, 84), .58, 0, dict(grain=("noise", .0030, .06), mott=.12)),
    "steel":   (STEEL, .34, 1, dict(grain=("noise", .0010, .012), mott=.10)),
    "alu":     ((128, 131, 130), .46, 1, dict(grain=("noise", .0012, .03), edge=((190, 192, 190), .5), mott=.12)),
    "dark":    ((20, 21, 22), .70, 0, dict(grain=("noise", .0020, .05), edge=((60, 62, 62), .3), mott=.2)),
    "red":     ((152, 24, 32), .36, 0, dict(grain=("noise", .0025, .02), edge=((205, 92, 84), .35), mott=.07)),
    "white":   ((214, 216, 210), .48, 0, dict(mott=.05, glow=1)),
    "amber":   ((214, 152, 30), .46, 0, dict(edge=((236, 206, 130), .5), mott=.10)),
    "knobgrey": ((176, 177, 172), .52, 0, dict(grain=("noise", .0012, .03), edge=((120, 122, 120), .5), mott=.09)),
    "khaki":   ((172, 162, 118), .92, 0, dict(grain=("t_knit", .100, 0.9), mott=.16, cloth=1)),
    "olive":   ((92, 92, 58), .92, 0, dict(grain=("t_weave", .016, .22), mott=.22, cloth=1)),
    "web":     ((166, 168, 172), .84, 0, dict(grain=("t_weave", .018, .5), mott=.12, cloth=1)),
    "pad":     ((92, 97, 100), .80, 0, dict(grain=("t_weave", .012, .16), mott=.12, cloth=1)),
    "floor":   ((44, 50, 52), .70, .2, dict(grain=("noise", .0060, .25), edge=((110, 114, 112), .4), mott=.25)),
    "screen":  ((15, 14, 17), .27, 0, dict()),
    "lens":    ((176, 186, 186), .12, 0, dict()),
}


def lin(c): return tuple(((v / 255) / 12.92 if v <= 10.31 else ((v / 255 + .055) / 1.055) ** 2.4) for v in c)


def bake_material(key):
    """Returns (material, select(pass, image))."""
    rgb, rough, metal, o = MATS[key]; m = bpy.data.materials.new("bake_" + key); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, K = nt.nodes.new, nt.links.new
    def put(sock, v):
        if isinstance(v, tuple): sock.default_value = (*v[:3], 1)
        elif isinstance(v, (int, float)): sock.default_value = v
        else: K(v, sock)
    def mth(op, a, b=0.0, clamp=False): n = N("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp; put(n.inputs[0], a); put(n.inputs[1], b); return n.outputs[0]
    def mix(f, a, b, mode="MIX"): n = N("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = mode; put(n.inputs[0], f); put(n.inputs[6], a); put(n.inputs[7], b); return n.outputs[2]
    def rgbc(r, g, b): n = N("ShaderNodeCombineColor"); [put(n.inputs[i], v) for i, v in enumerate((r, g, b))]; return n.outputs[0]
    def step(v, a, b): n = N("ShaderNodeMapRange"); K(v, n.inputs[0]); n.inputs[1].default_value, n.inputs[2].default_value = a, b; return n.outputs[0]
    def occ(dist, n_): n = N("ShaderNodeAmbientOcclusion"); n.inputs["Distance"].default_value = dist; n.samples = n_; return n.outputs["AO"]
    geo = N("ShaderNodeNewGeometry"); pos = geo.outputs["Position"]
    def noise(size, detail=3): n = N("ShaderNodeTexNoise"); K(pos, n.inputs["Vector"]); n.inputs["Scale"].default_value = 1 / size; n.inputs["Detail"].default_value = detail; return n.outputs[0]
    AO, near, big, mid, mt = occ(.10, 8), occ(.006, 4), noise(.09, 4), noise(.012, 4), o.get("mott", 0)
    v = mth("ADD", 1 - mt, mth("ADD", mth("MULTIPLY", big, mt * 1.3), mth("MULTIPLY", mid, mt * .7))); col = mix(1.0, lin(rgb), rgbc(v, v, v), "MULTIPLY")
    if key == "khaki": col = mix(mth("MULTIPLY", step(noise(.17, 1), .50, .56), .55), col, lin((138, 142, 96)))       # faded and green-brown patches (night photo)
    if key == "olive": col = mix(step(noise(.075, 1), .49, .51), col, lin((96, 74, 50)))
    ro = mth("ADD", rough - .06, mth("MULTIPLY", mid, .12)); bump = None
    bev = N("ShaderNodeBevel"); bev.samples = 8; bev.inputs[0].default_value = .0007
    if "grain" in o:
        kind, size, hgt = o["grain"]
        if kind == "noise": h = noise(size, 2)
        elif kind == "cells": n = N("ShaderNodeTexVoronoi"); n.feature = "DISTANCE_TO_EDGE"; K(pos, n.inputs["Vector"]); n.inputs["Scale"].default_value = 1 / size; h = mth("MULTIPLY", n.outputs[0], 3.0, True)
        else:
            t = N("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(ART, kind + ".png"), check_existing=True); t.image.colorspace_settings.name = "Non-Color"; t.projection = "BOX"; t.projection_blend = .4
            s = N("ShaderNodeVectorMath"); s.operation = "SCALE"; s.inputs[3].default_value = 1 / size; K(pos, s.inputs[0]); K(s.outputs[0], t.inputs[0]); h = t.outputs[0]
        if o.get("cloth"): col = mix(1.0, col, mix(h, (.70, .69, .66), (1.12, 1.12, 1.12)), "MULTIPLY")
        bump = N("ShaderNodeBump"); bump.inputs["Strength"].default_value = 1; bump.inputs["Distance"].default_value = hgt / 1000; K(h, bump.inputs["Height"]); K(bev.outputs[0], bump.inputs["Normal"])
    if "edge" in o:                                                          # paint rubbed off where the bevelled normal leaves the face normal, on open edges
        d = N("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"; K(bev.outputs[0], d.inputs[0]); K(geo.outputs["Normal"], d.inputs[1])
        e = mth("MULTIPLY", mth("SUBTRACT", 1.0, d.outputs["Value"]), 9.0, True); e = mth("MULTIPLY", e, mth("MULTIPLY", mth("SUBTRACT", near, .80, True), 5.0)); e = mth("MULTIPLY", mth("MULTIPLY", e, mth("SUBTRACT", mth("MULTIPLY", mid, 3.2), 1.0, True)), o["edge"][1], True)
        col = mix(e, col, lin(o["edge"][0])); ro = mth("SUBTRACT", ro, mth("MULTIPLY", e, .12))
    col = mix(1.0, col, mix(near, (.45, .43, .40), (1.0, 1.0, 1.0)), "MULTIPLY"); col = mix(.35, col, rgbc(AO, AO, AO), "MULTIPLY"); orm = rgbc(AO, ro, metal)
    bs = N("ShaderNodeBsdfDiffuse"); K((bump or bev).outputs[0], bs.inputs["Normal"]); em = N("ShaderNodeEmission"); out = N("ShaderNodeOutputMaterial"); gl = N("ShaderNodeRGB"); gl.outputs[0].default_value = (*lin((255, 190, 120)), 1) if o.get("glow") else (0, 0, 0, 1)
    img = N("ShaderNodeTexImage")
    def select(what, image):
        img.image = image; img.select = True; nt.nodes.active = img
        if what == "nrm": K(bs.outputs[0], out.inputs[0])
        else: K({"diff": col, "orm": orm, "glow": gl.outputs[0]}[what], em.inputs[0]); K(em.outputs[0], out.inputs[0])
    return m, select


def bake(sc, recs, natlas, size, log):
    os.makedirs(OUT, exist_ok=True); pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices()
    for d in pr.devices: d.use = d.type == "OPTIX"
    sc.render.engine = "CYCLES"; sc.cycles.device = "GPU"; sc.cycles.use_denoising = False; bk = sc.render.bake; bk.margin = 12; bk.use_clear = True; bk.margin_type = "EXTEND"
    mats = {k: bake_material(k) for k in MATS}; jobs = []
    def joined(name, faces, uvof, keyof):
        V, F, U, K = [], [], [], []
        for r, fs in faces:
            b = len(V); V += [tuple(p) for p in (np.asarray(r.v, float) @ r.A + r.O) @ B.T]
            for i in fs: F.append(tuple(b + j for j in r.f[i])); U.append(uvof(r, i)); K.append(keyof(r, i))
        me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.polygons.foreach_set("use_smooth", [True] * len(F)); me.set_sharp_from_angle(angle=math.radians(32)); me.uv_layers.new(name="UV").data.foreach_set("uv", np.concatenate(U).ravel())
        ks = list(dict.fromkeys(K)); [me.materials.append(mats[k][0]) for k in ks]; me.polygons.foreach_set("material_index", [ks.index(k) for k in K]); ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); return ob
    for a in range(natlas): jobs.append((f"atlas{a}", joined(f"Bake{a}", [(r, [i for i in r.fuv if r.fuv[i][0] == a]) for r in recs], lambda r, i: r.fuv[i][1], lambda r, i: r.m[i])))
    plates = joined("BakePlates", [(r, [i for i, m in enumerate(r.m) if m == "plate"]) for r in recs if "plate" in r.m], lambda r, i: np.asarray(r.uv[i], float), lambda r, i: "teal")
    rest = [g for g in meshlib.RECS if g.proto and all(g is not r for r in recs)]                   # repeated parts still cast occlusion
    if rest: joined("Occluders", [(r, range(len(r.f))) for r in rest], lambda r, i: np.zeros((len(r.f[i]), 2)), lambda r, i: "dark")
    bpy.context.view_layer.update()
    def run(ob, nm, what, n, spp):
        im = bpy.data.images.new(f"{nm}_{what}", n, n); im.colorspace_settings.name = "sRGB" if what in ("diff", "glow") else "Non-Color"
        for k in mats: mats[k][1](what, im)
        for o in bpy.context.view_layer.objects: o.select_set(False)
        ob.select_set(True); bpy.context.view_layer.objects.active = ob; sc.cycles.samples = spp
        bpy.ops.object.bake(type="NORMAL" if what == "nrm" else "EMIT"); im.filepath_raw = os.path.join(OUT, f"{nm}_{what}.png"); im.file_format = "PNG"; im.save(); bpy.data.images.remove(im); log(f"baked {nm} {what}")
    for nm, ob in jobs: run(ob, nm, "glow", 1024, 4); run(ob, nm, "diff", size, 24); run(ob, nm, "orm", size, 48); run(ob, nm, "nrm", size, 32)
    run(plates, "plates", "orm", 2048, 64)
    for o in list(sc.collection.objects): bpy.data.objects.remove(o)
