"""Ouvre une page du registre avec la base simulée et fait des captures.
    python3 test_page.py ../registre-travail/registre.html "NOM1" "NOM2" …  → fiches ouvertes, capture shot-<n>.png
"""
import asyncio, sys, os
from playwright.async_api import async_playwright
ICI = os.path.dirname(os.path.abspath(__file__))
async def main(page_html, noms):
    html = open(page_html).read().replace('<head>', '<head><script src="data.js"></script><script src="mock.js"></script>', 1)
    open(os.path.join(ICI, 'page.html'), 'w').write(html)
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 1400, 'height': 1100})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: m.type == 'error' and errs.append(m.text))
        await pg.goto('file://' + os.path.join(ICI, 'page.html')); await pg.wait_for_timeout(3000)
        for i, n in enumerate(noms):
            await pg.fill('#q', n); await pg.wait_for_timeout(500)
            await pg.click('#list .row'); await pg.wait_for_timeout(800)
            t = await pg.inner_text('#detail')
            k = t.find('Ascendance'); print('==', n); print(t[k:k+900] if k >= 0 else t[:300])
            el = await pg.query_selector('.tree')
            if el: await el.screenshot(path=os.path.join(ICI, f'shot-{i}.png'))
        print('ERREURS', errs); await b.close()
asyncio.run(main(sys.argv[1], sys.argv[2:]))
