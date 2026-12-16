const { chromium } = require('/opt/npm-tools/node_modules/playwright');
const fs = require('fs');
const html = fs.readFileSync(__dirname + '/page.html', 'utf8');
const data = fs.readFileSync(__dirname + '/data.json', 'utf8');

const mock = `
window.__DATA = ${data};
window.__T0 = performance.now();
window.__subs = {};
function mkSnap(changes){ return { docChanges: () => changes }; }
window.claude = { use: async (k) => {
  if (k === 'user') return { can: async () => true };
  return { collection: (name) => ({
    onSnapshot: (cb) => { window.__subs[name] = cb;
      const docs = Object.entries(window.__DATA[name] || {}).map(([id, d]) => ({ type: 'added', doc: { id, data: () => d } }));
      setTimeout(() => { cb(mkSnap(docs)); window.__loaded = (window.__loaded||0)+1; }, 0); },
    doc: () => ({ update: async () => {}, set: async () => {} }) }) };
} };`;

async function run(throttle) {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  const cdp = await page.context().newCDPSession(page);
  await cdp.send('Emulation.setCPUThrottlingRate', { rate: throttle });
  await page.addInitScript(mock);
  await page.route('https://registre.test/', r => r.fulfill({ contentType: 'text/html', body: html }));
  await page.route('**/fonts.googleapis.com/**', r => r.abort());
  const t0 = Date.now();
  await page.goto('https://registre.test/');
  await page.waitForFunction(() => /à jour/.test(document.getElementById('sync').textContent), null, { timeout: 120000 });
  const load = Date.now() - t0;

  const res = { throttle, chargement_ms: load };
  // Recherche : chronométrer le filtrage + rendu de la liste (sans le délai de frappe de 150 ms)
  for (const q of ['k', 'kamila', 'ben rmich', 'el khadir youssef', 'zzzz']) {
    const ms = await page.evaluate((q) => {
      const el = document.getElementById('q'); el.value = q;
      const t = performance.now(); document.getElementById('sort').dispatchEvent(new Event('change')); return performance.now() - t;
    }, q);
    res['recherche « ' + q + ' »'] = Math.round(ms) + ' ms';
  }
  // Tri par nb de produits (le plus lourd)
  res['tri produits'] = Math.round(await page.evaluate(() => { const s = document.getElementById('sort'); s.value = 'prod';
    const t = performance.now(); s.dispatchEvent(new Event('change')); const d = performance.now() - t; s.value = 'name'; return d; })) + ' ms';
  // Ouvrir une fiche
  res['ouvrir fiche'] = Math.round(await page.evaluate(() => { document.getElementById('q').value = ''; document.getElementById('sort').dispatchEvent(new Event('change'));
    const b = document.querySelector('.row'); const t = performance.now(); b.click(); return performance.now() - t; })) + ' ms';
  // Mise à jour en direct : 1 seul document modifié par un autre utilisateur
  res['1 modification reçue (rafraîchissement complet)'] = Math.round(await page.evaluate(() => new Promise(ok => {
    const id = Object.keys(window.__DATA.entries)[0]; const d = { ...window.__DATA.entries[id], rang: 3 };
    const t = performance.now(); window.__subs.entries({ docChanges: () => [{ type: 'modified', doc: { id, data: () => d } }] });
    requestAnimationFrame(() => setTimeout(() => ok(performance.now() - t), 0));
  }))) + ' ms';
  // Statistiques
  res['onglet statistiques'] = Math.round(await page.evaluate(() => new Promise(ok => { const t = performance.now();
    document.getElementById('tab-stats').click(); requestAnimationFrame(() => setTimeout(() => ok(performance.now() - t), 0)); }))) + ' ms';
  res['mémoire JS (Mo)'] = Math.round((await page.evaluate(() => performance.memory ? performance.memory.usedJSHeapSize : 0)) / 1e6);
  await browser.close();
  return res;
}
(async () => { for (const t of [1, 4]) console.log(JSON.stringify(await run(t), null, 1)); })();
