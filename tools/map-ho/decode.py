# Giải mã dữ liệu OSM + DEM khu hồ Xuân Hương (lấy qua Overpass 29.11.2026, © OpenStreetMap contributors, ODbL; DEM: Terrarium/SRTM)
# Hệ toạ độ: gốc (11.94501 N, 108.44536 E), x về đông, z về nam (bắc là -z), mét.
import json
B62='0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'; BI={c:i for i,c in enumerate(B62)}
XM,ZM,U=-1400.0,-1200.0,0.5
raw=''.join(open(f).read().strip('\n') for f in ('a1.txt','a2.txt','a3.txt'))
body,names=raw.split('##'); names=names.split('|')
def ck(s):
    t=0
    for i,ch in enumerate(s,1): t=(t*31+BI.get(ch,62)+i)%1000000007
    return t
nck=0
for ch in '|'.join(names): nck=(nck*33+ord(ch))%1000000007
print('body',len(body),ck(body),'(need 25905 222768834)  names',len(names),len('|'.join(names)),nck,'(need 117 2031 436201905)')
def n2(s,i): return BI[s[i]]*62+BI[s[i+1]]
def n3(s,i): return BI[s[i]]*3844+BI[s[i+1]]*62+BI[s[i+2]]
def pts(s,i=0):
    nv=n2(s,i); x=n3(s,i+2); z=n3(s,i+5); i+=8; out=[(x,z)]
    for _ in range(nv-1):
        if s[i]=='~': x+=n2(s,i+1)-1922; z+=n2(s,i+3)-1922; i+=5
        else: x+=BI[s[i]]-31; z+=BI[s[i+1]]-31; i+=2
        out.append((x,z))
    assert i==len(s),(i,len(s),s[:30])
    return [(round(XM+a*U,2),round(ZM+b*U,2)) for a,b in out]
def nm(s,i): k=n2(s,i); return names[k-1] if k else ''
recs,dem=body.split('#H'); recs=recs.split(';'); assert recs[0]=='V1'
D=dict(lake=[],islands=[],roads=[],buildings=[],areas=[],streams=[],treerows=[],bunkers=[],pois=[])
for r in recs[1:]:
    k=r[0]
    if k=='L': D['lake'].append(pts(r,1))
    elif k=='I': D['islands'].append(pts(r,1))
    elif k=='R':
        fl=BI[r[2]]; D['roads'].append(dict(c=r[1],bridge=bool(fl&1),tunnel=bool(fl&2),oneway=bool(fl&4),rb=bool(fl&8),lanes=BI[r[3]],name=nm(r,4),p=pts(r,6)))
    elif k=='B': D['buildings'].append(dict(lv=BI[r[1]],t=r[2],name=nm(r,3),p=pts(r,5)))
    elif k=='G': D['areas'].append(dict(t=r[1],name=nm(r,2),p=pts(r,4)))
    elif k=='S': D['streams'].append(dict(tunnel=bool(BI[r[1]]&2),p=pts(r,2)))
    elif k=='T': D['treerows'].append(pts(r,2))
    elif k=='N': D['bunkers'].append((XM+n3(r,1)*U,ZM+n3(r,4)*U,BI[r[7]]))
    elif k=='P': D['pois'].append(dict(t=r[1],name=nm(r,2),x=XM+n3(r,4)*U,z=ZM+n3(r,7)*U))
    else: raise SystemExit('bad record '+r[:20])
assert len(dem)==43*35*2,len(dem)
D['dem']=dict(x0=-1050,z0=-850,step=50,nx=43,nz=35,h=[1400+n2(dem,2*i)/10 for i in range(43*35)])
json.dump(D,open('osm_ho.json','w'),ensure_ascii=False)
print({k:len(v) for k,v in D.items()})
lk=D['lake'][0]; print('lake pts',len(lk),'x',min(p[0] for p in lk),max(p[0] for p in lk),'z',min(p[1] for p in lk),max(p[1] for p in lk))
