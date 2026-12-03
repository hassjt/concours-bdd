import json,glob,collections
E={}
for f in glob.glob('/home/claude/registre/export/courant/entries/*.json'):
  e=json.load(open(f)); E.setdefault(e['horseId'],[]).append(e)
R=collections.defaultdict(lambda:{'n':set(),'eng':set(),'pod':set(),'or':0,'ex':[]})
tot=0
for y in range(2019,2025):
  out={o['id']:o for o in json.load(open(f'out{y}.json'))}
  for rid,nm,r,pere,mere,sid,*_ in json.load(open(f'in{y}.json')):
    o=out.get(rid); 
    if not o or not pere: continue
    mp=o['anc'].get('MP',{}).get('nom')
    if not mp: continue
    tot+=1
    race='Arabe-Barbe' if r=='A' else 'Barbe'
    k=(race,pere.strip().upper(),mp); x=R[k]; es=E.get(rid,[])
    x['n'].add(rid)
    if es: x['eng'].add(rid)
    best=min([e['rang'] for e in es if e.get('rang')] or [99])
    if best<=3: x['pod'].add(rid); x['ex'].append((nm,y,best))
    x['or']+=sum(1 for e in es if e.get('rang')==1)
print('chevaux 2019-2024 avec père et père de la mère:',tot)
res={}
for race in ('Arabe-Barbe','Barbe'):
  L=[(k,v) for k,v in R.items() if k[0]==race and len(v['n'])>=3]
  L.sort(key=lambda kv:(-len(kv[1]['pod']),-kv[1]['or'],-len(kv[1]['pod'])/len(kv[1]['eng'] or [1])))
  print('\n==',race,'(croisements avec ≥3 produits:',len(L),')')
  res[race]=[]
  for (rc,p,mp),v in L[:12]:
    ne=len(v['eng']); npod=len(v['pod'])
    ex=sorted(v['ex'],key=lambda t:(t[2],-t[1]))[:3]
    res[race].append(dict(pere=p,pm=mp,prod=len(v['n']),eng=ne,pod=npod,taux=round(100*npod/ne) if ne else 0,vict=v['or'],ex=ex))
    print(f"{p:<22} x {mp:<20} prod {len(v['n']):>2} conc {ne:>2} pod {npod:>2} ({100*npod/max(ne,1):.0f}%) 1ers {v['or']:>2}  {ex}")
json.dump(res,open('nicks.json','w'),ensure_ascii=False,indent=1)
