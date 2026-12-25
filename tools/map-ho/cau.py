# Cầu Ông Đạo: cây cầu kiêm đập giữ nước hồ Xuân Hương trên đường Trần Quốc Toản, giữa bùng binh Chợ Mới và bùng binh phía đông.
# Trước 25.12.2026 đoạn này chỉ là đường đắp có tường thấp chạy dích dắc theo mép vỉa hè, sau tường còn một dải cỏ có cây rồi mới tới nước.
# Nay dựng thành cầu: 40 m ở chỗ suối Cam Ly chui qua (đoạn cống trong OSM), mặt hồ ăn sát mép vỉa hè phía hồ, phía hạ lưu có bể tiêu năng
# thấp hơn mặt hồ; hai bên có lan can con tiện với trụ đèn, mặt đập có ba vòm cống mỗi bên.
#
# Cách ghép vào gen_ho.py: mọi bước bố trí (cây, đèn, cỏ, ghế, điểm mốc) vẫn chạy trên các vùng CŨ để phần còn lại của bản đồ giữ nguyên từng vật;
# riêng lưới mặt đất ghi ra tệp, ô chặn của lưới đi lại và bước lọc cuối dùng các vùng MỚI (plan()['water'], ['cut'], ['links']).
import math, numpy as np
from shapely.geometry import LineString, Polygon, Point, box
from shapely.ops import linemerge, unary_union
import ho_base as B
from ho_mesh import lin, PLAIN, tile_uv
import ho_build as U

SPAN=40.0        # chiều dài cầu
FLARE=7.0        # cửa nước phía hồ loe thêm mỗi bên khi ra tới mặt hồ
BASIN=13.5       # bể tiêu năng phía hạ lưu: bề rộng tính từ mép vỉa hè
BASIN_Y=-1.2     # mực nước bể (mặt hồ là 0)
ARCH=(-7.2,0.0,7.2)   # ba vòm cống, tính từ tim cầu dọc theo đường

def plan():
    """hình học cầu theo tim đường Trần Quốc Toản; trả về dict các đa giác và hàm P(s, d): điểm ở lý trình s, cách tim đường d (dương về phía hồ)"""
    seg=[r['ls'] for r in B.ROADS if r['c']=='s' and not r['rb'] and r['ls'].within(box(-840,538,-742,628))]
    cl=linemerge(seg); assert cl.geom_type=='LineString',cl.geom_type
    c=list(cl.coords)
    if c[0][0]>c[-1][0]: cl=LineString(c[::-1])                      # lý trình tăng từ tây sang đông
    L=cl.length; s0=L/2
    for s in B.D['streams']:
        if s['tunnel']:
            x=LineString(s['p']).intersection(cl)
            if not x.is_empty: s0=float(cl.project(x if x.geom_type=='Point' else x.centroid))
    def frame(s):
        a=np.array(cl.interpolate(max(0.0,s-0.5)).coords[0]); b=np.array(cl.interpolate(min(L,s+0.5)).coords[0]); t=(b-a)/np.hypot(*(b-a)); return np.array(cl.interpolate(s).coords[0]),t,np.array([-t[1],t[0]])
    p0,t0,n0=frame(s0); sg=1.0 if B.LAKE.distance(Point(*(p0+n0*25)))<B.LAKE.distance(Point(*(p0-n0*25))) else -1.0
    def P(s,d): p,t,n=frame(s); return p+n*sg*d
    HW=B.RW['s']/2+B.SW['s']; h=SPAN/2
    # đa giác nước chờm vào vỉa hè 1 m (phần chờm bị vùng vỉa hè cắt đi) để không hở khe sát mép
    inlet=Polygon([P(s0-h,HW-1.0),P(s0+h,HW-1.0),P(s0+h+FLARE,HW+32),P(s0-h-FLARE,HW+32)])
    basin=Polygon([P(s0-h,-(HW-1.0)),P(s0+h,-(HW-1.0)),P(s0+h-5,-(HW+BASIN)),P(s0-h+5,-(HW+BASIN))])
    # lối lát song song phía hạ lưu bị bể cắt ngang: hai đầu bể có đoạn lát nối lối đó vào vỉa hè
    links=[Polygon([P(s0+k*(h+1.3),-(HW-0.5)),P(s0+k*(h+4.1),-(HW-0.5)),P(s0+k*(h+4.1),-(HW+5.6)),P(s0+k*(h+1.3),-(HW+5.6))]) for k in (-1,1)]
    lakeside=Polygon([P(s0-h-25,HW-1.0),P(s0+h+25,HW-1.0),P(s0+h+25,HW+75),P(s0-h-25,HW+75)])       # mặt hồ trước cầu (xem chỗ dùng trong gen_ho.py)
    return dict(cl=cl,L=L,s0=s0,HW=HW,P=P,frame=frame,sg=sg,inlet=inlet,basin=basin,lakeside=lakeside,water=[inlet,basin],cut=unary_union([inlet.buffer(0.3),basin.buffer(0.3)]),links=links,
                zone=unary_union([inlet,basin]),check=P(s0,HW-1.4))

def _span(buf,a,b,y,nout,col,post):
    """một nhịp lan can giữa hai trụ: bệ, con tiện, tay vịn; a, b là tim hai trụ trên mặt bằng"""
    a=np.asarray(a,float); b=np.asarray(b,float); Lg=float(np.hypot(*(b-a))); d=(b-a)/Lg; m=(a+b)/2; q=buf(m[0],m[1]); hx=Lg/2-post
    q.box(m,d,hx,0.17,y,y+0.22,col); q.box(m,d,hx,0.15,y+0.94,y+1.08,col)
    n=max(1,int(round((Lg-2*post)/0.5)))
    for k in range(n): q.box(m+d*(-hx+(k+0.5)*2*hx/n),d,0.055,0.055,y+0.22,y+0.94,col,top=False)

def _arch(q,c,d,nout,w,y0,ys,yt,col,off=0.05):
    """mảng vòm tối dán trên mặt tường: chân y0, chân vòm ys, đỉnh yt; c là điểm giữa trên mặt bằng, d là phương tường, nout hướng ra ngoài"""
    c=np.asarray(c,float)+np.asarray(nout,float)*off; pts=[(-w/2,y0),(w/2,y0)]+[(w/2*math.cos(a),ys+(yt-ys)*math.sin(a)) for a in np.linspace(0,math.pi,9)]
    P3=[(c[0]+d[0]*u,v,c[1]+d[1]*u) for u,v in pts]; nh=np.array([nout[0],0,nout[1]])
    for k in range(1,len(P3)-1): q.tri([P3[0],P3[k],P3[k+1]],[tile_uv(PLAIN,.5,.5)]*3,col,nh)

def build(pl,buf,buf2,hy):
    """lan can hai bên, gờ mặt cầu, trụ pin và vòm cống trên hai mặt đập, dòng tràn và lan can quanh bể;
    trả về (số nhịp lan can, các đoạn lan can [x0, z0, x1, z1] để game chặn người đi xuyên qua)"""
    P,s0,HW,sg=pl['P'],pl['s0'],pl['HW'],pl['sg']; h=SPAN/2; stone=lin('#ece7da'); pil=lin('#e2dccd'); fas=lin('#d3ccbc'); dark=lin('#1d2328'); lamp=lin('#fffdf2'); iron=lin('#2f3a3a'); foam=lin('#e9f4f7'); fall=lin('#bfe0ee')
    _,t,n=pl['frame'](s0); nl=n*sg; nbay=0; rails=[]
    for side in (1,-1):                                               # 1: phía hồ, -1: phía hạ lưu
        nout=nl*side; e=HW-0.24; ss=np.linspace(s0-h-0.5,s0+h+0.5,9)   # 8 nhịp, mỗi nhịp hơn 5 m
        ys=[hy(*P(s,side*(HW-0.6))) for s in ss]; rails.append([*P(ss[0],side*e),*P(ss[-1],side*e)])
        for k,s in enumerate(ss):
            c=P(s,side*e); q=buf2(c[0],c[1]); y=ys[k]; big=k%2==0   # trụ: trụ lớn ở hai đầu và cách nhịp, trên có đèn lồng
            q.box(c,t,0.24,0.24,y,y+(1.34 if big else 1.2),pil); q.box(c,t,0.3,0.3,y+(1.34 if big else 1.2),y+(1.42 if big else 1.27),stone)
            if big: U.beam(q,(c[0],y+1.42,c[1]),(c[0],y+2.2,c[1]),0.09,iron); q.box(c,t,0.17,0.17,y+2.2,y+2.56,lamp); q.box(c,t,0.21,0.21,y+2.56,y+2.62,iron)
            if k: _span(buf2,P(ss[k-1],side*e),c,(ys[k-1]+y)/2,nout,stone,0.24); nbay+=1
        # gờ mặt cầu chạy dưới chân lan can, nhô khỏi mặt đập
        a=P(s0-h-0.5,side*(HW+0.07)); b=P(s0+h+0.5,side*(HW+0.07)); m=(a+b)/2; ym=float(np.mean(ys)); buf(m[0],m[1]).box(m,t,float(np.hypot(*(b-a)))/2,0.14,ym-0.38,ym+0.01,fas)
        # trụ pin và vòm cống
        y0=(BASIN_Y if side<0 else 0.0)-0.55
        for u in (ARCH[0]-3.6,ARCH[0]+3.6,ARCH[2]-3.6,ARCH[2]+3.6):
            c=P(s0+u,side*(HW+0.2)); buf(c[0],c[1]).box(c,t,0.5,0.22,y0,ym-0.38,pil)
        for u in ARCH:
            c=P(s0+u,side*HW); _arch(buf(c[0],c[1]),c,t,nout,5.2,y0,0.05 if side>0 else -0.25,0.92 if side>0 else 0.8,dark)
            if side<0:                                               # nước tràn qua ngưỡng cống đổ xuống bể
                f0=[P(s0+u+k*2.0,-(HW+0.08)) for k in (-1,1)]; f1=[P(s0+u+k*2.1,-(HW+0.95)) for k in (-1,1)]; f2=[P(s0+u+k*2.5,-(HW+3.2)) for k in (-1,1)]; q=buf(c[0],c[1])
                q.quad([(f0[0][0],-0.32,f0[0][1]),(f0[1][0],-0.32,f0[1][1]),(f1[1][0],BASIN_Y+0.22,f1[1][1]),(f1[0][0],BASIN_Y+0.22,f1[0][1])],PLAIN,fall,np.array([nout[0],0.55,nout[1]]))
                q.quad([(f1[0][0],BASIN_Y+0.22,f1[0][1]),(f1[1][0],BASIN_Y+0.22,f1[1][1]),(f2[1][0],BASIN_Y+0.035,f2[1][1]),(f2[0][0],BASIN_Y+0.035,f2[0][1])],PLAIN,foam,np.array([nout[0]*0.1,1.0,nout[1]*0.1]))
    # bể tiêu năng: lan can trắng ba phía, cửa cống tối ở vách cuối (nước chui xuống cống ra suối Cam Ly)
    W=lin('#f4f1e8'); ring=[P(s0-h-0.6,-(HW+0.9)),P(s0-h+5-0.5,-(HW+BASIN+0.55)),P(s0+h-5+0.5,-(HW+BASIN+0.55)),P(s0+h+0.6,-(HW+0.9))]
    for a,b in zip(ring,ring[1:]): U.rail(buf2(*((a+b)/2)),(a[0],hy(*a),a[1]),(b[0],hy(*b),b[1]),W,h=0.95,step=2.4,lamp_every=0); rails.append([*a,*b])
    c=P(s0,-(HW+BASIN)); _arch(buf(c[0],c[1]),c,t,nl,4.6,BASIN_Y-0.55,-0.3,0.75,dark)
    return nbay,[[round(float(v),2) for v in r] for r in rails]
