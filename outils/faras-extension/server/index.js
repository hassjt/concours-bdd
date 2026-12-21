#!/usr/bin/env node
/* Extension « faras » 1.0.0 — pilote l'application FARAS (SOREC) dans un émulateur Android
   (ou un téléphone en débogage USB) avec adb : lecture de l'écran sous forme de texte (uiautomator),
   toucher, saisie, défilement, capture. Lecture seule de FARAS (mode invité) : aucune connexion. */
"use strict";
const { execFile } = require("child_process");
const fs = require("fs"), path = require("path"), os = require("os");
const VERSION = "1.0.0";
const log = (...a) => process.stderr.write("[faras] " + a.join(" ") + "\n");
const DL = path.join(os.homedir(), "Downloads", "faras");

/* ---------- adb ---------- */
function trouverAdb() {
  const c = [];
  if (process.env.ADB) c.push(process.env.ADB);
  for (const v of ["ANDROID_HOME", "ANDROID_SDK_ROOT"]) if (process.env[v]) c.push(path.join(process.env[v], "platform-tools", process.platform === "win32" ? "adb.exe" : "adb"));
  if (process.env.LOCALAPPDATA) c.push(path.join(process.env.LOCALAPPDATA, "Android", "Sdk", "platform-tools", "adb.exe"));
  c.push(path.join(os.homedir(), "Library", "Android", "sdk", "platform-tools", "adb"), path.join(os.homedir(), "Android", "Sdk", "platform-tools", "adb"));
  c.push("C:\\Program Files\\BlueStacks_nxt\\HD-Adb.exe", "C:\\Program Files\\BlueStacks\\HD-Adb.exe");
  for (const p of c) { try { if (fs.existsSync(p)) return p; } catch {} }
  return "adb";
}
const ADB = trouverAdb();
let SERIE = process.env.FARAS_SERIE || null;
function brut(args, { binaire = false, delai = 30000 } = {}) {
  return new Promise((ok, ko) => {
    execFile(ADB, args, { encoding: binaire ? "buffer" : "utf8", maxBuffer: 64 * 1024 * 1024, timeout: delai, windowsHide: true }, (e, so, se) => {
      if (e) return ko(new Error((se && se.toString().trim()) || e.message));
      ok(so);
    });
  });
}
async function appareils() {
  const t = await brut(["devices"]);
  return t.split(/\r?\n/).slice(1).map(l => l.trim().split(/\s+/)).filter(x => x[0] && x[1]).map(([serie, etat]) => ({ serie, etat }));
}
async function choisir() {
  if (SERIE) return SERIE;
  let l = (await appareils()).filter(d => d.etat === "device");
  if (!l.length) { try { await brut(["connect", "127.0.0.1:5555"], { delai: 8000 }); } catch {} l = (await appareils()).filter(d => d.etat === "device"); }
  if (!l.length) throw new Error("aucun émulateur ni téléphone joignable par adb (émulateur démarré ? débogage activé ?)");
  SERIE = (l.find(d => d.serie.startsWith("emulator-")) || l[0]).serie;
  return SERIE;
}
async function adb(args, o) { const s = await choisir(); return brut(["-s", s, ...args], o); }
const sh = (cmd, o) => adb(["shell", cmd], o);
const pause = ms => new Promise(r => setTimeout(r, ms));

/* ---------- écran (uiautomator) ---------- */
const ent = s => s.replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&#10;/g, "\n").replace(/&amp;/g, "&");
async function xml() {
  let x = "";
  try { x = await adb(["exec-out", "uiautomator", "dump", "/dev/tty"], { delai: 20000 }); } catch {}
  if (!x.includes("<hierarchy")) { await sh("uiautomator dump /sdcard/faras-ui.xml", { delai: 20000 }); x = await adb(["exec-out", "cat", "/sdcard/faras-ui.xml"]); }
  const i = x.indexOf("<?xml"), j = x.lastIndexOf("</hierarchy>");
  if (i < 0 || j < 0) throw new Error("lecture de l'écran impossible (uiautomator)");
  return x.slice(i, j + 12);
}
function noeuds(x) {
  const out = [];
  for (const m of x.matchAll(/<node\b([^>]*?)\/?>/g)) {
    const a = {}; for (const k of m[1].matchAll(/([\w-]+)="([^"]*)"/g)) a[k[1]] = ent(k[2]);
    const b = (a.bounds || "").match(/\[(\d+),(\d+)\]\[(\d+),(\d+)\]/); if (!b) continue;
    const [x0, y0, x1, y1] = b.slice(1).map(Number);
    out.push({ texte: a.text || "", desc: a["content-desc"] || "", id: (a["resource-id"] || "").replace(/^.*:id\//, ""), classe: (a.class || "").replace(/^.*\./, ""),
      cliquable: a.clickable === "true", defilable: a.scrollable === "true", editable: a.class === "android.widget.EditText", coche: a.checked === "true", focus: a.focused === "true",
      x: Math.round((x0 + x1) / 2), y: Math.round((y0 + y1) / 2), zone: [x0, y0, x1, y1], paquet: a.package || "" });
  }
  return out;
}
async function ecran(tout) {
  const n = noeuds(await xml());
  const l = n.filter(e => tout || e.texte || e.desc || e.editable || (e.cliquable && e.classe !== "View") || e.defilable);
  return { paquet: (n.find(e => e.paquet) || {}).paquet || "", elements: l.map((e, i) => ({ n: i, ...e })) };
}
const lib = e => (e.texte || e.desc || "").replace(/\s+/g, " ").trim();
async function trouver(texte, rang = 1, exact = false) {
  const { elements } = await ecran(true), t = texte.toUpperCase();
  const c = elements.filter(e => { const l = lib(e).toUpperCase(); return exact ? l === t : l.includes(t); });
  if (!c.length) throw new Error(`« ${texte} » introuvable à l'écran`);
  return c[Math.min(rang, c.length) - 1];
}

/* ---------- actions ---------- */
async function taille() { const t = await sh("wm size"); const m = t.match(/(\d+)x(\d+)\s*$/m); return m ? { l: +m[1], h: +m[2] } : { l: 1080, h: 2400 }; }
async function toucher(a) {
  let x = a.x, y = a.y, cible = null;
  if (a.texte) { cible = await trouver(a.texte, a.rang || 1, !!a.exact); x = cible.x; y = cible.y; }
  if (x == null || y == null) throw new Error("donner x et y, ou texte");
  await sh(`input tap ${Math.round(x)} ${Math.round(y)}`); await pause(a.attente ?? 800);
  return { touche: [x, y], cible: cible && lib(cible) };
}
function echapper(t) { return t.replace(/ /g, "%s").replace(/([\\'"`$&|;<>()*?!#~{}\[\]])/g, "\\$1"); }
async function saisir(a) {
  let t = String(a.texte || ""); if (a.majuscules !== false) t = t.toUpperCase();
  if (a.x != null && a.y != null) { await sh(`input tap ${a.x} ${a.y}`); await pause(400); }
  else if (a.champ) { const c = await trouver(a.champ, 1); await sh(`input tap ${c.x} ${c.y}`); await pause(400); }
  if (a.effacer !== false) { await sh("input keyevent KEYCODE_MOVE_END"); await sh("input keyevent " + Array(60).fill("KEYCODE_DEL").join(" ")); }
  for (let i = 0; i < t.length; i += 40) { await sh(`input text '${echapper(t.slice(i, i + 40)).replace(/'/g, "'\\''")}'`); await pause(150); }
  if (a.valider) { await sh("input keyevent KEYCODE_ENTER"); await pause(1200); }
  await pause(300);
  const f = (await ecran(true)).elements.find(e => e.editable && e.focus);
  return { saisi: t, champ: f ? f.texte : null, conforme: f ? f.texte.toUpperCase().includes(t) : null };
}
const TOUCHES = { retour: "KEYCODE_BACK", entree: "KEYCODE_ENTER", accueil: "KEYCODE_HOME", effacer: "KEYCODE_DEL", recents: "KEYCODE_APP_SWITCH", tab: "KEYCODE_TAB" };
async function touche(a) { const k = TOUCHES[a.touche] || a.touche; await sh("input keyevent " + k); await pause(a.attente ?? 700); return { touche: k }; }
async function defiler(a) {
  const { l, h } = await taille(), f = Math.min(Math.max(a.ampleur || 0.6, 0.1), 0.9), x = a.x || Math.round(l / 2);
  const y0 = Math.round(h * (0.5 + f / 2)), y1 = Math.round(h * (0.5 - f / 2));
  const [d, e] = a.direction === "haut" ? [y1, y0] : [y0, y1];
  await sh(`input swipe ${x} ${d} ${x} ${e} ${a.duree || 450}`); await pause(a.attente ?? 900);
  return { defile: a.direction || "bas" };
}
async function capture(a) {
  const png = await adb(["exec-out", "screencap", "-p"], { binaire: true });
  fs.mkdirSync(DL, { recursive: true });
  const f = path.join(DL, a.fichier || `capture-${Date.now()}.png`); fs.writeFileSync(f, png);
  return { fichier: f, image: png.toString("base64") };
}
async function paquetFaras() {
  const t = await sh("pm list packages"); const l = t.split(/\r?\n/).map(s => s.replace(/^package:/, "").trim()).filter(Boolean);
  return l.find(p => /faras/i.test(p)) || l.find(p => /sorec/i.test(p)) || null;
}
async function ouvrir() {
  const p = await paquetFaras(); if (!p) throw new Error("FARAS n'est pas installée dans l'émulateur (à installer depuis le Play Store)");
  await sh(`monkey -p ${p} -c android.intent.category.LAUNCHER 1`); await pause(3500);
  return { paquet: p, ...(await ecran(false)) };
}
/* Liste défilante : relève les textes page après page jusqu'à ce qu'il n'y ait plus rien de nouveau */
async function liste(a) {
  const pages = [], vus = new Set(), max = Math.min(a.pages_max || 30, 200);
  let vides = 0;
  for (let p = 0; p < max; p++) {
    const { elements } = await ecran(false);
    const zone = a.haut_min != null || a.bas_max != null ? elements.filter(e => e.y >= (a.haut_min ?? 0) && e.y <= (a.bas_max ?? 1e9)) : elements;
    const textes = zone.map(lib).filter(Boolean), neufs = textes.filter(t => !vus.has(t));
    neufs.forEach(t => vus.add(t));
    pages.push({ page: p + 1, textes, nouveaux: neufs.length });
    if (!neufs.length) { if (++vides >= 2) break; } else vides = 0;
    await defiler({ direction: "bas", ampleur: a.ampleur || 0.55, attente: a.attente || 1100 });
  }
  if (a.fichier) { fs.mkdirSync(DL, { recursive: true }); fs.writeFileSync(path.join(DL, a.fichier), JSON.stringify(pages, null, 1)); }
  return { pages: pages.length, textes_distincts: vus.size, detail: pages, fichier: a.fichier ? path.join(DL, a.fichier) : null };
}
async function etat() {
  const r = { version: VERSION, adb: ADB };
  try { r.appareils = await appareils(); } catch (e) { r.erreur = "adb introuvable ou en échec : " + e.message; return r; }
  try { r.serie = await choisir(); r.ecran = await taille(); r.faras = await paquetFaras();
    const f = await sh("dumpsys window | grep -E 'mCurrentFocus|mFocusedApp'"); r.premier_plan = f.trim().split(/\r?\n/)[0] || ""; } catch (e) { r.erreur = e.message; }
  return r;
}

/* ---------- MCP ---------- */
const O = (name, description, properties = {}, required = []) => ({ name, description, inputSchema: { type: "object", properties, required } });
const OUTILS = [
  O("faras_etat", "État : adb, émulateur ou téléphone joignable, FARAS installée, application au premier plan."),
  O("faras_ouvrir", "Lance FARAS dans l'émulateur et renvoie les éléments de l'écran."),
  O("faras_ecran", "Éléments de l'écran sous forme de texte (texte, description, champ, cliquable, position x/y). tout=true : aussi les éléments sans texte.", { tout: { type: "boolean" } }),
  O("faras_toucher", "Touche un point (x, y) ou l'élément dont le texte contient « texte » (rang = n-ième occurrence, exact = texte identique).", { x: { type: "number" }, y: { type: "number" }, texte: { type: "string" }, rang: { type: "integer" }, exact: { type: "boolean" }, attente: { type: "integer" } }),
  O("faras_saisir", "Saisit un texte (en majuscules par défaut) dans le champ actif, ou dans le champ touché en x/y ou désigné par « champ ». Efface d'abord le champ ; valider=true appuie sur Entrée. Renvoie le contenu lu dans le champ pour contrôle.", { texte: { type: "string" }, champ: { type: "string" }, x: { type: "number" }, y: { type: "number" }, effacer: { type: "boolean" }, valider: { type: "boolean" }, majuscules: { type: "boolean" } }, ["texte"]),
  O("faras_touche", "Touche système : retour, entree, accueil, effacer, recents, tab (ou un KEYCODE_…).", { touche: { type: "string" }, attente: { type: "integer" } }, ["touche"]),
  O("faras_defiler", "Fait défiler l'écran (bas ou haut ; ampleur 0.1 à 0.9 de la hauteur).", { direction: { type: "string", enum: ["bas", "haut"] }, ampleur: { type: "number" }, x: { type: "number" } }),
  O("faras_capture", "Capture d'écran de l'émulateur (image), enregistrée aussi dans Téléchargements/faras.", { fichier: { type: "string" } }),
  O("faras_liste", "Relève une liste défilante : lit les textes de l'écran, fait défiler, recommence jusqu'à ce qu'il n'y ait plus rien de nouveau (pages_max, zone verticale haut_min/bas_max). fichier = copie JSON dans Téléchargements/faras.", { pages_max: { type: "integer" }, haut_min: { type: "number" }, bas_max: { type: "number" }, ampleur: { type: "number" }, attente: { type: "integer" }, fichier: { type: "string" } })
];
async function appeler(nom, a) {
  switch (nom) {
    case "faras_etat": return etat();
    case "faras_ouvrir": return ouvrir();
    case "faras_ecran": return ecran(!!a.tout);
    case "faras_toucher": return toucher(a);
    case "faras_saisir": return saisir(a);
    case "faras_touche": return touche(a);
    case "faras_defiler": return defiler(a);
    case "faras_capture": return capture(a);
    case "faras_liste": return liste(a);
  }
  throw new Error("outil inconnu : " + nom);
}
const envoyer = m => process.stdout.write(JSON.stringify(m) + "\n");
async function traiter(m) {
  const { id, method, params } = m;
  const rep = result => id !== undefined && envoyer({ jsonrpc: "2.0", id, result });
  const err = (code, message) => id !== undefined && envoyer({ jsonrpc: "2.0", id, error: { code, message } });
  try {
    switch (method) {
      case "initialize": return rep({ protocolVersion: (params && params.protocolVersion) || "2025-06-18", capabilities: { tools: { listChanged: false } },
        serverInfo: { name: "faras", title: "FARAS (SOREC) dans un émulateur Android", version: VERSION },
        instructions: "Pilote l'application FARAS en mode invité dans un émulateur Android via adb. Lecture seule : ne jamais saisir d'identifiants." });
      case "ping": return rep({});
      case "tools/list": return rep({ tools: OUTILS });
      case "resources/list": return rep({ resources: [] });
      case "prompts/list": return rep({ prompts: [] });
      case "tools/call": {
        const nom = params && params.name;
        try {
          const r = await appeler(nom, (params && params.arguments) || {});
          if (nom === "faras_capture") return rep({ content: [{ type: "image", data: r.image, mimeType: "image/png" }, { type: "text", text: "Enregistrée : " + r.fichier }], isError: false });
          return rep({ content: [{ type: "text", text: JSON.stringify(r) }], structuredContent: r, isError: false });
        } catch (e) { log(nom, "échec :", e.message); return rep({ content: [{ type: "text", text: "Erreur FARAS : " + e.message }], isError: true }); }
      }
      default: if (method && method.startsWith("notifications/")) return; return err(-32601, "méthode inconnue : " + method);
    }
  } catch (e) { err(-32603, e.message); }
}
if (require.main === module) {
  let tampon = "", enCours = 0, fini = false; process.stdin.setEncoding("utf8");
  process.stdin.on("data", d => { tampon += d; let i; while ((i = tampon.indexOf("\n")) >= 0) { const l = tampon.slice(0, i).trim(); tampon = tampon.slice(i + 1); if (!l) continue; let m; try { m = JSON.parse(l); } catch { log("message illisible"); continue; } (Array.isArray(m) ? m : [m]).forEach(x => { enCours++; traiter(x).finally(() => { enCours--; if (fini && !enCours) process.exit(0); }); }); } });
  process.stdin.on("end", () => { fini = true; if (!enCours) process.exit(0); });
  log("prêt, version", VERSION, "adb :", ADB);
}
module.exports = { noeuds, echapper, appeler, traiter, OUTILS };
