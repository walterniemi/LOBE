// Headless adapter to the exact LobbyChess production classifier and score model.
// Explicit color and real initial evaluation for FEN-started engine games.
"use strict";
const fs=require("fs"), path=require("path"), crypto=require("crypto");
const p=JSON.parse(fs.readFileSync(path.join(__dirname,"provenance.json"),"utf8"));
function gitBlob(raw) {
  return crypto.createHash("sha1").update("blob "+raw.length+"\0").update(raw).digest("hex");
}
function check(file,want) {
  const bytes=fs.readFileSync(file);
  // Git may check text out with CRLF on Windows.
  const lf=Buffer.from(bytes.toString("utf8").replace(/\r\n/g,"\n"),"utf8");
  if(gitBlob(bytes)!==want && gitBlob(lf)!==want) throw Error("Source identity mismatch: "+file);
}
for(const name of Object.keys(p.files)) check(path.join(__dirname,name),p.files[name].git_blob);
const chessFile=path.resolve(process.argv[2]||"");
check(chessFile,p.chess_dependency.git_blob);
global.Chess=require(chessFile).Chess;
if(typeof global.Chess!=="function") throw Error("Missing compatible chess.js");
const MG=require("./vendor/move_classifier.js");
require("./vendor/game_score.js");
const GS=global.GameScore;
const input=JSON.parse(fs.readFileSync(0,"utf8"));
const positions=input.positions, moves=input.moves;
const qualified=i=>positions[i] && positions[i].qualified && positions[i].pvs && positions[i].pvs.length;
const top=i=>positions[i].pvs[0];
const records=[];
const gradeRows=Array(moves.length).fill(null);
for(let i=0;i<moves.length;i++){
  if(!qualified(i)||!qualified(i+1)) continue;
  const m=moves[i], before=top(i), after=top(i+1), prev=moves[i-1];
  const args={evalBefore:before.cp,evalAfter:after.cp,evalBeforeStr:before.score,
    evalAfterStr:after.score,bestUci:before.uci,playedUci:m.uci,beforeFen:m.beforeFen,afterFen:m.afterFen,
    prevMoveUci:prev?.uci,prevMoveWasCapture:prev?.capture};
  if(i>0&&qualified(i-1))args.prevEvalCp=top(i-1).cp;
  if(positions[i].pvs.length>1)args.secondBestCp=positions[i].pvs[1].cp;
  const c=MG.classify(args);
  if(!c.grade) continue;
  const rec={...c,moveIndex:i,moveSan:m.san,uci:m.uci,fenBefore:m.beforeFen,fenAfter:m.afterFen,
    provisionalSpecial:c.special,provisionalSpecialReason:c.specialReason,
    drawResource:c.debug?.drawResource||null,rawCpChange:before.mate===null&&after.mate===null?before.cp+after.cp:null,
    playedRank:positions[i].pvs.findIndex(x=>x.uci===m.uci)+1||null,
    beforeDepth:positions[i].depth,afterDepth:positions[i+1].depth,
    bestUci:before.uci,pvsBefore:positions[i].pvs,pvsAfter:positions[i+1].pvs};
  records.push(rec);
}
for(const r of MG.reconcileGame(records)) gradeRows[r.moveIndex]=r;
const stats=GS.moveStats(gradeRows,i=>moves[i].side);
// No opening-book lookup: zero book counts mean unavailable, not out-of-book.
for(const side of ["white","black"]){delete stats[side].bookMoves;delete stats[side].leftBook;}
let accuracy=null, phases=null;
if(moves.length && Array.from({length:moves.length+1},(_,i)=>!!qualified(i)).every(Boolean)){
  // GS.combine uses row parity and array index, so assign explicit color parity
  // while preserving chronological order. The first before score is measured.
  const rows=moves.map((m,i)=>{
    const after=top(i+1).cp*(m.side==="white"?-1:1);
    const before=top(i).cp*(m.side==="white"?1:-1);
    const lost=m.side==="white"?GS.winPct(before)-GS.winPct(after):GS.winPct(after)-GS.winPct(before);
    return {ply:i+(moves[0].side==="black"?1:0),acc:GS.moveAcc(lost),win:GS.winPct(after)};
  });
  const division=GS.divide([moves[0].beforeFen,...moves.map(m=>m.afterFen)].map(GS.fromFen));
  accuracy={}; phases={};
  for(const [side,parity] of [["white",0],["black",1]]){
    const c=GS.combine(rows,parity);
    accuracy[side]=c&&c.moves>=GS.MIN_MOVES?c.accuracy:null;
    phases[side]={};
    for(const phase of GS.PHASES){
      const offset=moves[0].side==="black"?1:0;
      const v=GS.combine(rows,parity,j=>GS.phaseOfMove(division,j-offset)===phase);
      phases[side][phase]=v?{moves:v.moves,accuracy:v.moves>=3?v.accuracy:null}:null;
    }
  }
}
process.stdout.write(JSON.stringify({grades:gradeRows,stats,accuracy,phases,
  warnings:["No master opening-book lookup; special badges not independently verified.",
    "Accuracy uses actual start FEN/score and mover color; human Game Rating deliberately omitted.",
    "Only qualified position pairs graded; free-root before/after is not a same-root forced D30 comparison."]}));
