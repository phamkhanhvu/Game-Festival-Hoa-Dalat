import math, time, sys, json
ALLOWED='bool bytes dict float frozenset int list set str tuple abs divmod max min pow round sum enumerate filter len map range reversed sorted zip getattr hasattr isinstance issubclass callable print repr dir Exception'.split()
import builtins
class SUPoint3D:
    def __init__(s,x,y,z): s.x=x;s.y=y;s.z=z
class SUPoint2D:
    def __init__(s,x,y): s.x=x;s.y=y
class LoopInput:
    def __init__(s): s.idx=[]
    def add_vertex_index(s,i): s.idx.append(i)
class GeometryInput:
    def __init__(s): s.v=[]; s.f=[]
    def add_vertex(s,p): s.v.append((p.x,p.y,p.z)); return s
    def add_face(s,lp): s.f.append([lp.idx,None,None]); return len(s.f)-1,s
    def face_set_front_material(s,fi,co,mat):
        assert len(co)<=4
        s.f[fi][1]=mat; s.f[fi][2]=[(c[0].x,c[0].y) for c in co] if co else None
class Ents:
    def __init__(s,o): s.o=o
    def add_group(s,g): s.o.children.append(g)
    def fill(s,gi,weld_vertices=True): s.o.geom.append(gi)
class Group:
    def __init__(s): s.children=[]; s.geom=[]; s.name=''; s.soft=False
    def get_entities(s): return Ents(s)
    def set_name(s,n): s.name=n
ROOT=Group(); MATS={}
class Model:
    def get_entities(s): return Ents(ROOT)
def get_or_create_material(n,r,g,b,a=255):
    if n not in MATS: MATS[n]=('rgb',r,g,b)
    return n
def make_texture_material(n,px,w,h,tw,th):
    assert len(px)==w*h*4,(len(px),w,h); MATS[n]=('tex',px,w,h); return n
def soften_all(g): g.soft=True
env={'__builtins__':{k:getattr(builtins,k) for k in ALLOWED},'math':math,'SUPoint3D':SUPoint3D,'SUPoint2D':SUPoint2D,'LoopInput':LoopInput,'GeometryInput':GeometryInput,'Group':Group,'model':Model(),
     'get_or_create_material':get_or_create_material,'make_texture_material':make_texture_material,'meters':lambda x:x*39.37007874,'soften_all':soften_all}
env['__builtins__']['__build_class__']=builtins.__build_class__
exec(compile(open('gen_su.py').read(),'gen','exec'),env)
blob=open('blob.txt').read(); t=time.time()
API={'K':39.37007874,'gm':get_or_create_material,'mt':make_texture_material,'Group':Group,'model':Model(),'GeometryInput':GeometryInput,'SUPoint3D':SUPoint3D,'SUPoint2D':SUPoint2D,'LoopInput':LoopInput,'soft':soften_all}
r1=env['stage1'](blob); print('stage1 %.1fs'%(time.time()-t)); t=time.time()
n1=env['su_build'](r1[0],r1[1],API); print('build1 %.1fs faces %d'%(time.time()-t,n1)); t=time.time()
r2=env['stage2'](r1[3]); n2_=env['su_build'](r2[0],r2[1],API); print('stage2+build %.1fs faces %d blocks %d'%(time.time()-t,n2_,len(r2[1]))); t=time.time()
r3=env['stage3'](r1[4],r1[2]); n3=env['su_build'](r3[0],r3[1],API); print('stage3+build %.1fs faces %d'%(time.time()-t,n3))
# planarity check
bad=0
def chk(g):
    global bad
    for gi in g.geom:
        for f in gi.f:
            if len(f[0])>3:
                p=[gi.v[i] for i in f[0]]; a=p[0]
                # normal via newell
                nx=ny=nz=0
                for k in range(len(p)):
                    u=p[k]; w=p[(k+1)%len(p)]; nx+=(u[1]-w[1])*(u[2]+w[2]); ny+=(u[2]-w[2])*(u[0]+w[0]); nz+=(u[0]-w[0])*(u[1]+w[1])
                L=math.sqrt(nx*nx+ny*ny+nz*nz)
                if L<1e-9: bad+=1; print('degenerate',g.name); continue
                d=max(abs((q[0]-a[0])*nx+(q[1]-a[1])*ny+(q[2]-a[2])*nz)/L for q in p)
                if d>0.05: bad+=1; print('nonplanar',g.name,round(d,3))
    for c in g.children: chk(c)
chk(ROOT); print('non-planar/degenerate faces:',bad)
import pickle
def dump(g): return dict(name=g.name,soft=g.soft,geom=[dict(v=gi.v,f=gi.f) for gi in g.geom],children=[dump(c) for c in g.children])
pickle.dump(dict(root=dump(ROOT),mats=MATS),open('scene.pkl','wb'))
