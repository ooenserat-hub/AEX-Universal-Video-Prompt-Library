(() => {
  "use strict";
  const $=id=>document.getElementById(id);
  let latest=null;
  const results=[];
  const add=(name,pass,detail,optional=false)=>results.push({name,status:pass?"PASS":optional?"WARN":"FAIL",detail});
  async function testIndexedDB(){
    if(!window.indexedDB)throw new Error("IndexedDB API unavailable");
    const name="aex-v8-probe-"+(crypto.randomUUID?.()||Date.now());
    let db;
    try{
      db=await new Promise((resolve,reject)=>{
        const req=indexedDB.open(name,1);
        req.onupgradeneeded=()=>req.result.createObjectStore("probe",{keyPath:"id"});
        req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error);
      });
      await new Promise((resolve,reject)=>{
        const tx=db.transaction("probe","readwrite");
        tx.objectStore("probe").put({id:"roundtrip",value:"AEX-V8"});
        tx.oncomplete=resolve;tx.onerror=()=>reject(tx.error);tx.onabort=()=>reject(tx.error);
      });
      const value=await new Promise((resolve,reject)=>{
        const req=db.transaction("probe","readonly").objectStore("probe").get("roundtrip");
        req.onsuccess=()=>resolve(req.result?.value);req.onerror=()=>reject(req.error);
      });
      if(value!=="AEX-V8")throw new Error("IndexedDB write/read round-trip mismatch");
      return true;
    } finally {
      db?.close();
      await new Promise(resolve=>{const req=indexedDB.deleteDatabase(name);req.onsuccess=req.onerror=req.onblocked=resolve;});
    }
  }
  async function run(){
    $("compat-run").disabled=true;$("compat-summary").textContent="Checking current browser capabilities…";results.length=0;
    const probeKey="__aex_v8_probe__";
    try{
      add("Secure local origin",!!window.isSecureContext||["localhost","127.0.0.1","::1"].includes(location.hostname),"Origin: "+location.origin+(window.isSecureContext?" · secure context":" · local-origin exception may apply"));
      add("Local storage read/write",(()=>{try{localStorage.setItem(probeKey,"ok");const ok=localStorage.getItem(probeKey)==="ok";localStorage.removeItem(probeKey);return ok;}catch(_){try{localStorage.removeItem(probeKey);}catch(__){}return false;}})(),"Temporary key written, read, and removed.");
      try{await testIndexedDB();add("IndexedDB media storage",true,"Temporary database created, written, read, closed, and deleted.");}catch(e){add("IndexedDB media storage",false,e.message);}
      try{const blob=new Blob(["AEX-V8"]);const value=await blob.text();add("Blob creation and reading",value==="AEX-V8","Blob.text() round-trip completed.");}catch(e){add("Blob creation and reading",false,e.message);}
      add("File API",typeof File==="function"&&typeof FileList!=="undefined","File and FileList constructors: "+typeof File+" / "+typeof FileList+".");
      try{const url=URL.createObjectURL(new Blob(["probe"]));const ok=url.startsWith("blob:");URL.revokeObjectURL(url);add("Object URL preview support",ok,"Blob object URL created and revoked.");}catch(e){add("Object URL preview support",false,e.message);}
      try{const digest=await crypto.subtle.digest("SHA-256",new TextEncoder().encode("AEX-V8"));add("Web Crypto SHA-256",digest.byteLength===32,"SHA-256 digest generated successfully.");}catch(e){add("Web Crypto SHA-256",false,e.message);}
      add("Fetch API",typeof fetch==="function","Fetch API type: "+typeof fetch+".");
      add("Text encoding APIs",typeof TextEncoder==="function"&&typeof TextDecoder==="function","TextEncoder: "+typeof TextEncoder+" · TextDecoder: "+typeof TextDecoder+".");
      add("Responsive viewport metadata",!!document.querySelector('meta[name="viewport"]')?.content.includes("width=device-width"),"Viewport meta tag is present.");
      const mobile=matchMedia("(max-width: 850px)").matches;
      add("Responsive breakpoint API",typeof matchMedia==="function","Current viewport "+innerWidth+"×"+innerHeight+" · mobile/tablet breakpoint: "+(mobile?"active":"inactive"),typeof matchMedia!=="function");
      add("CSS layout engine",getComputedStyle(document.querySelector(".workspace")).display==="grid","Workspace computed display: "+getComputedStyle(document.querySelector(".workspace")).display+".");
      add("Media controls",typeof HTMLMediaElement!=="undefined"&&"canPlayType" in HTMLMediaElement.prototype,"HTMLMediaElement and canPlayType availability checked.",typeof HTMLMediaElement==="undefined");
    }catch(e){add("Compatibility runner",false,e.message);}
    const failed=results.filter(x=>x.status==="FAIL").length,warn=results.filter(x=>x.status==="WARN").length;
    latest={schema:"AEX-BROWSER-COMPATIBILITY-V8",testedAt:new Date().toISOString(),origin:location.origin,userAgent:navigator.userAgent,viewport:{width:innerWidth,height:innerHeight,devicePixelRatio},result:failed?"FAIL":warn?"PASS_WITH_WARNINGS":"PASS",summary:{passed:results.filter(x=>x.status==="PASS").length,failed,warnings:warn,total:results.length},checks:results};
    render(latest);$("compat-run").disabled=false;
  }
  function render(report){
    $("compat-results").replaceChildren();
    report.checks.forEach(c=>{
      const row=document.createElement("div");row.className="compat-result "+(c.status==="PASS"?"pass":c.status==="WARN"?"warning":"fail");
      const mark=document.createElement("span");mark.className="gate-mark";mark.textContent=c.status;
      const body=document.createElement("div"),title=document.createElement("strong"),detail=document.createElement("p");
      title.textContent=c.name;detail.textContent=c.detail;body.append(title,detail);row.append(mark,body);$("compat-results").append(row);
    });
    $("compat-status").textContent=report.result;$("compat-status").className="status "+(report.result==="FAIL"?"gate-blocked":"gate-ready");
    $("compat-timestamp").textContent=new Date(report.testedAt).toLocaleString();
    $("compat-summary").textContent=report.summary.passed+" passed · "+report.summary.failed+" failed · "+report.summary.warnings+" warnings. Device: "+report.viewport.width+"×"+report.viewport.height+" · DPR "+report.viewport.devicePixelRatio+".";
    $("compat-export").disabled=false;
  }
  $("compat-run").addEventListener("click",run);
  $("compat-export").addEventListener("click",()=>{
    if(!latest)return;
    const blob=new Blob([JSON.stringify(latest,null,2)],{type:"application/json"}),url=URL.createObjectURL(blob),a=document.createElement("a");
    a.href=url;a.download="AEX-Browser-Compatibility-V8.json";document.body.append(a);a.click();a.remove();URL.revokeObjectURL(url);
  });
})();