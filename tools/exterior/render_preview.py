"""Render quick Workbench previews of a saved .blend (no DCS needed).
    blender --background <file.blend> --python tools/exterior/render_preview.py -- <out_prefix> [exterior|cockpit]
Writes <out_prefix>_<view>.png. Hides empties and collision shells; textures shown when available."""
import bpy, sys, math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
prefix, mode = argv[0], (argv[1] if len(argv) > 1 else "exterior")
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light = "STUDIO"; sh.color_type = "TEXTURE"; sh.show_cavity = True; sh.show_shadows = False
sc.render.resolution_x, sc.render.resolution_y = 1600, 900
sc.render.film_transparent = False
sc.world = sc.world or bpy.data.worlds.new("W")
for ob in sc.objects:
    if ob.type != "MESH" or ob.display_type == "WIRE" or any(c.name == "Collision" for c in ob.users_collection):
        ob.hide_render = True
sc.frame_set(int(argv[2]) if len(argv) > 2 else 100)

cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam")); sc.collection.objects.link(cam)
sc.camera = cam

def shoot(name, loc, target, lens=50):
    cam.location = Vector(loc); cam.data.lens = lens
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = f"{prefix}_{name}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", sc.render.filepath)

if mode == "cockpit":   # Blender frame: x fwd, y left, z up; eye near (0.05, 0, 0.10)
    shoot("pilot", (0.0, 0.0, 0.12), (0.8, 0.0, -0.20), lens=18)
    shoot("left", (0.0, 0.0, 0.12), (0.3, 0.45, -0.40), lens=18)
else:
    shoot("front34", (16, -14, 7), (0, 0, 0), lens=45)
    shoot("rear34", (-17, 13, 6), (-1, 0, 0), lens=45)
    shoot("top", (0, 0, 40), (0, 0, 0), lens=45)
    shoot("under", (6, -10, -9), (0, 0, -0.5), lens=40)
