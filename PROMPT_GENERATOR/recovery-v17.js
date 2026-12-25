(() => {
"use strict";
const $=id=>document.getElementById(id);
const VAULT="aex-recovery-vault-v17",DB_VERSION=1,MAX_ARCHIVE=500*1024*1024,MAX_ENTRIES=10000,MAX_PATH=1024;
let selected=null,preview=null,verifiedEntries=null;
const u16=(b,o)=>b[o]|b[o+1]<<8,u32=(b,o)=>(b[o]|b[o+1]<<8|b[o+2]<<16|b[o+3]<<24)>>>0;
const hex=b=>[...b].map(x=>x.toString(16).padStart(2,"0")).join("");
const digest=async b=>{if(!crypto.subtle)throw Error("Web Crypto SHA-256 is required for recovery.");return hex(new Uint8Array(await crypto.subtle.digest("SHA-256",b)));};
function crc32(b){let c=0xffffffff;for(const x of b){c^=x;for(let k=0;k<8;k++)c=(c&1)?(0xedb88320^(c>>>1)):(c>>>1);}return(c^0xffffffff)>>>0;}
function safePath(p){if(!p||p.length>MAX_PATH||p.startsWith("/")||p.includes("\\")||p.split("/").some(x=>x===".."||x==="."||x===""))throw Error("Unsafe or unsupported archive path: "+p);return p;}
async function parseArchive(bytes){
 if(bytes.length>MAX_ARCHIVE)throw Error("Archive exceeds the 500 MB V17 safety limit.");
 let end=-1;for(let i=bytes.length-22;i>=Math.max(0,bytes.length-65557);i--)if(u32(bytes,i)===0x06054b50){end=i;break;}
 if(end<0)throw Error("ZIP end record is missing.");
 if(u16(bytes,end+4)!==0||u16(bytes,end+6)!==0||u16(bytes,end+8)!==u16(bytes,end+10))throw Error("Multi-disk ZIP archives are unsupported.");
 const count=u16(bytes,end+10),size=u32(bytes,end+12),offset=u32(bytes,end+16);
 if(count>MAX_ENTRIES||offset+size!==end)throw Error("ZIP directory bounds or entry count are invalid.");
 const decoder=new TextDecoder("utf-8",{fatal:true}),entries=[],seen=new Set();let p=offset,manifestBytes=null;
 for(let i=0;i<count;i++){
  if(u32(bytes,p)!==0x02014b50)throw Error("Invalid central directory entry.");
  const flags=u16(bytes,p+8),method=u16(bytes,p+10),crc=u32(bytes,p+16),compressed=u32(bytes,p+20),length=u32(bytes,p+24),nl=u16(bytes,p+28),el=u16(bytes,p+30),cl=u16(bytes,p+32),disk=u16(bytes,p+34),local=u32(bytes,p+42);
  if((flags&1)||(flags&8)||method!==0||compressed!==length||disk!==0)throw Error("Encrypted, streamed, compressed, or multi-disk ZIP entries are unsupported.");
  const name= safePath(decoder.decode(bytes.slice(p+46,p+46+nl)));if(seen.has(name))throw Error("Duplicate archive path: "+name);seen.add(name);
  if(u32(bytes,local)!==0x04034b50)throw Error("Invalid local ZIP header: "+name);
  const lf=u16(bytes,local+6),lm=u16(bytes,local+8),ln=u16(bytes,local+26),le=u16(bytes,local+28);
  if((lf&1)||(lf&8)||lm!==0||decoder.decode(bytes.slice(local+30,local+30+ln))!==name)throw Error("Local header mismatch: "+name);
  const start=local+30+ln+le,data=bytes.slice(start,start+length);
  if(data.length!==length||crc32(data)!==crc||u32(bytes,local+14)!==crc||u32(bytes,local+18)!==length||u32(bytes,local+22)!==length)throw Error("CRC-32 or byte-size check failed: "+name);
  entries.push({name,bytes:data,crc32:crc,size:length});if(name.endsWith("/ARCHIVE-MANIFEST.json"))manifestBytes=data;
  p+=46+nl+el+cl;
 }
 if(p!==offset+size||!manifestBytes)throw Error("Archive manifest or central directory is incomplete.");
 const manifest=JSON.parse(decoder.decode(manifestBytes));
 if(manifest.schema!=="AEX-DELIVERY-ARCHIVE-V16"||!Array.isArray(manifest.entries)||!Array.isArray(manifest.media))throw Error("Unsupported AEX archive schema.");
 const prefix=entries.find(x=>x.name.endsWith("/ARCHIVE-MANIFEST.json")).name.replace(/ARCHIVE-MANIFEST\\.json$/,"");
 for(const item of manifest.entries){const path=safePath(item.path),entry=entries.find(x=>x.name===prefix+path);if(!entry||entry.size!==item.bytes||await digest(entry.bytes)!==item.sha256)throw Error("Manifest SHA-256 verification failed: "+path);}
 const required=["project/prompts.json","project/workflow.json","project/generation-queue.json","project/orchestrator-events.json","project/quality-gate.json","project/asset-metadata.json"];
 for(const path of required)if(!entries.some(x=>x.name===prefix+path))throw Error("Required project record is missing: "+path);
 const metadata=JSON.parse(decoder.decode(entries.find(x=>x.name===prefix+"project/asset-metadata.json").bytes));
 if(!Array.isArray(metadata))throw Error("Asset metadata is invalid.");
 for(const asset of metadata){if(!asset.path||!entries.some(x=>x.name===prefix+safePath(asset.path)))throw Error("Media file is missing for asset: "+String(asset.id));}
 return {manifest,prefix,entries,mediaCount:metadata.length};
}
function openVault(){return new Promise((resolve,reject)=>{const r=indexedDB.open(VAULT,DB_VERSION);r.onupgradeneeded=()=>{const d=r.result;if(!d.objectStoreNames.contains("sessions"))d.createObjectStore("sessions",{keyPath:"id"});if(!d.objectStoreNames.contains("entries"))d.createObjectStore("entries",{keyPath:"id"});};r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error);});}
function currentInventory(){let workflow=null,queue=null;try{workflow=JSON.parse(localStorage.getItem("aex-production-workflow-v3")||"null");}catch(_){}try{queue=JSON.parse(localStorage.getItem("aex-generation-queue-v14")||"null");}catch(_){}return {workflow:!!workflow,queue:Array.isArray(queue)?queue.length:0,activeWorkflowKey:"aex-production-workflow-v3",activeQueueKey:"aex-generation-queue-v14"};}
function showPreview(info){const inv=currentInventory(),total=info.entries.reduce((n,e)=>n+e.size,0);preview={archiveId:info.manifest.archiveId,projectName:info.manifest.projectName,createdAt:info.manifest.createdAt,entries:info.entries.length,media:info.mediaCount,totalBytes:total};$("v17-status").textContent="ARCHIVE VERIFIED";$("v17-summary").textContent="Verified "+preview.entries+" entries · "+preview.media+" media records · "+(total/1048576).toFixed(2)+" MB. Project: "+preview.projectName+".";const rows=[["Archive",preview.archiveId],["Created",preview.createdAt],["Current browser workflow",inv.workflow?"Present":"Not found"],["Current generation tasks",String(inv.queue)],["Conflict policy","No active keys or Asset Register records will be replaced."],["Restore destination", "Separate IndexedDB recovery vault: "+VAULT]];$("v17-preview").replaceChildren();rows.forEach(([k,v])=>{const row=document.createElement("div");row.className="v17-row";const a=document.createElement("strong"),b=document.createElement("span");a.textContent=k;b.textContent=v;row.append(a,b);$("v17-preview").append(row);});$("v17-apply").disabled=false;$("v17-apply").textContent="Apply to isolated recovery vault";}
async function verify(){const b=$("v17-verify");b.disabled=true;$("v17-apply").disabled=true;$("v17-status").textContent="VERIFYING";try{if(!selected)throw Error("Select a ZIP archive first.");verifiedEntries=await parseArchive(new Uint8Array(await selected.arrayBuffer()));showPreview(verifiedEntries);}catch(e){preview=null;verifiedEntries=null;$("v17-status").textContent="VERIFICATION FAILED";$("v17-summary").textContent=e.message;$("v17-preview").replaceChildren();}finally{b.disabled=!selected;}}
async function apply(){const b=$("v17-apply");b.disabled=true;try{if(!preview||!verifiedEntries)throw Error("Verify the archive and review its preview first.");const id="recovery-"+crypto.randomUUID(),db=await openVault();await new Promise((resolve,reject)=>{const tx=db.transaction(["sessions","entries"],"readwrite"),sessions=tx.objectStore("sessions"),entries=tx.objectStore("entries");sessions.add({id,schema:"AEX-RECOVERY-V17",projectName:preview.projectName,archiveId:preview.archiveId,createdAt:new Date().toISOString(),archiveCreatedAt:preview.createdAt,entryCount:preview.entries,mediaCount:preview.media,bytes:preview.totalBytes,verified:true,isolated:true});for(const entry of verifiedEntries.entries)entries.add({id:id+"::"+entry.name,sessionId:id,path:entry.name,bytes:entry.bytes,crc32:entry.crc32,size:entry.size});tx.oncomplete=resolve;tx.onerror=()=>reject(tx.error);tx.onabort=()=>reject(tx.error||Error("Recovery transaction aborted."));});db.close();$("v17-status").textContent="RECOVERY STORED";$("v17-summary").textContent="Recovery snapshot "+id+" stored in the isolated vault. "+preview.entries+" entries were committed atomically; active workflow, queue, and Asset Register were not changed.";$("v17-apply").textContent="Recovery stored";$("v17-apply").disabled=true;}catch(e){$("v17-status").textContent="RESTORE FAILED";$("v17-summary").textContent=e.message;b.disabled=false;}}
$("v17-file").addEventListener("change",e=>{selected=e.target.files?.[0]||null;preview=null;verifiedEntries=null;$("v17-verify").disabled=!selected;$("v17-apply").disabled=true;$("v17-status").textContent="NOT VERIFIED";$("v17-summary").textContent=selected?"Selected "+selected.name+". Verify before previewing or restoring.":"Select a V16 archive ZIP.";$("v17-preview").replaceChildren();});
$("v17-verify").addEventListener("click",verify);$("v17-apply").addEventListener("click",apply);
window.AEXRecoveryV17Test=Object.freeze({parseArchive,crc32,safePath});
})();
