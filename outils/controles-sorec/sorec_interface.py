#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Interface de vérification SOREC — Barbe et Arabe-Barbe (ARBE).

Lancement :  python sorec_interface.py
La page s'ouvre dans votre navigateur (http://127.0.0.1:8770). Tout reste sur votre ordinateur :
l'interface pilote le script sorec_verif.py, qui interroge le site de la SOREC.
Résultats écrits dans ce dossier : resultats_sorec.csv et fiches_sorec.jsonl.
"""
import csv
import http.server
import io
import json
import os
import pathlib
import sys
import threading
import time
import types
import urllib.parse
import webbrowser

DOSSIER = pathlib.Path(__file__).resolve().parent
os.chdir(DOSSIER)
sys.path.insert(0, str(DOSSIER))
import sorec_verif as sv  # noqa: E402

LISTE_FOURNIE = DOSSIER / "chevaux_a_verifier.csv"
SORTIE, FICHES = "resultats_sorec.csv", "fiches_sorec.jsonl"
URL_SOREC = os.environ.get("SOREC_URL", sv.URL)          # pour les tests : autre adresse de recherche

ETAT = {"en_cours": False, "tache": "", "total": 0, "fait": 0, "courant": "", "message": "",
        "debut": None, "fin": None, "journal": [], "un": None}
ARRET = threading.Event()


def noter(msg):
    ETAT["journal"].append(time.strftime("%H:%M:%S") + "  " + msg)
    del ETAT["journal"][:-400]


def options(p):
    return types.SimpleNamespace(
        url=URL_SOREC, races=sv.CHOIX_RACES.get(p.get("race") or "les-deux", sv.RACES_CIBLES),
        max_homonymes=6, sans_fiche=not p.get("ouvrir_fiches", True), decouvrir=bool(p.get("decouvrir")))


def demarrer(tache, p, travail):
    """Lance `travail(sorec)` dans un fil séparé avec un navigateur Chromium."""
    ARRET.clear()
    ETAT.update(en_cours=True, tache=tache, total=0, fait=0, courant="", message="", debut=time.time(), fin=None)

    def fil():
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            ETAT["message"] = ("Playwright n'est pas installé. Dans un terminal : pip install playwright "
                               "puis python -m playwright install chromium")
            noter(ETAT["message"])
            ETAT.update(en_cours=False, fin=time.time())
            return
        try:
            with sync_playwright() as pw:
                nav = pw.chromium.launch(headless=not p.get("visible"))
                s = sv.Sorec(nav.new_page(locale="fr-FR"), options(p))
                travail(s)
                nav.close()
        except Exception as e:  # noqa: BLE001
            ETAT["message"] = f"Erreur : {e}"
            noter(ETAT["message"])
        finally:
            ETAT.update(en_cours=False, courant="", fin=time.time())

    threading.Thread(target=fil, daemon=True).start()


def chevaux_de(p):
    """Liste à vérifier : fichier envoyé par la page, sinon la liste fournie ; filtrée par race et année."""
    if p.get("csv"):
        chevaux = sv.lire_chevaux(p["csv"], est_texte=True)
    elif LISTE_FOURNIE.exists():
        chevaux = sv.lire_chevaux(LISTE_FOURNIE)
    else:
        chevaux = []
    races = sv.CHOIX_RACES.get(p.get("race") or "les-deux", sv.RACES_CIBLES)
    chevaux = [c for c in chevaux if not c.get("race") or c["race"] in races]
    tous = chevaux
    if p.get("annee"):
        chevaux = [c for c in chevaux if str(c.get("naissance", ""))[:4] == str(p["annee"])]
    return tous, chevaux


def apercu(p):
    tous, chevaux = chevaux_de(p)
    deja = sv.deja_faits(SORTIE) if p.get("reprendre", True) else set()
    a_faire = [c for c in chevaux if c["id"] not in deja]
    if p.get("limite"):
        a_faire = a_faire[: int(p["limite"])]
    annees = {}
    for c in tous:
        a = str(c.get("naissance", ""))[:4] or "?"
        annees[a] = annees.get(a, 0) + 1
    races = {}
    for c in chevaux:
        races[c.get("race") or "?"] = races.get(c.get("race") or "?", 0) + 1
    return {"source": "fichier envoyé" if p.get("csv") else (LISTE_FOURNIE.name if LISTE_FOURNIE.exists() else ""),
            "total": len(tous), "selection": len(chevaux), "deja": len([c for c in chevaux if c["id"] in deja]),
            "a_faire": len(a_faire), "annees": dict(sorted(annees.items())), "races": races}


def lancer_lot(p):
    _, chevaux = chevaux_de(p)
    deja = sv.deja_faits(SORTIE) if p.get("reprendre", True) else set()
    a_faire = [c for c in chevaux if c["id"] not in deja]
    if p.get("limite"):
        a_faire = a_faire[: int(p["limite"])]
    pause = max(2.0, float(p.get("pause") or 4))
    if not a_faire:
        return {"ok": False, "message": "Aucun cheval à vérifier avec ces critères."}

    def travail(s):
        ETAT["total"] = len(a_faire)
        noter(f"Début : {len(a_faire)} chevaux ({' / '.join(s.races)}).")
        for n, reg in enumerate(a_faire, 1):
            if ARRET.is_set():
                noter("Arrêt demandé : vérification interrompue.")
                break
            ETAT["courant"] = f"{reg['nom']} ({str(reg.get('naissance', ''))[:4]}, {reg.get('race', '')})"
            try:
                ligne, res = sv.traiter_cheval(s, reg)
            except Exception as e:  # noqa: BLE001
                ligne, res = {k: reg.get(k, "") for k in sv.COLONNES[:11]}, []
                ligne["sorec_statut"], ligne["ecarts"] = "erreur", str(e)[:300]
            sv.ecrire_resultat(SORTIE, FICHES, reg, ligne, res)
            ETAT["fait"] = n
            noter(f"[{n}/{len(a_faire)}] {reg['nom']} : {ligne['sorec_statut']}"
                  + (f" ({len(res)} fiches)" if len(res) > 1 else ""))
            if n < len(a_faire) and ARRET.wait(pause):
                noter("Arrêt demandé : vérification interrompue.")
                break
        else:
            noter("Terminé.")

    demarrer("lot", p, travail)
    return {"ok": True}


def lancer_un(p):
    nom = (p.get("nom") or "").strip()
    if not nom:
        return {"ok": False, "message": "Indiquez un nom."}
    ETAT["un"] = None

    def travail(s):
        ETAT.update(total=1, courant=nom)
        res = s.fiches(nom)
        ETAT["un"] = {"nom": nom, "races": list(s.races), "ignores": s.ignores,
                      "fiches": [f for f, _ in res]}
        ETAT["fait"] = 1
        noter(f"{nom} : {len(res)} fiche(s) {' / '.join(s.races)}"
              + (f", {s.ignores} d'une autre race ignorée(s)" if s.ignores else ""))

    demarrer("un", p, travail)
    return {"ok": True}


def resultats():
    if not pathlib.Path(SORTIE).exists():
        return []
    with open(SORTIE, encoding="utf-8-sig", newline="") as fo:
        return list(csv.DictReader(fo, delimiter=";"))


def archiver():
    """« Repartir de zéro » : les anciens fichiers sont renommés (jamais supprimés)."""
    t = time.strftime("%Y%m%d-%H%M%S")
    noms = []
    for f in (SORTIE, FICHES):
        if pathlib.Path(f).exists():
            nouveau = f.replace(".", f"-{t}.", 1)
            os.rename(f, nouveau)
            noms.append(nouveau)
    noter("Anciens résultats archivés : " + (", ".join(noms) or "aucun"))
    return {"ok": True, "archives": noms}


# --------------------------------------------------------------------------- serveur web local

class Serveur(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def envoyer(self, corps, type_="application/json; charset=utf-8", code=200, entetes=None):
        if not isinstance(corps, bytes):
            corps = (corps if isinstance(corps, str) else json.dumps(corps, ensure_ascii=False)).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", type_)
        self.send_header("Cache-Control", "no-store")
        for k, v in (entetes or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(corps)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        if u.path == "/":
            return self.envoyer(PAGE, "text/html; charset=utf-8")
        if u.path == "/api/etat":
            e = dict(ETAT)
            e["journal"] = ETAT["journal"][-80:]
            return self.envoyer(e)
        if u.path == "/api/resultats":
            return self.envoyer(resultats())
        if u.path == "/api/fichier":
            f = SORTIE if q.get("f", [""])[0] == "resultats" else FICHES
            if not pathlib.Path(f).exists():
                return self.envoyer({"message": "Fichier absent"}, code=404)
            return self.envoyer(pathlib.Path(f).read_bytes(), "application/octet-stream",
                                entetes={"Content-Disposition": f'attachment; filename="{f}"'})
        self.envoyer({"message": "introuvable"}, code=404)

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        try:
            p = json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            p = {}
        u = urllib.parse.urlparse(self.path).path
        if u == "/api/apercu":
            return self.envoyer(apercu(p))
        if u in ("/api/un", "/api/lot", "/api/archiver") and ETAT["en_cours"]:
            return self.envoyer({"ok": False, "message": "Une vérification est déjà en cours."})
        if u == "/api/un":
            return self.envoyer(lancer_un(p))
        if u == "/api/lot":
            return self.envoyer(lancer_lot(p))
        if u == "/api/arreter":
            ARRET.set()
            return self.envoyer({"ok": True})
        if u == "/api/archiver":
            return self.envoyer(archiver())
        self.envoyer({"message": "introuvable"}, code=404)


PAGE = r"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Vérification SOREC</title>
<style>
:root{--bg:#f4f3ef;--surface:#fff;--sunk:#ebe9e2;--line:#dcd8cc;--ink:#252b2f;--ink2:#5b6368;--ink3:#868c8f;
 --slate:#3e474d;--gold:#9c8547;--gold-soft:#efe7d1;--ok:#3e7a4f;--ok-soft:#e1eee4;--warn:#9a6a14;--warn-soft:#f6ead2;
 --err:#b2392b;--err-soft:#f6e0dc;--r:8px;color-scheme:light}
@media (prefers-color-scheme:dark){:root{--bg:#1b1f22;--surface:#242a2e;--sunk:#1f2427;--line:#363e43;--ink:#ecebe6;
 --ink2:#b3b6b4;--ink3:#868b8c;--slate:#c9ced0;--gold:#cfb46e;--gold-soft:#3a3424;--ok:#7fc192;--ok-soft:#21352a;
 --warn:#d6a24a;--warn-soft:#3a2f1c;--err:#e2786a;--err-soft:#3d2421;color-scheme:dark}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif}
header{background:var(--surface);border-bottom:1px solid var(--line);padding:16px 24px;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
h1{margin:0;font-size:22px;letter-spacing:.01em}h1 b{color:var(--gold)}
.sub{color:var(--ink3);font-size:13px}
.etat{margin-left:auto;font-size:13px;padding:4px 12px;border-radius:999px;background:var(--sunk);color:var(--ink2)}
.etat.on{background:var(--gold-soft);color:var(--gold);font-weight:600}
main{max-width:1100px;margin:0 auto;padding:20px 16px 60px;display:grid;gap:16px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:16px 18px;min-width:0}
.card h2{margin:0 0 4px;font-size:17px}.card p{margin:2px 0 0;color:var(--ink2);font-size:14px}
.row{display:flex;gap:10px;flex-wrap:wrap;align-items:end;margin-top:12px}
label{display:grid;gap:4px;font-size:12px;font-weight:600;color:var(--ink2)}
input[type=text],input[type=number],select{font:inherit;color:inherit;background:var(--surface);border:1px solid var(--line);border-radius:6px;padding:8px 10px;min-width:0}
input[type=text]{min-width:220px}
.chk{display:flex;gap:6px;align-items:center;font-weight:400;font-size:14px;color:var(--ink)}
.seg{display:inline-flex;border:1px solid var(--line);border-radius:999px;overflow:hidden}
.seg button{border:0;background:none;padding:7px 14px;font:inherit;font-size:14px;color:var(--ink2);cursor:pointer}
.seg button[aria-pressed=true]{background:var(--slate);color:var(--bg)}
.btn{font:inherit;font-weight:600;border:0;border-radius:6px;padding:9px 16px;background:var(--slate);color:var(--bg);cursor:pointer}
.btn.ghost{background:none;color:var(--ink);border:1px solid var(--line)}
.btn.stop{background:var(--err)}
.btn:disabled{opacity:.45;cursor:not-allowed}
.note{font-size:13px;color:var(--ink2)}.note.err{color:var(--err)}
.bar{height:8px;background:var(--sunk);border-radius:999px;overflow:hidden;margin-top:12px}.bar i{display:block;height:100%;background:var(--gold);width:0;transition:width .3s}
.fiches{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:10px;margin-top:12px}
.fiche{border:1px solid var(--line);border-radius:6px;padding:10px 12px;background:var(--bg)}
.fiche h3{margin:0 0 6px;font-size:16px}.fiche dl{margin:0;display:grid;grid-template-columns:auto 1fr;gap:2px 10px;font-size:13px}
.fiche dt{color:var(--ink3)}.fiche dd{margin:0}
.pill{display:inline-block;font-size:11px;font-weight:700;letter-spacing:.05em;text-transform:uppercase;padding:2px 7px;border-radius:4px;background:var(--sunk);color:var(--ink2)}
.pill.conforme{background:var(--ok-soft);color:var(--ok)}.pill.ecarts{background:var(--warn-soft);color:var(--warn)}
.pill.introuvable{background:var(--sunk);color:var(--ink2)}.pill.erreur{background:var(--err-soft);color:var(--err)}
.compteurs{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}
.compteurs button{font:inherit;font-size:13px;border:1px solid var(--line);background:var(--surface);border-radius:999px;padding:4px 12px;cursor:pointer;color:var(--ink2)}
.compteurs button[aria-pressed=true]{border-color:var(--gold);color:var(--ink);box-shadow:inset 0 0 0 1px var(--gold)}
.tbl{overflow:auto;border:1px solid var(--line);border-radius:6px;margin-top:10px;max-height:520px}
table{border-collapse:collapse;width:100%;font-size:13px}th{position:sticky;top:0;background:var(--sunk);text-align:left;font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--ink3);padding:7px 9px;white-space:nowrap}
td{padding:7px 9px;border-top:1px solid var(--line);vertical-align:top}td.e{color:var(--ink2);max-width:420px}
pre{background:var(--sunk);border-radius:6px;padding:10px;font-size:12px;max-height:220px;overflow:auto;white-space:pre-wrap;margin:10px 0 0}
details summary{cursor:pointer;font-weight:600}
@media (max-width:640px){header{padding:14px 16px}.etat{margin-left:0}input[type=text]{min-width:0;width:100%}}
</style></head><body>
<header><div><h1>Vérification <b>SOREC</b></h1><div class="sub">Barbe &amp; Arabe-Barbe (ARBE) · seules les fiches de ces deux races sont retenues</div></div>
<span class="etat" id="etat">Prêt</span></header>
<main>
<section class="card">
  <h2>Race suivie</h2>
  <p>Les homonymes d'autres races (R.N.C, AR, PS…) sont ignorés. Ce choix s'applique à la recherche d'un cheval et à la liste.</p>
  <div class="row"><div class="seg" id="race" role="group" aria-label="Race">
    <button data-v="les-deux" aria-pressed="true">Barbe + Arabe-Barbe</button><button data-v="barbe" aria-pressed="false">Barbe</button><button data-v="arbe" aria-pressed="false">Arabe-Barbe (ARBE)</button></div>
    <label class="chk"><input type="checkbox" id="visible"> Afficher le navigateur pendant la recherche</label></div>
</section>

<section class="card">
  <h2>Vérifier un cheval</h2>
  <p>Tapez le nom exact : toutes les fiches SOREC de ce nom, dans la race choisie, sont affichées.</p>
  <div class="row"><label>Nom du cheval<input type="text" id="nom" placeholder="ex. FAXE" autocomplete="off"></label>
    <button class="btn" id="goUn">Rechercher</button><span class="note" id="msgUn"></span></div>
  <div id="un"></div>
</section>

<section class="card">
  <h2>Vérifier une liste</h2>
  <p id="src">Liste fournie : chevaux_a_verifier.csv (chevaux du registre sans parents).</p>
  <div class="row">
    <label>Autre liste (CSV du registre)<input type="file" id="fichier" accept=".csv,text/csv"></label>
    <label>Année de naissance<select id="annee"><option value="">Toutes</option></select></label>
    <label>Nombre max.<input type="number" id="limite" min="0" value="0" style="width:90px" title="0 = tous"></label>
    <label>Pause (s)<input type="number" id="pause" min="2" step="1" value="4" style="width:80px"></label>
  </div>
  <div class="row">
    <label class="chk"><input type="checkbox" id="fiches" checked> Ouvrir chaque fiche (robe, propriétaire, naisseur)</label>
    <label class="chk"><input type="checkbox" id="reprendre" checked> Reprendre là où je me suis arrêté</label>
  </div>
  <div class="row"><button class="btn" id="goLot">Lancer la vérification</button><button class="btn stop" id="stop" hidden>Arrêter</button>
    <span class="note" id="apercu"></span></div>
  <div class="bar"><i id="bar"></i></div>
  <div class="note" id="courant" style="margin-top:6px"></div>
</section>

<section class="card">
  <h2>Résultats</h2>
  <p>Comparaison entre le registre et la fiche SOREC retenue. Fichiers enregistrés dans le dossier du script.</p>
  <div class="compteurs" id="compteurs"></div>
  <div class="row" style="margin-top:8px"><a class="btn ghost" href="/api/fichier?f=resultats" download>Télécharger resultats_sorec.csv</a>
    <a class="btn ghost" href="/api/fichier?f=fiches" download>Télécharger fiches_sorec.jsonl</a>
    <button class="btn ghost" id="archiver">Repartir de zéro</button></div>
  <div class="tbl"><table><thead><tr><th>Cheval</th><th>Né</th><th>Race</th><th>Statut</th><th>SOREC : père × mère (père de la mère)</th><th>Robe</th><th>Propriétaire</th><th>Écarts</th></tr></thead><tbody id="res"></tbody></table></div>
  <details style="margin-top:12px"><summary>Journal</summary><pre id="journal"></pre></details>
</section>
</main>
<script>
const $=id=>document.getElementById(id);
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let race="les-deux", csvTexte="", filtre="", enCours=false, lastFait=-1;
const api=(u,b)=>fetch(u,b?{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(b)}:{}).then(r=>r.json());
function params(){ return {race, csv:csvTexte||undefined, annee:$("annee").value, limite:+$("limite").value||0, pause:+$("pause").value||4,
  ouvrir_fiches:$("fiches").checked, reprendre:$("reprendre").checked, visible:$("visible").checked}; }
$("race").onclick=e=>{const b=e.target.closest("button"); if(!b) return; race=b.dataset.v;
  for(const x of $("race").children) x.setAttribute("aria-pressed",x===b); majApercu(true);};
async function majApercu(refaireAnnees){
  const a=await api("/api/apercu",params());
  $("src").textContent = a.source ? `Liste : ${a.source} — ${a.total} chevaux dans la race choisie.` : "Aucune liste : choisissez un fichier CSV.";
  if(refaireAnnees){ const v=$("annee").value; $("annee").innerHTML='<option value="">Toutes</option>'+Object.entries(a.annees).map(([y,n])=>`<option value="${esc(y)}"${y===v?" selected":""}>${esc(y)} (${n})</option>`).join(""); }
  const p=params(), sec=a.a_faire*((p.pause||4)+(p.ouvrir_fiches?12:6));
  $("apercu").textContent = `${a.a_faire} à vérifier`+(a.deja?` · ${a.deja} déjà faits`:"")+(a.a_faire?` · environ ${Math.max(1,Math.round(sec/60))} min`:"");
}
for(const id of ["annee","limite","pause","fiches","reprendre"]) $(id).addEventListener("change",()=>majApercu(false));
$("fichier").onchange=async e=>{const f=e.target.files[0]; csvTexte=f?await f.text():""; majApercu(true);};
$("goUn").onclick=async()=>{ const r=await api("/api/un",{...params(),nom:$("nom").value});
  $("msgUn").className="note"+(r.ok?"":" err"); $("msgUn").textContent=r.ok?"Recherche en cours…":r.message; if(r.ok){ $("un").innerHTML=""; poll(); } };
$("nom").addEventListener("keydown",e=>{ if(e.key==="Enter") $("goUn").click(); });
$("goLot").onclick=async()=>{ const r=await api("/api/lot",params()); if(!r.ok){ $("apercu").textContent=r.message; return; } lastFait=-1; poll(); };
$("stop").onclick=()=>api("/api/arreter",{});
$("archiver").onclick=async()=>{ if(enCours) return; const r=await api("/api/archiver",{}); $("apercu").textContent = r.archives?.length ? "Anciens résultats renommés : "+r.archives.join(", ") : "Aucun résultat à archiver."; chargerResultats(); majApercu(false); };
function ficheHtml(f){ const par=[f.pere,f.mere].filter(Boolean).join(" × ")+(f.pere_mere?` par ${f.pere_mere}`:"");
  return `<div class="fiche"><h3>${esc(f.nom)} ${f.sexe?`(${esc(f.sexe)})`:""} <span class="pill">${esc(f.race)}${f.sang_arabe?` · ${esc(f.sang_arabe)} %`:""}</span></h3><dl>
  <dt>Naissance</dt><dd>${esc(f.naissance)||"-"}</dd><dt>Parents</dt><dd>${esc(par)||"non déclarés"}</dd><dt>Robe</dt><dd>${esc(f.robe)||"-"}</dd>
  <dt>Propriétaire</dt><dd>${esc(f.proprietaire)||"-"}</dd><dt>Naisseur</dt><dd>${esc(f.naisseur)||"-"}</dd></dl></div>`; }
const STATUTS=[["","Tous"],["conforme","Conformes"],["écarts","Écarts"],["introuvable","Introuvables"],["erreur","Erreurs"]];
let RES=[];
async function chargerResultats(){ RES=await api("/api/resultats"); dessinerResultats(); }
function dessinerResultats(){
  const n=s=>RES.filter(r=>!s||r.sorec_statut===s).length;
  $("compteurs").innerHTML=STATUTS.map(([s,l])=>`<button data-s="${s}" aria-pressed="${filtre===s}">${l} · ${n(s)}</button>`).join("");
  const rows=RES.filter(r=>!filtre||r.sorec_statut===filtre).slice().reverse();
  $("res").innerHTML=rows.map(r=>{ const cls=(r.sorec_statut||"").normalize("NFD").replace(/[̀-ͯ]/g,"");
    const par=[r.sorec_pere,r.sorec_mere].filter(Boolean).join(" × ")+(r.sorec_pere_mere?` (${r.sorec_pere_mere})`:"");
    return `<tr><td><b>${esc(r.nom)}</b></td><td>${esc((r.naissance||"").slice(0,4))}</td><td>${esc(r.race)}</td><td><span class="pill ${cls}">${esc(r.sorec_statut)}</span>${+r.sorec_nb_fiches>1?` <span class="note">${r.sorec_nb_fiches} fiches</span>`:""}</td>
    <td>${esc(par)||'<span class="note">-</span>'}</td><td>${esc(r.sorec_robe)}</td><td>${esc(r.sorec_proprietaire)}</td><td class="e">${esc(r.ecarts).replaceAll(" | ","<br>")}</td></tr>`;}).join("")
    || `<tr><td colspan="8" class="note">Aucun résultat pour l'instant.</td></tr>`;
}
$("compteurs").onclick=e=>{const b=e.target.closest("button"); if(!b) return; filtre=b.dataset.s; dessinerResultats();};
let timer=null;
async function poll(){ clearTimeout(timer); const e=await api("/api/etat"); enCours=e.en_cours;
  $("etat").textContent = e.en_cours ? (e.tache==="lot"?`En cours · ${e.fait}/${e.total}`:"Recherche…") : "Prêt"; $("etat").classList.toggle("on",e.en_cours);
  $("goLot").disabled=$("goUn").disabled=$("archiver").disabled=e.en_cours; $("stop").hidden=!(e.en_cours&&e.tache==="lot");
  if(e.tache==="lot"){ $("bar").style.width = e.total? (100*e.fait/e.total)+"%" : "0"; $("courant").textContent = e.en_cours ? `Cheval en cours : ${e.courant}` : (e.message||(e.fait?`Dernière vérification : ${e.fait} cheval(aux).`:"")); }
  if(e.tache==="un" && !e.en_cours){ const u=e.un; $("msgUn").className="note"+(e.message?" err":"");
    if(e.message) $("msgUn").textContent=e.message;
    else if(u){ $("msgUn").textContent=`${u.fiches.length} fiche(s) ${u.races.join(" / ")}`+(u.ignores?` · ${u.ignores} fiche(s) d'une autre race ignorée(s)`:"");
      $("un").innerHTML=u.fiches.length?`<div class="fiches">${u.fiches.map(ficheHtml).join("")}</div>`:`<p class="note">Aucune fiche ${esc(u.races.join(" / "))} à ce nom sur le site de la SOREC.</p>`; } }
  $("journal").textContent=e.journal.join("\n");
  if(e.fait!==lastFait){ lastFait=e.fait; chargerResultats(); }
  if(e.en_cours) timer=setTimeout(poll,1200); else { chargerResultats(); majApercu(false); }
}
majApercu(true); poll();
</script></body></html>"""


def main():
    port = int(os.environ.get("SOREC_PORT", "8770"))
    for essai in range(port, port + 20):
        try:
            serveur = http.server.ThreadingHTTPServer(("127.0.0.1", essai), Serveur)
            break
        except OSError:
            continue
    else:
        sys.exit("Aucun port libre entre %d et %d." % (port, port + 19))
    adresse = f"http://127.0.0.1:{serveur.server_address[1]}/"
    print(f"Interface de vérification SOREC : {adresse}")
    print("Laissez cette fenêtre ouverte pendant l'utilisation ; fermez-la (ou Ctrl+C) pour arrêter.")
    if not os.environ.get("SOREC_NO_BROWSER"):
        threading.Timer(0.8, lambda: webbrowser.open(adresse)).start()
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        print("\nArrêt.")


if __name__ == "__main__":
    main()
