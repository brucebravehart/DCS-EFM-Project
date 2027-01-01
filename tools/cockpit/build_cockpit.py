"""Build the Su-57 cockpit scene in Blender, bake its textures and (optionally) export it for DCS.

    python tools/cockpit/make_textures.py                                      (panel artwork, run first)
    blender --background --python tools/cockpit/build_cockpit.py -- SU57/Cockpit/Shape/Cockpit_Su-57.edm [nobake]

Needs Blender 4.2+ with ED's io_scene_edm add-on enabled, and the project's .venv (packs the baked images as DDS).
Geometry: parts.py (plain Python records) placed by layout.py. Painted plates use the plate atlas of make_textures.py;
everything else is unwrapped into two atlases and baked by bake.py. `nobake` reuses the textures of the last bake (only
valid while the geometry is unchanged).

Animation: frames 0 / 100 / 200 = arg -1 / 0 / +1 (linear); one action '<arg>_<name>' per object.
"""
import math
import os
import subprocess
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # tools/
from common import paths                                                          # noqa: E402
from common.blender_edm import (d2b, prepare_scene, new_material, link_image, solid_image,  # noqa: E402
                                setup_glass, save_blend, export_from_argv, print_todo)
from cockpit import layout as L, meshlib, parts                                   # noqa: E402
from cockpit.bake import B, bake                                                  # noqa: E402

BLEND, TEXDIR = os.path.join(paths.COCKPIT_SRC, "cockpit_su57.blend"), paths.COCKPIT_TEX
PANEL_LIGHT_ARG = 300   # cockpit arg: panel backlighting 0..1 (Systems/lights.lua: knob 129 x DC power)
ATLAS, NBAKE = 4096, 2
T0 = time.time()
# parts the pilot looks at most share the first atlas, the tub, seat and frames the second
FRONT = ("Display", "UFCP", "HUD", "Sill", "Stick", "Throttle", "SW_", "Key_", "Eject", "RC_", "Lamp", "Bow_Box", "Wing_", "Body_l", "Knee", "Mirror")


def log(*a): print(f"=== [{time.time() - T0:5.0f} s]", *a, flush=True)


# ================================================================ unwrap
def islands(r):
    """Metric UVs of the record's faces: box projection along the dominant local axis, split into connected charts.
    Returns [(face indices, uv arrays)]."""
    V = np.asarray(r.v, float); nf = len(r.f); n = np.zeros((nf, 3)); em = {}
    for i, f in enumerate(r.f):
        p = V[list(f)]; n[i] = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0)
        for a, b in zip(f, f[1:] + f[:1]): em.setdefault((min(a, b), max(a, b)), []).append(i)
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-15; s = np.c_[n, -n] * (1, 1.03, 1.01, 1, 1.03, 1.01); k = s.argmax(1); nb = [[] for _ in range(nf)]
    for q in em.values():
        if len(q) == 2: nb[q[0]].append(q[1]); nb[q[1]].append(q[0])
    for _ in range(2):                                                       # follow the neighbours when it is close
        k2 = k.copy()
        for i in range(nf):
            if len(nb[i]) >= 3:
                q = [k[j] for j in nb[i]]; m = max(set(q), key=q.count)
                if m != k[i] and q.count(m) * 2 > len(q) and s[i, m] > .5: k2[i] = m
        k = k2
    seen = np.zeros(nf, bool); out = []
    for i in range(nf):
        if seen[i] or r.m[i] in ("plate", "decal"): continue
        st, g = [i], []; seen[i] = True
        while st:
            a = st.pop(); g.append(a)
            for b in nb[a]:
                if not seen[b] and k[b] == k[i] and r.m[b] not in ("plate", "decal"): seen[b] = True; st.append(b)
        sg = 1 if k[i] < 3 else -1; u, w = [(1, 2), (2, 0), (0, 1)][k[i] % 3]; out.append((g, [np.c_[V[list(r.f[j])][:, u] * sg, V[list(r.f[j])][:, w]] for j in g]))
    return out


def visibility(recs):
    """Number of sample eye positions (at most 2 counted) that see each face: texels go to visible faces."""
    V, F, base = [], [], []
    for r in recs: b = len(V); base.append(len(F)); V += [Vector(p) for p in np.asarray(r.v) @ r.A + r.O]; F += [tuple(b + i for i in f) for f in r.f]
    t = BVHTree.FromPolygons(V, F); d_ = ((0, 0, 0), (0, .06, 0), (.18, .02, 0), (0, 0, .2), (0, 0, -.2), (-.12, .06, .12), (.30, -.05, .12), (.30, -.05, -.12), (-.1, .06, -.12))
    E = [Vector(np.array(L.EYE) + d) for d in d_] + [Vector((-.147, .314, .583)), Vector((-.25, .276, .253))]; seen = np.zeros(len(F))
    for i, f in enumerate(F):
        c = sum((V[j] for j in f), Vector()) / len(f); n = (V[f[1]] - V[f[0]]).cross(V[f[2]] - V[f[0]])
        for e in E:
            if n.dot(e - c) <= 0: continue
            for p in (c, (c + V[f[0]]) / 2, (c + V[f[len(f) // 2]]) / 2):
                d = e - p; D = d.length; h = t.ray_cast(p + d * (.0004 / D), d / D, D)
                if h[0] is None or h[2] == i: seen[i] += 1; break
            if seen[i] >= 2: break
    return [seen[b:b + len(r.f)] for b, r in zip(base, recs)]


def unwrap(sc, recs):
    """Fills rec.fuv: face index -> (atlas, uv corners)."""
    jobs = [[] for _ in range(NBAKE)]; vis = visibility(recs); log("visibility:", f"{np.mean(np.concatenate(vis) > 0):.0%} of the faces can be seen")
    for r, v in zip(recs, vis):
        r.fuv = {}
        for g, uv in islands(r): jobs[0 if r.name.startswith(FRONT) else 1].append((r, g, [q * r.dens * (1 if v[g].max() > 0 else .2) for q in uv]))
    for a, job in enumerate(jobs):
        V, F = [], []; off = 0.0
        for r, g, uv in job:                                                 # charts side by side, corners shared inside a chart
            Q = np.concatenate(uv); lo, hi = Q.min(0), Q.max(0); at = {}
            for j, q in zip(g, uv):
                f = []
                for vi, (x, y) in zip(r.f[j], q):
                    if vi not in at: at[vi] = len(V); V.append((x - lo[0] + off, y - lo[1], 0))
                    f.append(at[vi])
                F.append(tuple(f))
            off += hi[0] - lo[0] + .01
        me = bpy.data.meshes.new("pack"); me.from_pydata(V, [], F); assert len(me.polygons) == len(F); ob = bpy.data.objects.new("pack", me); sc.collection.objects.link(ob); P = np.array(V)[:, :2]; idx = np.concatenate([np.array(f) for f in F])
        me.uv_layers.new(name="UV").data.foreach_set("uv", P[idx].ravel()); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.pack_islands(udim_source="CLOSEST_UDIM", rotate=True, rotate_method="CARDINAL", scale=True, margin_method="FRACTION", margin=3 / ATLAS, shape_method="AABB"); bpy.ops.object.mode_set(mode="OBJECT")
        uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2); p = P[idx]; i = 0
        k = np.linalg.norm(uv[1:] - uv[:-1], axis=1).sum(); log(f"atlas {a}: {len(job)} charts, uv {uv.min():.3f}..{uv.max():.3f}, {np.median((np.linalg.norm(uv[1:] - uv[:-1], axis=1) / (np.linalg.norm(p[1:] - p[:-1], axis=1) + 1e-9))) * ATLAS:.0f} px/m at density 1")
        for r, g, q in job:
            for f, c in zip(g, q): r.fuv[f] = (a, uv[i:i + len(c)]); i += len(c)
        bpy.data.objects.remove(ob)


# ================================================================ objects
def rec_mesh(r, pivot):
    """Blender mesh of a record, vertices relative to its pivot."""
    me = bpy.data.meshes.new(r.name); me.from_pydata([tuple(p) for p in (np.asarray(r.v, float) @ r.A + r.O - pivot) @ B.T], [], r.f); me.polygons.foreach_set("use_smooth", [True] * len(r.f)); me.set_sharp_from_angle(angle=math.radians(r.angle)); return me


def pane_uv(r, f):
    """Glass and mirrors: the picture spans the whole pane (z across, y up)."""
    V = np.asarray(r.v, float) @ r.A + r.O; lo, hi = V.min(0), V.max(0); q = V[list(f)]; return np.c_[(q[:, 2] - lo[2]) / max(hi[2] - lo[2], 1e-6), (q[:, 1] - lo[1]) / max(hi[1] - lo[1], 1e-6)]


def split_materials(me, name, order):
    """EDM wants one material per object."""
    out = []
    for q, k in enumerate(order):
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != q], context="FACES")
        for f in bm.faces: f.material_index = 0
        m2 = bpy.data.meshes.new(f"{name}_{k}"); bm.to_mesh(m2); bm.free(); m2.materials.clear(); m2.materials.append(me.materials[q]); out.append(bpy.data.objects.new(name if q == 0 else f"{name}_{k}", m2))
    return out


def animate(ob, arg, kind, axis, kf, base):
    ob.animation_data_create(); ob.animation_data.action = bpy.data.actions.new(f"{arg}_{ob.name}"); rest = dict(kf)[100]
    if kind == "rot":
        ob.rotation_mode = "QUATERNION"; fv = []
        for (f0, a0), (f1, a1) in zip(kf, kf[1:]):                          # quaternions take the short way round: at most 40 deg per step
            n = max(1, math.ceil(abs(a1 - a0) / math.radians(40))); fv += [(f0 + (f1 - f0) * k / n, a0 + (a1 - a0) * k / n) for k in range(n)]
        for fr, a in fv + [kf[-1]]: ob.rotation_quaternion = Quaternion(axis, a); ob.keyframe_insert("rotation_quaternion", frame=fr)
        ob.rotation_quaternion = Quaternion(axis, rest)
    else:
        for fr, v in kf: ob.location = base + v; ob.keyframe_insert("location", frame=fr)
        ob.location = base + rest


def cube_empty(coll, name, loc, scale, kind):
    e = bpy.data.objects.new(name, None); e.empty_display_type = "CUBE"; e.location = loc; e.scale = scale; e.EDMProps.SPECIAL_TYPE = kind; coll.objects.link(e); return e


def flood_lights(export):
    """Two spot lights on the canopy bow shining down on the consoles and the panel. Brightness is keyed on L.FLOOD_ARG
    (0 = off); a short range keeps the light inside the cockpit."""
    for side in (-1, 1):
        data = bpy.data.lights.new(f"Flood_{side}", "SPOT")
        if data.node_tree: data.node_tree.links.clear()      # Blender 5 default emission node: the exporter chokes on its RGBA
        data.color = (0.80, 1.0, 0.92); data.spot_size = math.radians(110); data.spot_blend = 0.6; data.use_custom_distance = True; data.cutoff_distance = 1.3; data.specular_factor = 0.2
        ob = bpy.data.objects.new(f"Flood_{side}", data); pos, aim = Vector(d2b((0.30, 0.33, side * 0.20))), Vector(d2b((0.25, -0.40, side * 0.26))); ob.location = pos; ob.rotation_mode = "QUATERNION"; ob.rotation_quaternion = (aim - pos).to_track_quat("-Z", "Y"); export.objects.link(ob)
        data.animation_data_create(); data.animation_data.action = bpy.data.actions.new(f"{L.FLOOD_ARG}_flood_{side}")
        for fr, e in ((100, 0.0), (200, 4.0)): data.energy = e; data.keyframe_insert("energy", frame=fr)
        ob.EDMProps.LIGHT_POWER_ARG = L.FLOOD_ARG


# ================================================================ export materials
def make_materials():
    def tex(m, g, sock, name, data=False):
        im = bpy.data.images.load(os.path.join(TEXDIR, name), check_existing=True)
        if data: im.colorspace_settings.name = "Non-Color"
        link_image(m, g, im, next(s.name for s in g.inputs if s.name.startswith(sock)))
    def mat(name, base, nrm=None, orm=None, glow=None, arg=None, power=1.2):
        m, g = new_material("su57_cpt_" + name); tex(m, g, "Base Color", base)
        if nrm: tex(m, g, "Normal (", nrm, True)
        if orm: tex(m, g, "RoughMet", orm, True)
        if glow:
            tex(m, g, "Emissive", glow); ev = g.inputs["Emissive Value"]; ev.default_value = power
            if arg:
                nt = m.node_tree; nt.animation_data_create(); nt.animation_data.action = bpy.data.actions.new(f"{arg}_{name}_glow"); m["su57_glow"] = arg
                for fr, v in ((100, 0.0), (200, power)): ev.default_value = v; ev.keyframe_insert("default_value", frame=fr)
        return m
    full = lambda n, p: mat(n, *(f"su57_cpt_{n}_{k}.dds" for k in ("diff", "nrm", "RoughMet", "glow")), PANEL_LIGHT_ARG, p)
    M = {f"atlas{a}": full(f"atlas{a}", 1.0) for a in range(NBAKE)}; M["plate"] = full("plates", 1.2); M["decal"] = mat("decals", "su57_cpt_decals.dds")
    M["lamp_off"] = mat("lamps_off_m", "su57_cpt_lamps_off.png"); M["lamp_on"] = mat("lamps_on_m", "su57_cpt_lamps_on.png", glow="su57_cpt_lamps_on.png", power=1.6)
    for k, f, d, a in (("hudglass", (.975, .985, .975), (.42, .62, .46), .055), ("sideglass", (.95, .97, .95), (.60, .66, .62), .03)):
        m, g = new_material("su57_cpt_" + k, "EDM_Glass_Material"); 
        if k == "hudglass": im = bpy.data.images.load(os.path.join(TEXDIR, "su57_cpt_hudglass_dirt.png")); im.name = "su57_cpt_hudglass_dirt"      # painted coating (make_textures.py)
        setup_glass(m, g, f, TEXDIR, f"su57_cpt_{k}_dirt", d, a); M[k] = m
    m, g = new_material("su57_cpt_mirror", "EDM_Mirror_Material")            # DCS mirror shader, view set by mirrors_data (mainpanel_init.lua)
    if g is not None: link_image(m, g, solid_image("su57_cpt_col_mirror", TEXDIR, (.70, .74, .78)), "Base Color")
    M["mirror"] = m; return M


def main():
    os.makedirs(TEXDIR, exist_ok=True); bpy.ops.wm.read_homefile(use_empty=True); sc = bpy.context.scene; prepare_scene(sc)
    export = bpy.data.collections.new("Export"); sc.collection.children.link(export); parts.build(); groups = {}
    for r in meshlib.RECS: groups.setdefault(r.proto or r.name, []).append(r)
    recs = [g[0] for g in groups.values() if not g[0].glass]; unwrap(sc, recs)
    if "nobake" not in sys.argv:
        bake(sc, recs, NBAKE, ATLAS, log)
        subprocess.run([os.path.join(paths.ROOT, ".venv", "Scripts", "python.exe"), os.path.join(paths.TOOLS, "cockpit", "make_textures.py"), "--pack"], check=True); log("textures packed")
    M = make_materials(); empties = {}
    for g in groups.values():
        src = g[0]
        for r in g:
            pv = np.asarray(r.pivot if r.pivot is not None else (0, 0, 0), float); par = None
            if r.parent:
                nm, P0, arg, ax, R = r.parent
                if nm not in empties: e = empties[nm] = bpy.data.objects.new(nm, None); export.objects.link(e); e.location = d2b(P0); animate(e, arg, "rot", d2b(ax), [(0, -R), (100, 0.0), (200, R)], None)
                par = empties[nm]
            me = rec_mesh(r, pv); keys = [r.glass or (m if m in ("plate", "decal") else f"atlas{src.fuv[i][0]}") for i, m in enumerate(r.m)]; order = list(dict.fromkeys(keys))
            uv = [np.asarray(r.uv[i], float) if i in r.uv else src.fuv[i][1] if not r.glass else pane_uv(r, f) for i, f in enumerate(r.f)]
            me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.concatenate(uv).ravel()); [me.materials.append(M[k]) for k in order]; me.polygons.foreach_set("material_index", [order.index(k) for k in keys])
            for ob in split_materials(me, r.name, order) if len(order) > 1 else [bpy.data.objects.new(r.name, me)]:
                export.objects.link(ob); base = d2b(pv)
                if par: ob.parent = par; base = base - par.location
                ob.location = base
                for arg, kind, ax, kf in r.anim or ():
                    if kind == "rot": animate(ob, arg, kind, d2b(np.asarray(ax, float) @ r.A), kf, base)
                    else: animate(ob, arg, kind, None, [(fr, d2b(np.asarray(v, float) @ r.A)) for fr, v in kf], base)
                glow = ob.data.materials[0].get("su57_glow")
                if glow: ob.EDMProps.EMISSIVE_ARG = glow
    for nm, (p, h) in parts.POINTS.items(): cube_empty(export, nm, d2b(p), (h,) * 3, "CONNECTOR")
    thr = bpy.data.objects["Throttle"]; c = cube_empty(export, "THROTTLE_HANDLE", d2b(parts.GRIP) - thr.location, (.01,) * 3, "CONNECTOR"); c.parent = thr      # VR grab point (VR_config.lua)
    flood_lights(export); cube_empty(export, "Bounding_Box", (.18, 0, -.20), (1.0, .65, .75), "BOUNDING_BOX"); cube_empty(export, "User_Box", (.18, 0, -.22), (.95, .60, .70), "USER_BOX")
    save_blend(BLEND); ms = [o for o in export.objects if o.type == "MESH"]; log(f"saved {BLEND}: {len(ms)} meshes, {sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in ms)} triangles"); print_todo(); export_from_argv(sc); log("done")


main()
