import {runPilot} from "./pilot.mjs";
import {createSession} from "./session.mjs";
import {bindVisibility} from "./lifecycle.mjs";
const $=id=>document.getElementById(id),records=[];
$("run").onclick=async()=>{
  const file=$("corpus").files[0];
  const deadlineMs=Number($("deadline").value),marginMs=Number($("margin").value);
  const movetimeMs=Number($("budget").value),orderOffset=Number($("order").value);
  if(!file||![50,100,200].includes(movetimeMs)||![0,1,2].includes(orderOffset)||!Number.isInteger(deadlineMs)||deadlineMs<movetimeMs||deadlineMs>2500||
    !Number.isInteger(marginMs)||marginMs<0||marginMs>=deadlineMs){$("status").textContent="Select corpus and valid deadline/reserve.";return;}
  $("run").disabled=true;$("status").textContent="Loading corpus and engine; fixed-node gates first.";
  const session=createSession(),controller=new AbortController();
  const unbind=bindVisibility(document,session,controller,r=>records.push(r));
  try{
    const bytes=await file.arrayBuffer();
    const sha256=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),x=>x.toString(16).padStart(2,"0")).join("");
    await runPilot({raw:new TextDecoder().decode(bytes),sha256,deadlineMs,marginMs,movetimeMs,orderOffset,session,signal:controller.signal,
      emit:r=>{records.push(r);$("save").disabled=false;},
      progress:(n,total)=>$("status").textContent=n+"/"+total+" timed searches completed"});
    $("status").textContent="Completed. Export JSONL.";
  }catch(e){records.push({type:"error",message:String(e)});$("status").textContent=String(e)+"; export partial archive and reload.";$("save").disabled=false;}
  finally{unbind();session.close();}
};
$("save").onclick=()=>{
  const url=URL.createObjectURL(new Blob([records.map(r=>JSON.stringify(r)).join("\n")+"\n"],{type:"application/x-ndjson"}));
  const a=document.createElement("a");a.href=url;const m=records.find(r=>r.type==="manifest");a.download=m?
    "e025-browser-"+m.fixed_movetime_ms+"ms-d"+m.adaptive_deadline_ms+"-r"+m.margin_ms+"-o"+m.order_offset+".jsonl":"e025-browser-partial.jsonl";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
};
