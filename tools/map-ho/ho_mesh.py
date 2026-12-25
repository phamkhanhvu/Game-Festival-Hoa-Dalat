# Lưới mặt đất (tam giác hoá ràng buộc theo ranh các vùng), bó vỉa, kè hồ; ghi GLB nhiều mesh
import json, struct, math, numpy as np, shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from scipy import ndimage
from PIL import Image, ImageDraw
import triangle as tr
import ho_base as B
def lin(h,k=1.0):
    h=h.lstrip('#'); c=np.array([int(h[i:i+2],16) for i in (0,2,4)])/255.0
    return np.clip(np.where(c<=0.04045,c/12.92,((c+0.055)/1.055)**2.4)*k,0,1)
COLS=8; ROWS=8; INS=2.0/256
def tile_uv(tile,s,t,sub=None):
    c,r=tile
    if sub is not None: s=sub[0]+(sub[2]-sub[0])*s; t=sub[1]+(sub[3]-sub[1])*t
    s=INS+(1-2*INS)*s; t=INS+(1-2*INS)*t
    return (c+s)/COLS,(r+t)/ROWS
PLAIN=(3,0); STONE=(3,7)
GCOL={'carr':'#5b5e64','walk':'#c6beae','ped':'#cdc3b0','deck':'#8a6a48','park_k':'#74777c','flower':'#b8507f','sand':'#e2d3a2','dirt':'#b39876','play':'#d9c08a','pitch':'#5f9f47',
      'garden':'#6ea851','park':'#6aa24e','golf':'#79b356','forest':'#4a743b','grass':'#789e57','bank':'#689f4c','land':'#8a9a66','yard':'#b4ad9f','lvbase':'#7fa35a'}
GNOISE={'carr':0.05,'walk':0.05,'ped':0.05,'deck':0.06,'park_k':0.05}
OFF=lambda lab: 0.0 if lab in ('carr','park_k') else (-0.30 if lab=='lvbase' else 0.10)      # lvbase: nền dưới mô hình Quảng trường đặt vào, hạ thấp cho khuất dưới đế mô hình;                      # mọi mặt không phải mặt đường cao hơn mặt đường 10 cm (bó vỉa)
CH=(4,4)
WLEV=[]                                                # [(Polygon, mực nước)]: mực nước riêng cho vùng nước nằm gọn trong đa giác (bể dưới cầu Ông Đạo)
def chunk_of(x,z):
    i=np.clip(((np.asarray(x)-B.X0)/(B.X1-B.X0)*CH[0]).astype(int),0,CH[0]-1); j=np.clip(((np.asarray(z)-B.Z0)/(B.Z1-B.Z0)*CH[1]).astype(int),0,CH[1]-1); return j*CH[0]+i
class Buf:
    """gom tam giác phẳng có ô atlas (tường, kè, vật thể) theo từng ô bản đồ"""
    def __init__(s): s.P=[]; s.N=[]; s.UV=[]; s.C=[]
    def tri(s,p,uv,col,nh=None):
        p=np.asarray(p,float); n=np.cross(p[1]-p[0],p[2]-p[0]); L=np.linalg.norm(n)
        if L<1e-10: return
        n/=L; uv=list(uv); col=np.asarray(col,float)
        if nh is not None and np.dot(n,nh)<0:
            p=p[[0,2,1]]; uv=[uv[0],uv[2],uv[1]]; n=-n
            if col.ndim==2: col=col[[0,2,1]]
        for k in range(3): s.P.append(p[k]); s.N.append(n); s.UV.append(uv[k]); s.C.append(col if col.ndim==1 else col[k])
    def quad(s,p,tile=PLAIN,col=(1,1,1),nh=None,sub=None,st=None):
        st=st or [(0,1),(1,1),(1,0),(0,0)]; uv=[tile_uv(tile,a,b,sub) for a,b in st]; p=np.asarray(p,float)
        if nh is None: nh=np.cross(p[1]-p[0],p[2]-p[0])
        s.tri(p[[0,1,2]],[uv[0],uv[1],uv[2]],col,nh); s.tri(p[[0,2,3]],[uv[0],uv[2],uv[3]],col,nh)
    def box(s,c,ax,hx,hz,y0,y1,col=(1,1,1),tile=PLAIN,top=True,topcol=None,toptile=None):
        """hộp xoay: tâm c=(x,z), trục ax (đơn vị, trên mặt bằng), nửa kích thước hx (dọc ax), hz (vuông góc)"""
        c=np.asarray(c,float); ax=np.asarray(ax,float); az=np.array([-ax[1],ax[0]])
        def Pt(sx,sz,y): q=c+ax*hx*sx+az*hz*sz; return (q[0],y,q[1])
        for a,b,nd in (((-1,-1),(1,-1),-az),((1,-1),(1,1),ax),((1,1),(-1,1),az),((-1,1),(-1,-1),-ax)):
            s.quad([Pt(*a,y0),Pt(*b,y0),Pt(*b,y1),Pt(*a,y1)],tile,col,np.array([nd[0],0,nd[1]]))
        if top: s.quad([Pt(-1,1,y1),Pt(1,1,y1),Pt(1,-1,y1),Pt(-1,-1,y1)],toptile or tile,topcol if topcol is not None else col,np.array([0,1.0,0]))
    def prism(s,c,r0,r1,y0,y1,n=6,col=(1,1,1),tile=PLAIN,cap=True,rot=0.0,capcol=None):
        a=rot+np.arange(n+1)*2*np.pi/n; cs=np.cos(a); sn=np.sin(a)
        for k in range(n):
            p0=(c[0]+r0*cs[k],y0,c[1]+r0*sn[k]); p1=(c[0]+r0*cs[k+1],y0,c[1]+r0*sn[k+1]); p2=(c[0]+r1*cs[k+1],y1,c[1]+r1*sn[k+1]); p3=(c[0]+r1*cs[k],y1,c[1]+r1*sn[k])
            am=(a[k]+a[k+1])/2; nh=np.array([np.cos(am),0.3*np.sign(r0-r1),np.sin(am)])
            if r1<1e-6: s.tri([p0,p1,p2],[tile_uv(tile,0,1),tile_uv(tile,1,1),tile_uv(tile,.5,0)],col,nh)
            elif r0<1e-6: s.tri([p0,p2,p3],[tile_uv(tile,.5,1),tile_uv(tile,1,0),tile_uv(tile,0,0)],col,nh)
            else: s.quad([p0,p1,p2,p3],tile,col,nh)
        if cap and r1>1e-6:
            pts=[(c[0]+r1*cs[k],y1,c[1]+r1*sn[k]) for k in range(n)]
            for k in range(1,n-1): s.tri([pts[0],pts[k],pts[k+1]],[tile_uv(tile,.5,.5)]*3,capcol if capcol is not None else col,np.array([0,1.0,0]))
    def flat(s,pts2,y,col,tile=PLAIN,up=True):
        """mặt phẳng ngang từ đa giác (x,z) bất kỳ (lõm cũng được)"""
        pts2=np.asarray(pts2,float); n=len(pts2)
        T=tr.triangulate(dict(vertices=pts2,segments=np.array([[k,(k+1)%n] for k in range(n)])),'p'); g=shapely.Polygon(pts2).buffer(0)
        for t in T.get('triangles',[]):
            q=T['vertices'][t]; cx,cz=q.mean(0)
            if g.contains(Point(cx,cz)): s.tri([(a[0],y,a[1]) for a in q],[tile_uv(tile,.5,.5)]*3,col,np.array([0,1.0 if up else -1.0,0]))
    def arrays(s): return np.array(s.P).reshape(-1,3),np.array(s.N).reshape(-1,3),np.array(s.UV).reshape(-1,2),np.array(s.C).reshape(-1,3)
class SplitBuf(Buf):
    """nhận hình như Buf nhưng tách tam giác trắng (mọi kênh màu > 0,8) sang bộ đệm thứ hai (vật liệu atlas_lit)"""
    def __init__(s,main,lit): s.main=main; s.lit=lit
    def tri(s,p,uv,col,nh=None):
        c=np.asarray(col,float); (s.lit if c.min()>0.8 else s.main).tri(p,uv,col,nh)
def ground(Hl,R,noise):
    """R: [(nhãn, Polygon)] -> (lưới đất theo nhãn, Buf bó vỉa/kè, thông tin)"""
    polys=[g for _,g in R]; labs=[l for l,_ in R]
    lines=[]
    for g in polys:
        g2=shapely.segmentize(g,7.0); lines.append(LineString(g2.exterior.coords)); lines+=[LineString(r.coords) for r in g2.interiors]
    lw=unary_union(lines); vid={}; V=[]; S=set()
    def vi(p):
        k=(round(p[0],2),round(p[1],2)); i=vid.get(k)
        if i is None: i=vid[k]=len(V); V.append(k)
        return i
    for ls in (lw.geoms if hasattr(lw,'geoms') else [lw]):
        c=list(ls.coords)
        for a,b in zip(c,c[1:]):
            ia,ib=vi(a),vi(b)
            if ia!=ib: S.add((min(ia,ib),max(ia,ib)))
    S=np.array(sorted(S)); nb=len(V)
    # điểm trong: lưới 10 m gần đường/bờ hồ, 24 m ở xa; tránh sát ranh vùng, tránh mặt nước và nền nhà
    bm=Image.new('L',(B.NX,B.NZ),0); dr=ImageDraw.Draw(bm); Va=np.array(V)
    for a,b in S: dr.line([(Va[a,0]-B.X0,Va[a,1]-B.Z0),(Va[b,0]-B.X0,Va[b,1]-B.Z0)],fill=1)
    dbd=ndimage.distance_transform_edt(np.array(bm)==0)
    lr=Image.new('L',(B.NX,B.NZ),0)
    for k,(l,g) in enumerate(R): B.rast(g,1 if l in ('water','bld') else (2 if l in ('carr','walk','ped') else 3),lr)
    lr=np.array(lr); dnear=ndimage.distance_transform_edt(lr!=2)
    rng=np.random.default_rng(7); pts=[]
    for step,cond,dmin in ((10,lambda d:d<32,2.6),(24,lambda d:d>=32,4.5)):
        gx,gz=np.meshgrid(np.arange(B.X0+step/2,B.X1,step),np.arange(B.Z0+step/2,B.Z1,step)); gx=gx.ravel()+rng.uniform(-.28,.28,gx.size)*step; gz=gz.ravel()+rng.uniform(-.28,.28,gz.size)*step
        i=np.clip(np.round(gx-B.X0).astype(int),0,B.NX-1); j=np.clip(np.round(gz-B.Z0).astype(int),0,B.NZ-1)
        ok=cond(dnear[j,i])&(dbd[j,i]>=dmin)&(lr[j,i]>=2); pts.append(np.c_[gx[ok],gz[ok]])
    Vall=np.vstack([Va]+pts)
    T=tr.triangulate(dict(vertices=Vall,segments=S),'p'); TV=T['vertices']; TT=T['triangles']
    cen=TV[TT].mean(1); tree=shapely.STRtree(polys); pi,gi=tree.query(shapely.points(cen),predicate='within')
    tl=np.full(len(TT),-1); tl[pi]=gi
    miss=np.where(tl<0)[0]
    if len(miss):
        near=tree.nearest(shapely.points(cen[miss])); tl[miss]=near
    lab_of=np.array(labs,dtype=object)[tl]
    # mực nước từng vùng nước: hồ chính = 0; ao khác thấp hơn mép bờ thấp nhất 0,3 m
    wlev={}
    for k,(l,g) in enumerate(R):
        if l=='water':
            ov=[y_ for q_,y_ in WLEV if q_.buffer(0.5).contains(g)]
            if ov: wlev[k]=ov[0]
            elif g.intersects(B.LAKE.buffer(-1)): wlev[k]=0.0
            else:
                c=np.array(g.exterior.coords); wlev[k]=float(B.bil(Hl,c[:,0],c[:,1]).min())-0.3
    hv=B.bil(Hl,TV[:,0],TV[:,1]); nz=B.bil(noise,TV[:,0],TV[:,1])
    G={}                                               # nhóm vật liệu -> dict(P,N,C,I)
    def emit(name,tris,y_of,col_of):
        vmap={}; P=[]; C=[]; I=[]
        for t in tris:
            for v in TT[t]:
                key=(v,lab_of[t],y_of(t,v))
                if key not in vmap: vmap[key]=len(P); P.append((TV[v,0],key[2],TV[v,1])); C.append(col_of(t,v))
            I.append([vmap[(v,lab_of[t],y_of(t,v))] for v in TT[t]])
        P=np.array(P); I=np.array(I); n=np.cross(P[I[:,1]]-P[I[:,0]],P[I[:,2]]-P[I[:,0]]); flip=n[:,1]<0; I[flip]=I[flip][:,[0,2,1]]; n[flip]*=-1
        N=np.zeros_like(P); np.add.at(N,I[:,0],n); np.add.at(N,I[:,1],n); np.add.at(N,I[:,2],n); N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)
        G[name]=dict(P=P,N=N,C=np.array(C),I=I)
    land=[t for t in range(len(TT)) if lab_of[t] not in ('water','bld')]
    lc={l:lin(c) for l,c in GCOL.items()}
    def ycol(t,v):
        l=lab_of[t]; k=GNOISE.get(l,0.13); return tuple(np.clip(lc[l]*(1+k*nz[v]),0,1))
    emit('ground',land,lambda t,v: round(float(hv[v])+OFF(lab_of[t]),3),ycol)
    wat=[t for t in range(len(TT)) if lab_of[t]=='water']
    emit('water',wat,lambda t,v: round(wlev.get(tl[t],0.0),3),lambda t,v:(1,1,1))
    # cạnh chung giữa hai tam giác khác cao độ: bó vỉa (đường/lề) và kè (nước/đất)
    edges={}
    for t in range(len(TT)):
        a,b,c=TT[t]
        for u,v in ((a,b),(b,c),(c,a)): edges.setdefault((min(u,v),max(u,v)),[]).append(t)
    shore=[]; kb=Buf(); kerbc=lin('#d6d2c8'); stonec=lin('#b9b1a2'); woodc=lin('#7a5c3e'); nk=ns=0
    def yv(t,v):
        l=lab_of[t]
        return wlev.get(tl[t],0.0) if l=='water' else float(hv[v])+OFF(l)
    for (u,v),ts in edges.items():
        if len(ts)!=2: continue
        t1,t2=ts; l1,l2=lab_of[t1],lab_of[t2]
        if l1==l2 or 'bld' in (l1,l2): continue
        y1u,y1v,y2u,y2v=yv(t1,u),yv(t1,v),yv(t2,u),yv(t2,v)
        if abs(y1u-y2u)<0.02 and abs(y1v-y2v)<0.02: continue
        lo,hi=(t1,t2) if y1u+y1v<y2u+y2v else (t2,t1)             # mặt đứng quay về phía tam giác thấp
        cl=cen[lo]; mid=(TV[u]+TV[v])/2; nh=np.array([cl[0]-mid[0],0,cl[1]-mid[1]])
        pu,pv=TV[u],TV[v]
        if 'water' in (l1,l2):
            lh=lab_of[hi]; col=woodc if lh=='deck' else stonec; yb=yv(lo,u)-0.9
            shore.append((pu[0],pu[1],pv[0],pv[1],yv(hi,u),yv(hi,v),lh,nh[0],nh[2]))
            L=float(np.hypot(*(pv-pu))); m=max(1,int(round(L/3.2)))
            for q in range(m):
                a=pu+(pv-pu)*q/m; b=pu+(pv-pu)*(q+1)/m; ya=yv(hi,u)+(yv(hi,v)-yv(hi,u))*q/m; yb2=yv(hi,u)+(yv(hi,v)-yv(hi,u))*(q+1)/m
                kb.quad([(a[0],yb,a[1]),(b[0],yb,b[1]),(b[0],yb2,b[1]),(a[0],ya,a[1])],PLAIN if lh=='deck' else STONE,col,nh); ns+=1
        else:
            kb.quad([(pu[0],yv(lo,u),pu[1]),(pv[0],yv(lo,v),pv[1]),(pv[0],yv(hi,v),pv[1]),(pu[0],yv(hi,u),pu[1])],PLAIN,kerbc,nh); nk+=1
    info=dict(shore_edges=shore,nv=len(TV),nt=len(TT),land=len(land),water=len(wat),kerb=nk,shore=ns,wlev=wlev,TV=TV,TT=TT,lab=lab_of)
    return G,kb,info
def write_glb(path,meshes,jpeg):
    """meshes: [dict(name, mat, P, N, UV, C(n×3 tuyến tính), I)]; vật liệu: 0 atlas (có ảnh), 1 BASE_ground (màu đỉnh), 2 Water"""
    def pad4(b,c=b'\0'): return b+c*((4-len(b)%4)%4)
    bin_=b''; acc=[]; bvs=[]; ms=[]; nodes=[]
    for m in meshes:
        P=np.asarray(m['P'],float); mn=P.min(0); mx=P.max(0); ctr=(mn+mx)/2; sc=float(max(((mx-mn)/2).max(),1e-6))
        V=np.zeros(len(P),dtype=[('p','<i2',3),('pad','<i2'),('n','i1',3),('pad2','i1'),('uv','<u2',2),('c','u1',4)])
        V['p']=np.round((P-ctr)/sc*32767).astype(np.int16); V['n']=np.round(np.clip(m['N'],-1,1)*127).astype(np.int8); V['uv']=np.round(np.clip(m['UV'],0,1)*65535).astype(np.uint16)
        V['c']=np.concatenate([np.round(np.clip(m['C'],0,1)*255).astype(np.uint8),np.full((len(P),1),255,np.uint8)],1)
        raw=np.frombuffer(V.tobytes(),dtype=np.dtype((np.void,20))); uniq,inv=np.unique(raw,return_inverse=True)
        I2=inv.ravel()[np.asarray(m['I']).ravel()].astype('<u4'); Vq=np.frombuffer(uniq.tobytes(),dtype=V.dtype); nv=len(uniq)
        ib=I2.tobytes(); vb=uniq.tobytes(); o0=len(bin_); bin_+=pad4(ib); o1=len(bin_); bin_+=pad4(vb)
        b0=len(bvs); bvs+=[dict(buffer=0,byteOffset=o0,byteLength=len(ib),target=34963),dict(buffer=0,byteOffset=o1,byteLength=len(vb),byteStride=20,target=34962)]
        a0=len(acc)
        acc+=[dict(type='SCALAR',componentType=5125,count=int(len(I2)),bufferView=b0,byteOffset=0),
              dict(type='VEC3',componentType=5122,count=nv,max=[int(v) for v in Vq['p'].max(0)],min=[int(v) for v in Vq['p'].min(0)],normalized=True,bufferView=b0+1,byteOffset=0),
              dict(type='VEC3',componentType=5120,count=nv,normalized=True,bufferView=b0+1,byteOffset=8),
              dict(type='VEC2',componentType=5123,count=nv,normalized=True,bufferView=b0+1,byteOffset=12),
              dict(type='VEC4',componentType=5121,count=nv,normalized=True,bufferView=b0+1,byteOffset=16)]
        at=dict(POSITION=a0+1,NORMAL=a0+2,COLOR_0=a0+4)
        if m['mat'] in (0,3): at['TEXCOORD_0']=a0+3
        ms.append(dict(name=m['name'],primitives=[dict(attributes=at,mode=4,material=m['mat'],indices=a0)]))
        nodes.append(dict(name=m['name'],translation=[float(v) for v in ctr],scale=[sc,sc,sc],mesh=len(ms)-1))
    oi=len(bin_); bin_+=pad4(jpeg); bvs.append(dict(buffer=0,byteOffset=oi,byteLength=len(jpeg)))
    j=dict(asset=dict(generator='dalatevent-map-ho',version='2.0'),accessors=acc,bufferViews=bvs,
           samplers=[dict(magFilter=9729,minFilter=9987,wrapS=10497,wrapT=10497)],textures=[dict(source=0,sampler=0)],images=[dict(name='atlas',mimeType='image/jpeg',bufferView=len(bvs)-1)],
           buffers=[dict(byteLength=len(bin_))],
           materials=[dict(name='atlas',doubleSided=True,pbrMetallicRoughness=dict(roughnessFactor=0.9,metallicFactor=0,baseColorTexture=dict(index=0))),
                      dict(name='BASE_ground',doubleSided=False,pbrMetallicRoughness=dict(roughnessFactor=0.95,metallicFactor=0)),
                      dict(name='Water',doubleSided=False,alphaMode='BLEND',pbrMetallicRoughness=dict(baseColorFactor=[0.10,0.30,0.36,0.86],roughnessFactor=0.12,metallicFactor=0)),
                      # 'atlas_lit': như 'atlas' nhưng tự sáng nhẹ theo chính ô vân, cho công trình sơn trắng (Thủy Tạ) không bị xám ở mặt khuất nắng
                      dict(name='atlas_lit',doubleSided=True,emissiveFactor=[0.3,0.3,0.3],emissiveTexture=dict(index=0),pbrMetallicRoughness=dict(roughnessFactor=0.9,metallicFactor=0,baseColorTexture=dict(index=0)))],
           meshes=ms,nodes=nodes,scenes=[dict(name='Scene',nodes=list(range(len(nodes))))],scene=0,extensionsUsed=['KHR_mesh_quantization'],extensionsRequired=['KHR_mesh_quantization'])
    js=pad4(json.dumps(j,separators=(',',':')).encode(),b' '); total=12+8+len(js)+8+len(bin_)
    with open(path,'wb') as f:
        f.write(struct.pack('<III',0x46546C67,2,total)); f.write(struct.pack('<II',len(js),0x4E4F534A)); f.write(js); f.write(struct.pack('<II',len(bin_),0x004E4942)); f.write(bin_)
    return total
