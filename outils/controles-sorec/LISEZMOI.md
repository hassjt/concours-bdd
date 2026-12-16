# Contrôles SOREC et audits

| Fichier | Usage |
| --- | --- |
| decide_y.py | Contrôle SOREC par année de naissance (père, mère, père de la mère, naisseur) ; n'écrit rien sur une fiche « très différente » |
| decide_year.py | Première version du même contrôle |
| audit.py | Audit de cohérence du 02/11/2026 (doublons, initiale/année, filiation, rangs, graphies) |
| sorec_verif.py, sorec_interface.py | Outil local de vérification SOREC (interface web 127.0.0.1:8770) |
| sorec_client.js | Client SOREC par requêtes directes, à exécuter dans une page haras.sorec.ma |

L'extension « sorec » (../sorec-extension) remplace ces outils pour la collecte courante.
