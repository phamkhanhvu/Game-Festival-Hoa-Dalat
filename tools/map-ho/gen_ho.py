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
    x0,y0=3*256,3*256; d.rectangle([x0,y0,x0+255,y0+255],fill=(248,247,242))
    f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf',40); t='THUỶ.TẠ'; bb=d.textbbox((0,0),t,font=f)
    tw=bb[2]-bb[0]; tmp=Image.new('RGB',(tw+8,60),(248,247,242)); ImageDraw.Draw(tmp).text((4-bb[0],6-bb[1]+6),t,font=f,fill=(176,134,62))
    tmp=tmp.resize((236,44),Image.LANCZOS); im.paste(tmp,(x0+10,y0+106))
    sign((2,3),['THANH','THỦY'],(123,79,163),(255,255,255),[64,64])
    sign((4,4),['VƯỜN HOA','THÀNH PHỐ','ĐÀ LẠT'],(250,246,236),(178,40,60),[40,36,46])
    b=io.BytesIO(); im.save(b,'JPEG',quality=88); return b.getvalue()
# ---------- Quảng trường Lâm Viên: đặt nguyên mô hình của map 1 vào đúng chỗ (xem lvx.py) ----------
import lvx
WORLD_LV=next(p for p in (os.environ.get('LV_WORLD',''),os.path.join(HERE,'..','..','world.js'),'/home/claude/game-festival-hoa-dalat/world.js') if p and os.path.exists(p))
osm_r={}
for b in list(B.D['buildings']):
    g=B.poly(b['p']); c=g.centroid
    if b['name']=='Go': B.D['buildings'].remove(b); continue
    if 640<c.y<790 and -200<c.x<80 and g.area>250 and len(b['p'])>=13: osm_r['daquy' if g.area>900 else 'atiso']=(c.x,c.y)
LV=lvx.setup(WORLD_LV,osm_r['daquy'],osm_r['atiso'])
log('Quảng trường: xoay %.2f độ, dời (%.1f, %.1f); khe vỉa hè–mép sân %.1f..%.1f m; lệch tâm so với OSM: Dã Quỳ %.1f m, Atisô %.1f m'%(math.degrees(LV.rot),LV.tx,LV.tz,LV.gap[0],LV.gap[1],LV.err_dq,LV.err_at))
for b in list(B.D['buildings']):
    if LV.fp.buffer(4).contains(B.poly(b['p']).centroid): B.D['buildings'].remove(b)
B.D['areas']=[a for a in B.D['areas'] if not (a['t'] in 'uz' and B.poly(a['p']).intersects(LV.fp.buffer(30)))]
Hl,lake,dl,WL=B.build_height()
# nền quảng trường và dải mặt đường phía trước về chung một cao độ L0 (mô hình có sân dưới phẳng ngang mặt đường), hoà dần ra ngoài 30 m
_fx,_fz=LV.fw(np.arange(15,300,5.0),np.full(57,lvx.ZF+5.0)); L0=float(np.median(B.bil(Hl,_fx,_fz)))
_fm=B.rast(unary_union([LV.fp,LV.front_zone])); _dp=ndimage.distance_transform_edt(~_fm); _w=1-B.smooth(0,30,_dp); Hl=_w*L0+(1-_w)*Hl
LV.L0=L0; LV.yoff=L0+0.10-0.84                          # sân dưới của mô hình (0,84) ngang mặt vỉa hè map hồ
log('cao độ mặt đường trước quảng trường %.2f; nâng mô hình %.2f'%(L0,LV.yoff))
R=B.regions(Hl,first=[('lvbase',LV.fp)],extra_ped=[LV.apron]); log('vùng',len(R))
# cầu Ông Đạo (cau.py): R, G, LR… vẫn là các vùng cũ, dùng cho mọi bước bố trí vật để phần còn lại của bản đồ không đổi;
# R2, G2 là mặt đất có cầu (nước sát vỉa hè phía hồ, bể tiêu năng phía hạ lưu), dùng để ghi tệp và chặn đi lại
import cau
CAU=cau.plan(); R2=B.regions(Hl,first=[('lvbase',LV.fp)],extra_ped=[LV.apron]+CAU['links'],extra_water=CAU['water'],cut_ped=CAU['cut'])
noise=np.clip(ndimage.gaussian_filter(rng.normal(size=(B.NZ,B.NX)),6)*9+ndimage.gaussian_filter(rng.normal(size=(B.NZ,B.NX)),1.2)*1.2,-1.6,1.6)
G,kb,info=M.ground(Hl,R,noise); TV,TT,labt=info['TV'],info['TT'],info['lab']; log('mặt đất',info['nv'],'đỉnh',info['nt'],'tam giác; bó vỉa',info['kerb'],'kè',info['shore'])
LABS=sorted(set(labt)); LID={l:i+1 for i,l in enumerate(LABS)}
lr=Image.new('L',(B.NX,B.NZ),0); dr=ImageDraw.Draw(lr)
for t in range(len(TT)): dr.polygon([(TV[v,0]-B.X0,TV[v,1]-B.Z0) for v in TT[t]],fill=LID[labt[t]])
LR=np.array(lr); isl=lambda *ls: np.isin(LR,[LID[l] for l in ls if l in LID])
def lab_at(x,z): i=int(round(x-B.X0)); j=int(round(z-B.Z0)); return LABS[LR[j,i]-1] if 0<=i<B.NX and 0<=j<B.NZ and LR[j,i] else ''
M.WLEV=[(CAU['basin'],cau.BASIN_Y)]; G2,kb2,info2=M.ground(Hl,R2,noise)
_l2=Image.new('L',(B.NX,B.NZ),0); _d2=ImageDraw.Draw(_l2); _I2={l:i+1 for i,l in enumerate(sorted(set(info2['lab'])))}
for t in range(len(info2['TT'])): _d2.polygon([(info2['TV'][v,0]-B.X0,info2['TV'][v,1]-B.Z0) for v in info2['TT'][t]],fill=_I2[info2['lab'][t]])
CAUW=(np.array(_l2)==_I2['water'])&~isl('water')&B.rast(CAU['zone'].buffer(3))      # ô lưới nay là nước (chỉ xét quanh cầu)
log('cầu Ông Đạo: lý trình tim cầu %.1f m trên đoạn dài %.0f m; mặt đất mới %d tam giác; %d ô thành nước'%(CAU['s0'],CAU['L'],info2['nt'],CAUW.sum()))
from matplotlib.tri import Triangulation, LinearTriInterpolator
_it=LinearTriInterpolator(Triangulation(TV[:,0],TV[:,1],TT),B.bil(Hl,TV[:,0],TV[:,1]))
_gx,_gz=np.meshgrid(B.X0+np.arange(B.NX,dtype=float),B.Z0+np.arange(B.NZ,dtype=float)); _hb=_it(_gx,_gz); HB=np.where(np.ma.getmaskarray(_hb),Hl,np.ma.filled(_hb,0.0)); del _gx,_gz,_hb
log('cao độ theo lưới tam giác: lệch so với mặt trơn tối đa %.2f m'%float(np.abs(HB-Hl)[LR>0].max()))
def hy(x,z,off=0.10): return float(B.bil(HB,[x],[z])[0])+off
bufs=defaultdict(M.Buf); bufs_lit=defaultdict(M.Buf)      # bufs_lit: phần sơn trắng của công trình, vật liệu tự sáng nhẹ
def buf(x,z): return bufs[int(M.chunk_of(x,z))]
def buf2(x,z): k_=int(M.chunk_of(x,z)); return M.SplitBuf(bufs[k_],bufs_lit[k_])
SOL=[]                                                 # các đa giác đặc (chặn đi lại) dựng thêm ngoài nhà OSM
# ---------- nhà ----------
ob=U.osm_buildings(buf,Hl); log('nhà OSM',len(ob))
occ=isl('lvbase','water','carr','walk','ped','bld','deck','park_k','flower','sand','pitch','garden','park','golf','forest','grass','play','dirt')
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
        g_=march(p,n*sg,grassy,maxd=dout+8.0,d0=dout)
        if g_ is not None and g_[1]-g_[0]>=2.5 and (sg>0 or i_%2==1):
            q=p+n*sg*(g_[0]+1.6+rng.uniform(0,0.5))
            if B.bil(dl,[q[0]],[q[1]])[0]>2.0: add_tree(q,'sakura' if i_%7 else 'jacaranda',rng.uniform(4.4,6.4))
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
TTC=U.TT; _sxm=(TTC['sx0']+TTC['sx1'])/2; _yg=hy(_sxm,TTC['sz1']+0.6,0.0 if lab_at(_sxm,TTC['sz1']+0.6)=='carr' else 0.10)
TTR=U.thuy_ta(buf2(-361.0,552.0),_yg); SOL.append(TTR['solid'])
log('Thủy Tạ: sân trước bậc thang cao %.2f, sàn %.2f'%(_yg,TTC['yd']))
pa,pb=nearest_points(ti,B.LAKE.exterior); pa=np.array(pa.coords[0]); pb=np.array(pb.coords[0]); bd=(pb-pa)/max(np.hypot(*(pb-pa)),1e-9); bn=np.array([-bd[1],bd[0]])
qa=pa-bd*3.0; qb=pb+bd*3.0; BL=float(np.hypot(*(qb-qa)))
DECKS.append((Polygon([qa-bn*2.6,qb-bn*2.6,qb+bn*2.6,qa+bn*2.6]),1.42))
bb_=buf(*pa); bb_.box((qa+qb)/2,bd,BL/2,2.8,1.05,1.42,lin('#d2cec3'),topcol=lin('#8f9096'))
for k in range(int(BL//3)+1):
    q=qa+bd*min(k*3.0,BL)
    for sg in (-1,1): bb_.box(q+bn*sg*2.7,bd,0.07,0.07,1.42,2.45,lin('#f4efe4'),top=False)
    if k%2==0:
        for sg in (-1,1): bb_.prism(q+bn*sg*2.3,0.2,0.2,-1.2,1.05,6,lin('#bdb8ac'),cap=False)
for sg in (-1,1): bb_.box((qa+qb)/2+bn*sg*2.7,bd,BL/2,0.05,2.35,2.45,lin('#f4efe4'))
chk('thuyta','Nhà hàng Thủy Tạ','Ngôi nhà trắng trên cọc vươn ra mặt hồ, có từ thời Pháp với tên La Grenouillère; lên bậc thang ra sân lan can ngắm hồ.',TTC['x0']+4.5,550.0)
# đảo vườn trước Thủy Tạ: lan can trắng dọc kè phía bắc, dù xanh quán nước phía đông, bè thiên nga phía tây
_W=lin('#f8f7f2'); _ie=np.array(ti.exterior.coords)
for k_ in range(len(_ie)-1):
    a_,b_=_ie[k_],_ie[k_+1]; m_=(a_+b_)/2
    if m_[1]<577 and not (TTC['x0']-1.5<m_[0]<TTC['x1']+1.5) and np.hypot(*(b_-a_))>0.8:
        n_=np.array(ti.centroid.coords[0])-m_; n_/=np.hypot(*n_); a2=a_+n_*0.45; b2=b_+n_*0.45
        U.rail(buf2(*m_),(a2[0],hy(*a2),a2[1]),(b2[0],hy(*b2),b2[1]),_W,h=0.95,step=2.4,lamp_every=0)
for ux,uz in ((-340.5,567.5),(-336.0,573.0),(-333.0,579.5)):
    if ti.buffer(-1.5).contains(Point(ux,uz)) and lab_at(ux,uz)!='carr':
        bq=buf(ux,uz); y_=hy(ux,uz); U.beam(bq,(ux,y_,uz),(ux,y_+2.35,uz),0.07,_W); bq.prism((ux,uz),1.75,0.06,y_+2.05,y_+2.75,8,lin('#2f8a5c'),cap=False)
        U.table_set(bq,ux+0.05,uz+0.05,y_,_W,seed=ux,n=4); SOL.append(Point(ux,uz).buffer(1.1))
_px0,_px1,_pz=TTC['x0']-14.5,TTC['x0']-1.6,551.0
buf(_px0,_pz).box(((_px0+_px1)/2,_pz),(1,0),(_px1-_px0)/2,1.0,-0.2,0.3,lin('#d9c66a'),topcol=lin('#cbb95c'))
for k_,x_ in enumerate(np.arange(_px0+1.4,_px1-0.5,2.9)):
    for sg in (-1,1): U.swan(buf(x_,_pz+sg*2.0),x_,_pz+sg*2.0,sg*math.pi/2+0.0)
s1=nearest_shore(-638,354); o1=shore_dir(*(s1+shore_dir(*s1)*3)); c1=s1+o1*2.0; a1=np.array([-o1[1],o1[0]])
SOL.append(U.thanh_thuy(buf(*c1),c1[0],c1[1],a1,hy(*(s1+o1*6))+0.05)); chk('thanhthuy','Nhà hàng Thanh Thủy','Quán bên bờ tây hồ, nổi bật với tông tím, hiên gỗ nhìn thẳng ra mặt nước.',*(s1+o1*14))
_qx,_qz=LV.fw(117.0,lvx.ZF+2.4)
chk('quangtruong','Quảng trường Lâm Viên','Quảng trường trung tâm nhìn ra hồ, có Hoa Dã Quỳ và Nụ Atisô. Bước vào sân là sang map Quảng trường.',float(_qx),float(_qz))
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
ncau,CAU_RAILS=cau.build(CAU,buf,buf2,hy); log('cầu Ông Đạo: %d nhịp lan can, %d đoạn chặn'%(ncau,len(CAU_RAILS)))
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
for cx_,cz_ in ((c1-o1*24),):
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
# ---------- thêm cây quanh hồ: cụm mai anh đào, cây xanh, liễu sát nước, bụi và cỏ trên bãi cỏ ven hồ ----------
_ban=ndimage.binary_dilation(isl('walk','ped','carr','deck','bld','water','sand','lvbase','flower','play','pitch','park_k')|tall,iterations=2)
_occ=np.zeros_like(_ban)
for t_ in trees: _occ[int(round(t_['z']-B.Z0)),int(round(t_['x']-B.X0))]=True
for x_,z_,y_,h_ in pines: _occ[int(round(z_-B.Z0)),int(round(x_-B.X0))]=True
_occ=ndimage.binary_dilation(_occ,iterations=4)
_gr=isl('bank','park','garden','grass','land','golf')&~_ban
def grove(mask,per_m2,pick,gap=4,cap=4000):
    jj,ii=np.where(mask&~_occ); n=min(int(len(jj)*per_m2),cap); m=0
    if n<=0: return 0
    for k in rng.permutation(len(jj))[:n*3]:
        j,i=jj[k],ii[k]
        if _occ[j,i]: continue
        x=B.X0+i+rng.uniform(-.3,.3); z=B.Z0+j+rng.uniform(-.3,.3); k_,s_=pick(x,z); add_tree((x,z),k_,s_)
        _occ[max(0,j-gap):j+gap+1,max(0,i-gap):i+gap+1]=True; m+=1
        if m>=n: break
    return m
_n0=len(trees)
_golf=isl('golf')
_ns=grove(_gr&~_golf&(dl>3)&(dl<45),1/230,lambda x,z:('sakura',rng.uniform(4.2,6.6)),gap=5)
_ng=grove(_gr&~_golf&(dl>=6)&(dl<90),1/420,lambda x,z:(['tree_b','tree_b','birch','sakura'][rng.integers(4)],rng.uniform(5.5,8.5)),gap=6)
_nw=grove(_gr&(dl>2.5)&(dl<6),1/160,lambda x,z:('willow',rng.uniform(5.5,7.5)),gap=9,cap=120)
_nk=grove(_golf&~_ban&(dl>4)&(dl<40),1/900,lambda x,z:('sakura',rng.uniform(4.5,6.5)),gap=8)
log('thêm cây: mai anh đào %d, cây xanh %d, liễu %d, mai sân golf %d; tổng cây %d'%(_ns,_ng,_nw,_nk,len(trees)))
for t_ in trees[_n0:]: tall[int(round(t_['z']-B.Z0)),int(round(t_['x']-B.X0))]=True
_free=_gr&~ndimage.binary_dilation(_occ&False,iterations=1)
def tufts(key,mask,per_m2,smin,smax,cap):
    jj,ii=np.where(mask); n=min(int(len(jj)*per_m2),cap)
    if n<=0: return 0
    for k in rng.choice(len(jj),n,replace=False):
        x=B.X0+ii[k]+rng.uniform(-.5,.5); z=B.Z0+jj[k]+rng.uniform(-.5,.5)
        flowers[key].append([round(x,2),round(hy(x,z),2),round(z,2),round(rng.uniform(0,6.28),2),round(rng.uniform(smin,smax),2)])
    return n
_t1=tufts('grass',_gr&~_golf&(dl<60),1/14,0.35,0.6,9000)
_t2=tufts('bush',_gr&~_golf&(dl>2)&(dl<60),1/150,0.7,1.2,1600)
_t3=tufts('plant',_gr&~_golf&(dl>2)&(dl<40),1/260,0.5,0.9,900)
log('cỏ %d, bụi %d, cây bụi lá %d'%(_t1,_t2,_t3))
blk=isl('water')|(LR==0)|tall|CAUW
# quảng trường: không đi vào được trong map hồ, trừ dải sân sát mép trước (bước qua vạch ZIN là game chuyển sang map Quảng trường)
_gx,_gz=np.meshgrid(B.X0+np.arange(B.NX,dtype=float),B.Z0+np.arange(B.NZ,dtype=float)); inb=isl('lvbase')
_hv,_lx,_lz=lvx.sample(LV,LV.h,LV.walk,_gx[inb],_gz[inb]); _tv,_,_=lvx.sample(LV,LV.top,LV.tok,_gx[inb],_gz[inb])
strip=np.zeros_like(inb); strip[inb]=(_lz>lvx.ZSTRIP)&(_lz<lvx.ZF-0.3)&np.isfinite(_hv)&(np.abs(_hv-0.84)<0.12)
blk|=inb&~strip; _tl=np.zeros_like(inb); _tl[inb]=np.nan_to_num(_tv,nan=0.0)>0.84+3.0; tall|=_tl; del _gx,_gz
log('quảng trường: %d ô nền, dải sân đi được %d ô, ô có vật cao %d'%(inb.sum(),strip.sum(),_tl.sum()))
for x,z,y,s_ in pines: blk[int(round(z-B.Z0)),int(round(x-B.X0))]=True          # gốc thông: chặn một ô
blk[:2]=blk[-2:]=True; blk[:,:2]=blk[:,-2:]=True
hw_=HB+np.where(isl('carr','park_k'),0.0,0.10); hw_=np.where(isl('deck'),np.maximum(hw_,1.35),hw_)
for g_,y_ in DECKS: m_=B.rast(g_)&isl('water'); hw_=np.where(m_,y_,hw_); blk[m_]=False
def rastc(g_):
    """mặt nạ ô lưới có TÂM (toạ độ nguyên) nằm trong đa giác: chính xác theo cách game hiểu lưới, dùng cho công trình dựng bám ô"""
    x0_,z0_,x1_,z1_=g_.bounds; i0=max(0,int(math.floor(x0_-B.X0))); i1=min(B.NX-1,int(math.ceil(x1_-B.X0))); j0=max(0,int(math.floor(z0_-B.Z0))); j1=min(B.NZ-1,int(math.ceil(z1_-B.Z0)))
    xx,zz=np.meshgrid(B.X0+np.arange(i0,i1+1,dtype=float),B.Z0+np.arange(j0,j1+1,dtype=float)); m=np.zeros((B.NZ,B.NX),bool); m[j0:j1+1,i0:i1+1]=shapely.contains_xy(g_,xx,zz); return m
# Thủy Tạ: sàn đi được; phòng kính + hiên có mái, bồn hoa, hàng ghế, bàn ghế thì chặn; bậc thang dốc đều từ sàn xuống sân
_dk=rastc(TTR['deck'][0]); hw_[_dk]=TTR['deck'][1]; blk[_dk]=False; _so=rastc(TTR['solid']); blk|=_so; tall=(tall&~_dk)|_so
for g_ in TTR['block']: blk|=rastc(g_)
_sp,_sf=TTR['stair']; m_=rastc(_sp); _jj,_ii=np.where(m_); blk[m_]=False; hw_[_jj,_ii]=[_sf(B.Z0+j_) for j_ in _jj]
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
# mặt hồ trước cầu Ông Đạo: game coi ô chặn có cao độ <= 1,42 m liền với bến là mặt hồ thuyền chạy được. Ô nước lấy cao độ ô đi được gần nhất,
# nay là vỉa hè cầu (1,46 m) thay cho bờ cỏ cũ (1,38–1,41 m), nên ghi thấp xuống để thuyền vẫn vào được gần cầu như trước
_ci=(CAUW|isl('water'))&B.rast(CAU['lakeside']); hfill[_ci]=np.minimum(hfill[_ci],1.38)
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
# ---------- tuyến xe: hai chiều quanh hồ, đi đúng tim đường ô tô ----------
# Vòng RING lấy từ mặt đa giác nên có đoạn lệch khỏi mặt đường; ở đây ghim các mốc trên RING vào đồ thị đường ô tô thật
# rồi nối các mốc bằng đường ngắn nhất trên đồ thị, nên xe luôn đi trên tim đường. Mỗi điểm kèm nửa bề rộng mặt đường để chọn làn.
import networkx as nx
from shapely.ops import unary_union as _uu
_G=nx.Graph(); _hw={}
_lines=_uu([r['ls'] for r in B.ROADS if r['c'] in B.CAR])
_cls=[(r['ls'],B.RW[r['c']]/2) for r in B.ROADS if r['c'] in B.CAR]
for ln in (_lines.geoms if hasattr(_lines,'geoms') else [_lines]):
    c=[(round(x,1),round(z,1)) for x,z in shapely.segmentize(ln,5.0).coords]
    mid=Point((c[0][0]+c[-1][0])/2,(c[0][1]+c[-1][1])/2); hw_r=min(_cls,key=lambda t:t[0].distance(mid))[1]
    for u,v in zip(c[:-1],c[1:]):
        if u!=v: _G.add_edge(u,v,w=float(np.hypot(u[0]-v[0],u[1]-v[1])),hw=hw_r)
# nối các đầu mút gần nhau (OSM có chỗ đường không chạm hẳn), rồi chỉ dùng mảng liên thông lớn nhất
_deg1=[k for k in _G.nodes if _G.degree(k)==1]; _all=np.array(list(_G.nodes)); _ak=list(_G.nodes)
for k in _deg1:
    d_=np.hypot(_all[:,0]-k[0],_all[:,1]-k[1]); d_[_ak.index(k)]=1e9
    for j in np.where(d_<4.0)[0]:
        if not _G.has_edge(k,_ak[j]): _G.add_edge(k,_ak[j],w=float(d_[j]),hw=3.0)
_G=_G.subgraph(max(nx.connected_components(_G),key=len)).copy()
_nodes=np.array(list(_G.nodes)); _keys=list(_G.nodes)
def _snap(q):
    k=int(np.argmin(np.hypot(_nodes[:,0]-q[0],_nodes[:,1]-q[1]))); return _keys[k]
_wp=[]
for s_ in np.arange(0,RING.length,120.0):
    k=_snap(ring_pt(s_)[0])
    if not _wp or k!=_wp[-1]: _wp.append(k)
if _wp[0]==_wp[-1]: _wp.pop()
_path=[]
for u,v in zip(_wp,_wp[1:]+_wp[:1]):
    seg=nx.shortest_path(_G,u,v,weight='w'); _path+=seg[:-1] if _path else seg[:-1]
# bỏ đoạn quay đầu (đi ra rồi quay lại cùng đường): cắt vòng lặp khi một đỉnh xuất hiện lại
_seen={}; _clean=[]
for k in _path:
    if k in _seen and len(_clean)-_seen[k]<60:
        _clean=_clean[:_seen[k]+1]; _seen={q:i for i,q in enumerate(_clean)}; continue
    _seen[k]=len(_clean); _clean.append(k)
log('mốc %d, đường thô %d đỉnh, sau lọc %d; đồ thị %d đỉnh'%(len(_wp),len(_path),len(_clean),_G.number_of_nodes())); _path=_clean
# lấy mẫu lại mỗi ~6 m, giữ đỉnh ở chỗ rẽ gắt
_ls=LineString(_path+[_path[0]]); _L=_ls.length
_ss=np.arange(0,_L,6.0)
_xy=[_ls.interpolate(t).coords[0] for t in _ss]
def _hw_at(x,z):
    near=min(_cls,key=lambda t:t[0].distance(Point(x,z))); return near[1]
_pts=[[round(x,1),round(z,1),round(hy(x,z,0.0),2),round(_hw_at(x,z),1)] for x,z in _xy]
_on=np.mean([isl('carr')[int(round(z-B.Z0)),int(round(x-B.X0))] for x,z in _xy])
log('tuyến xe quanh hồ dài %.0f m, %d điểm, trên mặt đường %.1f%%'%(_L,len(_pts),100*_on))
routes=[dict(loop=True,cars=5,motos=12,speed=9,pts=_pts),dict(loop=True,cars=5,motos=12,speed=9,pts=_pts[::-1])]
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
def _spot(id_,x,z):
    i=int(round(x-B.X0)); j=int(round(z-B.Z0))
    if id_=='h_thuyta' and reach[j-2:j+3,i-2:i+3].all(): TAKEN.append((x,z)); return (x,z)
    return open_spot(x,z,CKL,half=3,rmax=160)
for id_,name,desc,x,z in CHKREQ: q=_spot(id_,x,z); CHK.append(dict(x=round(float(q[0]),1),z=round(float(q[1]),1),y=0.0,id=id_,name=name,desc=desc))
for c_ in CHK:
    if c_['id']=='h_ongdao': c_['x'],c_['z']=round(float(CAU['check'][0]),1),round(float(CAU['check'][1]),1)      # điểm check-in đứng trên vỉa hè giữa cầu, phía hồ
W['spawn']=P3(sp); pq=open_spot(sp[0]+13,sp[1],half=3); W['portal']=P3(pq)
W['audience']=[]; W['booths']=[]                       # sân khấu và gian thương hiệu nằm ở map Quảng trường
vg=[c_ for c_ in CHK if c_['id']=='h_vuonhoa']
wide=('ped','walk','bank','park','grass','land')
stall=[('h_bap',(sp[0]-16,sp[1]),wide),('h_vit',(qb[0]-34,qb[1]+7),wide),('h_sua',(215.0,640.0),wide),('h_cafe',s1+o1*20,wide),('h_xedap',(-776,566),wide),('h_hong',(vg[0]['x']+10,vg[0]['z']+8) if vg else (sp[0]+40,sp[1]),wide)]
W['stalls']={k:P3(open_spot(q[0],q[1],labs,half=4)) for k,q,labs in stall}
W['balloon']=P3(open_spot(sp[0]+5,sp[1]+4)); W['man']=P3(open_spot(sp[0]-6,sp[1]+3)); # vật trang trí của map 1 nằm trên quảng trường: đổi sang toạ độ map hồ
WL_=LV.W; from shapely.geometry import Point as _Pt
def lv_in(x,z,pad=0.0): return LV.fp_lv.buffer(pad).contains(_Pt(x,z))
def lv2(x,z): X,Z=LV.fw(x,z); return round(float(X),2),round(float(Z),2)
def lvp(d_,**k):
    X,Z=lv2(d_['x'],d_['z']); o=dict(x=X,z=Z,y=round(d_['y']+LV.yoff,2)); o.update(k); return o
W['gate']=lvp(WL_['gate'])
W.update(kiosks=[],checkins=CHK,routes=routes,doors=[],lanes=[],roadY=0,explore=dict(x=-9999.0,z=-9999.0,y=0.0),stamps=[W['spawn']]*8,lamps=lamps,trees=trees,flowers={k:flowers.get(k,[]) for k in FK+['grass','bush','plant']},map_name='ho')
for c_ in CHK: c_['y']=gy(c_['x'],c_['z'])
for l_ in lamps: l_['y']=gy(l_['x'],l_['z'])
lamps+= [lvp(l_) for l_ in WL_['lamps'] if lv_in(l_['x'],l_['z'])]
trees+= [lvp(t_,a=round((t_['a']+LV.rot)%6.2832,2),k=t_['k'],s=t_['s']) for t_ in WL_['trees'] if lv_in(t_['x'],t_['z'])]
W['utrees']=[lvp(t_,a=round((t_['a']+LV.rot)%6.2832,2)) for t_ in WL_['utrees'] if lv_in(t_['x'],t_['z'])]
W['pots']=[lvp(t_) for t_ in WL_['pots'] if lv_in(t_['x'],t_['z'])]
for k_,v_ in WL_['flowers'].items():
    for x_,y_,z_,r_,s_ in v_:
        if lv_in(x_,z_): X,Z=lv2(x_,z_); W['flowers'].setdefault(k_,[]); W['flowers'][k_].append([X,round(y_+LV.yoff,2),Z,round((r_+LV.rot)%6.2832,2),s_])
W['flags']=[]
for f_ in WL_['flags']:
    X,Z=lv2((f_['x0']+f_['x1'])/2,(f_['z0']+f_['z1'])/2); W['flags'].append(dict(x0=X,x1=X,z0=Z,z1=Z,y0=round(f_['y0']+LV.yoff,2),y1=round(f_['y1']+LV.yoff,2)))
_fr=open_spot(*lv2(117.0,lvx.ZF+4.5),labs=('walk','ped','lvbase'),half=1,rmax=30,gap=3.0)
keep=lambda L_: [e_ for e_ in L_ if e_[0]-e_[3]/2<lvx.XMAX-0.5 and e_[1]+e_[4]/2<lvx.ZF]
# cây khối, tán khối, bụi của map 1 nằm vắt qua mép cắt: không dựng lại ở map hồ, nhưng phải gỡ tam giác gốc của chúng khỏi mô hình (lvx.cut),
# nếu không mặt cắt sẽ xén chúng thành mảnh vỡ lơ lửng. Hộp đã chỉnh sẵn cao độ: cây khối chừa 6 cm thảm cỏ dưới gốc.
# Phần tử thứ 7 = 1: cây khối, game gỡ luôn cái nêm xanh làm gốc bên dưới hộp.
drop=lambda L_,dy,dh,t=0: [[e_[0],e_[1],round(e_[2]+dy,2),e_[3],e_[4],round(e_[5]+dh,2)]+([1] if t else []) for e_ in L_ if e_ not in keep(L_)]
W['lvx']=dict(tx=round(LV.tx,3),tz=round(LV.tz,3),rot=round(LV.rot,5),y=round(LV.yoff,3),zf=lvx.ZF,zin=lvx.ZIN,xmax=lvx.XMAX,xa=round(LV.fp_lv.bounds[0],1),
              front=dict(x=round(float(_fr[0]),1),z=round(float(_fr[1]),1)),entry=dict(x=WL_['spawn']['x'],z=WL_['spawn']['z']),
              steps=WL_['steps'],bushes=keep(WL_['bushes']),bigtrees=keep(WL_['bigtrees']),crowns=keep(WL_['crowns']),
              cut=drop(WL_['bigtrees'],0.06,0.14,1)+drop(WL_['crowns'],-0.05,0.15)+drop(WL_['bushes'],-0.15,0.3))
log('vật của map 1 đưa sang: đèn %d, cây %d, cây tán %d, chậu %d, cờ %d, bụi %d, thông lớn %d, tán %d'%(len([1 for l_ in WL_['lamps'] if lv_in(l_['x'],l_['z'])]),len([1 for t_ in WL_['trees'] if lv_in(t_['x'],t_['z'])]),len(W['utrees']),len(W['pots']),len(W['flags']),len(W['lvx']['bushes']),len(W['lvx']['bigtrees']),len(W['lvx']['crowns'])))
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
# cầu Ông Đạo: bỏ cây, đèn, cỏ, bụi, thông nằm ở chỗ nay là nước
_cz=CAU['zone'].buffer(1.2); _czb=_cz.bounds
def _inz(x,z): return _czb[0]<=x<=_czb[2] and _czb[1]<=z<=_czb[3] and _cz.contains(Point(x,z))
_n0=(len(trees),len(pines),sum(len(v_) for v_ in W['flowers'].values()))
trees[:]=[t_ for t_ in trees if not _inz(t_['x'],t_['z'])]; lamps[:]=[l_ for l_ in lamps if not CAU['zone'].contains(Point(l_['x'],l_['z']))]; pines[:]=[p_ for p_ in pines if not _inz(p_[0],p_[1])]
for k_ in list(W['flowers']): W['flowers'][k_]=[f_ for f_ in W['flowers'][k_] if not _inz(f_[0],f_[2])]
tall&=~CAUW
log('cầu Ông Đạo: bỏ %d cây, %d thông, %d cỏ/bụi/hoa nằm trong vùng nước mới'%(_n0[0]-len(trees),_n0[1]-len(pines),_n0[2]-sum(len(v_) for v_ in W['flowers'].values())))
W['pines']=[v for p_ in pines for v in p_]
# ---------- băng ghế ven hồ (bố trí lại 21.12.2026) ----------
# Trước đây ghế đặt trên dải vỉa hè đầu tiên gặp được khi đi từ vòng hồ ra phía nước. Ở nửa chu vi, dải đó là vỉa hè phía trong (bên kia lòng đường),
# nên ghế nằm sát mép đường xe chạy, quay mặt ra đường. Nay: ghế luôn nằm bên bờ nước, trên dải cỏ ngay sau mép lối lát cuối cùng trước mặt hồ
# (lưng ghế cách mép lát chừng 0,3 m, không chiếm lối đi), quay mặt ra hồ, xen giữa hai gốc mai anh đào. Chỗ nào dải cỏ hẹp hơn 1,3 m thì không đặt ghế.
from shapely.strtree import STRtree as _STR
_RG=[g_ for _,g_ in R]; _RL=[l_ for l_,_ in R]; _RT=_STR(_RG)
_PAVED=('walk','ped'); _SOFT=('bank','park','garden','grass','land')
def _cut(p,n,d0=-20.0,d1=80.0):
    """các đoạn nhãn dọc tia p+n*d (theo đường bao vùng thật, không theo lưới 1 m): [(nhãn, d vào, d ra)] xếp theo d"""
    L=LineString([p+n*d0,p+n*d1]); out=[]
    for k_ in _RT.query(L):
        x_=_RG[k_].intersection(L)
        if x_.is_empty: continue
        for sg_ in ([x_] if x_.geom_type=='LineString' else [q_ for q_ in getattr(x_,'geoms',[]) if q_.geom_type=='LineString']):
            ds=[float(np.dot(np.array(c_)-p,n)) for c_ in sg_.coords]; out.append((_RL[k_],min(ds),max(ds)))
    out.sort(key=lambda r_: r_[1]); return out
def _lab_pt(x,z):
    q_=Point(x,z)
    for k_ in _RT.query(q_):
        if _RG[k_].covers(q_): return _RL[k_]
    return ''
def _lake_edge(p,n):
    """lối lát cuối cùng trước mặt nước (sau làn xe cuối): a, b = mép trong, mép phía hồ; verge = bề rộng dải cỏ từ mép lát tới nước"""
    iv=_cut(p,n); wi=next((k_ for k_,r_ in enumerate(iv) if r_[0]=='water' and r_[2]>0.5 and r_[1]>-1.0),None)
    if wi is None: return None
    dw=iv[wi][1]; pre=iv[:wi]; ci=max([k_ for k_,r_ in enumerate(pre) if r_[0]=='carr'],default=-1); seg=pre[ci+1:]
    pk=max([k_ for k_,r_ in enumerate(seg) if r_[0] in _PAVED],default=None)
    if pk is None or any(r_[0] not in _SOFT for r_ in seg[pk+1:]): return None
    a_,b_=seg[pk][1],seg[pk][2]; k_=pk
    while k_>0 and seg[k_-1][0] in _PAVED and a_-seg[k_-1][2]<0.3: k_-=1; a_=seg[k_][1]
    return dict(a=a_,b=b_,verge=dw-b_)
# chỗ ghế phải tránh: cây, thông, đèn, bụi; điểm check-in, quầy, chỗ xuất hiện, cổng; công trình; bến thuyền và điểm thuê xe (benthuyen.py chọn sau bước này, đây là kết quả hiện tại)
_BT=[(-396,597),(-624,341),(23,527),(89,233),(520,-482),(-330,676),(-45,613),(-654,341),(-92,269),(518,-523),
     (-813,528),(-598,594),(240,499),(372,229),(512,-79),(670,-375),(798,-645),(292,-376),(308,-124),(174,144),(-384,373)]      # 5 bến, 5 điểm thuê xe đầu, 11 điểm thuê xe thêm 21.12.2026
# quầy h_xedap: trước khi có cầu Ông Đạo bước trên đặt nó ở (-790.3, 570.7), nay chỗ đó là nước nên nó dời đi; vị trí quầy trong game do tools/kiot/dat_quay.py
# quyết định, ở đây chỉ dùng để tránh ghế, nên giữ điểm cũ để ghế ngoài khu cầu không đổi chỗ
_STK=dict(W['stalls']); _STK['h_xedap']=dict(x=-790.3,z=570.7)
_KEEP=[(x_,z_,10.0) for x_,z_ in _BT]+[(c_['x'],c_['z'],6.0) for c_ in CHK]+[(v_['x'],v_['z'],7.0) for v_ in _STK.values()]+[(W['spawn']['x'],W['spawn']['z'],8.0),(W['portal']['x'],W['portal']['z'],8.0),(W['balloon']['x'],W['balloon']['z'],3.0),(W['man']['x'],W['man']['z'],3.0)]
_TR=np.array([[t_['x'],t_['z']] for t_ in trees]); _PN=np.array([[p_[0],p_[1]] for p_ in pines]); _LM=np.array([[l_['x'],l_['z']] for l_ in lamps]); _SM=np.array([[f_[0],f_[2]] for k_ in ('bush','plant') for f_ in W['flowers'].get(k_,[])]+[[1e9,1e9]])
_SOLID=unary_union(list(SOL)+[LV.fp])
def _near(A,x,z,r): return bool((np.hypot(A[:,0]-x,A[:,1]-z)<r).any())
def _bench_at(s_):
    p,t,n=ring_pt(s_); e=_lake_edge(p,n)
    if e is None or e['verge']<1.3: return None
    off=0.62 if e['verge']>=1.8 else 0.47; pts=[]
    for sg_ in (-1,1):                                   # hướng mép lát ngay tại chỗ: hai tia lệch 1 m về hai phía
        e2=_lake_edge(p+t*sg_*1.0,n)
        if e2 is None or abs(e2['b']-e['b'])>0.8: return None
        pts.append(p+t*sg_*1.0+n*e2['b'])
    ax=pts[1]-pts[0]; ax=ax/np.hypot(*ax); fc=np.array([-ax[1],ax[0]])
    if np.dot(fc,n)<0: fc=-fc
    c=(pts[0]+pts[1])/2+fc*off
    if _inz(c[0],c[1]): return None                    # chỗ nay là nước dưới cầu Ông Đạo
    if any(_lab_pt(*(c+ax*u_+fc*v_)) not in _SOFT for u_ in (-0.92,0.0,0.92) for v_ in (-0.26,0.3)): return None     # cả thân ghế nằm trên cỏ
    if _near(_TR,c[0],c[1],1.9) or _near(_PN,c[0],c[1],2.2) or _near(_LM,c[0],c[1],1.6) or _near(_SM,c[0],c[1],1.1): return None
    if any(math.hypot(c[0]-x_,c[1]-z_)<r_ for x_,z_,r_ in _KEEP) or _SOLID.distance(Point(*c))<2.0: return None
    return c,ax,fc
benches=[]
for i_,s in enumerate(np.arange(0,RING.length,8.0)):
    if i_%6!=3: continue                                # một ghế mỗi 48 m; thử lệch dần quanh điểm giữa hai gốc cây (cây trồng mỗi 8 m)
    for ds in (4.0,2.0,6.0,0.0,8.0,-2.0,10.0,-4.0,12.0,-6.0,14.0,-8.0):
        got=_bench_at(s+ds)
        if got and all(math.hypot(got[0][0]-b_[0],got[0][1]-b_[1])>24 for b_ in benches):
            c,ax,fc=got; ax=ax if (-ax[1]*fc[0]+ax[0]*fc[1])<0 else -ax      # U.bench đặt tựa lưng về phía (-ax_z, ax_x): chọn chiều ax để tựa lưng quay về lối đi, mặt quay ra hồ
            U.bench(buf(c[0],c[1]),c[0],c[1],hy(c[0],c[1]),ax); benches.append((float(c[0]),float(c[1]),float(ax[0]),float(ax[1]))); break
W['rails']=CAU_RAILS                                  # lan can cầu Ông Đạo và quanh bể: game chặn bằng chuỗi vòng tròn dọc từng đoạn
W['benches']=[[round(v_,2) for v_ in b_] for b_ in benches]      # game dùng để chặn đi xuyên qua ghế
log('băng ghế ven hồ',len(benches))
W.update(nx=B.NX,nz=B.NZ,x0=B.X0,z0=B.Z0,step=1.0,h2=base64.b64encode(h2.tobytes()).decode(),h2nx=int(h2.shape[1]),h2nz=int(h2.shape[0]),blk=rle(blk),bld=rle(tall))
# bản đồ nhỏ (2 m một điểm ảnh, bảng màu)
MC={'water':(86,150,214),'carr':(124,126,132),'walk':(214,206,190),'ped':(226,216,196),'deck':(150,118,84),'park_k':(150,152,158),'sand':(232,218,170),'golf':(146,198,108),'forest':(84,134,74),'bld':(196,150,120),'flower':(232,150,186),'bank':(122,174,98),'park':(126,182,104),'garden':(150,196,112)}
mini=np.zeros((B.NZ,B.NX,3),np.uint8)+np.array([134,176,104],np.uint8)
for l,cc in MC.items():
    if l in LID: mini[LR==LID[l]]=cc
mini[np.array(sm)>0]=(196,150,120); mini[CAUW]=MC['water']
if 'lvbase' in LID:
    mini[LR==LID['lvbase']]=(226,216,196); _mi=Image.fromarray(mini); _d=ImageDraw.Draw(_mi)
    for (cx_,cz_),r_,col_ in ((lvx.DQ,21,(236,190,40)),(lvx.AT,11,(70,150,170))):
        X,Z=LV.fw(*[np.float64(v) for v in (cx_,cz_)]); _d.ellipse([X-B.X0-r_,Z-B.Z0-r_,X-B.X0+r_,Z-B.Z0+r_],fill=col_)
    mini=np.array(_mi)
mi=Image.fromarray(mini).resize((B.NX//2,B.NZ//2),Image.BOX).quantize(32,method=Image.MEDIANCUT,dither=Image.NONE); bb=io.BytesIO(); mi.save(bb,'PNG',optimize=True); W['map']='data:image/png;base64,'+base64.b64encode(bb.getvalue()).decode()
open(os.path.join(OUT,'world_ho.js'),'w',encoding='utf-8').write('window.WORLD='+json.dumps(W,ensure_ascii=False,separators=(',',':'))+';')
mi.convert('RGB').save('/tmp/ho_mini.png')
# ---------- GLB ----------
G,kb=G2,kb2                                            # mặt đất, bó vỉa và kè ghi ra tệp: bản có cầu Ông Đạo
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
for c_ in sorted(bufs_lit.keys()):
    if len(bufs_lit[c_].P): PP,NN,UU,CC=bufs_lit[c_].arrays(); ntri+=len(PP)//3; meshes.append(dict(name=f'lit_{c_}',mat=3,P=PP,N=NN,UV=UU,C=CC,I=np.arange(len(PP)).reshape(-1,3)))
tot=M.write_glb(os.path.join(OUT,'ho.glb'),meshes,atlas_jpeg())
json.dump(pines,open(os.path.join(HERE,'pines.json'),'w'))
np.savez_compressed(os.path.join(HERE,'stage.npz'),LR=LR,Hl=Hl,blk=blk,reach=reach,hw=hw_); json.dump(LABS,open(os.path.join(HERE,'labs.json'),'w'))
log('ho.glb %.2f MB, %d mesh, vật thể %d tam giác, đất %d tam giác; world_ho.js %.2f MB (ảnh bản đồ %d KB); đèn %d, cây hoa %d, thông %d, check-in %s'%(tot/1e6,len(meshes),ntri,len(g['I']),os.path.getsize(os.path.join(OUT,'world_ho.js'))/1e6,len(W['map'])//1024,len(lamps),len(trees),len(pines),[c_['id'] for c_ in CHK]))
