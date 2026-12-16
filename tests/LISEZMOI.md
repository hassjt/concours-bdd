# Banc de test de la page du registre

Teste une version de la page hors de claude.ai, avec une copie de la base (navigateur automatisé Playwright).

    python3 mkdata.py                                         # tests/data.js depuis export/courant (non versionné)
    python3 test_page.py ../registre-travail/registre.html "SABRENA" "KABIRA RKIB"   # ouvre les fiches, captures shot-<n>.png

mock.js simule la base (lecture onSnapshot, écritures en mémoire). bench.js : mesures de vitesse (version 13).
