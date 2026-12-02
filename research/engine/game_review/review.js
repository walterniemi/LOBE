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
// The original generated master book, loaded directly from the pinned source checkout.
const bookFile=path.join(path.dirname(chessFile),"opening_book.8fa1135a.js");
check(bookFile,"7fa82354971395c63bb138fe219aa067b28883b8");
global.OpeningBook=require(bookFile);
if(typeof global.OpeningBook.games!=="function") throw Error("Missing original master book");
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
  // Production verification precedes game-level reconciliation. The first
  // pass retains candidates even if Stage 2 would later suppress them.
  if(c.special==="great"){
    const verification=(input.greatChecks||{})[i];
    rec.greatVerification=verification||null;
    if(verification && verification.qualified){
      const pv=verification.pvs;
      const confirmed=pv.length>=2 && pv[0].uci===m.uci && pv[0].cp-pv[1].cp>=80;
      rec.greatConfirmed=confirmed;
      if(!confirmed){rec.special=null;rec.specialReason=null;rec.displayGrade=rec.grade;rec.provisionalSpecial=null;rec.provisionalSpecialReason=null;}
    } else rec.greatUnverified=true;
  }
  records.push(rec);
}
for(const r of MG.reconcileGame(records)) gradeRows[r.moveIndex]=r;
const stats=GS.moveStats(gradeRows,i=>moves[i].side);
const greatCandidates=records.filter(r=>r.provisionalSpecial==="great"||r.greatVerification).map(r=>r.moveIndex);
let accuracy=null, phases=null, gameRating=null;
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
  accuracy={}; phases={}; gameRating={};
  for(const [side,parity] of [["white",0],["black",1]]){
    const c=GS.combine(rows,parity);
    accuracy[side]=c&&c.moves>=GS.MIN_MOVES?c.accuracy:null;
    // Same V3 anchors, contested rule, 10-move minimum, and turning-blunder
    // caps. Only the initial score, actual mover and move number are adapted.
    const contested=j=>{
      const i=j-(moves[0].side==="black"?1:0), m=moves[i];
      return GS.counts(top(i).cp,-top(i+1).cp);
    };
    const cc=GS.combine(rows,parity,contested);
    let turning=null, cap=3000;
    for(let i=0;i<moves.length-1;i++){
      if(moves[i].side!==side)continue;
      if(top(i).cp>-150 && -top(i+1).cp<=-300 && top(i+2).cp<=-300){
        turning=moves[i].move_number;
        cap=([[20,1400],[23,1600],[26,1800],[30,2000]].find(x=>turning<x[0])||[0,3000])[1];
        break;
      }
    }
    gameRating[side]={accuracy:accuracy[side],moves:c?c.moves:0,contested:cc?cc.moves:0,
      contestedAccuracy:cc?cc.accuracy:null,turn:turning,
      rating:cc&&cc.moves>=GS.MIN_CONTESTED?Math.min(cap,GS.gameRating(cc.accuracy)):null};
    phases[side]={};
    for(const phase of GS.PHASES){
      const offset=moves[0].side==="black"?1:0;
      const v=GS.combine(rows,parity,j=>GS.phaseOfMove(division,j-offset)===phase);
      phases[side][phase]=v?{moves:v.moves,accuracy:v.moves>=3?v.accuracy:null}:null;
    }
  }
  const loser=input.loser;
  if(loser==="white"||loser==="black"){
    const l=gameRating[loser],w=gameRating[loser==="white"?"black":"white"];
    if(l.rating!==null&&w.rating!==null)l.rating=Math.min(l.rating,Math.max(400,w.rating-GS.RESULT_GAP));
  }
}
process.stdout.write(JSON.stringify({grades:gradeRows,stats,accuracy,phases,gameRating,greatCandidates,
  warnings:["LobbyChess V3 Game Rating adapted for FEN starts; human calibration and 3000 cap retained. Not competitive Elo.",
    "Accuracy uses actual initial evaluation and mover color; no synthetic book prefix.",
    "Only qualified position pairs graded; before/after is not a same-root forced D30 comparison."]}));
