(() => {
  "use strict";
  const $=id=>document.getElementById(id);
  const DB="aex-production-assets",STORE="assets",WORKFLOW_KEY="aex-production-workflow-v3",GATE_KEY="aex-quality-gate-v6";
  const outputs=["direction","story","characterPrompt","imagePrompts","scenes","modelNotes","qc"];
  let latest=null;
  const say=(id,t)=>$(id).textContent=t;
  const readWorkflow=()=>{try{return JSON.parse(localStorage.getItem(WORKFLOW_KEY)||"null");}catch(_){return null;}};
  const readAssets=()=>new Promise((resolve,reject)=>{
    const req=indexedDB.open(DB,1);
    req.onerror=()=>reject(req.error);
    req.onsuccess=()=>{const db=req.result;if(!db.objectStoreNames.contains(STORE)){resolve([]);db.close();return;}const q=db.transaction(STORE,"readonly").objectStore(STORE).getAll();q.onsuccess=()=>{resolve(q.result||[]);db.close();};q.onerror=()=>{reject(q.error);db.close();};};
  });
  const outputSnapshot=()=>Object.fromEntries(outputs.map(id=>[id,$(id)?.innerText?.trim()||""]));
  const stableSnapshot=(workflow,assets)=>JSON.stringify({
    projectName:$("projectName")?.value?.trim()||workflow?.projectName||"AEX Video Project",
    outputs:outputSnapshot(),
    workflow:workflow?{projectName:workflow.projectName,current:workflow.current,stages:workflow.stages}:null,
    assets:assets.map(a=>({id:a.id,name:a.name,mime:a.mime,bytes:a.bytes,scene:a.scene,role:a.role,review:a.review,notes:a.notes,createdAt:a.createdAt})).sort((a,b)=>String(a.id).localeCompare(String(b.id)))
  });
  async function fingerprint(snapshot){
    const bytes=new TextEncoder().encode(snapshot);
    if(crypto.subtle){const hash=await crypto.subtle.digest("SHA-256",bytes);return [...new Uint8Array(hash)].map(b=>b.toString(16).padStart(2,"0")).join("");}
    let h=2166136261;for(const b of bytes){h^=b;h=Math.imul(h,16777619);}return "fnv-"+(h>>>0).toString(16);
  }
  function add(checks,name,pass,detail,severity="BLOCKER"){checks.push({name,pass,detail,severity});}
  function render(report){
    $("gate-results").innerHTML="";
    report.checks.forEach(c=>{
      const row=document.createElement("div");row.className="gate-check "+(c.pass?"pass":c.severity==="WARNING"?"warning":"fail");
      const mark=document.createElement("span");mark.className="gate-mark";mark.textContent=c.pass?"PASS":c.severity==="WARNING"?"WARN":"FAIL";
      const content=document.createElement("div");content.className="gate-check-content";
      const title=document.createElement("strong");title.textContent=c.name;
      const detail=document.createElement("p");detail.textContent=c.detail;
      content.append(title,detail);row.append(mark,content);$("gate-results").appendChild(row);
    });
    const blockers=report.checks.filter(c=>!c.pass&&c.severity==="BLOCKER").length;
    const warnings=report.checks.filter(c=>!c.pass&&c.severity==="WARNING").length;
    say("gate-status",report.passed?"READY FOR PACKAGE":"BLOCKED");
    $("gate-status").className="status "+(report.passed?"gate-ready":"gate-blocked");
    say("gate-timestamp",new Date(report.checkedAt).toLocaleString());
    say("gate-summary",report.passed?"All mandatory recorded checks passed. "+warnings+" warning(s) remain; complete external visual and technical review.":blockers+" blocking issue(s) and "+warnings+" warning(s) found. Resolve blockers and rerun the gate.");
    $("gate-export").disabled=false;
  }
  async function run(){
    $("gate-run").disabled=true;say("gate-summary","Assessing current project data…");
    try{
      const workflow=readWorkflow(),assets=await readAssets(),checks=[];
      const project=$("projectName")?.value?.trim()||workflow?.projectName||"AEX Video Project";
      const out=outputSnapshot();
      const promptMissing=outputs.filter(id=>!out[id]);
      add(checks,"Prompt package completeness",promptMissing.length===0,promptMissing.length?"Missing or empty sections: "+promptMissing.join(", "):"All seven prompt output sections contain text.");
      add(checks,"Workflow data available",!!workflow&&Array.isArray(workflow.stages)&&workflow.stages.length===7,workflow?"Workflow schema found with "+(workflow.stages?.length||0)+" stage records.":"No valid local workflow record was found.");
      if(workflow&&Array.isArray(workflow.stages)){
        const unapproved=workflow.stages.filter(s=>s.status!=="APPROVED");
        add(checks,"All production stages approved",unapproved.length===0,unapproved.length?"Not approved: "+unapproved.map(s=>s.name+" ("+s.status+")").join("; "):"All seven workflow stages are manually marked APPROVED.");
      }else add(checks,"All production stages approved",false,"Workflow approvals cannot be verified without a valid workflow record.");
      add(checks,"Registered media assets",assets.length>0,assets.length?assets.length+" media file(s) registered in this browser.":"No media assets are registered. Add the generated scene media before final delivery.");
      const notApproved=assets.filter(a=>a.review!=="APPROVED");
      add(checks,"All media assets approved",notApproved.length===0,notApproved.length?"Pending or failed review: "+notApproved.map(a=>a.name+" ("+a.review+")").join("; "):"All registered assets have an APPROVED review status.");
      const unassigned=assets.filter(a=>!a.scene||a.scene==="Unassigned");
      add(checks,"Assets assigned to scenes",unassigned.length===0,unassigned.length?unassigned.length+" asset(s) are unassigned: "+unassigned.map(a=>a.name).join(", "):"Every registered asset has a scene or production-stage assignment.");
      const rejected=assets.filter(a=>a.review==="REJECTED"||a.review==="NEEDS_REVISION");
      add(checks,"No rejected or revision-required assets",rejected.length===0,rejected.length?rejected.map(a=>a.name+" ("+a.review+")").join("; "):"No asset is marked rejected or needing revision.");
      const sceneIds=[...new Set(assets.map(a=>a.scene).filter(s=>/^Scene \d+$/i.test(s)))];
      const missingVideo=sceneIds.filter(scene=>!assets.some(a=>a.scene===scene&&a.mime?.startsWith("video/")));
      add(checks,"Video coverage for assigned scenes",missingVideo.length===0,missingVideo.length?"No video asset found for: "+missingVideo.join(", "):sceneIds.length?"Each scene with registered assets has at least one video asset.":"No numbered scenes have assets assigned.", "WARNING");
      const missingImage=sceneIds.filter(scene=>!assets.some(a=>a.scene===scene&&a.mime?.startsWith("image/")));
      add(checks,"Image coverage for assigned scenes",missingImage.length===0,missingImage.length?"No image asset found for: "+missingImage.join(", "):sceneIds.length?"Each scene with registered assets has at least one image asset.":"No numbered scenes have assets assigned.", "WARNING");
      const charRef=assets.some(a=>a.role==="Character reference"&&a.review==="APPROVED");
      add(checks,"Approved character reference",charRef,charRef?"At least one approved character reference is registered.":"No approved asset has the Character reference role.","WARNING");
      const finalVideo=assets.some(a=>a.scene==="Final Video"&&a.mime?.startsWith("video/")&&a.review==="APPROVED");
      add(checks,"Approved final video",finalVideo,finalVideo?"An approved final video asset is registered.":"No approved video asset is assigned to Final Video.","WARNING");
      const snapshot=stableSnapshot(workflow,assets),finger=await fingerprint(snapshot);
      const blockers=checks.filter(c=>!c.pass&&c.severity==="BLOCKER");
      latest={schema:"AEX-QUALITY-GATE-V6",projectName:project,checkedAt:new Date().toISOString(),fingerprint:finger,passed:blockers.length===0,checks,blockerCount:blockers.length,warningCount:checks.filter(c=>!c.pass&&c.severity==="WARNING").length};
      localStorage.setItem(GATE_KEY,JSON.stringify(latest));
      render(latest);
      say("package-message","Quality gate has been rerun. Build a package only if the current gate is READY.");
    }catch(e){say("gate-summary","Quality gate could not complete: "+e.message);say("gate-status","ERROR");$("gate-status").className="status gate-blocked";}
    finally{$("gate-run").disabled=false;}
  }
  $("gate-run").addEventListener("click",run);
  $("gate-export").addEventListener("click",()=>{
    if(!latest)return;
    const blob=new Blob([JSON.stringify(latest,null,2)],{type:"application/json"}),url=URL.createObjectURL(blob),a=document.createElement("a");
    a.href=url;a.download="AEX-quality-gate-report.json";document.body.appendChild(a);a.click();a.remove();URL.revokeObjectURL(url);
  });
  const saved=(()=>{try{return JSON.parse(localStorage.getItem(GATE_KEY)||"null");}catch(_){return null;}})();
  if(saved&&Array.isArray(saved.checks)){latest=saved;render(saved);say("gate-summary","Previous assessment loaded. Run the gate again after any project change before building a ZIP.");}
})();