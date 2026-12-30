"""Build the two PDFs. usage: build_pdfs.py <out_games.pdf> <out_explained.pdf>
The games PDF is private: write it outside this public repository."""
import sys,json,math,os,subprocess,tempfile,pathlib
from itertools import combinations
import numpy as np
sys.path.insert(0,'research')
import popularity_model as pm
INK,MUT,LINE,GREEN,DEEP,GOLD,SOFT='#17302a','#5c706a','#d9e3df','#0b7a57','#073d2e','#e0a526','#eef5f2'
CHROME=r'C:\Program Files\Google\Chrome\Application\chrome.exe'
load=lambda f:[tuple(map(int,l.split(','))) for l in open(f) if l.strip()]
CSS=f"""@page{{size:A4;margin:0}}*{{box-sizing:border-box;margin:0;-webkit-print-color-adjust:exact}}
body{{font-family:'Segoe UI',Arial,sans-serif;color:{INK};font-size:11.6pt;line-height:1.5}}
.p{{width:210.5mm;height:297mm;padding:15mm 16mm 12mm;position:relative;overflow:hidden;break-after:page}}.p:last-child{{break-after:auto}}
.top{{display:flex;justify-content:space-between;font-size:8.5pt;font-weight:600;color:{GREEN};border-bottom:1px solid {LINE};padding-bottom:3mm;margin-bottom:6mm}}.top span:last-child{{color:{MUT}}}
h1{{font-size:24pt;line-height:1.12;font-weight:700;margin-bottom:2.5mm}}h2{{font-size:14.5pt;margin:8mm 0 2.5mm}}.lead{{font-size:12.4pt;color:{MUT};margin-bottom:5mm;max-width:165mm}}
.foot{{position:absolute;left:16mm;right:16mm;bottom:8mm;font-size:8pt;color:{MUT};display:flex;justify-content:space-between}}
.row{{display:flex;gap:6mm}}.row>*{{flex:1}}.card{{background:{SOFT};border-radius:3mm;padding:4.5mm 5mm}}.big{{font-size:21pt;font-weight:700;line-height:1.15}}.cap{{font-size:9.8pt;color:{MUT}}}
table{{width:100%;border-collapse:collapse;font-size:11pt}}th{{text-align:left;color:{MUT};font-weight:600;font-size:8.8pt}}th,td{{padding:2.6mm 2.5mm;border-bottom:1px solid {LINE}}}td.n,th.n{{text-align:right;font-variant-numeric:tabular-nums}}
svg text{{font-family:'Segoe UI',Arial,sans-serif;fill:{INK}}}svg .m{{fill:{MUT}}}"""
def page(body,left,right,foot): return f'<section class=p><div class=top><span>{left}</span><span>{right}</span></div>{body}<div class=foot>{foot}</div></section>'
def pdf(html,out):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        h=pathlib.Path(d)/'x.html';h.write_text(f'<!doctype html><html lang=pt-BR><meta charset=utf-8><title>Mega da Virada 2026</title><style>{CSS}</style>{html}</html>',encoding='utf-8')
        subprocess.run([CHROME,'--headless=new','--disable-gpu',f'--user-data-dir={d}/prof','--no-pdf-header-footer',f'--print-to-pdf={os.path.abspath(out)}',h.as_uri()],check=True,capture_output=True,timeout=90)
    print(out,os.path.getsize(out)//1024,'KB')
# ---------- games ----------
def games_pdf(G,out):
    css=f"""<style>.cols{{display:flex;gap:8mm}}.cols>div{{flex:1}}.g{{display:flex;align-items:center;height:9.2mm;padding:0 2mm;border-radius:1.5mm}}.g:nth-child(odd){{background:{SOFT}}}.sep{{height:2.2mm}}
    .g b{{width:11mm;font-size:8.5pt;color:{GREEN}}}.g i{{font-style:normal;font-weight:600;font-size:12pt;width:9.6mm;text-align:center;font-variant-numeric:tabular-nums}}.g u{{margin-left:auto;width:4mm;height:4mm;border:1px solid #8aa39b;border-radius:.8mm}}
    .ix{{display:grid;grid-template-columns:repeat(5,1fr);gap:1.6mm 2.1mm}}.ix div{{background:{SOFT};border-radius:2mm;padding:1.2mm 2.2mm;height:16.2mm;font-size:7.7pt;line-height:1.27;font-variant-numeric:tabular-nums}}.ix b{{display:block;font-size:11.5pt;color:{GREEN};line-height:1.15}}</style>"""
    P=[]
    for p in range(3):
        a=p*42;col=lambda s:''.join(('<div class=sep></div>' if k and k%7==0 else '')+f'<div class=g><b>{s+k+1:03d}</b>'+''.join(f'<i>{v:02d}</i>' for v in G[s+k])+'<u></u></div>' for k in range(21))
        body=f'<h1>Jogos {a+1:03d} a {a+42:03d}</h1><p class=lead style="margin-bottom:4mm">Concurso 3100 · Set A · 126 jogos de seis dezenas · total R$ 756,00</p><div class=cols><div>{col(a)}</div><div>{col(a+21)}</div></div>'
        P.append(page(body,'MEGA DA VIRADA 2026',f'{p+1} / 4','<span>Documento particular: não publique estes jogos.</span><span>A aposta só vale depois do pagamento.</span>'))
    ix=''.join(f'<div><b>{n:02d}</b>'+' '.join(f'{k+1:03d}' for k,g in enumerate(G) if n in g)+'</div>' for n in range(1,61))
    P.append(page(f'<h1>Conferência rápida</h1><p class=lead style="margin-bottom:4mm">Procure as seis dezenas sorteadas. Um jogo que aparece em 4 delas fez a quadra, em 5 fez a quina e em 6 fez a sena.</p><div class=ix>{ix}</div>','MEGA DA VIRADA 2026','4 / 4','<span>Cada quadro mostra os jogos que têm aquela dezena.</span><span>Sorteio: 01/01/2027, 11h.</span>'))
    pdf(css+''.join(P),out)
# ---------- explanation ----------
def ring(S):
    R=100;pt=lambda n:(R*math.sin(2*math.pi*(n-1)/60),-R*math.cos(2*math.pi*(n-1)/60))
    s=''.join('<polygon points="'+' '.join(f'{x:.1f},{y:.1f}' for x,y in map(pt,g))+f'" fill="none" stroke="{GOLD}" stroke-width=".28" opacity=".5"/>' for g in S)
    return f'<svg viewBox="-106 -106 212 212" style="width:142mm;display:block;margin:0 auto">{s}'+''.join(f'<circle cx="{pt(n)[0]:.1f}" cy="{pt(n)[1]:.1f}" r="1.7" fill="#fff"/>' for n in range(1,61))+'</svg>'
def matrix(S):
    c=''.join(f'<path d="M{i} {j}h1v1h-1zM{j} {i}h1v1h-1z"/>' for (i,a),(j,b) in combinations(enumerate(S),2) if len(set(a)&set(b))==2)
    return f'<svg viewBox="0 0 126 126" style="width:100%;display:block;background:{SOFT};border-radius:2mm"><g fill="{GREEN}">{c}</g></svg>'
def pvals():
    r=[o['p'] for o in json.load(open('research/confirmation.json'))['results'] if o['p']<1];W=640
    x=lambda p:40+(math.log10(p)+5)/5*(W-60);seen={};d=''
    for p in sorted(r):
        k=round(x(p)/6.4);seen[k]=seen.get(k,0)+1;d+=f'<circle cx="{k*6.4:.1f}" cy="{138-(seen[k]-1)*5.6:.1f}" r="2.4" fill="{GREEN}"/>'
    th=x(.01/335);h=max(seen.values())*5.6
    ax=''.join(f'<text x="{x(v):.0f}" y="160" text-anchor="middle" font-size="11" class="m">{t}</text>' for v,t in((1e-5,'1 em 100 mil'),(1e-4,'1 em 10 mil'),(1e-3,'1 em mil'),(1e-2,'1 em 100'),(1e-1,'1 em 10')))
    top=min(0,138-h-8)
    return f'<svg viewBox="0 {top:.0f} {W} {182-top:.0f}" style="width:100%"><rect x="20" y="{top:.0f}" width="{th-20:.0f}" height="{143-top:.0f}" fill="#fbf1d8"/><line x1="{th:.0f}" x2="{th:.0f}" y1="{top:.0f}" y2="143" stroke="{GOLD}" stroke-width="2"/><text x="{th+8:.0f}" y="{top+14:.0f}" font-size="12" font-weight="600">Limite para aceitar uma falha</text><text x="{th+8:.0f}" y="{top+29:.0f}" font-size="11" class="m">Nenhum ponto chegou à área amarela</text><line x1="20" x2="{W-20}" y1="143" y2="143" stroke="#9fb3ac"/>{d}{ax}<text x="{W/2}" y="177" text-anchor="middle" font-size="11" class="m">chance de o resultado ser só coincidência</text></svg>'
def phys():
    D=[('Gravidade em locais diferentes',1.3e-3,'0,13%'),('Tinta dos números',5e-5,'0,005%'),('Rotação da Terra',3e-5,'0,003%'),('Maré da Lua',1.1e-7,'0,00001%'),('Luz do Sol (zero em ambiente fechado)',1.4e-8,'0,000001%')]
    s=''
    for i,(n,v,t) in enumerate(D):
        w=(math.log10(v)+9)/6.5*310;y=i*26;s+=f'<text x="222" y="{y+14}" text-anchor="end" font-size="12">{n}</text><path d="M230 {y+3}h{w-4:.0f}q4 0 4 4v6q0 4 -4 4h-{w-4:.0f}z" fill="{GOLD if i==1 else GREEN}"/><text x="{238+w:.0f}" y="{y+14}" font-size="12">{t}</text>'
    return f'<svg viewBox="0 0 640 130" style="width:100%">{s}</svg>'
def steps():
    D=[('Jogos originais',712),('Primeira versão do Sol',150),('Set A, versão final',145),('Mínimo teórico',120)];s=''
    for i,(n,v) in enumerate(D):
        w=v/712*380;y=i*27;s+=f'<text x="172" y="{y+15}" text-anchor="end" font-size="12">{n}</text><path d="M180 {y+3}h{w-4:.0f}q4 0 4 4v7q0 4 -4 4h-{w-4:.0f}z" fill="{["#9fb3ac","#9fb3ac",GREEN,"#d3dfda"][i]}"/><text x="{187+w:.0f}" y="{y+15}" font-size="12" font-weight="600">{v}</text>'
    return f'<svg viewBox="0 0 640 108" style="width:100%">{s}</svg>'
def mix(a,b,t): return '#'+''.join(f'{round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t):02x}' for i in(1,3,5))
def slip():
    r=np.random.default_rng(1);k=np.argpartition(r.random((600000,60)),6,1)[:,:6]+1;e=np.exp(pm.score_many(k));s=''
    for n in range(1,61):
        v=e[(k==n).any(1)].mean()/e.mean();t=min(1,abs(v-1)/.4);f=mix('#eceeed','#d9731a' if v>1 else '#2a72b5',t);x,y=(n-1)%10*62,(n-1)//10*44
        s+=f'<rect x="{x}" y="{y}" width="58" height="40" rx="6" fill="{f}"/><text x="{x+29}" y="{y+26}" text-anchor="middle" font-size="16" font-weight="600" style="fill:{"#fff" if t>.72 else INK}">{n:02d}</text>'
    g=''.join(f'<rect x="{200+i*22}" y="272" width="22" height="9" fill="{mix("#eceeed","#2a72b5" if i<5 else "#d9731a",abs(i-5)/5)}"/>' for i in range(11))
    return f'<svg viewBox="0 0 616 284" style="width:100%">{s}{g}<text x="190" y="281" text-anchor="end" font-size="12" class="m">menos escolhidas</text><text x="452" y="281" font-size="12" class="m">mais escolhidas</text></svg>'
def share():
    s=''.join(f'<line x1="{170+t*10}" x2="{170+t*10}" y1="0" y2="84" stroke="{LINE}"/><text x="{170+t*10}" y="99" text-anchor="middle" font-size="11" class="m">{t}%</text>' for t in(0,10,20,30))
    for i,(n,a,b,t) in enumerate((('Jogos originais',19.4,20.6,'cerca de 20%'),('Set A',20,22,'20% a 22%'),('Set B',27,36,'27% a 36%'))):
        y=i*28+8;s+=f'<text x="160" y="{y+11}" text-anchor="end" font-size="12">{n}</text><rect x="{170+a*10}" y="{y}" width="{(b-a)*10}" height="13" rx="4" fill="{GREEN if i==1 else "#9fb3ac"}"/><text x="{178+b*10}" y="{y+11}" font-size="12">{t}</text>'
    return f'<svg viewBox="0 0 640 104" style="width:100%">{s}</svg>'
def explained(S,backup,out):
    T='MEGA DA VIRADA 2026 · COMO FOI FEITO';N=6;f=lambda t:f'<span>{t}</span><span>Jogar com responsabilidade. 18+</span>'
    balls=''.join(f'<svg viewBox="0 0 20 20" style="width:7.6mm"><circle cx="10" cy="10" r="9" fill="{GOLD if i==0 else "#d3dfda"}"/></svg>' for i in range(18))
    cover=f"""<section class=p style="background:{DEEP};color:#fff"><div style="font-size:9pt;font-weight:600;color:{GOLD}">MEGA DA VIRADA 2026 · CONCURSO 3100</div>
    <h1 style="font-size:35pt;margin:5mm 0 3mm">Como escolhemos<br>os 126 jogos</h1><p style="font-size:12.5pt;color:#c4d9d1;max-width:150mm">30 anos de sorteios, testes de física e milhões de combinações comparadas para cobrir o máximo de resultados possível.</p>
    <div style="margin:8mm 0 5mm">{ring(S)}</div><p style="text-align:center;font-size:8.5pt;color:#c4d9d1">Cada figura dourada é um jogo ligando seis das 60 dezenas. As dezenas foram trocadas: estes não são os jogos reais.</p>
    <div class=row style="position:absolute;left:16mm;right:16mm;bottom:16mm"><div><div class=big style="color:{GOLD}">5,4736%</div>de chance de ganhar algum prêmio</div><div><div class=big>1 em 397.332</div>de chance de ganhar a sena</div><div><div class=big>335 testes</div>e nenhuma falha comprovada no sorteio</div></div></section>"""
    p2=f"""<h1>O que dá para melhorar, e o que não dá</h1><p class=lead>Num sorteio justo, todas as combinações têm a mesma chance. A sena não melhora com nenhuma escolha de números. A chance de ganhar algum prêmio melhora.</p>
    <table style='white-space:nowrap'><tr><th>O que importa<th class=n>Jogos originais<th class=n>Set A<th>Dá para melhorar?</tr><tr><td>Chance da sena<td class=n>1 em 397.332<td class=n>1 em 397.332<td>Não, só apostando mais</tr><tr><td>Chance de quina ou sena<td class=n>1 em 1.223<td class=n>1 em 1.223<td>Já está no máximo</tr><tr><td>Chance de algum prêmio<td class=n>5,4329%<td class=n><b>5,4736%</b><td><b>Sim, foi o que fizemos</b></tr></table>
    <h2>O que esperar</h2><div class=card><div style="display:flex;justify-content:space-between;margin-bottom:3mm">{balls}</div>A chance de algum prêmio é de cerca de <b>1 em 18</b>. O resultado mais provável ainda é não ganhar nada, e quase todo prêmio seria uma quadra.</div>
    <h2>Todos os resultados possíveis com o Set A</h2><table><tr><th>Resultado<th class=n>Sorteios, de 50.063.860</tr><tr><td>Nenhum prêmio<td class=n>47.323.540</tr><tr><td>Uma quadra<td class=n>2.694.150</tr><tr><td>Duas quadras<td class=n>5.220</tr><tr><td>Uma quina<td class=n>40.824</tr><tr><td>A sena<td class=n>126</tr></table><p class=cap style="margin-top:3mm">Contagem exata, sorteio por sorteio, sem simulação.</p>"""
    p3=f"""<h1>Procuramos uma falha no sorteio</h1><p class=lead>Se alguma dezena saísse mais do que deveria, valeria a pena jogar nela. Testamos números quentes, frios e atrasados, o Sol, a Lua, as marés, a tinta e o local.</p>
    <div class=row style="margin-bottom:4mm"><div class=card><div class=big>2.169</div>sorteios para levantar suspeitas</div><div class=card><div class=big>930</div>sorteios guardados para confirmar</div><div class=card><div class=big>0 de 335</div>suspeitas confirmadas</div></div>
    <h2>Resultado da confirmação</h2>{pvals()}<p class=cap>Cada ponto é um teste. Outros 80 não aparecem porque não podiam ser feitos nesses sorteios, a maioria sobre a máquina antiga. O mais próximo foi “números quentes continuam quentes”. Ele não passou na regra definida antes, então não foi usado.</p>
    <h2>Tamanho dos efeitos físicos, comparado ao peso da bola</h2>{phys()}<p class=cap>Escala logarítmica: cada passo é dez vezes maior. As barras verdes agem igualmente em todas as bolas, por isso não favorecem nenhuma. Só a tinta (amarela, estimada) muda de uma bola para outra, e não achamos efeito dela.</p>"""
    p4=f"""<h1>Menos repetição, mais cobertura</h1><p class=lead>Quando dois jogos têm duas dezenas iguais, alguns sorteios premiam os dois ao mesmo tempo. É cobertura desperdiçada. O Set A reduz isso em 80%.</p>
    <div class=row><div>{matrix(backup)}<p style="margin-top:2mm"><b>Jogos originais</b><br><span class=cap>712 pares de jogos com duas dezenas iguais</span></p></div><div>{matrix(S)}<p style="margin-top:2mm"><b>Set A</b><br><span class=cap>145 pares de jogos com duas dezenas iguais</span></p></div></div><p class=cap style="margin-top:2mm">Cada linha e cada coluna é um jogo. Um ponto verde marca dois jogos que compartilham duas dezenas.</p>
    <h2>Pares de jogos que se repetem</h2>{steps()}<div class=card style="margin-top:5mm"><b>Estamos perto do limite.</b> O Set A cobre 2.740.320 sorteios. O melhor teto calculado é 2.741.438, e ninguém mostrou que ele pode ser alcançado. O Set A é o melhor que encontramos, mas não há prova de que seja o melhor possível.</div>"""
    p5=f"""<h1>O que os outros jogadores escolhem</h1><p class=lead>Isso não muda a chance de ganhar, mas muda com quantas pessoas o prêmio seria dividido. O número de ganhadores de cada sorteio revela as dezenas preferidas.</p>{slip()}
    <p class=cap style="margin-top:3mm">Estimativa feita com os ganhadores da quadra e testada com os da quina e da sena. A mais popular é a 13. As menos populares são a 40 e a 50.</p>
    <h2>Parte da sena que ficaria com vocês, se ganhassem</h2>{share()}<div class=card style="margin-top:4mm"><b>Por que não o Set B?</b> Ele dividiria menos o prêmio, mas a chance de ganhar algum prêmio cai para 5,3990%. O objetivo era a maior chance, então ficamos com o Set A. Estes valores são estimativas, não garantias.</div>"""
    rows=(('História','Testou 280 suspeitas nos sorteios antigos'),('Física','Testou 55 efeitos, da gravidade às manchas solares'),('Popularidade','Descobriu quais dezenas os jogadores preferem'),('Cobertura','Procurou os 126 jogos com menos repetição'),('Verificação','Refez as contas com outro código para achar erros'),('Sol, agente do SantLuiz','Trabalhou em separado, achou um erro no nosso teto e conferiu a cobertura do Set A'))
    p6=f"""<h1>Quem fez e quem conferiu</h1><p class=lead>Agentes de IA trabalharam em partes separadas. Os resultados principais foram conferidos com códigos diferentes.</p><table>{''.join(f'<tr><td style="width:52mm"><b>{a}</b><td>{b}</tr>' for a,b in rows)}</table>
    <h2>O que corrigimos no caminho</h2><p>O primeiro teto de cobertura estava errado, e o Sol encontrou o problema. A vantagem do Set B também era exagerada: caiu de 43% para uma faixa de 27% a 36%.</p>
    <h2>O que não sabemos</h2><p>Não encontramos dados sobre o peso e o tamanho de cada bola, qual conjunto de bolas ou máquina é usado, a temperatura, a umidade ou a eletricidade estática. Uma falha pequena poderia existir sem aparecer nos nossos testes.</p>
    <div class=card style="margin-top:7mm;background:{DEEP};color:#fff"><div style="font-size:13pt;font-weight:700;margin-bottom:2mm">Antes do sorteio</div>1. Confira se o carrinho tem 126 jogos e total de R$ 756,00.<br>2. Pague até <b>31/12/2026, às 22h</b>. Sem pagamento, não há aposta.<br>3. Só um de vocês deve pagar, porque o conjunto é compartilhado.<br>4. Sorteio em 01/01/2027, às 11h.</div>
    <p class=cap style="margin-top:6mm">Dados: resultados da Mega-Sena de 11/03/1996 a 15/12/2026 (API pública, com 11 sorteios conferidos na Caixa) e atividade solar do GFZ Potsdam. Código e relatórios: github.com/SantLuiz/TesteMegaVirada</p>"""
    foots=('Sorteio justo: todas as bolas com a mesma chance.','Detalhes: research/history.md e research/physics.md','Detalhes: optimizer/report.md','Detalhes: research/popularity.md','Detalhes: FINDINGS.md')
    pdf(cover+''.join(page(b,T,f'{i+2} / {N}',f(foots[i])) for i,b in enumerate((p2,p3,p4,p5,p6))),out)
if __name__=='__main__':
    games_pdf(load('games/private/set_A_max_chance.csv'),sys.argv[1])
    explained(load('optimizer/best_structure.csv'),load('data/current_games.csv'),sys.argv[2])
