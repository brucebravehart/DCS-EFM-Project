"""Build a basic (graybox) Su-57 cockpit for DCS with ED's Blender EDM exporter.

Run headless (Blender 5.x with the io_scene_edm add-on enabled):
    blender --background --python tools/art/build_cockpit.py -- SU57/Cockpit/Shape/Cockpit_Su-57.edm

Coordinates: written in the DCS cockpit frame (x fwd, y up, z right, metres, origin = cockpit_local_point
of mainpanel_init.lua; the eye is near (0.05, 0.10, 0)), converted to Blender (x fwd, y left, z up).

Contents (all driven by the existing Lua):
  * tub, seat, side consoles, front panel with two MFI bezels, glareshield, HUD with combiner glass, canopy arches
  * stick (args 231 pitch / 232 roll), throttle (233), from the gauges in mainpanel_init.lua
  * 34 switches/buttons/knobs on args 100..161 with connectors PNT_100..PNT_161 (clickabledata.lua)
  * display connectors PNT_HUD_* / PNT_MFI_L_* / PNT_MFI_R_* (device_init.lua indicators)
  * solid-colour 16x16 PNG textures in SU57/Cockpit/Textures (the exporter writes base colour only as a texture)
Key frames: 0 / 100 / 200 = arg -1 / 0 / +1 (linear).
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix, Quaternion

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
TEXDIR = os.path.join(ROOT, "SU57", "Cockpit", "Textures")
os.makedirs(TEXDIR, exist_ok=True)

bpy.ops.wm.read_homefile(use_empty=True)
scene = bpy.context.scene
scene.frame_start, scene.frame_end = 0, 200
bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"

from materials.materials import build_material_descriptions   # io_scene_edm add-on module
DESCS = build_material_descriptions()

def d2b(v):                       # DCS (x fwd, y up, z right) -> Blender (x fwd, y left, z up)
    return Vector((v[0], -v[2], v[1]))

# ---------------------------------------------------------------- textures + materials
def texture(name, rgb):
    path = os.path.join(TEXDIR, name + ".png")
    img = bpy.data.images.new(name, 16, 16, alpha=False)
    img.pixels[:] = [*rgb, 1.0] * 256
    img.filepath_raw = path; img.file_format = "PNG"; img.save()
    return img

def material(name, rgb=None, glass=False):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL": nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    kind = "EDM_Glass_Material" if glass else "EDM_Default_Material"
    g = nt.nodes.new("EdmGlassShaderNodeType" if glass else "EdmDefaultShaderNodeType")
    g.post_init(DESCS[kind]); g.width = 400
    nt.links.new(g.outputs[0], out.inputs["Surface"])
    if rgb:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = texture(name.lower(), rgb)
        nt.links.new(t.outputs["Color"], g.inputs["Base Color"])
    return m

M = {
    "panel":   material("su57_cpt_panel",   (0.16, 0.18, 0.20)),
    "console": material("su57_cpt_console", (0.10, 0.11, 0.12)),
    "frame":   material("su57_cpt_frame",   (0.05, 0.05, 0.06)),
    "screen":  material("su57_cpt_screen",  (0.01, 0.03, 0.02)),
    "seat":    material("su57_cpt_seat",    (0.17, 0.16, 0.11)),
    "metal":   material("su57_cpt_metal",   (0.55, 0.56, 0.58)),
    "grip":    material("su57_cpt_grip",    (0.03, 0.03, 0.03)),
    "red":     material("su57_cpt_red",     (0.55, 0.06, 0.04)),
    "yellow":  material("su57_cpt_yellow",  (0.70, 0.55, 0.05)),
    "glass":   material("su57_cpt_glass", glass=True),
}

# ---------------------------------------------------------------- scene layers + helpers
EXPORT = bpy.data.collections.new("Export"); scene.collection.children.link(EXPORT)

def empty(name, parent=None, matrix=None, display="PLAIN_AXES", size=0.05):
    e = bpy.data.objects.new(name, None); e.empty_display_type = display; e.empty_display_size = size
    EXPORT.objects.link(e); e.parent = parent
    if matrix is not None: e.matrix_basis = matrix
    return e

def mesh(name, kind, size, loc=(0, 0, 0), mat="panel", parent=None, rot=None):
    """kind 'box' (size = x,y,z in the parent's Blender frame) or 'cyl' (size = radius, length along local Z)."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")                 # the exporter needs a UV map on every textured mesh
    if kind == "box":
        bmesh.ops.create_cube(bm, size=1.0, calc_uvs=True)
        bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    else:
        bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=size[0], radius2=size[0], depth=size[1], calc_uvs=True)
    bm.to_mesh(me); bm.free()
    me.materials.append(M[mat])
    ob = bpy.data.objects.new(name, me); EXPORT.objects.link(ob)
    ob.parent = parent; ob.location = loc
    if rot: ob.rotation_euler = rot
    return ob

def dbox(name, centre_dcs, size_dcs, mat="panel", parent=None):
    """World-aligned box given in the DCS frame (size = x, y, z extents)."""
    return mesh(name, "box", (size_dcs[0], size_dcs[2], size_dcs[1]), d2b(centre_dcs), mat, parent)

def frame_matrix(origin_dcs, fwd_dcs, normal_dcs):
    """Mount frame: local X = along the panel ('forward/up'), Y = left, Z = out of the panel (all Blender)."""
    x = d2b(fwd_dcs).normalized(); z = d2b(normal_dcs).normalized(); y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4(); m.translation = d2b(origin_dcs)
    return m

def key(ob, action_name, frames_values, prop):
    """Key `prop` ('rot' = (axis, angle) quaternion, 'loc' = Vector) on ob at the given frames."""
    ob.animation_data_create()
    ob.animation_data.action = bpy.data.actions.new(action_name)   # leading number = DCS argument
    if prop == "rot": ob.rotation_mode = "QUATERNION"
    for fr, val in frames_values:
        if prop == "rot":
            ob.rotation_quaternion = Quaternion(val[0], val[1]); ob.keyframe_insert("rotation_quaternion", frame=fr)
        else:
            ob.location = val; ob.keyframe_insert("location", frame=fr)
    # rest pose = value at frame 100 if keyed, else the first key
    rest = dict(frames_values).get(100, frames_values[0][1])
    if prop == "rot": ob.rotation_quaternion = Quaternion(rest[0], rest[1])
    else: ob.location = rest

def connector(name, matrix_world, half=0.015):
    c = empty(name, display="CUBE", size=1.0)
    loc, rot, _ = matrix_world.decompose()
    c.matrix_basis = Matrix.LocRotScale(loc, rot, Vector((half, half, half)))
    c.EDMProps.SPECIAL_TYPE = "CONNECTOR"
    return c

# ---------------------------------------------------------------- static structure (DCS frame)
FLOOR_Y, SILL_Y, CONSOLE_Y = -0.85, -0.30, -0.36
dbox("Floor",        (0.20, FLOOR_Y, 0.00), (1.70, 0.03, 1.06), "console")
dbox("Wall_L",       (0.15, -0.575, -0.545), (1.60, 0.55, 0.03), "panel")
dbox("Wall_R",       (0.15, -0.575,  0.545), (1.60, 0.55, 0.03), "panel")
dbox("Sill_L",       (0.15, SILL_Y, -0.545), (1.60, 0.04, 0.06), "frame")
dbox("Sill_R",       (0.15, SILL_Y,  0.545), (1.60, 0.04, 0.06), "frame")
dbox("Bulkhead_Aft", (-0.62, -0.30, 0.00), (0.03, 1.10, 1.06), "panel")
dbox("Console_L",    (0.05, (CONSOLE_Y + FLOOR_Y) / 2, -0.395), (0.80, CONSOLE_Y - FLOOR_Y, 0.25), "console")
dbox("Console_R",    (0.05, (CONSOLE_Y + FLOOR_Y) / 2,  0.395), (0.80, CONSOLE_Y - FLOOR_Y, 0.25), "console")
dbox("Footwell",     (0.95, -0.60, 0.00), (0.03, 0.50, 1.06), "console")
# seat
dbox("Seat_Pan",     (-0.05, -0.66, 0.00), (0.45, 0.10, 0.46), "seat")
dbox("Seat_Base",    (-0.10, -0.77, 0.00), (0.40, 0.14, 0.40), "frame")
back = mesh("Seat_Back", "box", (0.10, 0.48, 0.85), d2b((-0.36, -0.20, 0.0)), "seat")
back.rotation_euler = (0, math.radians(-12), 0)          # leans aft
dbox("Headrest",     (-0.43, 0.30, 0.00), (0.12, 0.20, 0.30), "seat")
dbox("Seat_Handle",  (0.17, -0.70, 0.00), (0.05, 0.04, 0.22), "yellow")
# rudder pedals (static)
for s in (-1, 1):
    dbox(f"Pedal_{'L' if s < 0 else 'R'}", (0.85, -0.74, 0.13 * s), (0.04, 0.18, 0.09), "frame")

# front panel, tilted 15 deg (top leaning forward so its face points at the eye)
T = math.radians(15.0)
P_C = Vector((0.75, -0.22, 0.0)); P_V = Vector((math.sin(T), math.cos(T), 0.0)); P_U = Vector((0, 0, 1.0))
P_N = Vector((-math.cos(T), math.sin(T), 0.0))
def ppos(u, v, off=0.0): return P_C + P_U * u + P_V * v + P_N * off
PANEL = empty("Panel_Frame", matrix=frame_matrix(P_C, P_V, P_N))
mesh("Front_Panel", "box", (0.40, 0.84, 0.03), (0, 0, -0.015), "panel", PANEL)
for side, u in (("L", -0.18), ("R", 0.18)):
    mesh(f"MFI_{side}_Bezel", "box", (0.25, 0.31, 0.02), (0.02, -u, 0.010), "frame", PANEL)
    mesh(f"MFI_{side}_Screen", "box", (0.20, 0.26, 0.004), (0.02, -u, 0.021), "screen", PANEL)
# glareshield
gs_y = P_C.y + 0.20 * math.cos(T) + 0.02
dbox("Glareshield", (0.72, gs_y, 0.00), (0.32, 0.03, 0.86), "frame")
dbox("Glareshield_Lip", (0.57, gs_y - 0.02, 0.00), (0.03, 0.05, 0.80), "frame")
# HUD: base on the glareshield, two posts and a combiner glass at eye height
dbox("HUD_Base", (0.68, gs_y + 0.05, 0.00), (0.18, 0.08, 0.16), "frame")
for s in (-1, 1):
    dbox(f"HUD_Post_{s}", (0.64, 0.07, 0.085 * s), (0.02, 0.18, 0.015), "frame")
dbox("HUD_Combiner", (0.64, 0.08, 0.00), (0.006, 0.15, 0.16), "glass")
# canopy arches (windscreen bow and aft bow), boxes along a half-ellipse from sill to sill
def arch(name, x, half_w, top_y, n=12):
    for i in range(n):
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        p0 = Vector((x, SILL_Y + (top_y - SILL_Y) * math.sin(a0), -half_w * math.cos(a0)))
        p1 = Vector((x, SILL_Y + (top_y - SILL_Y) * math.sin(a1), -half_w * math.cos(a1)))
        mid, d = (p0 + p1) / 2, (p1 - p0)
        ob = mesh(f"{name}_{i}", "box", (0.04, d.length + 0.01, 0.03), d2b(mid), "frame")
        ob.rotation_euler = (math.atan2(d2b(d).z, d2b(d).y), 0, 0)
arch("Canopy_Bow_Fwd", 0.55, 0.53, 0.40)
arch("Canopy_Bow_Aft", -0.70, 0.55, 0.42)

# ---------------------------------------------------------------- stick (231 pitch, 232 roll) and throttle (233)
STK = Vector((0.30, -0.72, 0.0))
pitch = empty("Stick_Pitch", matrix=Matrix.Translation(d2b(STK)))
roll = empty("Stick_Roll", parent=pitch)
mesh("Stick_Boot", "box", (0.08, 0.08, 0.04), (0, 0, 0.02), "grip", pitch)
mesh("Stick_Shaft", "cyl", (0.012, 0.34), (0, 0, 0.17), "metal", roll)
mesh("Stick_Grip", "box", (0.05, 0.045, 0.11), (0, 0, 0.39), "grip", roll)
mesh("Stick_Trigger", "box", (0.015, 0.015, 0.03), (0.03, 0, 0.36), "red", roll)
# +pitch = stick aft (top moves -x): rotation about DCS +z = Blender -y; +roll = stick right: about DCS +x
R = math.radians(14.0)
key(pitch, "231_Stick_Pitch", [(0, ((0, -1, 0), -R)), (100, ((0, -1, 0), 0.0)), (200, ((0, -1, 0), R))], "rot")
key(roll, "232_Stick_Roll", [(0, ((1, 0, 0), -R)), (100, ((1, 0, 0), 0.0)), (200, ((1, 0, 0), R))], "rot")

THR = Vector((-0.10, CONSOLE_Y, -0.31))
thr = empty("Throttle", matrix=Matrix.Translation(d2b(THR)))
mesh("Throttle_Lever", "box", (0.02, 0.04, 0.16), (0, 0, 0.08), "metal", thr)
mesh("Throttle_Grip", "box", (0.08, 0.07, 0.06), (0.01, 0, 0.18), "grip", thr)
dbox("Throttle_Quadrant", (0.0, CONSOLE_Y + 0.005, -0.31), (0.36, 0.01, 0.07), "frame")
# 0 = idle (lever aft), 1 = full AB (lever forward 40 deg): top moves +x = rotation about Blender +y
key(thr, "233_Throttle", [(100, ((0, 1, 0), math.radians(-20))), (200, ((0, 1, 0), math.radians(20)))], "rot")

# ---------------------------------------------------------------- switches (args = clickabledata.lua)
SW = {   # arg: kind  (sw2 toggle 0..1, sw3 toggle 0/0.5/1, btn push 0..1, knob 0..1)
    100: "sw2", 101: "sw2", 102: "sw2", 105: "sw2", 106: "btn", 107: "btn", 108: "sw2", 109: "sw2",
    110: "sw2", 111: "sw2", 115: "sw3", 116: "btn", 117: "sw2", 120: "sw2", 121: "sw2", 122: "sw2",
    123: "sw2", 125: "sw2", 126: "sw2", 127: "sw3", 128: "knob", 129: "knob", 135: "sw2", 136: "sw3",
    137: "btn", 138: "btn", 139: "sw3", 140: "btn", 145: "btn", 146: "btn", 147: "knob", 148: "btn",
    160: "btn", 161: "btn",
}
SPECIAL_MAT = {138: "red", 123: "red", 135: "red", 160: "yellow", 120: "yellow"}

def place():
    """Return {arg: 4x4 mount matrix} for every switch."""
    out = {}
    up = Vector((0, 1, 0)); fwd = Vector((1, 0, 0))
    left = [100, 101, 102, 105, 106, 107, 108, 109, 110, 111]
    for i, a in enumerate(left):                       # left console, 2 columns x 5 rows
        z = -0.47 if i % 2 == 0 else -0.41; x = 0.38 - 0.09 * (i // 2)
        out[a] = frame_matrix((x, CONSOLE_Y, z), fwd, up)
    right = [120, 121, 122, 123, 125, 126, 127, 128, 129]
    for i, a in enumerate(right):                      # right console
        z = 0.34 if i % 2 == 0 else 0.42; x = 0.38 - 0.09 * (i // 2)
        out[a] = frame_matrix((x, CONSOLE_Y, z), fwd, up)
    front = {147: (-0.05, 0.13), 148: (0.05, 0.13), 160: (-0.05, 0.075), 161: (0.05, 0.075),
             115: (0.0, 0.02), 116: (0.0, -0.03), 117: (0.0, -0.08),
             145: (-0.18, -0.13), 146: (0.18, -0.13)}
    for i, a in enumerate([135, 136, 137, 138, 139, 140]):
        front[a] = (-0.33 + 0.132 * i, -0.175)
    for a, (u, v) in front.items():
        out[a] = frame_matrix(ppos(u, v), P_V, P_N)
    return out

for arg, mtx in place().items():
    kind = SW[arg]; mat = SPECIAL_MAT.get(arg, "metal")
    mount = empty(f"SW_{arg}_Mount", matrix=mtx, size=0.02)
    mesh(f"SW_{arg}_Base", "box", (0.03, 0.03, 0.008), (0, 0, 0.004), "frame", mount)
    moving = empty(f"SW_{arg}_Anim", parent=mount, size=0.02)
    if kind in ("sw2", "sw3"):
        mesh(f"SW_{arg}_Bat", "cyl", (0.004, 0.025), (0, 0, 0.0125), mat, moving)
        A = math.radians(25.0)   # arg 0 -> lever aft/down, 1 -> forward/up (about local +Y)
        key(moving, f"{arg}_SW", [(100, ((0, 1, 0), -A)), (200, ((0, 1, 0), A))], "rot")
    elif kind == "btn":
        mesh(f"SW_{arg}_Cap", "box", (0.018, 0.018, 0.010), (0, 0, 0.013), mat if mat != "metal" else "grip", moving)
        key(moving, f"{arg}_BTN", [(100, Vector((0, 0, 0))), (200, Vector((0, 0, -0.004)))], "loc")
    else:   # knob
        mesh(f"SW_{arg}_Knob", "cyl", (0.012, 0.014), (0, 0, 0.015), "grip", moving)
        mesh(f"SW_{arg}_Mark", "box", (0.016, 0.003, 0.004), (0.006, 0, 0.023), "metal", moving)
        key(moving, f"{arg}_KNOB", [(100, ((0, 0, 1), math.radians(135))), (200, ((0, 0, 1), math.radians(-135)))], "rot")
    connector(f"PNT_{arg}", mtx @ Matrix.Translation((0, 0, 0.015)), half=0.018)

# ---------------------------------------------------------------- display connectors
def display(prefix, centre, down, right):
    for suffix, p in (("CENTER", centre), ("DOWN", down), ("RIGHT", right)):
        connector(f"{prefix}_{suffix}", Matrix.Translation(d2b(p)), half=0.01)
for side, u in (("L", -0.18), ("R", 0.18)):
    display(f"PNT_MFI_{side}", ppos(u, 0.02, 0.022), ppos(u, 0.02 - 0.10, 0.022), ppos(u + 0.10, 0.02, 0.022))
display("PNT_HUD", (0.64, 0.08, 0.0), (0.64, 0.005, 0.0), (0.64, 0.08, 0.075))

# ---------------------------------------------------------------- boxes + export
for nm, kind, half, c in (("Bounding_Box", "BOUNDING_BOX", (0.95, 0.60, 0.70), (0.15, 0, -0.20)),
                          ("User_Box", "USER_BOX", (0.90, 0.56, 0.65), (0.15, 0, -0.22))):
    bx = empty(nm, display="CUBE", size=1.0); bx.scale = half; bx.location = c
    bx.EDMProps.SPECIAL_TYPE = kind

blend = os.path.join(ROOT, "SU57", "Cockpit", "Shape", "Source", "cockpit_su57.blend")
os.makedirs(os.path.dirname(blend), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=blend)
print("=== cockpit scene saved:", blend)

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if argv:
    out = os.path.abspath(argv[0]); os.makedirs(os.path.dirname(out), exist_ok=True)
    scene.edm_export_path = out
    print("=== EDM export:", out, bpy.ops.edm.export(filepath=out))
