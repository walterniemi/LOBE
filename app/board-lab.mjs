import { startingBoard } from "../shared/board-preview.mjs";
import { LESSON, legalChoices, playUci, lessonOutcome } from "../shared/teaching.mjs";
import { OPENING_DEMO, DEMO_POSITION_GAMES, ARROW_MODES, arrowRows, squareCenter } from "../shared/opening-arrows.mjs";

import { localEngine } from "./services/local-engine.mjs";

const Chess = globalThis.Chess;
const FILE_KEY = "lobe.practice.v1";
const PIECES = { p:"pawn", n:"knight", b:"bishop", r:"rook", q:"queen", k:"king" };
const svgNS = "http://www.w3.org/2000/svg";
function el(tag, text, cls) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}
function button(text, action, cls) {
  const b=el("button",text,cls); b.type="button"; b.addEventListener("click",action); return b;
}
function svgEl(tag, attrs) {
  const node=document.createElementNS(svgNS,tag);
  for(const [key,value] of Object.entries(attrs)) node.setAttribute(key,String(value));
  return node;
}
function boardView(game,{flipped=false,selected=null,targets=[],last=null,onSquare=null,arrows=[],highlight=null}={}) {
  const wrap=el("div",null,"lab-board-wrap");
  const board=el("div",null,"board");
  board.setAttribute("aria-label","Chess position, "+(flipped?"Black":"White")+" at bottom");
  for(const cell of startingBoard(flipped)){
    const p=game.get(cell.square);
    const square=el(onSquare?"button":"span",null,"square "+(cell.light?"light":"dark"));
    square.dataset.square=cell.square;
    if(onSquare){
      square.type="button";
      square.setAttribute("aria-label",cell.square+(p?" "+(p.color==="w"?"white ":"black ")+PIECES[p.type]:" empty"));
      square.setAttribute("aria-pressed",String(selected===cell.square));
      square.addEventListener("click",()=>onSquare(cell.square));
    }
    if(selected===cell.square) square.classList.add("chosen");
    if(last&&(last.from===cell.square||last.to===cell.square)) square.classList.add("last");
    if(p){
      const img=el("img"); img.src="/app/assets/chesspieces/"+p.color+p.type.toUpperCase()+".svg"; img.alt=""; img.draggable=false; square.append(img);
    }
    for(const [kind,value] of [["rank",cell.rankLabel],["file",cell.fileLabel]]) if(value) square.append(el("span",value,"coord "+kind));
    if(targets.includes(cell.square)) square.append(el("span",null,p?"legal-target capture":"legal-target"));
    board.append(square);
  }
  wrap.append(board);
  if(arrows.length){
    const svg=svgEl("svg",{viewBox:"0 0 8 8",class:"lab-arrows","aria-hidden":"true"});
    for(const row of [...arrows].reverse()){
      const [x,y]=squareCenter(row.uci.slice(0,2),flipped),[tx,ty]=squareCenter(row.uci.slice(2,4),flipped);
      const len=Math.hypot(tx-x,ty-y);
      if(!len) continue;
      const dx=(tx-x)/len,dy=(ty-y)/len, w=row.width, head=0.25+w*0.65;
      const bx=tx-dx*head,by=ty-dy*head;
      const color=row.uci===highlight?"#16a34a":"#22c55e";
      const g=svgEl("g",{opacity:row.uci===highlight?.95:.65});
      g.append(svgEl("line",{x1:x,y1:y,x2:bx,y2:by,stroke:color,"stroke-width":w,"stroke-linecap":"round"}));
      const half=head*.64;
      g.append(svgEl("polygon",{points:[[tx,ty],[bx-dy*half,by+dx*half],[bx+dy*half,by-dx*half]].map(a=>a.join(",")).join(" "),fill:color}));
      svg.append(g);
    }
    wrap.append(svg);
  }
  return wrap;
}
export function savedLesson(){
  try{return localStorage.getItem(FILE_KEY)===LESSON.id;}catch{return false;}
}
function saveLesson(){
  try{localStorage.setItem(FILE_KEY,LESSON.id);return true;}catch{return false;}
}
export function mountPractice(host,{lesson=false}={}){
  let game=new Chess(lesson?LESSON.fen:undefined);
  let isLesson=lesson, versusEngine=false, flipped=false, selected=null, pending=null, last=null, state="ready", message="", saved=savedLesson();
  let generation=0, thinking=false, engineError="";
  function reset(asLesson, engine=false){
    generation++;thinking=false;engineError="";
    isLesson=asLesson;versusEngine=engine;game=new Chess(asLesson?LESSON.fen:undefined);
    selected=null;pending=null;last=null;state="ready";message="";render();
  }
  async function engineReply(){
    if(!versusEngine||thinking||game.game_over()||game.turn()!=="b")return;
    const token=++generation, position=game.fen();
    const history=game.history({verbose:true}).map(m=>m.from+m.to+(m.promotion||""));
    const current=()=>host.isConnected&&token===generation&&versusEngine&&game.fen()===position;
    thinking=true;engineError="";render();
    try{
      const uci=await localEngine.play(history);
      if(!current())return;
      const reply=uci&&playUci(game,uci);
      if(!reply)throw Error("Stockfish returned no legal reply.");
      last=reply;
      thinking=false;render();
    }catch(error){
      if(!current())return;
      engineError=error.message||String(error);
      thinking=false;render();
    }
  }
  function move(m){
    if(thinking||(versusEngine&&game.turn()!=="w"))return;
    const played=playUci(game,m.from+m.to+(m.promotion||""));
    if(!played)return;
    selected=null;pending=null;last=played;
    if(isLesson){
      state=lessonOutcome(played);
      message=state==="mistake"?LESSON.explanation:state==="success"?LESSON.success:"Legal move. This exercise checks only the pawn capture and the demonstrated mistake, not all alternatives.";
    }
    render();
    if(versusEngine)void engineReply();
  }
  function click(sq){
    if(thinking||pending||game.game_over()||(versusEngine&&game.turn()!=="w")||(isLesson&&state!=="ready"))return;
    if(selected&&selected!==sq){
      const choices=legalChoices(game,selected,sq);
      if(choices.length>1){pending=choices;render();return;}
      if(choices.length===1){move(choices[0]);return;}
    }
    const p=game.get(sq);
    selected=p&&p.color===game.turn()&&selected!==sq?sq:null;
    render();
  }
  function render(){
    const focused=host.contains(document.activeElement)?document.activeElement.dataset.square:null;
    host.replaceChildren();
    const tools=el("div",null,"lab-tools");
    tools.append(button("Free board",()=>reset(false),!isLesson&&!versusEngine?"active-choice":""),button("Stockfish",()=>reset(false,true),versusEngine?"active-choice":""),button("Try a lesson",()=>reset(true),isLesson?"active-choice":""),button("Flip",()=>{flipped=!flipped;render();},"flip"));
    host.append(tools);
    const status=el("p",null,"lab-status");
    status.setAttribute("role","status");
    status.textContent=isLesson?"Guided exercise · not engine graded":game.in_checkmate()?"Checkmate · "+(game.turn()==="w"?"Black":"White")+" wins":game.in_draw()?"Draw (chess.js rules)":versusEngine?(thinking?"Stockfish is thinking on this device…":game.turn()==="w"?"Your move · White":"Stockfish reply pending"):(game.turn()==="w"?"White":"Black")+" to move · local two-player";
    host.append(status);
    const targets=selected?game.moves({square:selected,verbose:true}).map(m=>m.to):[];
    host.append(boardView(game,{flipped,selected,targets,last,onSquare:click}));
    if(pending){
      const choices=el("div",null,"lab-tools");
      for(const m of pending) choices.append(button(PIECES[m.promotion],()=>move(m)));
      choices.append(button("Cancel",()=>{pending=null;render();}));
      host.append(choices);
    }
    const controls=el("div",null,"lab-tools");
    if(!isLesson){
      const undo=button("Undo",()=>{generation++;thinking=false;engineError="";if(game.undo()){if(versusEngine&&game.turn()==="b")game.undo();selected=null;pending=null;last=game.history({verbose:true}).at(-1)||null;render();}});
      undo.disabled=game.history().length===0;
      controls.append(undo,button("Reset",()=>reset(false,versusEngine)));
      const history=game.history();
      if(history.length)host.append(el("p",history.map((m,i)=>i%2===0?(Math.floor(i/2)+1)+". "+m:m).join(" "),"lab-history"));
    }else{
      const coach=el("section",null,"lab-coach");
      coach.append(el("strong","LOBE · Practice"),el("p",message||LESSON.prompt));
      if(state==="ready"){
        controls.append(button("Show mistake",()=>{move({from:"c3",to:"e4"});}));
      }else if(state==="mistake"){
        controls.append(button("Watch",()=>{
          const reply=playUci(game,LESSON.reply);
          if(!reply)return;
          last=reply;state="watched";message="Black played "+reply.san+". Your knight is gone. Try the original position again.";render();
        },"primary"));
      }
      if(state!=="ready")controls.append(button("Try again",()=>reset(true),"primary"));
      if(state==="mistake"||state==="watched"){
        controls.append(button(saved?"Saved ✓":"Save replay",()=>{
          saved=saveLesson();message=saved?"Saved on this device. "+message:"Storage is unavailable. The exercise was not saved.";render();
        }));
      }
      coach.append(controls);host.append(coach);
    }
    if(!isLesson)host.append(controls);
    if(versusEngine){
      host.append(el("p","Local Stockfish 19 preview · unrestricted strength, 300 ms search. Learner tuning and live grading are not connected yet.","preview-note"));
      if(engineError){const error=el("p","Engine: "+engineError+" If assets are missing, stop the dev server, run npm run fetch-engine, restart and reload.","lab-engine-error");error.setAttribute("role","alert");host.append(error,button("Retry reply",()=>void engineReply()));}
    }
    if(focused)host.querySelector('[data-square="'+focused+'"]')?.focus({preventScroll:true});
  }
  render();
}
export function mountOpeningPreview(host){
  let game=new Chess(), flipped=false,mode="popular",highlight="e2e4",preview=false;
  function render(){
    host.replaceChildren();
    host.append(el("p","Opening arrows · illustrative data only","lab-status"));
    const modes=el("div",null,"lab-tools opening-modes");
    for(const [id,label] of ARROW_MODES) modes.append(button(label,()=>{mode=id;render();},id===mode?"active-choice":""));
    host.append(modes);
    const rows=arrowRows(OPENING_DEMO,mode,"w",DEMO_POSITION_GAMES);
    host.append(boardView(game,{flipped,arrows:preview?[]:rows,highlight}));
    const list=el("div",null,"opening-list");
    for(const r of rows){
      const b=button("",()=>{highlight=r.uci;game=new Chess();preview=false;render();},highlight===r.uci?"active-choice":"");
      b.append(el("strong",r.san),el("span",mode==="rating"?Math.round(r.value).toString():r.value.toFixed(1)+"%"),el("small",r.games.toLocaleString()+" demo games"));
      list.append(b);
    }
    host.append(list);
    const controls=el("div",null,"lab-tools");
    controls.append(button(preview?"Back to options":"Preview move",()=>{
      game=new Chess();preview=!preview;if(preview)playUci(game,highlight);render();
    },"primary"),button("Flip",()=>{flipped=!flipped;render();}));
    host.append(controls,el("p","Thickness compares the selected metric; it does not prove engine quality. All numbers are synthetic UI fixtures, not current tournament results.","preview-note"));
  }
  render();
}
