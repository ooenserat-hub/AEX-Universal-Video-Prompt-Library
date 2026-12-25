(() => {
 "use strict";
 const $=id=>document.getElementById(id);
 const fields=["name","type","age","face","hair","body","wardrobe","palette","accessories","voice","forbidden"];
 let latest=null;
 const get=k=>String($("v10-"+k)?.value||"").trim();
 const required=["name","age","face","hair","body","wardrobe","palette"];
 function build(){
   const identity=Object.fromEntries(fields.map(k=>[k,get(k)]));
   const missing=required.filter(k=>!identity[k]);
   const subject=identity.name||"Unnamed subject";
   const anchors=[
    ["Identity",identity.name],["Type",identity.type],["Age / scale",identity.age],
    ["Face / geometry",identity.face],["Surface / texture",identity.hair],
    ["Silhouette / proportions",identity.body],["Wardrobe / components",identity.wardrobe],
    ["Color palette",identity.palette],["Accessories / props",identity.accessories||"None specified"],
    ["Voice / movement",identity.voice||"Not specified"]
   ];
   const referencePrompt=[
    "AEX MASTER CHARACTER / SUBJECT REFERENCE SHEET",
    "Subject: "+subject+" ("+identity.type+").",
    ...anchors.map(([k,v])=>k+": "+(v||"Not defined — do not invent; request human specification.")),
    "Create a neutral, clean reference sheet with front, three-quarter, and side views where suitable.",
    "Use one consistent scale, lens perspective, neutral pose, full visible silhouette, and even studio lighting.",
    "Show details clearly without redesigning, embellishing, or adding unapproved elements.",
    "No labels, text, captions, watermarks, extra subjects, alternate outfits, or decorative props."
   ].join("\n");
   const locks=[
    "Identity and defining geometry must remain unchanged.",
    "Preserve exact age range, scale, proportions, and silhouette.",
    "Preserve surface texture, markings, materials, and color palette.",
    "Preserve wardrobe, component placement, and accessory count.",
    "Do not add, remove, swap, or relocate signature props without an explicit story event.",
    "Maintain consistent screen direction, lighting logic, and scale between adjacent shots.",
    identity.forbidden?"Forbidden changes: "+identity.forbidden:"No unapproved redesign or unexplained visual changes."
   ];
   const intel=window.AEXProductionIntelligenceTest?.build?.();
   const scenePrompts=intel?.sceneCards||[];
   const audit=scenePrompts.map(s=>({scene:s.scene,checks:[
    {name:"Identity reference",pass:!!identity.name},
    {name:"Age / scale specified",pass:!!identity.age},
    {name:"Face / geometry lock",pass:!!identity.face},
    {name:"Surface / material lock",pass:!!identity.hair},
    {name:"Silhouette lock",pass:!!identity.body},
    {name:"Wardrobe / components lock",pass:!!identity.wardrobe},
    {name:"Palette lock",pass:!!identity.palette},
    {name:"Props tracked",pass:!!identity.accessories},
    {name:"Forbidden changes defined",pass:!!identity.forbidden}
   ]}));
   return {schema:"AEX-CHARACTER-BIBLE-V10",builtAt:new Date().toISOString(),status:missing.length?"INCOMPLETE_REQUIRES_REVIEW":"DRAFT_REQUIRES_HUMAN_APPROVAL",identity,missingFields:missing,immutableLocks:locks,referenceSheetPrompt:referencePrompt,sceneAudit:audit,sceneCount:scenePrompts.length,limitations:["This audit checks completeness of the written identity specification, not visual similarity.","No image or video file is inspected by this module.","Reference image generation and human approval remain separate production steps."]};
 }
 function render(data){
  const root=$("v10-results");root.replaceChildren();
  const card=(title,items)=>{const el=document.createElement("section");el.className="v10-card";const h=document.createElement("h3");h.textContent=title;el.append(h);const ul=document.createElement("ul");items.forEach(v=>{const li=document.createElement("li");li.textContent=v;ul.append(li);});el.append(ul);root.append(el);};
  card("Immutable identity anchors",data.immutableLocks);
  card("Reference sheet prompt",[data.referenceSheetPrompt]);
  data.sceneAudit.forEach(s=>card("Scene "+s.scene+" consistency checklist",s.checks.map(c=>(c.pass?"PASS · ":"MISSING · ")+c.name)));
  card("Audit limitations",data.limitations);
  $("v10-status").textContent=data.missingFields.length?"INCOMPLETE":"DRAFT — REVIEW";
  $("v10-status").className="status "+(data.missingFields.length?"gate-blocked":"gate-ready");
  $("v10-time").textContent=new Date(data.builtAt).toLocaleString();
  $("v10-summary").textContent=data.missingFields.length?data.missingFields.length+" required identity fields missing: "+data.missingFields.join(", "):"All required identity fields are present. Human approval and an actual reference asset are still required.";
  $("v10-md").disabled=false;$("v10-json").disabled=false;
 }
 function download(name,type,body){const blob=new Blob([body],{type}),url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download=name;document.body.append(a);a.click();a.remove();URL.revokeObjectURL(url);}
 $("v10-build").addEventListener("click",()=>{try{latest=build();render(latest);}catch(e){$("v10-status").textContent="BLOCKED";$("v10-summary").textContent=e.message;}});
 $("v10-json").addEventListener("click",()=>{if(latest)download("AEX-character-bible-v10.json","application/json;charset=utf-8",JSON.stringify(latest,null,2));});
 $("v10-md").addEventListener("click",()=>{if(!latest)return;const d=latest;const md=["# AEX Character Bible V10","", "Status: "+d.status,"## Identity",...Object.entries(d.identity).map(([k,v])=>"- **"+k+":** "+(v||"Not specified")),"## Immutable locks",...d.immutableLocks.map(x=>"- "+x),"## Reference sheet prompt","",d.referenceSheetPrompt,"## Scene audit",...d.sceneAudit.flatMap(s=>["### Scene "+s.scene,...s.checks.map(c=>"- "+(c.pass?"PASS":"MISSING")+" — "+c.name)]),"## Limitations",...d.limitations].join("\n");download("AEX-character-bible-v10.md","text/markdown;charset=utf-8",md);});
 window.AEXCharacterStudioTest=Object.freeze({build});
})();