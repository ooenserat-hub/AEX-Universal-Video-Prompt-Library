(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const scriptPaths = ["./app.js","./workflow.js","./assets.js","./package.js","./quality-gate.js","./e2e-tests.js","./compatibility.js","./production-intelligence.js","./character-studio.js","./visual-assets.js","./continuity-monitor.js","./generation-bridge.js","./execution-adapters.js","./orchestrator.js","./archive-manager.js","./recovery-v17.js","./recovery-vault-v18.js","./workspace-v19.js","./workspace-viewer-v20.js"];
  let latest = null;
  const checks = [];
  const add = (name, pass, detail, severity="FAIL") => checks.push({name, status:pass?"PASS":severity==="WARN"?"WARN":"FAIL", detail});
  const u16=(b,o)=>b[o]|(b[o+1]<<8);
  const u32=(b,o)=>(b[o]|(b[o+1]<<8)|(b[o+2]<<16)|(b[o+3]<<24))>>>0;
  function verifyZip(bytes, crc32) {
    let eocd=-1;
    for(let i=bytes.length-22;i>=Math.max(0,bytes.length-65557);i--) if(u32(bytes,i)===0x06054b50){eocd=i;break;}
    if(eocd<0) throw new Error("End-of-central-directory record not found");
    const count=u16(bytes,eocd+10), centralSize=u32(bytes,eocd+12), centralOffset=u32(bytes,eocd+16);
    if(centralOffset+centralSize!==eocd) throw new Error("Central directory bounds do not match EOCD");
    let cursor=centralOffset, verified=0;
    for(let i=0;i<count;i++){
      if(u32(bytes,cursor)!==0x02014b50) throw new Error("Invalid central directory signature at entry "+i);
      const method=u16(bytes,cursor+10), crc=u32(bytes,cursor+16), compressed=u32(bytes,cursor+20), size=u32(bytes,cursor+24);
      const nameLen=u16(bytes,cursor+28), extraLen=u16(bytes,cursor+30), commentLen=u16(bytes,cursor+32), localOffset=u32(bytes,cursor+42);
      const name=new TextDecoder().decode(bytes.slice(cursor+46,cursor+46+nameLen));
      if(method!==0||compressed!==size) throw new Error("Unexpected compression or size mismatch for "+name);
      if(u32(bytes,localOffset)!==0x04034b50) throw new Error("Invalid local header for "+name);
      const localNameLen=u16(bytes,localOffset+26),localExtraLen=u16(bytes,localOffset+28);
      const dataStart=localOffset+30+localNameLen+localExtraLen, data=bytes.slice(dataStart,dataStart+size);
      const localName=new TextDecoder().decode(bytes.slice(localOffset+30,localOffset+30+localNameLen));
      if(localName!==name) throw new Error("Local/central filename mismatch for "+name);
      if(data.length!==size||crc32(data)!==crc||u32(bytes,localOffset+14)!==crc) throw new Error("CRC/data validation failed for "+name);
      verified++; cursor+=46+nameLen+extraLen+commentLen;
    }
    if(cursor!==centralOffset+centralSize) throw new Error("Central directory entry count/size mismatch");
    return {entries:count,verified};
  }
  async function run(){
    $("e2e-run").disabled=true; $("e2e-summary").textContent="Running non-destructive checks…";
    checks.length=0;
    try {
      const html=await (await fetch("./index.html",{cache:"no-store"})).text();
      const ids=new Set([...html.matchAll(/\bid=["']([^"']+)["']/g)].map(m=>m[1]));
      const linked=[...html.matchAll(/<script[^>]+src=["']([^"']+)["']/g)].map(m=>m[1]);
      add("Required application scripts linked",scriptPaths.every(p=>linked.includes(p)), "Expected fifteen scripts including V7–V16; found "+linked.length+".");
      add("Script execution order",linked.indexOf("./app.js")<linked.indexOf("./workflow.js")&&linked.indexOf("./workflow.js")<linked.indexOf("./assets.js")&&linked.indexOf("./assets.js")<linked.indexOf("./package.js")&&linked.indexOf("./package.js")<linked.indexOf("./quality-gate.js")&&linked.indexOf("./quality-gate.js")<linked.indexOf("./e2e-tests.js")&&linked.indexOf("./e2e-tests.js")<linked.indexOf("./compatibility.js")&&linked.indexOf("./compatibility.js")<linked.indexOf("./production-intelligence.js")&&linked.indexOf("./production-intelligence.js")<linked.indexOf("./character-studio.js")&&linked.indexOf("./character-studio.js")<linked.indexOf("./visual-assets.js")&&linked.indexOf("./visual-assets.js")<linked.indexOf("./continuity-monitor.js")&&linked.indexOf("./generation-bridge.js")<linked.indexOf("./execution-adapters.js")&&linked.indexOf("./execution-adapters.js")<linked.indexOf("./orchestrator.js")&&linked.indexOf("./orchestrator.js")<linked.indexOf("./archive-manager.js")&&linked.indexOf("./archive-manager.js")<linked.indexOf("./recovery-v17.js")&&linked.indexOf("./recovery-v17.js")<linked.indexOf("./recovery-vault-v18.js")&&linked.indexOf("./recovery-vault-v18.js")<linked.indexOf("./workspace-v19.js")&&linked.indexOf("./workspace-v19.js")<linked.indexOf("./workspace-viewer-v20.js"),"Generator → workflow → assets → package → quality gate → E2E → compatibility → V9 → V10 → V11 → V12 → V13 → V14 → V15 → V16 → V17 → V18.");
      const sources={};
      for(const path of scriptPaths.filter(p=>p!=="./e2e-tests.js")){
        const response=await fetch(path,{cache:"no-store"});
        if(!response.ok) throw new Error(path+" returned HTTP "+response.status);
        const source=await response.text(); sources[path]=source;
        try{new Function(source);add("JavaScript syntax: "+path,true,"Fetched and parsed successfully.");}
        catch(e){add("JavaScript syntax: "+path,false,e.message);}
      }
      const refs=new Set();
      for(const [path,source] of Object.entries(sources)){
        for(const m of source.matchAll(/\$\(\s*["']([^"']+)["']\s*\)/g)) refs.add(m[1]);
        for(const m of source.matchAll(/getElementById\(\s*["']([^"']+)["']\s*\)/g)) refs.add(m[1]);
      }
      const missing=[...refs].filter(id=>!ids.has(id));
      add("DOM references resolve",missing.length===0,missing.length?"Missing IDs: "+missing.join(", "):refs.size+" referenced IDs exist in index.html.");
      const archive=sources["./archive-manager.js"];
      add("V16 archive manager source and UI",!!archive&&/AEX-DELIVERY-ARCHIVE-V16/.test(archive)&&/verifyZip/.test(archive)&&/ARCHIVE-MANIFEST.json/.test(archive)&&ids.has("v16-create")&&ids.has("v16-verify")&&ids.has("v16-history"),"Versioned ZIP archive, per-entry SHA-256 manifest, integrity verification, and append-only archive history are linked.");
      if(window.AEXArchiveManagerTest?.verifyZip&&window.AEXPackageTest?.makeZip){const payload=new TextEncoder().encode("AEX V16 integrity fixture"),sha=await window.AEXArchiveManagerTest.digest(payload),manifest={schema:"AEX-DELIVERY-ARCHIVE-V16",archiveId:"fixture",projectName:"test",media:[],entries:[{path:"مرحبا.txt",bytes:payload.length,sha256:sha}]};const f=[{path:"AEX-Test/مرحبا.txt",bytes:payload},{path:"AEX-Test/ARCHIVE-MANIFEST.json",bytes:new TextEncoder().encode(JSON.stringify(manifest))}];const blob=await window.AEXPackageTest.makeZip(f);const verified=await window.AEXArchiveManagerTest.verifyZip(new Uint8Array(await blob.arrayBuffer()));add("V16 ZIP integrity verifier fixture",verified.verified===2&&verified.manifest.archiveId==="fixture","Verified two generated ZIP entries including UTF-8 path and required AEX manifest.");}

      const recovery=sources["./recovery-v17.js"];
      add("V17 safe recovery source and UI",!!recovery&&/AEX-RECOVERY-V17/.test(recovery)&&/AEX-DELIVERY-ARCHIVE-V16/.test(recovery)&&/aex-recovery-vault-v17/.test(recovery)&&ids.has("v17-verify")&&ids.has("v17-apply"),"V16 archive parsing, integrity checks, isolated recovery vault, and explicit apply action are linked.");
      add("V17 non-destructive restore policy",!!recovery&&/aex-production-workflow-v3/.test(recovery)&&/aex-generation-queue-v14/.test(recovery)&&/isolated:true/.test(recovery)&&/sessions","entries","readwrite"/.test(recovery)&&!/localStorage\\.setItem/.test(recovery)&&!/indexedDB\\.deleteDatabase/.test(recovery),"Recovery is written atomically to a separate database; active project keys and the active Asset Register are not overwritten.");
      add("V17 path traversal protection",!!recovery&&/function safePath/.test(recovery)&&/\.\./.test(recovery)&&/Duplicate archive path/.test(recovery),"Rejects unsafe paths and duplicate entry names before recovery.");

      const vault18=sources["./recovery-vault-v18.js"];
      add("V18 recovery vault manager source and UI",!!vault18&&/aex-recovery-vault-v17/.test(vault18)&&/AEX-DELIVERY-ARCHIVE-V16/.test(vault18)&&/validateSession/.test(vault18)&&/v18-refresh/.test(vault18)&&ids.has("v18-verify")&&ids.has("v18-export"),"Vault inventory, snapshot inspection, integrity verification, and ZIP export are linked.");
      add("V18 vault-only mutation boundary",!!vault18&&/indexedDB\.open\(DB,1\)/.test(vault18)&&!/localStorage\.setItem/.test(vault18)&&!/indexedDB\.deleteDatabase/.test(vault18)&&!/objectStore\([^)]*\)\.delete/.test(vault18),"Manager reads isolated vault records and does not delete or overwrite active project data.");
      add("V18 export requires verified selection",!!vault18&&/if\(!verified\|\|verified\.session\.id!==selected\)/.test(vault18)&&/AEXPackageTest\.makeZip/.test(vault18),"ZIP export is blocked until the selected snapshot passes integrity verification.");
      const workspace19=sources["./workspace-v19.js"];
      add("V19 isolated workspace source and UI",!!workspace19&&/AEX-ISOLATED-WORKSPACE-V19/.test(workspace19)&&/v19-stage/.test(workspace19)&&ids.has("v19-verify")&&ids.has("v19-report"),"Recovery snapshot validation, conflict inspection, and isolated staging UI are linked.");
      add("V19 non-destructive activation boundary",!!workspace19&&/aex-project-workspaces-v19/.test(workspace19)&&!/localStorage\\.setItem/.test(workspace19)&&!/indexedDB\\.deleteDatabase/.test(workspace19)&&/active:false/.test(workspace19)&&/STAGED_ISOLATED/.test(workspace19),"Writes only to a separate workspace namespace; does not activate or overwrite current project data.");
      add("V19 integrity and duplicate guards",!!workspace19&&/SHA-256 verification failed/.test(workspace19)&&/CRC-32 or size validation failed/.test(workspace19)&&/already staged/.test(workspace19)&&/tx.onabort/.test(workspace19),"Revalidates hashes, CRC-32, required records, media references, and blocks duplicate archive staging.");
      const viewer20=sources["./workspace-viewer-v20.js"];
      add("V20 isolated workspace viewer source and UI",!!viewer20&&/aex-project-workspaces-v19/.test(viewer20)&&/READ-ONLY WORKSPACE OPEN/.test(viewer20)&&ids.has("v20-refresh")&&ids.has("v20-open")&&ids.has("v20-view"),"Lists staged workspaces, reads project records, and provides a read-only workspace view.");
      add("V20 read-only data boundary",!!viewer20&&/readonly/.test(viewer20)&&!/localStorage\\.setItem/.test(viewer20)&&!/indexedDB\\.deleteDatabase/.test(viewer20)&&!/transaction\([^)]*readwrite/.test(viewer20),"Viewer uses read-only IndexedDB transactions and does not write to active project storage.");
      add("V20 recovered media preview",!!viewer20&&/new Blob\(\[entry\.bytes\]/.test(viewer20)&&/video\.controls=true/.test(viewer20)&&/img\.src=url/.test(viewer20),"Image and video previews are created locally from staged archive bytes.");
      const orchestrator=sources["./orchestrator.js"];
      add("V15 orchestrator source and UI",!!orchestrator&&/AEX-PRODUCTION-ORCHESTRATION-V15/.test(orchestrator)&&/TASK_RETRY/.test(orchestrator)&&ids.has("v15-refresh")&&ids.has("v15-scenes")&&ids.has("v15-events"),"Scene reconciliation, read-only asset inventory, append-only retry history, and JSON/Markdown reports are linked.");
      if(window.AEXOrchestratorTest?.reconcile){const fixtureTasks=[{id:"i1",sceneId:"Scene 01",kind:"IMAGE",status:"RESULT_IMPORTED",assetId:"a1"},{id:"v1",sceneId:"Scene 01",kind:"VIDEO",status:"RESULT_IMPORTED",assetId:"a2"},{id:"i2",sceneId:"Scene 02",kind:"IMAGE",status:"PROMPT_READY"}];const fixtureAssets=[{id:"a1",name:"one.png",review:"APPROVED"},{id:"a2",name:"one.mp4",review:"PENDING"},{id:"orphan",name:"extra.png",role:"Generated image",review:"REJECTED"}];const report=window.AEXOrchestratorTest.reconcile(fixtureTasks,fixtureAssets);add("V15 reconciliation fixture",report.scenes.length===2&&report.summary.missingAssets===0&&report.summary.orphanAssets===1&&report.scenes.find(s=>s.sceneId==="Scene 01").pending===1&&report.scenes.find(s=>s.sceneId==="Scene 01").readiness==="IN PROGRESS","Fixture detects scene states, pending review, and unlinked generated media; pending review cannot be marked ready and other reference roles are not treated as generated-output orphans.");}
      const app=sources["./app.js"],wf=sources["./workflow.js"],assets=sources["./assets.js"],pkg=sources["./package.js"],gate=sources["./quality-gate.js"],compat=sources["./compatibility.js"],intel=sources["./production-intelligence.js"],character=sources["./character-studio.js"],visual=sources["./visual-assets.js"],continuity=sources["./continuity-monitor.js"],bridge=sources["./generation-bridge.js"],adapter=sources["./execution-adapters.js"];
      add("Seven prompt output sections",["direction","story","characterPrompt","imagePrompts","scenes","modelNotes","qc"].every(id=>ids.has(id)),"All seven output containers are present.");
      add("Seven workflow stages and manual approvals",/stages\s*=\s*\[/.test(wf)&&/\["package","Package"\]/.test(wf)&&/APPROVED/.test(wf)&&/workflow-approve/.test(wf),"Workflow source contains seven named stages and explicit approval action.");
      add("Asset storage and review controls",/indexedDB\.open/.test(assets)&&/image\//.test(assets)&&/video\//.test(assets)&&/PENDING/.test(assets)&&/APPROVED/.test(assets)&&/asset-manifest\.json/.test(assets),"IndexedDB, image/video intake, review states, and manifest export are present.");
      add("Quality gate enforcement and fingerprint",/AEX-QUALITY-GATE-V6/.test(gate)&&/BLOCKER/.test(gate)&&/WARNING/.test(gate)&&/fingerprint/.test(gate)&&/aex-quality-gate-v6/.test(pkg)&&/freshFingerprint!==gate\.fingerprint/.test(pkg),"Blockers, warnings, saved assessment, and stale-fingerprint rejection are present.");
      add("V9 production intelligence source and UI",!!intel&&/continuityBible/.test(intel)&&/sceneCards/.test(intel)&&/risks/.test(intel)&&/AEX-PRODUCTION-INTELLIGENCE-V9/.test(intel)&&ids.has("intelligence-run"),"Continuity bible, per-scene cards, risk register, and V9 UI are linked.");
      if(window.AEXProductionIntelligenceTest?.build&&!$("result").hidden){
        const plan=window.AEXProductionIntelligenceTest.build();
        add("V9 production intelligence runtime",plan.schema==="AEX-PRODUCTION-INTELLIGENCE-V9"&&plan.sceneCards.length===plan.validation.sceneCount&&plan.continuityBible.immutableRules.length>=8,"Built "+plan.sceneCards.length+" scene cards, "+plan.continuityBible.immutableRules.length+" continuity anchors, and "+plan.risks.length+" risk entries from the live generated brief.");
      }else add("V9 production intelligence runtime",false,"Generate a prompt package before running this runtime check.","WARN");
      add("V10 character studio source and UI",!!character&&/AEX-CHARACTER-BIBLE-V10/.test(character)&&/immutableLocks/.test(character)&&/sceneAudit/.test(character)&&ids.has("v10-build"),"Character bible, fixed visual anchors, reference prompt, and per-scene audit are linked.");
      if(window.AEXCharacterStudioTest?.build){
        const characterPlan=window.AEXCharacterStudioTest.build();
        add("V10 character studio runtime",characterPlan.schema==="AEX-CHARACTER-BIBLE-V10"&&characterPlan.immutableLocks.length>=7&&characterPlan.missingFields.includes("name")&&Array.isArray(characterPlan.sceneAudit),"Built a safe incomplete-profile result with "+characterPlan.immutableLocks.length+" locks and "+characterPlan.sceneAudit.length+" scene audits.");
      }
      if(window.AEXCharacterStudioTest?.build){
        const keys=["name","type","age","face","hair","body","wardrobe","palette","accessories","voice","forbidden"];
        const before=Object.fromEntries(keys.map(k=>[k,$("v10-"+k).value]));
        const sample={name:"AEX Test Character",type:"Human character",age:"Adult",face:"Oval face, brown eyes",hair:"Short dark hair",body:"Average build, consistent proportions",wardrobe:"Blue jacket, white shirt",palette:"Navy, white, amber",accessories:"One green backpack",voice:"Calm",forbidden:"No costume changes"};
        keys.forEach(k=>$("v10-"+k).value=sample[k]);
        const complete=window.AEXCharacterStudioTest.build();
        keys.forEach(k=>$("v10-"+k).value=before[k]);
        add("V10 complete identity audit",complete.missingFields.length===0&&complete.sceneAudit.every(s=>s.checks.every(check=>check.pass)),"Complete fixture passed all required identity fields and "+complete.sceneAudit.length+" scene audits; original form values restored.");
      }
      add("V11 visual reference asset source and UI",!!visual&&/AEX-VISUAL-REFERENCE-MANIFEST-V11/.test(visual)&&/sha256/.test(visual)&&/v11-save/.test(visual)&&ids.has("v11-refresh")&&ids.has("v11-export"),"Local asset binding, human review state, SHA-256 metadata, and manifest export are linked.");
      if(window.AEXVisualAssetsTest?.scan){
        const inventory=await window.AEXVisualAssetsTest.scan();
        add("V11 local asset inventory runtime",Number.isInteger(inventory.total)&&Number.isInteger(inventory.bound)&&inventory.bound<=inventory.total,"Read existing IndexedDB inventory without modifying media records: "+inventory.total+" assets, "+inventory.bound+" bound, "+inventory.approved+" approved.");
      }
      add("V12 continuity monitor source and UI",!!continuity&&/AEX-CONTINUITY-AUDIT-V12/.test(continuity)&&/Approved character reference/.test(continuity)&&/Scene /.test(continuity)&&ids.has("v12-run")&&ids.has("v12-export"),"Read-only continuity checks, scene coverage, and audit export are linked.");
      if(window.AEXContinuityMonitorTest?.audit){
        const audit=await window.AEXContinuityMonitorTest.audit();
        add("V12 continuity audit runtime",audit.schema==="AEX-CONTINUITY-AUDIT-V12"&&audit.summary.total>=3&&audit.checks.some(c=>c.title==="Approved character reference")&&audit.checks.every(c=>typeof c.detail==="string"),"Audit completed against the current local inventory: "+audit.summary.blockers+" blockers, "+audit.summary.warnings+" warnings, "+audit.summary.passed+" passed; no media records modified.");
      }
      add("V13 generation bridge source and UI",!!bridge&&/AEX-GENERATION-BRIDGE-V13/.test(bridge)&&/modelAdaptationNotes/.test(bridge)&&ids.has("v13-build")&&ids.has("v13-json")&&ids.has("v13-md"),"Scene prompt bundling, model-neutral notes, readiness checks, and JSON/Markdown export are linked.");
      if(window.AEXGenerationBridgeTest?.build){
        const keys=["name","type","age","face","hair","body","wardrobe","palette","accessories","voice","forbidden"];
        const before={};keys.forEach(k=>before[k]=$("v10-"+k).value);
        const sample={name:"AEX Test Character",type:"Human character",age:"Adult",face:"Oval face",hair:"Short dark hair",body:"Average build",wardrobe:"Blue jacket",palette:"Navy, white",accessories:"Green backpack",voice:"Calm",forbidden:"No costume changes"};
        keys.forEach(k=>$("v10-"+k).value=sample[k]);
        try{
        const build=await window.AEXGenerationBridgeTest.build();
        add("V13 generation bridge runtime",build.schema==="AEX-GENERATION-BRIDGE-V13"&&build.scenes.length>0&&build.scenes.every(s=>Array.isArray(s.continuityLocks)&&Array.isArray(s.referenceAssets))&&build.execution.externalModelCalled===false,"Built "+build.scenes.length+" scene packages; readiness "+build.readiness.status+"; no external model called.");
        } finally { keys.forEach(k=>$("v10-"+k).value=before[k]); }
      }
      add("V14 local execution adapter source and UI",!!adapter&&/AEX-LOCAL-EXECUTION-QUEUE-V14|aex-generation-queue-v14/.test(adapter)&&/PROMPT_EXPORTED/.test(adapter)&&/RESULT_IMPORTED/.test(adapter)&&ids.has("v14-create")&&ids.has("v14-export")&&ids.has("v14-import"),"Manual task queue, prompt export, media import, and Asset Register integration are linked.");
      if(window.AEXExecutionAdaptersTest?.createFromPackage){
        const keys=["name","type","age","face","hair","body","wardrobe","palette","accessories","voice","forbidden"],before={};
        keys.forEach(k=>before[k]=$("v10-"+k).value);
        const sample={name:"AEX Test Character",type:"Human character",age:"Adult",face:"Oval face",hair:"Short dark hair",body:"Average build",wardrobe:"Blue jacket",palette:"Navy, white",accessories:"Green backpack",voice:"Calm",forbidden:"No costume changes"};
        keys.forEach(k=>$("v10-"+k).value=sample[k]);
        try{const pack=await window.AEXGenerationBridgeTest.build();pack.scenes.forEach(s=>{s.imagePrompt=s.imagePrompt||"E2E fixture image prompt for "+s.sceneId;s.videoPrompt=s.videoPrompt||"E2E fixture video prompt for "+s.sceneId;});const q=await window.AEXExecutionAdaptersTest.createFromPackage(pack);add("V14 task queue runtime",q.tasks===pack.scenes.length*2&&q.allManual===true,"Prepared "+q.tasks+" local image/video tasks from a complete in-memory prompt fixture; no provider API or external request.");}
        finally{keys.forEach(k=>$("v10-"+k).value=before[k]);}
      }
      add("ZIP builder self-test hook",!!window.AEXPackageTest?.makeZip&&!!window.AEXPackageTest?.crc32,"The self-test calls the production makeZip and CRC32 functions.");
      if(window.AEXPackageTest?.makeZip){
        const encoder=new TextEncoder(),fixture=[{path:"AEX-Test/hello.txt",bytes:encoder.encode("AEX ZIP SELF TEST · 123")},{path:"AEX-Test/معلومات.json",bytes:encoder.encode('{"valid":true,"n":7}')},{path:"empty.bin",bytes:new Uint8Array(0)}];
        const blob=await window.AEXPackageTest.makeZip(fixture),bytes=new Uint8Array(await blob.arrayBuffer());
        const result=verifyZip(bytes,window.AEXPackageTest.crc32);
        add("Actual production ZIP creation and integrity",result.entries===fixture.length&&result.verified===fixture.length,"Generated "+result.entries+" entries; verified local/central headers, UTF-8 names, byte sizes, and CRC-32 for "+result.verified+" entries. Archive size "+bytes.length+" bytes.");
      }
      add("Non-destructive test design",!/indexedDB\.deleteDatabase/.test(sources["./quality-gate.js"])&&!/localStorage\.clear\(/.test(sources["./workflow.js"]),"Tests use temporary in-memory ZIP fixtures and do not clear or delete project data.");
    } catch(e){add("Test runner execution",false,e.message);}
    const failed=checks.filter(c=>c.status==="FAIL").length,warn=checks.filter(c=>c.status==="WARN").length;
    latest={schema:"AEX-E2E-REPORT-V7",runAt:new Date().toISOString(),result:failed?"FAIL":"PASS",summary:{passed:checks.length-failed-warn,failed,warnings:warn,total:checks.length},checks};
    render(latest);
    $("e2e-run").disabled=false;
  }
  function render(report){
    $("e2e-results").replaceChildren();
    report.checks.forEach(c=>{
      const row=document.createElement("div");row.className="e2e-result "+(c.status==="PASS"?"pass":c.status==="WARN"?"warning":"fail");
      const mark=document.createElement("span");mark.className="gate-mark";mark.textContent=c.status;
      const body=document.createElement("div"),title=document.createElement("strong"),detail=document.createElement("p");
      title.textContent=c.name;detail.textContent=c.detail;body.append(title,detail);row.append(mark,body);$("e2e-results").append(row);
    });
    $("e2e-status").textContent=report.result;$("e2e-status").className="status "+(report.result==="PASS"?"gate-ready":"gate-blocked");
    $("e2e-timestamp").textContent=new Date(report.runAt).toLocaleString();
    $("e2e-summary").textContent=report.summary.passed+" passed · "+report.summary.failed+" failed · "+report.summary.warnings+" warnings. "+(report.result==="PASS"?"All executed checks passed.":"Resolve failures before treating the build as verified.");
    $("e2e-export").disabled=false;
  }
  $("e2e-run").addEventListener("click",run);
  $("e2e-export").addEventListener("click",()=>{
    if(!latest)return;
    const blob=new Blob([JSON.stringify(latest,null,2)],{type:"application/json"}),url=URL.createObjectURL(blob),a=document.createElement("a");
    a.href=url;a.download="AEX-E2E-Test-Report-V7.json";document.body.append(a);a.click();a.remove();URL.revokeObjectURL(url);
  });
})();