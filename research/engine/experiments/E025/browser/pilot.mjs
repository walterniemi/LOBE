// Run one condition at a time on one page-owned StockfishWeb adapter.
import {createSession,MODES} from "./session.mjs";
export function readCorpus(raw){
  const rows=raw.split(/\r?\n/).filter(x=>x.trim()).map(JSON.parse);
  const groups=new Map(),ids=new Set(),sourceIds=new Set();
  for(const row of rows){
    if(typeof row.id!=="string"||ids.has(row.id)||typeof row.source_position_id!=="string"||
      typeof row.game_sha256!=="string"||row.root_fen!=="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"||
      !Array.isArray(row.history)||!row.history.every(x=>typeof x==="string"&&/^[a-h][1-8][a-h][1-8][qrbn]?$/.test(x))||
      row.source_ply!==row.history.length||typeof row.fen!=="string")throw Error("Invalid corpus row");
    ids.add(row.id);
    const g=groups.get(row.source_position_id)||[];g.push(row);groups.set(row.source_position_id,g);
  }
  if(groups.size!==10)throw Error("Expected ten E025 games");
  let white=0;
  for(const g of groups.values()){
    g.sort((a,b)=>a.reply-b.reply);
    if(g.length!==6||sourceIds.has(g[0].game_sha256))throw Error("Expected six replies and distinct games");
    sourceIds.add(g[0].game_sha256);
    white+=Number(g[0].history.length%2===0);
    for(let i=0;i<g.length;i++){
      const r=g[i],p=g[i-1];
      if(r.reply!==i+1||r.game_sha256!==g[0].game_sha256||
        (p&&(r.history.length!==p.history.length+2||!p.history.every((m,j)=>m===r.history[j]))))
        throw Error("Nonconsecutive history");
    }
  }
  if(white!==5)throw Error("Expected balanced sides");
  return [...groups.values()].sort((a,b)=>a[0].source_position_id.localeCompare(b[0].source_position_id));
}
export function signature(r){
  // Ignore wall-clock, NPS, hashfull and other volatile fields.
  const lines=r.info.map(x=>x.line.match(/^info depth (\d+) seldepth (\d+).*? score (cp|mate) (-?\d+)( lowerbound| upperbound)?.*? nodes (\d+).*? pv (.+)$/))
    .filter(Boolean).map(m=>m.slice(1));
  if(!lines.length||!lines.some(l=>Number(l[5])>=100000))throw Error("Missing fixed-node evidence");
  return JSON.stringify([r.move,lines]);
}
export async function runPilot({raw,sha256,emit,progress=()=>{},session=createSession(),deadlineMs=220,marginMs=5}){
  const groups=readCorpus(raw);
  emit({type:"manifest",schema:"e025-browser-v1",corpus_sha256:sha256,games:10,replies:6,
    conditions:MODES,engine:"StockfishWeb SF19 smallnet",threads:1,hash_mib:32,
    fixed_movetime_ms:200,adaptive_deadline_ms:deadlineMs,margin_ms:marginMs,
    planned_gate_searches:20,planned_timed_searches:180,
    user_agent:globalThis.navigator?.userAgent??null,cross_origin_isolated:globalThis.crossOriginIsolated??null,
    relaxed_simd:globalThis.StockfishWeb?.relaxed?.()??null});
  try{
    await session.prepare();
    for(const g of groups){
      const p=g[0],game=p.source_position_id;
      const results={};
      for(const mode of ["cold","warm"]){
        session.invalidate();
        results[mode]=await session.search({game,context:"gate-"+mode,mode,moves:p.history,nodes:100000});
      }
      const passed=signature(results.cold)===signature(results.warm);
      emit({type:"gate",position:p,results,passed});
      if(!passed)throw Error("Fixed-node gate failed: "+game);
    }
    let count=0;
    for(let i=0;i<groups.length;i++){
      const g=groups[i],game=g[0].source_position_id;
      const order=MODES.slice(i%3).concat(MODES.slice(0,i%3));
      for(const mode of order){
        session.invalidate();
        for(const p of g){
          const result=await session.search({game,context:mode,mode,moves:p.history,deadlineMs,marginMs});
          emit({type:"reply",position:p,condition:mode,result});
          progress(++count,180);
        }
      }
    }
    emit({type:"summary",gate_searches:20,timed_searches:180});
  }finally{session.close();}
}
