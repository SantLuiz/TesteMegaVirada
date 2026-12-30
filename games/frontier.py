"""Trade-off between chance of any prize and expected jackpot share. Output is private.
Search: change one number of one game at a time; no two games may share 3+; no patterned games.
Objective: sum of expected share - mu * (pairs of games sharing two)."""
import sys,secrets,csv,time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, numba as nb
sys.path.insert(0,'games')
import relabel as R
hot=np.zeros(60)
@nb.njit(nogil=True)
def anneal(G,a,B,c,mu,seed,steps,hot):
    np.random.seed(seed);n=len(G);G=G.copy();ident=np.arange(60)
    M=np.zeros((n,60),np.int64)
    for i in range(n):
        for v in G[i]: M[i,v]=1
    O=np.zeros((n,n),np.int64)
    for i in range(n):
        for j in range(n):
            if i!=j: O[i,j]=(M[i]*M[j]).sum()
    V=np.array([R_val(G[i],ident,a,B,c,hot) for i in range(n)])
    N2=(O==2).sum()//2;cur=V.sum()-mu*N2;best=cur;bG=G.copy();row=np.empty(6,np.int64)
    for t in range(steps):
        T=.05*(.0002/.05)**(t/steps)
        i=np.random.randint(n);k=np.random.randint(6);v=np.random.randint(60);u=G[i,k]
        if M[i,v]: continue
        ok=True;d2=0
        for j in range(n):
            if j==i: continue
            o=O[i,j];w=o-M[j,u]+M[j,v]
            if w>2: ok=False;break
            d2+=(w==2)-(o==2)
        if not ok: continue
        row[:]=G[i];row[k]=v
        nv=R_val(row,ident,a,B,c,hot);dl=nv-V[i]-mu*d2
        if dl>=0 or np.random.random()<np.exp(dl/T):
            for j in range(n):
                if j!=i: O[i,j]+=M[j,v]-M[j,u];O[j,i]=O[i,j]
            M[i,u]=0;M[i,v]=1;G[i,k]=v;V[i]=nv;cur+=dl
            if cur>best+1e-9: best=cur;bG=G.copy()
    return best,bG
@nb.njit(nogil=True)
def R_val(g,p,a,B,c,hot): return R.val(g,p,a,B,c,hot,0.,0.)
if __name__=='__main__':
    D=[r for r in csv.DictReader(open('data/draws.csv',encoding='utf-8'))]
    for r in D:
        if r['concurso'] in('2670','2810','2955'): print('Virada',r['concurso'],'quadra R$',r['prize4'],'quina R$',r['prize5'],'winners',r['win6'],r['win5'],r['win4'])
    base=np.loadtxt('games/private/set_A_max_chance.csv',delimiter=',',dtype=np.int64)-1
    anneal(base,R.a,R.B,R.c,0.,1,10,hot);t=time.time()
    for mu in (0.,.003,.01,.03):
        with ThreadPoolExecutor(4) as ex: X=list(ex.map(lambda s:anneal(base,R.a,R.B,R.c,mu,s,6000000,hot),[secrets.randbelow(2**31) for _ in range(4)]))
        b,g=max(X,key=lambda x:x[0]);g=np.sort(g+1,1);g=g[np.lexsort(g.T[::-1])]
        O=np.array([[len(set(x)&set(y)) for y in g.tolist()] for x in g.tolist()]);iu=np.triu_indices(126,1)
        use=np.bincount(g.ravel(),minlength=61)[1:]
        S=np.zeros(1)
        np.savetxt(f'games/private/frontier_{mu}.csv',g,fmt='%d',delimiter=',')
        print('mu',mu,'N2',int((O[iu]==2).sum()),'max overlap',O[iu].max(),R.stats(g,0.),'number use',use.min(),use.max(),'restarts',[round(x[0],3) for x in X],'%.0fs'%(time.time()-t),flush=True)
