"""Met les données (site/data.json, produit par build.py) dans la page publique.
Depuis le 16/12/2026 : part directement de la page en ligne du dépôt (registre/index.html) et ne
remplace que le bloc <script id="registre-data"> ; plus besoin du gabarit site/registre-public.html
(perdu lors de l'effacement de l'espace de travail). Écrit dist/index.html.
    python3 build.py && python3 mkdist.py && cp dist/index.html ../../registre/index.html
"""
import os
ICI = os.path.dirname(os.path.abspath(__file__))
page = open(os.path.join(ICI, '../../registre/index.html'), encoding='utf-8').read()
data = open(os.path.join(ICI, 'site/data.json'), encoding='utf-8').read().replace('<', '\\u003c')
a = '<script type="application/json" id="registre-data">'
i = page.index(a) + len(a); j = page.index('</script>', i)
assert page.count(a) == 1
os.makedirs(os.path.join(ICI, 'dist'), exist_ok=True)
open(os.path.join(ICI, 'dist/index.html'), 'w', encoding='utf-8').write(page[:i] + data + page[j:])
print('dist/index.html :', len(page[:i] + data + page[j:]) // 1024, 'Ko')
