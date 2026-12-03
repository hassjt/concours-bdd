# Lignées gagnantes : pour chaque ancêtre (grands-parents, arrière-grands-parents) des chevaux nés dans les années traitées,
# nombre de descendants engagés, classés, sur le podium, vainqueurs — par race du descendant.
import json,glob,collections,sys
years=sys.argv[1:]
E={}
for f in glob.glob('/home/claude/registre/export/courant/entries/*.json'):
  e=json.load(open(f)); E.setdefault(e['horseId'],[]).append(e)
H={}
for y in years:
  for o in json.load(open(f'out{y}.json')): H[o['id']]=o
RACE={}
for y in years:
  for x in json.load(open(f'in{y}.json')): RACE[x[0]]='Arabe-Barbe' if x[2]=='A' else 'Barbe'
POS={'gp':['PP','PM','MP','MM'],'agp':['PPP','PPM','PMP','PMM','MPP','MPM','MMP','MMM'],'aagp':[a+b for a in ['PPP','PPM','PMP','PMM','MPP','MPM','MMP','MMM'] for b in 'PM']}
SEXE=lambda k:'M' if k[-1]=='P' else 'F'
res=collections.defaultdict(lambda:{'desc':set(),'eng':set(),'cl':set(),'pod':set(),'or':0,'pos':collections.Counter()})
for hid,o in H.items():
  es=E.get(hid,[])
  for niv,ks in POS.items():
    for k in ks:
      a=o['anc'].get(k)
      if not a: continue
      key=(niv,RACE[hid],SEXE(k),a['nom'],a.get('annee'))
      r=res[key]; r['desc'].add(hid); r['pos'][k]+=1
      if es: r['eng'].add(hid)
      if any((e.get('rang') or 99)<=99 and e.get('rang') for e in es): r['cl'].add(hid)
      if any(e.get('rang') and e['rang']<=3 for e in es): r['pod'].add(hid)
      r['or']+=sum(1 for e in es if e.get('rang')==1)
rows=[]
for (niv,race,sx,nom,an),r in res.items():
  rows.append(dict(niveau=niv,race=race,sexe=sx,nom=nom,annee=an,desc=len(r['desc']),eng=len(r['eng']),cl=len(r['cl']),pod=len(r['pod']),victoires=r['or'],positions=dict(r['pos'])))
json.dump(rows,open('lignees_'+'-'.join(years)+'.json','w'),ensure_ascii=False)
for niv in POS:
  for race in ('Arabe-Barbe','Barbe'):
    print(f'\n== {niv} {race}')
    R=sorted([x for x in rows if x['niveau']==niv and x['race']==race],key=lambda x:(-x['pod'],-x['victoires'],-x['desc']))[:12]
    for x in R: print(f"{x['nom']:<24}{x['sexe']} {x['annee'] or '':<5} desc {x['desc']:>3} eng {x['eng']:>3} pod {x['pod']:>3} 1ers {x['victoires']:>3} {x['positions']}")
