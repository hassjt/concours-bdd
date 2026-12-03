# Corrige les feuilles du 4e niveau mal rattachées (clé de 5 lettres) quand leur frère/sœur manque.
import json,sys
G=json.load(open(sys.argv[1])); n=0
for k,v in G.items():
  g=v.get('g')
  if not g: continue
  ks=list(g.keys()); new={}
  for i,q in enumerate(ks):
    if len(q)==5:
      side=q[-1]; rng=range(i+1,len(ks)) if side=='P' else range(i-1,-1,-1)
      par=next((ks[j] for j in rng if len(ks[j])==3),None)
      if par: new[par+side]=g[q]; n+=1
      continue
    new[q]=g[q]
  v['g']=new
json.dump(G,open(sys.argv[2],'w'),ensure_ascii=False); print('corrigés',n)
