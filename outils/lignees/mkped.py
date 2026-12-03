import json,sys
y=sys.argv[1]; out=json.load(open(f'out{y}.json'))
RS={'Arabe-Barbe':'AB','Barbe':'B','Pur-sang arabe':'AR'}
C={o['id']:{k:'|'.join([v['nom'],RS.get(v.get('race'),v.get('race') or ''),('%g'%v['sang']) if 'sang' in v else '',str(v.get('annee') or '')]) for k,v in o['anc'].items()} for o in out}
doc={'annee':int(y),'maj':'2026-12-01','source':"SOREC, onglet Pédigrée de la fiche de chaque cheval (3 générations)",'format':"position → 'NOM|race (AB, B, AR…)|% sang arabe|année' ; positions PP, PM, MP, MM (grands-parents) et PPP…MMM (arrière-grands-parents) ; P = côté père, M = côté mère",'nb':len(C),'chevaux':C}
s=json.dumps(doc,ensure_ascii=False,separators=(',',':')); open(f'ped{y}.json','w').write(s); print(len(s.encode()))
