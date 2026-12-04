"""Mesh and animation primitives for build_cockpit.py (Blender only).

All positions and directions are in the DCS cockpit frame (x fwd, y up, z right, metres, origin =
layout.py's cockpit origin) unless a docstring says 'local' or 'Blender'. Faces are oriented so DCS (which
culls back faces) shows them from where the pilot looks.

Call init(collection, materials) once before using the builders.
"""
import math

import bmesh
import bpy
from mathutils import Vector, Matrix, Quaternion

from common.blender_edm import d2b
from cockpit import layout as L

EXPORT = None     # bpy collection every object is linked to
M = {}            # material key -> bpy material


def init(collection, materials):
    global EXPORT, M
    EXPORT, M = collection, materials


def V(*a):
    return Vector(a)


def smoothstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


# ---------------------------------------------------------------- objects
def empty(name, parent=None, matrix=None, display="PLAIN_AXES", size=0.05):
    e = bpy.data.objects.new(name, None); e.empty_display_type = display; e.empty_display_size = size
    EXPORT.objects.link(e); e.parent = parent
    if matrix is not None: e.matrix_basis = matrix
    return e


def connector(name, matrix_world, half=0.015):
    """EDM connector (clickable point / display anchor) as a small cube empty."""
    c = empty(name, display="CUBE", size=1.0)
    loc, rot, _ = matrix_world.decompose()
    c.matrix_basis = Matrix.LocRotScale(loc, rot, Vector((half, half, half)))
    c.EDMProps.SPECIAL_TYPE = "CONNECTOR"
    return c


def frame_matrix(origin_dcs, fwd_dcs, normal_dcs):
    """Mount frame for parts on a panel: local X = along the panel ('forward/up'), Y = left,
    Z = out of the panel (all Blender)."""
    x = d2b(fwd_dcs).normalized(); z = d2b(normal_dcs).normalized(); y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4(); m.translation = d2b(origin_dcs)
    return m


def facing_frame(p):
    """(R, U, N) at p with N towards the pilot's eye and U as close to world up as possible."""
    N = (Vector(L.EYE) - Vector(p)).normalized()
    U = (V(0, 1, 0) - N * N.dot(V(0, 1, 0))).normalized()
    return U.cross(N), U, N


# ---------------------------------------------------------------- static meshes (DCS frame)
def polymesh(name, verts, faces, uvs, mat, origin=None, parent=None, smooth=False, face_eye=False, flip=False):
    """Mesh from DCS-frame vertices. faces: index tuples; uvs: per face, a list of (u, v) per corner (or None
    = one corner texel). origin (DCS) becomes the object origin. face_eye: turn each face towards the pilot's
    eye. flip: reverse all faces."""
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
    """World-aligned box, size = DCS x, y, z extents; the +y face is the textured one."""
    return box(name, centre, ((0, 0, 1), (1, 0, 0), (0, 1, 0)), (size[2] / 2, size[0] / 2, size[1] / 2), mat, **kw)


def surface_box(name, S, depth, mat):
    """Plate on a layout surface S, textured with the whole image on its front."""
    c = L.point(S, S["W"] / 2, S["H"] / 2, -depth / 2)
    return box(name, c, (S["R"], S["U"], S["N"]), (S["W"] / 2, S["H"] / 2, depth / 2), mat, front_uv=(0, 0, 1, 1))


def cylinder(name, centre, axis, r, length, mat, seg=20, r2=None, cap_uv=False, up=(0, 1, 0), smooth=True):
    """Cylinder / cone along axis, centred. cap_uv: the +axis cap shows a disc of the image with image-up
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
    """Round tube along a polyline (parallel-transported frame), normals outward."""
    P = [Vector(p) for p in path]; rows = []; prev = None
    for i, p in enumerate(P):
        tng = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        n = (prev - tng * prev.dot(tng)).normalized() if prev is not None else tng.orthogonal().normalized()
        prev = n; bn = tng.cross(n)
        rows.append([tuple(p + (n * math.cos(2 * math.pi * k / seg) - bn * math.sin(2 * math.pi * k / seg)) * r)
                     for k in range(seg)])
    return loft(name, rows, mat, closed=True, smooth=True, **kw)


# ---------------------------------------------------------------- animated parts (local frame)
def mesh(name, kind, size, loc=(0, 0, 0), mat="metal", parent=None, rot=None):
    """Primitive in the parent's local (Blender) frame: 'box' (size = x, y, z) or 'cyl' (size = radius,
    length along local Z)."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    if kind == "box":
        bmesh.ops.create_cube(bm, size=1.0, calc_uvs=True)
        bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    else:
        bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=size[0], radius2=size[0], depth=size[1],
                              calc_uvs=True)
    bm.to_mesh(me); bm.free()
    me.materials.append(M[mat])
    ob = bpy.data.objects.new(name, me); EXPORT.objects.link(ob)
    ob.parent = parent; ob.location = loc
    if rot: ob.rotation_euler = rot
    return ob


def key(ob, action_name, frames_values, prop, max_step=math.radians(40)):
    """Animate ob on a DCS argument. action_name must start with the argument number ('231_Stick_Pitch').
    frames_values: [(frame, value)], frame 0 / 100 / 200 = arg -1 / 0 / +1; prop 'rot' (value = (axis, angle),
    Blender local) or 'loc' (value = Vector). Rotation keys are subdivided so no step exceeds max_step, because
    quaternions interpolate along the short arc (a 270 deg knob would otherwise turn the wrong way)."""
    ob.animation_data_create()
    ob.animation_data.action = bpy.data.actions.new(action_name)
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
    rest = dict(frames_values).get(100, frames_values[0][1])     # leave the object at arg 0
    if prop == "rot": ob.rotation_quaternion = Quaternion(rest[0], rest[1])
    else: ob.location = rest
