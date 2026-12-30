"""Renumber the best neutral structure so that fewer people are likely to hold the same games.

Coverage is unchanged by renumbering. The seed and output are private (games/private/, git-ignored).
Objective: mean expected jackpot share E[1/(1+K)], K ~ negative binomial
with the dispersion fitted in research/popularity.md, + beta * mean modelled hot-number
ratio. beta=0 is the set that follows the README's acceptance rule. Others are for comparison only.
"""
import sys,json,secrets,time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, numba as nb
sys.path.insert(0,'research')
import popularity_model as pm
LAM=508.7e6/50063860; FLOOR=-1.9; AL=0.57
G=np.loadtxt('optimizer/best_structure.csv',delimiter=',',dtype=np.int64)-1
a,B,c=pm._load(); a=np.asarray(a,float); B=np.asarray(B,float)
hot=np.array(json.load(open('research/hot_followup.json'))['est'])
@nb.njit(nogil=True)
def keep(m): # integral of the NB generating function over [0,1]
    return (1-(1+AL*m)**(1-1/AL))/(AL*m*(1/AL-1))
@nb.njit(nogil=True)
def val(g,perm,a,B,c,hot,hc,beta):
    x=np.empty(6,np.int64)
    for i in range(6): x[i]=perm[g[i]]
    x=np.sort(x); s=c; h=0.
    for i in range(6):
        s+=a[x[i]]; h+=hot[x[i]]
        for j in range(i+1,6): s+=B[x[i],x[j]]
    bad=False
    for i in range(4):
        if x[i+1]-x[i]==1 and x[i+2]-x[i+1]==1: bad=True
    r=np.zeros(6,np.int64);k=np.zeros(10,np.int64);m5=True;eq=True
    for i in range(6):
        r[x[i]//10]+=1;k[x[i]%10]+=1
        if (x[i]+1)%5: m5=False
        if i and x[i]-x[i-1]!=x[1]-x[0]: eq=False
    if r.max()>=4 or k.max()>=4 or m5 or eq: bad=True
    l=LAM*np.exp(max(s,FLOOR))
    return keep(l)+beta*np.exp(h-hc)-(1.0 if bad else 0.)
@nb.njit(nogil=True)
def run(G,a,B,c,hot,hc,beta,seed,steps):
    np.random.seed(seed); n=len(G); perm=np.random.permutation(60)
    of=np.zeros((60,20),np.int64);d=np.zeros(60,np.int64)
    for i in range(n):
        for v in G[i]: of[v,d[v]]=i;d[v]+=1
    V=np.empty(n)
    for i in range(n): V[i]=val(G[i],perm,a,B,c,hot,hc,beta)
    cur=V.sum();best=cur;bp=perm.copy();nv=np.empty(40);idx=np.empty(40,np.int64)
    for t in range(steps):
        T=.15*(.0005/.15)**(t/steps)
        p=np.random.randint(60);q=np.random.randint(60)
        if p==q: continue
        perm[p],perm[q]=perm[q],perm[p];m=0;dl=0.
        for u in range(d[p]+d[q]):
            i=of[p,u] if u<d[p] else of[q,u-d[p]]
            dup=False
            for z in range(m):
                if idx[z]==i: dup=True
            if dup: continue
            idx[m]=i;nv[m]=val(G[i],perm,a,B,c,hot,hc,beta);dl+=nv[m]-V[i];m+=1
        if dl>=0 or np.random.random()<np.exp(dl/T):
            for z in range(m): V[idx[z]]=nv[z]
            cur+=dl
            if cur>best+1e-9: best=cur;bp=perm.copy()
        else: perm[p],perm[q]=perm[q],perm[p]
    return best/n,bp
def hotnorm():
    r=np.random.default_rng(1);k=np.argpartition(r.random((400000,60)),6,1)[:,:6]
    return float(np.log(np.exp(hot[k].sum(1)).mean()))
def stats(g,hc):
    s=np.maximum(pm.score_many(g),FLOOR);l=LAM*np.exp(s)
    return dict(share=round(float(keep(l).mean()),4),rel_pop=round(float(np.exp(s).mean()),3),flagged=int(pm.pattern_flags(g).sum()),hot_ratio_if_real=round(float(np.exp(hot[g-1].sum(1)-hc).mean()),4))
if __name__=='__main__':
    hc=hotnorm();run(G,a,B,c,hot,hc,0.,1,10);t0=time.time()
    print('backup',stats(np.loadtxt('data/current_games.csv',delimiter=',',dtype=int),hc))
    for beta,name in ((0.,'final_126'),(1.,'x')):
        seeds=[secrets.randbelow(2**31) for _ in range(16 if beta==0 else 4)]
        with ThreadPoolExecutor(4) as ex: R=list(ex.map(lambda s:run(G,a,B,c,hot,hc,beta,s,2000000),seeds))
        b,p=max(R,key=lambda x:x[0]);g=np.sort(p[G]+1,1);g=g[np.lexsort(g.T[::-1])]
        print('beta',beta,stats(g,hc),'restarts %.4f..%.4f'%(min(r[0] for r in R),b),'%.0fs'%(time.time()-t0),flush=True)
        if beta==0: np.savetxt('games/private/set_A_max_chance.csv',g,fmt='%d',delimiter=',')
