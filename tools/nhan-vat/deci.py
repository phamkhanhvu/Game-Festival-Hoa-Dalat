"""Giảm số mặt của tóc bằng Blender (bpy): hàn đỉnh trùng rồi dùng Decimate."""
import numpy as np
def decimate(pos, idx, target):
    import bpy, bmesh
    me = bpy.data.meshes.new('h'); me.from_pydata(pos.tolist(), [], idx.tolist()); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('h', me); bpy.context.scene.collection.objects.link(ob)
    n0 = len(me.polygons)
    if target < n0:
        mod = ob.modifiers.new('d', 'DECIMATE'); mod.ratio = target / n0
    dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg); m2 = ev.to_mesh()
    m2.calc_loop_triangles()
    P = np.array([v.co[:] for v in m2.vertices], float); I = np.array([t.vertices[:] for t in m2.loop_triangles], int)
    ev.to_mesh_clear(); bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    return P, I
