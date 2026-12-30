# Independent rebuild, written by a separate agent from RULES.md and the price file only.
import numpy as np,pandas as pd
d=pd.read_csv('data/VNINDEX.csv',parse_dates=['date']);c=d.close.values;dt=d.date;N=len(c)
ret=np.r_[np.nan,c[1:]/c[:-1]-1]
m=dt.dt.to_period('M').values
ma=pd.Series(c).rolling(200).mean().values
pos=np.zeros(N);trade=[]
sig=[i for i in range(N-1) if m[i]!=m[i+1]]
for i in sig:
    if i+2<N:
        pos[i+2:]= 1.0 if (not np.isnan(ma[i]) and c[i]>ma[i]) else 0.0
        trade.append(i+2)
s=np.where(dt>='2009-01-01')[0];a,n=s[0],len(s)
r=ret[a:];p=pos[a:];D=dt.iloc[a:].dt.date.values
def net(p,rt):
    buy,sell=(2.7e-4,12.7e-4) if rt==15.4 else (rt/2e4,)*2
    dp=np.diff(np.r_[0,p])
    return p*r-np.where(dp>0,buy,0)-np.where(dp<0,sell,0)
def sh(x):return x.mean()/x.std(ddof=1)*252**.5
def stats(x):
    e=np.cumprod(1+x);pk=np.maximum.accumulate(np.r_[1,e])[1:]
    h=len(x)//2
    return dict(S=sh(x),H1=sh(x[:h]),H2=sh(x[h:]),DD=(e/pk-1).min(),CAGR=e[-1]**(252/len(x))-1)
# blocks: cut sample at trade dates (first return under new position)
cuts=[0]+[t-a for t in trade if 0<t-a<n]+[n]
L=np.diff(cuts);st=np.array([p[cuts[k]] for k in range(len(L))])
for k in range(len(L)): assert (p[cuts[k]:cuts[k+1]]==st[k]).all()
runs=[1+0]; 
starts=np.r_[True,st[1:]!=st[:-1]];rv=st[starts]
ni,no=int(st.sum()),int((1-st).sum());ri,ro=int((rv==1).sum()),int((rv==0).sum())
def split(g,total,k):
    cut=np.sort(g.choice(total-1,k-1,replace=False))+1
    return np.diff(np.r_[0,cut,total])
def rand(rt):
    g=np.random.default_rng(0);out=[]
    for _ in range(1000):
        I=iter(split(g,ni,ri));O=iter(split(g,no,ro));v=st[0];seq=[]
        for _ in range(ri+ro):
            seq+= [v]*next(I if v else O);v=1-v
        out.append(sh(net(np.repeat(seq,L),rt)))
    return np.array(out)
print(n,len(L),ni,no,ri,ro,st[0],D[0],D[-1],n//2,D[n//2])
ch=np.where(np.diff(p)!=0)[0]+1
print('switches',len(ch),'start',p[0])
print([(str(D[i]),int(p[i])) for i in ch[:5]]);print([(str(D[i]),int(p[i])) for i in ch[-5:]])
for rt in (15.4,30,40):
    f=stats(net(p,rt));h=stats(net(np.ones(n),rt));q=np.percentile(rand(rt),95)
    c1=abs(f['DD'])<=2/3*abs(h['DD']);c2=all(f[k]>h[k] for k in('S','H1','H2'));c3=f['CAGR']>=h['CAGR']-.01;c4=f['S']>q
    print(rt,'filter',{k:round(float(v),4) for k,v in f.items()},'\n hold',{k:round(float(v),4) for k,v in h.items()},'\n p95',round(float(q),4),c1,c2,c3,c4)
