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
