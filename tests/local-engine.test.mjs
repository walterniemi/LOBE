import test from "node:test";
import assert from "node:assert/strict";
import {createLocalEngine} from "../app/services/local-engine.mjs";

function fake({reply="e7e5",silent=false}={}){
  const commands=[];
  const worker={onmessage:null,onerror:null,terminate(){commands.push("terminated");},
    postMessage(cmd){
      commands.push(cmd);
      if(silent)return;
      let response=cmd==="uci"?"uciok":cmd==="isready"?"readyok":cmd.startsWith("go ")?"bestmove "+reply:null;
      if(response)queueMicrotask(()=>worker.onmessage?.({data:response}));
    }};
  return {commands,api:{unavailable:()=>"",createEngine:()=>worker}};
}
test("local UCI handshake and full move history",async()=>{
  const f=fake(),e=createLocalEngine({transport:()=>f.api,timeoutMs:1000});
  assert.equal(await e.play(["e2e4"]),"e7e5");
  assert.ok(f.commands.includes("setoption name Threads value 1"));
  assert.ok(f.commands.includes("position startpos moves e2e4"));
  assert.ok(f.commands.includes("go movetime 300"));
});
test("queued searches remain sequential",async()=>{
  const f=fake(),e=createLocalEngine({transport:()=>f.api,timeoutMs:1000});
  await Promise.all([e.play(["e2e4"]),e.play(["d2d4"])]);
  assert.equal(f.commands.filter(c=>c==="uci").length,1);
  assert.deepEqual(f.commands.filter(c=>c.startsWith("position ")),["position startpos moves e2e4","position startpos moves d2d4"]);
});
test("reject malformed history and unsupported browsers",async()=>{
  const e=createLocalEngine({transport:()=>({unavailable:()=>"Needs isolation"})});
  await assert.rejects(e.play(["e2e4\nquit"]),TypeError);
  await assert.rejects(e.play(["e2e4"]),/Needs isolation/);
});
test("timeout fails closed instead of mixing search responses",async()=>{
  const f=fake({silent:true}),e=createLocalEngine({transport:()=>f.api,timeoutMs:10});
  await assert.rejects(e.play(["e2e4"]),/timed out/);
  await assert.rejects(e.play(["d2d4"]),/timed out/);
  assert.ok(f.commands.includes("terminated"));
});
