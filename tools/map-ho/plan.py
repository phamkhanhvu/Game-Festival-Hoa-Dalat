import json, sys, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, numpy as np
D=json.load(open('/home/claude/ho/osm_ho.json'))
x0,x1,z0,z1=[float(v) for v in sys.argv[2:6]] if len(sys.argv)>5 else (-1010,1010,-840,840)
W=16; fig=plt.figure(figsize=(W,W*(z1-z0)/(x1-x0)),dpi=100); ax=fig.add_axes([0.03,0.03,0.96,0.96])
inb=lambda x,z: x0<x<x1 and z0<z<z1
d=D['dem']; H=np.array(d['h']).reshape(d['nz'],d['nx']); xs=d['x0']+np.arange(d['nx'])*d['step']; zs=d['z0']+np.arange(d['nz'])*d['step']
cs=ax.contour(xs,zs,H,levels=range(1470,1545,5),colors='#c9a26b',linewidths=0.5); ax.clabel(cs,fontsize=6,fmt='%d')
AC={'w':'#7fb7e6','o':'#bfe3a2','p':'#a8d98a','g':'#8fd0a0','r':'#cfeeb8','f':'#6fae6f','i':'#d7e8a0','t':'#d7e8a0','b':'#f3a6c8','k':'#dddddd','u':'#5fd0ff','e':'#b08050','j':'#b08050','y':'#ffd070','m':'#f0d0a0'}
T=lambda x,z,s,**k: ax.text(x,z,s,clip_on=True,**k) if inb(x,z) else None
for a in D['areas']:
    p=np.array(a['p']); ax.fill(p[:,0],p[:,1],color=AC.get(a['t'],'#eeeeee'),alpha=0.7,lw=0.3,ec='k')
    T(p[:,0].mean(),p[:,1].mean(),(a['name'] or a['t']),fontsize=6,ha='center',color='#205020')
p=np.array(D['lake'][0]); ax.fill(p[:,0],p[:,1],color='#5aa0e0',alpha=0.9)
for i in D['islands']: q=np.array(i); ax.fill(q[:,0],q[:,1],color='#bfe3a2')
RC={'p':('#d04040',2.4),'s':('#e08020',2.2),'t':('#c0a000',1.8),'r':('#555555',1.2),'l':('#777777',1.0),'v':('#999999',0.8),'d':('#a050c0',1.4),'f':('#c060c0',0.7),'a':('#c060c0',0.6),'x':('#ff00ff',0.9)}
for r in D['roads']:
    p=np.array(r['p']); c,w=RC[r['c']]; ax.plot(p[:,0],p[:,1],color=c,lw=w,ls='--' if r['tunnel'] else '-')
    if r['bridge']: ax.plot(p[:,0],p[:,1],color='k',lw=w+2,alpha=0.35)
    if r['name'] and r['c'] in 'pstr':
        m=len(p)//2; T(p[m,0],p[m,1],r['name'],fontsize=6,color='#7a3a00')
for b in D['buildings']:
    p=np.array(b['p']); ax.fill(p[:,0],p[:,1],color='#b07050',lw=0.2,ec='k')
    if b['name']: T(p[:,0].mean(),p[:,1].mean(),b['name'],fontsize=5.5,color='#600000')
for s in D['streams']: p=np.array(s['p']); ax.plot(p[:,0],p[:,1],color='#2060c0',lw=1,ls=':' if s['tunnel'] else '-')
for x,z,r in D['bunkers']: ax.add_patch(plt.Circle((x,z),r,color='#f0e0a0'))
for q in D['pois']:
    ax.plot(q['x'],q['z'],'.',color='#d000d0',ms=4); T(q['x'],q['z'],q['name'] or q['t'],fontsize=5.5,color='#800080')
ax.set_xlim(x0,x1); ax.set_ylim(z1,z0); ax.set_aspect('equal'); ax.grid(lw=0.2); plt.savefig(sys.argv[1])
