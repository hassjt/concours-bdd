"""Listes à relever avec l'extension sorec (16/12/2026).
    python3 mklots.py   → in{AAAA}.json (format proc.py) et lot{AAAA}.json (« NOM|A/B ») pour 2015-2022,
                          reproducteurs.json (étalons ayant un produit né ≥ 2022, juments ayant un produit né ≥ 2020,
                          sauf ceux nés en 2015 ou après, déjà couverts par les relevés annuels).
Lit export/courant (outils/export_db.py)."""
import json, glob, os, sys, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); from regles import N
B = '/home/claude/registre/export/courant/horses/'
H = {os.path.basename(f)[:-5]: json.load(open(f)) for f in glob.glob(B + '*.json')}
RC = {'Arabe-Barbe': 'A', 'Barbe': 'B'}
def yr(h):
    s = str(h.get('born', ''))[:4]; return int(s) if s.isdigit() else None
for y in range(2015, 2023):
    L = [[i, h['name'], RC[h['race']], h.get('pere') or '', h.get('mere') or '', h.get('identifiantSorec') or '']
         for i, h in H.items() if yr(h) == y and (h.get('pere') or h.get('mere')) and h.get('race') in RC]
    json.dump(L, open(f'in{y}.json', 'w'), ensure_ascii=False)
    json.dump(sorted({x[1] + '|' + x[2] for x in L}), open(f'lot{y}.json', 'w'), ensure_ascii=False)
    print(y, len(L))
by = collections.defaultdict(list)
for i, h in H.items(): by[N(h['name'])].append((i, h))
want = {}
for i, h in H.items():
    y = yr(h)
    if not y: continue
    for role, minY, rk in (('pere', 2022, 'pereRace'), ('mere', 2020, 'mereRace')):
        if y < minY or not h.get(role): continue
        nm = N(h[role]); race = h.get(rk) or ('Barbe' if h.get('race') == 'Barbe' else '')
        c = [(j, x) for j, x in by.get(nm, []) if (not race or x.get('race') == race) and (yr(x) or 0) <= y - 3]
        py = yr(c[0][1]) if len(c) == 1 else None
        if py and py >= 2015: continue
        r = RC.get(race or (c[0][1].get('race') if len(c) == 1 else ''))
        if not r: continue
        want.setdefault((nm, r), {'nom': h[role], 'r': r, 'annee': py, 'role': role, 'id': c[0][0] if len(c) == 1 else None, 'n': 0})['n'] += 1
json.dump(list(want.values()), open('reproducteurs.json', 'w'), ensure_ascii=False)
print('reproducteurs', len(want))
