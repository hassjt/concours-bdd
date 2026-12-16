import json, re, collections, os
exec(open('/home/claude/y23/parse.py').read().split('# --- raw parse')[0])  # helpers + DB knowledge
D = '/home/claude/y23'
rows = json.load(open(f'{D}/rows.json'))
dates = json.load(open(f'{D}/dates.json'))
vers = json.load(open(f'{D}/vers.json'))

OWN = {('meknes_ab','150'):('BENSMAIL ABDELGNI','MILLAD'), ('meknes_b','177'):('EL GLAIDI KARIM','KHOURTOUM'),
       ('marrakech_b','96'):('JAKANI ZAKARIA-E','NASMAT RAYDA'), ('khemisset_ab','71'):('BARGAZ NOUR EDDINE','DALIYA'),
       ('khemisset_ab','118'):('EL HADI MAATI','MACHRIQ')}
PAR = {('eljadida_ab','48'):('CARIM CHOUIRFAT','PICOLA'), ('eljadida_ab','230'):('TAMEL','KAMILAT NAJI'),
       ('bouznika_ab','22'):('DAHAB FATIH','DALALE II'), ('bouznika_ab','96'):('FAJR FATIH','COUMMAYTE'),
       ('bouznika_ab','54'):('FAHL LAHRAOUIYENNE','TAMRATE CHAOUIA'), ('bouznika_ab','137'):('DIKR ARRIZK','AMLAH'),
       ('khemisset_ab','45'):('FARAJI III','BLALA'), ('khemisset_ab','43'):('FARAJI III','GAMIA'),
       ('khemisset_ab','184'):('AL WOUDD - JM','DOUSSIF'), ('khemisset_ab','170'):('AL WOUDD - JM','EMARATIE'),
       ('eljadida_ab','380'):('KHAIR ABOUZID','ENTISSAR KHIR'), ('bouznika_ab','232'):('KOHAYL III','KONOUZ BOUDOUR'),
       ('bouznika_ab','266'):('QUICHT','EL HAKIMA')}
LBL = {'1':'Poulinières suitées de 4 à 8 ans','2':'Poulinières suitées de 9 ans et plus','3':'Poulinières non suitées de 4 à 8 ans',
       '4':'Poulinières non suitées de 9 ans et plus','5':'Pouliches de 3 ans','6':'Pouliches de 2 ans','9':'Poulains de 3 ans','10':'Poulains de 2 ans'}
def label(c, raw):
    if c in LBL: return LBL[c]
    u = norm(raw).replace('Â','A')
    m = re.search(r'(\d) A (\d) ANS', u)
    if c == '7': return f'Mâles de {m.group(1)} à {m.group(2)} ans' if m else 'Mâles adultes'
    m = re.search(r'(\d) ANS ET PLUS', u)
    return f'Mâles de {m.group(1)} ans et plus' if m else 'Mâles âgés'

# concours
CONC = {}
for key, (race, haras, hs) in {k: v[:3] for k, v in FILES.items()}.items():
    rs = 'barbe' if race == 'Barbe' else 'arabe-barbe'
    cid = f'2023-{rs}-regional-{hs}'
    ds = [f'{y}-{m}-{d}' for d, m, y in dates[key]]
    CONC[key] = cid
    CONC[cid] = dict(year=2023, race=race, niveau='regional', haras='Khemisset (hippodrome)' if hs == 'khemisset' else haras,
                     label=f'Régional {race}', dateDebut=ds[0], dateFin=ds[-1],
                     format='Format 2023 : note globale unique (pas de détail standard / mouvements), pas de sous-classes, pas de finale régionale',
                     source='Drive 2023 · PDF « Concours Régional D\'Elevage »')

out = {'concours': {}, 'horses': {}, 'entries': {}}
upd = {}      # horse id -> fields to merge
checks = []
for k in [k for k in CONC if not k.endswith(tuple(FILES)) and k.startswith('2023')]:
    out['concours'][k] = CONC[k]
newh = {}
def same(a, b): return norm(a).replace(' ', '').replace('-', '') == norm(b).replace(' ', '').replace('-', '')
stat = collections.Counter()
for r in rows:
    key = (r['src'], r['dossard'])
    if key in OWN: r['owner'], r['name'] = OWN[key]
    if key in PAR: r['pere'], r['mere'] = PAR[key]
    race, haras = FILES[r['src']][0], CONC[CONC[r['src']]]['haras']
    cid = CONC[r['src']]
    yr = str(r['year'])
    approx = r['born'].endswith('-01-01') and not r['pere']
    born = yr if approx else r['born']
    sexe = 'F' if int(r['classe']) <= 6 else 'M'
    nm = norm(r['name'])
    cand = [i for i in byname.get(nm, []) if horses[i].get('race') == race]
    hit = [i for i in cand if str(horses[i].get('born', ''))[:4] == yr]
    nob = [i for i in cand if not horses[i].get('born')]
    hid = None
    if hit: hid = hit[0]
    elif nob: hid = nob[0]
    if hid:
        stat['existant'] += 1
        h = horses[hid]; u = upd.setdefault(hid, {})
        hb = str(h.get('born') or '')
        if not hb or (len(hb) == 4 and len(born) == 10): u['born'] = born
        elif len(hb) == 10 and len(born) == 10 and hb != born:
            checks.append(dict(type='naissance', horseId=hid, message=f"Date de naissance différente : base {hb}, PDF 2023 {born}", valeur=born))
        for f in ('pere', 'mere', 'naisseur'):
            v = r['naisseur'] if f == 'naisseur' else r[f]
            if not v: continue
            if not h.get(f): u[f] = v
            elif not same(h[f], v):
                if f == 'naisseur' and (norm(v) in norm(h[f]) or norm(h[f]) in norm(v)): continue
                checks.append(dict(type='parents' if f != 'naisseur' else 'naisseur', horseId=hid,
                                   message=f"{ {'pere':'Père','mere':'Mère','naisseur':'Naisseur'}[f] } différent : base « {h[f]} », PDF 2023 « {v} »", valeur=v))
        if not h.get('sexe'): u['sexe'] = sexe
        if not u: del upd[hid]
    else:
        base = f"{slug(nm)}-{yr}"
        if nm in newh and newh[nm][1] == yr: hid = newh[nm][0]
        else:
            hid = base
            if hid in horses or hid in out['horses']: hid = base + ('-ab' if race == 'Arabe-Barbe' else '-b')
            stat['nouveau'] += 1
            out['horses'][hid] = dict(name=nm, born=born, sexe=sexe, race=race, pere=r['pere'], mere=r['mere'],
                                      proprietaire=r['owner'], naisseur=r['naisseur'], source='Résultats 2023')
            newh[nm] = (hid, yr)
            if cand:
                checks.append(dict(type='nom', horseId=hid, message=f"Homonyme existant ({', '.join(cand)}) mais année différente ({yr}) : vérifier s'il s'agit du même cheval", valeur=nm))
    eid = f"{cid}__{r['classe']}-{r['dossard']}"
    out['entries'][eid] = dict(horseId=hid, concoursId=cid, year=2023, race=race, niveau='regional', haras=haras,
                               classe=r['classe'], classeLabel=label(r['classe'], r['classeLabel']), dossard=r['dossard'],
                               proprietaire=r['owner'], rang=r['rang'], note=r['note'])
    if r['year'] >= 2015 and not r['pere']:
        checks.append(dict(type='parents', horseId=hid, message=f"Né en {yr} sans père/mère déclarés dans le PDF 2023", valeur=''))
    for c in checks:
        if 'entryId' not in c and c['horseId'] == hid:
            c.update(entryId=eid, concoursId=cid, classe=r['classe'], dossard=r['dossard'], race=race, year=2023, status='open')
# dedupe checks
seen = set(); ck = {}
for c in checks:
    s = (c['horseId'], c['message'])
    if s in seen: continue
    seen.add(s); ck[f"c2023-{len(ck)+1:03d}"] = c
out['checks'] = ck
json.dump(out, open(f'{D}/out.json', 'w'), ensure_ascii=False, indent=1)
json.dump(upd, open(f'{D}/upd.json', 'w'), ensure_ascii=False, indent=1)
print(stat, 'new horses', len(out['horses']), 'entries', len(out['entries']), 'updates', len(upd), 'checks', len(ck))
print(collections.Counter(tuple(sorted(u)) for u in upd.values()))
for k, c in ck.items(): print(k, c['horseId'], c['message'])
