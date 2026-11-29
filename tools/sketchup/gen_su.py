B62='0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'
BI={}
for _i,_c in enumerate(B62): BI[_c]=_i
X0=-130.0; Z0=-165.0; MN=-0.440; ST=0.27098
WALL=[[189,185,174],[171,165,153],[223,220,209],[92,64,50],[234,231,220],[213,207,194]]
ROOF=[[158,73,52],[101,111,113],[157,138,127],[134,84,73],[174,169,162]]
GND=[[133,131,130],[97,157,101],[185,179,169],[135,183,106],[113,110,112],[91,94,99],[202,195,185],[160,156,150],[236,236,230],[146,143,138]]
AMP=[4,9,3,9,4,4,3,3,2,3]
SIGN=[(196,52,44),(28,128,122),(226,160,40)]
TENT=[(214,60,52),(240,196,60),(40,140,170),(232,120,60),(120,170,80)]
def cl(v):
    v=int(v)
    if v<0: return 0
    if v>255: return 255
    return v
def n2(s,i): return BI[s[i]]*62+BI[s[i+1]]
def dpoly(s,i,nv):
    x=n2(s,i); z=n2(s,i+2); i+=4; pts=[(x,z)]
    for k in range(nv-1):
        if s[i]=='~':
            x=n2(s,i+1); z=n2(s,i+3); i+=5
        else:
            x+=BI[s[i]]-31; z+=BI[s[i+1]]-31; i+=2
        pts.append((x,z))
    return pts,i
def dground(s,W):
    rows=[]; prev=[0]*W; cur=[]; i=0; n=len(s)
    while i<n:
        c=BI[s[i]]; k=BI[s[i+1]]; i+=2
        for q in range(k):
            if c==15: cur.append(prev[len(cur)])
            else: cur.append(c)
            if len(cur)==W:
                rows.append(cur); prev=cur; cur=[]
    return rows
def dblocks(s):
    out=[]; i=0; n=len(s)
    while i<n:
        nv=BI[s[i]]; h=n2(s,i+1)/10.0; g=n2(s,i+3)/10.0; wi=BI[s[i+5]]; rf=BI[s[i+6]]; i+=7
        pts,i=dpoly(s,i,nv)
        out.append({'p':pts,'h':h,'g':g,'w':wi,'r':rf%5,'hip':rf>=5})
    return out
def upsample(rows,GW,GH,CS):
    IW=GW*CS; IH=GH*CS; hc=CS//2; Wt=[]
    for j in range(GH):
        r0=rows[max(j-1,0)]; r1=rows[j]; r2=rows[min(j+1,GH-1)]; wr=[]
        for i in range(GW):
            ia=max(i-1,0); ib=min(i+1,GW-1); c=r1[i]
            if r0[ia]==c and r0[i]==c and r0[ib]==c and r1[ia]==c and r1[ib]==c and r2[ia]==c and r2[i]==c and r2[ib]==c: wr.append(None)
            else:
                d={}
                for kv in ((r0[ia],1),(r0[i],2),(r0[ib],1),(r1[ia],2),(c,4),(r1[ib],2),(r2[ia],1),(r2[i],2),(r2[ib],1)): d[kv[0]]=d.get(kv[0],0)+kv[1]
                wr.append(d)
        Wt.append(wr)
    img=[[0]*IW for _q in range(IH)]
    wts=[(k+0.5)/CS for k in range(CS)]
    for j0 in range(-1,GH):
        ja=max(j0,0); jb=min(j0+1,GH-1); y0=j0*CS+hc
        for i0 in range(-1,GW):
            ia=max(i0,0); ib=min(i0+1,GW-1); x0=i0*CS+hc
            a=rows[ja][ia]; cn=((Wt[ja][ia],a),(Wt[ja][ib],rows[ja][ib]),(Wt[jb][ia],rows[jb][ia]),(Wt[jb][ib],rows[jb][ib]))
            flat=cn[0][0] is None and cn[1][0] is None and cn[2][0] is None and cn[3][0] is None and cn[1][1]==a and cn[2][1]==a and cn[3][1]==a
            for ky in range(CS):
                y=y0+ky
                if y<0 or y>=IH: continue
                row=img[y]; ty=wts[ky]
                for kx in range(CS):
                    x=x0+kx
                    if x<0 or x>=IW: continue
                    if flat:
                        row[x]=a; continue
                    tx=wts[kx]; ws=((1-tx)*(1-ty),tx*(1-ty),(1-tx)*ty,tx*ty); sc={}
                    for q in range(4):
                        dd=cn[q][0]; w=ws[q]
                        if dd is None: sc[cn[q][1]]=sc.get(cn[q][1],0)+w*16
                        else:
                            for kk in dd: sc[kk]=sc.get(kk,0)+w*dd[kk]
                    best=a; bv=-1.0
                    for kk in sc:
                        if sc[kk]>bv:
                            bv=sc[kk]; best=kk
                    row[x]=best
    return img
def tri_h(HV,x,z):
    fx=(x-X0)/5.0; fz=(z-Z0)/5.0
    b=int(fx); a=int(fz)
    if b<0: b=0
    if b>65: b=65
    if a<0: a=0
    if a>85: a=85
    tx=fx-b; tz=fz-a
    h00=HV[a*67+b]; h10=HV[a*67+b+1]; h01=HV[(a+1)*67+b]; h11=HV[(a+1)*67+b+1]
    if tx>=tz: return h00+(h10-h00)*tx+(h11-h10)*tz
    return h00+(h01-h00)*tz+(h11-h01)*tx
def stage1(blob):
    S=blob.split('!')
    HV=[BI[c]*ST+MN for c in S[0]]
    rows=dground(S[1],165)
    img=upsample(rows,165,215,4); IW=660; IH=860
    BL=dblocks(S[2])
    for b in BL:
        p=b['p']; n=len(p)
        for k in range(n):
            xa,ya=p[k]; xb,yb=p[(k+1)%n]
            m=max(abs(xb-xa),abs(yb-ya),1)
            for q in range(m+1):
                cx=xa+(xb-xa)*q//m; cy=ya+(yb-ya)*q//m
                for yy in range(max(cy-2,0),min(cy+3,IH)):
                    row=img[yy]
                    for xx in range(max(cx-2,0),min(cx+3,IW)):
                        if row[xx]==4 or row[xx]==5: row[xx]=2
    for y in range(1,IH):
        row=img[y]; up=img[y-1]
        for x in range(1,IW):
            c=row[x]
            if c==4 or c==5:
                l=row[x-1]; u=up[x]
                if l==2 or l==6: row[x-1]=9
                if u==2 or u==6: up[x]=9
            elif c==2 or c==6:
                l=row[x-1]; u=up[x]
                if l==4 or l==5 or u==4 or u==5: row[x]=9
    s=S[3]; i=0
    while i<len(s):
        nv=n2(s,i); i+=2
        pts,i=dpoly(s,i,nv); acc=0.0
        for k in range(nv-1):
            xa,ya=pts[k]; xb,yb=pts[k+1]
            L=math.sqrt((xb-xa)*(xb-xa)+(yb-ya)*(yb-ya)); m=int(L)+1
            for q in range(m):
                t=q/m
                if (acc+L*t)%15.0<6.0:
                    xx=int(xa+(xb-xa)*t); yy=int(ya+(yb-ya)*t)
                    if 0<=xx<IW and 0<=yy<IH and (img[yy][xx]==4 or img[yy][xx]==5): img[yy][xx]=8
            acc+=L
    tabs=[]
    for ci in range(len(GND)):
        c=GND[ci]; a=AMP[ci]; v=[]
        for dd in (-a,-a//3,a//3,a): v.append([cl(c[0]+dd),cl(c[1]+dd),cl(c[2]+dd),255])
        tabs.append(v)
    px=[]; seed=20261129
    for y in range(IH):
        row=img[y]
        for x in range(IW):
            c=row[x]
            if c==2 or c==6: px.extend(tabs[c][((x//2)+(y//2))%2*3])
            else:
                seed=(seed*1103515245+12345)%2147483648
                px.extend(tabs[c][(seed>>16)&3])
    mats={'Mat_dat_cho':('tex',px,IW,IH,330.0,430.0)}
    me={'name':'Mat_dat','parent':'Dia_hinh','v':[],'f':[],'soft':True}
    for a in range(87):
        for b in range(67): me['v'].append((X0+b*5.0,-(Z0+a*5.0),HV[a*67+b]))
    def uv(k): return ((k%67)/66.0,1.0-(k//67)/86.0)
    for a in range(86):
        for b in range(66):
            i0=a*67+b; i1=i0+1; i2=i0+68; i3=i0+67
            me['f'].append(((i0,i2,i1),'Mat_dat_cho',[uv(i0),uv(i2),uv(i1)]))
            me['f'].append(((i0,i3,i2),'Mat_dat_cho',[uv(i0),uv(i3),uv(i2)]))
    return mats,[me],HV,BL,S
def tex_window(c):
    px=[]
    for y in range(64):
        for x in range(64):
            r=c[0]; g=c[1]; b=c[2]
            if y>=61: r=r*0.82; g=g*0.82; b=b*0.82
            if 17<=x<=46 and 12<=y<=44:
                if x<19 or x>44 or y<14 or y>42 or x==31 or x==32 or y==27: r=238; g=236; b=228
                else:
                    t=(x-y)*0.012; r=58+40*t; g=74+44*t; b=92+48*t
            elif 15<=x<=48 and 45<=y<=47: r=c[0]*0.7; g=c[1]*0.7; b=c[2]*0.7
            px.extend([cl(r),cl(g),cl(b),255])
    return px
def tex_shop(k):
    s=SIGN[k]; px=[]; goods=[(214,60,52),(240,196,60),(90,160,90),(230,230,225),(60,110,180)]
    for y in range(64):
        for x in range(64):
            if y<3: r=205; g=200; b=190
            elif y<15:
                r=s[0]; g=s[1]; b=s[2]
                if 6<=y<=11 and 10<=x<=53 and (x//3)%2==0: r=246; g=242; b=228
            elif y<19: r=40; g=38; b=40
            elif x<4 or x>59: r=188; g=184; b=176
            elif y>=60: r=150; g=146; b=140
            else:
                r=52; g=58; b=66
                if (y-22)%10<5 and 8<=x<=55 and y<52:
                    q=goods[((x//5)*7+(y//10)*3+k)%5]; r=q[0]; g=q[1]; b=q[2]
                elif (y-22)%10>=8: r=96; g=84; b=70
            px.extend([cl(r),cl(g),cl(b),255])
    return px
def stage2(BL):
    mats={'Vien_mai':('rgb',236,233,226)}
    for i in range(len(WALL)):
        c=WALL[i]; mats[f'Tuong_{i}']=('rgb',c[0],c[1],c[2]); mats[f'Cua_so_{i}']=('tex',tex_window(c),64,64,3.2,3.3)
    for i in range(len(ROOF)):
        c=ROOF[i]; mats[f'Mai_{i}']=('rgb',c[0],c[1],c[2])
    for i in range(3): mats[f'Cua_hang_{i}']=('tex',tex_shop(i),64,64,3.6,3.6)
    meshes=[]; idx=0
    for bk in BL:
        idx+=1
        ring=[(X0+p[0]*0.5,-(Z0+p[1]*0.5)) for p in bk['p']]; n=len(ring); ar=0.0
        for k in range(n):
            x1,y1=ring[k]; x2,y2=ring[(k+1)%n]; ar+=x1*y2-x2*y1
        if ar<0: ring=ring[::-1]
        h=bk['h']; g=bk['g']; top=g+h; hip=bk['hip'] and h>=5.0
        wm=f"Tuong_{bk['w']}"; cm=f"Cua_so_{bk['w']}"; rm=f"Mai_{bk['r']}"
        if h>=5.0:
            wt=top-1.6 if hip else top-0.35
            zs=[g-2.5,g,g+3.6,wt]; kinds=['plain','shop','win']
            if not hip:
                zs.append(top); kinds.append('trim')
        else:
            zs=[g-2.5,g,top]; kinds=['plain','shop' if h>=3.2 else 'plain']
        me={'name':f'Khoi_{idx:03d} nen {g:.1f}m cao {h:.1f}m','parent':'Khoi_nha','v':[],'f':[],'soft':False}
        for z in zs:
            for p in ring: me['v'].append((p[0],p[1],z))
        for li in range(len(kinds)):
            kd=kinds[li]; z0=zs[li]; z1=zs[li+1]
            for k in range(n):
                k2=(k+1)%n; q=(li*n+k,li*n+k2,(li+1)*n+k2,(li+1)*n+k)
                L=math.sqrt((ring[k2][0]-ring[k][0])*(ring[k2][0]-ring[k][0])+(ring[k2][1]-ring[k][1])*(ring[k2][1]-ring[k][1]))
                if kd=='shop' and L>=2.2:
                    nb=max(1,int(L/3.6+0.5)); me['f'].append((q,f'Cua_hang_{(idx*7+k*3)%3}',[(0,0),(nb,0),(nb,1),(0,1)]))
                elif kd=='win' and L>=1.8 and z1-z0>=2.0:
                    nb=max(1,int(L/3.2+0.5)); nf=max(1,int((z1-z0)/3.3+0.5)); me['f'].append((q,cm,[(0,0),(nb,0),(nb,nf),(0,nf)]))
                elif kd=='trim': me['f'].append((q,'Vien_mai',None))
                else: me['f'].append((q,wm,None))
        tb=(len(zs)-1)*n
        if hip:
            cx=sum([p[0] for p in ring])/n; cy=sum([p[1] for p in ring])/n
            for p in ring: me['v'].append((cx+(p[0]-cx)*0.4,cy+(p[1]-cy)*0.4,top+0.3))
            for k in range(n):
                k2=(k+1)%n; me['f'].append(((tb+k,tb+k2,tb+n+k2,tb+n+k),rm,None))
            tb+=n
        me['f'].append((tuple([tb+k for k in range(n)]),rm,None))
        meshes.append(me)
    return mats,meshes
def add_lathe(me,cx,cy,z0,prof,n,rot,mat):
    base=len(me['v']); m=len(prof)
    for pr in prof:
        for k in range(n):
            an=rot+6.2831853*k/n; me['v'].append((cx+pr[1]*math.cos(an),cy+pr[1]*math.sin(an),z0+pr[0]))
    for li in range(m-1):
        for k in range(n):
            k2=(k+1)%n; me['f'].append(((base+li*n+k,base+li*n+k2,base+(li+1)*n+k2,base+(li+1)*n+k),mat,None))
    me['f'].append((tuple([base+(m-1)*n+k for k in range(n)]),mat,None))
    me['f'].append((tuple([base+n-1-k for k in range(n)]),mat,None))
def add_box(me,cx,cy,z0,ux,uy,a0,a1,b0,b1,hgt,mat):
    wx=-uy; wy=ux; base=len(me['v'])
    for zz in (z0,z0+hgt):
        for ab in ((a0,b0),(a1,b0),(a1,b1),(a0,b1)): me['v'].append((cx+ux*ab[0]+wx*ab[1],cy+uy*ab[0]+wy*ab[1],zz))
    for k in range(4):
        k2=(k+1)%4; me['f'].append(((base+k,base+k2,base+4+k2,base+4+k),mat,None))
    me['f'].append(((base+4,base+5,base+6,base+7),mat,None))
    me['f'].append(((base+3,base+2,base+1,base),mat,None))
def stage3(S,HV):
    mats={'Than_cay':('rgb',96,70,52),'Hoa_anh_dao':('rgb',238,160,190),'Hoa_phuong_tim':('rgb',150,120,214),'Ki_ot_than':('rgb',232,226,212),'Go_quay':('rgb',150,112,78),'Cot_thep':('rgb',70,72,78),'Cau_di_bo':('rgb',178,124,100),'San_khau':('rgb',60,60,68),'Phong_san_khau':('rgb',214,60,120)}
    for i in range(5):
        c=TENT[i]; mats[f'Mai_bat_{i}']=('rgb',c[0],c[1],c[2])
    def mk(nm,par): return {'name':nm,'parent':par,'v':[],'f':[],'soft':False}
    trunk=mk('Than_cay','Cay_hoa'); cr=[mk('Tan_anh_dao','Cay_hoa'),mk('Tan_phuong_tim','Cay_hoa')]
    s=S[4]; i=0; nt=0
    while i<len(s):
        x=X0+n2(s,i)*0.5; z=Z0+n2(s,i+2)*0.5; v=BI[s[i+4]]; i+=5; kind=v//31; sz=4.0+(v%31)*0.1
        y=tri_h(HV,x,z)-0.3; nt+=1
        add_lathe(trunk,x,-z,y,[(0.0,0.17),(0.45*sz,0.11)],6,0.0,'Than_cay')
        add_lathe(cr[kind],x,-z,y,[(0.36*sz,0.16*sz),(0.50*sz,0.36*sz),(0.70*sz,0.40*sz),(0.88*sz,0.26*sz),(1.0*sz,0.08*sz)],7,nt*0.7,'Hoa_phuong_tim' if kind==1 else 'Hoa_anh_dao')
    body=mk('Than_ki_ot','Ki_ot_gian_hang'); posts=mk('Cot','Ki_ot_gian_hang'); wood=mk('Quay','Ki_ot_gian_hang')
    tents=[mk(f'Mai_bat_{q}','Ki_ot_gian_hang') for q in range(5)]
    s=S[5]; i=0; nk=0
    while i<len(s):
        x=X0+n2(s,i)*0.5; z=Z0+n2(s,i+2)*0.5; an=BI[s[i+4]]/62.0*6.2831853; kd=BI[s[i+5]]; i+=6; nk+=1
        y=tri_h(HV,x,z)-0.25; ux=math.cos(an); uy=math.sin(an); tm=tents[nk%5]; tn=f'Mai_bat_{nk%5}'
        if kd==0:
            add_box(body,x,-z,y,ux,uy,-2.2,0.0,-1.4,1.4,2.65,'Ki_ot_than')
            add_box(tm,x,-z,y+2.65,ux,uy,-2.4,0.9,-1.6,1.6,0.16,tn)
            add_box(tm,x,-z,y+2.05,ux,uy,0.0,0.06,-1.4,1.4,0.6,tn)
            add_box(wood,x,-z,y,ux,uy,0.0,0.5,-1.3,1.3,1.15,'Go_quay')
        else:
            add_lathe(tm,x,-z,y,[(2.45,2.15),(3.25,0.18)],4,0.7853982,tn)
            for dx in (-1.45,1.45):
                for dy in (-1.45,1.45): add_box(posts,x+dx,-z+dy,y,1.0,0.0,-0.04,0.04,-0.04,0.04,2.5,'Cot_thep')
            add_box(wood,x,-z,y,1.0,0.0,-1.2,1.2,-0.5,0.5,1.0,'Go_quay')
    decks=mk('Ban_san_cau','Cau_di_bo'); s=S[6]; i=0
    while i<len(s):
        nv=BI[s[i]]; i+=1; rg=[]
        for k in range(nv):
            rg.append((X0+n2(s,i)/8.0,-(Z0+n2(s,i+2)/8.0),n2(s,i+4)/20.0)); i+=6
        ar=0.0
        for k in range(nv): ar+=rg[k][0]*rg[(k+1)%nv][1]-rg[(k+1)%nv][0]*rg[k][1]
        if ar<0: rg=rg[::-1]
        base=len(decks['v'])
        for p in rg: decks['v'].append((p[0],p[1],p[2]-0.4))
        for p in rg: decks['v'].append(p)
        for k in range(nv):
            k2=(k+1)%nv; decks['f'].append(((base+k,base+k2,base+nv+k2,base+nv+k),'Cau_di_bo',None))
        for k in range(1,nv-1):
            decks['f'].append(((base+nv,base+nv+k,base+nv+k+1),'Cau_di_bo',None))
            decks['f'].append(((base,base+k+1,base+k),'Cau_di_bo',None))
    stg=mk('San_khau','San_khau'); sx=-77.56; sz2=-41.21; sy=tri_h(HV,sx,sz2)-0.3; ux=math.cos(0.2075); uy=math.sin(0.2075)
    add_box(stg,sx,-sz2,sy,ux,uy,-6.0,6.0,-2.5,2.5,1.3,'San_khau')
    add_box(stg,sx,-sz2,sy+1.3,ux,uy,-6.0,6.0,2.2,2.5,4.6,'Phong_san_khau')
    out=[trunk,cr[0],cr[1],body,posts,wood,decks,stg]
    for t in tents: out.append(t)
    return mats,[m for m in out if len(m['f'])>0]
def su_build(mats,meshes,A):
    M={}; K=A['K']; par={}; nf=0
    for nm in mats:
        m=mats[nm]
        if m[0]=='rgb': M[nm]=A['gm'](nm,m[1],m[2],m[3])
        else: M[nm]=A['mt'](nm,m[1],m[2],m[3],m[4]*K,m[5]*K)
    for me in meshes:
        pn=me['parent']
        if pn not in par:
            pg=A['Group'](); A['model'].get_entities().add_group(pg); pg.set_name(pn); par[pn]=pg
        g=A['Group'](); par[pn].get_entities().add_group(g); g.set_name(me['name'])
        geo=A['GeometryInput'](); P3=A['SUPoint3D']; P2=A['SUPoint2D']; LI=A['LoopInput']
        for v in me['v']: geo.add_vertex(P3(v[0]*K,v[1]*K,v[2]*K))
        for f in me['f']:
            lp=LI()
            for vi in f[0]: lp.add_vertex_index(vi)
            fi,geo=geo.add_face(lp); nf+=1
            mt=M.get(f[1])
            if mt is None:
                mt=A['gm'](f[1],128,128,128); M[f[1]]=mt
            if f[2] is None: geo.face_set_front_material(fi,[],mt)
            else:
                co=[]
                for q in range(len(f[0])): co.append((P2(f[2][q][0],f[2][q][1]),f[0][q]))
                geo.face_set_front_material(fi,co,mt)
        g.get_entities().fill(geo,weld_vertices=True)
        if me['soft']: A['soft'](g)
    return nf
