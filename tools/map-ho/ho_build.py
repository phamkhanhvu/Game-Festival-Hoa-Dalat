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
def thuy_ta(b,cx,cz,ax,y):
    """Nhà hàng Thủy Tạ: khối trắng hai tầng trên sàn cọc ra mặt nước, băng cửa kính, mái bằng đua rộng, tháp nhỏ mang bảng tên"""
    ax=np.asarray(ax,float); az=np.array([-ax[1],ax[0]]); W=lin('#f7f5ef'); G=lin('#cfe3ea'); P=lambda u,v: np.array([cx,cz])+ax*u+az*v
    b.box(P(0,0),ax,17,8.5,y-0.35,y,lin('#d9d5ca'))                                   # sàn
    for u in np.linspace(-15,15,7):
        for v in (-7,0,7): b.prism(P(u,v),0.22,0.22,-1.2,y-0.35,5,lin('#bdb8ac'),cap=False)
    def glassband(u0,u1,v0,v1,y0,y1,tile):
        cs=[P(u0,v0),P(u1,v0),P(u1,v1),P(u0,v1)]
        for k in range(4):
            a,c=cs[k],cs[(k+1)%4]; L=np.hypot(*(c-a)); nb=max(1,int(round(L/3.2))); d=(c-a)/L; nh=np.array([d[1],0,-d[0]])
            for q in range(nb):
                q0=a+(c-a)*q/nb; q1=a+(c-a)*(q+1)/nb; b.quad([(q0[0],y0,q0[1]),(q1[0],y0,q1[1]),(q1[0],y1,q1[1]),(q0[0],y1,q0[1])],tile,W,None)
    glassband(-13,13,-6,6,y,y+3.6,(2,4)); b.box(P(0,0),ax,14.6,7.4,y+3.6,y+3.95,W)             # tầng trệt kính + mái đua
    glassband(-10,8,-5,5,y+3.95,y+7.2,(2,0)); b.box(P(-1,0),ax,10.6,6.2,y+7.2,y+7.55,W)         # tầng trên + mái đua
    b.box(P(10.5,-3.5),ax,2.0,2.0,y+3.95,y+10.2,W); b.box(P(10.5,-3.5),ax,2.6,2.6,y+10.2,y+10.5,W)   # tháp
    for sgn in (1,-1):
        m=P(10.5,-3.5)+az*sgn*2.06; t=ax; w=1.9
        b.quad([(m[0]-t[0]*w,y+8.1,m[1]-t[1]*w),(m[0]+t[0]*w,y+8.1,m[1]+t[1]*w),(m[0]+t[0]*w,y+9.9,m[1]+t[1]*w),(m[0]-t[0]*w,y+9.9,m[1]-t[1]*w)],(3,3),(1,1,1),np.array([az[0]*sgn,0,az[1]*sgn]))
    for u in np.linspace(-16.5,16.5,12):                                               # lan can sàn
        for v in (-8.2,8.2): b.box(P(u,v),ax,0.06,0.06,y,y+0.95,W,top=False)
    for v in (-8.2,8.2): b.box(P(0,v),ax,16.6,0.05,y+0.9,y+1.0,W)
    return Polygon([P(-17,-8.5),P(17,-8.5),P(17,8.5),P(-17,8.5)])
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
