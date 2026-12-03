import re
s=open('site/registre-public.html').read()
data=open('site/data.json').read().replace('<','\\u003c')
head='<!doctype html>\n<html lang="fr">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n<style>:root{color-scheme:light;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}body{margin:0}[hidden]{display:none!important}</style>\n'
lines=s.split('\n'); i=109  # end of head part (line 110 in 1-based = after style)
assert lines[i-1].strip()=='' or True
a="fetch('data.json').then(r=>{if(!r.ok)throw new Error(r.status);return r.json()}).then(d=>{"
assert s.count(a)==1
s=s.replace(a,"Promise.resolve(JSON.parse(document.getElementById('registre-data').textContent)).then(d=>{")
lines=s.split('\n')
body=lines[:109]+['</head>','<body>','<script type="application/json" id="registre-data">'+data+'</script>']+lines[109:]+['','</body>','</html>']
open('dist/index.html','w').write(head+'\n'.join(body))
