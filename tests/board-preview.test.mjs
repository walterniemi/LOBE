import test from "node:test";
import assert from "node:assert/strict";
import { startingBoard } from "../shared/board-preview.mjs";

test("standard orientation and correct chessboard colors", () => {
  const b = startingBoard();
  assert.equal(b.length, 64);
  assert.equal(new Set(b.map(c => c.square)).size, 64);
  assert.equal(b[0].square, "a8");
  assert.equal(b[0].light, true);
  assert.equal(b[56].square, "a1");
  assert.equal(b[56].light, false);
  assert.equal(b[63].square, "h1");
  assert.equal(b[63].light, true);
  assert.equal(b[59].piece, "wQ");
  assert.equal(b[60].piece, "wK");
  assert.equal(b[3].piece, "bQ");
  assert.equal(b.filter(c => c.piece).length, 32);
});
test("flip rotates every square without changing piece or color", () => {
  const a = startingBoard(), b = startingBoard(true);
  for (let i = 0; i < 64; i++) {
    for (const key of ["square","piece","light"]) assert.equal(b[i][key], a[63-i][key]);
  }
  assert.equal(b[0].rankLabel, "1");
  assert.equal(b[56].fileLabel, "h");
  assert.equal(b[63].fileLabel, "a");
});
