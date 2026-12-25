(() => {
  "use strict";
  const $=id=>document.getElementById(id);
  let latest=null;
  const val=id=>String($(id)?.value||"").trim();
  const text=id=>String($(id)?.innerText||"").trim();
  const splitSentences=s=>String(s||"").split(/[.!?؛。]+/).map(x=>x.trim()).filter(Boolean);
  const clean=s=>String(s||"").replace(/\s+/g," ").trim();
  function build(){
    if(!$("result")||$("result").hidden||!text("story"))throw new Error("Generate a prompt package before building production intelligence.");
    const brief={
      title:clean(val("idea")),category:val("category"),audience:val("audience")||"General audience",
      platform:val("platform"),duration:Number(val("duration")==="custom"?60:val("duration"))||60,
      ratio:val("ratio"),style:val("style"),language:val("language"),tone:val("storyTone"),
      character:clean(val("character"))||"Main subject not yet visually specified",
      camera:val("camera"),lighting:val("lighting"),constraints:clean(val("constraints")),
      continuity:$("continuity").checked,noText:$("noText").checked,audio:$("audio").checked
    };
    const story=text("story"),video=text("scenes"),image=text("imagePrompts");
    const sceneMatches=[...video.matchAll(/VIDEO PROMPT — SCENE (\d+) — ([^\n]+)/g)];
    const timeline=[...story.matchAll(/Scene (\d+) — ([^:]+): (\d+) seconds/g)];
    const count=Math.max(sceneMatches.length,timeline.length,1);
    const anchors=[
      {name:"Identity",value:brief.character},
      {name:"Visual style",value:brief.style},
      {name:"Frame",value:brief.ratio},
      {name:"Wardrobe / product details",value:brief.character.includes("not yet")?"Must be defined before reference generation":"Use only the approved character/product description"},
      {name:"Color palette",value:"Derive and approve one fixed palette from the selected reference image; do not improvise between scenes"},
      {name:"Props and geometry",value:"Track every recurring object, its owner, location, orientation, and state"},
      {name:"Screen direction",value:"Choose a master axis and preserve left/right travel direction unless a motivated crossing is shown"},
      {name:"Lighting",value:brief.lighting},
      {name:"Typography policy",value:brief.noText?"No unintended text, letters, logos, captions, or watermarks":"Only explicitly requested, proofread typography"}
    ];
    const beats=timeline.length?timeline.map(m=>({number:Number(m[1]),beat:clean(m[2]),seconds:Number(m[3])})):Array.from({length:count},(_,i)=>({number:i+1,beat:["HOOK","SETUP","DEVELOPMENT","TURN","PAYOFF","FINAL IMAGE"][Math.min(i,5)],seconds:Math.floor(brief.duration/count)}));
    const sceneCards=Array.from({length:count},(_,i)=>{
      const m=sceneMatches[i],t=beats[i]||{number:i+1,beat:"SCENE",seconds:0};
      const source=m?video.slice(m.index,sceneMatches[i+1]?.index??video.length):"";
      const action=source.match(/ACTION: ([^\n]+)/)?.[1]||"Define one visible action with a clear start and end state.";
      const environment=source.match(/ENVIRONMENT: ([^\n]+)/)?.[1]||"Lock the location, time of day, weather, and background layout.";
      const camera=source.match(/CAMERA: ([^\n]+)/)?.[1]||brief.camera;
      return {scene:i+1,beat:t.beat,duration:t.seconds,action,environment,camera,
        continuity:["Same approved character / product identity","Carry forward prop ownership and state","Preserve location geometry and screen direction","Match previous scene's lighting and color palette","No unexplained wardrobe, age, scale, or material changes"]};
    });
    const risks=[];
    if(brief.character.includes("not yet"))risks.push({level:"HIGH",title:"Character / product identity underspecified",action:"Add a concrete appearance, silhouette, materials, color, wardrobe, and distinguishing-feature description before generating references."});
    if(!brief.constraints)risks.push({level:"MEDIUM",title:"No special exclusions supplied",action:"Review safety, text policy, brand/IP constraints, and any forbidden visual elements."});
    if(brief.camera==="Choose per scene")risks.push({level:"MEDIUM",title:"Camera plan is not yet assigned",action:"Choose one motivated movement per shot and define its start frame, path, speed, and end frame."});
    if(brief.lighting==="Choose to support each scene")risks.push({level:"MEDIUM",title:"Lighting continuity requires decisions",action:"Define key-light direction, source, color temperature, and time-of-day continuity."});
    if(count>1)risks.push({level:"LOW",title:"Multi-scene continuity dependency",action:"Approve a master reference and a scene-to-scene state ledger before generating all shots."});
    if(brief.category==="Documentary"||brief.category==="Educational")risks.push({level:"HIGH",title:"Factual review required",action:"Verify claims, dates, species, mechanisms, and any reconstructed visuals against authoritative sources."});
    if(brief.category==="Product advertising")risks.push({level:"HIGH",title:"Product claim and identity control",action:"Use supplied product references and verified specifications; do not invent features, labels, or performance claims."});
    const total=sceneCards.reduce((n,s)=>n+s.duration,0);
    return {schema:"AEX-PRODUCTION-INTELLIGENCE-V9",builtAt:new Date().toISOString(),status:"PLANNED_NOT_GENERATED",brief,
      continuityBible:{identity:brief.character,immutableRules:anchors,globalNegativeRules:["No identity drift or unapproved redesign","No prop teleportation or unexplained state changes","No axis reversal or inconsistent screen direction","No geometry, scale, anatomy, or material morphing","No flicker, duplicate subjects, or accidental text"]},
      sceneCards,risks,validation:{sceneCount:count,timelineSeconds:total,requestedSeconds:brief.duration,durationMatches:total===brief.duration,videoPromptSceneCount:sceneMatches.length,imagePromptPresent:!!image,manualApprovalRequired:true}};
  }
  function render(plan){
    const root=$("intelligence-results");root.replaceChildren();
    const card=(title,body)=>{const el=document.createElement("section");el.className="intel-card";const h=document.createElement("h3");h.textContent=title;el.append(h);el.append(body);root.append(el);};
    const p=document.createElement("p");p.textContent="Project: "+plan.brief.title+" · "+plan.validation.sceneCount+" scenes · "+plan.brief.duration+"s · "+plan.brief.ratio;card("Production brief",p);
    const list=document.createElement("ul");plan.continuityBible.immutableRules.forEach(a=>{const li=document.createElement("li");li.textContent=a.name+": "+a.value;list.append(li);});card("Continuity bible — immutable visual anchors",list);
    const grid=document.createElement("div");grid.className="intel-grid";
    plan.sceneCards.forEach(s=>{const el=document.createElement("article");el.className="intel-scene";const h=document.createElement("h4");h.textContent="Scene "+String(s.scene).padStart(2,"0")+" · "+s.beat;el.append(h);[["Duration",s.duration+" seconds"],["Action",s.action],["Environment",s.environment],["Camera",s.camera]].forEach(([k,v])=>{const p=document.createElement("p");p.textContent=k+": "+v;el.append(p);});const tags=document.createElement("div");s.continuity.forEach(v=>{const span=document.createElement("span");span.className="intel-tag";span.textContent=v;tags.append(span);});el.append(tags);grid.append(el);});
    card("Scene cards and continuity locks",grid);
    const risks=document.createElement("div");
    if(!plan.risks.length){const p=document.createElement("p");p.textContent="No heuristic risks detected. Human review remains mandatory.";risks.append(p);}
    plan.risks.forEach(r=>{const p=document.createElement("p");p.className="intel-risk "+(r.level==="HIGH"?"high":r.level==="LOW"?"low":"");p.textContent=r.level+" · "+r.title+" — "+r.action;risks.append(p);});card("Pre-production risk register",risks);
    const v=document.createElement("p");v.textContent="Timeline: "+plan.validation.timelineSeconds+"s / "+plan.validation.requestedSeconds+"s · "+(plan.validation.durationMatches?"duration totals match":"duration totals require review")+" · Manual approval required.";card("Validation summary",v);
    $("intelligence-status").textContent=plan.risks.some(r=>r.level==="HIGH")?"REVIEW REQUIRED":"PLAN BUILT";
    $("intelligence-status").className="status "+(plan.risks.some(r=>r.level==="HIGH")?"gate-blocked":"gate-ready");
    $("intelligence-time").textContent=new Date(plan.builtAt).toLocaleString();
    $("intelligence-summary").textContent=plan.risks.length+" production risks flagged · "+plan.validation.sceneCount+" scene cards built. This is a heuristic planning pass, not an AI fact-check or media validation.";
    $("intelligence-md").disabled=false;$("intelligence-json").disabled=false;
  }
  function download(name,type,content){const blob=new Blob([content],{type}),url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download=name;document.body.append(a);a.click();a.remove();URL.revokeObjectURL(url);}
  window.AEXProductionIntelligenceTest={build};
  $("intelligence-run").addEventListener("click",()=>{try{latest=build();render(latest);}catch(e){$("intelligence-status").textContent="BLOCKED";$("intelligence-summary").textContent=e.message;}});
  $("intelligence-json").addEventListener("click",()=>{if(latest)download("AEX-production-intelligence-v9.json","application/json;charset=utf-8",JSON.stringify(latest,null,2));});
  $("intelligence-md").addEventListener("click",()=>{if(!latest)return;const p=latest;const md=["# AEX Production Intelligence V9","", "## Brief",JSON.stringify(p.brief,null,2),"## Continuity Bible",...p.continuityBible.immutableRules.map(x=>"- **"+x.name+":** "+x.value),"## Scene Cards",...p.sceneCards.flatMap(s=>["### Scene "+s.scene+" — "+s.beat,"- Duration: "+s.duration+"s","- Action: "+s.action,"- Environment: "+s.environment,"- Camera: "+s.camera,...s.continuity.map(x=>"- "+x)]),"## Risk Register",...p.risks.map(r=>"- **"+r.level+" — "+r.title+":** "+r.action),"## Validation",JSON.stringify(p.validation,null,2),"","Status: PLANNED — NOT GENERATED — NOT REVIEWED"].join("\n");download("AEX-production-plan-v9.md","text/markdown;charset=utf-8",md);});
})();