"""Mô phỏng nhịp kiếm xu theo ngày. Người chơi: số phút/ngày, nhiệm vụ tìm đồ theo độ khó, có đầu tư quầy hay không."""
import sys
A,B=float(sys.argv[1]),float(sys.argv[2]); Q0,Q1=float(sys.argv[3]),float(sys.argv[4])
need=lambda l:A*l**B
quota=lambda l:Q0+Q1*l
ST=[(0,1,55,15,3),(1000,1,120,40,4),(300,1,45,12,2),(5000,3,90,25,3),(4000,3,90,27,4),(15000,5,200,60,6),(40000,7,350,150,8),(60000,9,500,200,10),(75000,10,600,220,11),(90000,11,700,260,12)]
XU=[400,830,1600,3060,6330];XP=[8,14,24,40,70];MIN=[1,1.7,2.6,3.8,5]
TIER=[('Ki-ot',8,150e3),('Bac',12,400e3),('Vang',15,1e6),('KC',20,2.5e6)]
def interp(L):
    P=[(1,700),(9,2333),(30,3617),(80,5250),(200,6500)]
    for (a,x),(b,y) in zip(P,P[1:]):
        if L<=b: return x+(y-x)*(L-a)/(b-a)
    return 6500
def run(name,mins,nq,invest,over=.15,days=60,free0=30):
    lv,ex,c=1,0,2000; own={0:1}; got={}; log=[]; one=100e3
    for d in range(1,days+1):
        t=mins; q=quota(lv); earned=0; extra=0
        c+=1000*lv+8000*min(1,mins/60)+one*(.5 if d==1 else .25 if d in(2,3) else 0)
        ex+= [120,120,150,150][min(d,4)-1] + 80
        # nhiệm vụ tìm đồ: vừa đi tìm vừa bán ở quầy
        for k in range(5): c+=XU[k]*nq[k]; ex+=XP[k]*nq[k]
        step=1
        while t>0:
            n=len(own); L=sum(own.values()); iv=max(1.6,3.4/(1+.14*L+.3*(n-1))); r=min(60/iv*.95,60*(.25+.16*(n-1)+.02*(L-n)))
            w=sum(own[i]+1 for i in own); p=sum((own[i]+1)/w*(ST[i][2]*(1+.15*(own[i]-1))*1.2-ST[i][3]) for i in own); x=sum((own[i]+1)/w*ST[i][4] for i in own)
            r=60*[.21,.55,.52,.5][0 if L<5 else 1 if L<20 else 2 if L<60 else 3]; g=.9*interp(L)+400*lv/5
            f=1 if earned<q else (.1 if extra<over*q else 0)
            c+=g*f*step; ex+=r*x*max(f,.1)*step
            if f==1: earned+=g*step
            else: extra+=g*f*step
            while ex>=need(lv): ex-=need(lv); lv+=1
            q=quota(lv)
            for i,(k,l,*_) in enumerate(ST):
                if i not in own and lv>=l and c>k*1.2 and invest: c-=k; own[i]=1
            if invest:
                i=min(own,key=lambda j:max(ST[j][0],800)*.7*own[j]**1.8); k=max(ST[i][0],800)*.7*own[i]**1.8
                if own[i]<10 and k<.05*c+ (.03*q): c-=k; own[i]+=1
            t-=step
        for nme,l,pr in TIER:
            if nme not in got and lv>=l and c>=pr: got[nme]=d
        log.append((d,lv,int(c/1000),int(earned/1000)))
        if len(got)==4: break
    print(f'{name:26}',got,' | '.join(f'd{a} lv{b} {k}k' for a,b,k,_ in log if a in(1,2,3,5,7,10,14,20)), 'quay',len(own),sum(own.values()))
run('it choi 30p',30,[2,2,1,0,0],1)
run('deu dan 1h',60,[2,3,3,1,1],1)
run('cham 2h',120,[2,4,4,3,3],1)
run('cham 2h, it dau tu',120,[2,4,4,3,3],0)
run('cay 8h, 100 nv',480,[20,45,20,10,5],1)
