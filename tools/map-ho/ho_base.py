# Map 3 "Hồ Xuân Hương": phần nền chung (dữ liệu, lưới cao độ, phân vùng mặt đất)
# Dữ liệu bản đồ © OpenStreetMap contributors (ODbL); cao độ: Terrarium (SRTM). Toạ độ: x đông, z nam, mét; y = 0 là mặt nước hồ.
import json, math, os, numpy as np
from shapely.geometry import Polygon, LineString, Point, MultiPolygon, box
from shapely.ops import unary_union
import shapely
from scipy import ndimage
from PIL import Image, ImageDraw
HERE=os.path.dirname(os.path.abspath(__file__))
D=json.load(open(os.path.join(HERE,'osm_ho.json'),encoding='utf-8'))
X0,X1,Z0,Z1=-940.0,940.0,-790.0,790.0
NX=int(X1-X0)+1; NZ=int(Z1-Z0)+1                      # lưới 1 m, ô (i,j) tại x=X0+i, z=Z0+j
BB=box(X0,Z0,X1,Z1)
def smooth(a,b,t): t=np.clip((t-a)/(b-a),0,1); return t*t*(3-2*t)
def rast(geom,val=1,img=None):
    """tô (Multi)Polygon lên lưới 1 m -> mảng bool"""
    im=img or Image.new('L',(NX,NZ),0); dr=ImageDraw.Draw(im)
    gs=[geom] if geom.geom_type=='Polygon' else [g for g in getattr(geom,'geoms',[]) if g.geom_type=='Polygon']
    for g in gs:
        if g.is_empty: continue
        dr.polygon([(x-X0,z-Z0) for x,z in g.exterior.coords],fill=val)
        for r in g.interiors: dr.polygon([(x-X0,z-Z0) for x,z in r.coords],fill=0)
    return im if img is not None else np.array(im)>0
def bil(A,x,z):
    fx=np.clip(np.asarray(x,float)-X0,0,NX-1.001); fz=np.clip(np.asarray(z,float)-Z0,0,NZ-1.001); i=fx.astype(int); j=fz.astype(int); u=fx-i; v=fz-j
    return (A[j,i]*(1-u)+A[j,i+1]*u)*(1-v)+(A[j+1,i]*(1-u)+A[j+1,i+1]*u)*v
def poly(p,line_w=3.6):
    if len(p)<4: return LineString(p).buffer(line_w,cap_style='flat') if len(p)>=2 else Polygon()     # cầu tàu vẽ bằng đường thẳng
    g=Polygon(p)
    return g if g.is_valid else g.buffer(0)
LAKE=Polygon(D['lake'][0],[i for i in D['islands']]).buffer(0)
# ---- đường ----
RW={'p':14.0,'s':12.0,'t':9.0,'r':7.0,'l':5.5,'v':4.5,'d':6.0,'f':2.6,'a':1.8,'x':2.6}      # bề rộng mặt đường
SW={'p':3.5,'s':3.5,'t':2.2,'r':1.4,'l':0,'v':0,'d':0,'f':0,'a':0,'x':0}                    # bề rộng vỉa hè mỗi bên
ROADS=[]
for r in D['roads']:
    if r['tunnel'] or len(r['p'])<2: continue
    ls=LineString(r['p']).intersection(BB.buffer(40))
    for g in ([ls] if ls.geom_type=='LineString' else getattr(ls,'geoms',[])):
        if g.geom_type=='LineString' and g.length>4: ROADS.append(dict(c=r['c'],name=r['name'],bridge=r['bridge'],rb=r['rb'],oneway=r['oneway'],ls=g))
CAR='pstrlv'
def build_height():
    d=D['dem']; G=np.array(d['h']).reshape(d['nz'],d['nx'])
    gx=(X0+np.arange(NX)-d['x0'])/d['step']; gz=(Z0+np.arange(NZ)-d['z0'])/d['step']
    base=ndimage.map_coordinates(G,np.meshgrid(gz,gx,indexing='ij'),order=1,mode='nearest'); base=ndimage.gaussian_filter(base,22)
    lake=rast(LAKE); WL=float(np.median(base[lake])); base=base-WL
    dl=ndimage.distance_transform_edt(~lake)
    ysh=1.25+0.012*np.minimum(dl,80.0); w=smooth(40,150,dl)
    H=(1-w)*ysh+w*np.maximum(base*0.92,ysh)
    H=ndimage.gaussian_filter(H,3)
    # mặt đường: cao độ tim đường (làm mượt dọc tuyến) lan ra hết bề rộng rồi hoà vào địa hình
    Hs=ndimage.gaussian_filter(H,9)
    hc=np.full((NZ,NX),np.nan); rc=np.zeros((NZ,NX))
    for r in sorted(ROADS,key=lambda r:'xafdvlrtsp'.index(r['c'])):
        L=r['ls'].length; n=max(2,int(L/1.0)+1); pts=np.array([r['ls'].interpolate(t).coords[0] for t in np.linspace(0,L,n)])
        hh=bil(Hs,pts[:,0],pts[:,1]); k=max(3,int((40 if r['c'] in 'pst' else 18)))|1
        if n>k: pad=np.r_[np.full(k//2,hh[0]),hh,np.full(k//2,hh[-1])]; hh=np.convolve(pad,np.ones(k)/k,'valid')
        i=np.round(pts[:,0]-X0).astype(int); j=np.round(pts[:,1]-Z0).astype(int); ok=(i>=0)&(i<NX)&(j>=0)&(j<NZ)
        hc[j[ok],i[ok]]=hh[ok]; rc[j[ok],i[ok]]=RW[r['c']]/2+SW[r['c']]+(1.0 if r['c'] in CAR else 0.3)
    has=~np.isnan(hc); dist,(jj,ii)=ndimage.distance_transform_edt(~has,return_indices=True)
    Hr=hc[jj,ii]; R=rc[jj,ii]; wr=1-smooth(0,1,(dist-R)/np.where(R>4,12.0,5.0))
    H=wr*Hr+(1-wr)*H
    return H,lake,dl,WL                                   # H liên tục cả dưới mặt hồ (theo mặt bờ); mặt nước dựng riêng ở y = 0
def regions(H,first=(),extra_ped=(),extra_water=(),cut_ped=None):
    """chia mặt đất thành các vùng không chồng nhau: [(nhãn, Polygon)]; first: các vùng ưu tiên trên hết; extra_ped: mảng lát thêm;
    extra_water: mặt nước thêm (cửa nước và bể dưới cầu Ông Đạo); cut_ped: vùng bỏ lối lát (lối đi bộ OSM nằm trong chỗ nay là nước)"""
    Q=dict(quad_segs=2)
    carr=unary_union([r['ls'].buffer(RW[r['c']]/2,**Q) for r in ROADS if r['c'] in CAR])
    walk=unary_union([r['ls'].buffer(RW[r['c']]/2+SW[r['c']],**Q) for r in ROADS if SW[r['c']]>0])
    ped=unary_union([r['ls'].buffer((max(RW[r['c']],6.0) if r['bridge'] else RW[r['c']])/2,**Q) for r in ROADS if r['c'] in 'dfx']+[poly(a['p']) for a in D['areas'] if a['t']=='z']+list(extra_ped))     # 'z': quảng trường lát
    if cut_ped is not None: ped=ped.difference(cut_ped)
    dirt=unary_union([r['ls'].buffer(RW[r['c']]/2,**Q) for r in ROADS if r['c']=='a'])
    A={}
    for a in D['areas']:
        g=poly(a['p'])
        if not g.is_empty: A.setdefault(a['t'],[]).append(g)
    U=lambda k: unary_union(A.get(k,[])) if A.get(k) else Polygon()
    decks=unary_union([U('e').buffer(1.2),U('j').buffer(1.5)])
    ponds=U('w').difference(LAKE.buffer(2)); fount=U('u')
    water=unary_union([LAKE,ponds,fount]+list(extra_water)).difference(unary_union([carr,walk,ped,decks]).buffer(0.01))
    blds=unary_union([poly(b['p']) for b in D['buildings']]).difference(unary_union([carr,walk]).buffer(0.01))
    bunk=unary_union([Point(x,z).buffer(max(2.5,r*0.75),quad_segs=3) for x,z,r in D['bunkers']])
    bank=LAKE.buffer(55).difference(LAKE)
    order=list(first)+[('water',water),('carr',carr),('walk',walk),('deck',decks),('ped',ped),('bld',blds),('park_k',U('k')),('flower',U('b')),('sand',bunk.intersection(U('o')) if not U('o').is_empty else bunk),
           ('dirt',dirt),('play',U('y')),('pitch',unary_union([U('i'),U('t')])),('garden',U('g')),('park',unary_union([U('p'),U('m')])),('golf',U('o')),('forest',U('f')),('grass',U('r')),('bank',bank)]
    out=[]; rem=BB
    for lab,g in order:
        if g.is_empty: continue
        g=g.intersection(rem)
        if g.is_empty: continue
        g=g.buffer(0); rem=rem.difference(g)
        for q in ([g] if g.geom_type=='Polygon' else g.geoms):
            if q.geom_type=='Polygon' and q.area>0.6: out.append((lab,q))
    for q in ([rem] if rem.geom_type=='Polygon' else rem.geoms):
        if q.geom_type=='Polygon' and q.area>0.6: out.append(('land',q))
    return out
