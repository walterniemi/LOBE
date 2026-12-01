import test from "node:test";
import assert from "node:assert/strict";
import {createSession,continuation,allocation} from "./session.mjs";
function fake({hold=false,invalid=false}={}){
  const commands=[];let pending=0,max=0;
  const worker={onmessage:null,onerror:null,terminate(){commands.push("terminate");},
    postMessage(c){
      commands.push(c);
      let line=c==="uci"?"uciok":c==="isready"?"readyok":null;
      if(c.startsWith("go ")){pending++;max=Math.max(max,pending);if(!hold)line="bestmove "+(invalid?"bad":"e7e5");}
      if(line)queueMicrotask(()=>{if(line.startsWith("bestmove"))pending--;worker.onmessage?.({data:line});});
    }};
  return {worker,commands,api:{unavailable:()=>"",createEngine:()=>worker},max:()=>max};
}
const req=(moves,extra={})=>({game:"g",context:"play",moves,...extra});
const engine=f=>createSession({transport:()=>f.api,timeoutMs:1000});
test("first reply resets, legal history extension retains, cold always resets",async()=>{
  const f=fake(),s=engine(f);
  assert.equal((await s.search(req(["e2e4"]))).reset,true);
  assert.equal((await s.search(req(["e2e4","e7e5","g1f3"]))).reset,false);
  assert.equal((await s.search(req(["e2e4","e7e5","g1f3","b8c6","f1b5"],{mode:"cold"}))).reset,true);
  assert.equal(f.commands.filter(c=>c==="ucinewgame").length,2);s.close();
});
test("undo, divergent history, identity and context changes reset",async()=>{
  const f=fake(),s=engine(f);
  for(const r of [req(["e2e4","e7e5","g1f3"]),req(["e2e4"]),req(["d2d4","d7d5","c2c4"]),
    req(["d2d4","d7d5","c2c4","e7e6","b1c3"],{game:"new"}),req(["e2e4"],{game:"new",context:"puzzle"}),
    req(["e2e4","e7e5","g1f3"],{game:"new",context:"settings-v2"})])
    assert.equal((await s.search(r)).reset,true);
  s.close();
});
test("concurrent requests serialized, input history snapshotted",async()=>{
  const f=fake(),s=engine(f),moves=["e2e4"];
  const a=s.search(req(moves));moves[0]="d2d4";
  const b=s.search(req(["e2e4","e7e5","g1f3"]));
  assert.deepEqual((await Promise.all([a,b])).map(x=>x.reset),[true,false]);
  assert.equal(f.max(),1);assert.ok(f.commands.includes("position startpos moves e2e4"));s.close();
});
test("invalidating in-flight result drains it; queued old request rejected",async()=>{
  const f=fake({hold:true}),s=engine(f);
  const a=s.search(req(["e2e4"])),b=s.search(req(["e2e4","e7e5","g1f3"]));
  const pa=assert.rejects(a,/Stale/),pb=assert.rejects(b,/Stale/);
  while(!f.commands.some(c=>c.startsWith("go ")))await new Promise(r=>setImmediate(r));
  s.invalidate();f.worker.onmessage({data:"bestmove e7e5"});await Promise.all([pa,pb]);
  const c=s.search(req(["d2d4"],{game:"next"}));
  while(f.commands.filter(c=>c.startsWith("go ")).length<2)await new Promise(r=>setImmediate(r));
  f.worker.onmessage({data:"bestmove d7d5"});assert.equal((await c).reset,true);s.close();
});
test("worker error poisons session, invalid bestmove fails closed",async()=>{
  const f=fake({invalid:true}),s=engine(f);
  await assert.rejects(s.search(req(["e2e4"])),/Invalid/);
  await assert.rejects(s.search(req(["d2d4"])),/Invalid/);
  assert.equal(f.commands.filter(c=>c==="uci").length,1);
});
test("timeout poisons session",async()=>{
  const f=fake({hold:true}),s=createSession({transport:()=>f.api,timeoutMs:10});
  await assert.rejects(s.search(req(["e2e4"])),/timeout/);
  await assert.rejects(s.search(req(["d2d4"])),/timeout/);
});
test("adaptive budget floors remaining time and reserves margin",async()=>{
  assert.equal(allocation(218.9,5),213);assert.equal(allocation(40,5),35);
  const f=fake(),s=createSession({transport:()=>f.api,now:()=>0});
  assert.equal((await s.search(req(["e2e4"],{mode:"adaptive",deadlineMs:220}))).requested_ms,215);
  assert.ok(f.commands.includes("go movetime 215"));s.close();
});
test("invalid history rejected before worker starts; strict two-ply extension",async()=>{
  const f=fake(),s=engine(f);
  await assert.rejects(s.search(req(["e2e4\nquit"])),TypeError);
  assert.equal(f.commands.length,0);
  assert.equal(continuation(req(["e2e4"]),req(["e2e4"])),false);
  s.close();
});
