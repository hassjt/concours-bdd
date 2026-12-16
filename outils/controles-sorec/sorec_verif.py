#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Vérification automatique des fiches chevaux sur le site de la SOREC
(https://haras.sorec.ma/chevaux/recherche-chevaux).

Pour chaque cheval du fichier d'entrée, le script :
  1. tape le nom dans « Critères de recherche » et clique sur RECHERCHER ;
  2. lit la liste des équidés trouvés (nom, race, naissance, père, mère, père de la mère)
     et garde les lignes qui portent exactement ce nom (homonymes compris) ;
  3. ouvre la fiche de chaque ligne (bouton « détail ») pour lire sexe, % sang arabe,
     robe, propriétaire et naisseur ;
  4. choisit la fiche qui correspond le mieux au registre et liste les écarts.

Installation (une seule fois) :
    pip install playwright
    python -m playwright install chromium

Utilisation :
    python sorec_verif.py chevaux_a_verifier.csv
    python sorec_verif.py chevaux_a_verifier.csv --annee 2013          # une seule année
    python sorec_verif.py chevaux_a_verifier.csv --limite 3 --visible  # essai sur 3 chevaux, navigateur visible
    python sorec_verif.py --nom FAXE                                    # un seul cheval, résultat à l'écran
    python sorec_verif.py chevaux_a_verifier.csv --sans-fiche          # plus rapide : liste seulement (parents)

Résultats :
    resultats_sorec.csv   : une ligne par cheval (valeurs SOREC + colonne « ecarts »)
    fiches_sorec.jsonl    : données de chaque fiche lue (pour import dans le registre)
Le script reprend là où il s'est arrêté : les chevaux déjà présents dans
resultats_sorec.csv sont sautés.
"""
import argparse
import csv
import json
import pathlib
import re
import sys
import time
import unicodedata

URL = "https://haras.sorec.ma/chevaux/recherche-chevaux"

# Suffixe de race écrit par la SOREC après le nom des parents (« AACHARE ARBE (38.04%) », « PEDRO BARBE »)
SUFFIXES = ["ARABE-BARBE", "ARABE BARBE", "BARBE", "ARBE", "AR", "PSA", "PS", "AA", "SF", "TF", "R.N.C"]

COLONNES = [
    "id", "nom", "naissance", "race", "sexe", "pere", "mere", "pereMere", "robe", "proprietaire", "naisseur",
    "sorec_statut", "sorec_nb_fiches", "sorec_nom", "sorec_sexe", "sorec_race", "sorec_sang_arabe",
    "sorec_naissance", "sorec_pere", "sorec_mere", "sorec_pere_mere", "sorec_robe",
    "sorec_proprietaire", "sorec_naisseur", "ecarts", "autres_fiches",
]


# --------------------------------------------------------------------------- texte

def norm(s):
    """Majuscules, sans accents ni ponctuation, espaces simples."""
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode()
    s = re.sub(r"[^A-Za-z0-9]+", " ", s).strip().upper()
    return re.sub(r"\s+", " ", s)


def sans_civilite(s):
    s = (s or "").strip()
    return re.sub(r"^(MR|MME|MLLE|M\.)\s+", "", s, flags=re.I).strip()


def sans_suffixe(nom):
    """« AACHARE ARBE (38.04%) » → « AACHARE » ; un seul suffixe de race est retiré."""
    nom = re.sub(r"\s*\(\s*[\d.,]+\s*%\s*\)\s*$", "", (nom or "").strip())
    for suf in SUFFIXES:
        if nom.upper().endswith(" " + suf):
            return nom[: -len(suf) - 1].strip()
    return nom.strip()


def race_norm(s):
    u = norm(s)
    if not u:
        return ""
    if "ARABE BARBE" in u or re.search(r"\bARBE\b", u):
        return "Arabe-Barbe"
    if "BARBE" in u:
        return "Barbe"
    if re.search(r"\b(AR|PUR SANG ARABE|ARABE)\b", u):
        return "Pur-sang arabe"
    return s.strip()


ETIQUETTE = re.compile(r"^[^:\n]{1,40}\s:\s*")   # « Robe : », « % sang Arab : »… (SOREC met une espace avant « : »)


def champ(txt, etiquette):
    """Valeur d'un champ « Etiquette : valeur », sur la même ligne ou sur la ligne suivante."""
    lignes = txt.split("\n")
    for k, ligne in enumerate(lignes):
        m = re.match(rf"^[ \t]*{etiquette}[ \t]*:[ \t]*(.*)$", ligne, re.I)
        if not m:
            continue
        v = m.group(1).strip()
        if v:
            return v
        for suivante in lignes[k + 1:k + 4]:
            suivante = suivante.strip()
            if not suivante:
                continue
            if ETIQUETTE.match(suivante) or suivante.startswith("Par ") or suivante.isupper() and suivante in (
                    "PRODUITS", "SAILLIES", "PÉDIGRÉE", "PEDIGREE"):
                return ""
            return suivante
        return ""
    return ""


def parse_fiche(txt):
    """Lit le texte d'une fiche SOREC (« Nom : … / Race : … / Par X et Y par Z / Robe : … »)."""
    t = (txt or "").replace("\r", "").replace("\xa0", " ").replace("\t", " ")
    f = {}
    nom = champ(t, "Nom")
    m = re.match(r"(.*?)\s*\(([MFH])\)\s*$", nom)
    f["nom"], f["sexe"] = (m.group(1).strip(), m.group(2)) if m else (nom, "")
    race_brute = champ(t, "Race")
    f["race"] = race_norm(race_brute)
    sang = champ(t, r"%\s*sang\s*arab\w*")
    if not sang:
        m = re.search(r"(\d{1,3}[.,]\d{1,3})", race_brute)
        sang = m.group(1) if m else ""
    f["sang_arabe"] = sang.replace(".", ",")
    f["naissance"] = champ(t, "Naissance")
    f["pere"] = f["mere"] = f["pere_mere"] = ""
    m = re.search(r"^[ \t]*Par[ \t]+(.+?)[ \t]+et[ \t]+(.+?)(?:[ \t]+par[ \t]+(.+?))?[ \t]*$", t, re.M)
    if m:
        f["pere"] = sans_suffixe(m.group(1))
        f["mere"] = sans_suffixe(m.group(2))
        f["pere_mere"] = sans_suffixe(m.group(3) or "")
    f["robe"] = champ(t, "Robe")
    f["proprietaire"] = sans_civilite(champ(t, r"Propri[eèé]taire"))
    f["naisseur"] = sans_civilite(champ(t, "Naisseur"))
    return f


def parse_ligne(cells):
    """Ligne de la liste « Liste des équidés trouvée » : nom, race, naissance, père, mère, père de la mère."""
    c = [x.strip() for x in cells] + [""] * 7
    premier = lambda x: x.split("\n")[0].strip()
    m = re.search(r"(\d{1,3}[.,]\d{1,3})", c[1])
    return {"nom": c[0], "sexe": "", "race": race_norm(c[1]), "sang_arabe": m.group(1).replace(".", ",") if m else "",
            "naissance": c[2], "pere": premier(c[3]), "mere": premier(c[4]), "pere_mere": premier(c[5]),
            "robe": "", "proprietaire": "", "naisseur": ""}


def score(reg, f):
    s = 0
    if reg.get("naissance") and str(f.get("naissance", ""))[-4:] == str(reg["naissance"])[:4]:
        s += 3
    if reg.get("race") and f.get("race") == reg["race"]:
        s += 3
    for a, b in (("sexe", "sexe"), ("pere", "pere"), ("mere", "mere"), ("pereMere", "pere_mere"),
                 ("proprietaire", "proprietaire")):
        if reg.get(a) and norm(reg[a]) == norm(f.get(b)):
            s += 1
    return s


def ecarts(reg, f, sans_fiche=False):
    out = []
    pairs = [("naissance", "naissance"), ("race", "race"), ("sexe", "sexe"), ("pere", "pere"), ("mere", "mere"),
             ("pereMere", "pere_mere"), ("robe", "robe"), ("proprietaire", "proprietaire"), ("naisseur", "naisseur")]
    if sans_fiche:
        pairs = pairs[:2] + pairs[3:6]
    for a, b in pairs:
        r, s = reg.get(a, ""), f.get(b, "")
        if a == "naissance":
            r, s = str(r)[:4], (re.findall(r"\d{4}", s) or [""])[-1]
        if norm(r) != norm(s) and (r or s):
            out.append(f"{a}: registre « {r or '-'} » / SOREC « {s or '-'} »")
    return " | ".join(out)


# --------------------------------------------------------------------------- navigateur

JS_LIGNES = """() => [...document.querySelectorAll('tbody[id$="_data"] tr')].map(tr =>
    [...tr.cells].map(td => td.innerText))"""


class Sorec:
    def __init__(self, page, args):
        self.page, self.args = page, args
        self.dbg = pathlib.Path("debug_sorec")
        self.n = 0

    def attendre(self, ms=800):
        try:
            self.page.wait_for_load_state("networkidle", timeout=20000)
        except Exception:
            pass
        self.page.wait_for_timeout(ms)

    def trace(self, etape):
        if not self.args.decouvrir:
            return
        self.dbg.mkdir(exist_ok=True)
        self.n += 1
        base = self.dbg / f"{self.n:03d}-{etape}"
        try:
            self.page.screenshot(path=str(base) + ".png", full_page=True)
            base.with_suffix(".html").write_text(self.page.content(), encoding="utf-8")
        except Exception as e:
            print("  (trace impossible :", e, ")")

    def rechercher(self, nom):
        """Ouvre la recherche, tape le nom, clique RECHERCHER ; renvoie les lignes de résultats."""
        self.page.goto(self.args.url, wait_until="domcontentloaded", timeout=60000)
        self.attendre()
        champ_nom = self.page.locator("xpath=//td[normalize-space()='Nom']/following-sibling::td[1]//input").first
        if not champ_nom.count():
            self.trace("pas-de-champ-nom")
            raise RuntimeError("champ « Nom » introuvable (relancez avec --decouvrir)")
        champ_nom.fill(nom)
        self.page.get_by_role("button", name=re.compile(r"^\s*rechercher\s*$", re.I)).first.click()
        try:
            self.page.wait_for_function(
                """() => /Total\\s*:|AUCUN R[ÉE]SULTAT/i.test(document.body.innerText)""", timeout=20000)
        except Exception:
            pass
        self.attendre(600)
        self.trace("resultats-" + norm(nom).replace(" ", "_"))
        lignes = self.page.evaluate(JS_LIGNES)
        return [c for c in lignes if len(c) >= 6]

    def ouvrir_fiche(self, index):
        """Clique sur le bouton « détail » de la ligne `index` et renvoie le texte de la fiche."""
        self.page.locator('tbody[id$="_data"] tr').nth(index).locator("input.pe_detail").click()
        self.attendre(500)
        # Le site renvoie vers une adresse en http:// qui répond « service temporarily unavailable » :
        # on recharge la même adresse en https://, où la fiche s'affiche normalement.
        if self.args.url.startswith("https://") and self.page.url.startswith("http://"):
            self.page.goto("https://" + self.page.url[len("http://"):], wait_until="domcontentloaded", timeout=60000)
            self.attendre(500)
        try:
            self.page.wait_for_function("""() => /FICHE DE CHEVAL/i.test(document.body.innerText)""", timeout=15000)
        except Exception:
            pass
        self.trace("fiche")
        return self.page.inner_text("body")

    def fiches(self, nom):
        lignes = self.rechercher(nom)
        index = [i for i, c in enumerate(lignes) if norm(c[0]) == norm(nom)]
        resultat = []
        for k, i in enumerate(index[: self.args.max_homonymes]):
            f = parse_ligne(lignes[i])
            texte = ""
            if not self.args.sans_fiche:
                if k:
                    self.rechercher(nom)          # JSF : on refait la recherche plutôt que « retour »
                texte = self.ouvrir_fiche(i)
                d = parse_fiche(texte)
                if norm(d.get("nom")) == norm(nom):
                    f.update({x: v for x, v in d.items() if v})
            resultat.append((f, texte))
        return resultat


# --------------------------------------------------------------------------- programme

def main():
    ap = argparse.ArgumentParser(description="Vérifie des chevaux du registre sur le site de la SOREC.")
    ap.add_argument("entree", nargs="?", help="CSV (séparateur ;) avec au moins les colonnes id et nom")
    ap.add_argument("--nom", help="vérifier un seul cheval par son nom (résultat affiché à l'écran)")
    ap.add_argument("--url", default=URL, help="page de recherche SOREC")
    ap.add_argument("--sortie", default="resultats_sorec.csv")
    ap.add_argument("--fiches", default="fiches_sorec.jsonl")
    ap.add_argument("--annee", help="ne traiter que les chevaux nés cette année")
    ap.add_argument("--limite", type=int, default=0, help="nombre maximum de chevaux (0 = tous)")
    ap.add_argument("--pause", type=float, default=4.0, help="secondes d'attente entre deux chevaux (défaut 4)")
    ap.add_argument("--max-homonymes", type=int, default=6)
    ap.add_argument("--sans-fiche", action="store_true", help="ne pas ouvrir les fiches (liste seulement)")
    ap.add_argument("--visible", action="store_true", help="afficher le navigateur")
    ap.add_argument("--decouvrir", action="store_true", help="captures + HTML de chaque étape dans debug_sorec/")
    args = ap.parse_args()

    from playwright.sync_api import sync_playwright

    if args.nom:
        with sync_playwright() as pw:
            nav = pw.chromium.launch(headless=not args.visible)
            s = Sorec(nav.new_page(locale="fr-FR"), args)
            res = s.fiches(args.nom)
            if not res:
                print(f"{args.nom} : introuvable sur le site de la SOREC.")
            for f, _ in res:
                print(json.dumps(f, ensure_ascii=False, indent=2))
            nav.close()
        return

    if not args.entree:
        ap.error("indiquez un fichier CSV ou --nom")
    with open(args.entree, encoding="utf-8-sig", newline="") as fi:
        chevaux = list(csv.DictReader(fi, delimiter=";"))
    if args.annee:
        chevaux = [c for c in chevaux if str(c.get("naissance", ""))[:4] == args.annee]

    sortie = pathlib.Path(args.sortie)
    deja = set()
    if sortie.exists():
        with open(sortie, encoding="utf-8-sig", newline="") as fo:
            deja = {r["id"] for r in csv.DictReader(fo, delimiter=";") if r.get("sorec_statut") != "erreur"}
    a_faire = [c for c in chevaux if c["id"] not in deja]
    if args.limite:
        a_faire = a_faire[: args.limite]
    print(f"{len(chevaux)} chevaux dans la liste, {len(deja)} déjà faits, {len(a_faire)} à vérifier.")
    if not a_faire:
        return

    nouveau = not sortie.exists()
    with sync_playwright() as pw, open(sortie, "a", encoding="utf-8-sig", newline="") as fo, \
            open(args.fiches, "a", encoding="utf-8") as fj:
        w = csv.DictWriter(fo, fieldnames=COLONNES, delimiter=";", extrasaction="ignore")
        if nouveau:
            w.writeheader()
        nav = pw.chromium.launch(headless=not args.visible)
        s = Sorec(nav.new_page(locale="fr-FR"), args)
        for n, reg in enumerate(a_faire, 1):
            ligne = {k: reg.get(k, "") for k in COLONNES[:11]}
            print(f"[{n}/{len(a_faire)}] {reg['nom']} ({reg.get('naissance', '')}, {reg.get('race', '')}) … ",
                  end="", flush=True)
            try:
                res = s.fiches(reg["nom"])
                for f, texte in res:
                    fj.write(json.dumps({"id": reg["id"], "recherche": reg["nom"], "fiche": f, "texte": texte},
                                        ensure_ascii=False) + "\n")
                fj.flush()
                lues = [f for f, _ in res]
                ligne["sorec_nb_fiches"] = len(lues)
                if not lues:
                    ligne["sorec_statut"] = "introuvable"
                    print("introuvable")
                else:
                    lues.sort(key=lambda f: score(reg, f), reverse=True)
                    best = lues[0]
                    for k, v in best.items():
                        ligne["sorec_" + k] = v
                    ligne["ecarts"] = ecarts(reg, best, args.sans_fiche)
                    ligne["sorec_statut"] = "conforme" if not ligne["ecarts"] else "écarts"
                    ligne["autres_fiches"] = " || ".join(
                        f"{f['nom']} {f['naissance']} {f['race']} {f['pere']} × {f['mere']}"
                        + (f" ({f['proprietaire']})" if f.get("proprietaire") else "") for f in lues[1:])
                    print(ligne["sorec_statut"] + (f" ({len(lues)} fiches)" if len(lues) > 1 else ""))
            except Exception as e:
                ligne["sorec_statut"] = "erreur"
                ligne["ecarts"] = str(e)[:300]
                print("erreur :", e)
                s.trace("erreur")
            w.writerow(ligne)
            fo.flush()
            time.sleep(args.pause)
        nav.close()
    print(f"Terminé. Résultats dans {sortie} et {args.fiches}.")


if __name__ == "__main__":
    sys.exit(main())
