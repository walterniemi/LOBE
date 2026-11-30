// UCI client for the existing LobbyChess StockfishWeb browser adapter.
// The HTTP server only delivers static engine assets. No search is sent to it.
const UCI_MOVE=/^[a-h][1-8][a-h][1-8][qrbn]?$/;
export function createLocalEngine({transport=()=>globalThis.StockfishWeb, timeoutMs=60000}={}){
  let worker=null, receive=null, booted=false, failure=null, chain=Promise.resolve();
  function fail(error){
    failure=error instanceof Error?error:new Error(String(error));
    if(receive)receive(null,failure);
    if(worker)worker.terminate();
    return failure;
  }
  function waitFor(predicate,send){
    return new Promise((resolve,reject)=>{
      const finish=(value,error)=>{
        clearTimeout(timer); receive=null;
        if(error)reject(error);else resolve(value);
      };
      const timer=setTimeout(()=>{fail(new Error("Local engine timed out. Reload the page before retrying."));},timeoutMs);
      receive=(line,error)=>{
        if(error){finish(null,error);return;}
        try{const result=predicate(line);if(result!==undefined)finish(result);}
        catch(e){finish(null,e);}
      };
      try{send();}catch(e){fail(e);}
    });
  }
  async function boot(){
    if(failure)throw failure;
    if(booted)return;
    const api=transport();
    if(!api)throw Error("Stockfish adapter did not load.");
    const why=api.unavailable();
    if(why)throw Error(why);
    worker=api.createEngine();
    worker.onmessage=e=>receive?.(String(e.data).trim());
    worker.onerror=e=>fail(new Error(e?.message||String(e)));
    try{
      await waitFor(line=>line==="uciok"?true:undefined,()=>worker.postMessage("uci"));
      await waitFor(line=>line==="readyok"?true:undefined,()=>{
        worker.postMessage("setoption name Threads value 1");
        worker.postMessage("setoption name Hash value 32");
        worker.postMessage("setoption name UCI_LimitStrength value false");
        worker.postMessage("isready");
      });
      booted=true;
    }catch(e){throw failure||fail(e);}
  }
  function enqueue(job){
    const result=chain.then(async()=>{if(failure)throw failure;await boot();return job();});
    chain=result.catch(()=>{});
    return result;
  }
  function play(moves,{movetimeMs=300}={}){
    if(!Array.isArray(moves)||!moves.every(m=>typeof m==="string"&&UCI_MOVE.test(m)))return Promise.reject(new TypeError("Invalid UCI history"));
    if(!Number.isInteger(movetimeMs)||movetimeMs<50||movetimeMs>2000)return Promise.reject(new TypeError("Invalid local search budget"));
    const position="position startpos"+(moves.length?" moves "+moves.join(" "):"");
    return enqueue(async()=>{
      await waitFor(line=>line==="readyok"?true:undefined,()=>{
        worker.postMessage("ucinewgame");
        worker.postMessage("setoption name MultiPV value 1");
        worker.postMessage("isready");
      });
      return waitFor(line=>{
        if(!line.startsWith("bestmove "))return undefined;
        const move=line.split(/\s+/)[1];
        if(move==="(none)"||move==="0000")return null;
        if(!UCI_MOVE.test(move))throw Error("Invalid move returned by Stockfish");
        return move;
      },()=>{worker.postMessage(position);worker.postMessage("go movetime "+movetimeMs);});
    });
  }
  return {play};
}
// One shared transport; all searches are serialized across screen changes.
export const localEngine=createLocalEngine();
