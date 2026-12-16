# Espace de travail du registre Barbe & Arabe-Barbe (réorganisé le 03/12/2026)
- outils/      regles.py (règles métier), export.py (export unique de la base)
- export/      AAAA-MM-JJ/{horses,entries,concours,checks} ; courant -> dernier export
- lignees/     pédigrées SOREC (in/g/out/ped par année), proc.py, g4.py, fixg4.py, mkped.py, lignees.py, nick.py
- site-public/ build.py + mkdist.py → dist/index.html (zip Netlify)
- registre-travail/ registre.html (version publiée 35) + v34
- sorec-navigateur/ fonctions JS pour haras.sorec.ma (à jour aussi dans le localStorage du navigateur intégré)
- notes/       referentiel.md (→ claude/registre-barbe.md), journal-complet.md (→ claude/registre-barbe-journal.md)
- archive/     ancien-espace-2026-12-03.tar.gz (anciens dossiers b26 et pub)

## Ajouts du 16/12/2026
- export_db.py : export de la base sans clic (Claude lit les collections par lots avec db_list, ce script assemble les pages et remet les résultats regroupés à plat). Remplace le bouton « Exporter la base » pour les analyses.
- site-public/mkdist.py : part de registre/index.html et remplace seulement le bloc de données (plus besoin du gabarit perdu).
- import-concours/ : scripts de saisie des saisons 2023 et 2026 (modèles pour 2027).
- controles-sorec/ : contrôles SOREC par année, audit, outil local de vérification.
- ../registre-travail/ : versions de la page du registre de travail ; ../tests/ : banc de test Playwright.
