window.__P=document.querySelector('form[id$=":form"][id*="equides"]').id;
window.__F=document.getElementById(window.__P);
window.__url="/chevaux/recherche-chevaux?portletInfo=/__rsPE-Esirema-Portlets0x2portlet0x1equides!65763cdf-af24-43e4-98a5-2930ff2d85f1/__ri0x3pages0x3chevaux0x3equideList0x2jsf&__jpfbJSFTARGET=%2Fpages%2Fchevaux%2FequideList.xhtml&javax.portlet.faces.InProtocolResourceLink=true";
window.__FICHE="/chevaux/recherche-chevaux?portletInfo=/__pmPE-Esirema-Portlets0x2portlet0x1equides!65763cdf-af24-43e4-98a5-2930ff2d85f1_view/__wsPE-Esirema-Portlets0x2portlet0x1equides!65763cdf-af24-43e4-98a5-2930ff2d85f1_normal/__rpPE-Esirema-Portlets0x2portlet0x1equides!65763cdf-af24-43e4-98a5-2930ff2d85f1___jpfbJSFTARGET/view0xc3A0xc2Fpages0xc2Fchevaux0xc2Fequide0x2xhtml&";
window.__base=()=>{const fd=new URLSearchParams(); for(const e of __F.querySelectorAll('input,select')){ if(!e.name||e.type=='submit'||e.type=='button')continue; fd.append(e.name,e.value);} return fd;};
window.__parse=(x0)=>{const x=x0.replace(/\]\]><!\[CDATA\[/g,''); const i=x.search(/<tbody id="[^"]*j_idt42_data"/); if(i<0) return null; let j=x.indexOf('</tbody>',i); if(j<0) j=x.indexOf('</table>',i); if(j<0) j=x.length; const d=new DOMParser().parseFromString('<table>'+x.slice(i,j)+'</tbody></table>','text/html');
 return [...d.querySelectorAll('tr')].filter(tr=>tr.cells.length>=6).map(tr=>{const c=[...tr.cells].map(td=>td.textContent.trim().replace(/\s+/g,' ')); const inp=tr.querySelector('input.pe_detail'); const id=inp&&((inp.getAttribute('onclick')||'').match(/'identifiant':'(\d+)'/)||[])[1]; return {nom:c[0],race:c[1],annee:c[2],pere:c[3],mere:c[4],pm:c[5],id,btn:inp&&inp.name};});};
window.__search=async(nom,race,type,du,au)=>{const P=__P; const fd=__base(); fd.set(P+':j_idt14',nom);
 const sel=(n,t)=>{const s=__F.querySelector('[name="'+P+n+'"]'); const o=[...s.options].find(o=>o.text.trim()==t); return o?o.value:'';};
 fd.set(P+':j_idt18_input',race?sel(':j_idt18_input',race):''); fd.set(P+':j_idt32_input',type?sel(':j_idt32_input',type):''); fd.set(P+':j_idt24_input',du||''); fd.set(P+':j_idt26_input',au||'');
 fd.set('javax.faces.partial.ajax','true'); fd.set('javax.faces.source',P+':j_idt39'); fd.set('javax.faces.partial.execute','@all'); fd.set('javax.faces.partial.render',P+':idDetailPanel'); fd.set(P+':j_idt39',P+':j_idt39');
 const r=await fetch(__url,{method:'POST',body:fd,headers:{'Content-Type':'application/x-www-form-urlencoded; charset=UTF-8','Faces-Request':'partial/ajax','X-Requested-With':'XMLHttpRequest'},credentials:'include'});
 window.__lastX=await r.text(); return __parse(__lastX);};
window.__s=async(...a)=>{ for(let k=0;k<2;k++){ const r=await Promise.race([__search(...a).catch(()=>null), new Promise(res=>setTimeout(()=>res('T'),20000))]); if(r!=='T'&&r!==null) return r; } return [];};
window.__openFiche=async(row)=>{const fd=__base(); fd.set(row.btn,row.btn); fd.set('identifiant',row.id); fd.set('viewId','/pages/chevaux/equideList.xhtml');
 await fetch(__F.action,{method:'POST',body:fd,credentials:'include',redirect:'manual'});
 const x=await (await fetch(__FICHE,{credentials:'include'})).text(); window.__ficheX=x; return x;};
window.__ident=(x)=>{const d=new DOMParser().parseFromString(x,'text/html'); d.querySelectorAll('script').forEach(s=>s.remove()); const t=d.body.textContent.replace(/\s+/g,' ');
 const g=(re)=>{const m=t.match(re);return m?(m[1]||'').trim():''};
 return {nom:g(/Nom : (.+?) \([MF]\)/), sexe:g(/Nom : .+? \(([MF])\)/), race:g(/Race : (.+?)(?:% sang|Naissance)/), sang:g(/% sang Arab : ([\d,]+)/), naiss:g(/Naissance : (\d{4})/), robe:g(/Robe : (.+?) ?Propri/), prop:g(/Propri.taire : (.*?) ?Naisseur/), naisseur:g(/Naisseur : (.*?) ?(?:Nouvelle|Produits|Saillies|$)/), par:g(/(Par .+?) ?Robe :/)};};
window.__norm=s=>(s||'').toUpperCase().replace(/\s+/g,' ').trim();
window.__run=async(year)=>{window.__busy=true;
 for(const k of __L){ if(window.__busy==='stop')break; if(__R[k]&&__R[k].st!=='err') continue;
  const [nm,r]=k.split('|'); const race=r==='A'?'ARABE-BARBE':'BARBE';
  try{
   let rows=await __s(nm,race,'','01/01/'+year,'31/12/'+year);
   if(!/partial-response/.test(window.__lastX||'')){window.__busy='session';return;}
   let m=rows.filter(x=>__norm(x.nom)===nm);
   let mode='an';
   if(!m.length){ rows=await __s(nm,race,'','',''); m=rows.filter(x=>__norm(x.nom)===nm); mode='tous'; }
   const out={st: m.length===1?'ok':m.length?'multi':'none', mode, rows:(m.length?m:rows).slice(0,15).map(({btn,...x})=>x)};
   if(m.length===1){ const f=__ident(await __openFiche(m[0])); out.f=f; }
   __R[k]=out;
  }catch(e){ __R[k]={st:'err',e:String(e)}; }
 }
 if(window.__busy===true)window.__busy=false;};
window.__N=s=>(s||'').toUpperCase().replace(/"/g,'').replace(/ - /g,'-').replace(/ -/g,'-').replace(/- /g,'-').replace(/\s+/g,' ').trim();
window.__SP=s=>{s=(s||'').trim().replace(/\s*\([\d.,]+\s*%\)\s*$/,'');return __N(s.replace(/\s+(ARABE-BARBE|ARBE|BARBE|AR|PSA|PS|AA|SF|TF|R\.N\.C|CSM|ANGLO-ARABE|PUR SANG ARABE)$/,''))};
window.__PP=s=>{s=__N(s);const re=/^(MR|MME|MLLE|DR|DRV|ELVER|M\.)\s+/;while(re.test(s))s=s.replace(re,'');s=s.replace(/^(HN|GR)\s+/,'');return s==='HN'?'HARAS ET JUMENTERIE DE MEKNES':s==='GR'?'GARDE ROYALE':s};
window.__HS=s=>{if(!s)return '---';let x=5381;for(const c of s)x=(x*33+c.charCodeAt(0))%4294967296;return (x%46656).toString(36).toUpperCase().padStart(3,'0')};
window.__load=(key)=>{const P=localStorage.getItem(key);window.__HH={};window.__L=P.split('§').map(r=>{const [n,c]=r.split('~');const b=n.endsWith('*');const nm=b?n.slice(0,-1):n;const k=nm+'|'+(b?'B':'A');__HH[k]=c;return k});return __L.length};
window.__diff=(from,to)=>{const out=[];let same=0;
 __L.slice(from||0,to||__L.length).forEach((k,i0)=>{const i=i0+(from||0);const r=__R[k];if(!r)return;
  if(r.st!=='ok'){out.push([i,r.st,(r.rows||[]).slice(0,4).map(x=>[x.nom,x.race,x.annee,x.pere,x.mere].join('~')).join('§')].join('|'));return}
  const x=r.rows[0],f=r.f||{};const h=__HH[k];
  const parts=[__SP(x.pere),__SP(x.mere),__SP(x.pm),__PP(f.naisseur)];
  let bad=!!(f.nom&&__N(f.nom)!==__N(x.nom));
  parts.forEach((p,j)=>{if(p&&__HS(p)!==h.substr(j*3,3))bad=true});
  if(f.sexe&&h[12]&&h[12]!=='-'&&f.sexe!==h[12])bad=true;
  if(!bad){same++;return}
  out.push([i,f.nom&&__N(f.nom)!==__N(x.nom)?f.nom:'',x.id,x.pere,x.mere,x.pm,f.naisseur,f.sexe,(f.sang||'')].join('|'));});
 return 'same='+same+'\n'+out.join('\n');};
'ok'
