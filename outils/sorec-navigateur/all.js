window.__P=[...document.forms].find(f=>f.querySelector('[name="javax.faces.encodedURL"]')).id;
window.__F=document.getElementById(__P);
window.__url='/chevaux/'+__F.querySelector('[name="javax.faces.encodedURL"]').value;
window.__base=()=>{const fd=new URLSearchParams(); for(const e of __F.querySelectorAll('input,select')){ if(!e.name||e.type=='submit'||e.type=='button')continue; fd.append(e.name,e.value);} return fd;};
window.__parse=(x)=>{const m=x.match(/<tbody id="[^"]*j_idt42_data"[\s\S]*?<\/tbody>/); if(!m) return null; const d=new DOMParser().parseFromString('<table>'+m[0]+'</table>','text/html');
 return [...d.querySelectorAll('tr')].filter(tr=>tr.cells.length>=6).map(tr=>{const c=[...tr.cells].map(td=>td.textContent.trim().replace(/\s+/g,' ')); const inp=tr.querySelector('input.pe_detail'); const id=inp&&(inp.getAttribute('onclick').match(/'identifiant':'(\d+)'/)||[])[1]; return {nom:c[0],race:c[1],annee:c[2],pere:c[3],mere:c[4],pm:c[5],id,btn:inp&&inp.name};});};
window.__search=async(nom,race,type,du,au)=>{const P=__P; const fd=__base(); fd.set(P+':j_idt14',nom);
 const sel=(n,t)=>{const s=__F.querySelector('[name="'+P+n+'"]'); const o=[...s.options].find(o=>o.text.trim()==t); return o?o.value:'';};
 fd.set(P+':j_idt18_input',race?sel(':j_idt18_input',race):''); fd.set(P+':j_idt32_input',type?sel(':j_idt32_input',type):''); fd.set(P+':j_idt24_input',du||''); fd.set(P+':j_idt26_input',au||'');
 fd.set('javax.faces.partial.ajax','true'); fd.set('javax.faces.source',P+':j_idt39'); fd.set('javax.faces.partial.execute','@all'); fd.set('javax.faces.partial.render',P+':idDetailPanel'); fd.set(P+':j_idt39',P+':j_idt39');
 const r=await fetch(__url,{method:'POST',body:fd,headers:{'Content-Type':'application/x-www-form-urlencoded; charset=UTF-8','Faces-Request':'partial/ajax','X-Requested-With':'XMLHttpRequest'},credentials:'include'});
 window.__lastX=await r.text(); return __parse(__lastX);};
window.__refresh=async()=>false;
window.__ctrl=async()=>{const c=await __search('QAAB AL KHAYR','ARABE-BARBE','','01/01/2022','31/12/2022'); return !!(c&&c.length);};
window.__runYear=(N,Y)=>{const job={out:[],i:0,done:false,refresh:0,stall:0}; window.__jobY=job;
(async()=>{for(const s of N){const [n,r]=s.split('|'); const race=r=='A'?'ARABE-BARBE':'BARBE'; let res=null;
 for(let k=0;k<2;k++){ let rows=null; try{ rows=await __search(n,race,'',`01/01/${Y}`,`31/12/${Y}`); }catch(e){rows=null}
   if(rows===null){ job.refresh++; continue; }
   const ex=rows.filter(x=>x.nom.trim().toUpperCase()==n && x.annee==String(Y));
   if(ex.length===0 && !(await __ctrl())){ job.stall++; continue; }
   res = ex.length===1?[s,1,[ex[0].race,ex[0].pere,ex[0].mere,ex[0].pm,ex[0].id]]:[s,ex.length]; break; }
 job.out.push(res||[s,'err']); job.i++;} job.done=true;})(); return N.length;};
window.__openFiche=async(row)=>{const fd=__base(); fd.set(row.btn,row.btn); fd.set('identifiant',row.id); fd.set('viewId','/pages/chevaux/equideList.xhtml');
 await fetch(__F.action,{method:'POST',body:fd,credentials:'include',redirect:'manual'});
 const x=await (await fetch(__FICHE,{credentials:'include'})).text(); window.__ficheX=x; return x;};
window.__ajax=async(form,source,render,extra)=>{const fd=new URLSearchParams(); for(const e of form.querySelectorAll('input,select,textarea')){ if(!e.name||e.type=='submit'||e.type=='button')continue; fd.append(e.name,e.value);}
 for(const [k,v] of Object.entries(extra||{})) fd.set(k,v);
 fd.set('javax.faces.partial.ajax','true'); fd.set('javax.faces.source',source); fd.set('javax.faces.partial.execute','@all'); fd.set('javax.faces.partial.render',render); fd.set(source,source);
 const url='/chevaux/'+form.querySelector('[name="javax.faces.encodedURL"]').value;
 const r=await fetch(url,{method:'POST',body:fd,headers:{'Content-Type':'application/x-www-form-urlencoded; charset=UTF-8','Faces-Request':'partial/ajax','X-Requested-With':'XMLHttpRequest'},credentials:'include'}); return await r.text();};
window.__ident=(x)=>{const d=new DOMParser().parseFromString(x,'text/html'); d.querySelectorAll('script').forEach(s=>s.remove()); const t=d.body.textContent.replace(/\s+/g,' ');
 const g=(re)=>{const m=t.match(re);return m?(m[1]||'').trim():''};
 return {nom:g(/Nom : (.+?) \([MF]\)/), sexe:g(/Nom : .+? \(([MF])\)/), race:g(/Race : (.+?)(?:% sang|Naissance)/), sang:g(/% sang Arab : ([\d,]+)/), naiss:g(/Naissance : (\d{4})/), robe:g(/Robe : (.+?) ?Propri/), prop:g(/Propri.taire : (.*?) ?Naisseur/), naisseur:g(/Naisseur : (.*?) ?(?:Nouvelle|Produits|Saillies|$)/), par:g(/(Par .+?) ?Robe :/), doc:d};};
window.__prodRows=(x)=>{const m=x.match(/<tbody[\s\S]*?<\/tbody>/g)||[]; const out=[]; for(const tb of m){const d=new DOMParser().parseFromString('<table>'+tb+'</table>','text/html'); for(const tr of d.querySelectorAll('tr')){const c=[...tr.cells].map(td=>td.textContent.trim().replace(/\s+/g,' ')); if(c.length>=5) out.push({nom:c[0],an:c[1],race:c[2],pere:c[4]});}} return out;};
window.__lev=(a,b)=>{const m=a.length,n=b.length;const d=Array.from({length:m+1},(_,i)=>[i]);for(let j=1;j<=n;j++)d[0][j]=j;for(let i=1;i<=m;i++)for(let j=1;j<=n;j++)d[i][j]=Math.min(d[i-1][j]+1,d[i][j-1]+1,d[i-1][j-1]+(a[i-1]==b[j-1]?0:1));return d[m][n];};
window.__norm=s=>(s||'').toUpperCase().replace(/\s+/g,' ').trim();
window.__FICHE="/chevaux/recherche-chevaux?portletInfo=/__pmPE-Esirema-Portlets0x2portlet0x1equides!65763cdf-af24-43e4-98a5-2930ff2d85f1_view/__wsPE-Esirema-Portlets0x2portlet0x1equides!65763cdf-af24-43e4-98a5-2930ff2d85f1_normal/__rpPE-Esirema-Portlets0x2portlet0x1equides!65763cdf-af24-43e4-98a5-2930ff2d85f1___jpfbJSFTARGET/view0xc3A0xc2Fpages0xc2Fchevaux0xc2Fequide0x2xhtml&";
[__P, typeof __openFiche]
