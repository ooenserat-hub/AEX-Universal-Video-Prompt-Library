(() => {
 "use strict";
 const DB="aex-production-assets",STORE="assets",VERSION=1;
 const $=id=>document.getElementById(id);
 let db=null,latest=null;
 const open=()=>new Promise((resolve,reject)=>{const r=indexedDB.open(DB,VERSION);r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error);});
 const all=()=>new Promise((resolve,reject)=>{const r=db.transaction(STORE).objectStore(STORE).getAll();r.onsuccess=()=>resolve(r.result||[]);r.onerror=()=>reject(r.error);});
 const add=(list,level,title,detail)=>list.push({level,title,detail});
 const slug=s=>String(s||"").toLowerCase().trim().replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,"");
 async function audit(){
  if(!db)db=await open();
  const assets=await all(),character=window.AEXCharacterStudioTest?.build?.(),production=window.AEXProductionIntelligenceTest?.build?.();
  const checks=[],sceneCards=production?.sceneCards||[];
  const charId=slug(character?.identity?.name||"");
  const characterRefs=assets.filter(a=>a.v11?.role==="Character reference"&&a.v11?.review==="APPROVED");
  const usableCharacter=characterRefs.filter(a=>!a.v11?.subject||a.v11.subject===charId);
  add(checks,usableCharacter.length?"PASS":"BLOCK","Approved character reference",usableCharacter.length?usableCharacter.length+" approved character reference asset(s) match the current subject or have no subject restriction.":"No approved character reference matches the current Character Bible. Bind an asset to subject ID '"+(charId||"your-subject-id")+"' and approve it.");
  const unbound=assets.filter(a=>!a.v11?.subject&&!a.v11?.scene);
  add(checks,unbound.length?"WARN":"PASS","Unbound media",unbound.length?unbound.length+" asset(s) have neither a subject nor a scene binding.":"All registered media have a subject or scene binding.");
  const notReviewed=assets.filter(a=>!a.v11||!a.v11.review||a.v11.review==="PENDING");
  add(checks,notReviewed.length?"WARN":"PASS","Missing human review",notReviewed.length?notReviewed.length+" asset(s) have no V11 review decision or remain PENDING.":"Every asset has an explicit review decision.");
  const needs=assets.filter(a=>["NEEDS_REVISION","REJECTED"].includes(a.v11?.review));
  add(checks,needs.length?"BLOCK":"PASS","Rejected / revision assets",needs.length?needs.length+" asset(s) are rejected or require revision: "+needs.map(a=>a.name).join(", "):"No rejected or revision-required V11 assets.");
  if(sceneCards.length){
   sceneCards.forEach(scene=>{
    const sid="SCENE-"+String(scene.scene).padStart(2,"0");
    const linked=assets.filter(a=>a.v11?.scene===sid||a.v11?.scene===String(scene.scene)||a.scene==="Scene "+String(scene.scene).padStart(2,"0"));
    const approved=linked.filter(a=>a.v11?.review==="APPROVED"||(!a.v11&&a.review==="APPROVED"));
    const visual=approved.filter(a=>["Scene keyframe","Storyboard","Style reference","Character reference"].includes(a.v11?.role)||["Generated image","Storyboard","Character reference"].includes(a.role));
    add(checks,approved.length?"PASS":"BLOCK","Scene "+String(scene.scene).padStart(2,"0")+" reference coverage",approved.length?approved.length+" approved linked asset(s); "+visual.length+" visual reference asset(s).":"No approved asset linked to "+sid+". Add a scene keyframe or storyboard and approve it.");
   });
  }else add(checks,"WARN","Scene plan unavailable","Generate a prompt package so scene-level dependencies can be audited.");
  const legacy=assets.filter(a=>!a.v11);
  add(checks,legacy.length?"WARN":"PASS","Legacy asset metadata",legacy.length?legacy.length+" asset(s) have not yet been enriched with V11 subject/scene metadata.":"All assets include V11 reference metadata.");
  const blockers=checks.filter(c=>c.level==="BLOCK").length,warnings=checks.filter(c=>c.level==="WARN").length;
  return {schema:"AEX-CONTINUITY-AUDIT-V12",auditedAt:new Date().toISOString(),status:blockers?"BLOCKED":warnings?"REVIEW_REQUIRED":"READY_FOR_HUMAN_REVIEW",project:document.getElementById("projectName")?.value?.trim()||"AEX Video Project",subjectId:charId||null,sceneCount:sceneCards.length,inventory:{total:assets.length,approved:assets.filter(a=>a.v11?.review==="APPROVED"||(!a.v11&&a.review==="APPROVED")).length},summary:{blockers,warnings,passed:checks.filter(c=>c.level==="PASS").length,total:checks.length},checks,limitations:["Metadata-only checks; no pixel, embedding, or frame-level comparison.","An approved state is a human-entered record, not independent proof of correctness.","Scene coverage is inferred from explicit scene IDs or legacy scene labels.","No media files or records are modified by this audit."]};
 }
 function render(report){
  const root=$("v12-results");root.replaceChildren();
  const metrics=document.createElement("div");
  [["Scenes",report.sceneCount],["Assets",report.inventory.total],["Approved",report.inventory.approved],["Blockers",report.summary.blockers],["Warnings",report.summary.warnings]].forEach(([k,v])=>{const s=document.createElement("span");s.className="v12-metric";s.textContent=k+": "+v;metrics.append(s);});
  root.append(metrics);
  const group=document.createElement("section");group.className="v12-group";const h=document.createElement("h3");h.textContent="Readiness checks";group.append(h);
  report.checks.forEach(c=>{const row=document.createElement("div");row.className="v12-check";const state=document.createElement("span");state.className="v12-state "+(c.level==="PASS"?"pass":c.level==="WARN"?"warn":"block");state.textContent=c.level;const detail=document.createElement("div");detail.className="v12-detail";const strong=document.createElement("strong");strong.textContent=c.title;const p=document.createElement("p");p.textContent=c.detail;detail.append(strong,p);row.append(state,detail);group.append(row);});root.append(group);
  const limits=document.createElement("section");limits.className="v12-group";const lh=document.createElement("h3");lh.textContent="Audit limitations";limits.append(lh);report.limitations.forEach(t=>{const p=document.createElement("p");p.textContent="• "+t;limits.append(p);});root.append(limits);
  $("v12-status").textContent=report.status.replaceAll("_"," ");$("v12-status").className="status "+(report.status==="READY_FOR_HUMAN_REVIEW"?"gate-ready":"gate-blocked");
  $("v12-time").textContent=new Date(report.auditedAt).toLocaleString();
  $("v12-summary").textContent=report.summary.blockers+" blockers · "+report.summary.warnings+" warnings · "+report.summary.passed+" passed. "+(report.status==="READY_FOR_HUMAN_REVIEW"?"Metadata checks are complete; human visual approval is still required.":"Resolve blockers and review warnings before production.");
  $("v12-export").disabled=false;
 }
 $("v12-run").addEventListener("click",async()=>{try{$("v12-status").textContent="AUDITING";latest=await audit();render(latest);}catch(e){$("v12-status").textContent="ERROR";$("v12-summary").textContent=e.message;}});
 $("v12-export").addEventListener("click",()=>{if(!latest)return;const b=new Blob([JSON.stringify(latest,null,2)],{type:"application/json"}),u=URL.createObjectURL(b),a=document.createElement("a");a.href=u;a.download="AEX-continuity-audit-v12.json";document.body.append(a);a.click();a.remove();URL.revokeObjectURL(u);});
 window.AEXContinuityMonitorTest=Object.freeze({audit});
})();