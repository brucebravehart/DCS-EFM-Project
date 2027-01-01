"""UV layout of the exterior: every face is projected along its main axis (top, bottom, left, right, front, back),
connected faces of one direction form an island, and Blender packs the islands of each texture sheet. All islands keep
the same scale. The result, with the 3D position of every corner, goes to su57_uv.npz: make_textures.py paints in 3D
from it, so paint, panel lines and markings are independent of the layout."""
import bmesh
import bpy
import time
import numpy as np

PROJ = {0: (0, 2), 1: (0, 2), 2: (0, 1), 3: (0, 1), 4: (2, 1), 5: (2, 1)}       # DCS axes (x, y, z) used as u, v


def _project(ob):
    me = ob.data; mw = np.array(ob.matrix_world); n = len(me.vertices)
    co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    w = np.c_[co, np.ones(n)] @ mw.T; P = np.c_[w[:, 0], w[:, 2], -w[:, 1]]                   # DCS frame
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    R = mw[:3, :3]; N = np.array([tuple(f.normal) for f in bm.faces]) @ R.T; N = np.c_[N[:, 0], N[:, 2], -N[:, 1]]
    s = np.c_[N[:, 1] * 1.12, -N[:, 1] * 1.12, N[:, 2], -N[:, 2], N[:, 0] * .85, -N[:, 0] * .85]; k = s.argmax(1)
    for _ in range(3):                                         # smooth the borders: follow the neighbours when it is close
        k2 = k.copy()
        for f in bm.faces:
            nb = [k[l.link_loop_radial_next.face.index] for l in f.loops if l.link_loop_radial_next.face is not f]
            if len(nb) >= 3:
                m = max(set(nb), key=nb.count)
                if m != k[f.index] and nb.count(m) * 2 > len(nb) and s[f.index, m] > 0.45: k2[f.index] = m
        k = k2
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        a, b = PROJ[k[f.index]]; off = 40.0 * k[f.index]; mir = -1 if k[f.index] in (0, 3, 4) else 1    # no mirrored islands
        for l in f.loops: p = P[l.vert.index]; l[uv].uv = (p[a] * mir + off, p[b])
    bm.to_mesh(me); bm.free(); me.update()


def unwrap(coll, sheets, out):
    bpy.context.view_layer.update()
    data = {}
    for sheet, mat in sheets.items():
        obs = [o for o in coll.objects if o.type == "MESH" and o.data.materials and o.data.materials[0] == mat]
        for o in obs: _project(o)
        for o in bpy.context.view_layer.objects: o.select_set(False)
        for o in obs: o.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        with bpy.context.temp_override(active_object=obs[0], object=obs[0], selected_objects=obs, objects_in_mode=obs):
            bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT")
            bpy.ops.uv.pack_islands(udim_source="CLOSEST_UDIM", rotate=True, rotate_method="CARDINAL", scale=True,
                                    margin_method="ADD", margin=0.02, shape_method="CONCAVE")     # 2 cm; FRACTION takes 60 s
            bpy.ops.object.mode_set(mode="OBJECT")
        P, U, NN, I, names = [], [], [], [], []
        for q, o in enumerate(obs):
            me = o.data; me.calc_loop_triangles(); mw = np.array(o.matrix_world)
            nt = len(me.loop_triangles); lt = np.empty(nt * 3, int); me.loop_triangles.foreach_get("loops", lt)
            vi = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", vi)
            co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
            nr = np.empty(len(me.loops) * 3); me.corner_normals.foreach_get("vector", nr); nr = nr.reshape(-1, 3)
            uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
            w = np.c_[co, np.ones(len(co))] @ mw.T; w = np.c_[w[:, 0], w[:, 2], -w[:, 1]][vi]
            n = nr @ mw[:3, :3].T; n = np.c_[n[:, 0], n[:, 2], -n[:, 1]]
            P.append(w[lt].reshape(-1, 3, 3)); NN.append(n[lt].reshape(-1, 3, 3)); U.append(uv[lt].reshape(-1, 3, 2))
            I.append(np.full(nt, q)); names.append(o.name)
        P, U = np.concatenate(P), np.concatenate(U)
        a3 = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1).sum() / 2
        d1, d2 = U[:, 1] - U[:, 0], U[:, 2] - U[:, 0]; a2 = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]).sum() / 2
        print(f"=== {sheet}: {len(obs)} objects, {len(P)} triangles, {a3:.0f} m2, atlas use {a2:.0%}, {4096 * (a2 / a3) ** .5:.0f} px/m at 4096")
        data.update({sheet + "_P": P.astype(np.float32), sheet + "_U": U.astype(np.float32), sheet + "_N": np.concatenate(NN).astype(np.float32),
                     sheet + "_I": np.concatenate(I).astype(np.int16), sheet + "_names": np.array(names)})
    for k in range(20):                                       # a virus scanner can hold the old file for a moment
        try: np.savez(out, **data); break
        except OSError:
            if k == 19: raise
            time.sleep(.5)
