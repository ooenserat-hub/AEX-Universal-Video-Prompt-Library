(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const form = $("generator-form");
  const escapeText = (value) => String(value || "").trim();
  const splitDuration = (seconds) => {
    const count = Math.max(1, Math.min(8, Math.ceil(seconds / 12)));
    const base = Math.floor(seconds / count);
    let remainder = seconds % count;
    return Array.from({length:count},(_,i)=>base + (i < remainder ? 1 : 0));
  };
  const categoryDirection = (category) => {
    const map = {
      "Mystery / thriller":"Build curiosity through visible clues, controlled information, and a logically earned reveal.",
      "Horror / suspense":"Create unease through anticipation, spatial clarity, atmosphere, and restrained sound design.",
      "Comedy":"Make the setup, action, reaction, and payoff immediately readable with precise timing.",
      "Children's content":"Use friendly behavior, simple safe actions, clear silhouettes, and reassuring emotional tone.",
      "Documentary":"Favor observational credibility and distinguish verified facts from illustrative reconstruction.",
      "Product advertising":"Preserve exact product identity and demonstrate only verified features or claims.",
      "Educational":"Explain one accurate learning point at a time with clear visual sequencing.",
      "Social media shorts":"Prioritize an immediate hook, mobile readability, concise pacing, and a memorable payoff.",
      "Nature / wildlife":"Respect species anatomy, habitat, scale, and plausible natural behavior.",
      "Science fiction / fantasy":"Establish consistent world rules, design language, scale, and effect behavior."
    };
    return map[category] || "Use coherent visual storytelling, motivated camera choices, and a clear emotional or informational payoff.";
  };
  const makeDirection = (d) => [
    "AEX CREATIVE DIRECTION",
    "Category: " + d.category,
    "Working idea: " + d.idea,
    "Audience: " + (d.audience || "General audience"),
    "Platform: " + d.platform,
    "Duration: " + d.duration + " seconds",
    "Aspect ratio: " + d.ratio,
    "Visual style: " + d.style,
    "Language: " + d.language,
    "Target model: " + (d.model || "Model-agnostic; adapt to the selected generator"),
    "",
    "CREATIVE APPROACH",
    categoryDirection(d.category),
    "Build a clear opening hook, a logical progression, and a satisfying ending. Each shot must contribute to the central idea.",
    "",
    "PRODUCTION RULES",
    "Use one dominant action and one dominant camera movement per shot.",
    "Separate subject movement, environmental movement, and camera movement.",
    "Specify start framing, camera path, speed profile, and end framing.",
    d.continuity ? "Preserve character identity, wardrobe, props, location geometry, screen direction, and lighting continuity." : "Track continuity where required by the story.",
    d.noText ? "Do not generate unintended text, letters, captions, logos, watermarks, or UI elements." : "Only include text or branding explicitly required by the brief.",
    d.constraints ? "Special requirements: " + d.constraints : "No additional special requirements supplied."
  ].join("\n");
  const makeScenes = (d) => {
    const durations = splitDuration(d.duration);
    const labels = ["HOOK / ESTABLISH","SETUP","DEVELOPMENT","ESCALATION","TURNING POINT","KEY ACTION","PAYOFF","FINAL IMAGE"];
    let elapsed = 0;
    return durations.map((seconds,i) => {
      const start = elapsed; elapsed += seconds;
      const move = d.camera === "Choose per scene" ? "Choose one motivated movement; specify path, direction, speed, and final framing." : d.camera;
      return [
        "SCENE " + String(i+1).padStart(2,"0") + " — " + labels[i],
        "Timecode: " + start + "s–" + elapsed + "s (" + seconds + " seconds)",
        "Story purpose: " + (i===0 ? "Capture attention and establish the central subject or question." : i===durations.length-1 ? "Deliver a clear visual payoff and memorable final composition." : "Advance the idea with one new piece of information or one meaningful action."),
        "",
        "GENERATION PROMPT (ENGLISH)",
        "Create a " + seconds + "-second " + d.ratio + " video shot in " + d.style + " style.",
        "SUBJECT: Show the subject or visual element relevant to this beat of: " + d.idea + ".",
        "ACTION: Depict one clear, physically plausible action. Keep the action readable from beginning to end.",
        "ENVIRONMENT: Establish a coherent location and atmosphere that support the story. Maintain spatial continuity with adjacent shots.",
        "COMPOSITION: Use a clear focal subject, intentional foreground/background separation, and mobile-safe framing where applicable.",
        "CAMERA: " + move + " State the starting frame, movement path, duration, speed profile, stabilization, and ending frame. Avoid conflicting camera moves.",
        "LIGHTING AND COLOR: " + d.lighting + ". Maintain motivated light direction and consistent exposure.",
        "FOCUS: Keep the main subject readable; avoid focus hunting or accidental focus changes.",
        "AUDIO: " + (d.audio ? "Plan dialogue/narration in " + d.language + " where needed, plus relevant ambience and synchronized sound effects. Add music only if appropriate." : "No audio generation required; plan sound in post-production if needed."),
        "CONTINUITY: " + (d.continuity ? "Preserve identity, wardrobe, props, geometry, palette, and screen direction. Only change details explicitly required by the story." : "Maintain plausible physical and spatial continuity."),
        "RESTRICTIONS: " + (d.noText ? "No unintended text, letters, captions, logos, watermarks, or UI." : "No unintended artifacts or unrelated objects.") + " No morphing, duplicated subjects, broken anatomy, or abrupt unmotivated cuts.",
        ""
      ].join("\n");
    }).join("\n");
  };
  const makeQC = (d) => [
    "NEGATIVE CONSTRAINTS",
    "- No unintended text, logos, watermarks, or UI: " + (d.noText ? "REQUIRED" : "Only if not requested"),
    "- No identity drift, wardrobe changes, or prop duplication.",
    "- No warped geometry, flicker, temporal artifacts, or unnatural motion.",
    "- No random zooms, unwanted camera shake, or focus hunting.",
    "- No unsupported claims, fabricated factual details, or unsafe actions.",
    "",
    "QUALITY CONTROL CHECKLIST",
    "[ ] Story beat is clear and matches the brief.",
    "[ ] Subject action is physically plausible and readable.",
    "[ ] Camera movement matches the specified path and end frame.",
    "[ ] Character, prop, and location continuity are preserved.",
    "[ ] Lighting, shadows, and reflections are coherent.",
    "[ ] Audio matches the intended scene and language.",
    "[ ] Duration and aspect ratio are checked after rendering.",
    "[ ] Resolution, frame rate, codec, and playback are verified from the output file.",
    "",
    "STATUS: DESIGNED — NOT RENDERED — NOT INSPECTED — NOT VERIFIED",
    "MODEL ADAPTATION: Confirm the selected model's current schema and supported parameters before generation."
  ].join("\n");
  const readForm = () => {
    const durationValue = $("duration").value;
    const duration = durationValue === "custom" ? 60 : Number(durationValue);
    const ratioValue = $("ratio").value;
    return {
      category:$("category").value, idea:escapeText($("idea").value),
      audience:escapeText($("audience").value), platform:$("platform").value,
      duration:Number.isFinite(duration) ? duration : 60,
      ratio:ratioValue === "custom" ? "9:16 (assumed; revise if needed)" : ratioValue,
      style:$("style").value, language:$("language").value,
      camera:$("camera").value, lighting:$("lighting").value,
      model:escapeText($("model").value), constraints:escapeText($("constraints").value),
      noText:$("noText").checked, continuity:$("continuity").checked, audio:$("audio").checked
    };
  };
  const copy = async (text) => {
    try { await navigator.clipboard.writeText(text); return true; }
    catch (_) {
      const area = document.createElement("textarea"); area.value = text; document.body.appendChild(area);
      area.select(); const ok = document.execCommand("copy"); area.remove(); return ok;
    }
  };
  form.addEventListener("submit",(event)=>{
    event.preventDefault();
    if (!form.reportValidity()) return;
    const data = readForm();
    $("direction").textContent = makeDirection(data);
    $("scenes").textContent = makeScenes(data);
    $("qc").textContent = makeQC(data);
    $("empty-state").hidden = true;
    $("result").hidden = false;
    $("result-status").textContent = "DRAFT · NOT RENDERED";
  });
  document.querySelectorAll("[data-copy]").forEach(button=>{
    button.addEventListener("click",async()=>{
      const target = $(button.dataset.copy);
      const ok = await copy(target.innerText);
      button.textContent = ok ? "Copied" : "Select text";
      setTimeout(()=>button.textContent="Copy",1300);
    });
  });
  $("copy-all").addEventListener("click",async()=>{
    const all = ["CREATIVE DIRECTION",$("direction").innerText,"SCENE PROMPTS",$("scenes").innerText,"NEGATIVE CONSTRAINTS & QC",$("qc").innerText].join("\n\n");
    const ok = await copy(all);
    $("copy-all").textContent = ok ? "Copied" : "Select text";
    setTimeout(()=>$("copy-all").textContent="Copy all",1300);
  });
})();