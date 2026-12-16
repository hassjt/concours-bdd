import re, json, glob, os, unicodedata, collections
D = '/home/claude/y23'
H = '/home/claude/h23/horses'
TITLES = {'MR', 'DR', 'MME', 'MLLE', 'HN', 'HR', 'ELVER', 'DOCTR', 'STE'}
LET = {2001:'M',2002:'N',2003:'O',2004:'P',2005:'Q',2006:'R',2007:'S',2008:'T',2009:'A',2010:'B',2011:'C',2012:'D',2013:'E',2014:'F',2015:'H',2016:'J',2017:'K',2018:'L',2019:'M',2020:'N',2021:'O',2022:'Q',2023:'R',2024:'S'}
FILES = {
 'meknes_ab': ('Arabe-Barbe','Meknès','meknes'), 'meknes_b': ('Barbe','Meknès','meknes'),
 'eljadida_ab': ('Arabe-Barbe','El Jadida','el-jadida'), 'eljadida_b': ('Barbe','El Jadida','el-jadida'),
 'bouznika_ab': ('Arabe-Barbe','Bouznika','bouznika'), 'bouznika_b': ('Barbe','Bouznika','bouznika'),
 'marrakech_b': ('Barbe','Marrakech','marrakech'), 'khemisset_ab': ('Arabe-Barbe','Khemisset','khemisset'),
}
def norm(s): return re.sub(r'\s+', ' ', str(s or '').upper().replace('’', "'")).strip()
def slug(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')
def strip_title(s):
    w = norm(s).split()
    while w and w[0] in TITLES: w = w[1:]
    return ' '.join(w)
def fix_inst(s):
    s = norm(s).replace("''", '"').replace('" ', '"').replace(' "', ' "')
    s = re.sub(r'\s*"\s*', '"', s)
    s = re.sub(r'BOUZNIKA"', 'BOUZNIKA "', s)
    s = s.replace('HARAS ROYAL DE BOUZNIKA "PUR SANG ARABE"', 'HARAS ROYAL DE BOUZNIKA "PUR SANG ARABE"')
    return s.strip()

# --- DB knowledge
horses = {}
for f in glob.glob(H + '/*.json'):
    horses[os.path.basename(f)[:-5]] = json.load(open(f))
byname = collections.defaultdict(list)
persons, sires, dams = set(), set(), set()
for hid, h in horses.items():
    byname[norm(h.get('name'))].append(hid)
    for k in ('proprietaire', 'naisseur'):
        if h.get(k): persons.add(norm(h[k]))
    if h.get('pere'): sires.add(norm(h['pere']))
    if h.get('mere'): dams.add(norm(h['mere']))
for f in glob.glob('/home/claude/dbe/entries/*.json'):
    e = json.load(open(f))
    if e.get('proprietaire'): persons.add(norm(e['proprietaire']))
names = set(byname)

# --- raw parse
RX = re.compile(r'^(.+?) (\d+) (\d+(?:\.\d+)?) (\d+)(?: (.*?))? ?(\d\d)/(\d\d)/(\d{4})(?: (.*))?$')
rows = []
for key in FILES:
    lines = open(f'{D}/{key}.txt').read().splitlines()
    hdr = lines[0]
    dates = re.findall(r'(\d\d)/(\d\d)/(\d{4})', hdr)
    cls = lbl = None
    for ln in lines[1:]:
        ln = ln.strip()
        if not ln: continue
        m = re.match(r'CLASSE (\d+) : (.*)', ln)
        if m: cls, lbl = m.group(1), m.group(2).strip(); continue
        m = RX.match(ln)
        if not m:
            rows[-1]['nais_raw'] += ' ' + ln; continue
        left, dos, note, rang, mid, dd, mm, yy, tail = m.groups()
        rows.append(dict(src=key, classe=cls, classeLabel=lbl, left=left, dossard=dos, note=float(note), rang=int(rang),
                         mid=(mid or '').strip(), born=f'{yy}-{mm}-{dd}', year=int(yy), nais_raw=tail or ''))
    FILES[key] = FILES[key] + (dates,)

# persons from naisseur column of 2023 files
for r in rows:
    r['naisseur'] = fix_inst(strip_title(r['nais_raw'])) if r['nais_raw'].strip() else ''
    if r['naisseur']: persons.add(r['naisseur'])

def split_owner(r):
    w = norm(r['left']).split()
    t = 0
    while w[t] in TITLES: t += 1
    w = w[t:]
    best = None
    for k in range(1, len(w)):
        own, hn = ' '.join(w[:k]), ' '.join(w[k:])
        sc = 0
        if hn in names:
            sc += 3
            if any(str(horses[i].get('born', ''))[:4] == str(r['year']) for i in byname[hn]): sc += 3
        if own in persons: sc += 4
        if LET.get(r['year']) and hn[0] == LET[r['year']]: sc += 1
        if k == 2: sc += 0.3
        elif k == 3: sc += 0.1
        if best is None or sc > best[0]: best = (sc, own, hn)
    return best

for r in rows:
    sc, own, hn = split_owner(r)
    r['owner'], r['name'], r['osc'] = own, hn, sc

# horse names in 2023 as additional known parents
names23 = {r['name'] for r in rows}
SIRES = sires | names | names23
DAMS = dams | names | names23

def split_parents(r):
    w = r['mid'].split()
    if not w: return ('', '', 9)
    if len(w) == 1: return (w[0], '', 0)
    best = None
    for k in range(1, len(w)):
        p, m = ' '.join(w[:k]), ' '.join(w[k:])
        sc = (2 if p in sires else 1 if p in SIRES else 0) + (2 if m in dams else 1 if m in DAMS else 0)
        if w[k] in {'CB', 'JM', '-', 'I', 'II', 'III', 'IV', 'V', 'DE', 'AL', 'EL', 'L\'ATLAS', 'TADLA', 'ECHAOUIA', 'ANNASR', 'BOUZNIKA'}: sc -= 1.5
        if best is None or sc > best[0]: best = (sc, p, m)
    return (best[1], best[2], best[0])

for r in rows:
    p, m, s = split_parents(r)
    r['pere'], r['mere'], r['psc'] = p, m, s

json.dump(rows, open(f'{D}/rows.json', 'w'), ensure_ascii=False, indent=0)
json.dump({k: v[3] for k, v in FILES.items()}, open(f'{D}/dates.json', 'w'))
print(len(rows), collections.Counter(r['src'] for r in rows))
print('owner low score:')
for r in rows:
    if r['osc'] < 4:
        print(f"  {r['src']} c{r['classe']} #{r['dossard']} [{r['osc']}] OWNER={r['owner']} | HORSE={r['name']} ({r['year']})")
print('parents low score:')
for r in rows:
    if r['psc'] < 2:
        print(f"  {r['src']} c{r['classe']} #{r['dossard']} [{r['psc']}] {r['mid']} -> P={r['pere']} | M={r['mere']}")
