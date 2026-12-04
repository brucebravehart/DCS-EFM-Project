"""Build the Su-57 cockpit for DCS with ED's Blender EDM exporter.

    python tools/art/make_cockpit_textures.py                       (panel artwork, run first)
    blender --background --python tools/art/build_cockpit.py -- SU57/Cockpit/Shape/Cockpit_Su-57.edm

Coordinates are written in the DCS cockpit frame (x fwd, y up, z right, metres, origin = cockpit_local_point of
mainpanel_init.lua = COCKPIT_ORIGIN in geometry.py; the eye is at cockpit_layout.EYE) and converted to Blender
(x fwd, y left, z up). Layout (panels, switches, gauges, lamps) comes from cockpit_layout.py, shared with the
texture painter.

Contents (all driven by the existing Lua):
  * tub lofted up to the external canopy glass (sills follow geometry.canopy_sill / canopy_half_width)
  * glareshield hood, HUD with combiner, up-front control panel, canopy bows with three mirrors
  * front panel with two MFI displays and bezel keys, angled side wings: standby gauges (args 200 / 202 / 204 /
    212), annunciator panel (args 217-230, 234), gear lever (120); master caution / fire lamps on the hood
  * K-36 style seat with harness and ejection handles, centre stick (231 / 232), twin throttle (233)
  * switches on args 100..161 with connectors PNT_100..PNT_161 (clickabledata.lua)
  * display connectors PNT_HUD_* / PNT_MFI_L_* / PNT_MFI_R_* (device_init.lua indicators)
Key frames: 0 / 100 / 200 = arg -1 / 0 / +1 (linear).
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cockpit_layout as L
import geometry as G

ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
TEXDIR = os.path.join(ROOT, "SU57", "Cockpit", "Textures")
os.makedirs(TEXDIR, exist_ok=True)
OX, OY = G.COCKPIT_ORIGIN[0], G.COCKPIT_ORIGIN[1]

bpy.ops.wm.read_homefile(use_empty=True)
scene = bpy.context.scene
scene.frame_start, scene.frame_end = 0, 200
bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"

from materials.materials import build_material_descriptions   # io_scene_edm add-on module
DESCS = build_material_descriptions()

def d2b(v):                       # DCS (x fwd, y up, z right) -> Blender (x fwd, y left, z up)
    return Vector((v[0], -v[2], v[1]))
def V(*a): return Vector(a)

# ---------------------------------------------------------------- materials
def solid_texture(name, rgb):
    path = os.path.join(TEXDIR, name + ".png")
    img = bpy.data.images.new(name, 16, 16, alpha=False)
    img.pixels[:] = [*rgb, 1.0] * 256
    img.filepath_raw = path; img.file_format = "PNG"; img.save()
    return img

def material(name, rgb=None, image=None, glass=False):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL": nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    kind = "EDM_Glass_Material" if glass else "EDM_Default_Material"
    g = nt.nodes.new("EdmGlassShaderNodeType" if glass else "EdmDefaultShaderNodeType")
    g.post_init(DESCS[kind]); g.width = 400
    nt.links.new(g.outputs[0], out.inputs["Surface"])
    img = None
    if image:
        img = bpy.data.images.load(os.path.join(TEXDIR, image + ".png"))
    elif rgb:
        img = solid_texture("su57_cpt_col_" + name.replace("su57_cpt_", ""), rgb)
    if img:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = img
        nt.links.new(t.outputs["Color"], g.inputs["Base Color"])
    if glass:
        # Clear glass: near-white filter, and a dirt texture whose alpha (3%) sets transparency. The exporter
        # takes dirt transparency only from a linked texture's alpha; a plain dirt colour exports opaque.
        g.inputs["Glass Color (Color Filter)"].default_value = (0.95, 0.95, 0.92, 1.0)
        g.inputs["Opacity Value"].default_value = 1.0
        dn = name + "_dirt"
        dimg = bpy.data.images.new(dn, 16, 16, alpha=True); dimg.alpha_mode = "STRAIGHT"
        dimg.pixels[:] = [0.72, 0.70, 0.62, 0.03] * 256
        dimg.filepath_raw = os.path.join(TEXDIR, dn + ".png"); dimg.file_format = "PNG"; dimg.save()
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = dimg
        nt.links.new(t.outputs["Color"], g.inputs["Diffuse Color (Dirt)"])
        nt.links.new(t.outputs["Alpha"], g.inputs["Diffuse Alpha*"])
        for prop in g.bl_rna.properties:      # cockpit glass type, alpha blending, no shadows
            if prop.type == "ENUM":
                for want in ("GLASS_COCKPIT", "ALPHA_BLENDING", "SHADOW_CASTER_NO"):
                    if want in [i.identifier for i in prop.enum_items]: setattr(g, prop.identifier, want)
    return m

# Colours from the Su-57E cockpit photo (Dubai Airshow 2025): blue-turquoise panels, black display bezels,
# light grey-blue canopy frame, khaki seat cushions, red ejection handle.
M = {
    "console": material("su57_cpt_console", (0.22, 0.36, 0.39)),
    "frame":   material("su57_cpt_frame",   (0.46, 0.55, 0.58)),
    "bezel":   material("su57_cpt_bezel",   (0.03, 0.03, 0.035)),
    "screen":  material("su57_cpt_screen",  (0.01, 0.03, 0.02)),
    "seatfrm": material("su57_cpt_seatfrm", (0.20, 0.25, 0.27)),
    "metal":   material("su57_cpt_metal",   (0.55, 0.56, 0.58)),
    "white":   material("su57_cpt_white",   (0.92, 0.92, 0.90)),
    "grip":    material("su57_cpt_grip",    (0.03, 0.03, 0.03)),
    "red":     material("su57_cpt_red",     (0.65, 0.06, 0.04)),
    "hose":    material("su57_cpt_hose",    (0.18, 0.22, 0.16)),
    "mirror":  material("su57_cpt_mirror",  (0.70, 0.74, 0.78)),
    "wall":    material("su57_cpt_wall_m",  image="su57_cpt_wall"),
    "floor":   material("su57_cpt_floor_m", image="su57_cpt_floor"),
    "hood":    material("su57_cpt_hood_m",  image="su57_cpt_hood"),
    "seat":    material("su57_cpt_seat_m",  image="su57_cpt_seat"),
    "strap":   material("su57_cpt_strap_m", image="su57_cpt_strap"),
    "eject":   material("su57_cpt_eject_m", image="su57_cpt_eject"),
    "mfdbez":  material("su57_cpt_mfd_bezel_m", image="su57_cpt_mfd_bezel"),
    "lamp_off": material("su57_cpt_lamps_off_m", image="su57_cpt_lamps_off"),
    "lamp_on":  material("su57_cpt_lamps_on_m",  image="su57_cpt_lamps_on"),
    "glass":   material("su57_cpt_glass", glass=True),
}
for key_, S in L.SURFACES.items():
    M["surf_" + key_] = material(S["tex"] + "_m", image=S["tex"])
for g in L.GAUGES:
    M["dial_" + g[5]] = material(f"su57_cpt_gauge_{g[5]}_m", image=f"su57_cpt_gauge_{g[5]}")

# ---------------------------------------------------------------- scene helpers
EXPORT = bpy.data.collections.new("Export"); scene.collection.children.link(EXPORT)

def empty(name, parent=None, matrix=None, display="PLAIN_AXES", size=0.05):
    e = bpy.data.objects.new(name, None); e.empty_display_type = display; e.empty_display_size = size
    EXPORT.objects.link(e); e.parent = parent
    if matrix is not None: e.matrix_basis = matrix
    return e

def polymesh(name, verts, faces, uvs, mat, origin=None, parent=None, smooth=False, face_eye=False, flip=False):
    """Mesh from DCS-frame vertices. faces: index tuples; uvs: per face, a list of (u, v) per corner (or None).
    origin (DCS) becomes the object origin. face_eye: turn faces towards the pilot's eye. flip: reverse all."""
    o = Vector(origin) if origin is not None else Vector((0, 0, 0))
    eye = Vector(L.EYE); ff, fu = [], []
    for f, uv in zip(faces, uvs):
        rev = flip
        if face_eye:
            p = [Vector(verts[i]) for i in f]
            n = (p[1] - p[0]).cross(p[2] - p[0]) if len(p) == 3 else (p[2] - p[0]).cross(p[3] - p[1])
            c = sum(p, Vector()) / len(p)
            rev = n.length > 1e-12 and n.dot(eye - c) < 0
        if rev: f, uv = tuple(reversed(f)), (list(reversed(uv)) if uv else uv)
        ff.append(f); fu.append(uv)
    me = bpy.data.meshes.new(name)
    me.from_pydata([d2b(Vector(v) - o) for v in verts], [], [tuple(f) for f in ff])
    me.update()
    layer = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        uv = fu[poly.index]
        for k, li in enumerate(poly.loop_indices):
            layer.data[li].uv = uv[k] if uv else (0.004, 0.004)
    if smooth: me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(M[mat])
    ob = bpy.data.objects.new(name, me); EXPORT.objects.link(ob)
    ob.parent = parent
    if origin is not None and parent is None: ob.location = d2b(o)
    return ob

def loft(name, rows, mat, tile=None, closed=False, **kw):
    """Quad strips between consecutive rows (lists of DCS points, equal length). UVs (tile = metres per texture
    repeat): u from the distance travelled by each row's first point, v from arc length along the row."""
    nr, nc = len(rows), len(rows[0])
    verts = [p for r in rows for p in r]
    uv_rows = []; ua = 0.0
    for i, r in enumerate(rows):
        if i: ua += (Vector(rows[i][0]) - Vector(rows[i - 1][0])).length
        va = 0.0; row = []
        for j, p in enumerate(r):
            if j: va += (Vector(r[j]) - Vector(r[j - 1])).length
            row.append((ua / tile, va / tile) if tile else (0.5, 0.5))
        uv_rows.append(row)
    faces, uvs = [], []
    for i in range(nr - 1):
        for j in range(nc if closed else nc - 1):
            j1 = (j + 1) % nc
            faces.append((i * nc + j, (i + 1) * nc + j, (i + 1) * nc + j1, i * nc + j1))
            uvs.append([uv_rows[i][j], uv_rows[i + 1][j], uv_rows[i + 1][j1], uv_rows[i][j1]])
    return polymesh(name, verts, faces, uvs, mat, **kw)

def box(name, centre, axes, half, mat, front_uv=None, origin=None, parent=None):
    """Oriented box: axes = (R, U, N) unit DCS vectors, half = (hr, hu, hn). The +N face is the textured face
    (front_uv = (u0, v0, u1, v1) over R / U); the other faces sample one corner texel. Normals point outward."""
    c = Vector(centre); R, U, N = (Vector(a) for a in axes)
    P = lambda a, b, n: c + R * (a * half[0]) + U * (b * half[1]) + N * (n * half[2])
    verts = [P(a, b, n) for n in (-1, 1) for b in (-1, 1) for a in (-1, 1)]   # index = n*4 + b*2 + a
    faces = [(4, 5, 7, 6), (0, 2, 3, 1), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    u0, v0, u1, v1 = front_uv or (0.004, 0.004, 0.004, 0.004)
    uvs = [[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]] + [None] * 5
    return polymesh(name, verts, faces, uvs, mat, origin=origin, parent=parent, flip=R.cross(U).dot(N) < 0)

def dbox(name, centre, size, mat, **kw):
    """World-aligned box, size = DCS x, y, z extents; +y face is the textured one."""
    return box(name, centre, ((0, 0, 1), (1, 0, 0), (0, 1, 0)), (size[2] / 2, size[0] / 2, size[1] / 2), mat, **kw)

def cylinder(name, centre, axis, r, length, mat, seg=20, r2=None, cap_uv=False, up=(0, 1, 0), smooth=True):
    """Cylinder / cone along axis (DCS), centred. cap_uv: the +axis cap shows a disc of the image with image-up
    along `up` (dials)."""
    a = Vector(axis).normalized(); c = Vector(centre); upv = Vector(up)
    if abs(a.dot(upv.normalized())) > 0.95: upv = a.orthogonal()
    b = (upv - a * a.dot(upv)).normalized(); t = b.cross(a)            # t = image right, b = image up
    r2 = r if r2 is None else r2
    verts = []
    for k in range(seg):
        ang = 2 * math.pi * k / seg
        d = t * math.sin(ang) + b * math.cos(ang)
        verts += [c - a * (length / 2) + d * r, c + a * (length / 2) + d * r2]
    faces, uvs = [], []
    for k in range(seg):
        k1 = (k + 1) % seg
        faces.append((2 * k, 2 * k + 1, 2 * k1 + 1, 2 * k1)); uvs.append(None)
    order = list(reversed(range(seg)))
    faces += [tuple(2 * k + 1 for k in order), tuple(2 * k for k in range(seg))]
    uvs += [[(0.5 + 0.5 * math.sin(2 * math.pi * k / seg), 0.5 + 0.5 * math.cos(2 * math.pi * k / seg)) for k in order]
            if cap_uv else None, None]
    ob = polymesh(name, verts, faces, uvs, mat)
    if smooth:
        for p in ob.data.polygons: p.use_smooth = len(p.vertices) == 4
    return ob

def tube(name, path, r, mat, seg=10, **kw):
    """Round tube along a DCS polyline (parallel-transported frame), normals outward."""
    P = [Vector(p) for p in path]; rows = []; prev = None
    for i, p in enumerate(P):
        tng = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        n = (prev - tng * prev.dot(tng)).normalized() if prev is not None else tng.orthogonal().normalized()
        prev = n; bn = tng.cross(n)
        rows.append([tuple(p + (n * math.cos(2 * math.pi * k / seg) - bn * math.sin(2 * math.pi * k / seg)) * r)
                     for k in range(seg)])
    return loft(name, rows, mat, closed=True, smooth=True, **kw)

def frame_matrix(origin_dcs, fwd_dcs, normal_dcs):
    """Mount frame: local X = along the panel ('forward/up'), Y = left, Z = out of the panel (all Blender)."""
    x = d2b(fwd_dcs).normalized(); z = d2b(normal_dcs).normalized(); y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4(); m.translation = d2b(origin_dcs)
    return m

def mesh(name, kind, size, loc=(0, 0, 0), mat="metal", parent=None, rot=None):
    """Local-frame primitive for animated parts: 'box' (size = x, y, z in the parent's frame) or 'cyl'
    (size = radius, length along local Z)."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    if kind == "box":
        bmesh.ops.create_cube(bm, size=1.0, calc_uvs=True)
        bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    else:
        bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=size[0], radius2=size[0], depth=size[1], calc_uvs=True)
    bm.to_mesh(me); bm.free()
    me.materials.append(M[mat])
    ob = bpy.data.objects.new(name, me); EXPORT.objects.link(ob)
    ob.parent = parent; ob.location = loc
    if rot: ob.rotation_euler = rot
    return ob

def key(ob, action_name, frames_values, prop, max_step=math.radians(40)):
    """Key `prop` ('rot' = (axis, angle) or 'loc' = Vector) at the given frames. Rotation keys are subdivided
    so that no step exceeds max_step (quaternions interpolate along the short arc)."""
    ob.animation_data_create()
    ob.animation_data.action = bpy.data.actions.new(action_name)   # leading number = DCS argument
    if prop == "rot":
        ob.rotation_mode = "QUATERNION"
        fv = []
        for (f0, (ax, a0)), (f1, (_, a1)) in zip(frames_values, frames_values[1:]):
            n = max(1, math.ceil(abs(a1 - a0) / max_step))
            fv += [(f0 + (f1 - f0) * k / n, (ax, a0 + (a1 - a0) * k / n)) for k in range(n)]
        fv.append(frames_values[-1]); frames_values = fv
    for fr, val in frames_values:
        if prop == "rot":
            ob.rotation_quaternion = Quaternion(val[0], val[1]); ob.keyframe_insert("rotation_quaternion", frame=fr)
        else:
            ob.location = val; ob.keyframe_insert("location", frame=fr)
    rest = dict(frames_values).get(100, frames_values[0][1])
    if prop == "rot": ob.rotation_quaternion = Quaternion(rest[0], rest[1])
    else: ob.location = rest

def connector(name, matrix_world, half=0.015):
    c = empty(name, display="CUBE", size=1.0)
    loc, rot, _ = matrix_world.decompose()
    c.matrix_basis = Matrix.LocRotScale(loc, rot, Vector((half, half, half)))
    c.EDMProps.SPECIAL_TYPE = "CONNECTOR"
    return c

def smoothstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t
def facing_frame(p):
    """(R, U, N) at p with N towards the eye and U as close to world up as possible."""
    N = (Vector(L.EYE) - Vector(p)).normalized()
    U = (V(0, 1, 0) - N * N.dot(V(0, 1, 0))).normalized()
    return U.cross(N), U, N

# ---------------------------------------------------------------- external canopy (geometry.py), cockpit frame
def can_sill(x): return G.canopy_sill(x + OX) - OY - 0.033          # glass lower edge (canopy_rows: sill - 0.03)
def can_hw(x): return G.canopy_half_width(x + OX)
def can_top(x): return G.canopy_top(x + OX) - OY
def canopy_point(x, t, inset=0.0, e=2.4):
    """Point on the canopy section at x, angle t in [0, pi] (0 = right sill), moved `inset` towards the inside."""
    hw, top, yb = can_hw(x), can_top(x), can_sill(x)
    y = yb + (top - yb) * math.sin(t) ** (2 / e)
    z = hw * math.copysign(abs(math.cos(t)) ** (2 / e), math.cos(t))
    if inset:
        cy = yb + (top - yb) * 0.25
        d = Vector((0, cy - y, -z)); d.normalize()
        return (x, y + d.y * inset, z + d.z * inset)
    return (x, y, z)

# ---------------------------------------------------------------- tub
W, FY = L.WALL_Z, L.FLOOR_Y
def console_s(x):
    return smoothstep(L.CON_X[0] - 0.03, L.CON_X[0] + 0.01, x) * (1 - smoothstep(L.CON_X[1] - 0.01, L.CON_X[1] + 0.06, x))
def tub_profile(x):
    """Right half, from the floor edge up the console and wall to the glass edge: [(z, y), ...]."""
    s = console_s(x)
    ci, cy = lerp(W - 0.02, L.CON_IN, s), lerp(FY + 0.03, L.CONSOLE_Y, s)
    sill, hw = can_sill(x), can_hw(x) - 0.004
    return [(ci, FY), (ci, cy - 0.012), (ci + 0.012, cy), (W - 0.006, cy), (W, cy + 0.006), (W, sill - 0.035),
            (W + 0.006, sill - 0.012), (W + 0.025, sill), (hw - 0.008, sill), (hw, sill - 0.014)]
xs = [L.TUB_X[0] + (L.TUB_X[1] - L.TUB_X[0]) * k / 79 for k in range(80)]
for side, nm in ((1, "R"), (-1, "L")):
    loft(f"Tub_{nm}", [[(x, y, side * z) for z, y in tub_profile(x)] for x in xs], "wall", tile=0.5, face_eye=True)
loft("Floor", [[(x, FY, -tub_profile(x)[0][0]), (x, FY, tub_profile(x)[0][0])] for x in xs], "floor", tile=0.5,
     face_eye=True)
bx = L.TUB_X[0]      # aft bulkhead behind the seat
loft("Bulkhead_Aft", [[(bx, FY, -can_hw(bx)), (bx, FY, can_hw(bx))],
                      [(bx, can_sill(bx) + 0.02, -can_hw(bx)), (bx, can_sill(bx) + 0.02, can_hw(bx))]],
     "wall", tile=0.5, face_eye=True)
fx = L.TUB_X[1]      # footwell front
loft("Footwell_Front", [[(fx, FY, -W), (fx, FY, W)], [(fx, can_sill(fx), -W), (fx, can_sill(fx), W)]],
     "console", face_eye=True)
# cable looms along both walls, oxygen hose from the left console to the seat, canopy jettison handle
for side in (-1, 1):
    tube(f"Loom_{side}", [(x, can_sill(x) - 0.075, side * (W - 0.012)) for x in xs if -0.40 < x < 0.62], 0.009, "grip")
    tube(f"Loom2_{side}", [(x, can_sill(x) - 0.105, side * (W - 0.010)) for x in xs if -0.36 < x < 0.50], 0.006, "hose")
hose = [Vector((-0.30, L.CONSOLE_Y + 0.02, -0.30)), Vector((-0.22, L.CONSOLE_Y - 0.03, -0.26)),
        Vector((-0.12, -0.50, -0.20)), Vector((-0.02, -0.56, -0.16)), Vector((0.06, -0.60, -0.12))]
path = [tuple(hose[i].lerp(hose[i + 1], k / 8)) for i in range(len(hose) - 1) for k in range(8)] + [tuple(hose[-1])]
tube("Oxygen_Hose", path, 0.017, "hose", seg=12)
jy = lambda x: can_sill(x) - 0.05
tube("Canopy_Jett_Handle", [(0.05, jy(0.05), W - 0.002), (0.05, jy(0.05), W - 0.04), (0.13, jy(0.13), W - 0.04),
                            (0.13, jy(0.13), W - 0.002)], 0.007, "eject", tile=0.05)

# ---------------------------------------------------------------- textured plates on the layout surfaces
def surface_box(name, S, depth, mat):
    c = L.point(S, S["W"] / 2, S["H"] / 2, -depth / 2)
    return box(name, c, (S["R"], S["U"], S["N"]), (S["W"] / 2, S["H"] / 2, depth / 2), mat, front_uv=(0, 0, 1, 1))
surface_box("Console_L_Plate", L.SURFACES["lcon"], L.PLATE_T, "surf_lcon")
surface_box("Console_R_Plate", L.SURFACES["rcon"], L.PLATE_T, "surf_rcon")
surface_box("Front_Panel", L.SURFACES["panel"], 0.05, "surf_panel")
surface_box("Panel_Wing_L", L.SURFACES["lwing"], 0.04, "surf_lwing")
surface_box("Panel_Wing_R", L.SURFACES["rwing"], 0.04, "surf_rwing")
surface_box("UFCP_Face", L.SURFACES["ufcp"], 0.062, "surf_ufcp")
pb = L.ppos(0, L.PANEL_V[0])        # knee panel below the front panel, down to the footwell
kz = L.PANEL_HALF_U + 0.12
loft("Knee_Panel", [[(pb[0], pb[1], -kz), (pb[0], pb[1], kz)], [(pb[0] + 0.12, -0.66, -kz), (pb[0] + 0.12, -0.66, kz)]],
     "console", face_eye=True)
rd = L.RC_DISPLAY; S = L.SURFACES[rd["surface"]]       # right console display
box("RC_Display_Bezel", L.point(S, rd["s"], rd["t"], 0.006), (S["R"], S["U"], S["N"]),
    (rd["w"] / 2 + 0.008, rd["h"] / 2 + 0.008, 0.006), "bezel")
box("RC_Display_Screen", L.point(S, rd["s"], rd["t"], 0.0125), (S["R"], S["U"], S["N"]),
    (rd["w"] / 2, rd["h"] / 2, 0.0005), "screen")

# ---------------------------------------------------------------- glareshield hood, HUD
def hood_top_y(x): return lerp(L.HOOD_TOP, can_sill(1.16) + 0.04, smoothstep(0.95, 1.16, x))
HW_HOOD = 0.40
def hood_profile(x, lip=False):
    """Across the hood from the left sill to the right sill: crown (|z| < HW_HOOD) and cheeks down to the ledge."""
    top = hood_top_y(x)
    pts = [(HW_HOOD * 0.95 * k / 8, top - 0.012 * (0.95 * k / 8) ** 2 - (0.03 if lip else 0.0)) for k in range(-8, 9)]
    edge = [(HW_HOOD, top - 0.03), (W + 0.02, can_sill(x) + 0.002)]
    return [(-z, y) for z, y in reversed(edge)] + pts + edge
hx = [L.HOOD_X + (1.16 - L.HOOD_X) * k / 24 for k in range(25)]
loft("Hood", [[(x, y, z) for z, y in hood_profile(x)] for x in hx], "hood", tile=0.4, face_eye=True, smooth=True)
loft("Hood_Lip", [[(L.HOOD_X, y, z) for z, y in hood_profile(L.HOOD_X, lip=True)],
                  [(L.HOOD_X, y, z) for z, y in hood_profile(L.HOOD_X)]], "hood", tile=0.4, face_eye=True)
def panel_top_at(z):
    a = abs(z)
    if a <= L.PANEL_HALF_U: return L.ppos(z, L.PANEL_V[1])
    w = min((a - L.PANEL_HALF_U) / math.cos(L.WING_ANG), L.WING_W)
    d = L.add(L.mul(L.P_U, math.copysign(math.cos(L.WING_ANG), z)), L.mul(L.P_N, math.sin(L.WING_ANG)))
    return L.add(L.ppos(math.copysign(L.PANEL_HALF_U, z), L.PANEL_V[1]), L.mul(d, w))
zs = [HW_HOOD * k / 10 for k in range(-10, 11)]      # dark underside between the lip and the panel top
loft("Hood_Under", [[(L.HOOD_X, L.HOOD_TOP - 0.03, z) for z in zs], [panel_top_at(z) for z in zs]], "bezel",
     face_eye=True)
dbox("HUD_Housing", (0.73, (L.HOOD_TOP + 0.02) / 2, 0.0), (0.14, 0.02 - L.HOOD_TOP, 0.20), "bezel")
dbox("HUD_Ledge", (0.632, 0.016, 0.0), (0.056, 0.012, 0.21), "bezel")
for s in (-1, 1):
    dbox(f"HUD_Post_{s}", (L.HUD_X, 0.101, 0.09 * s), (0.014, 0.158, 0.010), "bezel")
dbox("HUD_Top_Bar", (L.HUD_X, 0.183, 0.0), (0.014, 0.008, 0.19), "bezel")
dbox("HUD_Combiner", (L.HUD_X, L.HUD_Y, 0.0), (0.004, 0.152, 0.17), "glass")
connector("PNT_HUD_CENTER", Matrix.Translation(d2b((L.HUD_X, L.HUD_Y, 0.0))), half=0.01)
connector("PNT_HUD_DOWN", Matrix.Translation(d2b((L.HUD_X, L.HUD_Y - L.HUD_HALF, 0.0))), half=0.01)
connector("PNT_HUD_RIGHT", Matrix.Translation(d2b((L.HUD_X, L.HUD_Y, L.HUD_HALF))), half=0.01)

# ---------------------------------------------------------------- annunciators
def lamp(arg, centre, axes, w, h, parent=None, origin=None):
    """Black housing, unlit legend face, and a lit face that slides out in front of it at arg = 1."""
    R, U, N = (Vector(a) for a in axes); c = Vector(centre)
    box(f"Lamp_{arg}_Housing", c - N * 0.006, (R, U, N), (w / 2 + 0.003, h / 2 + 0.003, 0.006), "bezel",
        parent=parent, origin=origin)
    uv = L.lamp_uv(arg)
    box(f"Lamp_{arg}_Off", c + N * 0.0005, (R, U, N), (w / 2, h / 2, 0.0005), "lamp_off", front_uv=uv,
        parent=parent, origin=origin)
    lit = empty(f"Lamp_{arg}_Anim", parent=parent, size=0.01)
    base = d2b(c - (Vector(origin) if origin is not None else Vector()))
    lit.location = base
    box(f"Lamp_{arg}_On", c - N * 0.002, (R, U, N), (w / 2, h / 2, 0.0005), "lamp_on", front_uv=uv,
        parent=lit, origin=tuple(c))
    key(lit, f"{arg}_LAMP", [(100, base.copy()), (200, base + d2b(N) * 0.0035)], "loc")

for arg, (z, w, h) in L.HOOD_LAMPS.items():         # master caution (= reset button 160) and fire lamps
    p = (L.HOOD_X + 0.05, L.HOOD_TOP - 0.012 * (z / HW_HOOD) ** 2 + h / 2 + 0.008, z)
    R, U, N = facing_frame(p)
    dbox(f"Lamp_{arg}_Base", (p[0] + 0.01, L.HOOD_TOP + 0.004, z), (0.05, 0.026, w + 0.012), "bezel")
    if arg == 224:
        btn_e = empty("MC_Btn_Mount", matrix=Matrix.Translation(d2b(p)), size=0.02)
        mv = empty("MC_Btn_Anim", parent=btn_e, size=0.02)
        key(mv, f"{L.MASTER_CAUTION_BTN}_BTN", [(100, Vector((0, 0, 0))), (200, -d2b(N) * 0.004)], "loc")
        lamp(arg, p, (R, U, N), w, h, parent=mv, origin=p)
        connector(f"PNT_{L.MASTER_CAUTION_BTN}", Matrix.Translation(d2b(Vector(p) + N * 0.01)), half=0.02)
    else:
        lamp(arg, p, (R, U, N), w, h)
lg = L.LAMP_GRID; S = L.SURFACES[lg["surface"]]
for i, arg in enumerate(a for a in L.LAMP_ORDER if a not in L.HOOD_LAMPS):
    s, t = lg["s0"] + lg["ds"] * (i % lg["cols"]), lg["t0"] + lg["dt"] * (i // lg["cols"])
    lamp(arg, L.point(S, s, t, 0.006), (S["R"], S["U"], S["N"]), lg["w"], lg["h"])

# ---------------------------------------------------------------- MFI displays with bezel keys
S = L.SURFACES["panel"]; axes = (S["R"], S["U"], S["N"])
for side, m in L.MFD.items():
    s0, t0 = m["u"] + L.PANEL_HALF_U, m["v"] - L.PANEL_V[0]
    hb, hs = L.MFD_BEZEL / 2, L.MFD_SCREEN / 2
    box(f"MFD_{side}_Bezel", L.point(S, s0, t0, 0.010), axes, (hb, hb, 0.010), "mfdbez", front_uv=(0, 0, 1, 1))
    box(f"MFD_{side}_Screen", L.point(S, s0, t0, 0.0205), axes, (hs, hs, 0.0005), "screen")
    for i in range(5):
        p = -hs + L.MFD_SCREEN * (i + 0.5) / 5
        for nm, (ds, dt) in (("T", (p, hs + 0.012)), ("B", (p, -hs - 0.012)), ("L", (-hs - 0.012, p)), ("R", (hs + 0.012, p))):
            if nm == "B" and i == 2: continue          # page key, animated below
            box(f"MFD_{side}_Key_{nm}{i}", L.point(S, s0 + ds, t0 + dt, 0.0225), axes, (0.0065, 0.0065, 0.0025), "grip")
    for suffix, (ds, dt) in (("CENTER", (0, 0)), ("DOWN", (0, -0.10)), ("RIGHT", (0.10, 0))):
        connector(f"PNT_MFI_{side}_{suffix}", Matrix.Translation(d2b(L.point(S, s0 + ds, t0 + dt, 0.0215))), half=0.01)
    arg = L.MFD_PAGE_BTN[side]
    mtx = frame_matrix(L.point(S, s0, t0 - hs - 0.012, 0.020), S["U"], S["N"])
    mount = empty(f"SW_{arg}_Mount", matrix=mtx, size=0.02)
    mv = empty(f"SW_{arg}_Anim", parent=mount, size=0.02)
    mesh(f"SW_{arg}_Cap", "box", (0.013, 0.013, 0.006), (0, 0, 0.003), "white", mv)
    key(mv, f"{arg}_BTN", [(100, Vector((0, 0, 0))), (200, Vector((0, 0, -0.003)))], "loc")
    connector(f"PNT_{arg}", mtx @ Matrix.Translation((0, 0, 0.006)), half=0.012)

# ---------------------------------------------------------------- standby gauges
for sk, s, t, r, arg, dial, _ in L.GAUGES:
    S = L.SURFACES[sk]; N = Vector(S["N"]); c = Vector(L.point(S, s, t))
    cylinder(f"Gauge_{arg}_Bezel", tuple(c + N * 0.007), tuple(N), r + 0.006, 0.014, "bezel", seg=28, up=S["U"])
    cylinder(f"Gauge_{arg}_Dial", tuple(c + N * 0.0142), tuple(N), r, 0.0004, "dial_" + dial, seg=28, cap_uv=True,
             up=S["U"], smooth=False)
    mount = empty(f"Gauge_{arg}_Mount", matrix=frame_matrix(tuple(c + N * 0.0155), S["U"], S["N"]), size=0.02)
    nd = empty(f"Gauge_{arg}_Needle", parent=mount, size=0.02)
    mesh(f"Gauge_{arg}_Needle_Bar", "box", (r * 0.85, 0.0035, 0.0012), (r * 0.40, 0, 0), "white", nd)
    mesh(f"Gauge_{arg}_Hub", "cyl", (0.004, 0.003), (0, 0, 0.002), "grip", mount)
    # clockwise (as the pilot sees it) from DIAL_ZERO; local +X = dial "up", +Z towards the pilot
    frames = [(f, ((0, 0, 1), -math.radians(L.DIAL_ZERO + (f - 100) / 100 * L.DIAL_SWEEP))) for f in range(0, 201, 10)]
    key(nd, f"{arg}_GAUGE", frames, "rot")

# ---------------------------------------------------------------- seat (K-36 style)
SX = -0.05
dbox("Seat_Base", (SX - 0.05, -0.78, 0.0), (0.46, 0.13, 0.46), "seatfrm")
dbox("Seat_Pan", (SX, -0.67, 0.0), (0.44, 0.09, 0.40), "seat", front_uv=(0, 0, 1, 1))
for s in (-1, 1):
    box(f"Seat_Side_{s}", (SX - 0.14, -0.50, s * 0.235), ((1, 0, 0), (0, 1, 0), (0, 0, s)), (0.26, 0.30, 0.02), "seatfrm")
    tube(f"Seat_Rail_{s}", [(-0.40, FY + 0.05, s * 0.17), (-0.40, 0.22, s * 0.17)], 0.018, "metal")
    hx0, hy0, hz0 = SX + 0.20, -0.66, s * 0.17       # ejection handles, front corners of the seat pan
    tube(f"Eject_Handle_{s}", [(hx0 - 0.03, hy0, hz0), (hx0 + 0.01, hy0 + 0.02, hz0), (hx0 + 0.03, hy0 + 0.07, hz0),
                               (hx0 + 0.02, hy0 + 0.11, hz0 - s * 0.01), (hx0 - 0.01, hy0 + 0.12, hz0 - s * 0.02)],
         0.011, "eject", tile=0.05)
back_c = Vector((-0.33, -0.27, 0.0)); lean = math.radians(14)
bu = Vector((-math.sin(lean), math.cos(lean), 0)); bn = Vector((math.cos(lean), math.sin(lean), 0))
box("Seat_Back", tuple(back_c), ((0, 0, 1), tuple(bu), tuple(bn)), (0.20, 0.42, 0.05), "seat", front_uv=(0, 0, 1, 1.6))
box("Seat_Back_Frame", tuple(back_c - bn * 0.07), ((0, 0, 1), tuple(bu), tuple(bn)), (0.23, 0.45, 0.03), "seatfrm")
dbox("Headbox", (-0.45, 0.21, 0.0), (0.17, 0.26, 0.36), "seatfrm")
dbox("Headbox_Top", (-0.43, 0.355, 0.0), (0.13, 0.03, 0.30), "seatfrm")
box("Headrest", (-0.355, 0.19, 0.0), ((0, 0, 1), (0, 1, 0), (1, 0, 0)), (0.12, 0.09, 0.025), "seat", front_uv=(0, 0, 1, 0.8))
for s in (-1, 1):   # harness: shoulder straps over the back cushion, lap belt
    top = back_c + bu * 0.38 + bn * 0.06 + Vector((0, 0, s * 0.07))
    bot = Vector((SX + 0.12, -0.58, s * 0.05))
    mid = top.lerp(bot, 0.5) + bn * 0.03
    for nm, a, b in (("Up", top, mid), ("Lo", mid, bot)):
        d = (b - a).normalized(); n = d.cross(Vector((0, 0, 1))).normalized()
        if n.dot(Vector(L.EYE) - a) < 0: n = -n
        box(f"Strap_{s}_{nm}", tuple((a + b) / 2), ((0, 0, 1), tuple(d), tuple(n)), (0.022, (b - a).length / 2, 0.003),
            "strap", front_uv=(0, 0, 1, 2))
    box(f"Lap_Belt_{s}", (SX + 0.10, -0.60, s * 0.13), ((0, 0, 1), (1, 0, 0), (0, 1, 0)), (0.09, 0.022, 0.004), "strap",
        front_uv=(0, 0, 1, 1))
dbox("Harness_Buckle", (SX + 0.12, -0.585, 0.0), (0.05, 0.012, 0.07), "metal")
for s in (-1, 1):   # rudder pedals
    nm = "L" if s < 0 else "R"
    tube(f"Pedal_{nm}_Arm", [(1.00, -0.60, 0.13 * s), (0.93, -0.70, 0.13 * s)], 0.012, "metal")
    box(f"Pedal_{nm}", (0.92, -0.75, 0.13 * s), ((0, 0, 1), (math.sin(0.35), math.cos(0.35), 0), (-math.cos(0.35), math.sin(0.35), 0)),
        (0.045, 0.075, 0.008), "metal")

# ---------------------------------------------------------------- canopy bows and mirrors (follow the glass)
def bow(name, x0, x1, depth=0.038, n=33):
    ts = [math.pi * k / (n - 1) for k in range(n)]
    o0 = [canopy_point(x0, t, 0.004) for t in ts]; o1 = [canopy_point(x1, t, 0.004) for t in ts]
    i0 = [canopy_point(x0, t, depth) for t in ts]; i1 = [canopy_point(x1, t, depth) for t in ts]
    loft(name + "_In", [i0, i1], "frame", tile=0.3, face_eye=True, smooth=True)
    loft(name + "_Aft", [o0, i0], "frame", tile=0.3, face_eye=True)
    loft(name + "_Fwd", [i1, o1], "frame", tile=0.3, face_eye=True)
wx0, wx1 = (x - OX for x in G.FRAME_X["windscreen"])
ax0, ax1 = (x - OX for x in G.FRAME_X["canopy_aft"])
bow("Windscreen_Bow", wx0, wx1)
bow("Canopy_Bow_Aft", ax0, ax1)
for k, t in enumerate((math.pi * 0.5, math.pi * 0.27, math.pi * 0.73)):
    p = Vector(canopy_point(wx0, t, 0.065)); R, U, N = facing_frame(tuple(p))
    w = 0.12 if k == 0 else 0.08
    box(f"Mirror_{k}_Frame", tuple(p), (R, U, N), (w / 2 + 0.006, 0.026, 0.008), "bezel")
    box(f"Mirror_{k}", tuple(p + N * 0.0085), (R, U, N), (w / 2, 0.020, 0.0005), "mirror")
    tube(f"Mirror_{k}_Stem", [tuple(p + U * 0.02), canopy_point(wx0 + 0.02, t, 0.03)], 0.005, "bezel")

# ---------------------------------------------------------------- stick (231 pitch, 232 roll) and throttle (233)
STK = Vector((0.30, -0.72, 0.0))
pitch = empty("Stick_Pitch", matrix=Matrix.Translation(d2b(STK)))
roll = empty("Stick_Roll", parent=pitch)
cylinder("Stick_Boot", tuple(STK + V(0, 0.03, 0)), (0, 1, 0), 0.06, 0.06, "grip", r2=0.02, seg=16)
mesh("Stick_Shaft", "cyl", (0.012, 0.30), (0, 0, 0.15), "metal", roll)
mesh("Stick_Grip_Lo", "cyl", (0.019, 0.10), (0.004, 0, 0.35), "grip", roll, rot=(0, math.radians(-8), 0))
mesh("Stick_Grip_Head", "box", (0.05, 0.042, 0.05), (0.012, 0, 0.415), "grip", roll)
mesh("Stick_Hat", "cyl", (0.006, 0.012), (0.012, 0, 0.445), "metal", roll)
mesh("Stick_Trigger", "box", (0.012, 0.016, 0.03), (0.035, 0, 0.375), "red", roll)
mesh("Stick_Pinky", "box", (0.03, 0.02, 0.006), (-0.02, 0, 0.32), "metal", roll)
R14 = math.radians(14.0)
# +pitch = stick aft (top moves -x): rotation about DCS +z = Blender -y; +roll = stick right: about DCS +x
key(pitch, "231_Stick_Pitch", [(0, ((0, -1, 0), -R14)), (100, ((0, -1, 0), 0.0)), (200, ((0, -1, 0), R14))], "rot")
key(roll, "232_Stick_Roll", [(0, ((1, 0, 0), -R14)), (100, ((1, 0, 0), 0.0)), (200, ((1, 0, 0), R14))], "rot")

S = L.SURFACES[L.THROTTLE["surface"]]
THR = Vector(L.point(S, *L.THROTTLE["pivot_st"], -0.02))
thr = empty("Throttle", matrix=Matrix.Translation(d2b(THR)))
for k, dz in enumerate((-0.012, 0.012)):
    mesh(f"Throttle_Lever_{k}", "box", (0.018, 0.010, 0.17), (0, -dz, 0.085), "metal", thr)
mesh("Throttle_Grip", "box", (0.075, 0.055, 0.07), (0.012, 0, 0.19), "grip", thr)
mesh("Throttle_Grip_Top", "box", (0.06, 0.05, 0.015), (0.008, 0, 0.231), "grip", thr)
mesh("Throttle_Btn_A", "cyl", (0.006, 0.01), (0.03, -0.02, 0.236), "red", thr)
mesh("Throttle_Btn_B", "cyl", (0.005, 0.01), (0.0, -0.02, 0.236), "metal", thr)
# 0 = idle (lever aft), 1 = full AB (lever forward 40 deg): top moves +x = rotation about Blender +y
key(thr, "233_Throttle", [(100, ((0, 1, 0), math.radians(-20))), (200, ((0, 1, 0), math.radians(20)))], "rot")

# ---------------------------------------------------------------- switches (args = clickabledata.lua)
for arg, (kind, sk, s, t, _) in L.SWITCHES.items():
    S = L.SURFACES[sk]
    mtx = frame_matrix(L.point(S, s, t), S["U"], S["N"])
    mount = empty(f"SW_{arg}_Mount", matrix=mtx, size=0.02)
    moving = empty(f"SW_{arg}_Anim", parent=mount, size=0.02)
    red = arg in L.GUARDED
    if kind in ("sw2", "sw3"):
        mesh(f"SW_{arg}_Base", "cyl", (0.009, 0.006), (0, 0, 0.003), "metal", mount)
        mesh(f"SW_{arg}_Nut", "cyl", (0.006, 0.004), (0, 0, 0.008), "frame", mount)
        mesh(f"SW_{arg}_Bat", "cyl", (0.0032, 0.022), (0, 0, 0.011), "white", moving)
        mesh(f"SW_{arg}_Tip", "cyl", (0.0045, 0.006), (0, 0, 0.022), "red" if red else "white", moving)
        A = math.radians(25.0)   # arg 0 -> lever aft/down, 1 -> forward/up (about local +Y)
        key(moving, f"{arg}_SW", [(100, ((0, 1, 0), -A)), (200, ((0, 1, 0), A))], "rot")
        if red:   # guard: two red cheeks either side of the bat
            for gy in (-1, 1):
                mesh(f"SW_{arg}_Guard_{gy}", "box", (0.03, 0.003, 0.022), (0, gy * 0.011, 0.011), "red", mount)
    elif kind == "btn":
        mesh(f"SW_{arg}_Ring", "cyl", (0.011, 0.005), (0, 0, 0.0025), "bezel", mount)
        mesh(f"SW_{arg}_Cap", "cyl", (0.0085, 0.008), (0, 0, 0.007), "red" if red else "grip", moving)
        key(moving, f"{arg}_BTN", [(100, Vector((0, 0, 0))), (200, Vector((0, 0, -0.004)))], "loc")
    elif kind == "knob":
        mesh(f"SW_{arg}_Skirt", "cyl", (0.013, 0.004), (0, 0, 0.002), "frame", moving)
        mesh(f"SW_{arg}_Knob", "cyl", (0.010, 0.014), (0, 0, 0.011), "grip", moving)
        mesh(f"SW_{arg}_Mark", "box", (0.012, 0.0025, 0.003), (0.005, 0, 0.0185), "white", moving)
        key(moving, f"{arg}_KNOB", [(100, ((0, 0, 1), math.radians(135))), (200, ((0, 0, 1), math.radians(-135)))], "rot")
    else:   # gear lever: arm out of the wing, white wheel knob; 0 = up (gear retracted), 1 = down
        mesh(f"SW_{arg}_Arm", "cyl", (0.0055, 0.07), (0, 0, 0.035), "metal", moving)
        mesh(f"SW_{arg}_Knob", "cyl", (0.02, 0.014), (0, 0, 0.072), "white", moving, rot=(math.pi / 2, 0, 0))
        A = math.radians(28.0)
        key(moving, f"{arg}_GEAR", [(100, ((0, 1, 0), A)), (200, ((0, 1, 0), -A))], "rot")
    reach = 0.07 if kind == "gear" else 0.015
    connector(f"PNT_{arg}", mtx @ Matrix.Translation((0, 0, reach)), half=0.025 if kind == "gear" else 0.018)

for sk, s, t, r in (("rcon", 0.05, 0.04, 0.012), ("rcon", 0.14, 0.04, 0.012), ("lcon", 0.06, 0.045, 0.016)):
    S = L.SURFACES[sk]; N = Vector(S["N"])       # decorative knobs (radio, oxygen) without arguments
    cylinder(f"Deco_Knob_{sk}_{s}", tuple(Vector(L.point(S, s, t)) + N * 0.008), tuple(N), r, 0.016, "grip", seg=16)

# ---------------------------------------------------------------- boxes + export
for nm, kind, half, c in (("Bounding_Box", "BOUNDING_BOX", (1.00, 0.65, 0.75), (0.18, 0, -0.20)),
                          ("User_Box", "USER_BOX", (0.95, 0.60, 0.70), (0.18, 0, -0.22))):
    bx_ = empty(nm, display="CUBE", size=1.0); bx_.scale = half; bx_.location = c
    bx_.EDMProps.SPECIAL_TYPE = kind

blend = os.path.join(ROOT, "SU57", "Cockpit", "Shape", "Source", "cockpit_su57.blend")
os.makedirs(os.path.dirname(blend), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=blend)
meshes = [o for o in EXPORT.objects if o.type == "MESH"]
print(f"=== cockpit scene saved: {blend}  meshes {len(meshes)}  "
      f"triangles {sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)}")

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if argv:
    out = os.path.abspath(argv[0]); os.makedirs(os.path.dirname(out), exist_ok=True)
    scene.edm_export_path = out
    print("=== EDM export:", out, bpy.ops.edm.export(filepath=out))
