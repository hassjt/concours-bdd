window.__P=[...document.forms].find(f=>f.querySelector('[name="javax.faces.encodedURL"]')).id;
window.__F=document.getElementById(__P);
window.__url='/chevaux/'+__F.querySelector('[name="javax.faces.encodedURL"]').value;
window.__base=()=>{const fd=new URLSearchParams(); for(const e of __F.querySelectorAll('input,select')){ if(!e.name||e.type=='submit'||e.type=='button')continue; fd.append(e.name,e.value);} return fd;};
window.__parse=(x0)=>{const x=x0.replace(/\]\]><!\[CDATA\[/g,''); const i=x.search(/<tbody id="[^"]*j_idt42_data"/); if(i<0) return null; let j=x.indexOf('</tbody>',i); if(j<0) j=x.indexOf('</table>',i); if(j<0) j=x.length; const d=new DOMParser().parseFromString('<table>'+x.slice(i,j)+'</tbody></table>','text/html');
 return [...d.querySelectorAll('tr')].filter(tr=>tr.cells.length>=6).map(tr=>{const c=[...tr.cells].map(td=>td.textContent.trim().replace(/\s+/g,' ')); const inp=tr.querySelector('input.pe_detail'); const id=inp&&((inp.getAttribute('onclick')||'').match(/'identifiant':'(\d+)'/)||[])[1]; return {nom:c[0],race:c[1],annee:c[2],pere:c[3],mere:c[4],pm:c[5],id,btn:inp&&inp.name};});};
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
[__P, __url.slice(0,60)]
