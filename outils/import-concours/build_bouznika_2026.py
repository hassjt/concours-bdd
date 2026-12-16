import json, re, glob, os, collections, unicodedata, sys
D = '/home/claude/y26ab'; H = '/home/claude/h26/horses'
SRC = D + '/tr/BOUZNIKA.txt'
HARAS = 'Bouznika'; HS = 'bouznika'
DATES = {'J1': '2026-07-06', 'J2': '2026-07-07', 'J3': '2026-07-08'}
FIN_DATE = '2026-07-08'
CID = f'2026-arabe-barbe-regional-{HS}'; FID = f'2026-arabe-barbe-finale-{HS}'
LBL = {1: 'Pouliches de 2 ans', 2: 'Pouliches de 3 ans', 3: 'Femelles de 4 à 6 ans', 4: 'Femelles de 7 à 9 ans',
       5: 'Femelles de 10 à 12 ans', 6: 'Femelles de 13 ans et plus', 7: 'Poulains de 2 ans', 8: 'Poulains de 3 ans',
       9: 'Mâles approuvés de 4 à 7 ans', 10: 'Mâles approuvés de 8 ans et plus'}

def N(s): return re.sub(r'\s+', ' ', str(s or '').upper().replace('’', "'")).strip()
def K(s): return re.sub(r'[^A-Z0-9]', '', N(s))
def slug(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower(); return re.sub(r'[^a-z0-9]+', '-', s).strip('-')
APO = re.compile(r"\bM (HAMED|BAREK|HAMMED)\b")
def fixp(s): return APO.sub(r"M'\1", N(s))

# ---- parse transcription
blocks = []; cur = None
for l in open(SRC):
    l = l.rstrip('\n')
    if l.startswith('## '):
        m = re.match(r'## (\S+) (\S+)(.*)', l); cur = {'id': m.group(1), 'kind': m.group(2), 'hdr': m.group(3).strip(), 'rows': []}
        if cur['kind'] == 'RES':
            mm = re.match(r'(J\d|J\?|F)\s+C(\d+)', cur['hdr']); cur['ph'] = mm.group(1); cur['cls'] = int(mm.group(2))
        if cur['kind'] in ('CAT', 'FCAT'): cur['cls'] = int(re.search(r'C(\d+)', cur['hdr']).group(1))
        blocks.append(cur)
    elif l.strip() and cur: cur['rows'].append([x.strip() for x in l.split('|')])
res = [b for b in blocks if b['kind'] == 'RES']; cat = [b for b in blocks if b['kind'] == 'CAT']
R = collections.defaultdict(dict)
for b in res:
    for r in b['rows']: R[(b['ph'], b['cls'])][r[0]] = r
for b in cat:
    v = collections.Counter()
    for r in b['rows']:
        for ph in DAYS if (DAYS := ('J1', 'J2', 'J3')) else ():
            for x in R.get((ph, b['cls']), {}).values():
                if x[1] == r[0] and K(x[2]) == K(r[1]): v[ph] += 1
    assert v, b['id']; b['day'] = v.most_common(1)[0][0]
C = collections.defaultdict(dict)
for b in cat:
    for r in b['rows']: C[(b['day'], b['cls'])][int(r[0])] = r

# ---- existing horses
horses = {os.path.basename(f)[:-5]: json.load(open(f)) for f in glob.glob(H + '/*.json')}
byname = collections.defaultdict(list)
for hid, h in horses.items(): byname[K(h.get('name'))].append(hid)

out = {'concours': {}, 'horses': {}, 'entries': {}, 'checks': {}}; upd = {}; checks = []; stat = collections.Counter()
FMT = ("Format 2026 : festival sur 3 journées (6, 7 et 8 juillet), dossards numérotés à part chaque journée ; "
       "classes 1–6 femelles, 7–10 mâles ; notes TYPE + MOUVEMENT + TOTAL (le TYPE est enregistré dans la colonne « Impression gén. »). "
       "Code de classe « 3 · J2 » = classe 3 de la 2e journée ; les 2 premiers de chaque classe et de chaque journée vont en finale régionale")
out['concours'][CID] = dict(year=2026, race='Arabe-Barbe', niveau='regional', haras=HARAS, label='Festival du cheval Arabe-Barbe',
                            dateDebut=DATES['J1'], dateFin=DATES['J3'], format=FMT,
                            source='Drive 2026 · ARBE Bouznika (catalogues par journée + captures des résultats)')
out['concours'][FID] = dict(year=2026, race='Arabe-Barbe', niveau='finale', haras=HARAS, label='Finale régionale Arabe-Barbe',
                            dateDebut=FIN_DATE, dateFin=FIN_DATE,
                            format=("Finale du festival : 2 premiers de chaque classe et de chaque journée ; notes cumulées (TYPE + MOUVEMENT, total ~157–192, "
                                    "TYPE enregistré dans « Impression gén. ») ; dossards propres à la finale ; date non indiquée sur les captures (enregistrée au 8 juillet)"),
                            source='Drive 2026 · ARBE Bouznika (captures « Finale »)')

newh = {}
def resolve(name, born, sexe, pere='', mere='', robe='', own='', nais='', ctx=None):
    nm = N(name); yr = born[:4] if born else ''
    cand = [i for i in byname.get(K(nm), []) if horses[i].get('race') == 'Arabe-Barbe']
    hit = [i for i in cand if yr and str(horses[i].get('born', ''))[:4] == yr]
    nob = [i for i in cand if not horses[i].get('born')]
    if not yr and len(cand) == 1: hit = cand
    hid = hit[0] if hit else (nob[0] if nob else None)
    if hid:
        stat['existant'] += 1; h = horses[hid]; u = upd.setdefault(hid, {})
        hb = str(h.get('born') or '')
        if born and (not hb or (len(hb) == 4 and len(born) == 10)): u['born'] = born
        elif born and len(hb) == 10 and len(born) == 10 and hb != born:
            checks.append(dict(type='naissance', horseId=hid, message=f"Date de naissance différente : base {hb}, catalogue 2026 {born}", valeur=born, _ctx=ctx))
        for fld, v in (('pere', pere), ('mere', mere), ('naisseur', nais), ('robe', robe)):
            if not v: continue
            if not h.get(fld): u[fld] = v
            elif K(h[fld]) != K(v):
                if fld == 'robe': continue
                if fld == 'naisseur' and (K(v) in K(h[fld]) or K(h[fld]) in K(v)): continue
                lab = {'pere': 'Père', 'mere': 'Mère', 'naisseur': 'Naisseur'}[fld]
                checks.append(dict(type='parents' if fld != 'naisseur' else 'naisseur', horseId=hid,
                                   message=f"{lab} différent : base « {h[fld]} », catalogue 2026 « {v} »", valeur=v, _ctx=ctx))
        if own and K(h.get('proprietaire')) != K(own): u['proprietaire'] = own
        if not h.get('sexe'): u['sexe'] = sexe
        if not u: del upd[hid]
        return hid
    key = (K(nm), yr)
    if key in newh: return newh[key]
    hid = f'{slug(nm)}-{yr}' if yr else slug(nm)
    while hid in horses or hid in out['horses']: hid += '-ab'
    stat['nouveau'] += 1
    d = dict(name=nm, born=born or None, sexe=sexe, race='Arabe-Barbe', robe=robe, pere=pere, mere=mere, proprietaire=own, naisseur=nais, source='Catalogue Bouznika 2026')
    out['horses'][hid] = {k: v for k, v in d.items() if v not in (None, '')}
    newh[key] = hid
    if cand: checks.append(dict(type='nom', horseId=hid, message=f"Homonyme existant ({', '.join(cand)}) mais année différente ({yr or '?'}) : vérifier s'il s'agit du même cheval", valeur=nm, _ctx=ctx))
    return hid

def isodate(s, pere):
    d, m, y = s.split('/'); return y if (d == '01' and m == '01' and not pere) else f'{y}-{m}-{d}'

dayhorse = {}  # (cls, K(name)) -> (hid, own)
for ph in ('J1', 'J2', 'J3'):
    jn = int(ph[1])
    for c in range(1, 11):
        cc = C.get((ph, c), {}); rr = R.get((ph, c), {})
        code = f'{c} · {ph}'; lab = f"{LBL[c]} — {jn}{'re' if jn == 1 else 'e'} journée ({DATES[ph][8:]}/07)"
        sexe = 'F' if c <= 6 else 'M'
        bydos = {int(x[1]): x for x in rr.values()}
        for dos in sorted(set(cc) | set(bydos)):
            r = cc.get(dos); x = bydos.get(dos)
            eid = f'{CID}__J{jn}-{c}-{dos}'
            ctx = dict(concoursId=CID, classe=code, dossard=str(dos), entryId=eid)
            if r:
                _, name, ne, robe, pere, mere, own, nais = r
                pere, mere, own, nais, robe = fixp(pere), fixp(mere), fixp(own), fixp(nais), N(robe)
                born = isodate(ne, pere) if ne else ''
                hid = resolve(name, born, sexe, pere, mere, robe, own, nais, ctx)
                if x and K(x[2]) != K(name):
                    checks.append(dict(type='nom', horseId=hid, message=f"Nom écrit « {x[2]} » sur l'écran de résultats, « {name} » au catalogue (catalogue retenu)", valeur=N(name), _ctx=ctx))
                if x and K(x[3]) != K(own):
                    checks.append(dict(type='proprietaire', horseId=hid, message=f"Propriétaire « {x[3]} » sur l'écran de résultats, « {own} » au catalogue (catalogue retenu)", valeur=own, _ctx=ctx))
            else:
                name, own = x[2], fixp(x[3]); hid = resolve(name, '', sexe, own=own, ctx=ctx)
                checks.append(dict(type='manquant', horseId=hid, message=f"Dossard {dos} classé {x[0]}e ({x[2]}, {own}) mais absent du catalogue de la journée : date de naissance et parents inconnus", valeur=N(name), _ctx=ctx))
            e = dict(horseId=hid, concoursId=CID, year=2026, race='Arabe-Barbe', niveau='regional', haras=HARAS, classe=code, classeLabel=lab,
                     dossard=str(dos), proprietaire=own, journee=jn, date=DATES[ph])
            if x:
                e.update(rang=int(re.match(r'\d+', x[0]).group(0)), impression=float(x[4]), mouvement=float(x[5]), note=float(x[6]))
                if int(re.match(r'\d+', x[0]).group(0)) <= 2: dayhorse.setdefault((c, K(N(r[1] if r else name))), (hid, own))
            out['entries'][eid] = e; stat['entries'] += 1

# finale
for c in range(1, 11):
    fin = R.get(('F', c), {})
    for x in fin.values():
        dos = x[1]; eid = f'{FID}__{c}-{dos}'
        hid = dayhorse.get((c, K(x[2])))
        ctx = dict(concoursId=FID, classe=str(c), dossard=dos, entryId=eid)
        if hid: hid = hid[0]
        else:
            hid = resolve(x[2], '', 'F' if c <= 6 else 'M', own=fixp(x[3]), ctx=ctx)
            checks.append(dict(type='nom', horseId=hid, message=f"Finaliste « {x[2]} » non retrouvé parmi les 2 premiers des journées", valeur=N(x[2]), _ctx=ctx))
        out['entries'][eid] = dict(horseId=hid, concoursId=FID, year=2026, race='Arabe-Barbe', niveau='finale', haras=HARAS, classe=str(c), classeLabel=LBL[c],
                                   dossard=dos, proprietaire=fixp(x[3]), rang=int(x[0]), impression=float(x[4]), mouvement=float(x[5]), note=float(x[6]), date=FIN_DATE)
        stat['finale'] += 1
    # qualified but absent
    fk = {K(x[2]) for x in fin.values()}
    for (cc, kn), (hid, own) in dayhorse.items():
        if cc == c and kn not in fk:
            nm = out['horses'].get(hid, horses.get(hid, {})).get('name', hid)
            checks.append(dict(type='manquant', horseId=hid, message=f"{nm} (2 premiers d'une journée, classe {c}) absent de l'écran de finale ({len(fin)} chevaux affichés) : forfait, ou 6e ligne sur une capture illisible ?", valeur=nm,
                               _ctx=dict(concoursId=FID, classe=str(c), dossard='', entryId='')))
checks.append(dict(type='manquant', horseId='', message="3 petites captures illisibles dans le dossier Bouznika (contenu inconnu ; peut-être les 6es places des finales classes 4, 8 et 10)", valeur='',
                   _ctx=dict(concoursId=FID, classe='', dossard='', entryId='')))
n = 0
for c in checks:
    ctx = c.pop('_ctx') or {}; c.update(ctx); c.update(race='Arabe-Barbe', year=2026, status='open'); n += 1
    out['checks'][f'c2026ab-{n:03d}'] = c
json.dump(out, open(D + '/bz_out.json', 'w'), ensure_ascii=False, indent=1); json.dump(upd, open(D + '/bz_upd.json', 'w'), ensure_ascii=False, indent=1)
print(stat, 'new', len(out['horses']), 'entries', len(out['entries']), 'upd', len(upd), 'checks', len(out['checks']))
for k, c in out['checks'].items(): print(k, c['horseId'], c['message'])
print(collections.Counter(tuple(sorted(u)) for u in upd.values()).most_common(12))
