# Phân tích: màu tường, màu mái, mái dốc cho từng khối; bảng màu nền từ ảnh mặt bằng
import sys, numpy as np, json
sys.path.insert(0,'/home/claude/game-festival-hoa-dalat/tools/map-cho')
import glbio
from PIL import Image, ImageDraw
from scipy import ndimage
X0,Z0=-130.0,-165.0; NX,NZ=661,861
blocks=[]
for t in open('/home/claude/fest/red.txt').read().split('|'):
    hg,ps=t.split(':'); h,g=[int(v)/10 for v in hg.split(',')]
    pts=[(X0+int(p.split(',')[0])/2, Z0+int(p.split(',')[1])/2) for p in ps.split(';')]
    blocks.append(dict(h=h,g=g,p=pts))
lab=Image.new('I',(NX,NZ),0); dr=ImageDraw.Draw(lab)
for i,b in enumerate(blocks): dr.polygon([((x-X0)/0.5,(z-Z0)/0.5) for x,z in b['p']],fill=i+1)
lab=np.array(lab); d,(jj,ii)=ndimage.distance_transform_edt(lab==0,return_indices=True); labd=np.where(d<=3,lab[jj,ii],0)
M=glbio.load('/home/claude/kerb/m4.glb'); P,UV,C,I=M['P'],M['UV'],M['C'][:,:3],M['I']
img=M['img']; print(type(img))
try: A=np.asarray(img.convert('RGB'),float)/255
except Exception: 
    import io; A=np.asarray(Image.open(io.BytesIO(img)).convert('RGB'),float)/255
Al=np.where(A<=0.04045,A/12.92,((A+0.055)/1.055)**2.4); T=Al.shape[0]//8
tm=np.array([[Al[r*T:(r+1)*T,c*T:(c+1)*T].reshape(-1,3).mean(0) for c in range(8)] for r in range(8)])
tri=P[I]; cen=tri.mean(1); n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); ar=np.linalg.norm(n,axis=1)/2; ny=n[:,1]/(2*ar+1e-12)
uvc=UV[I].mean(1); tc=np.clip(np.floor(uvc[:,0]*8).astype(int),0,7); tr=np.clip(np.floor(uvc[:,1]*8).astype(int),0,7)
col=C[I].mean(1)*tm[tr,tc]
ci=np.clip(np.round((cen[:,0]-X0)/0.5).astype(int),0,NX-1); cj=np.clip(np.round((cen[:,2]-Z0)/0.5).astype(int),0,NZ-1); L=labd[cj,ci]
def srgb(c): c=np.clip(c,0,1); return np.where(c<=0.0031308,c*12.92,1.055*c**(1/2.4)-0.055)
W=[];R=[];PI=[]
for i,b in enumerate(blocks):
    m=L==i+1; y=cen[:,1]
    w=m&(np.abs(ny)<0.3)&(y>b['g']+0.5)&(y<b['g']+b['h']+0.5)
    r=m&(ny>0.3)&(y>b['g']+0.6*b['h'])
    wc=(col[w]*ar[w,None]).sum(0)/max(ar[w].sum(),1e-9) if w.any() else np.array([.6,.6,.6])
    rc=(col[r]*ar[r,None]).sum(0)/max(ar[r].sum(),1e-9) if r.any() else np.array([.5,.5,.5])
    pit=ar[r&(ny<0.95)].sum()/max(ar[r].sum(),1e-9) if r.any() else 0
    W.append(srgb(wc)*255); R.append(srgb(rc)*255); PI.append(pit)
W=np.array(W);R=np.array(R);PI=np.array(PI)
print('pitched share >0.5:',(PI>0.5).sum(),'of',len(blocks),'; >0.2:',(PI>0.2).sum())
def kmeans(X,k,it=40,seed=1):
    rng=np.random.default_rng(seed); c=X[rng.choice(len(X),k,replace=False)].copy()
    for _ in range(it):
        a=((X[:,None]-c[None])**2).sum(2).argmin(1)
        for q in range(k):
            if (a==q).any(): c[q]=X[a==q].mean(0)
    return c,a
wc,wa=kmeans(W,8); rc,ra=kmeans(R,5)
print('wall palette',wc.round().astype(int).tolist(),np.bincount(wa).tolist())
print('roof palette',rc.round().astype(int).tolist(),np.bincount(ra).tolist())
# nền: ảnh mặt bằng 0,25 m/px -> bảng màu
G=np.asarray(Image.open('/home/claude/fest/matbang_cho.png').convert('RGB'),float); print(G.shape)
valid=~((np.abs(G-np.array([237,237,242]))).max(2)<3)
px=G[valid]; sub=px[::37]; gc,_=kmeans(sub,8,30,3)
print('ground palette',gc.round().astype(int).tolist())
np.savez('an1.npz',W=W,R=R,PI=PI,wc=wc,wa=wa,rc=rc,ra=ra,gc=gc)
json.dump(blocks,open('blocks.json','w'))
