(() => {
  "use strict";
  const $=id=>document.getElementById(id);
  const DB_NAME="aex-production-assets",STORE="assets",WORKFLOW_KEY="aex-production-workflow-v3";
  const outputIds=["direction","story","characterPrompt","imagePrompts","scenes","modelNotes","qc"];
  let db=null;
  const say=t=>$("package-message").textContent=t;
  const getDb=()=>new Promise((resolve,reject)=>{
    const req=indexedDB.open(DB_NAME,1);
    req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error);
  });
  const getAssets=()=>new Promise((resolve,reject)=>{
    if(!db){resolve([]);return;}
    const req=db.transaction(STORE,"readonly").objectStore(STORE).getAll();
    req.onsuccess=()=>resolve(req.result||[]);req.onerror=()=>reject(req.error);
  });
  const safeName=s=>String(s||"AEX-Project").normalize("NFKD").replace(/[\u0300-\u036f]/g,"").replace(/[^a-z0-9._-]+/gi,"-").replace(/^-+|-+$/g,"").slice(0,90)||"AEX-Project";
  const enc=s=>new TextEncoder().encode(s);
  const crcTable=(()=>{const t=new Uint32Array(256);for(let n=0;n<256;n++){let c=n;for(let k=0;k<8;k++)c=(c&1)?(0xedb88320^(c>>>1)):(c>>>1);t[n]=c>>>0;}return t;})();
  function crc32(bytes){let c=0xffffffff;for(const b of bytes)c=crcTable[(c^b)&255]^(c>>>8);return (c^0xffffffff)>>>0;}
  function u16(v){return [v&255,(v>>>8)&255];}
  function u32(v){return [v&255,(v>>>8)&255,(v>>>16)&255,(v>>>24)&255];}
  function join(parts){const length=parts.reduce((n,p)=>n+p.length,0);const out=new Uint8Array(length);let offset=0;for(const p of parts){out.set(p,offset);offset+=p.length;}return out;}
  function dosDate(date){const y=Math.max(1980,date.getFullYear());return {time:(date.getHours()<<11)|(date.getMinutes()<<5)|Math.floor(date.getSeconds()/2),date:((y-1980)<<9)|((date.getMonth()+1)<<5)|date.getDate()};}
  async function makeZip(files){
    const local=[],central=[];let offset=0;
    for(const file of files){
      const name=enc(file.path.replace(/\\/g,"/")),data=file.bytes instanceof Uint8Array?file.bytes:new Uint8Array(await file.blob.arrayBuffer());
      if(data.length>0xffffffff||offset>0xffffffff)throw new Error("ZIP32 size limit exceeded; split the project into smaller archives.");
      const crc=crc32(data),stamp=dosDate(new Date(file.date||Date.now()));
      const header=join([new Uint8Array([0x50,0x4b,0x03,0x04]),new Uint8Array(u16(20)),new Uint8Array(u16(0x0800)),new Uint8Array(u16(0)),new Uint8Array(u16(stamp.time)),new Uint8Array(u16(stamp.date)),new Uint8Array(u32(crc)),new Uint8Array(u32(data.length)),new Uint8Array(u32(data.length)),new Uint8Array(u16(name.length)),new Uint8Array(u16(0)),name]);
      local.push(header,data);
      const cdir=join([new Uint8Array([0x50,0x4b,0x01,0x02]),new Uint8Array(u16(20)),new Uint8Array(u16(20)),new Uint8Array(u16(0x0800)),new Uint8Array(u16(0)),new Uint8Array(u16(stamp.time)),new Uint8Array(u16(stamp.date)),new Uint8Array(u32(crc)),new Uint8Array(u32(data.length)),new Uint8Array(u32(data.length)),new Uint8Array(u16(name.length)),new Uint8Array(u16(0)),new Uint8Array(u16(0)),new Uint8Array(u16(0)),new Uint8Array(u16(0)),new Uint8Array(u32(0)),new Uint8Array(u32(offset)),name]);
      central.push(cdir);offset+=header.length+data.length;
    }
    const centralBytes=join(central),localBytes=join(local);
    if(files.length>0xffff||centralBytes.length>0xffffffff)throw new Error("ZIP archive exceeds classic ZIP limits.");
    const end=join([new Uint8Array([0x50,0x4b,0x05,0x06]),new Uint8Array(u16(0)),new Uint8Array(u16(0)),new Uint8Array(u16(files.length)),new Uint8Array(u16(files.length)),new Uint8Array(u32(centralBytes.length)),new Uint8Array(u32(localBytes.length)),new Uint8Array(u16(0))]);
    return new Blob([localBytes,centralBytes,end],{type:"application/zip"});
  }
  async function inventory(){
    const assets=await getAssets();
    const workflow=(()=>{try{return JSON.parse(localStorage.getItem(WORKFLOW_KEY)||"null");}catch(_){return null;}})();
    const count=assets.length,bytes=assets.reduce((n,a)=>n+(a.bytes||0),0);
    $("package-summary").textContent="Registered assets: "+count+" · Media size: "+(bytes/1024/1024).toFixed(1)+" MB · Workflow: "+(workflow?"available":"not found")+".";
    return {assets,workflow};
  }

  const outputSnapshot=()=>Object.fromEntries(outputIds.map(id=>[id,$(id)?.innerText?.trim()||""]));
  const stableSnapshot=(workflow,assets)=>JSON.stringify({
    projectName:$("projectName")?.value?.trim()||workflow?.projectName||"AEX Video Project",
    outputs:outputSnapshot(),
    workflow:workflow?{projectName:workflow.projectName,current:workflow.current,stages:workflow.stages}:null,
    assets:assets.map(a=>({id:a.id,name:a.name,mime:a.mime,bytes:a.bytes,scene:a.scene,role:a.role,review:a.review,notes:a.notes,createdAt:a.createdAt})).sort((a,b)=>String(a.id).localeCompare(String(b.id)))
  });
  async function currentFingerprint(workflow,assets){
    const bytes=new TextEncoder().encode(stableSnapshot(workflow,assets));
    if(crypto.subtle){const hash=await crypto.subtle.digest("SHA-256",bytes);return [...new Uint8Array(hash)].map(b=>b.toString(16).padStart(2,"0")).join("");}
    let h=2166136261;for(const b of bytes){h^=b;h=Math.imul(h,16777619);}return "fnv-"+(h>>>0).toString(16);
  }

  function addText(files,path,text){files.push({path,bytes:enc(text)});}
  async function build(){
    $("package-build").disabled=true;$("package-build").textContent="Building ZIP…";
    try{
      const {assets,workflow}=await inventory(),files=[];
      const gate=(()=>{try{return JSON.parse(localStorage.getItem("aex-quality-gate-v6")||"null");}catch(_){return null;}})();
      if(!gate||gate.schema!=="AEX-QUALITY-GATE-V6"||!gate.passed){throw new Error("Production quality gate is not READY. Run V6 assessment and resolve all blockers before packaging.");}
      const freshFingerprint=await currentFingerprint(workflow,assets);
      if(freshFingerprint!==gate.fingerprint){throw new Error("Project data changed after the last quality assessment. Rerun the quality gate before packaging.");}
      const project=workflow?.projectName||$("projectName")?.value||"AEX Video Project";
      const root=safeName(project);
      const included={prompts:$("package-include-prompts").checked,workflow:$("package-include-workflow").checked,assets:$("package-include-assets").checked};
      const manifest={schema:"AEX-PRODUCTION-PACKAGE-V1",projectName:project,createdAt:new Date().toISOString(),included,counts:{assets:included.assets?assets.length:0,promptSections:0},limitations:["This archive is a file collection, not a certification of quality or rights.","Human review statuses are included as records only; the media has not been independently inspected by this builder.","Only assets registered in this browser's IndexedDB are included."]};
      if(included.prompts){
        for(const id of outputIds){const el=$(id);if(el&&el.innerText.trim()){manifest.counts.promptSections++;addText(files,root+"/prompts/"+id+".txt",el.innerText);}}
        addText(files,root+"/prompts/README.md","# Prompt outputs\\n\\nThese are the current editable prompt outputs from the generator.\\n");
      }
      if(included.workflow&&workflow){
        addText(files,root+"/workflow/workflow.json",JSON.stringify(workflow,null,2));
        const history=workflow.stages.map(s=>({stage:s.name,status:s.status,notes:s.notes,revisionCheckpoints:(s.history||[]).length}));
        addText(files,root+"/workflow/approval-summary.json",JSON.stringify({projectName:project,stages:history},null,2));
      }
      if(included.assets){
        for(const asset of assets){
          const filename=safeName(asset.name);
          const path=root+"/assets/"+safeName(asset.scene||"Unassigned")+"/"+filename;
          files.push({path,blob:asset.blob,date:asset.createdAt});
        }
        const metadata=assets.map(({id,name,mime,bytes,scene,role,review,notes,createdAt})=>({id,name,mime,bytes,scene,role,review,notes,createdAt}));
        addText(files,root+"/assets/asset-manifest.json",JSON.stringify({schema:"AEX-ASSET-MANIFEST-V1",assets:metadata},null,2));
      }
      manifest.counts.files=files.length+1;
      addText(files,root+"/PACKAGE-MANIFEST.json",JSON.stringify(manifest,null,2));
      addText(files,root+"/README.txt","AEX FINAL PRODUCTION PACKAGE\\nProject: "+project+"\\nCreated: "+manifest.createdAt+"\\n\\nReview PACKAGE-MANIFEST.json first. Confirm approvals, inspect all media, verify file playback and technical delivery requirements, and retain a separate backup.\\n");
      const blob=await makeZip(files),url=URL.createObjectURL(blob),a=document.createElement("a");
      a.href=url;a.download=root+"-production-package.zip";document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);
      say("ZIP created successfully: "+files.length+" entries, "+(blob.size/1024/1024).toFixed(2)+" MB. Download initiated.");
    }catch(err){say("Package build failed: "+err.message);}
    finally{$("package-build").disabled=false;$("package-build").textContent="Build and download production ZIP";}
  }
  window.AEXPackageTest=Object.freeze({makeZip,crc32,currentFingerprint:async()=>{const {assets,workflow}=await inventory();return currentFingerprint(workflow,assets);}});
  $("package-build").addEventListener("click",build);
  $("package-refresh").addEventListener("click",()=>inventory().then(()=>say("Project inventory refreshed.")).catch(e=>say("Inventory failed: "+e.message)));
  getDb().then(d=>{db=d;return inventory();}).then(()=>say("Inventory ready. Choose package contents and build the ZIP.")).catch(e=>say("Asset database unavailable: "+e.message));
})();