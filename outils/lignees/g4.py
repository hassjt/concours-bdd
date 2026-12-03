# Traitement 4 générations d'une année : python3 g4.py ANNEE (g{y}_g4.json déjà en place)
import json,sys,subprocess,collections
y=sys.argv[1]
import shutil,os
if not os.path.exists(f'out{y}_g3.json'): shutil.copy(f'out{y}.json',f'out{y}_g3.json')
print(subprocess.run(['python3','proc.py',y],capture_output=True,text=True).stdout.split('\n')[0])
o4={o['id']:o for o in json.load(open(f'out{y}.json'))}
o3={o['id']:o for o in json.load(open(f'out{y}_g3.json'))}
add=[i for i in o3 if i not in o4]
for i in add: o4[i]=o3[i]
diff=[(i,k) for i,o in o3.items() for k,v in o['anc'].items() if o4[i]['anc'].get(k,{}).get('nom') not in (None,v['nom'])]
for o in o4.values():
  for k,v in o3.get(o['id'],{'anc':{}})['anc'].items(): o['anc'].setdefault(k,v)
json.dump(list(o4.values()),open(f'out{y}.json','w'),ensure_ascii=False)
print('repris du run 3 gén.:',len(add),'| écarts gén.2-3:',len(diff),diff[:5])
RACE={x[0]:('AB' if x[2]=='A' else 'B') for x in json.load(open(f'in{y}.json'))}
L4=[a+b+c+d for a in'PM' for b in'PM' for c in'PM' for d in'PM']; L3=sorted({k[:3] for k in L4})
for race in ('AB','B'):
  ids=[i for i in o4 if RACE.get(i)==race]
  n4=[sum(1 for k in L4 if k in o4[i]['anc']) for i in ids]; n3=[sum(1 for k in L3 if k in o4[i]['anc']) for i in ids]
  pot=sum(1 for i in ids for k in L4 if k[:3] in o4[i]['anc'])
  print(race,len(ids),'gén3 %.0f%%'%(100*sum(n3)/len(ids)/8),'gén4 %.0f%%'%(100*sum(n4)/len(ids)/16),'si parent connu %.0f%%'%(100*sum(n4)/max(pot,1)),'complets',sum(x==16 for x in n4),'aucun',sum(x==0 for x in n4))
subprocess.run(['python3','mkped.py',y],capture_output=True)
d=json.load(open(f'ped{y}.json'))
g4={i:{k:v for k,v in c.items() if len(k)==4} for i,c in d['chevaux'].items()}; g4={i:c for i,c in g4.items() if c}
doc={'annee':int(y),'maj':'2026-12-01','generations':f'4e uniquement (complète pedigrees/{y})','source':"SOREC, onglet Pédigrée de la fiche de chaque cheval (4 générations)",'format':"position PPPP…MMMM → 'NOM|race|% sang arabe|année' ; P = côté père, M = côté mère",'nb':len(g4),'chevaux':g4}
s=json.dumps(doc,ensure_ascii=False,separators=(',',':')); open(f'ped{y}g4.json','w').write(s); print('doc g4',len(s.encode()),'octets')
