window.__split=(s)=>{s=(s||'').trim(); if(!s) return null; const m=s.match(/^(.*?)\s+(ARBE|BARBE|AR|PS|PSA|AA|SF|TF|R\.N\.C|CSM|ANGLO-ARABE|TR|PFS)(?:\s*\(([\d.]+)%\))?$/); return m?{nom:m[1].trim(),race:m[2],pct:m[3]||null,raw:s}:{nom:s,race:'',pct:null,raw:s};};
window.__find=async(a,before)=>{ if(!a) return {st:'vide'};
 const ok=r=>__norm(r.nom)==__norm(a.nom) && (!a.race || r.race.split(' ')[0]==a.race) && (!a.pct || Math.abs(parseFloat((r.race.match(/\(([\d.]+)%\)/)||[])[1]||'-1')-parseFloat(a.pct))<0.01) && (!before || !r.annee || +r.annee<before);
 let rows=await __search(a.nom,'','','',''); if(rows===null) return {st:'err'};
 let c=rows.filter(ok); let cap=rows.length>=15;
 if(cap && c.length!==1 && before){ const seen=new Map(c.map(r=>[r.id,r])); for(let y=before-30;y<=before-3;y+=3){ const rr=await __search(a.nom,'','',`01/01/${y}`,`31/12/${Math.min(y+2,before-1)}`); for(const r of (rr||[]).filter(ok)) seen.set(r.id,r);} c=[...seen.values()]; }
 if(c.length===1) return {st:'ok',row:c[0],cap};
 return {st:c.length?'plusieurs':'introuvable',cands:c.map(r=>[r.id,r.annee,r.race,r.pere,r.mere]),cap};};
window.__ped=async(rootRow,gens)=>{ const tree={}; tree['']={row:rootRow};
 for(let g=1; g<=gens; g++){ for(const [k,v] of Object.entries(tree)){ if(k.length!==g-1 || !v.row) continue; const r=v.row; const by=+r.annee||null;
   for(const [L,txt] of [['P',r.pere],['M',r.mere]]){ const a=__split(txt); const key=k+L; if(!a){tree[key]={st:'vide'}; continue;} const f=await __find(a,by); tree[key]={txt, ...f}; } } }
 return tree;};
window.__pedOut=(T)=>Object.fromEntries(Object.entries(T).map(([k,v])=>[k||'ROOT', v.row?{id:v.row.id,nom:v.row.nom,race:v.row.race,an:v.row.annee,pere:v.row.pere,mere:v.row.mere,pm:v.row.pm}:{st:v.st,txt:v.txt,cands:v.cands}]));
