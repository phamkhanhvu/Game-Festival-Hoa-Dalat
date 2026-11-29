# Dựng map 3 "Hồ Xuân Hương": ho.glb + world_ho.js.   Chạy: python3 gen_ho.py <thư mục ra>
import sys, os, io, json, math, base64, time, numpy as np, shapely
from collections import defaultdict
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union, polygonize
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFont
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import ho_base as B, ho_mesh as M, ho_build as U
from ho_mesh import lin, tile_uv, PLAIN
OUT=sys.argv[1] if len(sys.argv)>1 else HERE; T0=time.time()
def log(*a): print('[%5.1fs]'%(time.time()-T0),*a,flush=True)
rng=np.random.default_rng(2026)
# ---------- atlas: thay ba ô chữ của map Chợ bằng bảng tên quanh hồ ----------
FB='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def atlas_jpeg():
    im=Image.open(os.path.join(HERE,'atlas.jpg')).convert('RGB'); d=ImageDraw.Draw(im)
    def sign(tile,lines,bg,fg,sizes):
        x0,y0=tile[0]*256,tile[1]*256; d.rectangle([x0,y0,x0+255,y0+255],fill=bg); d.rectangle([x0+6,y0+6,x0+249,y0+249],outline=fg,width=3)
        H=sum(sizes)+14*(len(lines)-1); y=y0+128-H//2
        for t,s in zip(lines,sizes):
            f=ImageFont.truetype(FB,s); bb=d.textbbox((0,0),t,font=f); d.text((x0+128-(bb[2]-bb[0])//2-bb[0],y-bb[1]),t,font=f,fill=fg); y+=s+14
    sign((3,3),['NHÀ HÀNG','THỦY TẠ'],(250,248,242),(30,78,140),[34,52])
    sign((2,3),['THANH','THỦY'],(123,79,163),(255,255,255),[64,64])
    sign((4,4),['VƯỜN HOA','THÀNH PHỐ','ĐÀ LẠT'],(250,246,236),(178,40,60),[40,36,46])
    b=io.BytesIO(); im.save(b,'JPEG',quality=88); return b.getvalue()
# ---------- dữ liệu: quảng trường (đa giác "Go"), vị trí Thanh Thủy ----------
PLAZA=None
for b in list(B.D['buildings']):
    if b['name']=='Go': PLAZA=B.poly(b['p']); B.D['buildings'].remove(b); B.D['areas'].append(dict(t='z',name='Quảng trường Lâm Viên',p=b['p']))
LM={}
for b in list(B.D['buildings']):
    g=B.poly(b['p']); c=g.centroid
    if PLAZA is not None and PLAZA.buffer(5).contains(c) and g.area>250:
        LM['daquy' if g.area>900 else 'atiso']=(c.x,c.y,(g.area/math.pi)**0.5); B.D['buildings'].remove(b)
Hl,lake,dl,WL=B.build_height()
if PLAZA is not None:                                  # quảng trường: làm phẳng theo mặt thấp, hoà dần ra ngoài 14 m
    pm=B.rast(PLAZA); lev=float(np.percentile(Hl[pm],30)); dp=ndimage.distance_transform_edt(~pm); w=1-B.smooth(0,14,dp); Hl=w*lev+(1-w)*Hl
R=B.regions(Hl); log('vùng',len(R))
noise=np.clip(ndimage.gaussian_filter(rng.normal(size=(B.NZ,B.NX)),6)*9+ndimage.gaussian_filter(rng.normal(size=(B.NZ,B.NX)),1.2)*1.2,-1.6,1.6)
G,kb,info=M.ground(Hl,R,noise); TV,TT,labt=info['TV'],info['TT'],info['lab']; log('mặt đất',info['nv'],'đỉnh',info['nt'],'tam giác; bó vỉa',info['kerb'],'kè',info['shore'])
LABS=sorted(set(labt)); LID={l:i+1 for i,l in enumerate(LABS)}
lr=Image.new('L',(B.NX,B.NZ),0); dr=ImageDraw.Draw(lr)
for t in range(len(TT)): dr.polygon([(TV[v,0]-B.X0,TV[v,1]-B.Z0) for v in TT[t]],fill=LID[labt[t]])
LR=np.array(lr); isl=lambda *ls: np.isin(LR,[LID[l] for l in ls if l in LID])
def lab_at(x,z): i=int(round(x-B.X0)); j=int(round(z-B.Z0)); return LABS[LR[j,i]-1] if 0<=i<B.NX and 0<=j<B.NZ and LR[j,i] else ''
from matplotlib.tri import Triangulation, LinearTriInterpolator
_it=LinearTriInterpolator(Triangulation(TV[:,0],TV[:,1],TT),B.bil(Hl,TV[:,0],TV[:,1]))
_gx,_gz=np.meshgrid(B.X0+np.arange(B.NX,dtype=float),B.Z0+np.arange(B.NZ,dtype=float)); _hb=_it(_gx,_gz); HB=np.where(np.ma.getmaskarray(_hb),Hl,np.ma.filled(_hb,0.0)); del _gx,_gz,_hb
log('cao độ theo lưới tam giác: lệch so với mặt trơn tối đa %.2f m'%float(np.abs(HB-Hl)[LR>0].max()))
def hy(x,z,off=0.10): return float(B.bil(HB,[x],[z])[0])+off
bufs=defaultdict(M.Buf)
def buf(x,z): return bufs[int(M.chunk_of(x,z))]
SOL=[]                                                 # các đa giác đặc (chặn đi lại) dựng thêm ngoài nhà OSM
# ---------- nhà ----------
ob=U.osm_buildings(buf,Hl); log('nhà OSM',len(ob))
occ=isl('water','carr','walk','ped','bld','deck','park_k','flower','sand','pitch','garden','park','golf','forest','grass','play','dirt')
occ=ndimage.binary_dilation(occ,iterations=1)|ndimage.binary_dilation(isl('bld'),iterations=4)
free=unary_union([g for l,g in R if l=='land']).buffer(-0.5)
droad=ndimage.distance_transform_edt(~isl('carr')); dring=np.minimum(droad+np.where(dl<70,0,400),dl)          # gần đường ven hồ hoặc gần bờ
lots=U.infill(buf,Hl,dl,free,occ,dring); SOL+=[l['g'] for l in lots]; log('nhà lấp',len(lots))
# ---------- đường vòng hồ (tim đường) ----------
net=unary_union([r['ls'] for r in B.ROADS if r['c'] in 'pst' and not r['rb']]+[r['ls'] for r in B.ROADS if r['rb']])
faces=[f for f in polygonize(net) if f.intersection(B.LAKE).area>0.8*B.LAKE.area]
RING=min(faces,key=lambda f:f.area).exterior if faces else B.LAKE.buffer(22).exterior
log('vòng hồ dài %.0f m'%RING.length)
def ring_pt(s):
    p=np.array(RING.interpolate(s%RING.length).coords[0]); q=np.array(RING.interpolate((s+1.5)%RING.length).coords[0]); t=q-p; t/=max(np.hypot(*t),1e-9); n=np.array([-t[1],t[0]])
    if B.bil(dl,[p[0]+n[0]*6],[p[1]+n[1]*6])[0]>B.bil(dl,[p[0]-n[0]*6],[p[1]-n[1]*6])[0]: n=-n            # n hướng về phía hồ
    return p,t,n
trees=[]; lamps=[]; pines=[]; flowers=defaultdict(list); FK=['dot_pink','dot_yellow','dot_violet','dot_red','dot_white','dot_orange']
grassy=('bank','park','garden','grass','land','golf')
def march(p,n,labs,maxd=16.0,d0=0.0):
    """đi từ p theo hướng n, trả về (d vào, d ra) của dải nhãn đầu tiên thuộc labs"""
    d=d0; din=None
    while d<=maxd:
        l=lab_at(p[0]+n[0]*d,p[1]+n[1]*d)
        if din is None and l in labs: din=d
        elif din is not None and l not in labs: return din,d
        d+=0.5
    return (din,maxd) if din is not None else None
def add_lamp(q):
    lamps.append(dict(x=round(float(q[0]),1),z=round(float(q[1]),1),y=round(hy(*q),2)))
def add_tree(q,k,s_):
    trees.append(dict(x=round(q[0],1),z=round(q[1],1),y=round(hy(*q),2),a=round(rng.uniform(0,6.28),2),k=k,s=round(s_,2)))
for i_,s in enumerate(np.arange(0,RING.length,8.0)):
    p,t,n=ring_pt(s)
    for sg in (1,-1):                                  # sg=1: phía hồ
        m_=march(p,n*sg,('walk',))
        if m_ is None: continue
        din,dout=m_; q_in=p+n*sg*(din+0.7); q_out=p+n*sg*(dout-0.8)
        if i_%4==(0 if sg>0 else 2) and dout-din>=1.4: add_lamp(q_in)
        if sg>0 and i_%6==3 and dout-din>=2.4: U.bench(buf(*q_out),q_out[0],q_out[1],hy(*q_out),t)
        g_=march(p,n*sg,grassy,maxd=dout+8.0,d0=dout)
        if g_ is not None and g_[1]-g_[0]>=2.5 and i_%2==(0 if sg>0 else 1) and (sg>0 or i_%4==1):
            q=p+n*sg*(g_[0]+1.6+rng.uniform(0,0.5))
            if B.bil(dl,[q[0]],[q[1]])[0]>2.0: add_tree(q,'sakura' if (i_//2)%5 else 'jacaranda',rng.uniform(4.6,6.2))
log('đèn',len(lamps),'cây hoa',len(trees))
# vạch tim đường (đường chính) và vạch qua đường trên vòng hồ
nm=0
for r in B.ROADS:
    if r['c'] not in 'pst' or r['rb']: continue
    L=r['ls'].length
    for s in np.arange(4,L-7,9.0):
        a=r['ls'].interpolate(s).coords[0]; c=r['ls'].interpolate(s+3).coords[0]; U.marking(buf(*a),a,c,(hy(*a,0.025),hy(*c,0.025))); nm+=1
for s in np.arange(60,RING.length,420.0):
    p,t,n=ring_pt(s)
    for k in range(-5,6):
        a=p+n*k*1.05-t*1.6; c=p+n*k*1.05+t*1.6
        if lab_at(*a)=='carr' and lab_at(*c)=='carr': U.marking(buf(*a),a,c,(hy(*a,0.03),hy(*c,0.03)),w=0.5)
# lan can dọc các cạnh đường/lề/cầu giáp nước
npar=0
for x0,z0,x1,z1,yu,yv,lh,nx_,nz_ in info['shore_edges']:
    if lh in ('walk','ped','carr','deck'): U.parapet(buf(x0,z0),(x0,z0),(x1,z1),yu,yv,(nx_,nz_)); npar+=1
log('vạch',nm,'lan can',npar)
# ---------- điểm mốc ----------
def shore_dir(x,z):
    gx=B.bil(dl,[x+4],[z])[0]-B.bil(dl,[x-4],[z])[0]; gz=B.bil(dl,[x],[z+4])[0]-B.bil(dl,[x],[z-4])[0]; v=np.array([gx,gz]); return v/max(np.hypot(*v),1e-9)      # hướng rời xa hồ
def nearest_shore(x,z):
    q=B.LAKE.exterior.interpolate(B.LAKE.exterior.project(Point(x,z))); return np.array(q.coords[0])
CHK=[]; CHKREQ=[]
def chk(id_,name,desc,x,z): CHKREQ.append(('h_'+id_,name,desc,float(x),float(z)))
tt=[p for p in B.D['pois'] if p['name']=='Nhà hàng Thủy Tạ']; tx,tz=(tt[0]['x'],tt[0]['z']) if tt else (-356.5,553.0)
DECKS=[]                                               # (đa giác, cao độ): sàn/cầu đi được dựng thêm trên mặt nước
ISL=[Polygon(i) for i in B.D['islands']]; ti=min(ISL,key=lambda g:g.distance(Point(tx,tz)))
from shapely.ops import nearest_points
c=np.array([tx-1.0,tz-1.5]); ax=np.array([1.0,0.0]); out=np.array([0.0,1.0])
SOL.append(U.thuy_ta(buf(*c),c[0],c[1],ax,1.45))
ic=np.array(ti.centroid.coords[0]); s0=np.array([c[0],c[1]+8.5]); tfront=np.array([c[0],c[1]+13.0])
pa,pb=nearest_points(ti,B.LAKE.exterior); pa=np.array(pa.coords[0]); pb=np.array(pb.coords[0]); bd=(pb-pa)/max(np.hypot(*(pb-pa)),1e-9); bn=np.array([-bd[1],bd[0]])
qa=pa-bd*3.0; qb=pb+bd*3.0; BL=float(np.hypot(*(qb-qa)))
DECKS.append((Polygon([qa-bn*2.6,qb-bn*2.6,qb+bn*2.6,qa+bn*2.6]),1.42))
bb_=buf(*pa); bb_.box((qa+qb)/2,bd,BL/2,2.8,1.12,1.42,lin('#8a6a48'))
for k in range(int(BL//3)+1):
    q=qa+bd*min(k*3.0,BL)
    for sg in (-1,1): bb_.box(q+bn*sg*2.7,bd,0.07,0.07,1.42,2.45,lin('#f4efe4'),top=False)
    if k%2==0:
        for sg in (-1,1): bb_.prism(q+bn*sg*2.3,0.16,0.16,-1.2,1.12,5,lin('#6d5238'),cap=False)
for sg in (-1,1): bb_.box((qa+qb)/2+bn*sg*2.7,bd,BL/2,0.05,2.35,2.45,lin('#f4efe4'))
chk('thuyta','Nhà hàng Thủy Tạ','Ngôi nhà trắng vươn ra mặt hồ, có từ thời Pháp với tên La Grenouillère; chỗ ngắm hồ quen thuộc của Đà Lạt.',*tfront)
s1=nearest_shore(-638,354); o1=shore_dir(*(s1+shore_dir(*s1)*3)); c1=s1+o1*2.0; a1=np.array([-o1[1],o1[0]])
SOL.append(U.thanh_thuy(buf(*c1),c1[0],c1[1],a1,hy(*(s1+o1*6))+0.05)); chk('thanhthuy','Nhà hàng Thanh Thủy','Quán bên bờ tây hồ, nổi bật với tông tím, hiên gỗ nhìn thẳng ra mặt nước.',*(s1+o1*14))
if PLAZA is not None:
    mr=PLAZA.minimum_rotated_rectangle; pc=np.array(PLAZA.centroid.coords[0]); q=np.array(mr.exterior.coords); e0=q[1]-q[0]; e1=q[2]-q[1]; u=e0 if np.hypot(*e0)>np.hypot(*e1) else e1; u/=np.hypot(*u)
    py=hy(*pc)
    if 'daquy' in LM: x_,z_,r_=LM['daquy']; SOL.append(U.da_quy(buf(x_,z_),x_,z_,py,R=min(r_/0.8,24.0)))
    if 'atiso' in LM: x_,z_,r_=LM['atiso']; SOL.append(U.atiso(buf(x_,z_),x_,z_,py,R=min(r_,11.0)))
    for key,fk in (('daquy','dot_yellow'),('atiso','dot_violet')):
        if key in LM:
            x_,z_,r_=LM[key]; rr=min(r_/0.8,24.0)*0.86+1.4 if key=='daquy' else min(r_,11.0)+1.4
            for a_ in np.arange(0,6.283,0.62/rr):
                for dr_ in (0,0.7): flowers[fk if dr_==0 else 'dot_white'].append([round(x_+(rr+dr_)*math.cos(a_),2),round(py,2),round(z_+(rr+dr_)*math.sin(a_),2),round(rng.uniform(0,6.28),2),round(rng.uniform(0.5,0.66),2)])
    pe=PLAZA.buffer(-2.5).exterior
    for s_ in np.arange(0,pe.length,24.0):
        q=np.array(pe.interpolate(s_).coords[0])
        if lab_at(*q)=='ped': add_lamp(q)
    chk('quangtruong','Quảng trường Lâm Viên','Quảng trường trung tâm nhìn ra hồ, có hai công trình Hoa Dã Quỳ và Nụ Atiso.',*(pc-u*45))
vh=[p for p in B.D['pois'] if 'Vườn hoa thành phố' in p['name']]
if vh:
    gx_,gz_=vh[0]['x'],vh[0]['z']; best=None
    for r_ in B.ROADS:
        if r_['c'] in 'pst':
            d_=r_['ls'].distance(Point(gx_,gz_))
            if best is None or d_<best[0]: best=(d_,r_)
    pr=np.array(best[1]['ls'].interpolate(best[1]['ls'].project(Point(gx_,gz_))).coords[0]); v=np.array([gx_,gz_])-pr; v/=max(np.hypot(*v),1e-9); gp=pr+v*(B.RW[best[1]['c']]/2+B.SW[best[1]['c']]+2.5)
    U.gate(buf(*gp),gp[0],gp[1],np.array([-v[1],v[0]]),hy(*gp)); chk('vuonhoa','Vườn hoa thành phố','Vườn hoa ở cuối hồ phía đông bắc, trưng bày hoa quanh năm và là nơi tổ chức Festival Hoa.',*(gp-v*2))
for isl_ in B.D['islands']:
    g=Polygon(isl_); c2=np.array(g.centroid.coords[0])
    if g.area>1500 and g is not None and Point(*c2).distance(Point(tx,tz))>120: U.gazebo(buf(*c2),c2[0],c2[1],hy(*c2)); SOL.append(Point(*c2).buffer(1.2)); chk('dao','Đảo nhỏ','Hòn đảo nhỏ ở nhánh hồ phía đông bắc, có cầu nhỏ nối vào bờ.',c2[0]+5,c2[1]+5)
# bùng binh: bồn hoa giữa đảo
for r in B.ROADS:
    if r['rb'] and r['ls'].is_ring or (r['rb'] and r['ls'].length>30):
        c3=np.array(Polygon(r['ls'].coords).centroid.coords[0]) if len(r['ls'].coords)>3 else None
        if c3 is None: continue
        rad=max(2.0,Polygon(r['ls'].coords).area**0.5/1.9-B.RW[r['c']]/2-0.8)
        for k in range(int(rad*rad*2.2)):
            a=rng.uniform(0,6.28); rr=rad*math.sqrt(rng.random()); q=(c3[0]+rr*math.cos(a),c3[1]+rr*math.sin(a))
            if lab_at(*q) not in ('carr','walk',''): flowers[FK[int(rr/rad*2.99+k%2)%6]].append([round(q[0],2),round(hy(*q),2),round(q[1],2),round(rng.uniform(0,6.28),2),round(rng.uniform(0.45,0.62),2)])
        add_lamp(c3)
nrail=0
for r in B.ROADS:
    if r['c']=='s' and not r['rb'] and r['ls'].within(box(-840,538,-742,628)):
        L=r['ls'].length
        for sg in (-1,1):
            prev=None
            for s_ in np.arange(0,L+0.01,2.5):
                p=np.array(r['ls'].interpolate(min(s_,L)).coords[0]); q=np.array(r['ls'].interpolate(min(s_+0.5,L)).coords[0]); t=q-p
                if np.hypot(*t)<1e-6: q=np.array(r['ls'].interpolate(max(s_-0.5,0)).coords[0]); t=p-q
                t/=np.hypot(*t); n=np.array([-t[1],t[0]])*sg; m_=march(p,n,('walk',),maxd=14.0); e=None if m_ is None else p+n*(m_[1]-0.45)
                if prev is not None and e is not None and np.hypot(*(e-prev))<4.5: U.parapet(buf(*e),prev,e,hy(*prev),hy(*e),n,h=1.0); nrail+=1
                prev=e
log('lan can cầu Ông Đạo',nrail)
chk('ongdao','Cầu Ông Đạo','Cây cầu kiêm đập giữ nước tạo nên hồ Xuân Hương, nối khu Chợ Đà Lạt với đường quanh hồ.',-779,571)
chk('doicu','Đồi Cù','Đồi cỏ thoai thoải bên bờ bắc hồ, nay là sân golf Đà Lạt.',-60,330)
chk('yersin','Công viên Yersin','Công viên bên bờ nam hồ, mang tên bác sĩ Alexandre Yersin.',215,640)
# thiên nga đạp nước quanh các cầu tàu và hai nhà hàng
ns=0
for a in B.D['areas']:
    if a['t']=='e':
        e=np.array(a['p']); tip=e[np.argmin([B.bil(dl,[q[0]],[q[1]])[0] if not B.LAKE.contains(Point(*q)) else -B.LAKE.exterior.distance(Point(*q)) for q in e])]
        for k in range(7):
            q=tip+np.array([math.cos(k*0.9),math.sin(k*0.9)])*rng.uniform(5,11)
            if B.LAKE.contains(Point(*q).buffer(2.5)): U.swan(buf(*q),q[0],q[1],rng.uniform(0,6.28)); SOL.append(Point(*q).buffer(1.6)); ns+=1
for cx_,cz_ in ((c-out*17),(c1-o1*24)):
    for k in range(6):
        q=np.array([cx_,cz_])+np.array([math.cos(k*1.05),math.sin(k*1.05)])*rng.uniform(4,12)
        if B.LAKE.contains(Point(*q).buffer(2.5)): U.swan(buf(*q),q[0],q[1],rng.uniform(0,6.28)); ns+=1
log('điểm mốc xong; thiên nga',ns)
# ---------- bồn hoa ----------
fm=isl('flower')&~ndimage.binary_dilation(isl('carr'),iterations=1)
dped=ndimage.distance_transform_edt(~isl('ped','walk'))
gm=isl('garden')&(dped>1.2)&(dped<4.0)
for mask,dens in ((fm,1/5.0),(gm,1/26.0)):
    jj,ii=np.where(mask); n=min(int(len(jj)*dens),2600)
    if n>0:
        k=rng.choice(len(jj),n,replace=False)
        for j,i in zip(jj[k],ii[k]):
            x=B.X0+i+rng.uniform(-.5,.5); z=B.Z0+j+rng.uniform(-.5,.5); fk=FK[int((x//9+z//7))%6]
            flowers[fk].append([round(x,2),round(hy(x,z),2),round(z,2),round(rng.uniform(0,6.28),2),round(rng.uniform(0.42,0.6),2)])
log('hoa',{k:len(v) for k,v in flowers.items()})
# ---------- thông ----------
def scatter(mask,per_m2,smin=7,smax=13):
    jj,ii=np.where(mask); n=int(len(jj)*per_m2)
    if n<=0: return
    k=rng.choice(len(jj),n,replace=False)
    for j,i in zip(jj[k],ii[k]):
        x=B.X0+i+rng.uniform(-.4,.4); z=B.Z0+j+rng.uniform(-.4,.4); pines.append((round(x,1),round(z,1),round(hy(x,z,0.0),1),round(rng.uniform(smin,smax),1)))
dedge=ndimage.distance_transform_edt(isl('golf'))
clear=(droad>7)&(dl>6)&~ndimage.binary_dilation(isl('sand','water','bld','ped','deck','walk','carr'),iterations=3)
clear[:4]=clear[-4:]=False; clear[:,:4]=clear[:,-4:]=False
scatter(isl('forest')&clear,1/70,9,15); scatter(isl('golf')&(dedge<22)&clear,1/200,9,14); scatter(isl('golf')&(dedge>=22)&clear,1/2600,8,13)
scatter(isl('park','garden')&clear,1/330,7,12); scatter(isl('bank')&clear&(dl>9),1/420,7,11); scatter(isl('land')&clear&(droad>26)&~occ,1/520,8,13); scatter(isl('grass')&clear,1/300,7,11)
npin=len(pines)
# ---------- lưới đi lại ----------
tall=isl('bld')
sm=Image.new('L',(B.NX,B.NZ),0)
for g in SOL+[o['g'] for o in ob]:
    if g.geom_type=='Polygon' and not g.is_empty: B.rast(g,1,sm)
tall|=np.array(sm)>0
blk=isl('water')|(LR==0)|tall
for x,z,y,s_ in pines: blk[int(round(z-B.Z0)),int(round(x-B.X0))]=True          # gốc thông: chặn một ô
blk[:2]=blk[-2:]=True; blk[:,:2]=blk[:,-2:]=True
hw_=HB+np.where(isl('carr','park_k'),0.0,0.10); hw_=np.where(isl('deck'),np.maximum(hw_,1.35),hw_)
for g_,y_ in DECKS: m_=B.rast(g_)&isl('water'); hw_=np.where(m_,y_,hw_); blk[m_]=False
# điểm xuất phát: vỉa hè ven hồ gần chân cầu ra đảo Thủy Tạ
sp=None
for r_ in range(6,80):
    for a in np.linspace(0,6.28,24,endpoint=False):
        q=(qb[0]+r_*math.cos(a),qb[1]+r_*math.sin(a)); i=int(round(q[0]-B.X0)); j=int(round(q[1]-B.Z0))
        if lab_at(*q)=='walk' and not blk[j-1:j+2,i-1:i+2].any(): sp=q; break
    if sp: break
# kiểm tra đi tới được (bậc tối đa 0,52 m giữa hai ô kề nhau, như trong game)
hc=np.round(hw_*100).astype(np.int32); okm=~blk; si,sj=int(round(sp[0]-B.X0)),int(round(sp[1]-B.Z0))
def reach_from(okm,hc,sj,si):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    idx=np.arange(okm.size).reshape(okm.shape); E=[]
    for sl_a,sl_b in (((slice(None),slice(0,-1)),(slice(None),slice(1,None))),((slice(0,-1),slice(None)),(slice(1,None),slice(None)))):
        m=okm[sl_a]&okm[sl_b]&(np.abs(hc[sl_a]-hc[sl_b])<=52); E.append((idx[sl_a][m],idx[sl_b][m]))
    r=np.concatenate([e[0] for e in E]); c=np.concatenate([e[1] for e in E])
    n,lab=connected_components(coo_matrix((np.ones(len(r),np.int8),(r,c)),shape=(okm.size,okm.size)),directed=False)
    return (lab==lab[idx[sj,si]]).reshape(okm.shape)&okm
# cao độ lưu thưa 2 m: ô bị chặn lấy cao độ ô đi được gần nhất để nội suy không kéo mép đường, mép cầu xuống đáy hồ
_,(nj,ni)=ndimage.distance_transform_edt(blk,return_indices=True); hfill=hw_[nj,ni]
h2=np.round(hfill[::2,::2]*100).astype('<i2')
def up2(a,nz,nx):                                       # đúng phép nội suy mà game dùng khi nạp
    a=a.astype(np.float64); fj=np.arange(nz)/2; fi=np.arange(nx)/2; j0=np.minimum(a.shape[0]-1,fj.astype(int)); j1=np.minimum(a.shape[0]-1,j0+1); i0=np.minimum(a.shape[1]-1,fi.astype(int)); i1=np.minimum(a.shape[1]-1,i0+1)
    v=(fj-j0)[:,None]; u=(fi-i0)[None,:]; return np.round((a[j0][:,i0]*(1-u)+a[j0][:,i1]*u)*(1-v)+(a[j1][:,i0]*(1-u)+a[j1][:,i1]*u)*v).astype(np.int32)
hg=up2(h2,B.NZ,B.NX)                                    # cao độ game thấy (cm)
reach=reach_from(okm,hg,sj,si)
err=np.abs(hg/100.0-hw_)[reach]
ringok=np.mean([reach[int(round(p_[1]-B.Z0)),int(round(p_[0]-B.X0))] for p_ in (ring_pt(s)[0]+ring_pt(s)[2]*8.5 for s in np.arange(0,RING.length,10))])
log('thông %d; đi tới được %.1f%% ô không chặn; vỉa hè ven hồ tới được %.1f%%; lệch cao độ lưới/mặt đất: trung bình %.3f, 99%% < %.2f, tối đa %.2f m'%(npin,100*reach.sum()/okm.sum(),100*ringok,err.mean(),np.percentile(err,99),err.max()))
def rle(mask):
    f=mask.ravel().astype(np.int8); ch=np.flatnonzero(np.diff(f))+1; runs=np.diff(np.r_[0,ch,len(f)]); return ('1' if f[0] else '0')+','.join(str(int(v)) for v in runs)
def gy(x,z): return round(float(hg[int(round(z-B.Z0)),int(round(x-B.X0))])/100.0,2)
# ---------- tuyến xe: hai chiều quanh hồ ----------
routes=[]
for sgn,cars,motos in ((1,5,12),(-1,5,12)):
    pts=[]
    for s in (np.arange(0,RING.length,14.0) if sgn>0 else np.arange(RING.length,0,-14.0)):
        p,t,n=ring_pt(s); q=p+n*sgn*2.7; pts.append([round(q[0],1),round(q[1],1),round(hy(q[0],q[1],0.0),2)])
    routes.append(dict(loop=True,cars=cars,motos=motos,speed=9,pts=pts))
# ---------- khu sự kiện trên quảng trường, quầy ở các điểm mốc ----------
TAKEN=[]                                               # chỗ đã đặt (điểm check-in, quầy, cổng...): cách nhau ít nhất 10 m
def open_spot(x,z,labs=('ped','walk'),half=2,rmax=70,gap=10.0):
    for r_ in range(0,rmax):
        for a in np.linspace(0,6.28,20,endpoint=False):
            q=(x+r_*math.cos(a),z+r_*math.sin(a)); i=int(round(q[0]-B.X0)); j=int(round(q[1]-B.Z0))
            if half+2<i<B.NX-half-2 and half+2<j<B.NZ-half-2 and lab_at(*q) in labs and reach[j-half:j+half+1,i-half:i+half+1].all() and np.ptp(hg[j-half:j+half+1,i-half:i+half+1])<=25 and all(math.hypot(q[0]-t[0],q[1]-t[1])>=gap for t in TAKEN): TAKEN.append(q); return q
    print('!! không tìm được chỗ trống quanh',x,z); return (x,z)
def P3(q,**k): d=dict(x=round(float(q[0]),1),z=round(float(q[1]),1)); d['y']=gy(d['x'],d['z']); d.update(k); return d
W={}
CKL=('walk','ped','deck','bank','park','garden','grass','golf','land'); TAKEN.append(sp)
for id_,name,desc,x,z in CHKREQ: q=open_spot(x,z,CKL,half=3,rmax=160); CHK.append(dict(x=round(float(q[0]),1),z=round(float(q[1]),1),y=0.0,id=id_,name=name,desc=desc))
W['spawn']=P3(sp); pq=open_spot(sp[0]+13,sp[1],half=3); W['portal']=P3(pq)
if PLAZA is not None:
    cx_=-68.0; stg=(cx_,686.0)
    W['stage']=dict(x=stg[0],z=stg[1],y=gy(*stg),w=12,d=5,rot=0.0)
    W['audience']=[P3((stg[0]+dx,stg[1]+6.5+dz)) for dx,dz in ((-6,0),(-3.5,1),(-1,0.3),(1.5,1.2),(4,0.2),(6.5,1),(-4.5,3),(-1.5,3.4),(2,3.2),(5,3.6))]
    W['booths']=[P3((cx_+(k%6-2.5)*8.6,706.0 if k<6 else 722.0),face=(1 if k<6 else -1)) for k in range(12)]
    TAKEN+= [(b_['x'],b_['z']) for b_ in W['booths']]+[(stg[0]+dx,stg[1]+dz) for dx in (-6,0,6) for dz in (0,7)]
    for b_ in W['booths']+[W['stage']]:
        i=int(round(b_['x']-B.X0)); j=int(round(b_['z']-B.Z0))
        if not (reach[j-3:j+4,i-4:i+5].all() and lab_at(b_['x'],b_['z'])=='ped'): print('!! gian/sân khấu không nằm gọn trên quảng trường',b_)
else: W['audience']=[]; W['booths']=[]
vg=[c_ for c_ in CHK if c_['id']=='h_vuonhoa']
wide=('ped','walk','bank','park','grass','land')
stall=[('h_bap',(sp[0]-16,sp[1]),wide),('h_vit',(qb[0]-34,qb[1]+7),wide),('h_sua',(-20.0,678.0),('ped',)),('h_cafe',s1+o1*20,wide),('h_xedap',(-776,566),wide),('h_hong',(vg[0]['x']+10,vg[0]['z']+8) if vg else (sp[0]+40,sp[1]),wide)]
W['stalls']={k:P3(open_spot(q[0],q[1],labs,half=4)) for k,q,labs in stall}
W['balloon']=P3(open_spot(sp[0]+5,sp[1]+4)); W['man']=P3(open_spot(sp[0]-6,sp[1]+3)); W['gate']=P3(open_spot(-68,676,('ped',)))
W.update(kiosks=[],checkins=CHK,routes=routes,doors=[],lanes=[],roadY=0,explore=dict(x=-9999.0,z=-9999.0,y=0.0),stamps=[W['spawn']]*8,lamps=lamps,pots=[],trees=trees,utrees=[],flowers={k:flowers.get(k,[]) for k in FK},flags=[],map_name='ho')
for c_ in CHK: c_['y']=gy(c_['x'],c_['z'])
for l_ in lamps: l_['y']=gy(l_['x'],l_['z'])
# ---------- dải đất nối ra xa ngoài mép bản đồ (cho đường chân trời), có thông ----------
AP=1500.0; ab=M.Buf(); acol=lin('#6f9a58'); bx=[]
for t_ in np.arange(B.X0,B.X1,20.0): bx.append((t_,B.Z0,0,-1))
for t_ in np.arange(B.Z0,B.Z1,20.0): bx.append((B.X1,t_,1,0))
for t_ in np.arange(B.X1,B.X0,-20.0): bx.append((t_,B.Z1,0,1))
for t_ in np.arange(B.Z1,B.Z0,-20.0): bx.append((B.X0,t_,-1,0))
def outp(x,z):
    ox=B.X0-AP if x<=B.X0 else (B.X1+AP if x>=B.X1 else x); oz=B.Z0-AP if z<=B.Z0 else (B.Z1+AP if z>=B.Z1 else z)
    return ox,oz
def by(x,z): return max(float(B.bil(HB,[min(max(x,B.X0),B.X1)],[min(max(z,B.Z0),B.Z1)])[0])+0.10,0.6)
def upquad(pts):                                        # mặt phẳng nằm: bảo đảm quay mặt lên trời (vật liệu mặt đất chỉ vẽ một mặt)
    a,b_,c=np.array(pts[0]),np.array(pts[1]),np.array(pts[2]); n=np.cross(b_-a,c-a)
    ab.quad(pts if n[1]>0 else pts[::-1],PLAIN,acol,np.array([0,1.0,0]))
for k_ in range(len(bx)):
    x0_,z0_,nx_,nz_=bx[k_]; x1_,z1_=bx[(k_+1)%len(bx)][:2]; ya=by(x0_,z0_); yb=by(x1_,z1_)
    oa=(x0_+nx_*AP,z0_+nz_*AP); ob_=(x1_+nx_*AP,z1_+nz_*AP)
    if bx[(k_+1)%len(bx)][2:]!=(nx_,nz_):                                       # góc: thêm tam giác góc
        nx2,nz2=bx[(k_+1)%len(bx)][2:]; oc=(x1_+nx2*AP,z1_+nz2*AP); od_=(x1_+(nx_+nx2)*AP,z1_+(nz_+nz2)*AP); ob_=(x1_+nx_*AP,z1_+nz_*AP)
        upquad([(x1_,yb,z1_),(ob_[0],yb,ob_[1]),(od_[0],yb,od_[1]),(oc[0],yb,oc[1])])
    upquad([(x0_,ya,z0_),(x1_,yb,z1_),(ob_[0],yb,ob_[1]),(oa[0],ya,oa[1])])
    for q_ in range(5):                                                            # thông trên dải ngoài, thưa dần
        d_=rng.uniform(6,420); f_=rng.random(); x=x0_+(x1_-x0_)*f_+nx_*d_; z=z0_+(z1_-z0_)*f_+nz_*d_
        if rng.random()<0.75: pines.append((round(x,1),round(z,1),round(ya+(yb-ya)*f_-0.1,1),round(rng.uniform(9,15),1)))
# tên đường (cho bản đồ toàn cảnh): mỗi tên một nhãn đặt giữa đoạn dài nhất, lấy các đường có tổng chiều dài lớn nhất
from collections import defaultdict as _dd
sl=_dd(lambda:[0.0,None,0.0])
for r in B.ROADS:
    if r['name'] and r['c'] in 'pstr' and not r['rb']:
        e=sl[r['name']]; L=r['ls'].length; e[0]+=L
        if L>e[2]: e[2]=L; e[1]=r['ls'].interpolate(L/2).coords[0]
W['streets']=[dict(n=k,x=round(v[1][0]),z=round(v[1][1])) for k,v in sorted(sl.items(),key=lambda t:-t[1][0])[:16] if v[0]>=180]
log('tên đường',[d_['n'] for d_ in W['streets']])
W['pines']=[v for p_ in pines for v in p_]
W.update(nx=B.NX,nz=B.NZ,x0=B.X0,z0=B.Z0,step=1.0,h2=base64.b64encode(h2.tobytes()).decode(),h2nx=int(h2.shape[1]),h2nz=int(h2.shape[0]),blk=rle(blk),bld=rle(tall))
# bản đồ nhỏ (2 m một điểm ảnh, bảng màu)
MC={'water':(86,150,214),'carr':(124,126,132),'walk':(214,206,190),'ped':(226,216,196),'deck':(150,118,84),'park_k':(150,152,158),'sand':(232,218,170),'golf':(146,198,108),'forest':(84,134,74),'bld':(196,150,120),'flower':(232,150,186),'bank':(122,174,98),'park':(126,182,104),'garden':(150,196,112)}
mini=np.zeros((B.NZ,B.NX,3),np.uint8)+np.array([134,176,104],np.uint8)
for l,cc in MC.items():
    if l in LID: mini[LR==LID[l]]=cc
mini[np.array(sm)>0]=(196,150,120)
mi=Image.fromarray(mini).resize((B.NX//2,B.NZ//2),Image.BOX).quantize(32,method=Image.MEDIANCUT,dither=Image.NONE); bb=io.BytesIO(); mi.save(bb,'PNG',optimize=True); W['map']='data:image/png;base64,'+base64.b64encode(bb.getvalue()).decode()
open(os.path.join(OUT,'world_ho.js'),'w',encoding='utf-8').write('window.WORLD='+json.dumps(W,ensure_ascii=False,separators=(',',':'))+';')
mi.convert('RGB').save('/tmp/ho_mini.png')
# ---------- GLB ----------
uv0=tile_uv(PLAIN,.5,.5); meshes=[]; g=G['ground']; cen=g['P'][g['I']].mean(1); ch=M.chunk_of(cen[:,0],cen[:,2])
for c_ in np.unique(ch):
    I=g['I'][ch==c_]; uq,inv=np.unique(I,return_inverse=True); meshes.append(dict(name=f'ground_{c_}',mat=1,P=g['P'][uq],N=g['N'][uq],UV=np.tile(uv0,(len(uq),1)),C=g['C'][uq],I=inv.reshape(-1,3)))
aP,aN,aU,aC=ab.arrays(); meshes.append(dict(name='ground_apron',mat=1,P=aP,N=aN,UV=aU,C=aC,I=np.arange(len(aP)).reshape(-1,3)))
w=G['water']; meshes.append(dict(name='Water',mat=2,P=w['P'],N=w['N'],UV=np.tile(uv0,(len(w['P']),1)),C=w['C'],I=w['I']))
P,N,UV,C=kb.arrays(); kc=M.chunk_of(P.reshape(-1,3,3).mean(1)[:,0],P.reshape(-1,3,3).mean(1)[:,2]); ntri=0
for c_ in sorted(set(kc.tolist())|set(bufs.keys())):
    parts=[]
    if (kc==c_).any(): m=np.repeat(kc==c_,3); parts.append((P[m],N[m],UV[m],C[m]))
    if c_ in bufs and len(bufs[c_].P): parts.append(bufs[c_].arrays())
    if not parts: continue
    PP,NN,UU,CC=[np.concatenate([p_[k] for p_ in parts]) for k in range(4)]; ntri+=len(PP)//3
    meshes.append(dict(name=f'objects_{c_}',mat=0,P=PP,N=NN,UV=UU,C=CC,I=np.arange(len(PP)).reshape(-1,3)))
tot=M.write_glb(os.path.join(OUT,'ho.glb'),meshes,atlas_jpeg())
json.dump(pines,open(os.path.join(HERE,'pines.json'),'w'))
np.savez_compressed(os.path.join(HERE,'stage.npz'),LR=LR,Hl=Hl,blk=blk,reach=reach,hw=hw_); json.dump(LABS,open(os.path.join(HERE,'labs.json'),'w'))
log('ho.glb %.2f MB, %d mesh, vật thể %d tam giác, đất %d tam giác; world_ho.js %.2f MB (ảnh bản đồ %d KB); đèn %d, cây hoa %d, thông %d, check-in %s'%(tot/1e6,len(meshes),ntri,len(g['I']),os.path.getsize(os.path.join(OUT,'world_ho.js'))/1e6,len(W['map'])//1024,len(lamps),len(trees),len(pines),[c_['id'] for c_ in CHK]))
