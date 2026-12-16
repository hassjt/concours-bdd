"""Construit tests/data.js depuis export/courant (format regroupé : resultats/<concours>[__J<n>])."""
import json, glob, os, collections
B = '/home/claude/registre/export/courant/'
D = {c: {os.path.basename(f)[:-5]: json.load(open(f)) for f in glob.glob(B + c + '/*.json')} for c in ['horses', 'concours', 'checks', 'pedigrees']}
R = collections.defaultdict(lambda: {'e': {}})
for f in glob.glob(B + 'entries/*.json'):
    e = json.load(open(f)); j = e.get('journee')
    g = e['concoursId'] + (f'__J{j}' if j not in (None, '') else '')
    R[g]['concoursId'] = e['concoursId']; R[g]['journee'] = j; R[g]['e'][os.path.basename(f)[:-5]] = e
D['resultats'] = dict(R); D['entries'] = {}
open(os.path.join(os.path.dirname(__file__), 'data.js'), 'w').write('window.__DATA=' + json.dumps(D, ensure_ascii=False) + ';')
print({k: len(v) for k, v in D.items()})
