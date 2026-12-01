import test from "node:test";
import assert from "node:assert/strict";
import {createSession} from "./session.mjs";
import {bindVisibility} from "./lifecycle.mjs";
import {runPilot} from "./pilot.mjs";

// Legal Ruy Lopez, closed variation, 20 plies. White to move at each even prefix.
// Return the actual next white move in this line, not a random token.
const line="e2e4 e7e5 g1f3 b8c6 f1b5 a7a6 b5a4 g8f6 e1g1 f8e7 f1e1 b7b5 a4b3 d7d6 c2c3 e8g8 h2h3 c6b8 d2d4 b8d7".split(" ");
function mock({hold=false}={}){
  const commands=[],history=[];let pending=0,max=0,position=[],started=0;
  const worker={onmessage:null,onerror:null,terminate(){commands.push("terminate");},
    postMessage(c){
      commands.push(c);
      if(c==="uci"||c==="isready")queueMicrotask(()=>worker.onmessage?.({data:c==="uci"?"uciok":"readyok"}));
      if(c.startsWith("position startpos"))position=c.split(" ").slice(3);
      if(c.startsWith("go ")){
        history.push([...position]);started++;pending++;max=Math.max(max,pending);
        if(!hold)queueMicrotask(()=>deliver(line[position.length]||"e2e4"));
      }
    }};
  function deliver(move){pending--;worker.onmessage?.({data:"bestmove "+move});}
  return {worker,commands,history,deliver,max:()=>max,started:()=>started,transport:()=>({unavailable:()=>"",createEngine:()=>worker})};
}
const request=(game,ply,context="game",extra={})=>({game,context,moves:line.slice(0,ply),...extra});
const make=(f,extra={})=>createSession({transport:f.transport,timeoutMs:1000,...extra});
async function until(f,n){
  for(let i=0;i<100&&f.started()<n;i++)await new Promise(r=>setImmediate(r));
  assert.equal(f.started(),n);
}
test("100 queued legal full-history requests preserve order, identity and resets",async()=>{
  const f=mock(),s=make(f),requests=[];
  for(let g=0;g<10;g++)for(let p=0;p<20;p+=2)requests.push(request("g"+g,p));
  const results=await Promise.all(requests.map(r=>s.search(r)));
  assert.equal(f.max(),1);
  assert.deepEqual(f.history,requests.map(r=>r.moves));
  assert.deepEqual(results.map(r=>r.id),Array.from({length:100},(_,i)=>i+1));
  assert.deepEqual(results.map(r=>r.move),requests.map(r=>line[r.moves.length]));
  assert.deepEqual(results.map(r=>r.reset),requests.map(r=>r.moves.length===0));
  assert.equal(f.commands.filter(c=>c==="ucinewgame").length,10);s.close();
});
test("identical opening new ID, single/multi undo, alternate branch, switches, context and mode",async()=>{
  const f=mock(),s=make(f);
  const seq=[
    request("a",8),request("b",8),request("b",10),request("b",9),
    request("b",4),
    // A genuine divergence: the earlier third ply differs, despite length +2.
    {...request("b",6),moves:["e2e4","e7e5","f1c4","g8f6","g1f3","b8c6"]},
    request("a",8),request("a",10,"puzzle"),request("a",12,"game"),
    request("a",14,"settings-v2"),request("a",16,"settings-v2",{mode:"adaptive"})];
  const results=[];for(const r of seq)results.push(await s.search(r));
  assert.deepEqual(results.map(r=>r.reset),[true,true,false,true,true,true,true,true,true,true,true]);
  assert.deepEqual(f.history,seq.map(r=>r.moves));s.close();
});
test("actual worker error during search rejects queued work and ignores late result",async()=>{
  const f=mock({hold:true}),s=make(f);
  const a=s.search(request("a",0)),b=s.search(request("a",2));
  const pa=assert.rejects(a,/worker crashed/),pb=assert.rejects(b,/worker crashed/);
  await until(f,1);f.worker.onerror({message:"worker crashed"});
  f.deliver("e2e4");await Promise.all([pa,pb]);
  await assert.rejects(s.search(request("b",0)),/worker crashed/);
  assert.equal(f.started(),1);assert.equal(f.commands.filter(c=>c==="terminate").length,1);
});
test("obsolete bestmove drained, queued old request rejected, new game resets",async()=>{
  const f=mock({hold:true}),s=make(f);
  const a=s.search(request("a",0)),b=s.search(request("a",2));
  const pa=assert.rejects(a,/Stale/),pb=assert.rejects(b,/Stale/);
  await until(f,1);s.invalidate();
  const c=s.search(request("b",2));assert.equal(f.started(),1);
  f.deliver("e2e4");await Promise.all([pa,pb]);await until(f,2);
  f.deliver("g1f3");const result=await c;
  assert.equal(result.move,"g1f3");assert.equal(result.reset,true);s.close();
});
test("visibility transition aborts and invalidates in-flight and queued work",async()=>{
  const f=mock({hold:true}),s=make(f),doc=new EventTarget(),controller=new AbortController(),events=[];
  doc.hidden=false;const unbind=bindVisibility(doc,s,controller,e=>events.push(e),()=>123);
  const a=s.search(request("a",0)),b=s.search(request("a",2));
  const pa=assert.rejects(a,/Stale/),pb=assert.rejects(b,/Stale/);
  await until(f,1);doc.hidden=true;doc.dispatchEvent(new Event("visibilitychange"));
  assert.equal(controller.signal.aborted,true);
  doc.hidden=false;doc.dispatchEvent(new Event("visibilitychange"));
  f.deliver("e2e4");await Promise.all([pa,pb]);
  assert.deepEqual(events.map(e=>e.hidden),[true,false]);assert.equal(f.started(),1);
  unbind();doc.dispatchEvent(new Event("visibilitychange"));assert.equal(events.length,2);
  s.close();
});
test("initial hidden page aborts before engine work",()=>{
  const doc=new EventTarget(),controller=new AbortController();doc.hidden=true;let invalidations=0;
  const unbind=bindVisibility(doc,{invalidate(){invalidations++;}},controller,()=>{});
  assert.equal(invalidations,1);assert.equal(controller.signal.aborted,true);unbind();
});
test("short fixed budgets and insufficient adaptive allowance",async()=>{
  const f=mock(),s=make(f,{now:()=>0});
  assert.equal((await s.search(request("a",0,"game",{mode:"cold",movetimeMs:50,deadlineMs:60}))).requested_ms,50);
  assert.equal((await s.search(request("a",2,"game",{mode:"warm",movetimeMs:100,deadlineMs:110}))).requested_ms,100);
  const r=await s.search(request("a",4,"game",{mode:"adaptive",deadlineMs:50,marginMs:4}));
  assert.equal(r.status,"insufficient_budget");assert.equal(f.started(),2);s.close();
});
test("pilot rejects invalid settings before opening an engine",async()=>{
  await assert.rejects(runPilot({raw:"",emit(){},movetimeMs:75}),/Invalid pilot settings/);
  await assert.rejects(runPilot({raw:"",emit(){},movetimeMs:100,deadlineMs:99}),/Invalid pilot settings/);
});
