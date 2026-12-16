"""Contrôle SOREC par année de naissance (père, mère, père de la mère, naisseur).
usage: python3 decide_y.py ANNEE   (lit yANNEE/horses/*.json et yANNEE/sorec.json)"""
import json, glob, re, sys, difflib, datetime, collections
sys.path.insert(0, '/home/claude/b26'); sys.path.insert(0, '/home/claude/b26/so')
from diffdesc import describe
from own_dec import EXC
Y = sys.argv[1]; B = f'/home/claude/b26/y{Y}'
H = {f.split('/')[-1][:-5]: json.load(open(f)) for f in glob.glob(B + '/horses/*.json')}
R = json.load(open(B + '/sorec.json'))
key = {(h['name'].strip().upper(), 'A' if h['race'] == 'Arabe-Barbe' else 'B'): k for k, h in H.items()}
SUF = r'\s+(ARABE-BARBE|ARBE|BARBE|AR|PSA|PS|AA|SF|TF|R\.N\.C|CSM|ANGLO-ARABE|PUR SANG ARABE)$'
RACE = {'ARBE': 'Arabe-Barbe', 'ARABE-BARBE': 'Arabe-Barbe', 'BARBE': 'Barbe', 'AR': 'Pur-sang arabe'}
def split(s):
    s = re.sub(r'\s*\([\d.,]+\s*%\)\s*$', '', (s or '').strip())
    m = re.search(SUF, s); race = RACE.get(m.group(1), m.group(1)) if m else ''
    return re.sub(SUF, '', s).strip(), race
def N(s): return re.sub(r'\s+', ' ', (s or '').upper().replace(' - ', '-').replace(' -', '-').replace('- ', '-').replace('"', '')).strip()
PREF = r'^(MR|MME|MLLE|DR|DRV|ELVER|M\.)\s+'
def person(s):
    s = N(s)
    while re.match(PREF, s): s = re.sub(PREF, '', s)
    s = re.sub(r'^HN\s+', '', s); s = re.sub(r'^GR\s+', '', s)
    if s in ('HN', ''): s = 'HARAS ET JUMENTERIE DE MEKNES' if s == 'HN' else s
    if s == 'GR': s = 'GARDE ROYALE'
    return s.replace('« ', '').replace(' »', '').strip()
def lev(a, b):
    p = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        c = [i]
        for j, cb in enumerate(b, 1): c.append(min(p[j] + 1, c[j - 1] + 1, p[j - 1] + (ca != cb)))
        p = c
    return p[-1]
EXS = {frozenset(x) for x in EXC}
def same_person(a, b):
    if a == b or sorted(a.split()) == sorted(b.split()): return True
    if lev(a, b) > 2: return False
    ta, tb = a.split(), b.split()
    if len(ta) == len(tb):
        for x, y in zip(ta, tb):
            if x != y and frozenset((x, y)) in EXS: return False
    return True
def sx(s): return {'M': 'M', 'F': 'F'}.get(s, '')
today = datetime.date.today().isoformat()
writes, checks, rep = [], [], collections.defaultdict(list)
LAB = {'pere': 'père', 'mere': 'mère', 'pereMere': 'père de la mère', 'naisseur': 'naisseur'}
for k, r in R.items():
    nm, rc = k.split('|'); hid = key[(nm, rc)]; h = H[hid]
    st = r.get('st')
    if st != 'ok':
        rep[st].append(hid)
        if st in ('none', 'multi'):
            rows = r.get('rows') or []
            if st == 'none':
                msg = f"Contrôle SOREC ({h['name']}, {Y}) : aucun cheval de ce nom en {h['race']} né en {Y} sur le site SOREC" + (f" (même nom, autres années : {', '.join(x['annee'] for x in rows[:5])})" if rows else "") + ". Nom à vérifier (lecture du catalogue ?). Fiche non modifiée."
            else:
                msg = f"Contrôle SOREC ({h['name']}, {Y}) : {len(rows)} chevaux de ce nom à la SOREC ; impossible de choisir. Fiche non modifiée."
            checks.append((hid, 'nom', msg, '; '.join(f"{x['nom']} {x['race']} {x['annee']} par {x['pere']} × {x['mere']}" for x in rows[:5])))
        continue
    row = r['rows'][0]; f = r.get('f') or {}
    if f.get('nom') and N(f['nom']) != N(h['name']):
        rep['fiche ≠'].append(hid); continue
    pe, per = split(row['pere']); me, mer = split(row['mere']); pm, pmr = split(row['pm'])
    sor = {'pere': pe, 'mere': me, 'pereMere': pm, 'naisseur': person(f.get('naisseur'))}
    upd, probs, fixed = {}, [], []
    for fld in ('pere', 'mere', 'pereMere'):
        cur, val = (h.get(fld) or '').strip(), sor[fld]
        if not val: continue
        if not cur: upd[fld] = val; rep['ajout ' + LAB[fld]].append(hid); continue
        if N(cur) == N(val): continue
        ratio = difflib.SequenceMatcher(None, N(cur), N(val)).ratio()
        if ratio < 0.5 or (fld == 'mere' and h.get('mereId')):
            probs.append((fld, cur, val))
        else:
            upd[fld] = val; fixed.append(f"{LAB[fld]} {cur} → {val}")
    cur, val = person(h.get('naisseur')), sor['naisseur']
    if val:
        if not cur: upd['naisseur'] = val; rep['ajout naisseur'].append(hid)
        elif cur != val:
            if same_person(cur, val): upd['naisseur'] = val; fixed.append(f"naisseur {h.get('naisseur')} → {val}")
            else: probs.append(('naisseur', h.get('naisseur'), val))
        elif (h.get('naisseur') or '') != val: upd['naisseur'] = val
    if sx(f.get('sexe')) and h.get('sexe') and sx(f['sexe']) != h['sexe']:
        probs.append(('sexe', h['sexe'], f['sexe']))
    for fld in ('pereRace', 'mereRace'):
        v = per if fld == 'pereRace' else mer
        if v and not h.get(fld): upd[fld] = v
    if f.get('sang') and h.get('sangArabe') in (None, ''):
        try: upd['sangArabe'] = float(f['sang'].replace(',', '.'))
        except: pass
    if row.get('id') and not h.get('identifiantSorec'): upd['identifiantSorec'] = row['id']
    if f.get('robe') and not h.get('robe'): upd['robe'] = f['robe']
    if f.get('prop') and not h.get('proprietaire'): upd['proprietaire'] = person(f['prop'])
    if fixed: rep['corrigé'].append((hid, '; '.join(fixed)))
    if probs:
        rep['écart'].append(hid)
        txt = []
        for fld, c, v in probs:
            d = describe(N(c), N(v)) if fld != 'sexe' else ''
            txt.append(f"{LAB.get(fld, fld)} : registre « {c} », SOREC « {v} »" + (f" → {d}" if d else ''))
        typ = 'naisseur' if all(p[0] == 'naisseur' for p in probs) else 'parents'
        checks.append((hid, typ, f"Écart registre / SOREC ({h['name']}, {Y}) — " + ' ; '.join(txt) + ". Ces champs n'ont pas été modifiés : à vérifier.",
                       f"SOREC : {row['pere']} × {row['mere']}, père de la mère {row['pm'] or '—'}, naisseur {sor['naisseur'] or '—'} (identifiant {row.get('id')})"))
    if upd:
        upd['sorecMaj'] = today
        writes.append({'op': 'update', 'collection': 'horses', 'doc_id': hid, 'data': upd})
cw = []
for i, (hid, typ, msg, val) in enumerate(checks, 1):
    h = H[hid]
    cw.append({'op': 'set', 'collection': 'checks', 'doc_id': f'sorec{Y}b-{i:03d}', 'data': {
        'classe': '', 'concoursId': f'Contrôle SOREC · nés en {Y}', 'dossard': '', 'entryId': '', 'horseId': hid,
        'race': h['race'], 'source': 'SOREC', 'status': 'open', 'year': int(Y), 'type': typ, 'message': msg, 'valeur': val}})
json.dump(writes, open(B + '/writes.json', 'w'), ensure_ascii=False)
json.dump(cw, open(B + '/checks.json', 'w'), ensure_ascii=False)
json.dump(rep, open(B + '/rep.json', 'w'), ensure_ascii=False, indent=0)
print(len(writes), 'mises à jour,', len(cw), 'points à vérifier')
print({k: len(v) for k, v in rep.items()})
