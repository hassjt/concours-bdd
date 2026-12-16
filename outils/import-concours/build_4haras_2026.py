"""Intégration 2026 Arabe-Barbe : El Jadida, Meknès, Oujda, Marrakech (même modèle que Bouznika).
Sorties : out4/<doc>.json (un fichier par document), plan4.json (liste des écritures), rapport4.txt"""
import json, re, glob, os, collections, unicodedata, difflib
D = '/home/claude/y26ab'; H = '/home/claude/db29/horses'
OUT = D + '/out4'
HV = json.load(open('/home/claude/db29/hver.json'))
HARAS = {
    'ELJADIDA': dict(name='El Jadida', slug='el-jadida', dates={'J1': '2026-06-29', 'J2': '2026-06-30', 'J3': '2026-07-01'},
                     deb='2026-06-29', fin='2026-07-01', fdate='2026-07-01', jours='3 journées (29 juin, 30 juin et 1er juillet)'),
    'MEKNES': dict(name='Meknès', slug='meknes', dates={f'J{i}': f'2026-07-{21 + i}' for i in range(1, 6)},
                   deb='2026-07-22', fin='2026-07-26', fdate='2026-07-26', jours='5 journées (22 au 26 juillet)'),
    'OUJDA': dict(name='Oujda', slug='oujda', dates={}, deb='2026-08-01', fin='2026-08-01', fdate='2026-08-01',
                  jours='plusieurs journées (seule la date du 1er août figure sur les documents)'),
    'MARRAKECH': dict(name='Marrakech', slug='marrakech', dates={}, deb='2026-07-15', fin='2026-07-16', fdate='2026-07-16',
                      jours='6 journées de catalogues (documents datés des 15 et 16 juillet)'),
}
LBL = {1: 'Pouliches de 2 ans', 2: 'Pouliches de 3 ans', 3: 'Femelles de 4 à 6 ans', 4: 'Femelles de 7 à 9 ans',
       5: 'Femelles de 10 à 12 ans', 6: 'Femelles de 13 ans et plus', 7: 'Poulains de 2 ans', 8: 'Poulains de 3 ans',
       9: 'Mâles approuvés de 4 à 7 ans', 10: 'Mâles approuvés de 8 ans et plus'}
AGES = {1: (2, 2), 2: (3, 3), 3: (4, 6), 4: (7, 9), 5: (10, 12), 6: (13, 40), 7: (2, 2), 8: (3, 3), 9: (4, 7), 10: (8, 40)}

def N(s): return re.sub(r'\s+', ' ', str(s or '').upper().replace('’', "'")).strip()
def K(s): return re.sub(r'[^A-Z0-9]', '', N(s))
def sim(a, b): return difflib.SequenceMatcher(None, K(a), K(b)).ratio()
def slug(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower(); return re.sub(r'[^a-z0-9]+', '-', s).strip('-')
APO = re.compile(r"\bM (HAMED|BAREK|HAMMED|HAMMAD)\b")
def fixp(s): return APO.sub(r"M'\1", N(s))
def isodate(s, pere):
    d, m, y = s.split('/'); return y if (d == '01' and m == '01' and not pere) else f'{y}-{m}-{d}'
def rint(x): return int(re.match(r'\d+', x).group(0))

# ---------------- chevaux existants
horses = {os.path.basename(f)[:-5]: json.load(open(f)) for f in glob.glob(H + '/*.json')}
byname = collections.defaultdict(list)
for hid, h in horses.items(): byname[K(h.get('name'))].append(hid)
out = {'concours': {}, 'horses': {}, 'entries': {}, 'checks': {}}
upd = {}; checks = []; stat = collections.Counter(); newh = {}

def resolve(name, born, sexe, cls, pere='', mere='', robe='', own='', nais='', ctx=None, src=''):
    nm = N(name); yr = born[:4] if born else ''
    lo, hi = AGES[cls]
    cand = [i for i in byname.get(K(nm), []) if horses[i].get('race') == 'Arabe-Barbe' and (horses[i].get('sexe') in (None, '', sexe))]
    cand += [i for i in byname.get(K(nm), []) if i in out['horses'] and i not in cand]
    def by(i): return str((horses.get(i) or out['horses'].get(i) or {}).get('born') or '')[:4]
    hit = [i for i in cand if yr and by(i) == yr]
    if not yr:
        ok = [i for i in cand if by(i) and lo <= 2026 - int(by(i)) <= hi]
        if len(ok) == 1: hit = ok
        elif len(ok) > 1:
            oo = [i for i in ok if K((horses.get(i) or out['horses'].get(i)).get('proprietaire')) == K(own)]
            hit = oo[:1] if len(oo) == 1 else []
            if not hit: checks.append(dict(type='nom', horseId=ok[0], message=f"{nm} : plusieurs fiches possibles ({', '.join(ok)}) et aucune date au catalogue ; rattaché à {ok[0]}, à vérifier", valeur=nm, _ctx=ctx)); hit = ok[:1]
    nob = [i for i in cand if not by(i)]
    hid = hit[0] if hit else (nob[0] if nob else None)
    if hid and hid in out['horses']:
        h = out['horses'][hid]
        for fld, v in (('born', born), ('pere', pere), ('mere', mere), ('naisseur', nais), ('robe', robe)):
            if v and not h.get(fld): h[fld] = v
        if own: h['proprietaire'] = own
        return hid
    if hid:
        stat['existant'] += 1; h = horses[hid]; u = upd.setdefault(hid, {})
        hb = str(h.get('born') or '')
        if born and (not hb or (len(hb) == 4 and len(born) == 10)): u['born'] = born
        elif born and len(hb) == 10 and len(born) == 10 and hb != born and hb[5:] != '01-01':
            checks.append(dict(type='naissance', horseId=hid, message=f"Date de naissance différente : base {hb}, catalogue {src} {born}", valeur=born, _ctx=ctx))
        elif born and len(hb) == 10 and hb[5:] == '01-01' and len(born) == 10 and hb != born: u['born'] = born
        for fld, v in (('pere', pere), ('mere', mere), ('naisseur', nais), ('robe', robe)):
            if not v: continue
            if not h.get(fld) and not u.get(fld): u[fld] = v
            elif h.get(fld) and K(h[fld]) != K(v):
                if fld == 'robe': continue
                if fld == 'naisseur' and (K(v) in K(h[fld]) or K(h[fld]) in K(v) or sim(v, h[fld]) > .8): continue
                if sim(v, h[fld]) > .85: continue
                lab = {'pere': 'Père', 'mere': 'Mère', 'naisseur': 'Naisseur'}[fld]
                checks.append(dict(type='parents' if fld != 'naisseur' else 'naisseur', horseId=hid,
                                   message=f"{lab} différent : base « {h[fld]} », catalogue {src} « {v} »", valeur=v, _ctx=ctx))
        if own and K(h.get('proprietaire')) != K(own): u['proprietaire'] = own
        if not h.get('sexe'): u['sexe'] = sexe
        if not u: del upd[hid]
        return hid
    if not yr and lo == hi: yr = str(2026 - lo); born = born or yr
    key = (K(nm), yr)
    if key in newh: return newh[key]
    hid = f'{slug(nm)}-{yr}' if yr else slug(nm)
    while hid in horses or hid in out['horses']: hid += '-ab'
    stat['nouveau'] += 1
    d = dict(name=nm, born=born or None, sexe=sexe, race='Arabe-Barbe', robe=robe, pere=pere, mere=mere, proprietaire=own, naisseur=nais, source=f'Catalogue {src}')
    out['horses'][hid] = {k: v for k, v in d.items() if v not in (None, '')}
    newh[key] = hid; byname[K(nm)].append(hid)
    if cand: checks.append(dict(type='nom', horseId=hid, message=f"Homonyme existant ({', '.join(cand)}) mais année différente ({yr or '?'}) : vérifier s'il s'agit du même cheval", valeur=nm, _ctx=ctx))
    return hid

# ---------------- lecture d'une transcription
def lire(code):
    blocks = []; cur = None
    for l in open(f'{D}/tr/{code}.txt'):
        l = l.rstrip('\n')
        if l.startswith('## '):
            m = re.match(r'## (\S+) (\S+)(.*)', l); cur = dict(id=m.group(1), kind=m.group(2), hdr=m.group(3).strip(), rows=[]); blocks.append(cur)
            if cur['kind'] == 'RES':
                mm = re.match(r'(J\d|J\?|F)\s+C(\d+)', cur['hdr']); cur['ph'] = mm.group(1); cur['cls'] = int(mm.group(2))
            elif cur['kind'] in ('CAT', 'FCAT'): cur['cls'] = int(re.search(r'C(\d+)', cur['hdr']).group(1))
            cur['ocr'] = 'OCR' in cur['hdr']
        elif l.strip() and cur: cur['rows'].append([x.strip() for x in l.split('|')])
    return blocks

rapport = []
def traiter(code):
    cfg = HARAS[code]; HN = cfg['name']; HS = cfg['slug']; SRC = f'{HN} 2026'
    CID = f'2026-arabe-barbe-regional-{HS}'; FID = f'2026-arabe-barbe-finale-{HS}'
    blocks = lire(code)
    res = [b for b in blocks if b['kind'] == 'RES' and b['ph'] != 'F']
    fres = [b for b in blocks if b['kind'] == 'RES' and b['ph'] == 'F']
    cats = [b for b in blocks if b['kind'] == 'CAT']
    fcat = [b for b in blocks if b['kind'] == 'FCAT']
    ill = sum(1 for b in blocks if b['kind'] == 'ILLISIBLE')
    # --- lien résultat -> page de catalogue (même classe, même dossard, nom proche)
    def page_of(b):
        votes = collections.Counter()
        for r in b['rows']:
            for c in cats:
                if c['cls'] != b['cls']: continue
                for x in c['rows']:
                    if x[0] == r[1] and sim(x[1], r[2]) > .7: votes[c['id']] += 1
        return votes
    for b in res: b['pages'] = page_of(b)
    # --- sessions : blocs de même journée + classe, sans conflit de rangs, ou recoupant les mêmes dossards / pages
    sessions = []
    def ranks(b): return {r[0] for r in b['rows']}
    def doss(b): return {(r[1], K(r[2])) for r in b['rows']}
    order = sorted(res, key=lambda b: (b['ph'] == 'J?', b['ocr'], min(rint(r[0]) for r in b['rows']) if b['rows'] else 99))
    for b in order:
        if not b['rows']: continue
        best = None
        for s in sessions:
            if s['cls'] != b['cls']: continue
            same_lab = s['ph'] == b['ph'] or b['ph'] == 'J?' or s['ph'] == 'J?'
            shared = len(doss(b) & s['doss'])
            pages = set(b['pages']) & s['pages']
            if shared: sc = 3
            elif pages: sc = 2
            elif same_lab and b['ph'] != 'J?' and not (ranks(b) & set(s['rows'])): sc = 1
            else: continue
            if not same_lab and sc < 2: continue
            if best is None or sc > best[0]: best = (sc, s)
        if best:
            s = best[1]
            if s['ph'] == 'J?' and b['ph'] != 'J?': s['ph'] = b['ph']
        else:
            s = dict(cls=b['cls'], ph=b['ph'], rows={}, ocrrank=set(), doss=set(), pages=set(), blocks=[]); sessions.append(s)
        for r in b['rows']:
            k = r[0]
            if k in s['rows'] and K(s['rows'][k][2]) != K(r[2]):
                if b['ocr'] and k not in s['ocrrank']: continue  # l'écran net prime sur l'OCR
                if not b['ocr'] and k in s['ocrrank']: pass
                elif sim(s['rows'][k][2], r[2]) < .7:
                    checks.append(dict(type='rang', horseId='', message=f"{HN} {b['ph']} classe {b['cls']} : rang {k} lu « {s['rows'][k][2]} » sur un écran et « {r[2]} » sur un autre (premier retenu)", valeur='', _ctx=dict(concoursId=CID, classe='', dossard='', entryId='')))
                    continue
            s['rows'][k] = r
            if b['ocr']: s['ocrrank'].add(k)
            else: s['ocrrank'].discard(k)
        s['doss'] |= doss(b); s['pages'] |= set(b['pages']); s['blocks'].append(b['id'])
    # libellés en double (même journée + classe, sessions distinctes) -> « J1 bis »
    seen = collections.Counter()
    for s in sorted(sessions, key=lambda s: -len(s['rows'])):
        if s['ph'] == 'J?': continue
        seen[(s['ph'], s['cls'])] += 1
        s['lab'] = s['ph'] if seen[(s['ph'], s['cls'])] == 1 else f"{s['ph']} bis"
        if s['lab'].endswith('bis'):
            checks.append(dict(type='manquant', horseId='', message=f"{HN} : deux écrans « {s['ph']} » différents pour la classe {s['cls']} (dossards distincts) ; le second est enregistré comme « {s['ph']} bis » (journée réelle à confirmer)", valeur='', _ctx=dict(concoursId=CID, classe=f"{s['cls']} · {s['lab']}", dossard='', entryId='')))
    # --- pages de catalogue -> session
    pg_sess = {}
    for c in cats:
        best = None
        for s in sessions:
            if s['cls'] == c['cls'] and c['id'] in s['pages']:
                v = sum(1 for x in c['rows'] if any(x[0] == r[1] and sim(x[1], r[2]) > .7 for r in s['rows'].values()))
                if best is None or v > best[0]: best = (v, s)
        if best: pg_sess[c['id']] = best[1]
    days = sorted({s['ph'] for s in sessions if s['ph'].startswith('J') and s['ph'] != 'J?'} | set(cfg['dates']))
    for c in cats:
        if c['id'] in pg_sess: continue
        taken = {s['ph'] for s in sessions if s['cls'] == c['cls'] and any(pg_sess.get(p) is s for p in s['pages'])}
        libres = [d for d in days if d not in taken and not any(s['cls'] == c['cls'] and s['ph'] == d for s in sessions)]
        sans_page = [s for s in sessions if s['cls'] == c['cls'] and not any(pg_sess.get(p) is s for p in pg_sess)]
        if len(libres) == 1 and not [x for x in cats if x is not c and x['cls'] == c['cls'] and x['id'] not in pg_sess]:
            s = dict(cls=c['cls'], ph=libres[0], lab=libres[0], rows={}, ocrrank=set(), doss=set(), pages={c['id']}, blocks=[]); sessions.append(s)
        else:
            s = dict(cls=c['cls'], ph='J?', lab='J?', rows={}, ocrrank=set(), doss=set(), pages={c['id']}, blocks=[]); sessions.append(s)
        pg_sess[c['id']] = s
    for s in sessions:
        s.setdefault('lab', s['ph'])
    # sessions J? d'une même classe sans résultat : regrouper les pages consécutives n'est pas possible -> une session par page
    # --- entrées
    out['concours'][CID] = dict(year=2026, race='Arabe-Barbe', niveau='regional', haras=HN, label='Festival du cheval Arabe-Barbe',
                                dateDebut=cfg['deb'], dateFin=cfg['fin'],
                                format=(f"Format 2026 : festival sur {cfg['jours']}, dossards numérotés à part chaque journée ; classes 1–6 femelles, 7–10 mâles ; "
                                        "notes TYPE + MOUVEMENT + TOTAL (le TYPE est enregistré dans la colonne « Impression gén. »). Code de classe « 3 · J2 » = classe 3 de la 2e journée ; "
                                        "« J? » = journée non identifiée ; les 2 premiers de chaque classe et de chaque journée vont en finale régionale. "
                                        "Une entrée marquée « rang non relevé » vient d'une classe dont les captures de résultats sont incomplètes."),
                                source=f'Drive 2026 · ARBE {HN} (catalogues par journée + captures des résultats)')
    out['concours'][FID] = dict(year=2026, race='Arabe-Barbe', niveau='finale', haras=HN, label='Finale régionale Arabe-Barbe',
                                dateDebut=cfg['fdate'], dateFin=cfg['fdate'],
                                format=("Finale du festival : 2 premiers de chaque classe et de chaque journée ; notes cumulées (TYPE + MOUVEMENT, "
                                        "TYPE enregistré dans « Impression gén. ») ; dossards propres à la finale ; date non indiquée sur les captures"),
                                source=f'Drive 2026 · ARBE {HN} (captures « Finale » et listes des finalistes)')
    dayhorse = {}; nent = 0; ninc = 0; byid = collections.Counter()
    for s in sorted(sessions, key=lambda s: (s['cls'], s['lab'])):
        c = s['cls']; sexe = 'F' if c <= 6 else 'M'
        cat = {}
        for p in s['pages']:
            for x in next(b for b in cats if b['id'] == p)['rows']: cat.setdefault(int(x[0]), x)
        rr = {}
        for x in s['rows'].values():
            d = int(x[1])
            if d in rr and K(rr[d][2]) != K(x[2]): d = -len(rr) - 1  # dossard en double : on garde les deux
            rr[d] = x
        R = sorted(rint(x[0]) for x in s['rows'].values())
        m = max(R) if R else 0
        complet = bool(R) and set(range(1, m + 1)) <= set(R) and not (m % 10 == 0 and len(cat) > m + 2)
        lab = s['lab']; jn = int(lab[1]) if re.match(r'J\d', lab) else None
        date = cfg['dates'].get(s['ph'])
        code = f'{c} · {lab}'
        jl = (f"{jn}{'re' if jn == 1 else 'e'} journée" + (f" ({date[8:]}/{date[5:7]})" if date else '') + (' bis' if lab.endswith('bis') else '')) if jn else 'journée non identifiée'
        clab = f"{LBL[c]} — {jl}"
        if not complet: ninc += 1
        # rattacher les résultats sans dossard au catalogue (dossard lu faux) par le nom
        for d in list(rr):
            if d in cat and sim(cat[d][1], rr[d][2]) > .7: continue
            alt = [k for k, x in cat.items() if K(x[1]) == K(rr[d][2]) and k not in rr]
            if len(alt) == 1:
                checks.append(dict(type='nom', horseId='', message=f"{HN} {code} : {rr[d][2]} classé {rr[d][0]}e avec le dossard {rr[d][1]} ; au catalogue ce cheval porte le n° {alt[0]} (rattaché au catalogue)", valeur=N(rr[d][2]), _ctx=dict(concoursId=CID, classe=code, dossard=str(alt[0]), entryId='')))
                rr[alt[0]] = rr.pop(d)
        for dos in sorted(set(cat) | set(rr)):
            r = cat.get(dos); x = rr.get(dos)
            sd = str(dos) if dos > 0 else (x[1] if x else '?')
            j = jn if jn else 0
            eid = f"{CID}__J{j}{'b' if lab.endswith('bis') else ''}-{c}-{sd}"
            if not jn: eid += '-' + slug(next(iter(s['pages']), 'x'))[:6]
            byid[eid] += 1
            if byid[eid] > 1: eid += f'-{byid[eid]}'
            ctx = dict(concoursId=CID, classe=code, dossard=sd, entryId=eid)
            if r and (not x or sim(r[1], x[2]) > .6):
                _, name, ne, robe, pere, mere, own, nais = r
                pere, mere, own, nais, robe = fixp(pere), fixp(mere), fixp(own), fixp(nais), N(robe)
                born = isodate(ne, pere) if ne else ''
                hid = resolve(name, born, sexe, c, pere, mere, robe, own, nais, ctx, SRC)
                if x and K(x[2]) != K(name):
                    checks.append(dict(type='nom', horseId=hid, message=f"Nom écrit « {x[2]} » sur l'écran de résultats, « {name} » au catalogue (catalogue retenu)", valeur=N(name), _ctx=ctx))
                if x and K(x[3]) != K(own) and sim(x[3], own) < .8:
                    checks.append(dict(type='proprietaire', horseId=hid, message=f"Propriétaire « {x[3]} » sur l'écran de résultats, « {own} » au catalogue (catalogue retenu)", valeur=own, _ctx=ctx))
            elif r and x:  # dossard identique mais cheval différent : on garde les deux
                name, own = x[2], fixp(x[3]); hid = resolve(name, '', sexe, c, own=own, ctx=ctx, src=SRC)
                checks.append(dict(type='nom', horseId=hid, message=f"Dossard {sd} : « {x[2]} » classé {x[0]}e sur l'écran, mais « {r[1]} » au catalogue de la journée ; résultat rattaché à {x[2]}", valeur=N(name), _ctx=ctx))
            else:
                name, own = x[2], fixp(x[3]); hid = resolve(name, '', sexe, c, own=own, ctx=ctx, src=SRC)
                if cat: checks.append(dict(type='manquant', horseId=hid, message=f"Dossard {sd} classé {x[0]}e ({x[2]}, {own}) mais absent du catalogue de la journée : date de naissance et parents inconnus", valeur=N(name), _ctx=ctx))
            e = dict(horseId=hid, concoursId=CID, year=2026, race='Arabe-Barbe', niveau='regional', haras=HN, classe=code, classeLabel=clab,
                     dossard=sd, proprietaire=(fixp(r[6]) if r else fixp(x[3])))
            if jn: e['journee'] = jn
            if date: e['date'] = date
            if x:
                e.update(rang=rint(x[0]), impression=float(x[4]), mouvement=float(x[5]), note=float(x[6]))
                if rint(x[0]) <= 2: dayhorse.setdefault((c, K(N(r[1] if r else x[2]))), (hid, e['proprietaire'], code))
            elif not complet:
                e['rangInconnu'] = True
            out['entries'][eid] = e; nent += 1
    # --- finale
    fin_cls = set(); nfin = 0
    for c in range(1, 11):
        F = {}
        for b in sorted([b for b in fres if b['cls'] == c], key=lambda b: not b['ocr']):
            for x in b['rows']: F[x[0]] = x
        fc = {}
        for b in fcat:
            if b['cls'] == c:
                for x in b['rows']: fc[x[0]] = x
        if not F: continue
        fin_cls.add(c)
        for x in F.values():
            dos = x[1]; eid = f'{FID}__{c}-{dos}'
            ctx = dict(concoursId=FID, classe=str(c), dossard=dos, entryId=eid)
            got = dayhorse.get((c, K(x[2])))
            if not got:
                near = [(sim(k[1], x[2]), v) for k, v in dayhorse.items() if k[0] == c]
                near = [v for sc, v in sorted(near, key=lambda t: -t[0]) if sc > .85]
                got = near[0] if near else None
            if got: hid = got[0]
            else:
                f = fc.get(dos) if fc.get(dos) and sim(fc[dos][1], x[2]) > .7 else None
                if f:
                    born = isodate(f[2], f[4]) if f[2] else ''
                    hid = resolve(f[1], born, 'F' if c <= 6 else 'M', c, fixp(f[4]), fixp(f[5]), N(f[3]), fixp(f[6]), fixp(f[7]), ctx, SRC)
                else: hid = resolve(x[2], '', 'F' if c <= 6 else 'M', c, own=fixp(x[3]), ctx=ctx, src=SRC)
                checks.append(dict(type='nom', horseId=hid, message=f"Finaliste « {x[2]} » non retrouvé parmi les 2 premiers des journées relevées (écran de journée manquant ou nom écrit autrement)", valeur=N(x[2]), _ctx=ctx))
            out['entries'][eid] = dict(horseId=hid, concoursId=FID, year=2026, race='Arabe-Barbe', niveau='finale', haras=HN, classe=str(c), classeLabel=LBL[c],
                                       dossard=dos, proprietaire=fixp(x[3]), rang=rint(x[0]), impression=float(x[4]), mouvement=float(x[5]), note=float(x[6]), date=cfg['fdate'])
            nfin += 1
        fk = {K(x[2]) for x in F.values()}
        for (cc, kn), (hid, own, code) in dayhorse.items():
            if cc == c and kn not in fk and not any(sim(kn, k) > .85 for k in fk):
                nm = out['horses'].get(hid, horses.get(hid, {})).get('name', hid)
                checks.append(dict(type='manquant', horseId=hid, message=f"{nm} (2 premiers en {code}) absent de l'écran de finale de la classe {c} ({len(F)} chevaux affichés)", valeur=nm,
                                   _ctx=dict(concoursId=FID, classe=str(c), dossard='', entryId='')))
    manque = [c for c in range(1, 11) if c not in fin_cls]
    nj = sum(1 for s in sessions if s['lab'] == 'J?')
    resume = f"{HN} : {len(sessions)} séances (classe × journée), {nent} engagements, {sum(1 for s in sessions if s['rows'])} avec résultats, {ninc} incomplètes ; finale {nfin} classés ({len(fin_cls)} classes)"
    if manque:
        checks.append(dict(type='manquant', horseId='', message=f"{HN} : pas d'écran de finale pour la classe {', '.join(map(str, manque))}" + (" ; les qualifiés de ces classes ne sont pas reportés en finale" if manque else ''), valeur='', _ctx=dict(concoursId=FID, classe='', dossard='', entryId='')))
    if nj:
        checks.append(dict(type='manquant', horseId='', message=f"{HN} : {nj} page(s) de catalogue sans écran de résultats ni journée identifiable ; engagés enregistrés en « J? » (journée à préciser)", valeur='', _ctx=dict(concoursId=CID, classe='', dossard='', entryId='')))
    if ill:
        checks.append(dict(type='manquant', horseId='', message=f"{HN} : {ill} capture(s) illisible(s) dans le dossier (contenu inconnu)", valeur='', _ctx=dict(concoursId=CID, classe='', dossard='', entryId='')))
    rapport.append(resume)
    rapport.extend(f"   {s['cls']:>2} {s['lab']:<7} cat {sum(len(next(b for b in cats if b['id']==p)['rows']) for p in s['pages']):>3}  res {len(s['rows']):>3}  rangs {min([rint(k) for k in s['rows']] or [0])}-{max([rint(k) for k in s['rows']] or [0])}" for s in sorted(sessions, key=lambda s: (s['cls'], s['lab'])))

for code in ('ELJADIDA', 'MEKNES', 'OUJDA', 'MARRAKECH'):
    traiter(code)

# ---------------- checks : numérotation à la suite de c2026ab-010
n = 10
for c in checks:
    ctx = c.pop('_ctx') or {}
    c.update(ctx); c.update(race='Arabe-Barbe', year=2026, status='open'); n += 1
    out['checks'][f'c2026ab-{n:03d}'] = c
# ---------------- plan d'écriture
os.makedirs(OUT, exist_ok=True)
for f in glob.glob(OUT + '/*.json'): os.remove(f)
plan = []; i = 0
def add(op, col, did, data, ver=None):
    global i
    i += 1; p = f'{OUT}/{i}.json'; json.dump(data, open(p, 'w'), ensure_ascii=False)
    w = dict(op=op, collection=col, doc_id=did, file_path=p)
    if ver: w['if_version'] = ver
    plan.append(w)
for col in ('concours', 'horses', 'entries', 'checks'):
    for did, d in out[col].items(): add('set', col, did, d)
for hid, u in upd.items(): add('update', 'horses', hid, u, HV[hid])
json.dump(plan, open(D + '/plan4.json', 'w'), ensure_ascii=False, indent=0)
json.dump(out, open(D + '/out4.json', 'w'), ensure_ascii=False, indent=1); json.dump(upd, open(D + '/upd4.json', 'w'), ensure_ascii=False, indent=1)
open(D + '/rapport4.txt', 'w').write('\n'.join(rapport))
print('\n'.join(r for r in rapport if not r.startswith('   ')))
print(stat, 'nouveaux', len(out['horses']), 'entrées', len(out['entries']), 'maj', len(upd), 'checks', len(out['checks']), 'écritures', len(plan))
print(collections.Counter(c['type'] for c in out['checks'].values()))
