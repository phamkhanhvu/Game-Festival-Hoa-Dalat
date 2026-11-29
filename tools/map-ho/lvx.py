# Đặt mô hình Quảng trường Lâm Viên (map 1: model.glb + world.js) vào map hồ.
# Toạ độ map 1 ("lv"): x dọc mặt đường Trần Quốc Toản, hồ ở phía +z. Phép đặt: xoay quanh trục đứng một góc ROT (kiểu rotation.y của three.js)
# rồi tịnh tiến (TX, TZ), nâng YOFF:  X = x cos + z sin + TX,  Z = -x sin + z cos + TZ.
import json, base64, math, numpy as np
from shapely.geometry import Polygon, Point, box, LineString
from shapely.ops import unary_union
import ho_base as B
ZF=-20.3                        # mép trước sân dưới trong toạ độ lv (phía ngoài là mặt đường của mô hình, bị cắt bỏ)
ZIN=-23.4                       # vượt qua vạch này (vào sân khoảng 3 m) thì chuyển sang map Quảng trường
XMAX=300.0                      # mô hình bị cắt ở x = 300 (phía tây ngoài đời): quá nữa là vạt cỏ đè lên đường Hồ Tùng Mậu thật
ZSTRIP=-27.0                    # dải sân sát mép trước còn đi được trong map hồ
DQ=(117.0,-135.0); AT=(248.0,-98.0)        # tâm Hoa Dã Quỳ, Nụ Atisô trong mô hình (đọc từ ảnh nhìn từ trên)
class LV: pass
def setup(world_js, osm_daquy, osm_atiso):
    L=LV(); s=open(world_js,encoding='utf-8').read(); W=json.loads(s[s.index('{'):s.rindex('}')+1]); L.W=W
    nx,nz=W['nx'],W['nz']; L.nx,L.nz,L.x0,L.z0,L.cs=nx,nz,W['x0'],W['z0'],W['step']
    L.h=np.frombuffer(base64.b64decode(W['h']),dtype='<i2').reshape(nz,nx).astype(float)/100; L.top=np.frombuffer(base64.b64decode(W['top']),dtype='<i2').reshape(nz,nx).astype(float)/100
    L.hok=L.h>-300; L.tok=L.top>-300; kk=np.frombuffer(base64.b64decode(W['k']),dtype=np.uint8).reshape(nz,nx); L.walk=L.hok&(kk!=2)&(kk!=3)
    def T(rot,tx,tz):
        c,s_=math.cos(rot),math.sin(rot)
        return (lambda x,z:(np.asarray(x)*c+np.asarray(z)*s_+tx,-np.asarray(x)*s_+np.asarray(z)*c+tz)),(lambda X,Z:((np.asarray(X)-tx)*c-(np.asarray(Z)-tz)*s_,(np.asarray(X)-tx)*s_+(np.asarray(Z)-tz)*c))
    # 1) ước lượng đầu: khớp hai công trình
    al=math.atan2(AT[1]-DQ[1],AT[0]-DQ[0]); ah=math.atan2(osm_atiso[1]-osm_daquy[1],osm_atiso[0]-osm_daquy[0]); rot=al-ah
    def place(rot):
        c,s_=math.cos(rot),math.sin(rot); ml=((DQ[0]+AT[0])/2,(DQ[1]+AT[1])/2); mh=((osm_daquy[0]+osm_atiso[0])/2,(osm_daquy[1]+osm_atiso[1])/2)
        return mh[0]-(ml[0]*c+ml[1]*s_), mh[1]-(-ml[0]*s_+ml[1]*c)
    tx,tz=place(rot); fw,_=T(rot,tx,tz)
    # 2) hướng mặt đường thật trước quảng trường: khớp đường thẳng qua các điểm tim đường gần mép trước
    main=unary_union([r['ls'] for r in B.ROADS if r['c'] in 'ps' and not r['rb']])
    xs=np.arange(15,300,6.0); fx,fz=fw(xs,np.full_like(xs,ZF)); rp=np.array([main.interpolate(main.project(Point(a,b))).coords[0] for a,b in zip(fx,fz)])
    d=rp-rp.mean(0); u,sv,vt=np.linalg.svd(d,full_matrices=False); dirv=vt[0]
    if dirv[0]>0: dirv=-dirv                                   # +x của lv chỉ về phía tây
    rot=-math.atan2(dirv[1],dirv[0]); rot=(rot+2*math.pi)%(2*math.pi)
    tx,tz=place(rot)
    # 3) lùi/tiến vuông góc mặt đường sao cho mép trước không lấn vỉa hè ở bất cứ đâu (chỗ đường cong ra thì hở, sẽ lát thêm)
    for _ in range(4):
        fw,_=T(rot,tx,tz); fx,fz=fw(xs,np.full_like(xs,ZF)); dd=np.array([main.distance(Point(a,b)) for a,b in zip(fx,fz)]); need=B.RW['s']/2+B.SW['s']+0.35-dd.min()
        zdir=np.array([math.sin(rot),math.cos(rot)])           # hướng +z của lv trong map hồ (chỉ ra phía hồ)
        tx-=zdir[0]*need; tz-=zdir[1]*need
        if abs(need)<0.02: break
    L.rot,L.tx,L.tz=rot,tx,tz; L.fw,L.inv=T(rot,tx,tz); L.gap=(float(dd.min()-B.RW['s']/2-B.SW['s']),float(dd.max()-B.RW['s']/2-B.SW['s']))
    a,b=L.fw(*DQ); L.err_dq=float(np.hypot(a-osm_daquy[0],b-osm_daquy[1])); a,b=L.fw(*AT); L.err_at=float(np.hypot(a-osm_atiso[0],b-osm_atiso[1]))
    # đường bao mô hình (ô có vật) trong toạ độ lv -> đa giác map hồ
    from scipy import ndimage
    solid=ndimage.binary_fill_holes(ndimage.binary_closing(L.hok,iterations=3)); rows=[]
    for j in range(nz):
        r=solid[j]; ch=np.flatnonzero(np.diff(np.r_[0,r.astype(np.int8),0]))
        for a_,b_ in zip(ch[::2],ch[1::2]): rows.append(box(L.x0+(a_-0.5)*L.cs,L.z0+(j-0.5)*L.cs,L.x0+(b_-0.5)*L.cs,L.z0+(j+0.5)*L.cs))
    fp=unary_union(rows).buffer(0.8).buffer(-0.3).intersection(box(-30,-215,XMAX,ZF)).simplify(0.5)
    fp=max(fp.geoms,key=lambda g:g.area) if fp.geom_type=='MultiPolygon' else fp; fp=Polygon(fp.exterior)        # bỏ lỗ thủng bên trong
    # không đè lên các phố thật chạy sát quảng trường
    cor=unary_union([r['ls'].buffer(B.RW[r['c']]/2+B.SW[r['c']]+0.3) for r in B.ROADS if r['c'] in 'pstr'])
    L.fp_lv=fp
    def to_ho(g): return Polygon(np.c_[L.fw(*np.array(g.exterior.coords).T)])
    g=to_ho(fp).difference(cor).buffer(0); g=max(g.geoms,key=lambda q:q.area) if g.geom_type=='MultiPolygon' else g; L.fp=g
    L.apron=to_ho(box(fp.bounds[0],ZF-0.5,fp.bounds[2],ZF+10.0)); L.front_zone=to_ho(box(fp.bounds[0]-12,ZF-1,fp.bounds[2]+12,ZF+34.0))
    L.to_ho=to_ho
    return L
def sample(L,A,ok,X,Z,fill=np.nan):
    """lấy giá trị lưới lv tại các điểm map hồ (ô gần nhất)"""
    lx,lz=L.inv(X,Z); i=np.round((lx-L.x0)/L.cs).astype(int); j=np.round((lz-L.z0)/L.cs).astype(int); m=(i>=0)&(i<L.nx)&(j>=0)&(j<L.nz)
    out=np.full(np.shape(X),fill,float); mm=m.copy(); mm[m]=ok[j[m],i[m]]; out[mm]=A[j[mm],i[mm]]; return out,lx,lz
