// One-click research runner. Serial bounded pilots, no production edits.
import {spawn,spawnSync} from "node:child_process";
import {createRequire} from "node:module";
import {createHash,randomBytes} from "node:crypto";
import {appendFileSync,mkdirSync,readFileSync,writeFileSync,existsSync,rmdirSync} from "node:fs";
import {join,resolve} from "node:path";
import {fileURLToPath} from "node:url";
import {readCorpus} from "./pilot.mjs";
const here=fileURLToPath(new URL(".",import.meta.url));
const root=resolve(here,"../../../../.."),results=join(root,"research","engine","results");
const deps=join(results,"e025-automation-deps"),lock=join(results,"e025-auto.lock");
const version="1.56.1";
const args=process.argv.slice(2);
if(args.length>1||args.some(x=>x!=="--random"))throw Error("Optional argument: --random");
if(Number(process.versions.node.split(".")[0])<22)throw Error("Node 22+ required");
const random=args.includes("--random"),seed=randomBytes(4).readUInt32LE(0);
const plans=[
  {id:"50ms",movetimeMs:50,deadlineMs:60,marginMs:4,orderOffset:1},
  {id:"100ms",movetimeMs:100,deadlineMs:110,marginMs:4,orderOffset:1},
  {id:"tight206",movetimeMs:200,deadlineMs:206,marginMs:2,orderOffset:0}
];
if(random){
  let state=seed;
  for(let i=plans.length-1;i>0;i--){
    state=(Math.imul(state,1664525)+1013904223)>>>0;
    const j=state%(i+1);[plans[i],plans[j]]=[plans[j],plans[i]];
  }
}
const sha=b=>createHash("sha256").update(b).digest("hex");
const stamp=new Date().toISOString().replace(/[:.]/g,"-");
mkdirSync(results,{recursive:true});
if(["magnitude.lock","referee.lock"].some(x=>existsSync(join(results,x))))throw Error("Another research workload is active");
try{mkdirSync(lock);}catch(e){if(e.code==="EEXIST")throw Error("E025 runner already active, or stale lock. Check processes before removing "+lock);throw e;}
const archive=join(results,"e025-auto-"+stamp+"-"+seed.toString(16)+".jsonl");
let server,browser,created=false;
const emit=r=>appendFileSync(archive,JSON.stringify(r)+"\n","utf8");
const runTest=()=>{
  console.log("Running lifecycle regression and stress tests...");
  const t=spawnSync(process.execPath,["--test",join(here,"session.test.mjs"),join(here,"stress.test.mjs")],
    {cwd:root,encoding:"utf8",timeout:30000});
  console.log(t.stdout||"");if(t.stderr)console.error(t.stderr);
  emit({type:"tests",status:t.status,stdout:t.stdout,stderr:t.stderr,error:t.error?.message??null});
  if(t.status!==0||t.error)throw Error("Lifecycle tests failed; timed pilots not started");
};
function loadAutomation(){
  mkdirSync(deps,{recursive:true});
  const require=createRequire(join(deps,"package.json"));
  let installed=false;
  try{installed=require("playwright-core/package.json").version===version;}catch{}
  if(!installed){
    console.log("First use: installing pinned Playwright Core into ignored research results...");
    // No browser download or package scripts. Use installed Edge or Chrome.
    // Set cwd via spawn options; npm sees a relative prefix, so cmd.exe never
    // receives an absolute path or nested quotes (including paths with spaces).
    const npmArgs=["install","--prefix",".","--no-save","--package-lock=false","--ignore-scripts","--no-audit","--no-fund","playwright-core@"+version];
    const options={stdio:"inherit",timeout:180000,cwd:deps};
    const n=process.platform==="win32"?
      spawnSync("cmd.exe",["/d","/s","/c","npm.cmd "+npmArgs.join(" ")],options):
      spawnSync("npm",npmArgs,options);
    if(n.status!==0||n.error)throw Error("Playwright setup failed: "+(n.error?.message??n.status));
  }
  if(require("playwright-core/package.json").version!==version)throw Error("Unexpected automation dependency version");
  return require("playwright-core").chromium;
}
async function launch(chromium){
  const errors=[];
  for(const channel of ["msedge","chrome"]){
    try{return {browser:await chromium.launch({channel,headless:true,timeout:30000}),channel};}
    catch(e){errors.push(channel+": "+e.message);}
  }
  throw Error("Installed Edge or Chrome required. "+errors.join("\n"));
}
function startServer(){
  return new Promise((resolve,reject)=>{
    let buffer="",done=false;
    const finish=(error,url)=>{if(done)return;done=true;clearTimeout(timer);error?reject(error):resolve(url);};
    const timer=setTimeout(()=>finish(Error("Research server startup timeout")),15000);
    server=spawn(process.execPath,[join(here,"serve.mjs")],{cwd:root,env:{...process.env,E025_PORT:"0"},stdio:["ignore","pipe","pipe"]});
    server.on("error",e=>finish(e));server.on("exit",code=>finish(Error("Research server exited "+code)));
    server.stderr.on("data",b=>console.error(String(b)));
    server.stdout.on("data",b=>{buffer+=String(b);const m=buffer.match(/http:\/\/127\.0\.0\.1:(\d+)/);if(m)finish(null,m[0]);});
  });
}
async function pilot(plan,url,raw,corpusHash){
  const context=await browser.newContext();
  let count=0,gates=0,summary=false,errors=0,timer;
  emit({type:"pilot_start",pilot:plan.id,settings:plan});
  try{
    const page=await context.newPage();
    await page.exposeBinding("recordE025",(_source,r)=>{
      emit({type:"pilot_record",pilot:plan.id,record:r});
      if(r.type==="gate"){gates++;console.log(plan.id+" gate "+gates+"/10");}
      if(r.type==="reply"){count++;if(count%18===0)console.log(plan.id+" searches "+count+"/180");}
      if(r.type==="summary")summary=true;
      if(r.type==="error")errors++;
    });
    page.on("pageerror",e=>emit({type:"page_error",pilot:plan.id,message:e.message}));
    await page.goto(url,{waitUntil:"load",timeout:30000});
    if(!await page.evaluate(()=>crossOriginIsolated&&!!globalThis.StockfishWeb))throw Error("Browser isolation or adapter missing");
    const execution=page.evaluate(async({plan,raw,corpusHash})=>{
      const {runPilot}=await import("/pilot.mjs");
      const {createSession}=await import("/session.mjs");
      const {bindVisibility}=await import("/lifecycle.mjs");
      const pending=[],session=createSession(),controller=new AbortController();
      const emit=r=>pending.push(window.recordE025(r));
      const unbind=bindVisibility(document,session,controller,emit);
      try{await runPilot({raw,sha256:corpusHash,emit,session,signal:controller.signal,...plan});}
      catch(e){emit({type:"error",message:String(e)});throw e;}
      finally{unbind();session.close();await Promise.all(pending);}
    },{plan,raw,corpusHash});
    await Promise.race([execution,new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error("Pilot wall-time cap exceeded")),300000);})]);
    if(!summary||errors||count!==180||gates!==10)throw Error("Incomplete pilot");
    emit({type:"pilot_end",pilot:plan.id,status:"complete",gates,timed_searches:count});
  }finally{clearTimeout(timer);await context.close();}
}
try{
  writeFileSync(archive,"",{flag:"wx"});created=true;
  console.log("Archive: "+archive);
  emit({type:"automation_manifest",schema:"e025-auto-v1",mode:random?"random":"incremental",
    seed,plans,planned_searches:600,node:process.version,platform:process.platform,arch:process.arch,
    automation_version:version,headless:true,started_at:new Date().toISOString()});
  runTest();
  const corpus=readFileSync(join(results,"e025-referee-positions.jsonl"));
  const raw=corpus.toString("utf8"),corpusHash=sha(corpus);
  readCorpus(raw);
  const assets={};
  for(const p of ["app/vendor/engine-adapter.js","app/engine/sf_19_smallnet.js","app/engine/sf_19_smallnet.wasm",
    "app/engine/sf_19_smallnet_relaxed-simd.js","app/engine/sf_19_smallnet_relaxed-simd.wasm","app/engine/nn-61e7af4bb97d.nnue"]){
    const path=join(root,p);if(!existsSync(path))throw Error("Missing engine asset: "+p+"; use repository fetch-engine setup");
    assets[p]=sha(readFileSync(path));
  }
  emit({type:"inputs",corpus_sha256:corpusHash,assets});
  const chromium=loadAutomation(),launched=await launch(chromium);browser=launched.browser;
  emit({type:"browser",channel:launched.channel,version:browser.version(),headless:true});
  const url=await startServer();
  for(const plan of plans){console.log("Starting "+plan.id+"...");await pilot(plan,url,raw,corpusHash);}
  emit({type:"automation_summary",status:"complete",pilots:3,gate_searches:60,timed_searches:540,finished_at:new Date().toISOString()});
  console.log("Complete. Upload: "+archive);
}catch(e){
  if(created)emit({type:"automation_error",message:String(e),finished_at:new Date().toISOString()});
  console.error(e);process.exitCode=1;
}finally{
  try{await browser?.close();}finally{server?.kill();rmdirSync(lock);}
}
