(() => {
  "use strict";
  const $=id=>document.getElementById(id);
  const DB_NAME="aex-production-assets", STORE="assets", DB_VERSION=1;
  const MAX_FILE=250*1024*1024;
  const reviews=["PENDING","APPROVED","NEEDS_REVISION","REJECTED"];
  let db=null, urls=[];
  const say=t=>$("asset-message").textContent=t;
  function openDb(){
    return new Promise((resolve,reject)=>{
      const req=indexedDB.open(DB_NAME,DB_VERSION);
      req.onupgradeneeded=()=>{const d=req.result;if(!d.objectStoreNames.contains(STORE)){const s=d.createObjectStore(STORE,{keyPath:"id"});s.createIndex("createdAt","createdAt");}};
      req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error);
    });
  }
  function transaction(mode,fn){
    return new Promise((resolve,reject)=>{
      const tx=db.transaction(STORE,mode),store=tx.objectStore(STORE);
      let result;
      try{result=fn(store);}catch(e){reject(e);return;}
      tx.oncomplete=()=>resolve(result?.result);tx.onerror=()=>reject(tx.error);tx.onabort=()=>reject(tx.error||new Error("Storage transaction aborted"));
    });
  }
  const all=()=>new Promise((resolve,reject)=>{const r=db.transaction(STORE).objectStore(STORE).getAll();r.onsuccess=()=>resolve(r.result||[]);r.onerror=()=>reject(r.error);});
  function esc(s){return String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
  function size(n){if(n<1024*1024)return (n/1024).toFixed(1)+" KB";return (n/1024/1024).toFixed(1)+" MB";}
  async function render(){
    urls.forEach(URL.revokeObjectURL);urls=[];
    const records=(await all()).sort((a,b)=>b.createdAt.localeCompare(a.createdAt));
    $("asset-count").textContent=records.length+" asset"+(records.length===1?"":"s");
    const root=$("asset-list");root.innerHTML="";
    if(!records.length){root.innerHTML="<p class='empty-state'>No assets registered yet.</p>";return;}
    records.forEach(record=>{
      const card=document.createElement("article");card.className="asset-card";
      const media=document.createElement("div");media.className="asset-preview";
      const url=URL.createObjectURL(record.blob);urls.push(url);
      if(record.mime.startsWith("image/")){const img=document.createElement("img");img.src=url;img.alt=record.name;media.appendChild(img);}
      else if(record.mime.startsWith("video/")){const video=document.createElement("video");video.src=url;video.controls=true;video.preload="metadata";media.appendChild(video);}
      else media.textContent="Preview unavailable";
      const body=document.createElement("div");body.className="asset-details";
      body.innerHTML="<div class='asset-card-head'><strong></strong><span class='asset-badge'></span></div><p class='asset-meta'></p><div class='asset-fields'><label>Scene / stage<select class='asset-scene'></select></label><label>Role<select class='asset-role'></select></label><label>Review status<select class='asset-review'></select></label><label>Reviewer notes<textarea class='asset-notes' rows='2'></textarea></label></div><div class='asset-actions'><button type='button' class='secondary asset-download'>Download original</button><button type='button' class='secondary asset-save'>Save review</button><button type='button' class='secondary danger asset-delete'>Delete asset</button></div>";
      body.querySelector("strong").textContent=record.name;
      body.querySelector(".asset-badge").textContent=record.review;
      body.querySelector(".asset-meta").textContent=record.scene+" · "+record.role+" · "+size(record.bytes)+" · "+new Date(record.createdAt).toLocaleString();
      const scene=body.querySelector(".asset-scene");
      ["Unassigned","Scene 01","Scene 02","Scene 03","Scene 04","Scene 05","Scene 06","Scene 07","Scene 08","Character Reference","Final Video"].forEach(v=>{const o=document.createElement("option");o.value=v;o.textContent=v;scene.appendChild(o);});scene.value=record.scene;
      const role=body.querySelector(".asset-role");
      ["Generated image","Generated video","Character reference","Storyboard","Audio","Other"].forEach(v=>{const o=document.createElement("option");o.value=v;o.textContent=v;role.appendChild(o);});role.value=record.role;
      const review=body.querySelector(".asset-review");
      reviews.forEach(v=>{const o=document.createElement("option");o.value=v;o.textContent=v;review.appendChild(o);});review.value=record.review;
      body.querySelector(".asset-notes").value=record.notes||"";
      body.querySelector(".asset-download").addEventListener("click",()=>{const a=document.createElement("a");a.href=url;a.download=record.name;document.body.appendChild(a);a.click();a.remove();});
      body.querySelector(".asset-save").addEventListener("click",async()=>{
        record.scene=scene.value;record.role=role.value;record.review=review.value;record.notes=body.querySelector(".asset-notes").value;
        await transaction("readwrite",s=>s.put(record));say("Review record saved for "+record.name+".");render();
      });
      body.querySelector(".asset-delete").addEventListener("click",async()=>{
        if(!confirm("Delete this locally stored asset? This cannot be undone."))return;
        await transaction("readwrite",s=>s.delete(record.id));say("Deleted "+record.name+" from this browser's asset store.");render();
      });
      card.append(media,body);root.appendChild(card);
    });
  }
  $("asset-files").addEventListener("change",async e=>{
    const files=[...e.target.files||[]];if(!files.length)return;
    let added=0,skipped=0;
    for(const file of files){
      if(!(file.type.startsWith("image/")||file.type.startsWith("video/"))||file.size>MAX_FILE){skipped++;continue;}
      const record={id:crypto.randomUUID(),name:file.name,mime:file.type||"application/octet-stream",bytes:file.size,blob:file,scene:$("asset-scene").value,role:$("asset-role").value,review:"PENDING",notes:"",createdAt:new Date().toISOString()};
      try{await transaction("readwrite",s=>s.put(record));added++;}catch(err){skipped++;say("Storage error: "+err.message);}
    }
    e.target.value="";await render();
    say("Added "+added+" asset(s). "+skipped+" skipped (unsupported type, over 250 MB, or browser storage limit).");
  });
  $("asset-refresh").addEventListener("click",()=>render().then(()=>say("Asset register refreshed." )).catch(e=>say("Refresh failed: "+e.message)));
  $("asset-manifest").addEventListener("click",async()=>{
    const records=await all();
    const manifest={schema:"AEX-ASSET-MANIFEST-V1",exportedAt:new Date().toISOString(),binaryFilesIncluded:false,assets:records.map(({id,name,mime,bytes,scene,role,review,notes,createdAt})=>({id,name,mime,bytes,scene,role,review,notes,createdAt}))};
    const blob=new Blob([JSON.stringify(manifest,null,2)],{type:"application/json"}),url=URL.createObjectURL(blob),a=document.createElement("a");
    a.href=url;a.download="AEX-asset-manifest.json";document.body.appendChild(a);a.click();a.remove();URL.revokeObjectURL(url);
    say("Asset manifest exported. It contains metadata only, not the media files.");
  });
  openDb().then(async d=>{db=d;await render();say("Local asset register ready.");}).catch(e=>say("Asset storage is unavailable in this browser context: "+e.message));
})();