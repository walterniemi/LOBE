import test from "node:test";
import assert from "node:assert/strict";
import { OPENING_DEMO, DEMO_POSITION_GAMES, arrowRows, metric, squareCenter } from "../shared/opening-arrows.mjs";
test("fixture counts reconcile and popularity stays relative to total",()=>{
  for(const r of OPENING_DEMO) assert.equal(r.white_wins+r.draws+r.black_wins,r.games);
  assert.equal(metric(OPENING_DEMO[0],"popular","w",DEMO_POSITION_GAMES),46);
  assert.equal(metric(OPENING_DEMO[0],"wins","w",DEMO_POSITION_GAMES),38);
  assert.equal(metric(OPENING_DEMO[0],"wins","b",DEMO_POSITION_GAMES),27);
  assert.equal(metric(OPENING_DEMO[0],"score","w",DEMO_POSITION_GAMES),55.5);
});
test("arrow width follows metric ordering and stays bounded",()=>{
  for(const mode of ["popular","wins","score","rating"]){
    const a=arrowRows(OPENING_DEMO,mode,"w",DEMO_POSITION_GAMES);
    assert.equal(a.length,5);
    for(let i=0;i<a.length;i++){assert.ok(a[i].width>=0.07&&a[i].width<=0.3100001);if(i)assert.ok(a[i-1].width>=a[i].width);}
  }
  assert.equal(arrowRows(OPENING_DEMO,"popular","w",DEMO_POSITION_GAMES)[0].san,"e4");
  assert.equal(arrowRows(OPENING_DEMO,"rating","w",DEMO_POSITION_GAMES)[0].san,"Nf3");
  assert.equal(metric({games:0},"wins","w",100),null);
});
test("arrow centers flip with board orientation",()=>{
  assert.deepEqual(squareCenter("e2"),[4.5,6.5]);
  assert.deepEqual(squareCenter("e2",true),[3.5,1.5]);
});
