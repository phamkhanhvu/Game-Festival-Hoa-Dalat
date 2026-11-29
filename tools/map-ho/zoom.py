# Phóng to nhãn vùng:  python3 zoom.py <png> cx cz half [scale]
import sys, json, numpy as np
from PIL import Image, ImageDraw
import ho_base as B
S=np.load('stage.npz'); LABS=json.load(open('labs.json')); LR=S['LR']; blk=S['blk']; reach=S['reach']
cx,cz,hf=float(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4]); sc=int(sys.argv[5]) if len(sys.argv)>5 else 4
COL={'water':(86,150,214),'carr':(110,112,118),'walk':(222,214,198),'ped':(240,226,190),'deck':(150,108,74),'park_k':(150,152,160),'sand':(232,218,170),'golf':(150,206,110),'forest':(70,120,66),'bld':(200,120,100),'bank':(120,180,100),'park':(130,190,120),'garden':(160,200,120),'grass':(140,196,110),'land':(176,190,150),'flower':(240,150,190),'pitch':(100,170,100),'play':(230,190,140),'dirt':(190,160,120)}
i0=int(cx-hf-B.X0); i1=int(cx+hf-B.X0); j0=int(cz-hf-B.Z0); j1=int(cz+hf-B.Z0); i0=max(i0,0); j0=max(j0,0)
sub=LR[j0:j1,i0:i1]; im=np.zeros(sub.shape+(3,),np.uint8)
for k,l in enumerate(LABS): im[sub==k+1]=COL.get(l,(255,0,255))
b=blk[j0:j1,i0:i1]&(sub>0)&~np.isin(sub,[LABS.index('water')+1,LABS.index('bld')+1]); im[b]=(60,30,30)
nr=~reach[j0:j1,i0:i1]&~blk[j0:j1,i0:i1]; im[nr]=(255,0,0)
img=Image.fromarray(im).resize((sub.shape[1]*sc,sub.shape[0]*sc),Image.NEAREST); d=ImageDraw.Draw(img)
st=20 if hf<=120 else 50
for x in range(int((cx-hf)//st*st),int(cx+hf)+1,st):
    px=(x-B.X0-i0)*sc; d.line([(px,0),(px,img.size[1])],fill=(0,0,0),width=1); d.text((px+2,2),str(x),fill=(0,0,0))
for z in range(int((cz-hf)//st*st),int(cz+hf)+1,st):
    pz=(z-B.Z0-j0)*sc; d.line([(0,pz),(img.size[0],pz)],fill=(0,0,0),width=1); d.text((2,pz+2),str(z),fill=(0,0,0))
img.save(sys.argv[1])
