"""Render the exterior from solved photo cameras (Cycles), to compare the model with reference photos.
Usage: blender --background SU57/Shapes/Source/su57_edm_setup.blend --python tools/exterior/render_photo.py -- cams.json shots.json out_dir [name ...]
cams.json: name -> {w, h, f, R, t} with x_cam = R x_dcs + t (camera x right, y down, z forward).
shots.json: name -> {args: {"0": 1, ...}, sun: [azimuth, elevation] in degrees in the camera's frame (0 = behind the camera,
90 = right), stores: {station: weapon of missile_shapes.py}, depth (true: also save r_<name>_depth.npz with the camera, for flame_sim.py), sky, ground, sun_power, exposure, samples, scale, camera (look-at instead of cams.json), up (which way is up, for a banked jet)}."""
import json, math, os, sys
import bpy
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import paths

a = sys.argv[sys.argv.index("--") + 1:]; cams, shots, out = json.load(open(a[0])), json.load(open(a[1])), os.path.abspath(a[2]); only = a[3:] or list(shots)
B = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))); sc = bpy.context.scene

# ---- what DCS would hide
for o in list(bpy.data.objects):
    if o.type != "MESH": continue
    mat = o.data.materials[0].name if o.data.materials else ""
    if not mat or mat.lower().startswith("su57_light") or any(c.name == "Collision" for c in o.users_collection) or o.name.startswith(("Damage", "Hole", "Dmg", "Drag_Chute", "Probe", "LOD")) or "amage" in o.name or "hole" in mat.lower(): bpy.data.objects.remove(o)

# ---- materials
def img(name):
    for d, e in ((paths.LIVERY, ".dds"), (paths.MOD_TEXTURES, ".dds"), (paths.MOD_TEXTURES, ".png"), (paths.COCKPIT_TEX, ".dds")):
        p = os.path.join(d, name + e)
        if os.path.exists(p): return bpy.data.images.load(p, check_existing=True)
LIV = os.environ.get("SU57_LIVERY")
for m in bpy.data.materials:
    n = m.name; low = n.lower(); flat = m.get("su57"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled"); o = nt.nodes.new("ShaderNodeOutputMaterial"); L.new(bs.outputs[0], o.inputs[0])
    if low.startswith(("su57_nozzleglow", "su57_ab_")):          # additive, as in the game
        e = nt.nodes.new("ShaderNodeEmission"); t = nt.nodes.new("ShaderNodeTexImage"); t.image = img("su57_ab_plume" if "_ab_" in low else "su57_nozzle_glow"); e.inputs[1].default_value = 3.0 if "_ab_" in low else 2.2
        a = nt.nodes.new("ShaderNodeAddShader"); L.new(t.outputs[0], e.inputs[0]); L.new(e.outputs[0], a.inputs[0]); L.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs[0], a.inputs[1]); L.new(a.outputs[0], o.inputs[0]); continue
    if low == "su57_glass":
        g = nt.nodes.new("ShaderNodeBsdfGlossy"); g.inputs["Roughness"].default_value = .015; g.inputs["Color"].default_value = (.95, .95, .92, 1)
        t = nt.nodes.new("ShaderNodeBsdfTransparent"); t.inputs[0].default_value = (.94, .985, .98, 1); fr = nt.nodes.new("ShaderNodeFresnel"); fr.inputs[0].default_value = 1.65
        x = nt.nodes.new("ShaderNodeMixShader"); bo = nt.nodes.new("ShaderNodeMath"); bo.operation = "MAXIMUM"; bo.inputs[1].default_value = .11; L.new(fr.outputs[0], bo.inputs[0]); L.new(bo.outputs[0], x.inputs[0]); L.new(t.outputs[0], x.inputs[1]); L.new(g.outputs[0], x.inputs[2]); L.new(x.outputs[0], o.inputs[0]); continue
    tex = m.get("su57_tex")
    if flat is not None and not tex:
        c = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in flat[:3]]
        bs.inputs["Base Color"].default_value = (*c, 1); bs.inputs["Roughness"].default_value = flat[3]; bs.inputs["Metallic"].default_value = flat[4]; continue
    base = {"su57_airframe": "su57_airframe", "su57_wings": "su57_wings", "su57_nozzle": "su57_nozzle"}.get(low) or tex
    if not base: continue
    ti = {}
    for k in ("diff", "RoughMet", "nrm"):
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = img(f"{base}_{k}") or img(base); ti[k] = t
        if k == "diff" and LIV and LIV != "default" and base != "su57_nozzle" and not tex: t.image = bpy.data.images.load(os.path.join(os.path.dirname(paths.LIVERY), LIV, base + "_diff.dds"))
        own = os.path.join(os.path.dirname(paths.LIVERY), LIV or "", f"{base}_{k}.dds")
        if k != "diff" and LIV and LIV != "default" and not tex and os.path.exists(own): t.image = bpy.data.images.load(own)
        if k != "diff": t.image.colorspace_settings.name = "Non-Color"
    se = nt.nodes.new("ShaderNodeSeparateColor"); L.new(ti["RoughMet"].outputs[0], se.inputs[0]); mu = nt.nodes.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; mu.inputs[0].default_value = .7
    L.new(ti["diff"].outputs[0], mu.inputs[6]); L.new(se.outputs[0], mu.inputs[7]); L.new(mu.outputs[2], bs.inputs["Base Color"]); L.new(se.outputs[1], bs.inputs["Roughness"]); L.new(se.outputs[2], bs.inputs["Metallic"])
    nm = nt.nodes.new("ShaderNodeNormalMap"); L.new(ti["nrm"].outputs[0], nm.inputs[1]); L.new(nm.outputs[0], bs.inputs["Normal"])

# ---- stores, hung on the station connectors
from weapons import build_missiles as BM
HUNG = {}
for name in only:
    for st, w in shots[name].get("stores", {}).items():
        o = BM.preview_object(w); sc.collection.objects.link(o); o.location = bpy.data.objects[f"Pylon{st}"].matrix_world.translation; HUNG[o] = name

# ---- pose: sample every action once at the frames needed, then drop the animation
anim = [(o, int(o.animation_data.action.name.split("_")[0])) for o in bpy.data.objects if o.animation_data and o.animation_data.action and o.animation_data.action.name.split("_")[0].isdigit()]
frames = sorted({100} | {round(100 + 100 * float(v)) for s in shots.values() for v in s.get("args", {}).values()} | {200}); POSE = {}
for f in frames: sc.frame_set(f); POSE[f] = {o.name: o.matrix_basis.copy() for o, _ in anim}
for o, _ in anim: o.animation_data_clear()

# ---- renderer
sc.render.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices()
for d in pr.devices: d.use = d.type == "OPTIX"
sc.cycles.device = "GPU"; sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"; sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 64; sc.render.use_persistent_data = True
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"; sc.view_settings.view_transform = "Standard"
cd = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cd); sc.collection.objects.link(co); sc.camera = co; cd.sensor_width = 36
sl = bpy.data.lights.new("s", "SUN"); sl.angle = .0093; so = bpy.data.objects.new("s", sl); sc.collection.objects.link(so)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes["Background"]; tc = nt.nodes.new("ShaderNodeTexCoord")
dot = nt.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"; nt.links.new(tc.outputs["Generated"], dot.inputs[0]); mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = -1; nt.links.new(dot.outputs["Value"], mr.inputs[0])
ra = nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(mr.outputs[0], ra.inputs[0]); nt.links.new(ra.outputs[0], bg.inputs[0]); cr = ra.color_ramp; cr.elements[0].position = .47; cr.elements[1].position = .53; cr.elements.new(1.0)
gp = bpy.data.meshes.new("g"); gp.from_pydata([(-400, -400, 0), (400, -400, 0), (400, 400, 0), (-400, 400, 0)], [], [(0, 1, 2, 3)]); go = bpy.data.objects.new("g", gp); sc.collection.objects.link(go); gm = bpy.data.materials.new("g"); gm.use_nodes = True; gp.materials.append(gm)

for name in only:
    s = shots[name]; args = {int(k): v for k, v in s.get("args", {}).items()}; args.update({307 + int(st): 1 for st in s.get("stores", {}) if int(st) not in range(4, 10)})
    for o, n_ in HUNG.items(): o.hide_render = n_ != name
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.startswith(("Canopy_Glass", "Windscreen")) and o.data.materials[0].name == "SU57_Glass": o.hide_render = bool(s.get("noglass"))
    for o, n in anim: o.matrix_basis = POSE[round(100 + 100 * args.get(n, 0))][o.name]
    c = cams[s.get("cam", name)] if "camera" not in s else None
    if c: R = Matrix(c["R"]); t = Vector(c["t"]); W, H, f = c["w"], c["h"], c["f"]
    else:
        W, H = s.get("size", (1400, 900)); p, q = Vector(s["camera"][0]), Vector(s["camera"][1]); z = (q - p).normalized(); xx = z.cross(Vector(s.get("up", (0, 1, 0)))).normalized(); y = z.cross(xx)
        R = Matrix((xx, y, z)); t = -(R @ p); f = s["camera"][2] / 36 * W
    k = s.get("scale", 1.0); crop = s.get("crop")
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, round(100 * k)
    sc.render.use_border = sc.render.use_crop_to_border = bool(crop)
    if crop: sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = crop[0] / W, crop[2] / W, 1 - crop[3] / H, 1 - crop[1] / H
    cd.lens = f * 36 / W; cd.sensor_fit = "HORIZONTAL"; loc = B @ (-(R.transposed() @ t)); rot = B @ R.transposed() @ Matrix(((1, 0, 0), (0, -1, 0), (0, 0, -1)))
    co.matrix_world = Matrix.Translation(loc) @ rot.to_4x4(); dist = loc.length; cd.clip_start, cd.clip_end = max(dist - 60, .1), dist + 1500
    grounded = "gear" in s
    up = (B @ Vector(s.get("up", (0, 1, 0)))).normalized() if grounded or not c else (B @ R.transposed() @ Vector((0, -1, 0))).normalized()
    fw = B @ R.transposed() @ Vector((0, 0, 1)); fw = (fw - up * fw.dot(up)).normalized(); rt = fw.cross(up)
    az, el = map(math.radians, s["sun"]); d = (-fw * math.cos(az) + rt * math.sin(az)) * math.cos(el) + up * math.sin(el)          # towards the sun
    so.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); sl.energy = s.get("sun_power", 4.0); sl.color = s.get("sun_color", (1, .96, .90))
    dot.inputs[1].default_value = up; cr.elements[0].color = (*s.get("ground", (.10, .11, .09)), 1); cr.elements[1].color = (*s.get("horizon", (.55, .66, .80)), 1); cr.elements[2].color = (*s.get("sky", (.16, .30, .62)), 1); bg.inputs[1].default_value = s.get("ambient", 1.0)
    go.hide_render = not grounded; go.location = (0, 0, s.get("gear", 0)); gm.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (*s.get("floor", (.30, .29, .27)), 1); gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .9
    for o in [o for o in bpy.data.objects if o.name.startswith("fill")]: bpy.data.objects.remove(o)
    for x, y, z, watt in s.get("fill", ()):                      # stands in for the light DCS leaves in cavities (it knows no real occlusion)
        fl = bpy.data.lights.new("fill", "POINT"); fl.energy = watt; fl.shadow_soft_size = .3; fo = bpy.data.objects.new("fill", fl); sc.collection.objects.link(fo); fo.location = B @ Vector((x, y, z))
    sc.render.film_transparent = not grounded and not s.get("opaque"); sc.view_settings.exposure = s.get("exposure", -0.12); sc.cycles.samples = s.get("samples", 48)
    sc.render.filepath = os.path.join(out, f"r_{name}.png"); bpy.ops.render.render(write_still=True)
    if s.get("depth"):                                               # distance along the view axis of every pixel, plus the camera (DCS axes)
        go.hide_viewport = not grounded; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); w_, h_ = round(W * k), round(H * k); D = np.full((h_, w_), 1e6, np.float32); M = rot.to_3x3() if hasattr(rot, "to_3x3") else rot
        for yy in range(h_):
            for xi in range(w_):
                d = M @ Vector(((xi + .5 - w_ / 2) / (f * k), -(yy + .5 - h_ / 2) / (f * k), -1)); hit, hp, *_ = sc.ray_cast(dg, loc, d.normalized())
                if hit: D[yy, xi] = (hp - loc).dot(M @ Vector((0, 0, -1)))
        np.savez_compressed(os.path.join(out, f"r_{name}_depth.npz"), depth=D, R=np.array(R), t=np.array(t), f=f * k)
