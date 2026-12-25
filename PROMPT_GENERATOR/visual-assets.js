(() => {
 "use strict";
 const DB_NAME="aex-production-assets",STORE="assets",VERSION=1;
 const $=id=>document.getElementById(id);
 let db=null,records=[],urls=[],manifest=null;
 const roles=["Character reference","Scene keyframe","Style reference","Prop reference","Location reference","Storyboard","Final output","Other"];
 const reviews=["PENDING","APPROVED","NEEDS_REVISION","REJECTED"];
 const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
 function open(){return new Promise((resolve,reject)=>{const req=indexedDB.open(DB_NAME,VERSION);req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error);});}
 function all(){return new Promise((resolve,reject)=>{const req=db.transaction(STORE).objectStore(STORE).getAll();req.onsuccess=()=>resolve(req.result||[]);req.onerror=()=>reject(req.error);});}
 function put(record){return new Promise((resolve,reject)=>{const tx=db.transaction(STORE,"readwrite");tx.objectStore(STORE).put(record);tx.oncomplete=resolve;tx.onerror=()=>reject(tx.error);tx.onabort=()=>reject(tx.error);});}
 function hash(blob){if(!crypto?.subtle)return Promise.resolve(null);return blob.arrayBuffer().then(b=>crypto.subtle.digest("SHA-256",b)).then(buf=>[...new Uint8Array(buf)].map(x=>x.toString(16).padStart(2,"0")).join(""));}
 function select(label,values,current){return '<label>'+label+'<select>'+values.map(v=>'<option'+(v===current?' selected':'')+'>'+esc(v)+'</option>').join("")+'</select></label>';}
 function render(){
  urls.forEach(u=>URL.revokeObjectURL(u));urls=[];
  const root=$("v11-list");root.replaceChildren();
  if(!records.length){const p=document.createElement("p");p.className="empty-state";p.textContent="No media assets found in the existing local register.";root.append(p);return;}
  records.forEach(record=>{
   const row=document.createElement("article");row.className="v11-record";
   const preview=document.createElement("div");preview.className="v11-preview";
   const url=URL.createObjectURL(record.blob);urls.push(url);
   if(record.mime?.startsWith("image/")){const img=document.createElement("img");img.src=url;img.alt=record.name;preview.append(img);}
   else if(record.mime?.startsWith("video/")){const v=document.createElement("video");v.src=url;v.controls=true;v.preload="metadata";preview.append(v);}
   else preview.textContent="Preview unavailable";
   const body=document.createElement("div");
   const meta=record.v11||{};
   body.innerHTML='<strong></strong><p class="v11-hash"></p><div class="v11-fields"><label>Reference role<select data-field="role"></select></label><label>Character / subject ID<input data-field="subject" placeholder="e.g. milo-main"></label><label>Scene ID<input data-field="scene" placeholder="e.g. SCENE-01"></label><label>Human review<select data-field="review"></select></label><label>Reference version<input data-field="version" placeholder="e.g. v1"></label><label>Source note<input data-field="note" placeholder="Origin / intended use"></label></div><div class="v11-record-actions"><button type="button" class="secondary v11-save">Save binding</button><span class="v11-tag"></span></div>';
   body.querySelector("strong").textContent=record.name+" · "+record.mime+" · "+record.bytes+" bytes";
   body.querySelector(".v11-hash").textContent="SHA-256: "+(meta.sha256||"Not calculated");
   const role=body.querySelector('[data-field="role"]');roles.forEach(x=>{const o=document.createElement("option");o.value=x;o.textContent=x;role.append(o);});role.value=meta.role||"Other";
   const review=body.querySelector('[data-field="review"]');reviews.forEach(x=>{const o=document.createElement("option");o.value=x;o.textContent=x;review.append(o);});review.value=meta.review||"PENDING";
   for(const key of ["subject","scene","version","note"])body.querySelector('[data-field="'+key+'"]').value=meta[key]||"";
   body.querySelector(".v11-tag").textContent=meta.review||"UNREVIEWED";
   body.querySelector(".v11-save").addEventListener("click",async()=>{
    const val=k=>body.querySelector('[data-field="'+k+'"]').value.trim();
    const next={role:role.value,subject:val("subject"),scene:val("scene"),review:review.value,version:val("version"),note:val("note"),updatedAt:new Date().toISOString()};
    next.sha256=meta.sha256||await hash(record.blob);
    record.v11=next;
    await put(record);
    record.v11=next;body.querySelector(".v11-hash").textContent="SHA-256: "+(next.sha256||"Unavailable");
    body.querySelector(".v11-tag").textContent=next.review;
    $("v11-summary").textContent="Saved non-destructive metadata binding for "+record.name+". Original media bytes were not changed.";
   });
   row.append(preview,body);root.append(row);
  });
 }
 async function scan(){
  $("v11-status").textContent="SCANNING";
  try{
   if(!db)db=await open();
   records=await all();render();
   const bound=records.filter(r=>r.v11?.subject||r.v11?.scene).length;
   const approved=records.filter(r=>r.v11?.review==="APPROVED").length;
   manifest={schema:"AEX-VISUAL-REFERENCE-MANIFEST-V11",generatedAt:new Date().toISOString(),binaryFilesIncluded:false,summary:{total:records.length,bound,approved},assets:records.map(r=>({id:r.id,name:r.name,mime:r.mime,bytes:r.bytes,scene:r.scene,role:r.role,review:r.review,createdAt:r.createdAt,reference:r.v11||null}))};
   $("v11-status").textContent="SCAN COMPLETE";$("v11-status").className="status gate-ready";
   $("v11-count").textContent=records.length+" assets · "+bound+" bound · "+approved+" approved";
   $("v11-summary").textContent="Local asset inventory scanned. "+(records.length-bound)+" assets have no subject or scene binding. Approval remains a manual review record.";
   $("v11-export").disabled=false;
  }catch(e){$("v11-status").textContent="UNAVAILABLE";$("v11-summary").textContent="Could not read the existing local asset register: "+e.message;}
 }
 $("v11-refresh").addEventListener("click",scan);
 $("v11-export").addEventListener("click",()=>{
  if(!manifest)return;
  const blob=new Blob([JSON.stringify(manifest,null,2)],{type:"application/json"}),url=URL.createObjectURL(blob),a=document.createElement("a");
  a.href=url;a.download="AEX-visual-reference-manifest-v11.json";document.body.append(a);a.click();a.remove();URL.revokeObjectURL(url);
 });
 window.AEXVisualAssetsTest=Object.freeze({scan:async()=>{if(!db)db=await open();records=await all();return {total:records.length,bound:records.filter(r=>r.v11?.subject||r.v11?.scene).length,approved:records.filter(r=>r.v11?.review==="APPROVED").length};}});
 open().then(d=>{db=d;scan();}).catch(e=>{$("v11-status").textContent="UNAVAILABLE";$("v11-summary").textContent=e.message;});
})();