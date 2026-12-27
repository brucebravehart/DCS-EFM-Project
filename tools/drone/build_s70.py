"""Builds the S-70 wingman's 3D model (inside Blender, after make_s70_textures.py):

    blender --background --python tools/drone/build_s70.py [-- --render <folder>]

Writes SU57/Shapes/su57_s70.edm, two lighter copies, the collision model and su57_s70.lods. --render draws previews instead.
Arguments: 0 / 3 / 5 gear, 11 / 12 elevons, 76-78 wheels, 190-192 position lights, 193 beacon.
"""
import math, os, sys

import bmesh
import bpy
import numpy as np
from mathutils import Quaternion, Vector
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import paths
from common.blender_edm import d2b, edm_type, link_image, new_material, prepare_scene
from drone import s70_shape as S

OUT = os.path.join(paths.MOD, "Shapes"); N = "su57_s70"
SMALL = {"strut": (.17, .18, .18, .5, .3), "tire": (.055, .055, .058, .85, 0), "hub": (.7, .7, .68, .38, .35), "steel": (.74, .75, .76, .3, 1), "turbine": (.36, .29, .23, .5, .6), "dark": (.05, .05, .055, .8, 0), "well": (.52, .55, .53, .6, 0), "sensor": (.62, .64, .64, .12, .8)}
SHELLS = {"NOSE_CENTER": ((4.6, 0, 0), (4.0, .9, 2.6)), "FUSELAGE_BOTTOM": ((.4, 0, 0), (4.4, 1.2, 4.0)), "TAIL": ((-4.2, .1, 0), (4.8, 1.3, 2.4)),
          "WING_L_IN": ((-1.2, 0, -3.6), (4.6, .5, 3.2)), "WING_R_IN": ((-1.2, 0, 3.6), (4.6, .5, 3.2)), "WING_L_OUT": ((-3.7, -.05, -7.3), (3.4, .25, 4.2)), "WING_R_OUT": ((-3.7, -.05, 7.3), (3.4, .25, 4.2)),
          "WHEEL_F": ((3.35, S.GROUND + .31, 0), (.62, .62, .5)), "WHEEL_L": ((-1.95, S.GROUND + .47, -2.05), (.9, .9, .3)), "WHEEL_R": ((-1.95, S.GROUND + .47, 2.05), (.9, .9, .3))}
PREVIEW = "--render" in sys.argv; MAT = {}; EXPORT = COLL = None


# ---------------------------------------------------------------- materials
def image(name, data):
    p = next(p for p in (os.path.join(paths.MOD_TEXTURES, name + e) for e in (".dds", ".png")) if os.path.exists(p)); i = bpy.data.images.load(p, check_existing=True)
    if data: i.colorspace_settings.name = "Non-Color"
    return i


def material(name, nrm=True):
    base = name if name != N else N + "_diff"; rm = name + "_RoughMet"; nm = name + "_nrm"
    nrm = nrm and any(os.path.exists(os.path.join(paths.MOD_TEXTURES, nm + e)) for e in (".dds", ".png"))
    if PREVIEW:
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; K = nt.links.new
        def tex(n, d): t = nt.nodes.new("ShaderNodeTexImage"); t.image = image(n, d); return t.outputs[0]
        s = nt.nodes.new("ShaderNodeSeparateColor"); K(tex(rm, True), s.inputs[0]); x = nt.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = "MULTIPLY"; x.inputs[0].default_value = .8
        K(tex(base, False), x.inputs[6]); K(s.outputs[0], x.inputs[7]); K(x.outputs[2], b.inputs["Base Color"]); K(s.outputs[1], b.inputs["Roughness"]); K(s.outputs[2], b.inputs["Metallic"])
        if nrm: q = nt.nodes.new("ShaderNodeNormalMap"); K(tex(nm, True), q.inputs[1]); K(q.outputs[0], b.inputs["Normal"])
        return m
    m, g = new_material(name); link_image(m, g, image(base, False), "Base Color"); link_image(m, g, image(rm, True), "RoughMet (Non-Color)")
    if nrm: link_image(m, g, image(nm, True), "Normal (Non-Color)")
    return m


# ---------------------------------------------------------------- mesh helpers
def obj(name, pts, faces, uvs, mat, origin=(0, 0, 0), parent=None, sharp=35, recalc=True):
    """Object from DCS points; uvs: one per point. origin = its hinge."""
    me = bpy.data.meshes.new(name); o = Vector(origin); me.from_pydata([d2b(Vector(p) - o) for p in pts], [], faces)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", [c for f in faces for i in f for c in uvs[i]])
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
    if recalc: bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.split_edges(bm, edges=[e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(sharp)])
    for f in bm.faces: f.smooth = True
    bm.to_mesh(me); bm.free(); me.materials.append(MAT[mat]); ob = bpy.data.objects.new(name, me); EXPORT.objects.link(ob); ob.parent = parent; ob.location = d2b(o) if parent is None else (0, 0, 0)
    return ob


def tube(name, rings, mat, seg=32, origin=(0, 0, 0), parent=None, uvf=None, caps=False, inward=False, sharp=35):
    """Skin through rings (centre, half axis a, half axis b), each axis a vector."""
    pts, uvs, faces = [], [], []
    for i, (c, a, b) in enumerate(rings):
        for k in range(seg):
            t = 2 * math.pi * k / seg; p = [c[j] + a[j] * math.cos(t) + b[j] * math.sin(t) for j in range(3)]; pts.append(p); uvs.append(uvf(p, t) if uvf else (k / seg * 2, i * .5))
    for i in range(len(rings) - 1):
        for k in range(seg): f = [i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k]; faces.append(f)
    if caps: faces += [list(range(seg))[::-1], [(len(rings) - 1) * seg + k for k in range(seg)]]
    ob = obj(name, pts, faces, uvs, mat, origin, parent, sharp, recalc=False)
    # outward test on one side face: flip when the winding came out the other way
    bm = bmesh.new(); bm.from_mesh(ob.data)
    ax = [d2b(Vector(c) - Vector(origin)) for c, _, _ in rings]; s = sum((f.calc_center_median() - min(ax, key=lambda q: (q - f.calc_center_median()).length)).dot(f.normal) * f.calc_area() for f in bm.faces)
    if (s < 0) != inward: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free(); return ob


def rod(name, a, b, r0, r1, mat, seg=14, **k):
    d = (Vector(b) - Vector(a)).normalized(); u = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((0, 1, 0))).normalized(); v = d.cross(u)
    return tube(name, [(a, u * r0, v * r0), (b, u * r1, v * r1)], mat, seg, caps=True, **k)


def key(ob, arg, frames, fn):
    """Animate on a DCS argument (frames 0 / 100 / 200 = -1 / 0 / +1). fn(arg) returns {property: value}."""
    ob.rotation_mode = "QUATERNION"; ob.animation_data_create(); ob.animation_data.action = bpy.data.actions.new(f"{arg}_{ob.name}")
    for fr in [*frames, 100]:
        for p, v in fn((fr - 100) / 100).items():
            setattr(ob, p, v)
            if fr in frames: ob.keyframe_insert(p, frame=fr)


def empty(name, loc, parent=None):
    e = bpy.data.objects.new(name, None); e.location = d2b(loc); e.parent = parent; EXPORT.objects.link(e); return e


# ---------------------------------------------------------------- parts
def wing_patch(name, zs, ss, hinge=None):
    """Upper and lower skin between the span stations zs and chord parts ss, closed at its open edges."""
    pts, uvs, faces = [], [], []; nz, ns = len(zs), len(ss)
    for up in (True, False):
        for z in zs:
            for s in ss: x, y = S.skin(s, z, up); p = (float(x), float(y), float(z)); pts.append(p); uvs.append(S.uv(p, up))
    for q in (0, nz * ns):
        for i in range(nz - 1):
            for j in range(ns - 1): faces.append([q + i * ns + j, q + (i + 1) * ns + j, q + (i + 1) * ns + j + 1, q + i * ns + j + 1])
    L = nz * ns; edge = lambda a: faces.extend([a[k], a[k + 1], L + a[k + 1], L + a[k]] for k in range(len(a) - 1))
    edge([i * ns for i in range(nz)]) if ss[0] > 0 else None; edge([i * ns + ns - 1 for i in range(nz)]) if ss[-1] < 1 else None
    edge(list(range(ns))); edge([(nz - 1) * ns + j for j in range(ns)])
    return obj(name, pts, faces, uvs, N, origin=hinge or (0, 0, 0), sharp=30)


def body():
    z0, z1, h = S.ELEVON; cos = lambda a, b, n: a + (b - a) * (1 - np.cos(np.linspace(0, math.pi, n))) / 2; front = np.unique(np.r_[np.linspace(0, 1, 34) ** 1.8 * h, h]); back = np.linspace(h, 1, 7)
    allz = lambda a, b, n: np.unique(np.round(np.r_[np.linspace(a, b, n), [k for k in (.75, 4.2, 9.35) if a < k < b]], 4))
    both = lambda q: np.unique(np.r_[-q, q]); wing_patch("Wing", both(allz(0, S.HALF, 44)), front); wing_patch("Rear", both(allz(0, z0 - .012, 24)), back)
    for sg, side in ((-1, "L"), (1, "R")):
        wing_patch(f"Tip_{side}", sg * allz(z1 + .012, S.HALF, 5), back)
        a = [np.array((*S.skin(h, sg * z, True), sg * z)) for z in (z0, z1)]; b = [np.array((*S.skin(h, sg * z, False), sg * z)) for z in (z0, z1)]; p, q = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        ob = wing_patch(f"Elevon_{side}", sg * np.linspace(z0, z1, 14), back, hinge=tuple(map(float, p))); ax = d2b(q - p).normalized() * sg      # axis to the right: + turns the trailing edge down
        key(ob, 11 if sg < 0 else 12, (0, 100, 200), lambda a, ax=ax: {"rotation_quaternion": Quaternion(ax, math.radians(25) * a)})


def engine():
    xs = np.r_[np.linspace(2.75, -6.3, 40)]; sect = [(x, *map(float, S.fairing(x))) for x in xs]
    f = lambda p, t: S.uv(p, math.sin(t) > -.25); tube("Fairing", [((x, y, 0), (0, 0, w), (0, h, 0)) for x, y, h, w in sect], N, 64, uvf=f, sharp=50)
    x, y, h, w = sect[0]; lip = [((x + d, y, 0), (0, 0, w * k), (0, h * j, 0)) for d, k, j in ((0, 1, 1), (.05, .985, .965), (.035, .962, .915), (-.02, .95, .89))]; tube("Lip", lip, N, 64, uvf=f, sharp=80)
    duct = [((x - .02, y, 0), (0, 0, w * .95), (0, h * .89, 0)), ((x - .9, y - .10, 0), (0, 0, .80), (0, .34, 0)), ((x - 2.2, y - .35, 0), (0, 0, .56), (0, .46, 0)), ((x - 3.4, y - .5, 0), (0, 0, .48), (0, .48, 0))]
    tube("Duct", duct, "su57_well", 48, inward=True, sharp=80); c = duct[-1][0]; tube("Fan", [((c[0] + .02, c[1], 0), (0, 0, .48), (0, .48, 0)), ((c[0] + .02, c[1], 0), (0, 0, .1), (0, .1, 0)), ((c[0] + .3, c[1], 0), (0, 0, .005), (0, .005, 0))], "su57_dark", 32)
    ring = lambda x, r: ((x, S.NOZ_Y, 0), (0, 0, r), (0, r, 0))
    tube("Nozzle", [ring(x, r) for x, r in S.NOZZLE], "su57_steel", 48); tube("Nozzle_Rim", [ring(-7.15, .49), ring(-7.15, .465)], "su57_steel", 48)
    tube("Nozzle_In", [ring(-7.15, .465), ring(-6.6, .40), ring(-5.6, .46)], "su57_turbine", 48, inward=True, sharp=80)
    tube("Turbine", [ring(-5.6, .46), ring(-5.6, .16), ring(-6.1, .01)], "su57_dark", 32)


def gear():
    for n, (arg, hinge, wheel, r, w, count, roll) in S.GEAR.items():
        piv = empty(f"Gear_{n}", hinge); H = Vector(hinge); W = Vector(wheel); main = n != "Nose"; loc = lambda p: Vector(p) - H; K = dict(parent=piv)
        # up: folded forward 90 degrees and shrunk into the hull; the closed doors are the painted skin
        ax = d2b((0, 0, 1)); fold = lambda a: {"rotation_quaternion": Quaternion(ax, math.radians(88) * (1 - max(a, 0))), "scale": (1, 1, 1) if a > .005 else (.001,) * 3}; key(piv, arg, (100, 101, 200), fold)
        mid = H.lerp(W, .55); rod(f"{n}_Leg", (0, 0, 0), loc(mid), .085 if main else .06, .085 if main else .06, "su57_strut", **K); rod(f"{n}_Oleo", loc(mid), loc(W), .05 if main else .038, .05 if main else .038, "su57_steel", **K)
        rod(f"{n}_Brace", (-.75 if main else -.6, 0, 0), loc(H.lerp(W, .5)), .035, .035, "su57_strut", **K)
        hub = empty(f"{n}_Roll", loc(W), piv); hub.location = d2b(loc(W)); key(hub, roll, (100, 125, 150, 175, 200), lambda a: {"rotation_quaternion": Quaternion(ax, -2 * math.pi * max(a, 0))})
        for i in range(count):
            z = 0 if count == 1 else (.15 if i else -.15); prof = [(-w / 2, .55), (-w / 2, .86), (-w * .36, .98), (0, 1.0), (w * .36, .98), (w / 2, .86), (w / 2, .55)]
            tube(f"{n}_Tire{i}", [((0, 0, z + d), (r * k, 0, 0), (0, r * k, 0)) for d, k in prof], "su57_tire", 40, parent=hub, sharp=50); hr = r * .56
            tube(f"{n}_Hub{i}", [((0, 0, z - w * .4), (.02, 0, 0), (0, .02, 0)), ((0, 0, z - w * .42), (hr, 0, 0), (0, hr, 0)), ((0, 0, z + w * .42), (hr, 0, 0), (0, hr, 0)), ((0, 0, z + w * .4), (.02, 0, 0), (0, .02, 0))], "su57_hub", 28, parent=hub)
        # doors: two panels that swing down with the leg, bay liner behind them
        x0, x1, dz = (hinge[0] + (1.75 if not main else 1.75), hinge[0] - .35, .30 if not main else .36)
        liner = empty(f"{n}_Bay", (0, 0, 0)); key(liner, arg, (100, 101, 200), lambda a: {"scale": (1, 1, 1) if a > .005 else (.001,) * 3})
        xs = np.linspace(x0, x1, 8); low = lambda x, z, d: (float(x), float(S.skin_y(x, z, False)) - d, float(z)); grid = lambda za, zb, d: [low(x, z, d) for x in xs for z in np.linspace(za, zb, 4)]
        F = [[i * 4 + j, i * 4 + j + 1, i * 4 + j + 5, i * 4 + j + 4] for i in range(7) for j in range(3)]; zc = hinge[2]
        p = grid(zc - dz, zc + dz, .004); ob = obj(f"{n}_Liner", p, F, [(q[0], q[2]) for q in p], "su57_dark", parent=liner, recalc=False); face_down(ob)
        for sg in (-1, 1):
            zh = zc + sg * dz; p = grid(zh, zc + sg * .01, .012); mx = float(np.mean([q[1] for q in p])); q2 = [(a, b - .02, c) for a, b, c in p]; o = (float(x0), mx, float(zh))
            d = obj(f"{n}_Door{'LR'[sg > 0]}", p + q2, F + [[k + 32 for k in f[::-1]] for f in F], [S.uv(q, False) for q in p + q2], N, origin=o, recalc=False)
            key(d, arg, (100, 101, 115, 200), lambda a, sg=sg: {"rotation_quaternion": Quaternion(ax_x, -sg * math.radians(92) * min(max(a, 0) / .15, 1)), "scale": (1, 1, 1) if a > .005 else (.001,) * 3})


ax_x = Vector((1, 0, 0))


def face_down(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    for f in bm.faces:
        if f.normal.z > 0: f.normal_flip()
    bm.to_mesh(ob.data); bm.free()


def small_parts():
    x = 6.9; rod("Boom", (x - .15, -.0, 0), (x + 1.0, -.0, 0), .035, .014, "su57_steel")                        # air data boom on the nose
    for i, (px, pz, up) in enumerate(((4.2, 0, True), (-3.4, 1.9, True), (-3.4, -1.9, True), (2.2, .9, False), (2.2, -.9, False))):        # blade aerials
        y = float(S.skin_y(px, pz, up)) - (.02 if up else -.02); sg = 1 if up else -1; a, b, h = .16, .07, .15 * sg
        p = [(px + a, y, pz), (px, y, pz + .015), (px - a, y, pz), (px, y, pz - .015), (px - .02, y + h, pz), (px - a, y + h, pz)]; obj(f"Aerial{i}", p, [[0, 1, 4], [1, 2, 5, 4], [2, 3, 4, 5], [3, 0, 4]], [(0, 0)] * 6, "su57_dark")
    pts = 14; c = (5.35, float(S.skin_y(5.35, 0, False)) + .05, 0); r = .15                                       # sensor window under the nose
    tube("Sensor", [((c[0], c[1] - r * math.sin(t), 0), (r * math.cos(t), 0, 0), (0, 0, r * math.cos(t))) for t in np.linspace(0, 1.5, 8)], "su57_sensor", pts * 2, sharp=80)


def add_lights():
    for name, arg, p, tex, lum, size in (("Nav_L", 190, (-4.6, -.08, -9.72), "red", 40, .35), ("Nav_R", 191, (-4.6, -.08, 9.72), "green", 40, .35), ("Tail", 192, (-7.2, .62, 0), "white", 40, .3), ("Beacon_T", 193, (-1.5, 1.36, 0), "strobe", 120, .6), ("Beacon_B", 193, (.5, -.72, 0), "strobe", 120, .6)):
        k = "glow_" + tex
        if k not in MAT: m, g = new_material("su57_light_" + tex, "EDM_Fake_Omni_Material"); g.inputs["Luminance"].default_value = lum; link_image(m, g, image("su57_light_" + tex, False), "Emissive"); MAT[k] = m
        me = bpy.data.meshes.new(name); me.from_pydata([d2b(p)], [], []); me.materials.append(MAT[k]); ob = bpy.data.objects.new("Light_" + name, me); EXPORT.objects.link(ob); edm_type(ob, "FAKE_LIGHT"); ob.EDMProps.SIZE = size
        ob.animation_data_create(); ob.animation_data.action = bpy.data.actions.new(f"{arg}_{name}")
        for fr, v in ((100, 0.0), (200, 1.0)): ob.EDMProps.ANIMATED_BRIGHTNESS = v; ob.keyframe_insert("EDMProps.ANIMATED_BRIGHTNESS", frame=fr)


def collision():
    for name, (c, s) in SHELLS.items():
        me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bm.to_mesh(me); bm.free(); b = bpy.data.objects.new(name, me); me.transform(__import__("mathutils").Matrix.Diagonal((s[0], s[2], s[1], 1))); b.location = d2b(c); COLL.objects.link(b); edm_type(b, "COLLISION_SHELL")
        hx, hy, hz = (v / 2 for v in s)
        if name.startswith("WHEEL"): seg = [((c[0], c[1] + hy, c[2]), (c[0], c[1] - hy, c[2]))]
        else: seg = [((c[0] - hx, c[1] + j * hy, c[2] + k * hz), (c[0] + hx, c[1] + j * hy, c[2] + k * hz)) for j in (-1, 1) for k in (-1, 1)] + [((c[0] + i * hx, c[1] - hy, c[2] - hz), (c[0] + i * hx, c[1] - hy, c[2] + hz)) for i in (-1, 1)]
        me = bpy.data.meshes.new(name + "_l"); me.from_pydata([d2b(p) for q in seg for p in q], [(2 * i, 2 * i + 1) for i in range(len(seg))], []); ln = bpy.data.objects.new(name + ".001", me); COLL.objects.link(ln); edm_type(ln, "COLLISION_LINE")


def build():
    global EXPORT, COLL
    bpy.ops.wm.read_factory_settings(use_empty=True) if PREVIEW else [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]
    sc = bpy.context.scene; prepare_scene(sc); EXPORT = bpy.data.collections.new("Export"); sc.collection.children.link(EXPORT); COLL = bpy.data.collections.new("Collision"); EXPORT.children.link(COLL)
    MAT[N] = material(N); MAT.update({"su57_" + k: material("su57_" + k) for k in SMALL})
    body(); engine(); gear(); small_parts()
    if not PREVIEW:
        add_lights(); collision()
        for nm, kind, half in (("Bounding_Box", "BOUNDING_BOX", (8.2, 9.9, 2.4)), ("User_Box", "USER_BOX", (7.6, 9.8, 1.6))): e = bpy.data.objects.new(nm, None); e.empty_display_type = "CUBE"; e.scale = half; EXPORT.objects.link(e); edm_type(e, kind)
    return sc


def export(sc, suffix):
    out = os.path.join(OUT, f"{N}{suffix}.edm"); sc.edm_export_path = out; n = sum(len(o.data.polygons) for o in EXPORT.all_objects if o.type == "MESH"); print("=== EDM export:", out, bpy.ops.edm.export(filepath=out), n, "faces")


def main():
    sc = build(); export(sc, "")
    keep = [o for o in EXPORT.all_objects if o.name in COLL.objects or o.name.endswith("_Box")]
    for o in list(COLL.objects): COLL.objects.unlink(o)
    for suf, ratio in (("_lod1", .30), ("_lod2", .25)):
        for o in EXPORT.all_objects:
            if o.type != "MESH" or len(o.data.polygons) < 40: continue
            bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(o.data); bm.free(); m = o.modifiers.new("l", "DECIMATE"); m.ratio = ratio
            with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]): bpy.ops.object.modifier_apply(modifier=m.name)
        export(sc, suf)
    for o in list(EXPORT.objects):
        if o not in keep: bpy.data.objects.remove(o)
    for o in keep:
        if o.type == "MESH": COLL.objects.link(o)
    export(sc, "-collision")
    with open(os.path.join(OUT, N + ".lods"), "w", newline="\n") as f:
        f.write(f'-- Written by tools/drone/build_s70.py\nmodel = {{\n\tlods = {{\n\t\t{{ "{N}.edm", 150.0 }};\n\t\t{{ "{N}_lod1.edm", 1500.0 }};\n\t\t{{ "{N}_lod2.edm", 100000.0 }};\n\t}};\n\tcollision_shell = "{N}-collision.edm";\n}}\n')


SHOTS = {"top": ((3, 26, 6), (-.5, 0, 0), 38, 0, (1400, 1000)), "front": ((17, 5.5, 11), (-.6, 0, 0), 46, 0, (1600, 800)), "rear": ((-17, 4.5, -9), (-1, 0, 0), 46, 0, (1600, 800)), "below": ((9, -17, 9), (-.5, 0, 0), 40, 0, (1400, 900)), "gear": ((14, .3, 9), (0, -.6, 0), 45, 1, (1600, 800)), "legs": ((8, -3.2, 7), (.9, -1, 0), 60, 1, (1600, 900)), "number": ((-3, 16, 0), (2.4, 0, 0), 60, 0, (1200, 700)), "picture": ((15, 6.5, 13), (-.3, 0, .3), 47, 0, (1600, 900))}


def render(folder, only=()):
    sc = build(); pr = bpy.context.preferences; bpy.ops.preferences.addon_enable(module="cycles"); pr = pr.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices(); [setattr(d, "use", d.type == "OPTIX") for d in pr.devices]
    sc.render.engine = "CYCLES"; sc.cycles.device = "GPU"; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "AgX"; w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree
    sky = nt.nodes.new("ShaderNodeTexSky"); sky.sun_elevation = math.radians(35); sky.sun_rotation = math.radians(130); nt.links.new(sky.outputs[0], nt.nodes["Background"].inputs[0]); nt.nodes["Background"].inputs[1].default_value = .06
    e = bpy.data.lights.new("under", "SUN"); e.energy = 1.2; e.use_shadow = False; eo = bpy.data.objects.new("under", e); eo.rotation_euler = (math.radians(180), 0, 0); sc.collection.objects.link(eo)      # light thrown back by the ground
    c = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", c); sc.collection.objects.link(co); sc.camera = co
    for n, (loc, tgt, lens, down, size) in SHOTS.items():
        if only and n not in only: continue
        sc.frame_set(200 if down else 100)
        for o in EXPORT.all_objects:                                                # the frame drives every argument at once: hold the others at zero
            if o.animation_data and o.animation_data.action and o.animation_data.action.name.split("_")[0] in ("11", "12", "76", "77", "78"): o.rotation_quaternion = (1, 0, 0, 0)
        co.location = d2b(loc); co.rotation_euler = (d2b(tgt) - d2b(loc)).to_track_quat("-Z", "Y").to_euler(); c.lens = lens; sc.render.resolution_x, sc.render.resolution_y = size; sc.render.resolution_percentage = int(os.environ.get("S70_SCALE", "100")); sc.render.filepath = os.path.join(folder, f"s70_{n}.png"); bpy.ops.render.render(write_still=True)


render(sys.argv[sys.argv.index("--render") + 1], sys.argv[sys.argv.index("--render") + 2:]) if PREVIEW else main()
