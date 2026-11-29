# Đóng gói dữ liệu map Chợ thành chuỗi gọn (base62) để dựng mô hình SketchUp chi tiết
import numpy as np, json, sys, math
from PIL import Image
from scipy import ndimage
from shapely.geometry import Polygon, LineString
sys.path.insert(0,'/home/claude/game-festival-hoa-dalat/tools/map-cho'); import worldio
B62='0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'
def e1(v): v=int(v); assert 0<=v<62,v; return B62[v]
def e2(v): v=int(v); assert 0<=v<3844,v; return B62[v//62]+B62[v%62]
def epoly(pts):
    s=e2(pts[0][0])+e2(pts[0][1]); x,z=pts[0]
    for a,b in pts[1:]:
        dx,dz=a-x,b-z
        s+= e1(dx+31)+e1(dz+31) if (-31<=dx<=30 and -31<=dz<=30) else '~'+e2(a)+e2(b)
        x,z=a,b
    return s
X0,Z0=-130.0,-165.0
A=np.load('an1.npz'); blocks=json.load(open('blocks.json'))
def kmeans(X,k,it=60,seed=1):
    rng=np.random.default_rng(seed); c=X[rng.choice(len(X),k,replace=False)].copy()
    for _ in range(it):
        a=((X[:,None]-c[None])**2).sum(2).argmin(1)
        for q in range(k):
            if (a==q).any(): c[q]=X[a==q].mean(0)
    return c,a
wc,wa=kmeans(A['W'],6,seed=4); rc,ra=kmeans(A['R'],5,seed=1)
# ---- khối nhà
sb='';nh=0;nvt=0
for i,b in enumerate(blocks):
    pts=[(int(round((x-X0)*2)),int(round((z-Z0)*2))) for x,z in b['p']]
    P=Polygon(b['p']); hip=int(A['PI'][i]>0.5 and b['h']>=5 and P.area/P.convex_hull.area>=0.85 and P.area<900); nh+=hip; nvt+=len(pts)
    sb+=e1(len(pts))+e2(round(b['h']*10))+e2(round(b['g']*10))+e1(wa[i])+e1(ra[i]+5*hip)+epoly(pts)
# ---- địa hình 5 m
j,h,top,k,pre,post=worldio.load('/home/claude/game-festival-hoa-dalat/world_cho.js'); nz,nx=h.shape
opn=h!=-32768; H=np.where(opn,h/100.0,np.nan); d,(jj,ii)=ndimage.distance_transform_edt(~opn,return_indices=True); Hf=np.nan_to_num(H,nan=0)[jj,ii]
NX5,NZ5=67,87; hv=np.zeros((NZ5,NX5))
for a in range(NZ5):
    for b in range(NX5): hv[a,b]=np.median(Hf[max(0,a*10-3):a*10+4,max(0,b*10-3):b*10+4])
MN=float(hv.min()); ST=float((hv.max()-MN)/61); st=''.join(e1(round((v-MN)/ST)) for v in hv.ravel())
# ---- nền 2 m từ ảnh mặt bằng
G=np.asarray(Image.open('/home/claude/fest/matbang_cho.png').convert('RGB'),float)[:1720,:1320]
valid=~((np.abs(G-np.array([237,237,242]))).max(2)<3); gc=A['gc']
cls=((G[:,:,None,:]-gc[None,None])**2).sum(3).argmin(2); cls[~valid]=-1
GH,GW=215,165; grid=np.full((GH,GW),-1)
c4=cls.reshape(GH,8,GW,8).transpose(0,2,1,3).reshape(GH,GW,64)
for q in range(len(gc)):
    pass
cnt=np.stack([(c4==q).sum(2) for q in range(len(gc))],2); best=cnt.argmax(2); grid=np.where(cnt.max(2)>=8,best,-1)
dd,(gj,gi)=ndimage.distance_transform_edt(grid<0,return_indices=True); grid=grid[gj,gi]
MERGE={0:4,3:1,7:2}            # gộp sắc gần nhau: nhựa 133->113, cỏ 135->97, lát 160->185
grid=np.vectorize(lambda v: MERGE.get(v,v))(grid)
def mode3(g):
    best=g.copy(); bc=np.zeros(g.shape,int)
    for q in np.unique(g):
        c=ndimage.uniform_filter((g==q).astype(float),3,mode='nearest')*9
        up=c>bc+1e-6; best[up]=q; bc=np.where(up,c,bc)
    keep=ndimage.uniform_filter((g==g).astype(float),3)>0     # dummy
    same=np.zeros(g.shape,bool)
    return best
for _ in range(2): grid=mode3(grid)
flat=grid.ravel(); above=np.r_[np.zeros(GW,int),flat[:-GW]]; sym=np.where((flat==above)&(np.arange(len(flat))>=GW),15,flat)
sg='';i=0
while i<len(sym):
    r=1
    while i+r<len(sym) and sym[i+r]==sym[i] and r<61: r+=1
    sg+=e1(sym[i])+e1(r); i+=r
# ---- tuyến xe (vạch tim đường)
sr=''
for r in j['routes']:
    p=[(q[0],q[1]) for q in r['pts']]+([(r['pts'][0][0],r['pts'][0][1])] if r.get('loop') else [])
    L=LineString(p).simplify(0.6); pts=[(int(round((x-X0)*2)),int(round((z-Z0)*2))) for x,z in L.coords]
    pts=[(min(max(a,0),659),min(max(b,0),859)) for a,b in pts]; sr+=e2(len(pts))+epoly(pts)
# ---- cây
stt=''
for t in j['trees']:
    stt+=e2(round((t['x']-X0)*2))+e2(round((t['z']-Z0)*2))+e1((1 if t['k']=='jacaranda' else 0)*31+min(30,max(0,round((t['s']-4)*10))))
# ---- ki-ốt, gian hàng, sạp
sk=''
for q in j['kiosks']: sk+=e2(round((q['x']-X0)*2))+e2(round((q['z']-Z0)*2))+e1(int(round((math.atan2(-q['nz'],q['nx'])%(2*math.pi))/(2*math.pi)*62))%62)+'0'
for q in j['booths']: sk+=e2(round((q['x']-X0)*2))+e2(round((q['z']-Z0)*2))+e1(0)+'1'
for q in j['stalls'].values(): sk+=e2(round((q['x']-X0)*2))+e2(round((q['z']-Z0)*2))+e1(0)+'2'
# ---- cầu đi bộ (các bản sàn)
sd=''
for dk in j['decks']:
    sd+=e1(len(dk['p']))
    for x,z in dk['p']: sd+=e2(round((x-X0)*8))+e2(round((z-Z0)*8))+e2(round((dk['a']+dk['b']*x+dk['c']*z)*20))
blob='!'.join([st,sg,sb,sr,stt,sk,sd]); open('blob.txt','w').write(blob)
print('sizes: terr %d ground %d bld %d routes %d trees %d kiosks %d decks %d  total %d'%(len(st),len(sg),len(sb),len(sr),len(stt),len(sk),len(sd),len(blob)))
print('MN=%.3f ST=%.5f'%(MN,ST),'hip',nh,'verts',nvt,'maxnv',max(len(b['p']) for b in blocks))
print('WALL=',wc.round().astype(int).tolist()); print('ROOF=',rc.round().astype(int).tolist()); print('GND=',gc.round().astype(int).tolist())
st_=j['stage']; print('stage',st_)
json.dump(dict(MN=MN,ST=ST,WALL=wc.round().astype(int).tolist(),ROOF=rc.round().astype(int).tolist(),GND=gc.round().astype(int).tolist(),stage=st_),open('const.json','w'))
