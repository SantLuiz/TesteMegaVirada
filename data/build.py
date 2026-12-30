"""Build draws.csv / solar_daily.csv from raw downloads. usage: build.py all.json kp.txt current_games.txt"""
import json,csv,sys,datetime as d
a=sorted(json.load(open(sys.argv[1],encoding='utf-8')),key=lambda x:x['concurso'])
bad=[];rows=[]
for x in a:
    o=[int(n) for n in x['dezenasOrdemSorteio']];s=sorted(int(n) for n in x['dezenas'])
    if len(set(s))!=6 or not all(1<=n<=60 for n in s) or sorted(o)!=s: bad.append((x['concurso'],o,s))
    w={p['faixa']:(p['ganhadores'],p['valorPremio']) for p in x['premiacoes']}
    dt=d.datetime.strptime(x['data'],'%d/%m/%Y').date().isoformat()
    rows.append([x['concurso'],dt,x['local'],*o,*[v for k in(1,2,3) for v in w.get(k,('',''))],x['valorArrecadado']])
with open('data/draws.csv','w',newline='',encoding='utf-8') as f:
    c=csv.writer(f);c.writerow('concurso,date,local,o1,o2,o3,o4,o5,o6,win6,prize6,win5,prize5,win4,prize4,revenue'.split(','));c.writerows(rows)
ids=[r[0] for r in rows]
print('draws',len(rows),ids[0],ids[-1],'gaps',sorted(set(range(1,ids[-1]+1))-set(ids))[:10],'bad',bad[:5],len(bad),'dates',rows[0][1],rows[-1][1])
print('order==sorted share',sum(r[3:9]==sorted(r[3:9]) for r in rows),'revenue>0',sum(float(r[-1] or 0)>0 for r in rows),'first with revenue',next(r[0] for r in rows if float(r[-1] or 0)>0))
n=0
with open('data/solar_daily.csv','w',newline='') as f:
    c=csv.writer(f);c.writerow(['date','kp_sum','Ap','sunspot','F107obs','F107adj'])
    for l in open(sys.argv[2]):
        if l[0]=='#':continue
        p=l.split()
        if int(p[0])<1996:continue
        c.writerow(['-'.join(p[:3]),round(sum(map(float,p[7:15])),3),*p[23:27]]);n+=1
print('solar days',n)
with open('data/current_games.csv','w',newline='') as f:
    for l in open(sys.argv[3]): f.write(','.join(str(int(v)) for v in l.split()[1:])+'\n')
