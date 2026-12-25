"""Blender helpers shared by the EDM build scripts (exterior/build_exterior.py, cockpit/build_cockpit.py).

Everything here talks to ED's Blender EDM exporter add-on (io_scene_edm), which must be enabled. Rules
learned the hard way, kept in one place:

  * Frames: DCS is x forward, y up, z right; Blender (and 3ds Max) is x forward, y left, z up. d2b() converts.
  * Animation: one action per object, named '<arg>_<anything>'. The exporter reads the DCS draw argument from
    the leading number. Frames 0 / 100 / 200 map to argument -1 / 0 / +1, keys must be LINEAR.
  * Materials must use the add-on's own shader nodes (EdmDefaultShaderNodeType, EdmGlassShaderNodeType, ...);
    a plain node group exports as an error. Base colour is only exported from a linked image texture.
  * Glass is only transparent if a linked RGBA 'dirt' texture supplies the alpha (about 3%). A plain dirt
    colour exports opaque.
  * Object roles (connector, collision shell, bounding box, fake light) are Object.EDMProps.SPECIAL_TYPE.
  * DCS culls back faces: every face must point towards where it is seen from.
"""
import time
import os
import sys

import bpy
from mathutils import Vector

TODO = []   # manual follow-ups collected while building; print_todo() lists them at the end

EDM_NODE_TYPES = {
    "EDM_Default_Material": "EdmDefaultShaderNodeType",
    "EDM_Glass_Material": "EdmGlassShaderNodeType",
    "EDM_Mirror_Material": "EdmMirrorShaderNodeType",
    "EDM_Fake_Omni_Material": "EdmFakeOmniShaderNodeType",
}


def d2b(v):
    """DCS (x fwd, y up, z right) -> Blender (x fwd, y left, z up)."""
    return Vector((v[0], -v[2], v[1]))


def b2d(v):
    """Blender -> DCS, the inverse of d2b()."""
    return [v[0], v[2], -v[1]]


def prepare_scene(scene):
    """Frame range 0..200 (= arg -1..+1) and linear keys, which is all EDM supports."""
    scene.frame_start, scene.frame_end = 0, 200
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"


def edm_type(ob, special_type):
    """Set Obj.Type of the EDM panel (CONNECTOR, COLLISION_SHELL, BOUNDING_BOX, USER_BOX, FAKE_LIGHT, ...)."""
    try:
        ob.EDMProps.SPECIAL_TYPE = special_type
    except AttributeError:
        TODO.append(f"Object {ob.name}: Obj.Type = {special_type} (EDM add-on not enabled?)")


def material_descriptions():
    """The add-on's material descriptions (the add-on puts its 'materials' package on sys.path)."""
    from materials.materials import build_material_descriptions
    return build_material_descriptions()


# ---------------------------------------------------------------- materials
def edm_node(nt, kind):
    """Add the add-on's shader node for `kind` (a key of EDM_NODE_TYPES) to node tree nt, or None if the
    add-on is missing."""
    try:
        node = nt.nodes.new(EDM_NODE_TYPES[kind])
        node.post_init(material_descriptions()[kind])
        node.width = 400
        return node
    except Exception as exc:
        TODO.append(f"Could not create {kind} node ({exc}); enable the EDM add-on and re-run.")
        return None


def new_material(name, kind="EDM_Default_Material"):
    """Empty material with one EDM shader node wired to the output. Returns (material, node); node is None
    when the add-on is missing (the material then has no surface shader)."""
    m = bpy.data.materials.new(name)
    if hasattr(m, "use_nodes") and not m.use_nodes:
        m.use_nodes = True                          # always on in Blender 5+
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    node = edm_node(nt, kind)
    if node is not None and node.outputs:
        nt.links.new(node.outputs[0], out.inputs["Surface"])
    return m, node


def link_image(m, node, image, socket, output="Color"):
    """Image texture node feeding `socket` of the EDM node."""
    nt = m.node_tree
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = image
    nt.links.new(t.outputs[output], node.inputs[socket])
    return t


def save_png(name, folder, w, h, pixels, alpha):
    """New Blender image from a flat RGBA pixel list, saved as <folder>/<name>.png."""
    os.makedirs(folder, exist_ok=True)
    img = bpy.data.images.new(name, w, h, alpha=alpha)
    if alpha:
        img.alpha_mode = "STRAIGHT"
    img.pixels[:] = pixels
    img.filepath_raw = os.path.join(folder, name + ".png")
    img.file_format = "PNG"
    for k in range(20):                      # a viewer or virus scanner can hold the old file for a moment
        try:
            img.save(); break
        except RuntimeError:
            if k == 19: raise
            time.sleep(0.3)
    return img


def solid_image(name, folder, rgb):
    """16x16 single-colour PNG: the exporter only writes base colour from a texture."""
    return save_png(name, folder, 16, 16, [*rgb, 1.0] * 256, alpha=False)


def set_enum(node, wanted):
    """Set the node's drop-down (enum) properties to each identifier in `wanted` that one of them offers.
    The add-on abbreviates the property names, so match by enum item rather than by property name."""
    for prop in node.bl_rna.properties:
        if prop.type == "ENUM":
            for want in wanted:
                if want in [i.identifier for i in prop.enum_items]:
                    setattr(node, prop.identifier, want)


def setup_glass(m, node, filter_rgb, dirt_folder, dirt_name, dirt_rgb=(0.72, 0.70, 0.62), dirt_alpha=0.03):
    """Make an EDM glass material see-through.

    The node defaults (50% grey filter, 'Instrumental' glass type) look dark in DCS. The glass colour is the
    filter the world is seen through, so keep it near white. Transparency comes ONLY from the alpha of a
    linked dirt texture (ED's Learning_Demo/Glass.blend does the same): a plain 'Diffuse Color (Dirt)'
    exports as an opaque colour and the 'Diffuse Alpha*' value is ignored."""
    if node is None:
        TODO.append(f"{m.name}: EDM glass node missing, the glass will not be transparent.")
        return

    def put(sock, val):
        if sock in node.inputs:
            node.inputs[sock].default_value = val
        else:
            TODO.append(f"{m.name}: input '{sock}' not found on the glass node")
    put("Glass Color (Color Filter)", (*filter_rgb, 1.0))
    put("Opacity Value", 1.0)

    dirt = bpy.data.images.get(dirt_name) or save_png(dirt_name, dirt_folder, 16, 16,
                                                      [*dirt_rgb, dirt_alpha] * 256, alpha=True)
    t = m.node_tree.nodes.new("ShaderNodeTexImage")
    t.image = dirt
    for out_sock, in_sock in (("Color", "Diffuse Color (Dirt)"), ("Alpha", "Diffuse Alpha*")):
        if in_sock in node.inputs:
            m.node_tree.links.new(t.outputs[out_sock], node.inputs[in_sock])
        else:
            TODO.append(f"{m.name}: input '{in_sock}' not found on the glass node")
    # cockpit glass type, alpha blending, and clear glass must not cast shadows
    set_enum(node, ("GLASS_COCKPIT", "ALPHA_BLENDING", "SHADOW_CASTER_NO"))


# ---------------------------------------------------------------- save / export
def save_blend(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=path)


def export_from_argv(scene):
    """`blender --background --python <script> -- <out.edm>`: export to <out.edm> when given."""
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if argv:
        out = os.path.abspath(argv[0])
        os.makedirs(os.path.dirname(out), exist_ok=True)
        scene.edm_export_path = out
        print("=== EDM export:", out, bpy.ops.edm.export(filepath=out))


def print_todo():
    if TODO:
        print("Remaining manual steps (%d):" % len(TODO))
        for t in dict.fromkeys(TODO):
            print("  -", t)
