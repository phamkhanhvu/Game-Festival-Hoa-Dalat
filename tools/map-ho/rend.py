# Xem trước GLB bằng Blender (Cycles CPU). Dùng: python3 rend.py <glb> "[(tên,(x,y,z mắt),(x,y,z đích),tiêu cự)]" [mẫu] [json thông (x,z,y,s)]
import bpy, sys, math, json
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
bpy.ops.import_scene.gltf(filepath=sys.argv[1])
for m in bpy.data.materials:
    if m.name.startswith('Water') and m.use_nodes:
        b=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if b: b.inputs['Base Color'].default_value=(0.05,0.22,0.30,1); b.inputs['Roughness'].default_value=0.08; b.inputs['Alpha'].default_value=1.0
    elif m.use_nodes:
        b=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if b: b.inputs['Roughness'].default_value=1.0
if len(sys.argv)>4:
    import bmesh
    pn=json.load(open(sys.argv[4])); me=bpy.data.meshes.new('pines'); bm=bmesh.new()
    mt=bpy.data.materials.new('pine'); mt.diffuse_color=(0.05,0.16,0.07,1); mt.use_nodes=True; mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(0.05,0.16,0.07,1)
    for x,z,y,s in pn:
        for r,h0,h1 in ((0.20,0.36,0.75),(0.15,0.6,1.0)):
            ring=[bm.verts.new((x+r*s*math.cos(a*math.pi/3),-(z+r*s*math.sin(a*math.pi/3)),y+h0*s)) for a in range(6)]; top=bm.verts.new((x,-z,y+h1*s))
            for a in range(6): bm.faces.new((ring[a],ring[(a+1)%6],top))
    bm.to_mesh(me); me.materials.append(mt); o=bpy.data.objects.new('pines',me); sc.collection.objects.link(o)
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=int(sys.argv[3]) if len(sys.argv)>3 else 8; sc.cycles.use_denoising=False; sc.cycles.max_bounces=2
sc.render.resolution_x=1500; sc.render.resolution_y=950; sc.view_settings.view_transform='Standard'
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.62,0.78,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=1.0
sun=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN')); sun.data.energy=3.0; sun.rotation_euler=(math.radians(50),0,math.radians(-35)); sc.collection.objects.link(sun)
for name,eye,tgt,lens in eval(sys.argv[2]):
    cam=bpy.data.objects.new(name,bpy.data.cameras.new(name)); sc.collection.objects.link(cam); cam.data.lens=lens; cam.data.clip_end=6000; cam.data.clip_start=0.3
    e=Vector((eye[0],-eye[2],eye[1])); t=Vector((tgt[0],-tgt[2],tgt[1])); cam.location=e; cam.rotation_euler=(t-e).to_track_quat('-Z','Y').to_euler(); sc.camera=cam
    sc.render.filepath='/tmp/'+name+'.png'; bpy.ops.render.render(write_still=True)
