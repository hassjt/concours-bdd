window.__IN=__INDATA__;
window.__G=window.__G||{};
window.__jobPed=async(year)=>{window.__busyP=true; let n=0;
 for(const [rid,nm,r,pere,mere,sid] of __IN){ if(window.__busyP==='stop')break; if(__G[rid]&&!__G[rid].err) continue;
  const race=r==='A'?'ARABE-BARBE':'BARBE';
  try{
   let rows=await __s(nm,race,'','01/01/'+year,'31/12/'+year);
   if(!/partial-response/.test(window.__lastX||'')){window.__busyP='session';break;}
   let m=rows.filter(x=>x.id===sid); let how='id';
   if(!m.length){ m=rows.filter(x=>__N(x.nom)===__N(nm)); how='nom'; }
   if(m.length!==1){ __G[rid]={err:m.length?'multi':'none',n:rows.length}; continue; }
   const p=await __pedG(m[0],3);
   if(!p.g){ __G[rid]={err:p.err||'pas de pedigree'}; continue; }
   const ok=__N(p.id.nom)===__N(m[0].nom)&&p.id.naiss==String(year);
   __G[rid]={g:p.g,sid:m[0].id,how,ok,nom:p.id.nom};
  }catch(e){ __G[rid]={err:'js:'+String(e).slice(0,80)}; }
  if(++n%25===0) try{localStorage.setItem('__G'+year,JSON.stringify(__G))}catch(e){}
 }
 try{localStorage.setItem('__G'+year,JSON.stringify(__G))}catch(e){}
 if(window.__busyP===true)window.__busyP=false;};
'ok'
