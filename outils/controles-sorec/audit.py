exec(open('load.py').read())
import collections, itertools, difflib
F=[]  # findings
def add(g,typ,code,msg,val='',hid=None,eid=None):
    e=E.get(eid) if eid else None
    F.append(dict(g=g,type=typ,code=code,message=msg,valeur=val,horseId=hid,entryId=eid,
        concoursId=e['concoursId'] if e else None,classe=e.get('classe') if e else None,dossard=e.get('dossard') if e else None))
NAME=lambda i:H[i]['name']
YR=lambda i:by(H[i])
ES=collections.defaultdict(list)
for k,e in E.items(): ES[e['horseId']].append(k)
byname=collections.defaultdict(list)
for i,h in H.items(): byname[norm(h['name'])].append(i)
def fiche(i):
    h=H[i]; return f"{h['name']} ({h.get('born') or '?'}, {h.get('pere') or '?'} × {h.get('mere') or '?'}, {h.get('race')})"
# ---------- A. doublons ----------
seen=set()
g=collections.defaultdict(list)
for i,h in H.items():
    if h.get('pere') and h.get('mere') and len(str(h.get('born') or ''))==10:
        g[(h['born'],norm(h['pere']),norm(h['mere']))].append(i)
for k,ids in g.items():
    if len(ids)>1:
        pair=tuple(sorted(ids)); seen.add(pair)
        add(1,'doublon','A1',"Doublon probable : même date de naissance, même père et même mère, mais deux fiches. Fusionner (garder le nom SOREC) ou confirmer deux chevaux distincts.",
            " · ".join(fiche(x)+f" — {len(ES[x])} participation(s)" for x in ids), ids[0])
def base(n):
    n=norm(n); n=re.sub(r'\b(JM|CB|HR|HN|II|III|IV|V|VI|I)\b','',n); return re.sub(r'[^A-Z]','',n)
gb=collections.defaultdict(list)
for i,h in H.items(): gb[(base(h['name']),h.get('race'))].append(i)
for k,ids in gb.items():
    if len(ids)<2 or not k[0]: continue
    for a,b in itertools.combinations(ids,2):
        ya,yb=YR(a),YR(b)
        if ya is None or yb is None or abs(ya-yb)>0: continue
        if tuple(sorted((a,b))) in seen: continue
        ha,hb=H[a],H[b]
        if ha.get('sexe') and hb.get('sexe') and ha['sexe']!=hb['sexe']: continue
        conflict=any(ha.get(f) and hb.get(f) and norm(ha[f])!=norm(hb[f]) for f in ('pere','mere'))
        if conflict: continue
        seen.add(tuple(sorted((a,b))))
        add(1 if (ha.get('mere') and hb.get('mere')) else 2,'doublon','A2',"Doublon possible : noms presque identiques (à un suffixe, un espace ou un tiret près), même race, même année, parents compatibles.",
            fiche(a)+f" — {len(ES[a])} part. · "+fiche(b)+f" — {len(ES[b])} part.",a)
# ---------- B. lettre / année ----------
LET="ABCDEFHJKLMNOQRST"
def lettre(y): return LET[(y-2009)%17] if y>=2009 else None
bad=collections.defaultdict(list)
for i,h in H.items():
    y=YR(i)
    if not y or y<2009: continue
    n=norm(h['name']); n2=re.sub(r'^(EL|AL|L|LA|LE|DAR|OULED|BENT|BINT|BEN|SIDI|LALLA) ','',n)
    L=lettre(y)
    if n[:1]!=L and n2[:1]!=L:
        bad[i]=L
for i,L in bad.items():
    h=H[i]; y=YR(i)
    # which year would fit the initial letter (same cycle)
    alt=[yy for yy in range(y-3,y+4) if lettre(yy)==norm(h['name'])[:1]]
    add(3 if not alt else 2,'naissance','B1',f"Initiale du nom « {norm(h['name'])[:1]} » ≠ lettre de l'année {y} (« {L} »)."+(f" L'initiale correspond à {alt[0]} : date de naissance ou nom à vérifier." if alt else " Nom donné hors règle, ou année fausse."),fiche(i),i)
# ---------- C. parents ----------
C2G=collections.defaultdict(list)
for i,h in H.items():
    y=YR(i)
    for f,sx,lab in (('pere','M','Père'),('mere','F','Mère')):
        n=norm(h.get(f))
        if not n: continue
        if n==norm(h['name']) : add(1,'parents','C0',f"{lab} identique au cheval lui-même.",fiche(i),i); continue
        cand=[c for c in byname.get(n,[]) if c!=i]
        if not cand: continue
        rs=[c for c in cand if H[c].get('race')==h.get('race') or True]
        if all(H[c].get('sexe') and H[c]['sexe']!=sx for c in rs):
            add(1,'parents','C1',f"{lab} « {h[f]} » : toutes les fiches de ce nom au registre sont des {'femelles' if sx=='M' else 'mâles'}.",fiche(i)+" · "+" · ".join(fiche(c) for c in rs),i); continue
        ok=[c for c in rs if H[c].get('sexe') in (sx,None,'')]
        if y and ok and all(YR(c) and y-YR(c)<3 for c in ok):
            C2G[(n,lab,tuple(ok))].append(i)
for (n,lab,ok),kids in C2G.items():
    add(2,'parents','C2',f"{lab} « {H[ok[0]]['name']} » : le registre n'a qu'une fiche de ce nom, née après ou presque en même temps que {len(kids)} de ses produits supposés. C'est sans doute un homonyme plus ancien, absent du registre : la fiche actuelle affiche donc à tort ces produits.",
        "Fiche au registre : "+" · ".join(fiche(c) for c in ok)+" — produits concernés : "+", ".join(f"{H[k]['name']} ({YR(k)})" for k in kids), ok[0])
gm2=collections.defaultdict(list)
for i,h in H.items():
    if h.get('mere') and YR(i): gm2[(norm(h['mere']),YR(i))].append(i)
for k,ids in gm2.items():
    ids=[x for x in ids if not any(tuple(sorted((x,y))) in seen for y in ids if y!=x)]
    # Jumenterie de Meknès mares (name ending in JM, or all foals JM) may have several foals the same year
    jm = k[0].replace('-',' ').split()[-1:]==['JM'] or all(norm(H[x]['name']).split()[-1:]==['JM'] for x in ids)
    if len(ids)>1 and not jm:
        add(2,'parents','C3',f"La jument « {k[0]} » aurait {len(ids)} produits nés en {k[1]} : homonymes à distinguer, mère ou année fausse.", " · ".join(fiche(x) for x in ids), ids[0])
# ---------- D. dates ----------
for i,h in H.items():
    b=str(h.get('born') or '')
    if not b: add(3,'naissance','D0',"Date de naissance absente.",fiche(i),i); continue
    if len(b)==10:
        try:
            import datetime; datetime.date.fromisoformat(b)
        except Exception: add(1,'naissance','D1',f"Date de naissance invalide : {b}.",fiche(i),i)
    y=YR(i)
    if y and y>2026: add(1,'naissance','D2',f"Naissance dans le futur : {b}.",fiche(i),i)
# ---------- E. participations ----------
def rng(label):
    l=label.lower()
    m=re.search(r'de (\d+) à (\d+) ans',l)
    if m: return int(m.group(1)),int(m.group(2))
    m=re.search(r'(\d+) ans? et plus',l)
    if m: return int(m.group(1)),99
    m=re.search(r'(\d+) ans?\b',l)
    if m: return int(m.group(1)),int(m.group(1))
    if 'adulte' in l: return 4,99
    return None
def sexlab(label):
    l=label.lower()
    if re.search(r'pouliche|femelle|poulini|jument',l): return 'F'
    if re.search(r'poulain|mâle|male|étalon|etalon',l): return 'M'
    return None
for k,e in E.items():
    h=H.get(e['horseId']); 
    if not h: continue
    cl=e.get('classeLabel') or ''
    sx=sexlab(cl)
    if sx and h.get('sexe') and sx!=h['sexe']:
        add(1,'coherence','E1',f"Sexe incohérent : la fiche dit {'jument' if h['sexe']=='F' else 'mâle'}, la classe est « {cl} ».",fiche(e['horseId']),e['horseId'],k)
    if e.get('race') and h.get('race') and e['race']!=h['race']:
        add(1,'coherence','E2',f"Race incohérente : fiche {h['race']}, concours {e['race']}.",fiche(e['horseId']),e['horseId'],k)
    r=rng(cl); y=YR(e['horseId'])
    if r and y and e.get('year'):
        a=e['year']-y
        if a<r[0]-0 or a>r[1]:
            add(1 if abs(a-r[0])>=2 and a<r[0] or a<1 else 2,'naissance','E3',f"Âge incohérent : {a} an(s) en {e['year']} pour la classe « {cl} » ({r[0]}{'+' if r[1]==99 else '–'+str(r[1])} ans).",fiche(e['horseId']),e['horseId'],k)
cls=collections.defaultdict(list)
for k,e in E.items(): cls[(e['concoursId'],e.get('classe'))].append(k)
for (cid,cl),ks in cls.items():
    hc=collections.Counter(E[k]['horseId'] for k in ks)
    for hid,n in hc.items():
        if n>1: add(1,'coherence','E4',f"Le même cheval apparaît {n} fois dans la même classe.",fiche(hid),hid,[k for k in ks if E[k]['horseId']==hid][0])
    rc=collections.Counter(E[k].get('rang') for k in ks if E[k].get('rang') is not None)
    for r,n in rc.items():
        if n>1:
            kk=[k for k in ks if E[k].get('rang')==r]
            add(2,'note','E5',f"Rang {r} attribué {n} fois dans la classe {cl}.", " · ".join(NAME(E[k]['horseId'])+f" (n° {E[k].get('dossard')}, note {E[k].get('note','?')})" for k in kk), E[kk[0]]['horseId'], kk[0])
    rk=sorted([k for k in ks if E[k].get('rang') is not None and isinstance(E[k].get('note'),(int,float))],key=lambda k:E[k]['rang'])
    for a,b in zip(rk,rk[1:]):
        if E[b]['note']>E[a]['note']+0.001 and E[b]['rang']>E[a]['rang']:
            add(3,'note','E6',f"Classement et notes inversés dans la classe {cl} : {E[a]['rang']}e avec {E[a]['note']}, {E[b]['rang']}e avec {E[b]['note']}.",NAME(E[a]['horseId'])+" · "+NAME(E[b]['horseId']),E[b]['horseId'],b)
# ---------- F. orthographes (étape 2 : recoupement entre sources) ----------
def pkey(s):
    n=norm(s); n=re.sub(r'^(MR|MME|M) ','',n)
    n=re.sub(r'\b(MED|MOHAMED|MOHAMMED|MHAMED|M HAMED|MOHAMMAD)\b','MOHAMMED',n)
    n=re.sub(r'\b(EL|AL|BEN|BENT|OULD)\b','',n)
    return re.sub(r'[^A-Z]','',n)
for fld,lab in (('proprietaire','Propriétaire'),('naisseur','Naisseur')):
    vals=collections.defaultdict(collections.Counter)
    for h in H.values():
        if h.get(fld): vals[pkey(h[fld])][h[fld].strip()]+=1
    if fld=='proprietaire':
        for e in E.values():
            if e.get('proprietaire'): vals[pkey(e['proprietaire'])][e['proprietaire'].strip()]+=1
    for k,c in vals.items():
        if len(c)>1 and k:
            add(3,fld,'F1',f"{lab} écrit de {len(c)} façons dans le registre : même personne probable, une seule orthographe à retenir.", " · ".join(f"{v} ({n})" for v,n in c.most_common()))
# same horse, sources disagree on owner across years? not an error. Done.
json.dump(F,open('findings.json','w'),ensure_ascii=False,indent=0)
print(len(F)); print(collections.Counter((f['code'],f['g']) for f in F))

# C4 (03/11/2026): Arabe-Barbe foal whose dam name matches only Barbe mares.
# Rule from the user: a Barbe mare can only be covered by a Barbe stallion, so her foal is always Barbe.
# Generated once into c4/audit-140..161.json.
