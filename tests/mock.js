/* Base simulée pour tester la page du registre hors de claude.ai (Playwright).
   window.__DATA = {collection: {id: doc}} (voir mkdata.py). Lecture onSnapshot + écritures en mémoire. */
(function(){const D=window.__DATA;
function coll(n){D[n]=D[n]||{};return{onSnapshot(cb){setTimeout(()=>cb({docChanges:()=>Object.entries(D[n]).map(([id,d])=>({type:'added',doc:{id,data:()=>d}}))}),10);return()=>{}},
 doc(id){return{get:async()=>({exists:!!D[n][id],data:()=>D[n][id]}),set:async d=>{D[n][id]=d},update:async d=>{D[n][id]=Object.assign(D[n][id]||{},d)},delete:async()=>{delete D[n][id]}}}}}
window.claude={use:async x=>x==='db'?{collection:coll}:x==='user'?{can:async()=>true}:null};})();
