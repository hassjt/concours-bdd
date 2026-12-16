# Import des concours (Drive → registre)

Scripts ayant servi à saisir les saisons, gardés comme modèles pour la saison 2027 (ils pointent
vers les dossiers de travail de l'époque, sous /home/claude/…, à adapter).

| Fichier | Usage |
| --- | --- |
| parse_2023.py, build_2023.py | Régionaux 2023 : lecture des PDF « Concours Régional D'Elevage », rapprochement avec la base (nom + année, puis parents), documents à écrire |
| parse2.py | Lecture générique des transcriptions (classe, dossard, nom, notes) |
| build_bouznika_2026.py | Festival Arabe-Barbe Bouznika 2026 (3 journées + finale) |
| build_4haras_2026.py | Festivals Arabe-Barbe 2026 El Jadida, Meknès, Oujda, Marrakech |

Règles métier communes : ../regles.py. Export de la base : ../export_db.py.
