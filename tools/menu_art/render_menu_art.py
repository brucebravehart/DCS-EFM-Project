"""Renders the Su-57 menu art layers from the exterior scene (run inside Blender, after exterior/build_exterior.py).

    blender --background SU57/Shapes/Source/su57_edm_setup.blend --python tools/menu_art/render_menu_art.py

Writes transparent PNG layers to SU57/Shapes/Source/menu_*.png; tools/menu_art/make_menu_art.py turns them into
the DCS module images (Skins/1/icon*.png, Skins/1/ME/*.png).
"""
import os, sys
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # tools/
from common import paths

OUT = paths.SHAPES_SRC
sc = bpy.context.scene
sc.frame_set(100)                                    # every draw argument at 0: gear up, canopy closed

def is_visual(ob):
    return ob.type == "MESH" and ob.display_type != "WIRE" and \
        not any(c.name == "Collision" for c in ob.users_collection)

smoke = bpy.data.materials.new("menu_canopy_smoke")
smoke.diffuse_color = (0.05, 0.07, 0.10, 1.0)
smoke.roughness, smoke.metallic = 0.15, 0.4
for ob in sc.objects:
    ob.hide_render = not is_visual(ob)
    if is_visual(ob) and "Glass" in ob.name:
        ob.data.materials.clear(); ob.data.materials.append(smoke)

sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light, sh.color_type, sh.show_backface_culling = "STUDIO", "TEXTURE", False
sh.show_cavity, sh.cavity_type = True, "BOTH"
sh.show_shadows, sh.shadow_intensity = True, 0.35
sh.show_specular_highlight = True
sc.display.shadow_focus = 0.2
sc.render.film_transparent = True
sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGBA"
sc.view_settings.view_transform = "Standard"

cam = bpy.data.objects.new("MenuCam", bpy.data.cameras.new("MenuCam"))
sc.collection.objects.link(cam); sc.camera = cam

def shoot(name, res, loc, tgt, lens=50, ortho=None, up="Y", flat=False):
    sc.render.resolution_x, sc.render.resolution_y = res
    cam.data.type = "ORTHO" if ortho else "PERSP"
    if ortho: cam.data.ortho_scale = ortho
    cam.data.lens = lens
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat("-Z", up).to_euler()
    sh.light = "FLAT" if flat else "STUDIO"
    sh.show_cavity = sh.show_shadows = not flat
    sc.render.filepath = os.path.join(OUT, f"menu_{name}.png")
    bpy.ops.render.render(write_still=True)

# Blender frame: x fwd, -y right wing, z up. Hero: banking towards the camera, seen from front-left, slightly above.
shoot("hero", (2560, 1600), (27.0, 21.0, 8.5), (-0.5, 0.0, 0.0), lens=55)
shoot("hero_low", (2560, 1600), (24.0, -26.0, -3.5), (-0.5, 0.0, 0.4), lens=55)
# top-view plan form for the icon (flat light, silhouette)
shoot("plan", (1024, 1024), (0.0, 0.0, 40.0), (0.0, 0.0, 0.0), ortho=21.0, up="X", flat=True)
print("menu art layers written to", OUT)
