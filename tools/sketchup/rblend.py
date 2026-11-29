import bpy, bmesh, pickle, math, sys, numpy as np
from mathutils import Vector
D=pickle.load(open('scene.pkl','rb')); K=1/39.37007874
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
BM={}
for n,m in D['mats'].items():
    mt=bpy.data.materials.new(n); mt.use_nodes=True; nt=mt.node_tree; bs=next(x for x in nt.nodes if x.type=='BSDF_PRINCIPLED'); bs.inputs['Roughness'].default_value=1.0
    if m[0]=='rgb':
        c=[(v/255)**2.2 for v in m[1:4]]; bs.inputs['Base Color'].default_value=(*c,1); mt.diffuse_color=(*c,1)
    else:
        px,w,h=m[1],m[2],m[3]; img=bpy.data.images.new(n,w,h); a=np.array(px,dtype=np.float32).reshape(h,w,4)[::-1]/255.0; img.pixels.foreach_set(a.ravel()); img.pack()
        tx=nt.nodes.new('ShaderNodeTexImage'); tx.image=img; tx.interpolation='Closest' if w<100 else 'Linear'; nt.links.new(tx.outputs['Color'],bs.inputs['Base Color']); nt.nodes.active=tx
    BM[n]=mt
bad=[]
def walk(g,path):
    for gi in g['geom']:
        me=bpy.data.meshes.new(g['name'] or 'm'); bm=bmesh.new(); uvl=bm.loops.layers.uv.new('uv'); mi={}
        vs=[bm.verts.new((v[0]*K,v[1]*K,v[2]*K)) for v in gi['v']]
        for f in gi['f']:
            try: bf=bm.faces.new([vs[i] for i in f[0]])
            except Exception as e: bad.append((g['name'],str(e)[:40])); continue
            if f[1] not in mi: mi[f[1]]=len(mi); me.materials.append(BM[f[1]])
            bf.material_index=mi[f[1]]
            if f[2]:
                for lp,uv in zip(bf.loops,f[2]): lp[uvl].uv=uv
        bm.to_mesh(me); o=bpy.data.objects.new(me.name,me); sc.collection.objects.link(o)
        if g['soft']:
            for p in me.polygons: p.use_smooth=True
    for c in g['children']: walk(c,path+[g['name']])
walk(D['root'],[]); print('bad faces',len(bad),bad[:5])
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=int(sys.argv[2]) if len(sys.argv)>2 else 10; sc.cycles.use_denoising=False; sc.cycles.max_bounces=1
sc.render.resolution_x=1600; sc.render.resolution_y=1050; sc.view_settings.view_transform='Standard'
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.75,0.85,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=0.95
sun=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN')); sun.data.energy=3.2; sun.rotation_euler=(math.radians(52),0,math.radians(-40)); sc.collection.objects.link(sun)
for name,eye,tgt,lens in eval(sys.argv[1]):
    cam=bpy.data.objects.new(name,bpy.data.cameras.new(name)); sc.collection.objects.link(cam); cam.data.lens=lens; cam.data.clip_end=5000
    e=Vector(eye); t=Vector(tgt); cam.location=e; cam.rotation_euler=(t-e).to_track_quat('-Z','Y').to_euler(); sc.camera=cam
    sc.render.filepath='/tmp/'+name+'.png'; bpy.ops.render.render(write_still=True)
