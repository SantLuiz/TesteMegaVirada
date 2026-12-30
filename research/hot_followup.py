"""EXPLORATORY, after the confirmation run: how large could a persistent ball bias be, and is it stable?"""
import csv,json
import numpy as np
D=np.array([[int(r[f'o{i}']) for i in range(1,7)] for r in csv.DictReader(open('data/draws.csv',encoding='utf-8'))])-1
def freq(a,b): return np.bincount(D[a-1:b].ravel(),minlength=60)
rng=np.random.default_rng(7)
A,B=freq(1140,2169),freq(2170,3099)
null=[]
def sim(n,w=None):
    k=rng.random((n,60)); k=-np.log(k)/(1 if w is None else w); return np.bincount(np.argpartition(k,6,axis=1)[:,:6].ravel(),minlength=60)
r=np.corrcoef(A,B)[0,1]
for _ in range(4000): null.append(np.corrcoef(sim(1030),sim(930))[0,1])
print('correlation of number counts, discovery vs reserved draws: %.3f, one-sided p=%.4f'%(r,(np.sum(np.array(null)>=r)+1)/4001))
for nm,(a,b) in {'1140-1629':(1140,1629),'1630-2169':(1630,2169),'2170-2634':(2170,2634),'2635-3099':(2635,3099)}.items():
    f=freq(a,b);n=b-a+1;e=n*.1;print(nm,'chi2-like',round(((f-e)**2/(e*.9)).sum()*59/60,1),'(fair mean 59)')
F=[freq(a,b)/(b-a+1) for a,b in((1140,1629),(1630,2169),(2170,2634),(2635,3099))]
print('correlations between the four blocks\n',np.corrcoef(F).round(2))
n=1960;C=A+B;rel=C/(n*.1)-1
samp=.9/(n*.1)*60/59;tau2=max(0,rel.var(ddof=1)-samp);sh=tau2/(tau2+samp)
print('spread of number frequencies: estimated true sd %.1f%%, shrink factor %.2f'%(100*tau2**.5,sh))
est=sh*rel/.9  # approx log-weight after shrinkage
o=np.argsort(-est);print('hottest',[(int(i)+1,int(C[i]),round(float(est[i]),3)) for i in o[:10]]);print('coldest',[(int(i)+1,int(C[i]),round(float(est[i]),3)) for i in o[-8:]])
json.dump({'est':est.tolist(),'post_sd':float((tau2*(1-sh))**.5/.9)},open('research/hot_followup.json','w'))
