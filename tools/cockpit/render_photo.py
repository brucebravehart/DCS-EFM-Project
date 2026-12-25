"""Render the cockpit from solved photo cameras or the pilot's eye (Cycles), to compare the model with photos.
blender --background SU57/Cockpit/Shape/Source/cockpit_su57.blend --python tools/cockpit/render_photo.py -- cams.json shots.json out_dir name ...
cams.json: name -> {w, h, p = rotation vector (3), eye (3), focal length px} with x_cam = R (x_dcs - eye), camera x right,
y down, z forward. shots.json: name -> {cam | look: [eye, target, fov deg], size, args, sun: direction towards the sun
(DCS axes), sun_power, sky, ground, ambient, exposure, scale, samples, crop, screens: {MFI|UFCP|RCD: png}}."""
import json, math, os, sys
import bpy
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from cockpit import layout as L
from common import paths

a = sys.argv[sys.argv.index("--") + 1:]; cams, shots, out, names = json.load(open(a[0])), json.load(open(a[1])), a[2], a[3:]
B = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))); sc = bpy.context.scene; T = lambda n: os.path.join(paths.COCKPIT_TEX, "su57_cpt_" + n); GLOW = []
def image(n, data=False):
    i = bpy.data.images.load(T(n), check_existing=True)
    if data: i.colorspace_settings.name = "Non-Color"
    return i
for m in [m for m in bpy.data.materials if m.name.startswith("su57_cpt_")]:       # EDM shader nodes -> what DCS shows, back faces culled for the camera
    n = m.name.replace("su57_cpt_", ""); m.use_nodes = True; nt = m.node_tree; nt.animation_data_clear(); nt.nodes.clear(); N, K = nt.nodes.new, nt.links.new; o = N("ShaderNodeOutputMaterial")
    if "glass" in n:
        g = N("ShaderNodeBsdfGlossy"); g.inputs["Roughness"].default_value = .01; g.inputs[0].default_value = (.75, .95, .80, 1) if n == "hudglass" else (.9, .95, .9, 1); t = N("ShaderNodeBsdfTransparent"); t.inputs[0].default_value = (.90, .86, .92, 1) if n == "hudglass" else (.95, .97, .95, 1); f = N("ShaderNodeFresnel"); f.inputs[0].default_value = 1.6; x = N("ShaderNodeMixShader"); K(f.outputs[0], x.inputs[0]); K(t.outputs[0], x.inputs[1]); K(g.outputs[0], x.inputs[2]); K(x.outputs[0], o.inputs[0])
        if n == "hudglass":                                                      # coating = alpha-blended dirt texture
            c = N("ShaderNodeTexImage"); c.image = image("hudglass_dirt.png"); df = N("ShaderNodeBsdfDiffuse"); tl = N("ShaderNodeBsdfTranslucent"); ad = N("ShaderNodeMixShader"); y = N("ShaderNodeMixShader"); K(c.outputs[0], df.inputs[0]); K(c.outputs[0], tl.inputs[0]); K(df.outputs[0], ad.inputs[1]); K(tl.outputs[0], ad.inputs[2]); K(c.outputs[1], y.inputs[0]); K(x.outputs[0], y.inputs[1]); K(ad.outputs[0], y.inputs[2]); K(y.outputs[0], o.inputs[0])
        continue
    bs = N("ShaderNodeBsdfPrincipled"); tr = N("ShaderNodeBsdfTransparent"); x = N("ShaderNodeMixShader"); geo = N("ShaderNodeNewGeometry"); lp = N("ShaderNodeLightPath"); mu = N("ShaderNodeMath"); mu.operation = "MULTIPLY"; K(geo.outputs["Backfacing"], mu.inputs[0]); K(lp.outputs["Is Camera Ray"], mu.inputs[1]); K(mu.outputs[0], x.inputs[0]); K(bs.outputs[0], x.inputs[1]); K(tr.outputs[0], x.inputs[2]); K(x.outputs[0], o.inputs[0])
    def tex(nm, data=False): t = N("ShaderNodeTexImage"); t.image = image(nm, data); return t.outputs[0]
    if n == "mirror": bs.inputs["Metallic"].default_value = 1; bs.inputs["Roughness"].default_value = .02; bs.inputs[0].default_value = (.7, .74, .78, 1)
    elif n.startswith("lamps"): i = tex("lamps_on.png" if "_on" in n else "lamps_off.png"); K(i, bs.inputs[0]); bs.inputs["Roughness"].default_value = .35; bs.inputs["Emission Strength"].default_value = 2.5 if "_on" in n else 0; K(i, bs.inputs["Emission Color"])
    elif n == "decals": K(tex("decals.dds"), bs.inputs[0]); bs.inputs["Roughness"].default_value = .45
    else:
        K(tex(n + "_diff.dds"), bs.inputs[0]); s = N("ShaderNodeSeparateColor"); K(tex(n + "_RoughMet.dds", True), s.inputs[0]); K(s.outputs[1], bs.inputs["Roughness"]); K(s.outputs[2], bs.inputs["Metallic"]); nm = N("ShaderNodeNormalMap"); K(tex(n + "_nrm.dds", True), nm.inputs[1]); K(nm.outputs[0], bs.inputs["Normal"]); K(tex(n + "_glow.dds"), bs.inputs["Emission Color"]); GLOW.append(bs.inputs["Emission Strength"])
for o in list(bpy.data.objects):
    if o.type in ("LIGHT",): bpy.data.objects.remove(o)
anim = [(o, int(o.animation_data.action.name.split("_")[0])) for o in bpy.data.objects if o.animation_data and o.animation_data.action]; rest = {o.name: o.matrix_basis.copy() for o, _ in anim}

def screen(name, o, u, v, w, h):
    """Emissive picture floating just over a display."""
    o, u, v = (B @ Vector(q) for q in (o, u, v)); me = bpy.data.meshes.new(name); me.from_pydata([o - u * w / 2 - v * h / 2, o + u * w / 2 - v * h / 2, o + u * w / 2 + v * h / 2, o - u * w / 2 + v * h / 2], [], [(0, 1, 2, 3)]); me.uv_layers.new().data.foreach_set("uv", (0, 0, 1, 0, 1, 1, 0, 1)); ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); t = nt.nodes.new("ShaderNodeTexImage"); e = nt.nodes.new("ShaderNodeEmission"); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); ad = nt.nodes.new("ShaderNodeAddShader"); ou = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(t.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], ad.inputs[0]); nt.links.new(tr.outputs[0], ad.inputs[1]); nt.links.new(ad.outputs[0], ou.inputs[0]); me.materials.append(m); ob.hide_render = True; return ob, t, e
S = L.SURFACES; u, r = L.UFCP_SCREEN, L.RC_DISPLAY; M = L.MFD
SCR = {"MFI": screen("MFI", L.ppos(0, M["L"]["v"], L.MFD_OFF - .0022), L.P_U, L.P_V, L.MFD_SCREEN[0] * 2, L.MFD_SCREEN[1]), "UFCP": screen("UFCP_S", L.point(S["ufcp"], u["s"], u["t"], .0066), S["ufcp"]["R"], S["ufcp"]["U"], u["w"], u["h"]), "RCD": screen("RCD", L.point(S["rfwd"], r["s"], r["t"], .0098), S["rfwd"]["R"], S["rfwd"]["U"], r["w"], r["h"])}

pr = bpy.context.preferences.addons["cycles"].preferences; sc.render.engine = "CYCLES"; pr.compute_device_type = "OPTIX"; pr.get_devices()
for d in pr.devices: d.use = d.type == "OPTIX"
sc.cycles.device = "GPU"; sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"; sc.cycles.max_bounces = 8; sc.render.use_persistent_data = True; sc.render.image_settings.file_format = "PNG"; sc.view_settings.view_transform = "AgX"
cd = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cd); sc.collection.objects.link(co); sc.camera = co; cd.sensor_width = 36; cd.sensor_fit = "HORIZONTAL"; cd.clip_start = .02
sl = bpy.data.lights.new("s", "SUN"); sl.angle = .0093; so = bpy.data.objects.new("s", sl); sc.collection.objects.link(so)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes["Background"]; tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Generated"], sp.inputs[0]); mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = -1; nt.links.new(sp.outputs[2], mr.inputs[0]); ra = nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(mr.outputs[0], ra.inputs[0]); nt.links.new(ra.outputs[0], bg.inputs[0]); cr = ra.color_ramp; cr.elements[0].position = .495; cr.elements[1].position = .505; cr.elements.new(1.0)
for name in names:
    s = shots[name]; args = {int(k): v for k, v in s.get("args", {}).items()}
    for f in sorted({100} | {round(100 + 100 * v) for v in args.values()}):
        sc.frame_set(f); got = {o.name: o.matrix_basis.copy() for o, n in anim if round(100 + 100 * args.get(n, 0)) == f}; rest.update(got)
    acts = [(o, o.animation_data.action) for o, _ in anim]
    for o, _ in anim: o.animation_data.action = None; o.matrix_basis = rest[o.name]
    for g in GLOW: g.default_value = s.get("backlight", 0)
    for k, (ob, t, e) in SCR.items():
        p = s.get("screens", {}).get(k); ob.hide_render = not p
        if p: t.image = bpy.data.images.load(p, check_existing=True); e.inputs[1].default_value = s.get("screen_power", 1.0)
    if "cam" in s:
        c = cams[s["cam"]]; W, H = c["w"], c["h"]; p = c["p"]; rv = Vector(p[:3]); R = Matrix.Rotation(rv.length, 3, rv.normalized()); eye, f = Vector(p[3:6]), p[6]
    else:
        W, H = s.get("size", (1600, 1000)); eye, tg, fov = s["look"]; eye = Vector(eye); z = (Vector(tg) - eye).normalized(); xx = z.cross(Vector((0, 1, 0))).normalized(); R = Matrix((xx, z.cross(xx), z)); f = W / 2 / math.tan(math.radians(fov) / 2)
    co.matrix_world = Matrix.Translation(B @ eye) @ (B @ R.transposed() @ Matrix(((1, 0, 0), (0, -1, 0), (0, 0, -1)))).to_4x4(); cd.lens = f * 36 / W; crop = s.get("crop")
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, round(100 * float(os.environ.get("SCALE", s.get("scale", 1)))); sc.render.use_border = sc.render.use_crop_to_border = bool(crop)
    if crop: sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = crop[0] / W, crop[2] / W, 1 - crop[3] / H, 1 - crop[1] / H
    so.rotation_euler = (B @ Vector(s.get("sun", (.1, .9, -.4)))).to_track_quat("Z", "Y").to_euler(); sl.energy = s.get("sun_power", 5); sl.color = (1, .95, .88)
    cr.elements[0].color = (*s.get("ground", (.42, .39, .34)), 1); cr.elements[1].color = (*s.get("horizon", (.85, .86, .86)), 1); cr.elements[2].color = (*s.get("sky", (.40, .56, .80)), 1); bg.inputs[1].default_value = s.get("ambient", 1.0)
    sc.view_settings.exposure = s.get("exposure", 0); sc.view_settings.look = s.get("look_name", "AgX - Medium High Contrast"); sc.cycles.samples = int(os.environ.get("SPP", s.get("samples", 96))); sc.render.filepath = os.path.join(out, f"c_{name}.png"); bpy.ops.render.render(write_still=True)
    for o, ac in acts: o.animation_data.action = ac
