import json,re,sys,glob,unicodedata
year=sys.argv[1]
L=json.load(open(f'in{year}.json'))
G={}
for f in sorted(glob.glob(f'g{year}_*.json')): G.update(json.load(open(f)))
RACES=r'(ARABE-BARBE|ARBE|BARBE|AR|PSA|PS|AA|SF|TF|R\.N\.C|CSM\*?|RNC\*?|ANGLO-ARABE|PUR SANG ARABE|ONC|TROTTEUR FRANCAIS|PUR SANG|DEMI-SANG)'
def N(s):
  s=unicodedata.normalize('NFD',str(s or '')).encode('ascii','ignore').decode().upper().replace('"','')
  return re.sub(r'\s+',' ',re.sub(r'\s*-\s*','-',s)).strip()
def parse(t):
  t=t.strip(); a=None
  m=re.search(r'\s(\d{4})$',t)
  if m: a=int(m.group(1)); t=t[:m.start()]
  sang=None; m=re.search(r'\s*\(([\d.,]+)%\)$',t)
  if m: sang=float(m.group(1).replace(',','.')); t=t[:m.start()]
  race=None; m=re.search(r'\s'+RACES+r'$',t)
  if m: race=m.group(1); t=t[:m.start()]
  return {'n':N(t),'r':race,'s':sang,'a':a}
def same(a,b):
  a,b=N(a),N(b)
  if a==b: return True
  # tolérance 1 caractère (règle SOREC = référence)
  import difflib
  return len(a)>4 and difflib.SequenceMatcher(None,a,b).ratio()>=0.9
out=[];chk=[];stats={'ok':0,'none':0,'multi':0,'ecart':0,'err':0}
RA={'ARBE':'Arabe-Barbe','BARBE':'Barbe','AR':'Pur-sang arabe'}
for rid,nm,r,pere,mere,sid,*_ in L:
  g=G.get(nm+'|'+r)
  if not g: stats['err']+=1; chk.append((rid,nm,'non relevé')); continue
  if 'err' in g: stats['none' if g['err']=='none' else 'multi' if g['err']=='multi' else 'err']+=1; chk.append((rid,nm,g['err'])); continue
  P=g['g'].get('P',''); M=g['g'].get('M','')
  pp=parse(P) if P else None; mm=parse(M) if M else None
  ok = (not g['fn'].strip() or (N(g['fn'])==N(nm) and str(g['fy'])==year)) and pp and mm and same(pp['n'],pere) and same(mm['n'],mere)
  if not ok:
    stats['ecart']+=1; chk.append((rid,nm,f"SOREC {g['fn']} {g['fy']} : {P} × {M} ≠ registre {pere} × {mere}")); continue
  anc={}
  for k,v in g['g'].items():
    if k in('ROOT','P','M') or not v or '?' in k: continue
    x=parse(v); e={'nom':x['n']}
    if x['r']: e['race']=RA.get(x['r'],x['r'])
    if x['s'] is not None: e['sang']=x['s']
    if x['a'] and x['a']>1930: e['annee']=x['a']
    anc[k]=e
  out.append({'id':rid,'name':nm,'sid':g['sid'],'anc':anc,'idOk':g['sid']==sid})
  stats['ok']+=1
json.dump(out,open(f'out{year}.json','w'),ensure_ascii=False)
json.dump(chk,open(f'chk{year}.json','w'),ensure_ascii=False,indent=0)
print(stats)
import collections
c=collections.Counter(len(o['anc']) for o in out); print('ancêtres relevés (sur 12):',sorted(c.items()))
print('n° SOREC différent:',sum(1 for o in out if not o['idOk']))
for x in chk[:40]: print(x)
