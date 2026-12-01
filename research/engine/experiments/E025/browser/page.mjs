import {runPilot} from "./pilot.mjs";
const $=id=>document.getElementById(id),records=[];
$("run").onclick=async()=>{
  const file=$("corpus").files[0];
  const deadlineMs=Number($("deadline").value),marginMs=Number($("margin").value);
  if(!file||!Number.isInteger(deadlineMs)||deadlineMs<200||deadlineMs>2500||
    !Number.isInteger(marginMs)||marginMs<0||marginMs>=deadlineMs){$("status").textContent="Select corpus and valid deadline/reserve.";return;}
  $("run").disabled=true;$("status").textContent="Loading corpus and engine; fixed-node gates first.";
  const visibility=()=>records.push({type:"visibility",hidden:document.hidden,host_ms:performance.now()});
  document.addEventListener("visibilitychange",visibility);
  try{
    const bytes=await file.arrayBuffer();
    const sha256=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),x=>x.toString(16).padStart(2,"0")).join("");
    await runPilot({raw:new TextDecoder().decode(bytes),sha256,deadlineMs,marginMs,
      emit:r=>{records.push(r);$("save").disabled=false;},
      progress:(n,total)=>$("status").textContent=n+"/"+total+" timed searches completed"});
    $("status").textContent="Completed. Export JSONL.";
  }catch(e){records.push({type:"error",message:String(e)});$("status").textContent=String(e)+"; export partial archive and reload.";$("save").disabled=false;}
  finally{document.removeEventListener("visibilitychange",visibility);}
};
$("save").onclick=()=>{
  const url=URL.createObjectURL(new Blob([records.map(r=>JSON.stringify(r)).join("\n")+"\n"],{type:"application/x-ndjson"}));
  const a=document.createElement("a");a.href=url;a.download="e025-browser-pilot.jsonl";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
};
