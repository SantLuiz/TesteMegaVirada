import math,itertools,random,collections,csv,time
rng=random.Random(8716)
U=(1<<60)-1
pairs_cache={}
def mask(nums):return sum(1<<x for x in nums)
def comb2m(m):
 if m in pairs_cache:return pairs_cache[m]
 bits=[];x=m
 while x:
  b=x&-x;bits.append(b);x-=b
 res=[x|y for x,y in itertools.combinations(bits,2)]
 pairs_cache[m]=res
 return res
def intersection_draws(a,b,c):
 for x in comb2m(a^c):
  for y in comb2m(b^c):
   yield x|y|c
def overlap_stats(tickets):
 ct=collections.Counter();pc=collections.Counter()
 for i,a in enumerate(tickets):
  for b in tickets[:i]:
   c=a&b;k=c.bit_count();pc[k]+=1
   assert k<=2
   if k==2:
    for dr in intersection_draws(a,b,c):ct[dr]+=1
 assert all(v in (1,3) for v in ct.values())
 tri=sum(v==3 for v in ct.values())
 loss=sum(1 if v==1 else 2 for v in ct.values())
 assert loss==36*pc[2]-tri
 return loss,pc,tri

def candidates(d):
 gcd=math.gcd(60,d);cyc=60//gcd
 if cyc>=6:
  for n in range(60):yield mask((n+d*j)%60 for j in range(6))
 elif cyc==5:
  for n in range(gcd):
   cs=mask((n+d*j)%60 for j in range(5))
   for q in range(60):
    if not (1<<q)&cs:yield cs|(1<<q)
 else:return

def make_variants(base,d):
 cand=[]
 for a in set(candidates(d)):
  cd=set();ok=True;inter=0
  for b in base:
   c=a&b;k=c.bit_count()
   if k>2:ok=False;break
   if k==2:
    inter+=1
    cd.update(intersection_draws(a,b,c))
  if ok:cand.append((len(cd),a,inter))
 return cand

bestloss=999999999
for row in open('cyc_pairs.txt'):
 d,a,b=row.strip().split(';');d=int(d)
 a=list(map(int,a.split(',')));b=list(map(int,b.split(',')))
 base=[mask((x+i)%60 for x in v) for v in (a,b) for i in range(60)]
 if len(set(base))<120:continue
 try:bloss,bc,btri=overlap_stats(base)
 except AssertionError:continue
 cand=make_variants(base,d)
 if not cand:continue
 # use random tie-breaking + perturbations to obtain best set of six disjoint games; no overlap among extras
 bestlocal=None
 for it in range(180):
  perturb=0 if it<40 else .9+it/100
  cc=sorted(cand,key=lambda t:t[0]+rng.random()*(1+perturb))
  selected=[];used=0
  for c,m,k in cc:
   if m&used:continue
   selected.append((c,m,k));used|=m
   if len(selected)==6:break
  if len(selected)<6:continue
  score=bloss+sum(c for c,m,k in selected)
  if bestlocal is None or score<bestlocal[0]:bestlocal=score,selected
 if bestlocal and bestlocal[0]<bestloss:
  bestloss=bestlocal[0];ts=base+[m for _,m,_ in bestlocal[1]]
  loss,p,tri=overlap_stats(ts)
  assert loss==bestloss
  with open('candidate_cyclic.csv','w',newline='') as f:
   csv.writer(f).writerows([[i+1 for i in range(60) if m>>i&1] for m in ts])
  print('best',d,a,b,'loss',loss,'E',p[2],'tri',tri,'base loss',bloss,'pct',(2745540-loss)/50063860*100,flush=True)
print('finished',bestloss)
