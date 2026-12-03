// Onglet Pédigrée SOREC : bouton "Pédigrée" (j_idt106 → detailEquidePanel), puis select niveau (j_idt120, valeur = niveau+1) et OK (j_idt127 → idGenealogie)
window.__gen=(x)=>{const c=x.replace(/\]\]><!\[CDATA\[/g,''); const i=c.indexOf('id="tblGenealogie"'); if(i<0) return null;
 const d=new DOMParser().parseFromString('<table '+c.slice(i, c.indexOf(']]>',i)),'text/html');
 const R=[...d.querySelectorAll('tr')].map(tr=>{const tds=[...tr.cells]; const t=tds.find(td=>td.colSpan>1); if(!t) return null; const side=tds.some(td=>td.classList.contains('coin1'))?'P':tds.some(td=>td.classList.contains('coin2'))?'M':''; return {txt:t.textContent.replace(/\s+/g,' ').trim(), cs:t.colSpan, side};}).filter(Boolean);
 const top=Math.max(...R.map(r=>r.cs)); R.forEach(r=>r.d=(top-r.cs)/2);
 const par=R.map((r,k)=>{ if(r.d===0) return -1; if(r.side==='P'){ for(let j=k+1;j<R.length;j++) if(R[j].d===r.d-1) return j; } else { for(let j=k-1;j>=0;j--) if(R[j].d===r.d-1) return j; } return null;});
 const path=k=> par[k]===-1?'':(par[k]==null?'?':path(par[k])+R[k].side);
 const out={}; R.forEach((r,k)=>{out[path(k)||'ROOT']=r.txt;}); return out;};
window.__pedG=async(row,lvl)=>{await __openFiche(row); const d=new DOMParser().parseFromString(__ficheX,'text/html'); const f=[...d.forms].find(f=>f.querySelector('[name="javax.faces.encodedURL"]')); const F=f.id;
 const b106=[...d.querySelectorAll('button')].find(b=>b.textContent.trim()==='Pédigrée'); if(!b106) return {err:'pas de bouton'};
 const x1=await __ajax(f,b106.id,F+':detailEquidePanel',{}); const d1=new DOMParser().parseFromString(x1.replace(/\]\]><!\[CDATA\[/g,'').replace(/<\?xml[^>]*>/,''),'text/html');
 const s=d1.querySelector('select'); const ok=[...d1.querySelectorAll('button')].find(b=>b.textContent.trim()==='OK'); if(!s||!ok) return {err:'pas de select'};
 const x2=await __ajax(f,ok.name||ok.id,F+':idGenealogie',{[s.name]:String(lvl+1)}); return {g:__gen(x2), id:__ident(__ficheX)};};
// ATTENTION : ouvrir une fiche juste après la recherche qui contient sa ligne (sinon la SOREC ouvre une autre fiche).
