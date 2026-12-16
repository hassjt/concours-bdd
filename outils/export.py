"""Export unique de la base du registre.

Source : le fichier « registre-export-AAAA-MM-JJ.json » produit par le bouton « Exporter la base »
du registre de travail (mis dans Téléchargements, puis copié ici par Claude).
    python3 export.py /chemin/registre-export-2026-12-03.json
Écrit /home/claude/registre/export/AAAA-MM-JJ/{horses,entries,concours,checks}/<id>.json
(même format qu'un document de la base), puis fait pointer export/courant dessus.
Tous les scripts (site public, lignées, audits) lisent export/courant : un seul état de la base partout.
"""
import json, os, sys, glob, collections
BASE = '/home/claude/registre/export'
COLL = ('horses', 'entries', 'concours', 'checks', 'pedigrees')

def charger(d=None):
    """Charge un export (par défaut le courant) : {collection: {id: doc}}."""
    d = d or os.path.join(BASE, 'courant')
    return {c: {os.path.basename(f)[:-5]: json.load(open(f)) for f in glob.glob(f'{d}/{c}/*.json')} for c in COLL}

def ecrire(data, jour):
    d = os.path.join(BASE, jour)
    for c in COLL:
        os.makedirs(f'{d}/{c}', exist_ok=True)
        for i, doc in data.get(c, {}).items():
            json.dump(doc, open(f'{d}/{c}/{i}.json', 'w'), ensure_ascii=False, indent=1)
    lien = os.path.join(BASE, 'courant')
    if os.path.islink(lien): os.remove(lien)
    os.symlink(jour, lien)
    return d

def comparer(avant, apres):
    for c in COLL:
        a, b = avant.get(c, {}), apres.get(c, {})
        nv = len(b.keys() - a.keys()); sp = len(a.keys() - b.keys())
        md = sum(1 for k in a.keys() & b.keys() if a[k] != b[k])
        print(f'{c:<9} {len(b):>6}  (+{nv} nouveaux, -{sp} supprimés, {md} modifiés)')

if __name__ == '__main__':
    src = json.load(open(sys.argv[1]))
    jour = src['exporte'][:10]
    avant = charger() if os.path.exists(os.path.join(BASE, 'courant')) else {}
    ecrire({c: src[c] for c in COLL}, jour)
    print('Export', jour, '→', os.path.join(BASE, jour)); comparer(avant, {c: src[c] for c in COLL})
