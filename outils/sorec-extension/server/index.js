/* SOREC MCP — Registre Barbe / Arabe-Barbe. Généré, ne pas modifier : voir src/. */
var __getOwnPropNames = Object.getOwnPropertyNames;
var __commonJS = (cb, mod) => function __require() {
  try {
    return mod || (0, cb[__getOwnPropNames(cb)[0]])((mod = { exports: {} }).exports, mod), mod.exports;
  } catch (e) {
    throw mod = 0, e;
  }
};

// src/core.js
var require_core = __commonJS({
  "src/core.js"(exports2, module2) {
    var BASE = "https://haras.sorec.ma/chevaux/recherche-chevaux";
    var PID = "PE-Esirema-Portlets0x2portlet0x1equides!65763cdf-af24-43e4-98a5-2930ff2d85f1";
    var LISTE = `${BASE}?portletInfo=/__rs${PID}/__ri0x3pages0x3chevaux0x3equideList0x2jsf&__jpfbJSFTARGET=%2Fpages%2Fchevaux%2FequideList.xhtml&javax.portlet.faces.InProtocolResourceLink=true`;
    var FICHE = `${BASE}?portletInfo=/__pm${PID}_view/__ws${PID}_normal/__rp${PID}___jpfbJSFTARGET/view0xc3A0xc2Fpages0xc2Fchevaux0xc2Fequide0x2xhtml&`;
    var RACES = { Barbe: "BARBE", "Arabe-Barbe": "ARABE-BARBE" };
    var MAX_PAGES = 12;
    var norm = (s) => String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/\u00a0/g, " ").toLowerCase().replace(/\s+/g, " ").trim();
    var txt = (el) => (el ? el.textContent : "").replace(/\u00a0/g, " ").replace(/\s+/g, " ").trim();
    var sansCiv = (s) => String(s || "").trim().replace(/^(MR|MME|MLLE|M\.)\s+/i, "").trim();
    var SUFX = ["ARABE-BARBE", "ARABE BARBE", "BARBE", "ARBE", "AR", "PSA", "PS", "AA", "SF", "TF", "R.N.C", "CSM"];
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
    var pct = (s) => {
      const m = /(\d{1,3}[.,]\d+)/.exec(s || "");
      return m ? Math.round(parseFloat(m[1].replace(",", ".")) * 100) / 100 : null;
    };
    function premiereLigne(td) {
      let s = "";
      const marche = (n) => {
        for (const c of n.childNodes) {
          if (c.nodeType === 1 && c.localName === "br") return true;
          if (c.nodeType === 3) s += c.textContent;
          else if (c.nodeType === 1 && marche(c)) return true;
        }
        return false;
      };
      marche(td);
      return s.replace(/\u00a0/g, " ").replace(/\s+/g, " ").trim();
    }
    function creerClient({ fetch: f, parse }) {
      const st = { form: null, vs: "", enc: "", action: "", bouton0: "", fiche: null, recherche: null };
      const abs = (u) => new URL(u, BASE).href;
      const get = async (u) => (await f(abs(u), { method: "GET" })).text();
      function prendre(d) {
        const fo = d.querySelector('form[id$=":form"]');
        if (!fo) return null;
        st.form = fo;
        st.vs = (fo.querySelector('[name="javax.faces.ViewState"]') || {}).value || st.vs;
        const e = (fo.querySelector('[name="javax.faces.encodedURL"]') || {}).value;
        if (e) st.enc = abs(e);
        st.action = abs(fo.getAttribute("action") || BASE);
        return fo;
      }
      function champs() {
        const fd = new URLSearchParams();
        for (const el of st.form.querySelectorAll("input,select")) {
          if (!el.name || ["submit", "button", "checkbox", "image"].includes(el.type)) continue;
          fd.set(el.name, el.value || "");
        }
        return fd;
      }
      const idFin = (s) => {
        const el = st.form.querySelector(`[id$="${s}"]`);
        return el ? el.id : null;
      };
      async function ajax(fd, source, render, execute = "@all") {
        const F = st.form.id;
        fd.set(F, F);
        fd.set("javax.faces.ViewState", st.vs);
        fd.set("javax.faces.partial.ajax", "true");
        fd.set("javax.faces.source", source);
        fd.set("javax.faces.partial.execute", execute);
        fd.set("javax.faces.partial.render", render);
        if (execute === "@all") fd.set(source, source);
        const r = await f(st.enc || st.action, {
          method: "POST",
          body: fd.toString(),
          ajax: true,
          headers: { "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "Faces-Request": "partial/ajax", "X-Requested-With": "XMLHttpRequest" }
        });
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
          const fo = prendre(parse(await get(i === 1 ? BASE : LISTE)));
          if (fo && fo.querySelector('[id$=":idDetailPanel"]')) return fo;
        }
        throw new Error("formulaire de recherche SOREC indisponible");
      }
      function lignesTableau(d) {
        const corps = d.querySelector('tbody[id$="_data"]');
        if (!corps) return [];
        return [...corps.querySelectorAll("tr")].filter((tr) => tr.cells.length >= 6).map((tr) => {
          const c = [...tr.cells];
          const bt = tr.querySelector("input.pe_detail");
          const oc = bt ? bt.getAttribute("onclick") || "" : "";
          if (bt && !st.bouton0) st.bouton0 = bt.name;
          return {
            nom: txt(c[0]),
            raceTxt: txt(c[1]),
            race: race(txt(c[1])),
            annee: (txt(c[2]).match(/\d{4}/) || [""])[0],
            pere: premiereLigne(c[3]),
            mere: premiereLigne(c[4]),
            pereMere: premiereLigne(c[5]),
            identifiant: (oc.match(/'identifiant':'(\d+)'/) || [])[1] || ""
          };
        });
      }
      function lienSuivant(d) {
        const a = [...d.querySelectorAll(".paginate a")].find((x) => /suivant/i.test(txt(x)));
        if (!a) return null;
        const oc = a.getAttribute("onclick") || "";
        const params = {};
        let source = null;
        for (const m of oc.matchAll(/'([^']+)':'([^']*)'/g)) {
          params[m[1]] = m[2];
          if (m[1] === m[2]) source = m[1];
        }
        return source ? { source, params } : null;
      }
      async function chercher(nom, races = Object.keys(RACES)) {
        const lignes = [];
        let total = 0;
        st.recherche = null;
        for (const r of races) {
          await formulaireRecherche();
          st.bouton0 = "";
          const tdNom = [...st.form.querySelectorAll("td")].find((t2) => txt(t2) === "Nom");
          const champNom = tdNom && tdNom.nextElementSibling && tdNom.nextElementSibling.querySelector("input");
          const bouton = [...st.form.querySelectorAll("button")].find((b) => /^\s*rechercher\s*$/i.test(b.textContent));
          const selRace = [...st.form.querySelectorAll("select")].find((s) => [...s.options].some((o) => o.text.trim() === RACES[r]));
          if (!champNom || !bouton) throw new Error("champ Nom ou bouton RECHERCHER introuvable sur le site SOREC");
          const base = () => {
            const fd = champs();
            fd.set(champNom.name, nom);
            if (selRace) fd.set(selRace.name, [...selRace.options].find((o) => o.text.trim() === RACES[r]).value);
            return fd;
          };
          const panneau = idFin(":idDetailPanel");
          let d = parse((await ajax(base(), bouton.id, panneau))[panneau] || "");
          lignes.push(...lignesTableau(d));
          const t = /Total\s*:\s*\d+\s*\/\s*(\d+)/.exec(txt(d.body));
          total += t ? +t[1] : 0;
          for (let p = 1; p < MAX_PAGES; p++) {
            const s = lienSuivant(d);
            if (!s) break;
            const fd = base();
            for (const [k, v] of Object.entries(s.params)) fd.set(k, v);
            d = parse((await ajax(fd, s.source, panneau))[panneau] || "");
            const avant = lignes.length;
            lignes.push(...lignesTableau(d));
            if (lignes.length === avant) break;
          }
          if (st.bouton0) st.recherche = { form: st.form, vs: st.vs, enc: st.enc, action: st.action, bouton0: st.bouton0 };
        }
        const vus = /* @__PURE__ */ new Set();
        return { lignes: lignes.filter((l) => !vus.has(l.identifiant) && vus.add(l.identifiant)), total };
      }
      async function fiche(identifiant) {
        if (!st.recherche || !st.recherche.bouton0) throw new Error("faites d'abord une recherche");
        Object.assign(st, st.recherche);
        const fd = champs();
        fd.set("javax.faces.ViewState", st.vs);
        fd.set(st.bouton0, st.bouton0);
        fd.set("identifiant", String(identifiant));
        fd.set("viewId", "/pages/chevaux/equideList.xhtml");
        await f(st.action, { method: "POST", redirect: "manual", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: fd.toString() });
        const d = parse(await get(FICHE));
        if (!/Fiche de cheval/i.test(txt(d.body))) throw new Error("la fiche SOREC ne s'est pas ouverte");
        prendre(d);
        const lignes = [...d.querySelectorAll('form[id$=":form"] tr')].map((tr) => [...tr.cells]);
        const val = (lab) => {
          for (const l of lignes) if (l[0] && norm(txt(l[0])).startsWith(norm(lab))) return l[1] ? txt(l[1]) : txt(l[0]).replace(/^[^:]*:\s*/, "");
          return "";
        };
        const nomS = val("Nom"), m = /^(.*?)\s*\(([MFH])\)\s*$/.exec(nomS);
        const fi = { identifiant: String(identifiant), name: (m ? m[1] : nomS).trim(), sexe: m ? m[2] : "", race: race(val("Race")) };
        const sv = pct(lignes.flat().map(txt).find((t) => /sang Arab/i.test(t)));
        if (sv != null) fi.sangArabe = sv;
        fi.born = (val("Naissance").match(/\d{4}/) || [""])[0];
        const par = lignes.find((l) => l[0] && /^Par\b/.test(txt(l[0])));
        if (par) {
          const p = /^Par\s+(.+?)\s+et\s+(.+?)(?:\s+par\s+(.+?))?\s*$/.exec(txt(par[0]));
          if (p) {
            fi.pere = sxStrip(p[1]);
            fi.mere = sxStrip(p[2]);
            if (p[3]) fi.pereMere = sxStrip(p[3]);
          }
        }
        fi.robe = val("Robe");
        fi.proprietaire = sansCiv(val("Propri"));
        fi.naisseur = sansCiv(val("Naisseur"));
        st.fiche = fi;
        return fi;
      }
      async function produits() {
        if (!st.fiche) throw new Error("ouvrez d'abord une fiche");
        const bp = [...st.form.querySelectorAll("button")].find((b) => /^\s*produits\s*$/i.test(b.textContent));
        if (!bp) throw new Error("onglet Produits introuvable");
        const panneau = idFin(":detailEquidePanel");
        const d = parse((await ajax(champs(), bp.id, panneau))[panneau] || "");
        const sel = d.querySelector('select[id$="_input"]');
        const ok = [...d.querySelectorAll("button")].find((b) => /^\s*ok\s*$/i.test(b.textContent));
        const res = d.querySelector('[id$=":idResultProduit"]');
        if (!sel || !ok || !res) return [];
        const fd = new URLSearchParams();
        fd.set(sel.name, "");
        fd.set(sel.name.replace(/_input$/, "_focus"), "");
        const dr = parse((await ajax(fd, ok.id, res.id))[res.id] || "");
        const corps = dr.querySelector('tbody[id$="_data"]');
        if (!corps) return [];
        let trs = [...corps.querySelectorAll("tr")];
        if (txt(dr.querySelector(".ui-paginator-pages")).length > 1) {
          const T = corps.id.replace(/_data$/, ""), p = new URLSearchParams();
          p.set(T + "_pagination", "true");
          p.set(T + "_first", "0");
          p.set(T + "_rows", "500");
          p.set(T + "_skipChildren", "true");
          p.set(T + "_encodeFeature", "true");
          const h = (await ajax(p, T, T, T))[T] || "";
          const tous = [...parse("<table><tbody>" + h + "</tbody></table>").querySelectorAll("tr")];
          if (tous.length) trs = tous;
        }
        const th = [...dr.querySelectorAll("thead th")], H = th.map((x) => norm(txt(x))), col = (n) => H.indexOf(n);
        const iN = col("nom"), iD = col("date naissance"), iR = col("race"), iE = col("etat"), iP = H.findIndex((x) => x === "mere" || x === "pere"), iPr = col("proprietaire"), iNa = col("naisseur"), iS = col("statut da"), role = iP >= 0 ? txt(th[iP]) : "";
        const vus = /* @__PURE__ */ new Set(), out = [];
        for (const tr of trs) {
          const c = [...tr.cells].map(txt);
          if (c.length < 4) continue;
          const nom = c[iN] || "", an = ((c[iD] || "").match(/\d{4}/) || [""])[0];
          if (!nom || vus.has(nom + "|" + an)) continue;
          vus.add(nom + "|" + an);
          out.push({
            nom,
            annee: an,
            race: race(c[iR]),
            sang: pct(c[iR]),
            etat: c[iE] || "",
            autre: c[iP] || "",
            autreRole: role,
            proprietaire: sansCiv(c[iPr]),
            naisseur: sansCiv(c[iNa]),
            statutDA: c[iS] || ""
          });
        }
        return out;
      }
      async function cheval(nom, o = {}) {
        const races = o.identifiant && RACES[o.race] ? [o.race] : Object.keys(RACES);
        const { lignes } = await chercher(nom, races);
        const candidats = lignes.filter((r) => norm(r.nom) === norm(nom));
        let choix = candidats;
        if (o.identifiant) choix = candidats.filter((r) => r.identifiant === String(o.identifiant));
        else {
          if (o.annee) choix = choix.filter((r) => r.annee === String(o.annee));
          if (o.race) choix = choix.filter((r) => r.race === o.race);
        }
        if (choix.length !== 1 || o.listeSeulement) return { candidats, fiche: null, produits: null };
        const fi = await fiche(choix[0].identifiant);
        return { candidats, fiche: fi, produits: o.produits === false ? null : await produits() };
      }
      /* Onglet « Pédigrée » de la fiche ouverte : arbre jusqu'au niveau demandé (3 = arrière-grands-parents, 4 = 4e génération).
         Chaque ancêtre est indexé par son chemin : P = père, M = mère (PM = mère du père…). */
      function arbre(d, niveau) {
        const tb = d.querySelector('[id$="tblGenealogie"]') || d.querySelector("table");
        if (!tb) return null;
        const R = [];
        for (const tr of tb.querySelectorAll("tr")) {
          const tds = [...tr.cells];
          const t = tds.find((td) => !/coin|trait/.test(td.className) && txt(td));
          if (!t) continue;
          const side = tds.some((td) => /\bcoin1\b/.test(td.className)) ? "P" : tds.some((td) => /\bcoin2\b/.test(td.className)) ? "M" : "";
          R.push({ txt: txt(t), cs: +(t.getAttribute("colspan") || 1), side });
        }
        if (!R.length) return null;
        const top = Math.max(...R.map((r) => r.cs));
        /* La profondeur se lit dans la largeur de la case ; les feuilles du dernier niveau peuvent être plus étroites : on plafonne au niveau demandé */
        R.forEach((r) => r.d = Math.min((top - r.cs) / 2, niveau));
        const par = R.map((r, k) => {
          if (r.d === 0) return -1;
          if (r.side === "P") { for (let j = k + 1; j < R.length; j++) if (R[j].d === r.d - 1) return j; }
          else { for (let j = k - 1; j >= 0; j--) if (R[j].d === r.d - 1) return j; }
          return null;
        });
        const chemin = (k) => par[k] === -1 ? "" : par[k] == null ? "?" : chemin(par[k]) + R[k].side;
        const out = {};
        R.forEach((r, k) => { out[chemin(k) || "ROOT"] = r.txt; });
        return out;
      }
      async function pedigree(niveau = 3) {
        if (!st.fiche) throw new Error("ouvrez d'abord une fiche");
        const bp = [...st.form.querySelectorAll("button")].find((b) => /^\s*p[ée]digr[ée]e\s*$/i.test(b.textContent));
        if (!bp) throw new Error("onglet Pédigrée introuvable");
        const panneau = idFin(":detailEquidePanel");
        const d = parse((await ajax(champs(), bp.id, panneau))[panneau] || "");
        const sel = d.querySelector("select");
        const ok = [...d.querySelectorAll("button")].find((b) => /^\s*ok\s*$/i.test(b.textContent));
        const zone = d.querySelector('[id$=":idGenealogie"]');
        if (!sel || !ok) throw new Error("choix du niveau introuvable");
        const fd = champs();
        fd.set(sel.name, String(niveau + 1));
        const rendu = zone ? zone.id : panneau;
        const maj = await ajax(fd, ok.id, rendu);
        const html = maj[rendu] || Object.values(maj).join("");
        return arbre(parse(html), niveau);
      }
      /* Pédigrée d'un cheval désigné par nom + race + année de naissance (fiche ouverte juste après sa recherche) */
      async function pedigreeDe(nom, raceC, annee, niveau = 3) {
        const { lignes } = await chercher(nom, [raceC]);
        const m = lignes.filter((r) => norm(r.nom) === norm(nom) && (!annee || r.annee === String(annee)));
        if (m.length !== 1) return { err: m.length ? "multi" : "none", candidats: m.slice(0, 6) };
        let fi = await fiche(m[0].identifiant);
        if (norm(fi.name) !== norm(nom)) {
          /* La SOREC ouvre parfois la fiche d'un autre cheval : nouvelle recherche puis nouvel essai */
          await chercher(nom, [raceC]); fi = await fiche(m[0].identifiant);
          if (norm(fi.name) !== norm(nom)) return { err: "autre fiche : " + fi.name };
        }
        const g = await pedigree(niveau);
        if (!g) return { err: "pas de pédigrée" };
        return { g, sid: m[0].identifiant, fn: fi.name, fy: fi.born, row: m[0] };
      }
      return { chercher, fiche, produits, cheval, pedigree, pedigreeDe, arbre };
    }
    module2.exports = { creerClient, BASE, norm };
  }
});

// src/minidom.js
var require_minidom = __commonJS({
  "src/minidom.js"(exports2, module2) {
    var VIDES = new Set("area base br col embed hr img input link meta param source track wbr".split(" "));
    var BRUTS = /* @__PURE__ */ new Set(["script", "style", "textarea", "title"]);
    var FERME = {
      tr: ["tr", "td", "th"],
      td: ["td", "th"],
      th: ["td", "th"],
      option: ["option"],
      optgroup: ["option", "optgroup"],
      li: ["li"],
      p: ["p"],
      thead: ["thead", "tbody", "tfoot", "tr", "td", "th"],
      tbody: ["thead", "tbody", "tfoot", "tr", "td", "th"],
      tfoot: ["thead", "tbody", "tfoot", "tr", "td", "th"],
      dt: ["dt", "dd"],
      dd: ["dt", "dd"]
    };
    var ENT = {
      amp: "&",
      lt: "<",
      gt: ">",
      quot: '"',
      apos: "'",
      nbsp: " ",
      eacute: "é",
      egrave: "è",
      ecirc: "ê",
      euml: "ë",
      agrave: "à",
      acirc: "â",
      auml: "ä",
      ccedil: "ç",
      ocirc: "ô",
      ouml: "ö",
      ucirc: "û",
      ugrave: "ù",
      uuml: "ü",
      icirc: "î",
      iuml: "ï",
      Eacute: "É",
      Egrave: "È",
      Ecirc: "Ê",
      Agrave: "À",
      Acirc: "Â",
      Ccedil: "Ç",
      Ocirc: "Ô",
      Icirc: "Î",
      Ucirc: "Û",
      laquo: "«",
      raquo: "»",
      deg: "°",
      copy: "©",
      reg: "®",
      rsquo: "’",
      lsquo: "‘",
      ldquo: "“",
      rdquo: "”",
      hellip: "…",
      ndash: "–",
      mdash: "—",
      euro: "€",
      middot: "·",
      oelig: "œ",
      OElig: "Œ",
      times: "×",
      sect: "§",
      shy: "­"
    };
    var decode = (s) => s.indexOf("&") < 0 ? s : s.replace(/&(#x[0-9a-f]+|#\d+|[a-z][a-z0-9]*);?/gi, (m, e) => {
      if (e[0] === "#") {
        const n = e[1] === "x" || e[1] === "X" ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10);
        return n ? String.fromCodePoint(n) : m;
      }
      return ENT[e] !== void 0 ? ENT[e] : m;
    });
    var Texte = class {
      constructor(t) {
        this.nodeType = 3;
        this.data = t;
        this.parentNode = null;
      }
      get textContent() {
        return this.data;
      }
    };
    var Element = class {
      constructor(tag, attrs) {
        this.nodeType = 1;
        this.localName = tag;
        this.tagName = tag.toUpperCase();
        this.attrs = attrs || /* @__PURE__ */ new Map();
        this.childNodes = [];
        this.parentNode = null;
      }
      getAttribute(n) {
        const v = this.attrs.get(String(n).toLowerCase());
        return v === void 0 ? null : v;
      }
      hasAttribute(n) {
        return this.attrs.has(String(n).toLowerCase());
      }
      get id() {
        return this.getAttribute("id") || "";
      }
      get name() {
        return this.getAttribute("name") || "";
      }
      get className() {
        return this.getAttribute("class") || "";
      }
      get type() {
        const t = (this.getAttribute("type") || "").toLowerCase();
        if (this.localName === "input") return t || "text";
        if (this.localName === "button") return t || "submit";
        if (this.localName === "select") return this.hasAttribute("multiple") ? "select-multiple" : "select-one";
        return t;
      }
      get children() {
        return this.childNodes.filter((n) => n.nodeType === 1);
      }
      get nextElementSibling() {
        const p = this.parentNode;
        if (!p) return null;
        const s = p.children, i = s.indexOf(this);
        return s[i + 1] || null;
      }
      get textContent() {
        let s = "";
        for (const n of this.childNodes) s += n.textContent;
        return s;
      }
      get text() {
        return this.textContent;
      }
      get cells() {
        return this.children.filter((e) => e.localName === "td" || e.localName === "th");
      }
      get options() {
        return this.querySelectorAll("option");
      }
      get value() {
        if (this.localName === "select") {
          const o = this.options;
          const s = o.find((x) => x.hasAttribute("selected")) || o[0];
          return s ? s.value : "";
        }
        if (this.localName === "option") {
          const v = this.getAttribute("value");
          return v === null ? this.textContent.replace(/\s+/g, " ").trim() : v;
        }
        if (this.localName === "textarea") return this.textContent;
        return this.getAttribute("value") || "";
      }
      /* parcours en profondeur des descendants */
      *descendants() {
        const pile = [...this.childNodes].reverse();
        while (pile.length) {
          const n = pile.pop();
          if (n.nodeType !== 1) continue;
          yield n;
          for (let i = n.childNodes.length - 1; i >= 0; i--) pile.push(n.childNodes[i]);
        }
      }
      querySelectorAll(sel) {
        const groupes = analyserSelecteur(sel), out = [];
        for (const el of this.descendants()) if (groupes.some((g) => correspond(el, g, this))) out.push(el);
        return out;
      }
      querySelector(sel) {
        const groupes = analyserSelecteur(sel);
        for (const el of this.descendants()) if (groupes.some((g) => correspond(el, g, this))) return el;
        return null;
      }
    };
    var cacheSel = /* @__PURE__ */ new Map();
    function analyserSelecteur(sel) {
      if (cacheSel.has(sel)) return cacheSel.get(sel);
      const groupes = [];
      let i = 0;
      const s = sel.trim();
      let groupe = [], comp = null, comb = " ";
      const neuf = () => {
        comp = { tag: null, id: null, classes: [], attrs: [], comb };
      };
      const fin = () => {
        if (comp) {
          groupe.push(comp);
          comp = null;
        }
      };
      while (i < s.length) {
        const c = s[i];
        if (c === ",") {
          fin();
          groupes.push(groupe);
          groupe = [];
          comb = " ";
          i++;
          continue;
        }
        if (/\s/.test(c) || c === ">") {
          let j = i, enfant = false;
          while (j < s.length && (/\s/.test(s[j]) || s[j] === ">")) {
            if (s[j] === ">") enfant = true;
            j++;
          }
          if (comp && s[j] !== "," && j < s.length) {
            fin();
            comb = enfant ? ">" : " ";
          }
          i = j;
          continue;
        }
        if (!comp) neuf();
        if (c === "[") {
          const m2 = /^\[\s*([^\s~|^$*=\]]+)\s*(?:([~|^$*]?=)\s*(?:"([^"]*)"|'([^']*)'|([^\]\s]+)))?\s*\]/.exec(s.slice(i));
          if (!m2) throw new Error("sélecteur non pris en charge : " + sel);
          comp.attrs.push({ n: m2[1].toLowerCase(), op: m2[2] || null, v: m2[3] ?? m2[4] ?? m2[5] ?? "" });
          i += m2[0].length;
          continue;
        }
        const m = /^([#.]?)([\w-]+|\*)/.exec(s.slice(i));
        if (!m) throw new Error("sélecteur non pris en charge : " + sel);
        if (m[1] === "#") comp.id = m[2];
        else if (m[1] === ".") comp.classes.push(m[2]);
        else if (m[2] !== "*") comp.tag = m[2].toLowerCase();
        i += m[0].length;
      }
      fin();
      if (groupe.length) groupes.push(groupe);
      cacheSel.set(sel, groupes);
      return groupes;
    }
    function simple(el, c) {
      if (c.tag && el.localName !== c.tag) return false;
      if (c.id && el.id !== c.id) return false;
      if (c.classes.length) {
        const cl = el.className.split(/\s+/);
        if (!c.classes.every((x) => cl.includes(x))) return false;
      }
      for (const a of c.attrs) {
        const v = el.getAttribute(a.n);
        if (v === null) return false;
        switch (a.op) {
          case null:
            break;
          case "=":
            if (v !== a.v) return false;
            break;
          case "$=":
            if (!a.v || !v.endsWith(a.v)) return false;
            break;
          case "^=":
            if (!a.v || !v.startsWith(a.v)) return false;
            break;
          case "*=":
            if (!a.v || !v.includes(a.v)) return false;
            break;
          case "~=":
            if (!v.split(/\s+/).includes(a.v)) return false;
            break;
          case "|=":
            if (v !== a.v && !v.startsWith(a.v + "-")) return false;
            break;
        }
      }
      return true;
    }
    function correspond(el, groupe, racine) {
      let k = groupe.length - 1;
      if (!simple(el, groupe[k])) return false;
      let cur = el;
      while (k > 0) {
        const comb = groupe[k].comb;
        k--;
        if (comb === ">") {
          cur = cur.parentNode;
          if (!cur || cur === racine || cur.nodeType !== 1 || !simple(cur, groupe[k])) return false;
        } else {
          cur = cur.parentNode;
          while (cur && cur !== racine && cur.nodeType === 1 && !simple(cur, groupe[k])) cur = cur.parentNode;
          if (!cur || cur === racine || cur.nodeType !== 1) return false;
        }
      }
      return true;
    }
    var RX_ATTR = /\s*([^\s"'>\/=]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?/y;
    function parseHTML(html) {
      html = String(html || "");
      const racine = new Element("#document");
      const pile = [racine];
      const haut = () => pile[pile.length - 1];
      const ajouter = (n) => {
        const p = haut();
        n.parentNode = p;
        p.childNodes.push(n);
      };
      const texte = (t) => {
        if (t) ajouter(new Texte(decode(t)));
      };
      let i = 0;
      const L = html.length;
      while (i < L) {
        const lt = html.indexOf("<", i);
        if (lt < 0) {
          texte(html.slice(i));
          break;
        }
        if (lt > i) texte(html.slice(i, lt));
        i = lt;
        if (html.startsWith("<!--", i)) {
          const e = html.indexOf("-->", i + 4);
          i = e < 0 ? L : e + 3;
          continue;
        }
        if (html.startsWith("<![CDATA[", i)) {
          const e = html.indexOf("]]>", i);
          texte(html.slice(i + 9, e < 0 ? L : e));
          i = e < 0 ? L : e + 3;
          continue;
        }
        if (html[i + 1] === "!" || html[i + 1] === "?") {
          const e = html.indexOf(">", i);
          i = e < 0 ? L : e + 1;
          continue;
        }
        if (html[i + 1] === "/") {
          const m = /^<\/\s*([a-zA-Z][\w:-]*)[^>]*>/.exec(html.slice(i, i + 200));
          if (!m) {
            texte("<");
            i++;
            continue;
          }
          const tag2 = m[1].toLowerCase();
          i += m[0].length;
          for (let k = pile.length - 1; k > 0; k--) {
            if (pile[k].localName === tag2) {
              pile.length = k;
              break;
            }
            if (pile[k].localName === "table" && tag2 !== "table") break;
          }
          continue;
        }
        const mt = /^<([a-zA-Z][\w:-]*)/.exec(html.slice(i, i + 100));
        if (!mt) {
          texte("<");
          i++;
          continue;
        }
        const tag = mt[1].toLowerCase();
        i += mt[0].length;
        const attrs = /* @__PURE__ */ new Map();
        while (true) {
          RX_ATTR.lastIndex = i;
          const r = RX_ATTR.exec(html);
          if (!r || r.index !== i) break;
          const n = r[1].toLowerCase();
          if (!attrs.has(n)) attrs.set(n, decode(r[2] ?? r[3] ?? r[4] ?? ""));
          i = RX_ATTR.lastIndex;
        }
        const gt = html.indexOf(">", i);
        const auto = gt > 0 && html.slice(i, gt).trim() === "/";
        i = gt < 0 ? L : gt + 1;
        const ferme = FERME[tag];
        if (ferme) while (pile.length > 1 && ferme.includes(haut().localName)) pile.pop();
        const el = new Element(tag, attrs);
        ajouter(el);
        if (VIDES.has(tag) || auto) continue;
        if (BRUTS.has(tag)) {
          const rx = new RegExp("</" + tag + "\\s*>", "ig");
          rx.lastIndex = i;
          const m = rx.exec(html);
          const fin = m ? m.index : L;
          const brut = html.slice(i, fin);
          if (brut) {
            const t = new Texte(tag === "script" || tag === "style" ? brut : decode(brut));
            t.parentNode = el;
            el.childNodes.push(t);
          }
          i = m ? m.index + m[0].length : L;
          continue;
        }
        pile.push(el);
      }
      racine.body = racine.querySelector("body") || racine;
      racine.documentElement = racine.querySelector("html") || racine;
      return racine;
    }
    module2.exports = { parseHTML, Element };
  }
});

// src/serveur.js
var require_serveur = __commonJS({
  "src/serveur.js"(exports2, module2) {
    var { creerClient, BASE, norm } = require_core();
    var { parseHTML } = require_minidom();
    var VERSION = "1.1.0";
    var UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36";
    var ORIGINE = "https://haras.sorec.ma";
    var DUREE_CACHE = 15 * 60 * 1e3;
    var log = (...a) => process.stderr.write("[sorec] " + a.join(" ") + "\n");
    function creerSession() {
      const jar = /* @__PURE__ */ new Map();
      const garder = (r) => {
        const lst = typeof r.headers.getSetCookie === "function" ? r.headers.getSetCookie() : r.headers.get("set-cookie") ? [r.headers.get("set-cookie")] : [];
        for (const c of lst) {
          const kv = c.split(";")[0];
          const i = kv.indexOf("=");
          if (i > 0) jar.set(kv.slice(0, i).trim(), kv.slice(i + 1).trim());
        }
      };
      async function http(url, o = {}) {
        let u = new URL(url, BASE).href, methode = o.method || "GET", corps = o.body;
        for (let saut = 0; saut < 6; saut++) {
          const h = {
            "User-Agent": UA,
            "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.6",
            Accept: o.ajax ? "application/xml, text/xml, */*; q=0.01" : "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            Referer: BASE,
            ...o.headers || {}
          };
          if (methode === "POST") h.Origin = ORIGINE;
          if (jar.size) h.Cookie = [...jar].map(([k, v]) => k + "=" + v).join("; ");
          const ctl = new AbortController();
          const minuteur = setTimeout(() => ctl.abort(), 45e3);
          let r;
          try {
            r = await fetch(u, { method: methode, headers: h, body: corps, redirect: "manual", signal: ctl.signal });
          } finally {
            clearTimeout(minuteur);
          }
          garder(r);
          const loc = r.headers.get("location");
          if (r.status >= 300 && r.status < 400 && loc) {
            if (o.redirect === "manual") return r;
            u = new URL(loc, u).href.replace(/^http:\/\/haras\.sorec\.ma/i, ORIGINE);
            methode = "GET";
            corps = void 0;
            continue;
          }
          return r;
        }
        throw new Error("SOREC : trop de redirections");
      }
      return http;
    }
    var client = null;
    var neuf = () => {
      client = creerClient({ fetch: creerSession(), parse: parseHTML });
    };
    neuf();
    var chaine = Promise.resolve();
    var enFile = (fn) => {
      const p = chaine.then(fn, fn);
      chaine = p.catch(() => {
      });
      return p;
    };
    var cache = /* @__PURE__ */ new Map();
    async function avecReprise(cle, fn) {
      const c = cache.get(cle);
      if (c && Date.now() - c.t < DUREE_CACHE) return c.v;
      const v = await enFile(async () => {
        try {
          return await fn();
        } catch (e) {
          log("nouvel essai après :", e.message);
          neuf();
          return await fn();
        }
      });
      cache.set(cle, { t: Date.now(), v });
      if (cache.size > 200) cache.delete(cache.keys().next().value);
      return v;
    }
    var OUTILS = [
      {
        name: "sorec_pedigree",
        title: "Pédigrée SOREC d'un cheval",
        description: "Arbre généalogique SOREC (onglet Pédigrée) d'un cheval Barbe ou Arabe-Barbe désigné par nom, race et année de naissance. niveau 3 = jusqu'aux arrière-grands-parents, 4 = 4e génération. Positions : P = père, M = mère, PM = mère du père, etc.",
        inputSchema: { type: "object", properties: { nom: { type: "string" }, race: { type: "string", enum: ["Barbe", "Arabe-Barbe"] }, annee: { type: "string" }, niveau: { type: "integer", enum: [3, 4] } }, required: ["nom", "race"] },
        annotations: { readOnlyHint: true, openWorldHint: true, idempotentHint: true }
      },
      {
        name: "sorec_pedigrees_lot",
        title: "Pédigrées SOREC d'une liste de chevaux (en arrière-plan)",
        description: "Lance en arrière-plan le relevé des pédigrées d'une liste de chevaux et l'enregistre dans Téléchargements/sorec/<fichier> sur cet ordinateur (format { 'NOM|A ou B': { g, sid, fn, fy } }). chevaux : liste de « NOM|A » (Arabe-Barbe) ou « NOM|B » (Barbe), ou d'objets {nom, race, annee}. Suivre l'avancement avec sorec_lot_statut.",
        inputSchema: { type: "object", properties: { chevaux: { type: "array", items: {} }, annee: { type: "string" }, niveau: { type: "integer", enum: [3, 4] }, fichier: { type: "string" } }, required: ["chevaux"] },
        annotations: { readOnlyHint: false, openWorldHint: true, idempotentHint: true }
      },
      {
        name: "sorec_lot_statut",
        title: "Avancement d'un relevé en arrière-plan",
        description: "Avancement d'un lot lancé par sorec_pedigrees_lot : chevaux traités, erreurs, fichier, terminé ou non.",
        inputSchema: { type: "object", properties: { lot: { type: "string" } } },
        annotations: { readOnlyHint: true, openWorldHint: false, idempotentHint: true }
      },
      {
        name: "sorec_chercher",
        title: "Chercher un cheval à la SOREC",
        description: "Cherche un nom exact parmi les chevaux Barbe et Arabe-Barbe (ARBE) du site haras.sorec.ma. Renvoie les homonymes avec année, race, père, mère, père de la mère et identifiant SOREC.",
        inputSchema: { type: "object", properties: { nom: { type: "string", description: "Nom du cheval" } }, required: ["nom"] },
        annotations: { readOnlyHint: true, openWorldHint: true, idempotentHint: true }
      },
      {
        name: "sorec_cheval",
        title: "Fiche et produits SOREC d'un cheval",
        description: "Ouvre la fiche SOREC d'un cheval Barbe ou Arabe-Barbe et, par défaut, la liste complète de ses produits. Si plusieurs homonymes existent, préciser annee, race ou identifiant ; sinon seuls les candidats sont renvoyés.",
        inputSchema: {
          type: "object",
          properties: {
            nom: { type: "string", description: "Nom du cheval" },
            annee: { type: "string", description: "Année de naissance (pour départager les homonymes)" },
            race: { type: "string", enum: ["Barbe", "Arabe-Barbe"], description: "Race" },
            identifiant: { type: "string", description: "Identifiant SOREC s'il est connu (le plus rapide)" },
            produits: { type: "boolean", description: "Inclure les produits (true par défaut)" }
          },
          required: ["nom"]
        },
        annotations: { readOnlyHint: true, openWorldHint: true, idempotentHint: true }
      }
    ];
    var fs = require("fs"), os = require("os"), path = require("path");
    var LOTS = new Map();
    function dossierSortie() {
      const d = path.join(os.homedir(), "Downloads", "sorec");
      fs.mkdirSync(d, { recursive: true });
      return d;
    }
    function lancerLot(a) {
      const chevaux = (a.chevaux || []).map((c) => typeof c === "string" ? { nom: c.split("|")[0], race: c.split("|")[1] === "B" ? "Barbe" : "Arabe-Barbe" } : c);
      const niveau = a.niveau === 4 ? 4 : 3;
      const fichier = String(a.fichier || `pedigrees-${a.annee || "lot"}${niveau === 4 ? "-g4" : ""}.json`).replace(/[^\w.-]/g, "_");
      const id = "lot-" + Date.now().toString(36);
      const job = { id, total: chevaux.length, fait: 0, erreurs: 0, fini: false, fichier: path.join(dossierSortie(), fichier), debut: Date.now() };
      LOTS.set(id, job);
      const res = {};
      (async () => {
        for (const c of chevaux) {
          const cle = c.nom + "|" + (c.race === "Barbe" ? "B" : "A");
          let r;
          try {
            r = await enFile(async () => {
              try { return await client.pedigreeDe(c.nom, c.race, c.annee || a.annee, niveau); }
              catch (e) { log("lot : nouvel essai", c.nom, e.message); neuf(); return await client.pedigreeDe(c.nom, c.race, c.annee || a.annee, niveau); }
            });
          } catch (e) { r = { err: "js:" + e.message }; }
          if (r.err) job.erreurs++;
          res[cle] = r; job.fait++;
          if (job.fait % 25 === 0 || job.fait === job.total) fs.writeFileSync(job.fichier, JSON.stringify(res));
        }
        job.fini = true; job.duree = Math.round((Date.now() - job.debut) / 1e3);
        fs.writeFileSync(job.fichier, JSON.stringify(res));
      })().catch((e) => { job.fini = true; job.echec = e.message; });
      return { lot: id, total: job.total, fichier: job.fichier };
    }
    async function appeler(nom, a = {}) {
      if (nom === "sorec_pedigrees_lot") return lancerLot(a);
      if (nom === "sorec_lot_statut") {
        const j = LOTS.get(String(a.lot || "")) || [...LOTS.values()].pop();
        if (!j) throw new Error("aucun lot en cours");
        return { ...j, resteMin: j.fini || !j.fait ? 0 : Math.round((Date.now() - j.debut) / j.fait * (j.total - j.fait) / 6e4) };
      }
      if (nom === "sorec_pedigree") {
        const n = String(a.nom || "").trim(); if (!n) throw new Error("nom manquant");
        const niveau = a.niveau === 4 ? 4 : 3;
        return avecReprise("p|" + norm(n) + "|" + a.race + "|" + a.annee + "|" + niveau, () => client.pedigreeDe(n, a.race || "Arabe-Barbe", a.annee ? String(a.annee) : "", niveau));
      }
      const n = String(a.nom || "").trim();
      if (!n) throw new Error("nom manquant");
      if (nom === "sorec_chercher") {
        return avecReprise("c|" + norm(n), async () => {
          const { lignes, total } = await client.chercher(n);
          return { nom: n, candidats: lignes.filter((r) => norm(r.nom) === norm(n)), resultatsSite: total };
        });
      }
      if (nom === "sorec_cheval") {
        const o = { annee: a.annee ? String(a.annee) : void 0, race: a.race || void 0, identifiant: a.identifiant ? String(a.identifiant) : void 0, produits: a.produits !== false };
        return avecReprise("f|" + norm(n) + "|" + JSON.stringify(o), async () => {
          const t0 = Date.now();
          const r = await client.cheval(n, o);
          return { nom: n, ...r, ambigu: !r.fiche && r.candidats.length > 1, introuvable: !r.candidats.length, dureeMs: Date.now() - t0 };
        });
      }
      throw new Error("outil inconnu : " + nom);
    }
    var envoyer = (m) => process.stdout.write(JSON.stringify(m) + "\n");
    async function traiter(m) {
      const { id, method, params } = m;
      const repondre = (result) => id !== void 0 && envoyer({ jsonrpc: "2.0", id, result });
      const erreur = (code, message) => id !== void 0 && envoyer({ jsonrpc: "2.0", id, error: { code, message } });
      try {
        switch (method) {
          case "initialize":
            return repondre({
              protocolVersion: params && params.protocolVersion || "2025-06-18",
              capabilities: { tools: { listChanged: false } },
              serverInfo: { name: "sorec", title: "SOREC (Barbe / Arabe-Barbe)", version: VERSION },
              instructions: "Lecture seule du site haras.sorec.ma : recherche, fiche et produits des chevaux Barbe et Arabe-Barbe."
            });
          case "ping":
            return repondre({});
          case "tools/list":
            return repondre({ tools: OUTILS });
          case "resources/list":
            return repondre({ resources: [] });
          case "prompts/list":
            return repondre({ prompts: [] });
          case "tools/call": {
            const nom = params && params.name;
            try {
              const r = await appeler(nom, params && params.arguments || {});
              return repondre({ content: [{ type: "text", text: JSON.stringify(r) }], structuredContent: r, isError: false });
            } catch (e) {
              log(nom, "échec :", e.message);
              return repondre({ content: [{ type: "text", text: "Erreur SOREC : " + e.message }], isError: true });
            }
          }
          default:
            if (method && method.startsWith("notifications/")) return;
            return erreur(-32601, "méthode inconnue : " + method);
        }
      } catch (e) {
        erreur(-32603, e.message);
      }
    }
    function demarrer() {
      let tampon = "";
      process.stdin.setEncoding("utf8");
      process.stdin.on("data", (d) => {
        tampon += d;
        let i;
        while ((i = tampon.indexOf("\n")) >= 0) {
          const ligne = tampon.slice(0, i).trim();
          tampon = tampon.slice(i + 1);
          if (!ligne) continue;
          let m;
          try {
            m = JSON.parse(ligne);
          } catch {
            log("message illisible");
            continue;
          }
          if (Array.isArray(m)) m.forEach(traiter);
          else traiter(m);
        }
      });
      process.stdin.on("end", () => process.exit(0));
      log("prêt, version", VERSION);
    }
    module2.exports = { appeler, traiter, creerSession, demarrer };
  }
});

// src/index.js
require_serveur().demarrer();
