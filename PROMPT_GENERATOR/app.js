(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const form = $("generator-form");
  let latest = null;
  const val = id => String($(id)?.value || "").trim();
  const splitDuration = (seconds, requested) => {
    const count = requested === "auto" ? Math.max(1, Math.min(8, Math.ceil(seconds / 12))) : Math.min(8, Math.max(1, Number(requested) || 5));
    const base = Math.floor(seconds / count), remainder = seconds % count;
    return Array.from({length:count},(_,i)=>base+(i<remainder?1:0));
  };
  const direction = category => ({
    "Mystery / thriller":"Build curiosity through visible clues, controlled information, and a logically earned reveal.",
    "Horror / suspense":"Create unease through anticipation, spatial clarity, atmosphere, and restrained sound design.",
    "Comedy":"Make setup, action, reaction, and payoff immediately readable with precise timing.",
    "Children's content":"Use friendly behavior, simple safe actions, clear silhouettes, and reassuring emotional tone.",
    "Documentary":"Favor observational credibility and distinguish verified facts from illustrative reconstruction.",
    "Product advertising":"Preserve exact product identity and demonstrate only verified features or claims.",
    "Educational":"Explain one accurate learning point at a time with clear visual sequencing.",
    "Social media shorts":"Prioritize an immediate hook, mobile readability, concise pacing, and a memorable payoff.",
    "Nature / wildlife":"Respect species anatomy, habitat, scale, and plausible natural behavior.",
    "Science fiction / fantasy":"Establish consistent world rules, design language, scale, and effect behavior."
  })[category] || "Use coherent visual storytelling, motivated camera choices, and a clear emotional or informational payoff.";
  function build(d) {
    const durations = splitDuration(d.duration,d.sceneCount);
    const beats = ["HOOK / ESTABLISH","SETUP","DEVELOPMENT","ESCALATION","TURNING POINT","KEY ACTION","PAYOFF","FINAL IMAGE"];
    const character = d.character || "A clearly defined main subject consistent with the concept";
    const story = [
      "AEX STORY OUTLINE",
      "TITLE: "+d.idea,
      "CATEGORY: "+d.category+" | TONE: "+d.tone,
      "LOGLINE: "+d.idea+". "+direction(d.category),
      "AUDIENCE PROMISE: Deliver a coherent, visually engaging "+d.category.toLowerCase()+" video for "+d.audience+".",
      "OPENING HOOK: Start with the most intriguing, visually clear element of the idea.",
      "PROGRESSION: Establish context, develop the central action or question, introduce a meaningful turn, then resolve it.",
      "ENDING: Finish with a memorable image or clear takeaway connected to the opening.",
      "",
      "SCENE TIMELINE",
      ...durations.map((n,i)=>"Scene "+(i+1)+" — "+beats[i]+": "+n+" seconds"),
      "TOTAL RUNTIME: "+d.duration+" seconds"
    ].join("\n");
    const characterPrompt = [
      "CHARACTER / SUBJECT REFERENCE SHEET PROMPT",
      "Create a clean reference sheet for: "+character+".",
      "Show front view, three-quarter view, and side view where appropriate, with neutral pose and consistent proportions.",
      "Keep face, silhouette, age range, clothing, accessories, materials, colors, and distinguishing features identical across views.",
      "Use a plain uncluttered background, even neutral lighting, full subject visible, no dramatic perspective distortion.",
      "Do not add extra characters, alternate costumes, labels, text, logos, or watermarks.",
      "For a product, preserve exact supplied geometry, packaging, material, labels, and component placement; do not invent features."
    ].join("\n");
    const imagePrompts = durations.map((n,i)=>{
      const beat=beats[i], scene=i+1;
      return [
        "IMAGE PROMPT — SCENE "+String(scene).padStart(2,"0")+" ("+n+"s)",
        "Create a single cinematic keyframe for "+d.idea+".",
        "Story beat: "+beat+". Main subject: "+character+".",
        "Composition: "+(d.ratio==="9:16"?"Vertical composition with clear central subject and subtitle-safe negative space.":"Composition designed for "+d.ratio+" framing with a clear focal hierarchy."),
        "Visual style: "+d.style+". Mood: "+d.tone+". Lighting: "+d.lighting+".",
        "Environment and action should communicate this beat clearly; maintain consistent subject identity, props, architecture, palette, and screen direction.",
        "No unintended text, letters, captions, logos, watermarks, UI, duplicated subjects, malformed anatomy, or distorted geometry."
      ].join("\n");
    }).join("\n\n");
    const scenes = durations.map((n,i)=>{
      const start=durations.slice(0,i).reduce((a,b)=>a+b,0), end=start+n, scene=i+1;
      return [
        "VIDEO PROMPT — SCENE "+String(scene).padStart(2,"0")+" — "+beats[i],
        "Timecode: "+start+"s–"+end+"s | Duration: "+n+" seconds",
        "Create a "+n+"-second "+d.ratio+" "+d.style+" video shot for: "+d.idea+".",
        "SUBJECT: "+character+". Preserve defining traits and proportions.",
        "ACTION: One clear, physically plausible action that advances the "+beats[i].toLowerCase()+" beat.",
        "ENVIRONMENT: A coherent location and atmosphere; preserve spatial continuity.",
        "COMPOSITION: Clear focal subject, intentional depth, and platform-safe framing.",
        "CAMERA: "+d.camera+". State start frame, path, direction, speed profile, stabilization, and end frame. Avoid conflicting movements.",
        "LIGHTING: "+d.lighting+"; maintain motivated light direction and exposure.",
        "FOCUS: Keep the main subject readable; no focus hunting.",
        "AUDIO: "+(d.audio?"Plan "+d.language+" narration/dialogue only where useful, plus ambience and synchronized effects.":"No generated audio required; add sound in post if needed."),
        "CONTINUITY: "+(d.continuity?"Preserve identity, wardrobe, props, geometry, palette, and screen direction.":"Maintain physical and spatial continuity."),
        "RESTRICTIONS: "+(d.noText?"No unintended text, letters, captions, logos, watermarks, or UI.":"No unintended artifacts.")+" No morphing, duplication, broken anatomy, or unmotivated cuts."
      ].join("\n");
    }).join("\n\n");
    const modelNotes = [
      "MODEL ADAPTATION NOTES",
      "Target model: "+(d.model||"Not selected; keep prompts model-agnostic."),
      "Before generation, verify the model's current official input schema and supported controls.",
      "Map duration, aspect ratio, resolution, frame rate, image references, audio, seed, and negative prompt into dedicated fields only when supported.",
      "For image-to-video, provide the approved image asset through the model's required upload or URL mechanism; do not invent a reference URL.",
      "If the model exposes first/last-frame or character-reference controls, use approved assets and document which shot uses each reference.",
      "Do not assume camera movement phrases are deterministic controls. Test a short draft and inspect the actual output.",
      "No generation request has been submitted by this interface."
    ].join("\n");
    const qc = [
      "NEGATIVE CONSTRAINTS & QUALITY CONTROL",
      "- No unintended text/logos/watermarks: "+(d.noText?"Required":"Exclude only when not requested"),
      "- No identity drift, wardrobe changes, prop duplication, warped geometry, flicker, or temporal artifacts.",
      "- No random zooms, unwanted camera shake, focus hunting, or abrupt unmotivated cuts.",
      "",
      "QC CHECKLIST",
      "[ ] Story and shot purpose are clear.",
      "[ ] Subject action is physically plausible and readable.",
      "[ ] Camera path and end framing match the brief.",
      "[ ] Character, prop, and location continuity are preserved.",
      "[ ] Lighting, shadows, and reflections are coherent.",
      "[ ] Audio matches intended language and scene.",
      "[ ] Duration, aspect ratio, resolution, frame rate, codec, and playback are checked on the rendered file.",
      "",
      "STATUS: DESIGNED — NOT RENDERED — NOT INSPECTED — NOT VERIFIED"
    ].join("\n");
    return {title:d.idea,brief:d,story,characterPrompt,imagePrompts,scenes,modelNotes,qc};
  }
  function show(pkg) {
    const fields={direction:[
      "AEX CREATIVE DIRECTION","Category: "+pkg.brief.category,"Idea: "+pkg.brief.idea,
      "Audience: "+pkg.brief.audience,"Platform: "+pkg.brief.platform,"Duration: "+pkg.brief.duration+" seconds",
      "Aspect ratio: "+pkg.brief.ratio,"Style: "+pkg.brief.style,"Language: "+pkg.brief.language,
      "Creative approach: "+direction(pkg.brief.category)
    ].join("\n"),story:pkg.story,characterPrompt:pkg.characterPrompt,imagePrompts:pkg.imagePrompts,scenes:pkg.scenes,modelNotes:pkg.modelNotes,qc:pkg.qc};
    Object.entries(fields).forEach(([id,text])=>{if($(id))$(id).textContent=text;});
    $("empty-state").hidden=true;$("result").hidden=false;
    $("result-status").textContent="DRAFT · NOT RENDERED";
  }
  function currentText(id){return $(id)?.innerText||"";}
  function exportFile(name,type,content){
    const blob=new Blob([content],{type}),url=URL.createObjectURL(blob),a=document.createElement("a");
    a.href=url;a.download=name;document.body.appendChild(a);a.click();a.remove();URL.revokeObjectURL(url);
  }
  async function copy(text){
    try{await navigator.clipboard.writeText(text);return true;}
    catch(_){const t=document.createElement("textarea");t.value=text;document.body.appendChild(t);t.select();const ok=document.execCommand("copy");t.remove();return ok;}
  }
  form.addEventListener("submit",e=>{
    e.preventDefault();if(!form.reportValidity())return;
    const duration=val("duration")==="custom"?60:Number(val("duration"));
    latest=build({
      category:val("category"),idea:val("idea"),audience:val("audience")||"General audience",
      platform:val("platform"),duration:Number.isFinite(duration)?duration:60,ratio:val("ratio"),
      style:val("style"),language:val("language"),camera:val("camera"),lighting:val("lighting"),
      model:val("model"),constraints:val("constraints"),character:val("character"),
      sceneCount:val("sceneCount")||"auto",tone:val("storyTone"),noText:$("noText").checked,
      continuity:$("continuity").checked,audio:$("audio").checked
    });
    show(latest);
  });
  document.querySelectorAll("[data-copy]").forEach(btn=>btn.addEventListener("click",async()=>{
    const ok=await copy(currentText(btn.dataset.copy));btn.textContent=ok?"Copied":"Select text";setTimeout(()=>btn.textContent="Copy",1200);
  }));
  $("copy-all").addEventListener("click",async()=>{
    const ids=["direction","story","characterPrompt","imagePrompts","scenes","modelNotes","qc"];
    const text=ids.map(id=>id.toUpperCase()+"\n"+currentText(id)).join("\n\n");
    const ok=await copy(text);$("copy-all").textContent=ok?"Copied":"Select text";setTimeout(()=>$("copy-all").textContent="Copy all",1200);
  });
  $("export-md").addEventListener("click",()=>{
    if(!latest)return;
    const ids=["direction","story","characterPrompt","imagePrompts","scenes","modelNotes","qc"];
    const md="# AEX Video Prompt Package\n\n"+ids.map(id=>"## "+id+"\n\n"+currentText(id)).join("\n\n");
    exportFile("AEX-prompt-package.md","text/markdown;charset=utf-8",md);
  });
  $("export-json").addEventListener("click",()=>{
    if(!latest)return;
    const ids=["direction","story","characterPrompt","imagePrompts","scenes","modelNotes","qc"];
    const data={version:"2.0",status:"DESIGNED_NOT_RENDERED",brief:latest.brief,outputs:Object.fromEntries(ids.map(id=>[id,currentText(id)]))};
    exportFile("AEX-prompt-package.json","application/json;charset=utf-8",JSON.stringify(data,null,2));
  });
})();