"""Export de la base SANS clic (depuis le 16/12/2026).

Claude lit chaque collection de la base du registre avec l'outil db_list (as_file, 1000 documents
par page) ; chaque page arrive dans un fichier texte, un document JSON par ligne
({"notice", "id", "data", "version", "updatedAt"}). Ce script assemble ces pages :
    python3 export_db.py horses:page1.txt,page2.txt resultats:p.txt concours:p.txt checks:p1.txt,p2.txt pedigrees:p.txt
Les groupes `resultats/<concours>[__J<n>]` ({concoursId, journee, e:{idEngagement: {...}}}) sont remis à plat
en `entries/<idEngagement>` (même format que l'ancien export), pour que les scripts existants
(site public, lignées, croisements) n'aient rien à changer. Écrit export/AAAA-MM-JJ (jour courant)
et fait pointer export/courant dessus, puis affiche les écarts avec l'export précédent.
"""
import json, sys, os, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from export import charger, ecrire, comparer, BASE, COLL

def lire(fichiers):
    out = {}
    for f in fichiers:
        for ligne in open(f, encoding='utf-8'):
            ligne = ligne.strip()
            if not ligne.startswith('{'): continue
            d = json.loads(ligne)
            if 'id' not in d: continue
            if d.get('data') is None: raise SystemExit(f"document trop gros, non lu : {d['id']}")
            out[d['id']] = d['data']
    return out

def assembler(args):
    brut = {}
    for a in args:
        c, fs = a.split(':', 1)
        brut.setdefault(c, {}).update(lire(fs.split(',')))
    data = {c: brut.get(c, {}) for c in COLL if c != 'entries'}
    entries = dict(brut.get('entries', {}))          # ancien format, s'il en reste
    for g, doc in brut.get('resultats', {}).items():
        for eid, e in (doc.get('e') or {}).items():
            entries[eid] = e                           # le format regroupé l'emporte
    data['entries'] = entries
    return data

if __name__ == '__main__':
    data = assembler(sys.argv[1:])
    jour = datetime.date.today().isoformat()
    avant = charger() if os.path.exists(os.path.join(BASE, 'courant')) else {}
    d = ecrire(data, jour)
    print('Export', jour, '→', d); comparer(avant, data)
