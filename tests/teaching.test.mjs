import test from "node:test";
import assert from "node:assert/strict";
import chess from "../app/vendor/chess.cjs";
import { LESSON, playUci, lessonDemonstration, lessonOutcome, legalChoices } from "../shared/teaching.mjs";
const { Chess } = chess;
test("lesson really loses a knight, retry is the exact starting position", () => {
  const demo=lessonDemonstration(Chess);
  assert.equal(demo.first.san,"Ne4");
  assert.equal(demo.reply.san,"dxe4");
  assert.equal(demo.reply.captured,"n");
  const g=new Chess(LESSON.fen);
  const original=g.fen();
  assert.equal(playUci(g,LESSON.mistake).san,"Ne4");
  assert.equal(g.undo().san,"Ne4");
  assert.equal(g.fen(),original);
  const correct=playUci(g,LESSON.goal);
  assert.equal(correct.san,"Nxd5");
  assert.equal(lessonOutcome(correct),"success");
});
test("unlisted legal moves are not falsely called mistakes", () => {
  const g=new Chess(LESSON.fen);
  const m=playUci(g,"c3b5");
  assert.ok(m);
  assert.equal(lessonOutcome(m),"ungraded");
});
test("all four promotions, illegal moves and game history", () => {
  const g=new Chess("4k3/P7/8/8/8/8/8/4K3 w - - 0 1");
  assert.deepEqual(legalChoices(g,"a7","a8").map(m=>m.promotion).sort(),["b","n","q","r"]);
  assert.equal(playUci(g,"a7a8n").promotion,"n");
  const h=new Chess();
  assert.equal(playUci(h,"e2e5"),null);
  assert.ok(playUci(h,"e2e4")); assert.ok(playUci(h,"e7e5"));
  assert.equal(h.history().length,2);
  assert.equal(h.undo().san,"e5");
});
