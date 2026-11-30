# Nhà, nhà lấp theo đường, vật thể ven hồ và các điểm mốc của map Hồ Xuân Hương
import math, hashlib, numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
from shapely.prepared import prep
import ho_base as B
from ho_mesh import Buf, lin, tile_uv, PLAIN, STONE
def hsh(*a): return int(hashlib.md5(repr(a).encode()).hexdigest()[:8],16)/0xffffffff
PASTEL=['#f1e6cf','#efe9df','#e9dcc0','#f3ead2','#dfe6d6','#ead9d0','#d9e2ea','#f5efe4','#e6e0d0','#f0dcc0','#fff1cf','#e3d6c2','#f4e2c8']
UPPER=[(0,0),(1,0),(2,0),(0,4),(1,4),(0,3),(6,4)]
SHOP=[(0,1),(1,1),(1,5),(5,5),(7,7),(0,1),(1,1)]
SIGNS=[((2,5),(0,0,1,.5)),((2,5),(0,.5,1,1)),((3,5),(0,0,1,.5)),((3,5),(0,.5,1,1)),((4,0),(0,.56,1,1)),((0,6),(0,0,1,1)),((5,3),(0,0,1,.5)),((6,3),(0,0,1,.5)),((6,3),(0,.5,1,1)),((5,3),(0,.5,1,1))]
ROOFT=(3,1)
def ring_out(pts):
    """-> (đỉnh, hàm pháp tuyến ngoài của cạnh k)"""
    p=np.asarray(pts,float)
    if len(p)>1 and np.allclose(p[0],p[-1]): p=p[:-1]
    g=Polygon(p); n=len(p); k=int(np.argmax([np.hypot(*(p[(i+1)%n]-p[i])) for i in range(n)])); a,b=p[k],p[(k+1)%n]; d=b-a; nn=np.array([d[1],-d[0]])/max(np.hypot(*d),1e-9)
    sgn=-1.0 if g.contains(Point(*((a+b)/2+nn*0.15))) else 1.0
    def nrm(i):
        d=p[(i+1)%n]-p[i]; return sgn*np.array([d[1],-d[0]])/max(np.hypot(*d),1e-9)
    return p,nrm
def building(buf,pts,y0,floors,wallc,kind='shop',seed=0.0,front=None,lod=1,roof=None,roofc=None,gh=3.5,fh=3.1,sign=False):
    p,nrm=ring_out(pts); n=len(p); wc=lin(wallc); top=y0+gh+fh*(floors-1)
    up=UPPER[int(hsh(seed,'u')*len(UPPER))] if kind!='office' else ((2,4) if hsh(seed,'o')<.6 else (5,6))
    if kind=='hotel': up=(1,4) if hsh(seed,'h')<.5 else (1,0)
    for i in range(n):
        a,b=p[i],p[(i+1)%n]; L=float(np.hypot(*(b-a))); nh=nrm(i); n3=np.array([nh[0],0,nh[1]])
        buf.quad([(a[0],y0-2.5,a[1]),(b[0],y0-2.5,b[1]),(b[0],y0,b[1]),(a[0],y0,a[1])],PLAIN,wc*0.8,n3)
        det=L>=2.3 and (lod>=2 or front is None or float(np.dot(nh,front))>0.45)
        if not det:
            buf.quad([(a[0],y0,a[1]),(b[0],y0,b[1]),(b[0],top,b[1]),(a[0],top,a[1])],PLAIN,wc*(0.93 if i%2 else 1.0),n3); continue
        nb=max(1,int(round(L/3.3)))
        for fl in range(floors):
            ya=y0+(0 if fl==0 else gh+fh*(fl-1)); yb=ya+(gh if fl==0 else fh)
            for k in range(nb):
                q0=a+(b-a)*k/nb; q1=a+(b-a)*(k+1)/nb
                if fl==0: tile=SHOP[int(hsh(seed,i,k,'s')*len(SHOP))] if kind in ('shop','hotel') else ((2,4) if kind=='office' else ((1,0) if k==nb//2 else (0,4)))
                else: tile=up
                buf.quad([(q0[0],ya,q0[1]),(q1[0],ya,q1[1]),(q1[0],yb,q1[1]),(q0[0],yb,q0[1])],tile,wc,n3)
        if sign and kind in ('shop','hotel') and L>=5 and (front is None or float(np.dot(nh,front))>0.7):
            sg,sub=SIGNS[int(hsh(seed,i,'sg')*len(SIGNS))]; m=(a+b)/2; t=(b-a)/L; w=min(L*0.42,2.6); o=nh*0.12; ys=y0+gh-0.15
            buf.quad([(m[0]-t[0]*w+o[0],ys,m[1]-t[1]*w+o[1]),(m[0]+t[0]*w+o[0],ys,m[1]+t[1]*w+o[1]),(m[0]+t[0]*w+o[0],ys+1.0,m[1]+t[1]*w+o[1]),(m[0]-t[0]*w+o[0],ys+1.0,m[1]-t[1]*w+o[1])],sg,(1,1,1),n3,sub=sub)
    roof=roof or ('hip' if kind=='house' else 'flat'); c=p.mean(0)
    if roof=='hip':
        rc=lin(roofc or ['#b4553c','#a8503a','#9a4a3c','#7d8188'][int(hsh(seed,'r')*4)]); A=Polygon(p).area; rise=min(3.4,0.32*math.sqrt(A)); pe=c+(p-c)*1.07; pi=c+(p-c)*0.22
        for i in range(n):
            j=(i+1)%n; nh=nrm(i)
            buf.quad([(pe[i][0],top-0.15,pe[i][1]),(pe[j][0],top-0.15,pe[j][1]),(pi[j][0],top+rise,pi[j][1]),(pi[i][0],top+rise,pi[i][1])],ROOFT,rc,np.array([nh[0],1.2,nh[1]]))
        buf.flat(pi,top+rise,rc*0.9)
    else:
        rc=lin(roofc or '#b7b2a8')
        for i in range(n):
            j=(i+1)%n; nh=nrm(i); buf.quad([(p[i][0],top,p[i][1]),(p[j][0],top,p[j][1]),(p[j][0],top+0.55,p[j][1]),(p[i][0],top+0.55,p[i][1])],PLAIN,wc*0.97,np.array([nh[0],0,nh[1]]))
        buf.flat(p,top+0.5,rc)
    return top
def osm_buildings(buf,Hl,skip_names=()):
    out=[]
    for k,b in enumerate(B.D['buildings']):
        if b['name'] in skip_names or len(b['p'])<3: continue
        g=B.poly(b['p'])
        if g.is_empty or g.geom_type!='Polygon' or g.area<12 or not B.BB.contains(g.centroid): continue
        g=shapely.simplify(g,0.4); pts=np.array(g.exterior.coords)[:-1]; A=g.area; t=b['t']
        y0=float(np.percentile(B.bil(Hl,pts[:,0],pts[:,1]),60))+0.12
        lv=b['lv'] or {'h':2,'o':4,'a':5,'s':3,'c':1,'m':1,'g':1,'n':1,'k':2}.get(t,3 if A>400 else 2)
        if A>1500 and not b['lv']: lv=2
        lv=min(lv,9); kind={'h':'house','o':'hotel','a':'hotel','s':'office','k':'shop'}.get(t,'house' if A<200 else ('shop' if A<700 else 'office'))
        top=building(buf(g.centroid.x,g.centroid.y),pts,y0,lv,PASTEL[int(hsh(k,'c')*len(PASTEL))],kind,seed=k,lod=2,roof='hip' if (t in 'hc' or (A<260 and kind=='house')) else 'flat',sign=A<700,gh=4.2 if t in 'cmn' else 3.5)
        out.append(dict(g=g,y0=y0,top=top,name=b['name']))
    return out
def infill(buf,Hl,dl,free,occ,roadmask_dist):
    """nhà lấp dọc các tuyến phố ở những khu OSM chưa vẽ nhà; occ: lưới 1 m đã chiếm (nhà, đường, nước...)"""
    rng=np.random.default_rng(11); fp=prep(free); lots=[]
    def zone(x,z):
        if (x<-430 and z>-330) or (z>640 and x<260) or x<-600: return ('row',0.92)
        if x>260 and z>-480: return ('villa',0.42)
        if z<-330 and x<-100: return ('house',0.6)
        return ('villa',0.25)
    for ri,r in enumerate(B.ROADS):
        if r['c'] not in 'strl' or r['rb'] or r['bridge']: continue
        L=r['ls'].length; s=5.0; off0=B.RW[r['c']]/2+B.SW[r['c']]+1.0
        while s<L-5:
            zx,zz=r['ls'].interpolate(s).coords[0]; zn,pr=zone(zx,zz); w=rng.uniform(5.2,8.6) if zn=='row' else rng.uniform(9,13)
            pm=np.array(r['ls'].interpolate(s+w/2).coords[0]); pa=np.array(r['ls'].interpolate(s+w/2-1).coords[0]); pb=np.array(r['ls'].interpolate(min(L,s+w/2+1)).coords[0]); t=pb-pa; t/=max(np.hypot(*t),1e-9); nr=np.array([-t[1],t[0]])
            for side in (1,-1):
                if rng.random()>pr: continue
                dep=rng.uniform(10,15) if zn=='row' else rng.uniform(9,13); sb=off0+(0.3 if zn=='row' else rng.uniform(2.5,5)); ww=w*(0.97 if zn=='row' else 0.72)
                c0=pm+nr*side*sb; quad=[c0-t*ww/2,c0+t*ww/2,c0+t*ww/2+nr*side*dep,c0-t*ww/2+nr*side*dep]; g=Polygon(quad)
                if not B.BB.buffer(-3).contains(g) or not fp.contains(g): continue
                sx,sz=np.meshgrid(np.linspace(0.08,0.92,4),np.linspace(0.08,0.92,5)); q=np.array(quad); sp=(q[0][None]+(q[1]-q[0])[None]*sx.ravel()[:,None]+(q[3]-q[0])[None]*sz.ravel()[:,None])
                i=np.round(sp[:,0]-B.X0).astype(int); j=np.round(sp[:,1]-B.Z0).astype(int)
                if occ[j,i].any(): continue
                hh=B.bil(Hl,q[:,0],q[:,1])
                if hh.max()-hh.min()>3.2 or float(B.bil(dl,[c0[0]],[c0[1]])[0])<38: continue
                B.rast(g.buffer(1.0),1,None) if False else None
                from PIL import Image, ImageDraw
                gi=np.round(np.array(g.buffer(0.8).exterior.coords)-[B.X0,B.Z0]).astype(int); x0,x1=gi[:,0].min(),gi[:,0].max(); z0,z1=gi[:,1].min(),gi[:,1].max()
                im=Image.new('L',(x1-x0+1,z1-z0+1),0); ImageDraw.Draw(im).polygon([(a-x0,b-z0) for a,b in gi],fill=1); occ[z0:z1+1,x0:x1+1]|=np.array(im)>0
                near=float(B.bil(roadmask_dist,[c0[0]],[c0[1]])[0])
                fl=int(rng.integers(2,5)) if zn=='row' else 2+int(rng.random()<0.25); y0=float(hh.max())+0.12; sd=hsh(ri,round(s),side)
                kind='shop' if zn=='row' and r['c'] in 'st' else ('house' if zn!='row' or rng.random()<0.5 else 'shop')
                top=building(buf(c0[0],c0[1]),quad,y0,fl,PASTEL[int(sd*len(PASTEL))],kind,seed=sd,front=-nr*side,lod=2 if near<95 else 1,roof='hip' if (zn!='row' or rng.random()<0.3) else 'flat',sign=near<95)
                lots.append(dict(g=g,y0=y0,top=top))
            s+=w+(0.0 if zn=='row' else rng.uniform(2,6))
    return lots
# ---------------- vật thể nhỏ ----------------
def lamp(b,x,z,y,h=4.6):
    c=lin('#2f3a3a'); b.prism((x,z),0.09,0.06,y,y+h,5,c,cap=False); b.prism((x,z),0.16,0.09,y,y+0.5,5,c,cap=False)
    b.prism((x,z),0.0,0.26,y+h,y+h+0.22,6,lin('#fff3cf'),cap=False); b.prism((x,z),0.26,0.0,y+h+0.22,y+h+0.5,6,lin('#fff8e0'),cap=False)
def bench(b,x,z,y,ax):
    ax=np.asarray(ax,float); w=lin('#8b5e3c'); m=lin('#3a3f44'); az=np.array([-ax[1],ax[0]])
    b.box((x,z),ax,0.85,0.22,y+0.38,y+0.45,w); b.box((x+az[0]*0.24,z+az[1]*0.24),ax,0.85,0.035,y+0.45,y+0.9,w)
    for s in (-0.7,0.7): b.box((x+ax[0]*s,z+ax[1]*s),ax,0.04,0.2,y,y+0.38,m,top=False)
def swan(b,x,z,ang,col='#ffffff'):
    ax=np.array([math.cos(ang),math.sin(ang)]); w=lin(col); y=0.0
    b.box((x,z),ax,1.25,0.62,y-0.1,y+0.45,w); b.box((x+ax[0]*1.15,z+ax[1]*1.15),ax,0.14,0.14,y+0.45,y+1.45,w); b.box((x+ax[0]*1.38,z+ax[1]*1.38),ax,0.26,0.12,y+1.3,y+1.52,w,topcol=w)
    b.box((x+ax[0]*1.68,z+ax[1]*1.68),ax,0.1,0.06,y+1.34,y+1.44,lin('#f29b2c'))
    cc=lin(['#e2574c','#3b8ed0','#f2c14e','#5bb974'][int(hsh(x,z)*4)])
    for sx,sz in ((-0.7,-0.5),(-0.7,0.5),(0.5,-0.5),(0.5,0.5)):
        q=np.array([x,z])+ax*sx+np.array([-ax[1],ax[0]])*sz; b.box(q,ax,0.03,0.03,y+0.45,y+1.55,lin('#dddddd'),top=False)
    b.box((x-ax[0]*0.1,z-ax[1]*0.1),ax,0.8,0.62,y+1.55,y+1.63,cc)
def marking(b,a,c,y,w=0.16,col='#f2f2ec'):
    a=np.asarray(a,float); c=np.asarray(c,float); d=c-a; L=np.hypot(*d); n=np.array([-d[1],d[0]])/max(L,1e-9)*w/2
    b.quad([(a[0]-n[0],y[0],a[1]-n[1]),(c[0]-n[0],y[1],c[1]-n[1]),(c[0]+n[0],y[1],c[1]+n[1]),(a[0]+n[0],y[0],a[1]+n[1])],PLAIN,lin(col),np.array([0,1.0,0]))
def parapet(b,pu,pv,yu,yv,n2,h=0.85):
    """lan can đá thấp dọc cạnh giáp nước (cầu, đập): thân tường + trụ hai đầu"""
    pu=np.asarray(pu,float); pv=np.asarray(pv,float); n2=np.asarray(n2,float); n2=n2/max(np.hypot(*n2),1e-9); o=-n2*0.18; c=lin('#e9e4d8'); t=0.14
    a0=pu+o-n2*t; a1=pu+o+n2*t; b0=pv+o-n2*t; b1=pv+o+n2*t
    b.quad([(a1[0],yu,a1[1]),(b1[0],yv,b1[1]),(b1[0],yv+h,b1[1]),(a1[0],yu+h,a1[1])],PLAIN,c,np.array([n2[0],0,n2[1]]))
    b.quad([(a0[0],yu,a0[1]),(b0[0],yv,b0[1]),(b0[0],yv+h,b0[1]),(a0[0],yu+h,a0[1])],PLAIN,c,np.array([-n2[0],0,-n2[1]]))
    b.quad([(a0[0],yu+h,a0[1]),(b0[0],yv+h,b0[1]),(b1[0],yv+h,b1[1]),(a1[0],yu+h,a1[1])],PLAIN,c*1.0,np.array([0,1.0,0]))
# ---------------- điểm mốc ----------------
# ---------- Nhà hàng Thủy Tạ: dựng theo ảnh thật ----------
# Kích thước, vị trí (toạ độ map hồ, mép bám theo ô lưới 1 m để lưới đi lại khớp hình):
TT=dict(x0=-378.5,x1=-349.5,z0=541.5,z1=558.5,yd=3.0,     # sàn trên cọc; z0 là mép phía hồ (bắc), z1 là mép phía bờ (đảo vườn)
        bx0=-371.5,bx1=-350.5,bz0=546.5,bz1=554.5,gx0=-364.5,   # dưới mái: phòng kính (gx0..bx1) và hiên kính có mái (bx0..gx0), không vào được
        sx0=-363.5,sx1=-360.5,sz1=562.1,                  # bậc thang lối vào: từ mép sàn z1 xuống sân ở sz1
        mx=-366.5,ry0=6.2,ry1=6.55)                       # tim cột tháp; mặt dưới, mặt trên mái
def beam(b,p0,p1,w,col,cap=False):
    """thanh tiết diện vuông cạnh w nối hai điểm 3D"""
    p0=np.asarray(p0,float); p1=np.asarray(p1,float); d=p1-p0; L=np.linalg.norm(d)
    if L<1e-6: return
    d/=L; r=np.cross(d,[0,1.0,0])
    if np.linalg.norm(r)<1e-4: r=np.array([1.0,0,0])
    r/=np.linalg.norm(r); u=np.cross(r,d); h=w/2
    cs=[(-1,-1),(1,-1),(1,1),(-1,1)]
    for k in range(4):
        a_,c_=cs[k],cs[(k+1)%4]; oa=r*a_[0]*h+u*a_[1]*h; oc=r*c_[0]*h+u*c_[1]*h
        b.quad([p0+oa,p0+oc,p1+oc,p1+oa],PLAIN,col,(oa+oc))
    if cap:
        for p,sg in ((p0,-1),(p1,1)): b.quad([p+(r*x_+u*y_)*h for x_,y_ in cs],PLAIN,col,d*sg)
def rail(b,p0,p1,col,h=1.02,step=1.95,lamp_every=3,ends=True):
    """lan can trắng: trụ + tay vịn + thanh giữa; cứ lamp_every trụ có một trụ cao gắn đèn"""
    p0=np.asarray(p0,float); p1=np.asarray(p1,float); L=np.linalg.norm(p1-p0); n=max(1,int(round(L/step)))
    for k in range(n+1):
        if not ends and k in (0,n): continue
        q=p0+(p1-p0)*k/n; tall=lamp_every and k%lamp_every==0
        beam(b,q,q+np.array([0,2.05 if tall else h+0.06,0]),0.09,col)
        if tall: b.box((q[0],q[2]),(1,0),0.13,0.13,q[1]+2.05,q[1]+2.3,lin('#fffdf2'))
    for hh,w_ in ((h,0.08),(h*0.52,0.05)): beam(b,p0+[0,hh,0],p1+[0,hh,0],w_,col)
def extrude(b,pts2,y0,y1,col,tile=PLAIN,top=True,bottom=False,topcol=None):
    """dựng khối từ đa giác mặt bằng (x,z)"""
    pts2=[np.asarray(p,float) for p in pts2]; n=len(pts2); cen=np.mean(pts2,0)
    for k in range(n):
        a_,c_=pts2[k],pts2[(k+1)%n]; m=(a_+c_)/2-cen
        b.quad([(a_[0],y0,a_[1]),(c_[0],y0,c_[1]),(c_[0],y1,c_[1]),(a_[0],y1,a_[1])],tile,col,np.array([m[0],0,m[1]]))
    if top: b.flat(pts2,y1,topcol if topcol is not None else col,tile,True)
    if bottom: b.flat(pts2,y0,col,tile,False)
def rrect(x0,x1,z0,z1,r=1.0,n=5):
    """hình chữ nhật bo góc"""
    out=[]
    for cx,cz,a0 in ((x1-r,z1-r,0),(x0+r,z1-r,90),(x0+r,z0+r,180),(x1-r,z0+r,270)):
        for k in range(n+1): a=math.radians(a0+90*k/n); out.append((cx+r*math.cos(a),cz+r*math.sin(a)))
    return out
def table_set(b,x,z,y,W,seed=0.0,n=2):
    b.prism((x,z),0.07,0.07,y,y+0.7,5,W,cap=False); b.prism((x,z),0.5,0.5,y+0.7,y+0.76,8,W)
    for k in range(n):
        a=seed+k*2*math.pi/n; ax=np.array([math.cos(a),math.sin(a)]); c=np.array([x,z])+ax*0.82
        b.box(c,ax,0.22,0.22,y+0.38,y+0.45,W); b.box(c+ax*0.2,ax,0.03,0.22,y+0.45,y+0.92,W)
        for sx,sz in ((-0.18,-0.18),(-0.18,0.18),(0.18,-0.18),(0.18,0.18)): b.box(c+ax*sx+np.array([-ax[1],ax[0]])*sz,ax,0.02,0.02,y,y+0.38,W,top=False)
def lounger(b,x,z,y,W,face=(0,-1)):
    ax=np.asarray(face,float); c=np.array([x,z]); b.box(c,ax,0.5,0.3,y+0.3,y+0.37,W); b.box(c-ax*0.55,ax,0.05,0.3,y+0.37,y+0.85,W)
    for sx in (-0.4,0.4): b.box(c+ax*sx,ax,0.03,0.28,y,y+0.3,W,top=False)
def thuy_ta(b,yg):
    """Nhà hàng Thủy Tạ. yg: cao độ sân trước bậc thang. Trả về dict: solid (khối không vào được), deck (đa giác sàn đi được, cao độ),
    stair (đa giác bậc thang, hàm cao độ theo z), block (các đa giác chặn thêm trên sàn)."""
    T=TT; x0,x1,z0,z1,yd=T['x0'],T['x1'],T['z0'],T['z1'],T['yd']; bx0,bx1,bz0,bz1,gx0=T['bx0'],T['bx1'],T['bz0'],T['bz1'],T['gx0']
    sx0,sx1,sz1,mx,ry0,ry1=T['sx0'],T['sx1'],T['sz1'],T['mx'],T['ry0'],T['ry1']
    W=lin('#f8f7f2'); W2=lin('#ecebe4'); FL=lin('#dcd8cc'); GL=lin('#d6ecf2'); DK=lin('#2a3840'); E=(1,0); UP=np.array([0,1.0,0]); blocks=[]
    cx=(x0+x1)/2; cz=(z0+z1)/2
    # 1) cọc + sàn
    for x in np.linspace(x0+0.6,x1-0.6,7):
        for z in (z0+0.5,547.3,552.9,z1-0.5): b.box((x,z),E,0.17,0.17,-1.5,yd-0.3,W2,top=False)
    b.box((cx,cz),E,(x1-x0)/2,(z1-z0)/2,yd-0.32,yd,W,topcol=FL); b.quad([(x0,yd-0.32,z0),(x1,yd-0.32,z0),(x1,yd-0.32,z1),(x0,yd-0.32,z1)],PLAIN,W2,-UP)
    # 2) tầng dưới sàn (kho, bến thuyền) + sàn bến sát mặt nước
    b.box((-361.0,551.0),E,7.0,5.0,0.95,yd-0.32,W2,top=False)
    for xa,xb in ((-367.0,-363.2),(-362.4,-358.6),(-357.8,-354.6)): b.quad([(xa,1.55,545.97),(xb,1.55,545.97),(xb,2.2,545.97),(xa,2.2,545.97)],(2,1),DK,np.array([0,0,-1.0]))
    b.box((-362.5,543.0),E,10.5,3.2,0.68,0.88,W2,topcol=FL)
    for x in np.linspace(-372.4,-352.6,6): b.box((x,540.1),E,0.13,0.13,-1.5,0.68,W2,top=False)
    for x,dx in ((mx+3.6,1),(mx-3.6,-1)):                 # hai thang từ sàn xuống bến, phía ngoài lan can bắc
        za=z0-0.55; top=np.array([x,yd,za]); bot=np.array([x+dx*3.0,0.9,za])
        for dz in (-0.45,0.45): beam(b,top+[0,0,dz],bot+[0,0,dz],0.14,W)
        for k in range(1,8): q=top+(bot-top)*k/8; b.box((q[0],za),E,0.17,0.45,q[1]-0.04,q[1]+0.02,W)
        rail(b,top+[0,0,-0.5],bot+[0,0,-0.5],W,h=0.9,step=1.4,lamp_every=0)
    # 3) lan can quanh sàn
    i_=0.14
    for p,q in (((x0+i_,z0+i_),(x1-i_,z0+i_)),((x0+i_,z0+i_),(x0+i_,z1-i_)),((x1-i_,z0+i_),(x1-i_,z1-i_)),((x0+i_,z1-i_),(sx0-0.3,z1-i_)),((sx1+0.3,z1-i_),(x1-i_,z1-i_))):
        rail(b,(p[0],yd,p[1]),(q[0],yd,q[1]),W)
    # 4) phòng kính: chân tường, kính giữa các trụ, dầm đầu tường
    def wall(pa,pb,nh,door=None,glass=(3,4),ybase=0.5,ytop=ry0-0.45,solid=False):
        pa=np.asarray(pa,float); pb=np.asarray(pb,float); L=np.hypot(*(pb-pa)); d=(pb-pa)/L; nb=max(1,int(round(L/2.8))); n3=np.array([nh[0],0,nh[1]])
        Q=lambda t,y: (pa[0]+d[0]*t,y,pa[1]+d[1]*t)
        b.quad([Q(0,yd),Q(L,yd),Q(L,yd+ybase),Q(0,yd+ybase)],PLAIN,W,n3); b.quad([Q(0,ytop),Q(L,ytop),Q(L,ry0),Q(0,ry0)],PLAIN,W,n3)
        for k in range(nb):
            t0=L*k/nb; t1=L*(k+1)/nb; isdoor=door is not None and t0<=door<t1
            b.quad([Q(t0+0.14,yd+(0.0 if isdoor else ybase)),Q(t1-0.14,yd+(0.0 if isdoor else ybase)),Q(t1-0.14,ytop),Q(t0+0.14,ytop)],glass,DK if isdoor else (W if solid else GL),n3)
        for k in range(nb+1):
            t=L*k/nb; c=pa+d*t+np.asarray(nh,float)*0.04; b.box(c,d,0.14,0.07,yd,ry0,W,top=False)
    wall((gx0,bz0),(bx1,bz0),(0,-1)); wall((bx1,bz0),(bx1,bz1),(1,0)); wall((gx0,bz1),(bx1,bz1),(0,1),door=((sx0+sx1)/2-gx0)); wall((gx0,bz0),(gx0,bz1),(-1,0))
    # hiên kính có mái phía tây: cột mảnh, vách kính thấp, bàn ghế
    for x in (bx0,(bx0+gx0)/2):
        for z in (bz0,bz1): b.box((x,z),E,0.13,0.13,yd,ry0,W,top=False)
    for pa,pb,nh in (((bx0,bz0),(gx0,bz0),(0,-1)),((bx0,bz0),(bx0,bz1),(-1,0)),((bx0,bz1),(gx0,bz1),(0,1))):
        pa=np.array(pa,float); pb=np.array(pb,float); n3=np.array([nh[0],0,nh[1]])
        b.quad([(pa[0],yd,pa[1]),(pb[0],yd,pb[1]),(pb[0],yd+0.35,pb[1]),(pa[0],yd+0.35,pa[1])],PLAIN,W,n3); b.quad([(pa[0],yd+0.35,pa[1]),(pb[0],yd+0.35,pb[1]),(pb[0],yd+1.35,pb[1]),(pa[0],yd+1.35,pa[1])],(3,4),GL,n3)
        beam(b,(pa[0],yd+1.37,pa[1]),(pb[0],yd+1.37,pb[1]),0.07,W)
    for k,(x,z) in enumerate(((-369.6,548.4),(-366.4,548.6),(-369.6,551.4),(-366.4,551.2),(-368.0,553.4))): table_set(b,x,z,yd,W,seed=k*0.7,n=3)
    # 5) mái bằng đua rộng, bo góc
    rx0,rx1,rz0,rz1=bx0-1.2,bx1+1.2,bz0-1.2,bz1+1.2
    extrude(b,rrect(rx0,rx1,rz0,rz1,1.1),ry0,ry1,W,bottom=True)
    # 6) trên mái: khối giật cấp phía hồ, vòm, đầu hồi lượn sóng phía bờ có chữ THUỶ.TẠ
    bxc=-365.5
    for hx,hz,ya,yb in ((4.6,1.45,ry1,7.35),(3.3,1.2,7.35,8.0),(2.0,0.95,8.0,8.6)): b.box((bxc,rz0+2.7),E,hx,hz,ya,yb,W)
    VA=lin('#cfc8da'); vx0,vx1,vz0,vz1,rise=-360.0,-354.4,bz0-0.2,bz1+0.2,0.95; hw=(vx1-vx0)/2; vc=(vx0+vx1)/2; R=(hw*hw+rise*rise)/(2*rise); a0=math.asin(hw/R); N=10
    prof=[(vc+R*math.sin(-a0+2*a0*k/N),ry1+R*math.cos(-a0+2*a0*k/N)-(R-rise)) for k in range(N+1)]
    for k in range(N):
        (xa,ya),(xb,yb)=prof[k],prof[k+1]; b.quad([(xa,ya,vz0),(xb,yb,vz0),(xb,yb,vz1),(xa,ya,vz1)],PLAIN,VA,np.array([(xa+xb)/2-vc,R*0.6,0]))
        for z,sg in ((vz0,-1),(vz1,1)): b.tri([(xa,ya,z),(xb,yb,z),(vc,ry1,z)],[tile_uv(PLAIN,.5,.5)]*3,W,np.array([0,0,sg*1.0]))
    def gable(x):                                          # đầu hồi: đoạn giữa cao, lượn xuống hai vai
        x=abs(x)
        if x<=2.3: return 1.55
        if x<=4.0: return 0.5+1.05*(0.5+0.5*math.cos((x-2.3)/1.7*math.pi))
        return 0.5 if x<=6.1 else 0.3
    gcx=(sx0+sx1)/2; gz=rz1-0.45; xs=np.linspace(-7.0,7.0,57)
    for k in range(len(xs)-1):
        xa,xb=gcx+xs[k],gcx+xs[k+1]; ha,hb=gable(xs[k]),gable(xs[k+1])
        for z,sg in ((gz+0.2,1),(gz-0.2,-1)): b.quad([(xa,ry1,z),(xb,ry1,z),(xb,ry1+hb,z),(xa,ry1+ha,z)],PLAIN,W,np.array([0,0,sg*1.0]))
        b.quad([(xa,ry1+ha,gz-0.2),(xb,ry1+hb,gz-0.2),(xb,ry1+hb,gz+0.2),(xa,ry1+ha,gz+0.2)],PLAIN,W,UP)
    b.quad([(gcx-2.15,ry1+0.38,gz+0.215),(gcx+2.15,ry1+0.38,gz+0.215),(gcx+2.15,ry1+1.24,gz+0.215),(gcx-2.15,ry1+1.24,gz+0.215)],(3,3),(1,1,1),np.array([0,0,1.0]),st=[(0,0.6),(1,0.6),(1,0.4),(0,0.4)])     # nhìn từ phía bờ (nam): tây bên trái
    # giỏ hoa treo dưới mái hiên phía bờ
    for k,x in enumerate(np.arange(bx0+0.8,bx1-0.3,1.55)):
        if sx0-0.4<x<sx1+0.4: continue
        b.prism((x,rz1-0.3),0.3,0.16,ry0-1.05,ry0-0.62,6,lin('#2f6b38' if k%2 else '#3c7a3f'),capcol=lin('#c8433a' if k%3 else '#e9e4d8')); beam(b,(x,ry0-0.62,rz1-0.3),(x,ry0,rz1-0.3),0.025,W)
    # 7) tháp: khung chữ A (hai chân thang) ở mép sàn phía hồ, trên là cột thang đôi mang bảng
    mz=z0+0.42; ya=9.0
    for sg in (-1,1):
        f0=np.array([mx+sg*3.0,yd,mz]); t0=np.array([mx+sg*0.62,ya,mz]); d=(t0-f0)/np.linalg.norm(t0-f0); o=np.array([-sg*0.52,0,0])
        beam(b,f0,t0,0.14,W); beam(b,f0+o,t0+o*0.2,0.12,W)
        for k in range(1,11): t=k/11; beam(b,f0+(t0-f0)*t,f0+o+(t0+o*0.2-f0-o)*t,0.06,W)
        beam(b,t0,(mx+sg*0.62,8.55,rz0+2.7),0.1,W)                                      # thanh giằng về khối giật cấp
    b.box((mx,mz),E,1.25,0.6,ya-0.06,ya+0.06,W)
    for sg in (-1,1): beam(b,(mx+sg*0.62,ya,mz),(mx+sg*0.62,14.25,mz),0.13,W)
    for k in range(1,8): y=ya+k*0.5; beam(b,(mx-0.62,y,mz),(mx+0.62,y,mz),0.055,W)
    b.box((mx,mz),E,0.95,0.45,11.5,11.58,W)
    for sg in (-1,1): beam(b,(mx+sg*1.25,ya+0.06,mz-0.55),(mx+sg*1.25,ya+0.9,mz-0.55),0.05,W)
    beam(b,(mx-1.25,ya+0.9,mz-0.55),(mx+1.25,ya+0.9,mz-0.55),0.05,W)
    for sg in (-1,1):                                                                   # bảng trên đỉnh (hai mặt): nền lam, vạt lục
        z=mz+sg*0.075; n3=np.array([0,0,sg*1.0])
        b.quad([(mx-0.56,13.0,z),(mx+0.56,13.0,z),(mx+0.56,14.12,z),(mx-0.56,14.12,z)],PLAIN,lin('#2b72b9'),n3)
        b.tri([(mx-0.56,13.0,z+sg*0.004),(mx+0.56,13.0,z+sg*0.004),(mx+0.56,13.56,z+sg*0.004)],[tile_uv(PLAIN,.5,.5)]*3,lin('#58b368'),n3)
    # 8) bậc thang lối vào (granitô hồng giữa, xanh nhạt hai bên), lan can đặc trắng, bồn cây
    nst=10; rise=(yd-yg)/nst; run=(sz1-z1)/nst; PK=lin('#c9938f'); GR=lin('#bcc8b4')
    for k in range(nst):
        zc=z1+(k+0.5)*run; ytop=yd-(k+1)*rise                 # bậc k: thấp hơn sàn k+1 cổ bậc; bậc cuối ngang sân
        for xa,xb,col in ((sx0,sx0+0.85,GR),(sx0+0.85,sx1-0.85,PK),(sx1-0.85,sx1,GR)): b.box(((xa+xb)/2,zc),E,(xb-xa)/2,run/2,min(yg,ytop)-0.9,ytop,W2,topcol=col)
    for x in (sx0-0.16,sx1+0.16):
        for dx in (-0.16,0.16):
            b.quad([(x+dx,yg-0.5,sz1+0.3),(x+dx,yd-0.4,z1),(x+dx,yd+0.95,z1),(x+dx,yg+0.95,sz1+0.3)],PLAIN,W,np.array([dx,0,0]))
        b.quad([(x-0.16,yd+0.95,z1),(x+0.16,yd+0.95,z1),(x+0.16,yg+0.95,sz1+0.3),(x-0.16,yg+0.95,sz1+0.3)],PLAIN,W,UP)
        b.quad([(x-0.16,yg-0.5,sz1+0.3),(x+0.16,yg-0.5,sz1+0.3),(x+0.16,yg+0.95,sz1+0.3),(x-0.16,yg+0.95,sz1+0.3)],PLAIN,W,np.array([0,0,1.0]))
    HG=lin('#3f7d3a'); HG2=lin('#56964a')
    for x in (sx0-2.3,sx1+2.3):
        b.prism((x,sz1-0.9),1.25,1.25,yg-0.6,yg+0.4,10,lin('#b9b3a4'),STONE,capcol=lin('#8a7f6a')); b.prism((x,sz1-0.9),0.95,1.0,yg+0.4,yg+1.25,10,HG,cap=False); b.prism((x,sz1-0.9),1.0,0.55,yg+1.25,yg+1.7,10,HG2,capcol=HG2)
    for xa,xb in ((bx0,sx0-0.45),(sx1+0.45,bx1)):       # bồn hoa dài sát lan can phía bờ
        b.box(((xa+xb)/2,z1-0.62),E,(xb-xa)/2,0.42,yd,yd+0.55,W,topcol=(1,1,1),toptile=(6,1)); blocks.append(Polygon([(xa,z1-1.0),(xb,z1-1.0),(xb,z1+1.0),(xa,z1+1.0)]))
    blocks.append(Polygon([(x0,z1-1.0),(bx0,z1-1.0),(bx0,z1+1.0),(x0,z1+1.0)])); blocks.append(Polygon([(bx1,z1-1.0),(x1,z1-1.0),(x1,z1+1.0),(bx1,z1+1.0)]))
    blocks.append(Polygon([(x0-0.5,z1,),(sx0,z1),(sx0,sz1+0.4),(sx0-1.0,sz1+0.4),(sx0-1.0,z1+1.0),(x0-0.5,z1+1.0)])); blocks.append(Polygon([(sx1,z1),(x1+0.5,z1),(x1+0.5,z1+1.0),(sx1+1.0,z1+1.0),(sx1+1.0,sz1+0.4),(sx1,sz1+0.4)]))
    # 9) ghế nằm trắng dọc lan can phía hồ, bàn ghế trên sân lộ thiên phía tây
    for x in np.arange(x0+2.2,x1-1.2,2.3):
        if abs(x-(mx+3.0))<1.2 or abs(x-(mx-3.0))<1.2: continue
        lounger(b,x,z0+0.95,yd,W)
    blocks.append(Polygon([(x0,z0),(x1,z0),(x1,z0+1.0),(x0,z0+1.0)]))
    for k,z in enumerate((545.0,549.0,553.0)): table_set(b,x0+1.5,z,yd,W,seed=k*1.1,n=3); blocks.append(Point(x0+1.5,z).buffer(0.45))
    solid=Polygon([(bx0,bz0),(bx1,bz0),(bx1,bz1),(bx0,bz1)])
    deck=Polygon([(x0,z0),(x1,z0),(x1,z1),(x0,z1)]); stair=Polygon([(sx0,z1-1.0),(sx1,z1-1.0),(sx1,sz1+0.4),(sx0,sz1+0.4)])
    def stair_h(z): return float(np.clip(yd-(z-z1)/(sz1-z1)*(yd-yg),yg,yd))
    return dict(solid=solid,deck=(deck,yd),stair=(stair,stair_h),block=blocks)
def thanh_thuy(b,cx,cz,ax,y):
    """Nhà hàng Thanh Thủy: nhà kính một tầng mái tím, hiên gỗ nhô ra hồ"""
    ax=np.asarray(ax,float); az=np.array([-ax[1],ax[0]]); V=lin('#7b4fa3'); W=lin('#f3eef6'); P=lambda u,v: np.array([cx,cz])+ax*u+az*v
    b.box(P(0,4),ax,19,11,y-0.3,y,lin('#8a6a48'))
    cs=[P(-15,-5),P(15,-5),P(15,5),P(-15,5)]
    for k in range(4):
        a,c=cs[k],cs[(k+1)%4]; L=np.hypot(*(c-a)); nb=max(1,int(round(L/3.0)))
        for q in range(nb):
            q0=a+(c-a)*q/nb; q1=a+(c-a)*(q+1)/nb; b.quad([(q0[0],y,q0[1]),(q1[0],y,q1[1]),(q1[0],y+3.8,q1[1]),(q0[0],y+3.8,q0[1])],(3,4),W)
    pe=[P(-16.5,-6.5),P(16.5,-6.5),P(16.5,6.5),P(-16.5,6.5)]; pi=[P(-9,-1),P(9,-1),P(9,1),P(-9,1)]
    for k in range(4):
        j=(k+1)%4; b.quad([(pe[k][0],y+3.8,pe[k][1]),(pe[j][0],y+3.8,pe[j][1]),(pi[j][0],y+6.4,pi[j][1]),(pi[k][0],y+6.4,pi[k][1])],ROOFT,V,np.array([0,1.0,0]))
    b.flat(pi,y+6.4,V*0.9)
    m=P(0,-6.6); w=4.2; b.quad([(m[0]-ax[0]*w,y+4.0,m[1]-ax[1]*w),(m[0]+ax[0]*w,y+4.0,m[1]+ax[1]*w),(m[0]+ax[0]*w,y+5.5,m[1]+ax[1]*w),(m[0]-ax[0]*w,y+5.5,m[1]-ax[1]*w)],(2,3),(1,1,1),np.array([-az[0],0,-az[1]]))
    for u in np.linspace(-18.5,18.5,13): b.box(P(u,14.7),ax,0.06,0.06,y,y+0.95,W,top=False)
    b.box(P(0,14.7),ax,18.6,0.05,y+0.9,y+1.0,W)
    for u in np.linspace(-16,16,6):
        for v in (0,8,14): b.prism(P(u,v),0.2,0.2,-1.2,y-0.3,5,lin('#6d5238'),cap=False)
    return Polygon([P(-19,-7),P(19,-7),P(19,15),P(-19,15)])
def da_quy(b,cx,cz,y,R=17.0):
    """Nhà hát Hoa Dã Quỳ (dáng khái quát): khối kính tròn, vòng cánh hoa vàng xoè nghiêng, nhuỵ nâu"""
    Y=lin('#f2c230'); n=16
    b.prism((cx,cz),R*0.72,R*0.78,y,y+9,n,lin('#bfe0d8'),(2,4))
    for k in range(n):
        a0=2*math.pi*k/n; a1=2*math.pi*(k+0.86)/n; am=(a0+a1)/2
        p0=(cx+R*0.78*math.cos(a0),y+1.0,cz+R*0.78*math.sin(a0)); p1=(cx+R*0.78*math.cos(a1),y+1.0,cz+R*0.78*math.sin(a1)); tip=(cx+R*1.25*math.cos(am),y+15.5,cz+R*1.25*math.sin(am))
        m0=(cx+R*1.02*math.cos(a0-0.02),y+9.5,cz+R*1.02*math.sin(a0-0.02)); m1=(cx+R*1.02*math.cos(a1+0.02),y+9.5,cz+R*1.02*math.sin(a1+0.02)); nh=np.array([math.cos(am),0.2,math.sin(am)])
        b.quad([p0,p1,m1,m0],(7,0),Y,nh); b.tri([m0,m1,tip],[tile_uv((7,0),0,1),tile_uv((7,0),1,1),tile_uv((7,0),.5,0)],Y,nh)
    b.prism((cx,cz),R*0.78,R*0.3,y+9,y+12.5,n,lin('#8a5a2b'),capcol=lin('#6d4520'))
    return Point(cx,cz).buffer(R*0.82,quad_segs=4)
def atiso(b,cx,cz,y,R=8.5):
    """Nụ hoa Atiso (dáng khái quát): búp kính xanh nhiều lớp"""
    Gc=lin('#9be8ae'); n=10; prof=[(0,R*0.8),(4,R),(8.5,R*0.92),(13,R*0.6),(16.5,R*0.22)]
    for (h0,r0),(h1,r1) in zip(prof,prof[1:]): b.prism((cx,cz),r0,r1,y+h0,y+h1,n,Gc*(0.85+0.15*(h0/16)),(2,4),cap=False,rot=0.3*h0)
    b.prism((cx,cz),R*0.22,0.0,y+16.5,y+18.2,n,Gc,cap=False)
    return Point(cx,cz).buffer(R,quad_segs=4)
def gate(b,cx,cz,ax,y,W=9.0):
    """Cổng Vườn hoa thành phố: hai trụ, xà ngang mang bảng tên, giàn hoa"""
    ax=np.asarray(ax,float); az=np.array([-ax[1],ax[0]]); c=lin('#f4efe4')
    for s in (-1,1): b.box((cx+ax[0]*s*W/2,cz+ax[1]*s*W/2),ax,0.7,0.7,y,y+5.4,c)
    b.box((cx,cz),ax,W/2+1.0,0.5,y+5.4,y+6.3,c)
    for sgn in (1,-1):
        m=np.array([cx,cz])+az*sgn*0.52; w=W/2-0.2
        b.quad([(m[0]-ax[0]*w,y+3.9,m[1]-ax[1]*w),(m[0]+ax[0]*w,y+3.9,m[1]+ax[1]*w),(m[0]+ax[0]*w,y+5.35,m[1]+ax[1]*w),(m[0]-ax[0]*w,y+5.35,m[1]-ax[1]*w)],(4,4),(1,1,1),np.array([az[0]*sgn,0,az[1]*sgn]))
    b.box((cx,cz),ax,W/2+1.4,0.9,y+6.3,y+6.75,lin('#ffffff'),(6,1),toptile=(6,1))
def gazebo(b,cx,cz,y,r=3.4):
    c=lin('#f4efe4'); b.prism((cx,cz),r+0.6,r+0.6,y,y+0.35,8,lin('#d8d2c4'))
    for k in range(8):
        a=2*math.pi*k/8; b.prism((cx+r*math.cos(a),cz+r*math.sin(a)),0.14,0.14,y+0.35,y+3.2,5,c,cap=False)
    b.prism((cx,cz),r+0.9,0.25,y+3.2,y+5.0,8,lin('#b4553c'),ROOFT,cap=False); b.prism((cx,cz),0.25,0.0,y+5.0,y+5.7,6,lin('#b4553c'),cap=False)
