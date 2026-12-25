(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const STORAGE_KEY = "aex-production-workflow-v3";
  const stages = [
    ["brief","Brief"],["story","Story"],["character","Character"],["images","Scene Images"],
    ["videos","Scene Videos"],["review","Review"],["package","Package"]
  ];
  const fresh = () => ({
    schema:"AEX-WORKFLOW-V3", projectName:"AEX Video Project", current:0, updatedAt:new Date().toISOString(),
    stages:stages.map(([id,name])=>({id,name,status:"NOT_STARTED",content:"",history:[],notes:""}))
  });
  let state = fresh();
  let dirty = false;
  const statuses = ["NOT_STARTED","IN_PROGRESS","REVIEW","APPROVED","REJECTED","BLOCKED"];
  const safe = value => String(value ?? "");
  function persist() {
    state.updatedAt=new Date().toISOString();
    try { localStorage.setItem(STORAGE_KEY,JSON.stringify(state)); }
    catch(e) { message("Could not save locally: "+e.message); }
    dirty=false;
  }
  function message(text) { $("workflow-message").textContent=text; }
  function normalize(data) {
    if(!data || data.schema!=="AEX-WORKFLOW-V3" || !Array.isArray(data.stages) || data.stages.length!==stages.length) throw new Error("Unsupported or invalid AEX workflow JSON.");
    const normalized=fresh();
    normalized.projectName=safe(data.projectName).slice(0,120)||"AEX Video Project";
    normalized.current=Math.max(0,Math.min(stages.length-1,Number(data.current)||0));
    normalized.updatedAt=safe(data.updatedAt)||new Date().toISOString();
    normalized.stages=stages.map(([id,name],i)=>{
      const source=data.stages.find(x=>x && x.id===id) || data.stages[i] || {};
      return {id,name,status:statuses.includes(source.status)?source.status:"NOT_STARTED",content:safe(source.content),history:Array.isArray(source.history)?source.history.slice(-20):[],notes:safe(source.notes)};
    });
    return normalized;
  }
  function render() {
    $("projectName").value=state.projectName;
    $("workflow-steps").innerHTML="";
    state.stages.forEach((stage,i)=>{
      const button=document.createElement("button");
      button.type="button";button.className="workflow-step"+(i===state.current?" active":"");
      button.innerHTML="<span>"+String(i+1).padStart(2,"0")+"</span><span class='step-name'></span><small></small>";
      button.querySelector(".step-name").textContent=stage.name;
      button.querySelector("small").textContent=stage.status;
      button.addEventListener("click",()=>selectStage(i));
      $("workflow-steps").appendChild(button);
    });
    const current=state.stages[state.current];
    $("workflow-stage-title").textContent=current.name;
    $("workflow-stage-status").textContent=current.status;
    $("workflow-output").value=current.content;
    $("workflow-status-report").hidden=true;
  }
  function selectStage(i) {
    saveEditor();state.current=i;persist();render();message("Opened "+state.stages[i].name+".");
  }
  function saveEditor() {
    const stage=state.stages[state.current];
    const next=$("workflow-output").value;
    if(stage.content!==next) { stage.content=next;dirty=true; }
    state.projectName=$("projectName").value.trim().slice(0,120)||"AEX Video Project";
  }
  function setStatus(status, note) {
    saveEditor();
    const stage=state.stages[state.current];
    stage.status=status;
    if(note)stage.notes=note;
    persist();render();message(stage.name+" → "+status+(note?" · "+note:""));
  }
  function report() {
    saveEditor();persist();
    const lines=state.stages.map((s,i)=>(i===state.current?"> ":"  ")+(i+1)+". "+s.name+" — "+s.status);
    $("workflow-status-report").textContent="PROJECT: "+state.projectName+"\\nUPDATED: "+state.updatedAt+"\\n\\n"+lines.join("\\n");
    $("workflow-status-report").hidden=false;
    message("STATUS: "+state.stages[state.current].name+" is "+state.stages[state.current].status+".");
  }
  function next() {
    saveEditor();
    const current=state.stages[state.current];
    if(current.status!=="APPROVED") { persist();message("NEXT blocked: approve this stage before moving forward. Current status: "+current.status+".");return; }
    if(state.current===stages.length-1) {persist();message("All workflow stages are approved. Project package is ready for your final external checks.");return;}
    state.current++;if(state.stages[state.current].status==="NOT_STARTED")state.stages[state.current].status="IN_PROGRESS";
    persist();render();message("Moved to "+state.stages[state.current].name+". Review and approve it manually when ready.");
  }
  function fromPackage() {
    saveEditor();
    const get=id=>$(id)?.innerText||"";
    const packageExists=!!$("result") && !$("result").hidden;
    if(!packageExists) {message("Generate a prompt package first, then import it into the workflow.");return;}
    const values={
      brief:get("direction"),story:get("story"),character:get("characterPrompt"),
      images:get("imagePrompts"),videos:get("scenes"),review:get("qc"),
      package:["MODEL ADAPTATION NOTES",get("modelNotes"),"\\nQC / DELIVERY NOTES",get("qc")].join("\\n")
    };
    state.stages.forEach(stage=>{
      const value=values[stage.id];
      if(value && !stage.content.trim())stage.content=value;
      if(value && stage.status==="NOT_STARTED")stage.status="IN_PROGRESS";
    });
    state.current=0;persist();render();message("Copied the current V2 prompt outputs into matching workflow stages. Review each stage and approve manually.");
  }
  $("workflow-output").addEventListener("input",()=>{saveEditor();persist();});
  $("projectName").addEventListener("change",()=>{saveEditor();persist();});
  $("workflow-next").addEventListener("click",next);
  $("workflow-approve").addEventListener("click",()=>setStatus("APPROVED","Manual approval recorded."));
  $("workflow-revise").addEventListener("click",()=>{ saveEditor(); const stage=state.stages[state.current]; stage.history.push({at:new Date().toISOString(),content:stage.content}); stage.history=stage.history.slice(-20); setStatus("IN_PROGRESS","Revision requested; a revision checkpoint was saved in history."); });
  $("workflow-reject").addEventListener("click",()=>setStatus("REJECTED","Rejected; progression is blocked until revised and re-approved."));
  $("workflow-status").addEventListener("click",report);
  $("workflow-from-package").addEventListener("click",fromPackage);
  $("workflow-export").addEventListener("click",()=>{
    saveEditor();persist();
    const blob=new Blob([JSON.stringify(state,null,2)],{type:"application/json"});
    const url=URL.createObjectURL(blob),a=document.createElement("a");
    a.href=url;a.download=(state.projectName.replace(/[^a-z0-9-_]+/gi,"-").replace(/^-|-$/g,"")||"AEX-project")+".workflow.json";
    document.body.appendChild(a);a.click();a.remove();URL.revokeObjectURL(url);
    message("Project JSON exported. Keep this file as a portable backup.");
  });
  $("workflow-import").addEventListener("click",()=>$("workflow-file").click());
  $("workflow-file").addEventListener("change",async e=>{
    const file=e.target.files?.[0];if(!file)return;
    try {const data=JSON.parse(await file.text());state=normalize(data);persist();render();message("Project imported and resumed successfully.");}
    catch(err){message("Import failed: "+err.message);}
    e.target.value="";
  });
  try {
    const saved=localStorage.getItem(STORAGE_KEY);
    if(saved)state=normalize(JSON.parse(saved));
  } catch(e) { message("Saved browser state could not be loaded. Starting a new project."); }
  if(state.stages[0].status==="NOT_STARTED")state.stages[0].status="IN_PROGRESS";
  render();persist();
})();