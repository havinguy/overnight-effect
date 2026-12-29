"""Independent rebuild written by a separate agent from RULES.md and data/ only. Unedited except the data path."""
import pandas as pd,numpy as np,sys
from pathlib import Path
D=str(Path(__file__).resolve().parent.parent/'data')+'/'
S={s:pd.read_csv(D+s+'.csv',parse_dates=['date']).set_index('date').close for s in ['VNINDEX','VN30','VN30F1M','VN30F2M']}
S={k:v[:'2026-11-17'] for k,v in S.items()}
cal=S['VNINDEX'].index; N=len(cal)
tets='01-24 02-12 02-01 01-22 02-09 01-29 02-17 02-07 01-26 02-14 02-03 01-23 02-10 01-31 02-19 02-08 01-28 02-16 02-05 01-25 02-12 02-01 01-22 02-10 01-29 02-17'.split()
Lidx={y:cal.searchsorted(pd.Timestamp(f'{y}-{t}'))-1 for y,t in zip(range(2001,2027),tets)}
def period(a=9,b=10):
    m=np.zeros(N,bool)
    for i in Lidx.values(): m[max(i-a,0):i+b+1]=True
    return m
def third_thu(y,m):
    d=pd.Timestamp(y,m,1); d+=pd.Timedelta(days=(3-d.dayofweek)%7+14)
    return d
def expiry(y,m,hol='prev'):
    d=third_thu(y,m)
    if d>cal[-1]: return d
    i=cal.searchsorted(d)
    if cal[i]==d: return d
    return cal[i-1] if hol=='prev' else cal[i]
EXP=[expiry(y,m) for y in range(2017,2028) for m in range(1,13)]
def futs(i,j,hol='prev',inclexit=False):
    E=EXP if hol=='prev' else [expiry(y,m,hol) for y in range(2017,2028) for m in range(1,13)]
    a,b=cal[i],cal[j]
    hold=next(e for e in E if e>b)
    def px(t):
        f1=next(e for e in E if e>=t)
        nm='VN30F1M' if f1==hold else 'VN30F2M'
        assert f1==hold or E[E.index(f1)+1]==hold,(t,f1,hold)
        return S[nm].get(t,np.nan),nm
    return px(a),px(b),hold
def fret(i,j,**k):
    (a,_),(b,_),h=futs(i,j,**k); return b/a-1
def windows(y,fn,n=5,per=None,samecal=True,first=None):
    per=period() if per is None else per
    out=[]
    for j in np.where(cal.year==y)[0]:
        i=j-n
        if i<0 or (samecal and cal[i].year!=y) or per[i+1:j+1].any() or (first is not None and cal[i]<first): continue
        r=fn(i,j)
        if np.isfinite(r): out.append(r)
    return np.array(out)
def placebo(obs,fn,years,cost,n=5,per=None,seed=20270206,first=None):
    rng=np.random.default_rng(seed); W=[windows(y,fn,n,per,first=first) for y in years]
    M=np.stack([w[rng.integers(len(w),size=10000)] for w in W]).mean(0)-cost
    return (1+(M>=obs).sum())/10001, M.mean(), [len(w) for w in W]
YR=list(range(2018,2027)); F1=S['VN30F1M'].index[0]
def main(n=5,cost=3.3e-4,verbose=False,**k):
    r=[]
    for y in YR:
        j=Lidx[y];i=j-n
        (a,na),(b,nb),h=futs(i,j,**k); net=b/a-1-cost; r.append(net)
        if verbose: print(y,cal[i].date(),cal[j].date(),f'VN30F{h:%y%m}',h.date(),na[-3:],a,nb[-3:],b,round(net*1e4,1))
    return np.array(r)
def loo(r): return min(np.delete(r,i).mean() for i in range(len(r)))
r=main(verbose=True)
p,pm,nw=placebo(r.mean(),fret,YR,3.3e-4,first=F1)
print('mean',r.mean()*1e4,'p',p,'placebo mean',pm*1e4,nw,'LOOmin',loo(r)*1e4,'drop',YR[int(np.argmin([np.delete(r,i).mean() for i in range(9)]))],'median',np.median(r)*1e4,'t',r.mean()/r.std(ddof=1)*3,'wins',(r>0).sum())
def c4(s,years,cost=3.3e-4,samecal=True,per=None,cut=pd.Timestamp('2017-08-10'),series=None):
    x=(S[s] if series is None else series).reindex(cal).values
    fn=lambda i,j: x[j]/x[i]-1 if cal[j]<cut else np.nan
    tr={y:x[Lidx[y]]/x[Lidx[y]-5]-1-cost for y in years}
    t=np.array(list(tr.values()))
    o=np.concatenate([windows(y,fn,5,per,samecal) for y in years])
    return len(t),round(t.mean()*1e4,1),'ord gross',round(o.mean()*1e4,1),'ord net',round((o.mean()-cost)*1e4,1),len(o),'wins',(t>0).sum(),bool(t.mean()>0 and t.mean()>o.mean()),tr
for s,ys in [('VN30',range(2013,2018)),('VNINDEX',range(2003,2018))]:
    out=c4(s,list(ys)); print(s,out[:-1]); print({k:round(v*1e4) for k,v in out[-1].items()})
    print(' LOO',min(np.mean([v for k,v in out[-1].items() if k!=d]) for d in ys)*1e4)
print('--- variants')
for nm,kw in [('cost2.3',dict(cost=2.3e-4)),('cost5.3',dict(cost=5.3e-4)),('2day',dict(n=2))]:
    rr=main(**kw); pp=placebo(rr.mean(),fret,YR,kw.get('cost',3.3e-4),n=kw.get('n',5),first=F1)[0]; print(nm,rr.mean()*1e4,pp,loo(rr)*1e4)
for seed in [1,2,3,4,5,123]: print('seed',seed,placebo(r.mean(),fret,YR,3.3e-4,seed=seed,first=F1)[0])
# exact exceedance for alternative period/windows
for nm,kw in [('per L-10..L+10',dict(per=period(10,10))),('per L-4..L',dict(per=period(4,0))),('per L-9..L+11',dict(per=period(9,11))),('no first filter',{})]:
    k=dict(first=F1); 
    if nm=='no first filter': k={}
    k.update(kw)
    try: print(nm,placebo(r.mean(),fret,YR,3.3e-4,**k)[0])
    except Exception as e: print(nm,'ERR',repr(e))
# expiry holiday -> next
rr=main(verbose=True,hol='next'); print('next-session expiry',rr.mean()*1e4,loo(rr)*1e4)
def naive(i,j): 
    a=S['VN30F1M'].get(cal[i],np.nan);b=S['VN30F1M'].get(cal[j],np.nan); return b/a-1
def f2(i,j):
    a=S['VN30F2M'].get(cal[i],np.nan);b=S['VN30F2M'].get(cal[j],np.nan)
    if any(cal[i]<=e<cal[j] for e in EXP): return fret(i,j)
    return b/a-1
def idx(i,j):
    x=S['VN30']; return x.get(cal[j],np.nan)/x.get(cal[i],np.nan)-1
for nm,fn in [('naive F1M',naive),('VN30 index 2018-26',idx)]:
    rr=np.array([fn(Lidx[y]-5,Lidx[y])-3.3e-4 for y in YR]); print(nm,np.round(rr*1e4),rr.mean()*1e4,placebo(rr.mean(),fn,YR,3.3e-4,first=F1)[0],loo(rr)*1e4)
# missing-bar fill for placebo
print('missing placebo fill by ffill:')
T={k:S[k] for k in ['VN30F1M','VN30F2M']}
for k in T: S[k]=T[k].reindex(cal[cal>=F1]).ffill()
print(placebo(r.mean(),fret,YR,3.3e-4,first=F1)[:2])
S.update(T)
print('--- c4 alts')
bad=pd.to_datetime(['2007-07-23','2008-08-16'])
clean=S['VNINDEX'].copy(); clean[bad]=np.nan
for s,ys in [('VN30',range(2013,2018)),('VNINDEX',range(2003,2018))]:
    print(s,'no samecal',c4(s,list(ys),samecal=False)[:-1])
    print(s,'no cut',c4(s,list(ys),cut=pd.Timestamp('2030-1-1'))[:-1])
    print(s,'cost5.3',c4(s,list(ys),cost=5.3e-4)[:-1])
    print(s,'per10',c4(s,list(ys),per=period(10,10))[:-1])
print('clean',c4('VNINDEX',list(range(2003,2018)),series=clean)[:-1])
print('VN30 incl2012',c4('VN30',list(range(2013,2018)))[:2])
print('VNI 2001-17',c4('VNINDEX',list(range(2001,2018)))[:-1])
