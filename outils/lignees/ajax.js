window.__ajax=async(form,source,render,extra)=>{const fd=new URLSearchParams(); for(const e of form.querySelectorAll('input,select,textarea')){ if(!e.name||e.type=='submit'||e.type=='button')continue; fd.append(e.name,e.value);}
 for(const [k,v] of Object.entries(extra||{})) fd.set(k,v);
 fd.set('javax.faces.partial.ajax','true'); fd.set('javax.faces.source',source); fd.set('javax.faces.partial.execute','@all'); fd.set('javax.faces.partial.render',render); fd.set(source,source);
 const url='/chevaux/'+form.querySelector('[name="javax.faces.encodedURL"]').value;
 const r=await fetch(url,{method:'POST',body:fd,headers:{'Content-Type':'application/x-www-form-urlencoded; charset=UTF-8','Faces-Request':'partial/ajax','X-Requested-With':'XMLHttpRequest'},credentials:'include'}); return await r.text();};
