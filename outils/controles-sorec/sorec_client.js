/*
 * Client SOREC par requêtes directes : aucun clic, aucun affichage.
 * À exécuter dans une page de https://haras.sorec.ma (cookies du site), par exemple un Chromium invisible.
 *
 *   await SOREC.chercher("FAXE")                      -> {lignes:[{nom, race, raceTxt, annee, pere, mere, pereMere, identifiant}], total}
 *   await SOREC.fiche("4264011")                      -> {identifiant, name, sexe, race, sangArabe, born, pere, mere, pereMere, robe, proprietaire, naisseur}
 *   await SOREC.produits()                            -> [{nom, annee, race, sang, etat, autre, autreRole, proprietaire, naisseur, statutDA}]
 *   await SOREC.cheval("FAXE", {annee, race, identifiant, produits:true})  -> {candidats, ignores, fiche, produits}
 *
 * Seules les races BARBE et ARABE-BARBE (ARBE) sont interrogées (filtre « Race » du formulaire SOREC).
 */
(() => {
  const BASE = "https://haras.sorec.ma/chevaux/recherche-chevaux";
  const PID = "PE-Esirema-Portlets0x2portlet0x1equides!65763cdf-af24-43e4-98a5-2930ff2d85f1";
  /* Vue « liste » demandée directement : formulaire de recherche neuf, même si la session est restée sur une fiche */
  const LISTE = `${BASE}?portletInfo=/__rs${PID}/__ri0x3pages0x3chevaux0x3equideList0x2jsf&__jpfbJSFTARGET=%2Fpages%2Fchevaux%2FequideList.xhtml&javax.portlet.faces.InProtocolResourceLink=true`;
  /* Vue « fiche » : la redirection du site pointe vers une adresse http:// en erreur, on lit directement l'adresse https:// */
  const FICHE = `${BASE}?portletInfo=/__pm${PID}_view/__ws${PID}_normal/__rp${PID}___jpfbJSFTARGET/view0xc3A0xc2Fpages0xc2Fchevaux0xc2Fequide0x2xhtml&`;
  const RACES = { Barbe: "BARBE", "Arabe-Barbe": "ARABE-BARBE" };
  const MAX_PAGES = 12;
  const st = { form: null, vs: "", enc: "", action: "", bouton0: "", fiche: null };

  const norm = s => String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/ /g, " ").toLowerCase().replace(/\s+/g, " ").trim();
  const txt = el => (el ? el.textContent : "").replace(/ /g, " ").replace(/\s+/g, " ").trim();
  const sansCiv = s => String(s || "").trim().replace(/^(MR|MME|MLLE|M\.|DR)\s+/i, m => /^DR/i.test(m) ? m : "").trim();
  const SUFX = ["ARABE-BARBE", "ARABE BARBE", "BARBE", "ARBE", "AR", "PSA", "PS", "AA", "SF", "TF", "R.N.C", "CSM"];
  function sxStrip(n) {
    n = String(n || "").trim().replace(/\s*\(\s*[\d.,]+\s*%\s*\)\s*$/, "");
    for (const x of SUFX) if (n.toUpperCase().endsWith(" " + x)) return n.slice(0, -x.length - 1).trim();
    return n;
  }
  function race(s) {
    const u = norm(s);
    if (/arabe[- ]barbe/.test(u) || /(^|\W)arbe(\W|$)/.test(u)) return "Arabe-Barbe";
    if (/(^|\W)barbe(\W|$)/.test(u)) return "Barbe";
    if (/(^|\W)(ar|arabe)(\W|$)/.test(u)) return "Pur-sang arabe";
    return String(s || "").trim();
  }
  const pct = s => { const m = /(\d{1,3}[.,]\d+)/.exec(s || ""); return m ? Math.round(parseFloat(m[1].replace(",", ".")) * 100) / 100 : null; };
  const doc = h => new DOMParser().parseFromString(h, "text/html");
  const get = async u => (await fetch(u, { credentials: "include", cache: "no-store" })).text();

  function prendre(d) {
    const f = d.querySelector('form[id$=":form"]');
    if (!f) return null;
    st.form = f;
    st.vs = (f.querySelector('[name="javax.faces.ViewState"]') || {}).value || st.vs;
    st.enc = (f.querySelector('[name="javax.faces.encodedURL"]') || {}).value || st.enc;
    st.action = new URL(f.getAttribute("action"), BASE).href;
    return f;
  }
  function champs() {
    const fd = new URLSearchParams();
    for (const el of st.form.querySelectorAll("input,select")) {
      if (!el.name || ["submit", "button", "checkbox", "image"].includes(el.type)) continue;
      fd.set(el.name, el.value || "");
    }
    return fd;
  }
  const idFin = s => { const el = st.form.querySelector(`[id$="${s}"]`); return el ? el.id : null; };
  async function ajax(fd, source, render, execute = "@all") {
    const F = st.form.id;
    fd.set(F, F); fd.set("javax.faces.ViewState", st.vs);
    fd.set("javax.faces.partial.ajax", "true"); fd.set("javax.faces.source", source);
    fd.set("javax.faces.partial.execute", execute); fd.set("javax.faces.partial.render", render);
    if (execute === "@all") fd.set(source, source);
    const r = await fetch(st.enc, { method: "POST", credentials: "include", body: fd.toString(),
      headers: { "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "Faces-Request": "partial/ajax", "X-Requested-With": "XMLHttpRequest" } });
    if (!r.ok) throw new Error("SOREC : réponse " + r.status);
    const x = await r.text();
    if (/<error>|ViewExpiredException/.test(x)) throw new Error("SOREC : session expirée");
    const vs = (x.match(/ViewState[^"]*"><!\[CDATA\[([^\]]*)\]\]>/) || [])[1];
    if (vs) st.vs = vs;
    const maj = {};
    for (const m of x.matchAll(/<update id="([^"]*)"><!\[CDATA\[([\s\S]*?)\]\]><\/update>/g)) maj[m[1]] = m[2];
    return maj;
  }
  async function formulaireRecherche() {
    for (let i = 0; i < 3; i++) {
      const f = prendre(doc(await get(i === 1 ? BASE : LISTE)));
      if (f && f.querySelector('[id$=":idDetailPanel"]')) return f;
    }
    throw new Error("formulaire de recherche SOREC indisponible");
  }

  function lignesTableau(d) {
    const corps = d.querySelector('tbody[id$="_data"]');
    if (!corps) return [];
    return [...corps.querySelectorAll("tr")].filter(tr => tr.cells.length >= 6).map(tr => {
      const c = [...tr.cells];
      const l1 = td => (td.innerHTML.split(/<br\s*\/?>/i).map(x => txt(doc(x).body))[0] || "");
      const bt = tr.querySelector("input.pe_detail");
      const oc = bt ? bt.getAttribute("onclick") || "" : "";
      if (bt && !st.bouton0) st.bouton0 = bt.name;
      return { nom: txt(c[0]), raceTxt: txt(c[1]), race: race(txt(c[1])), annee: (txt(c[2]).match(/\d{4}/) || [""])[0],
        pere: l1(c[3]), mere: l1(c[4]), pereMere: l1(c[5]), identifiant: (oc.match(/'identifiant':'(\d+)'/) || [])[1] || "" };
    });
  }
  function lienSuivant(d) {
    const a = [...d.querySelectorAll(".paginate a")].find(x => /suivant/i.test(txt(x)));
    if (!a) return null;
    const oc = a.getAttribute("onclick") || "";
    const params = {}; let source = null;
    for (const m of oc.matchAll(/'([^']+)':'([^']*)'/g)) { params[m[1]] = m[2]; if (m[1] === m[2]) source = m[1]; }
    return source ? { source, params } : null;
  }

  /* Recherche par nom, race par race (Barbe puis Arabe-Barbe), toutes les pages */
  async function chercher(nom, races = Object.keys(RACES)) {
    const lignes = []; let total = 0;
    for (const r of races) {
      await formulaireRecherche();
      st.bouton0 = "";
      const champNom = [...st.form.querySelectorAll("td")].find(t => txt(t) === "Nom")?.nextElementSibling?.querySelector("input");
      const bouton = [...st.form.querySelectorAll("button")].find(b => /^\s*rechercher\s*$/i.test(b.textContent));
      const selRace = [...st.form.querySelectorAll("select")].find(s => [...s.options].some(o => o.text.trim() === RACES[r]));
      if (!champNom || !bouton) throw new Error("champ Nom ou bouton RECHERCHER introuvable sur le site SOREC");
      const base = () => { const fd = champs(); fd.set(champNom.name, nom);
        if (selRace) fd.set(selRace.name, [...selRace.options].find(o => o.text.trim() === RACES[r]).value); return fd; };
      const panneau = idFin(":idDetailPanel");
      let d = doc((await ajax(base(), bouton.id, panneau))[panneau] || "");
      lignes.push(...lignesTableau(d));
      const t = /Total\s*:\s*\d+\s*\/\s*(\d+)/.exec(txt(d.body)); total += t ? +t[1] : 0;
      for (let p = 1; p < MAX_PAGES; p++) {
        const s = lienSuivant(d); if (!s) break;
        const fd = base(); for (const [k, v] of Object.entries(s.params)) fd.set(k, v);
        d = doc((await ajax(fd, s.source, panneau))[panneau] || "");
        const avant = lignes.length; lignes.push(...lignesTableau(d)); if (lignes.length === avant) break;
      }
      st.recherche = { form: st.form, vs: st.vs, enc: st.enc, action: st.action, bouton0: st.bouton0 };
    }
    const vus = new Set();
    return { lignes: lignes.filter(l => !vus.has(l.identifiant) && vus.add(l.identifiant)), total };
  }

  /* Fiche d'un cheval par son identifiant SOREC (après une recherche qui a renvoyé au moins une ligne) */
  async function fiche(identifiant) {
    if (!st.recherche || !st.recherche.bouton0) throw new Error("faites d'abord une recherche");
    Object.assign(st, st.recherche);
    const fd = champs(); fd.set("javax.faces.ViewState", st.vs);
    fd.set(st.bouton0, st.bouton0); fd.set("identifiant", String(identifiant)); fd.set("viewId", "/pages/chevaux/equideList.xhtml");
    await fetch(st.action, { method: "POST", credentials: "include", redirect: "manual", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: fd.toString() });
    const d = doc(await get(FICHE));
    if (!/Fiche de cheval/i.test(txt(d.body))) throw new Error("la fiche SOREC ne s'est pas ouverte");
    prendre(d);
    const lignes = [...d.querySelectorAll('form[id$=":form"] tr')].map(tr => [...tr.cells]);
    const val = lab => { for (const l of lignes) if (l[0] && norm(txt(l[0])).startsWith(norm(lab))) return l[1] ? txt(l[1]) : txt(l[0]).replace(/^[^:]*:\s*/, ""); return ""; };
    const nomS = val("Nom"), m = /^(.*?)\s*\(([MFH])\)\s*$/.exec(nomS);
    const f = { identifiant: String(identifiant), name: (m ? m[1] : nomS).trim(), sexe: m ? m[2] : "", race: race(val("Race")) };
    const sv = pct(lignes.flat().map(txt).find(t => /sang Arab/i.test(t))); if (sv != null) f.sangArabe = sv;
    f.born = (val("Naissance").match(/\d{4}/) || [""])[0];
    const par = lignes.find(l => l[0] && /^Par\b/.test(txt(l[0])));
    if (par) { const p = /^Par\s+(.+?)\s+et\s+(.+?)(?:\s+par\s+(.+?))?\s*$/.exec(txt(par[0]));
      if (p) { f.pere = sxStrip(p[1]); f.mere = sxStrip(p[2]); if (p[3]) f.pereMere = sxStrip(p[3]); } }
    f.robe = val("Robe"); f.proprietaire = sansCiv(val("Propri")); f.naisseur = sansCiv(val("Naisseur"));
    st.fiche = f;
    return f;
  }

  /* Tous les produits de la fiche ouverte : « Sélectionner » + OK, puis une page de 500 lignes */
  async function produits() {
    if (!st.fiche) throw new Error("ouvrez d'abord une fiche");
    const bp = [...st.form.querySelectorAll("button")].find(b => /^\s*produits\s*$/i.test(b.textContent));
    if (!bp) throw new Error("onglet Produits introuvable");
    const panneau = idFin(":detailEquidePanel");
    const d = doc((await ajax(champs(), bp.id, panneau))[panneau] || "");
    const sel = d.querySelector('select[id$="_input"]');
    const ok = [...d.querySelectorAll("button")].find(b => /^\s*ok\s*$/i.test(b.textContent));
    const res = d.querySelector('[id$=":idResultProduit"]');
    if (!sel || !ok || !res) return [];
    const fd = new URLSearchParams(); fd.set(sel.name, ""); fd.set(sel.name.replace(/_input$/, "_focus"), "");
    const dr = doc((await ajax(fd, ok.id, res.id))[res.id] || "");
    const corps = dr.querySelector('tbody[id$="_data"]');
    if (!corps) return [];
    let trs = [...corps.querySelectorAll("tr")];
    if (txt(dr.querySelector(".ui-paginator-pages")).length > 1) {
      const T = corps.id.replace(/_data$/, ""), p = new URLSearchParams();
      p.set(T + "_pagination", "true"); p.set(T + "_first", "0"); p.set(T + "_rows", "500"); p.set(T + "_skipChildren", "true"); p.set(T + "_encodeFeature", "true");
      const h = (await ajax(p, T, T, T))[T] || "";
      const tous = [...doc("<table><tbody>" + h + "</tbody></table>").querySelectorAll("tr")];
      if (tous.length) trs = tous;
    }
    const th = [...dr.querySelectorAll("thead th")], H = th.map(x => norm(txt(x))), col = n => H.indexOf(n);
    const iN = col("nom"), iD = col("date naissance"), iR = col("race"), iE = col("etat"), iP = H.findIndex(x => x === "mere" || x === "pere"),
      iPr = col("proprietaire"), iNa = col("naisseur"), iS = col("statut da"), role = iP >= 0 ? txt(th[iP]) : "";
    const vus = new Set(), out = [];
    for (const tr of trs) {
      const c = [...tr.cells].map(txt); if (c.length < 4) continue;
      const nom = c[iN] || "", an = ((c[iD] || "").match(/\d{4}/) || [""])[0];
      if (!nom || vus.has(nom + "|" + an)) continue; vus.add(nom + "|" + an);
      out.push({ nom, annee: an, race: race(c[iR]), sang: pct(c[iR]), etat: c[iE] || "", autre: c[iP] || "", autreRole: role,
        proprietaire: sansCiv(c[iPr]), naisseur: sansCiv(c[iNa]), statutDA: c[iS] || "" });
    }
    return out;
  }

  /* Tout en un : recherche exacte, choix de la fiche, fiche complète et produits */
  async function cheval(nom, o = {}) {
    const { lignes } = await chercher(nom);
    const candidats = lignes.filter(r => norm(r.nom) === norm(nom));
    let choix = candidats;
    if (o.identifiant) choix = candidats.filter(r => r.identifiant === String(o.identifiant));
    else { if (o.annee) choix = choix.filter(r => r.annee === String(o.annee)); if (o.race) choix = choix.filter(r => r.race === o.race); }
    if (choix.length !== 1 || o.listeSeulement) return { candidats, fiche: null, produits: null };
    const f = await fiche(choix[0].identifiant);
    return { candidats, fiche: f, produits: o.produits === false ? null : await produits() };
  }

  window.SOREC = { chercher, fiche, produits, cheval, version: 1 };
})();
