import re
import json,glob,os,collections
R='/home/claude/registre/export/courant'
C={os.path.basename(f)[:-5]:json.load(open(f)) for f in glob.glob(R+'/concours/*.json')}
H={os.path.basename(f)[:-5]:json.load(open(f)) for f in glob.glob(R+'/horses/*.json')}
E=[json.load(open(f)) for f in glob.glob(R+'/entries/*.json')]
used=set(e['concoursId'] for e in E)
cids=sorted([k for k in C if k in used], key=lambda k:(-C[k]['year'], C[k].get('dateDebut') or '', k))
ci={k:i for i,k in enumerate(cids)}
hids=sorted(H, key=lambda k:(H[k]['name'],H[k].get('born','')))
hi={k:i for i,k in enumerate(hids)}
labs=[];li={}
own=[];oi={}
def O(x):
  x=(x or '').strip()
  if not x: return None
  if x not in oi: oi[x]=len(own); own.append(x)
  return oi[x]
def L(s):
  s=s or ''
  if s not in li: li[s]=len(labs); labs.append(s)
  return li[s]
def n(v): return v if v not in ('',None) else None
def num(v):
  try:
    f=float(v); return int(f) if f==int(f) else round(f,2)
  except: return None
Cout=[[C[k]['year'],C[k]['race'],C[k]['label'],C[k]['haras'],C[k]['niveau'],C[k].get('dateDebut'),C[k].get('dateFin')] for k in cids]
Hout=[]
for k in hids:
  h=H[k]
  Hout.append([h['name'],h['race'],h.get('sexe'),n(h.get('born')),n(h.get('robe')),n(h.get('sangArabe')),n(h.get('pere')),n(h.get('mere')),n(h.get('pereMere')),n(h.get('proprietaire')),n(h.get('naisseur')),n(h.get('identifiantSorec')),hi.get(h.get('mereId')),({y:[o.get('A',0),o.get('B',0),o.get('X',0)] for y,o in h['produitsSorecN']['parAn'].items()} if h.get('produitsSorecN') else None)])
Eout=[]
for e in sorted(E,key=lambda e:(ci[e['concoursId']],e['classe'],e.get('rang') or 999)):
  typ=e.get('impression') if e.get('impression') is not None else e.get('standard')
  lab=e.get('classeLabel') or ''; st=0
  m=re.search(r"\s+—\s+(non classé.*|rang non relevé.*)$",lab)
  if m:
    st=1 if m.group(1).startswith('non classé') else 2; lab=lab[:m.start()]
  lab=re.sub(r"\s+—\s+(rang indiqué par l'utilisateur.*|rang 11 ou 12 attribué.*|notes illisibles.*)$","",lab)
  if e.get('rangInconnu') and not e.get('rang'): st=st or 2
  statut=e.get('statut')
  if statut=='Disqualifié': st=3
  elif statut=='Absent': st=4
  Eout.append([ci[e['concoursId']],hi[e['horseId']],e['classe'],L(lab),e.get('dossard'),e.get('rang'),num(e.get('note')),num(typ),num(e.get('mouvement')),e.get('titre'),st,O(e.get('proprietaire'))])
d={'C':Cout,'H':Hout,'E':Eout,'L':labs,'O':own,'maj':__import__('datetime').date.today().isoformat()}
s=json.dumps(d,ensure_ascii=False,separators=(',',':'))
open('site/data.json','w').write(s)
print(len(s)/1e6,'MB',len(Cout),len(Hout),len(Eout),len(labs))
#print(collections.Counter(type(x[3]).__name__ for x in Hout))
print([l for l in labs][:40])
