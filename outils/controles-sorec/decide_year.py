import json, glob, re, sys, collections
B = sys.argv[1]
def L(f):
    d = json.load(open(f)); return d.get('data', d)
P = {f.split('/')[-1][:-5]: L(f) for f in glob.glob(B + '/horses/*.json')}
V = {}
# versions from query output listing are not in files; read from versions.json built separately
V = json.load(open(B + '/versions.json'))
res = json.load(open(B + '/sorec.json'))
SUF = r'\s+(ARABE-BARBE|ARBE|BARBE|AR|PSA|PS|AA|SF|TF|R\.N\.C|CSM|ANGLO-ARABE)$'
RACE = {'ARBE': 'Arabe-Barbe', 'BARBE': 'Barbe', 'AR': 'Pur-sang arabe'}
def split(s):
    s = (s or '').strip()
    s2 = re.sub(r'\s*\([\d.,]+\s*%\)\s*$', '', s)
    m = re.search(SUF, s2)
    race = RACE.get(m.group(1), m.group(1)) if m else ''
    return re.sub(SUF, '', s2).strip(), race
def N(s):
    return re.sub(r'\s+', ' ', (s or '').upper().replace(' - ', '-').replace(' -', '-').replace('- ', '-')).strip()
key = {}
for k, v in P.items():
    key[(v['name'].strip().upper(), 'A' if v.get('race') == 'Arabe-Barbe' else 'B')] = k
writes, rep = [], collections.defaultdict(list)
for s, n, *rest in res:
    nm, r = s.split('|'); hid = key[(nm, r)]; h = P[hid]
    if n == 'err': rep['erreur'].append(hid); continue
    if n == 'cap': rep['plus de 15 résultats'].append(hid); continue
    if n == 0: rep['introuvable'].append(hid); continue
    if n > 1: rep['plusieurs'].append(hid); continue
    race, pere, mere, pm, sid = rest[0][0]
    pe, per = split(pere); me, mer = split(mere); pmn, pmr = split(pm)
    upd = {}; probs = []
    for fld, val in (('pere', pe), ('mere', me)):
        cur = (h.get(fld) or '').strip()
        if cur and val and N(cur) != N(val): probs.append(f"{fld} registre {cur} / SOREC {val}")
        elif not cur and val: upd[fld] = val
    curpm = (h.get('pereMere') or '').strip()
    if curpm and pmn and N(curpm) != N(pmn): probs.append(f"pereMere registre {curpm} / SOREC {pmn}")
    if probs:
        rep['écart'].append((hid, '; '.join(probs))); continue
    if pmn and not curpm: upd['pereMere'] = pmn
    if per and not h.get('pereRace'): upd['pereRace'] = per
    if mer and not h.get('mereRace'): upd['mereRace'] = mer
    m = re.search(r'\(([\d.]+)%\)', race)
    if m and h.get('sangArabe') in (None, ''): upd['sangArabe'] = float(m.group(1))
    if sid and not h.get('identifiantSorec'): upd['identifiantSorec'] = sid
    if not pmn: rep['sorec sans père de la mère'].append(hid)
    if upd:
        upd['sorecMaj'] = '2026-11-12'
        writes.append({'op': 'update', 'collection': 'horses', 'doc_id': hid, 'data': upd, 'if_version': V[hid]})
        if 'pereMere' in upd: rep['père de la mère ajouté'].append(hid)
        if 'pere' in upd or 'mere' in upd: rep['parents ajoutés'].append(hid)
json.dump(writes, open(B + '/writes.json', 'w'), ensure_ascii=False)
json.dump(rep, open(B + '/rep.json', 'w'), ensure_ascii=False)
print(len(writes), {k: len(v) for k, v in rep.items()})
