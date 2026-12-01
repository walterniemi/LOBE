// Research-only UCI session. One adapter handle per page; never reattach after failure.
const MOVE=/^[a-h][1-8][a-h][1-8][qrbn]?$/;
export const MODES=["cold","warm","adaptive"];
export function continuation(previous,next){
  return !!previous && previous.game===next.game && previous.context===next.context && previous.mode===next.mode &&
    next.moves.length===previous.moves.length+2 &&
    previous.moves.every((m,i)=>m===next.moves[i]);
}
export function allocation(remaining,margin=5){
  return Math.min(2000,Math.floor(remaining-margin));
}
export function createSession({transport=()=>globalThis.StockfishWeb,now=()=>performance.now(),timeoutMs=60000}={}){
  let worker,booted=false,failed=null,receive=null,previous=null,epoch=0,chain=Promise.resolve(),serial=0;
  function fail(e){
    if(failed)return failed;
    failed=e instanceof Error?e:Error(String(e));
    previous=null;epoch++;
    receive?.(null,failed);
    try{worker?.terminate();}catch{}
    return failed;
  }
  function wait(predicate,send){
    return new Promise((resolve,reject)=>{
      let done=false;
      function finish(value,error){
        if(done)return;done=true;clearTimeout(timer);receive=null;
        error?reject(error):resolve(value);
      }
      const timer=setTimeout(()=>fail(Error("UCI timeout; reload research page")),timeoutMs);
      receive=(line,error)=>{
        if(error)return finish(null,error);
        try{const v=predicate(line);if(v!==undefined)finish(v);}
        catch(e){fail(e);}
      };
      try{send();}catch(e){fail(e);}
    });
  }
  const post=cmd=>worker.postMessage(cmd);
  async function boot(){
    if(booted)return;
    const api=transport();
    if(!api)throw Error("Stockfish adapter unavailable");
    const why=api.unavailable();if(why)throw Error(why);
    worker=api.createEngine();
    worker.onmessage=e=>receive?.(String(e.data).trim());
    worker.onerror=e=>fail(Error(e?.message||String(e)));
    await wait(l=>l==="uciok"?true:undefined,()=>post("uci"));
    await wait(l=>l==="readyok"?true:undefined,()=>{
      for(const command of ["setoption name Threads value 1","setoption name Hash value 32",
        "setoption name MultiPV value 1","setoption name UCI_LimitStrength value false",
        "setoption name Ponder value false","isready"])post(command);
    });
    booted=true;
  }
  function enqueue(job){
    const result=chain.then(async()=>{if(failed)throw failed;return job();});
    chain=result.catch(()=>{});return result;
  }
  function prepare(){
    return enqueue(async()=>{try{await boot();}catch(e){throw fail(e);}});
  }
  function invalidate(){epoch++;previous=null;}
  function search(request){
    const {game,context,mode="warm",movetimeMs=200,deadlineMs=220,marginMs=5,nodes=null}=request;
    if(typeof game!=="string"||!game||typeof context!=="string"||!context||
      !Array.isArray(request.moves)||!request.moves.every(m=>typeof m==="string"&&MOVE.test(m))||
      !MODES.includes(mode)||!Number.isInteger(movetimeMs)||movetimeMs<50||movetimeMs>2000||
      !Number.isInteger(deadlineMs)||deadlineMs<50||deadlineMs>2500||
      !Number.isInteger(marginMs)||marginMs<0||marginMs>=deadlineMs||
      (nodes!==null&&(!Number.isSafeInteger(nodes)||nodes<=0||mode==="adaptive")))
      return Promise.reject(TypeError("Invalid search request"));
    const next={game,context,mode,moves:[...request.moves]},generation=epoch,id=++serial,submitted=now();
    const assertCurrent=()=>{if(generation!==epoch)throw Error("Stale search request");};
    return enqueue(async()=>{
      assertCurrent();
      try{
        await boot();assertCurrent();
        const started=now(),reset=mode==="cold"||!continuation(previous,next);
        // Context includes condition, engine configuration, puzzle/game identity.
        if(reset){
          previous=null;
          await wait(l=>l==="readyok"?true:undefined,()=>{post("ucinewgame");post("isready");});
        }
        assertCurrent();
        post("position startpos"+(next.moves.length?" moves "+next.moves.join(" "):""));
        const goAt=now();
        const budget=mode==="adaptive"?allocation(deadlineMs-(goAt-submitted),marginMs):movetimeMs;
        if(nodes===null&&budget<50){
          previous=null;
          return {id,status:"insufficient_budget",reset,queue_ms:started-submitted,elapsed_ms:now()-submitted};
        }
        const lines=[];
        const best=await wait(line=>{
          if(line.startsWith("info "))lines.push({host_ms:now()-submitted,line});
          if(!line.startsWith("bestmove "))return undefined;
          const m=line.split(/\s+/)[1];
          if(!MOVE.test(m))throw Error("Invalid or missing bestmove");
          return m;
        },()=>post(nodes===null?"go movetime "+budget:"go nodes "+nodes));
        const end=now();
        assertCurrent();
        previous=next;
        return {id,status:"ok",move:best,reset,mode,requested_ms:nodes===null?budget:null,
          requested_nodes:nodes,queue_ms:started-submitted,prep_ms:goAt-started,
          search_host_ms:end-goAt,elapsed_ms:end-submitted,over_deadline:end-submitted>deadlineMs,
          info:lines};
      }catch(e){
        // Invalidation does not interrupt the wire protocol: consume bestmove first.
        // All other protocol failures poison the page; adapter terminate is not destruction.
        if(generation!==epoch&&!failed)throw e;
        throw fail(e);
      }
    });
  }
  return {prepare,search,invalidate,close(){fail(Error("Session closed"));}};
}
