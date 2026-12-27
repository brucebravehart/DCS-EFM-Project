"""Skies for the menu art: volumetric clouds under a physical sky (Cycles; run inside Blender).

    blender --background --python tools/menu_art/render_clouds.py -- <out folder> [name ...] [--scale 0.5]

One Blender unit is 100 m. Writes sky_<name>.png.
"""
import math, os, sys
import bpy
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]; k = float(a[a.index("--scale") + 1]) if "--scale" in a else 1.0; out = os.path.abspath(a[0])
# camera height, target pitch (deg), lens, sun (elevation, azimuth from the view direction), cover, exposure, size, seed
SKIES = {
    "menu":  dict(h=26, pitch=-7, lens=32, sun=(16, 118), cover=.53, exp=-4.5, size=(1280, 1024), seed=3.0, dens=2.6),
    "strip": dict(h=20.5, pitch=2.5, lens=46, sun=(14, 125), cover=.52, exp=-4.3, size=(1920, 570), seed=11.0, dens=2.4),
    "brief": dict(h=30, pitch=-24, lens=34, sun=(38, 100), cover=.50, exp=-5.0, size=(640, 640), seed=21.0, dens=2.6),
}
names = [n for n in a[1:] if n in SKIES] or list(SKIES); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.preferences.addon_enable(module="cycles"); pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices(); [setattr(d, "use", d.type == "OPTIX") for d in pr.devices]
sc.render.engine = "CYCLES"; c = sc.cycles; c.device = "GPU"; c.samples = 56; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.volume_bounces = 4; c.max_bounces = 8; c.volume_max_steps = 512
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.render.image_settings.file_format = "PNG"
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree; sky = nt.nodes.new("ShaderNodeTexSky"); nt.links.new(sky.outputs[0], nt.nodes["Background"].inputs[0]); sky.altitude = 2500; sky.sun_disc = False
sl = bpy.data.lights.new("sun", "SUN"); sl.angle = .0093; so = bpy.data.objects.new("sun", sl); sc.collection.objects.link(so)
sea = bpy.data.meshes.new("sea"); R = 3000; sea.from_pydata([(-R, -R, 0), (R, -R, 0), (R, R, 0), (-R, R, 0)], [], [(0, 1, 2, 3)]); sob = bpy.data.objects.new("sea", sea); sc.collection.objects.link(sob); m = bpy.data.materials.new("sea"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.012, .030, .045, 1); b.inputs["Roughness"].default_value = .22; sea.materials.append(m)
n_ = m.node_tree.nodes.new("ShaderNodeTexNoise"); n_.inputs["Scale"].default_value = 3; bu = m.node_tree.nodes.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = .5; m.node_tree.links.new(n_.outputs[0], bu.inputs["Height"]); m.node_tree.links.new(bu.outputs[0], b.inputs["Normal"])
D, Z0, Z1 = 520, 8, 20; me = bpy.data.meshes.new("box"); me.from_pydata([(x, y, z) for z in (Z0, Z1) for x, y in ((-D * .1, -D / 2), (D, -D / 2), (D, D / 2), (-D * .1, D / 2))], [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
box = bpy.data.objects.new("clouds", me); sc.collection.objects.link(box); vm = bpy.data.materials.new("cloud"); vm.use_nodes = True; nt = vm.node_tree; nt.nodes.clear(); N, K = nt.nodes.new, nt.links.new
g = N("ShaderNodeNewGeometry"); o = N("ShaderNodeOutputMaterial"); v = N("ShaderNodeVolumeScatter"); v.inputs["Anisotropy"].default_value = .55; v.inputs["Color"].default_value = (.995, .997, 1, 1); K(v.outputs[0], o.inputs["Volume"])
def mth(op, x, y=0.0, clamp=False):
    n = N("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
    for i, q in enumerate((x, y)):
        if isinstance(q, (int, float)): n.inputs[i].default_value = q
        else: K(q, n.inputs[i])
    return n.outputs[0]
off = N("ShaderNodeVectorMath"); K(g.outputs["Position"], off.inputs[0]); sp = N("ShaderNodeSeparateXYZ"); K(g.outputs["Position"], sp.inputs[0])
def noise(scale, detail, squash=1.0):
    mp = N("ShaderNodeVectorMath"); mp.operation = "MULTIPLY"; K(off.outputs[0], mp.inputs[0]); mp.inputs[1].default_value = (scale, scale, scale * squash); n = N("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1; n.inputs["Detail"].default_value = detail; n.inputs["Roughness"].default_value = .58; K(mp.outputs[0], n.inputs["Vector"]); return n.outputs[0]
hz = mth("DIVIDE", mth("SUBTRACT", sp.outputs[2], Z0), Z1 - Z0); big, mid, fine = noise(.022, 2), noise(.10, 7), noise(.55, 5)
shape = mth("ADD", mth("MULTIPLY", big, .75), mth("ADD", mth("MULTIPLY", mid, .52), mth("MULTIPLY", fine, .10))); thr = mth("ADD", 0.0, mth("MULTIPLY", mth("POWER", hz, 1.6), .30)); d = mth("MULTIPLY", mth("SUBTRACT", mth("SUBTRACT", shape, thr), 0.70), 9.0, True); low = mth("MULTIPLY", hz, 9.0, True); dens = mth("MULTIPLY", mth("MULTIPLY", d, low), .5); K(dens, v.inputs["Density"]); me.materials.append(vm)
cov, dn = d.node, dens.node
sub = [n for n in nt.nodes if n.type == "MATH" and n.operation == "SUBTRACT" and abs(n.inputs[1].default_value - .70) < 1e-6][0]
cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co; cam.clip_end = 5000
for n in names:
    s = SKIES[n]; off.inputs[1].default_value = (s["seed"] * 37, s["seed"] * 91, s["seed"] * 13); sub.inputs[1].default_value = 1.16 - s["cover"]; dn.inputs[1].default_value = s["dens"]
    el, az = map(math.radians, s["sun"]); d3 = Vector((math.cos(el) * math.cos(az), -math.cos(el) * math.sin(az), math.sin(el))); so.rotation_euler = d3.to_track_quat("Z", "Y").to_euler()
    try: sky.sun_elevation = el; sky.sun_rotation = math.atan2(d3.x, d3.y)
    except Exception as e: print("sky", e)
    warm = max(0, 1 - s["sun"][0] / 30); sl.color = (1, 1 - .30 * warm, 1 - .55 * warm); sl.energy = 150
    nt_ = w.node_tree; nt_.nodes["Background"].inputs[1].default_value = 1.0
    co.location = (0, 0, s["h"]); p = math.radians(s["pitch"]); co.rotation_euler = Vector((math.cos(p), 0, math.sin(p))).to_track_quat("-Z", "Y").to_euler(); cam.lens = s["lens"]
    sc.view_settings.exposure = s["exp"]; sc.render.resolution_x, sc.render.resolution_y = (int(q * k) for q in s["size"]); sc.render.filepath = os.path.join(out, f"sky_{n}.png"); bpy.ops.render.render(write_still=True)
