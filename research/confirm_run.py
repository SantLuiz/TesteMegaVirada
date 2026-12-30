"""One-time confirmation on the reserved draws 2170-3099. Holm-corrected over both agents' hypotheses."""
import json,sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'research')
def main():
    import history,physics
    P={}
    for n,m in(('history',history),('physics',physics)):
        ids=[h['id'] for h in json.load(open(f'research/hypotheses_{n}.json',encoding='utf-8'))]
        r=m.confirm(2170,3099); assert set(r)==set(ids),(n,set(r)^set(ids))
        P.update({f'{n}:{k}':float(v) for k,v in r.items()})
    s=sorted(P.items(),key=lambda x:x[1]);N=len(s);run=0;out=[]
    for i,(k,p) in enumerate(s): run=max(run,min(1,p*(N-i)));out.append({'id':k,'p':p,'p_holm':run})
    live=[p for p in P.values() if p<1]
    res={'range':[2170,3099],'hypotheses':N,'p_equal_1':N-len(live),'p_below_0.05':sum(p<.05 for p in P.values()),'passing_p_holm_below_0.01':[o['id'] for o in out if o['p_holm']<.01],'results':out}
    json.dump(res,open('research/confirmation.json','w'),indent=1)
    print({k:v for k,v in res.items() if k!='results'});[print(o) for o in out[:8]]
    print('discovery-best number 10:',[o for o in out if '10' in o['id'].split(':')[1].split('_')])
if __name__=='__main__': main()
