// Visual layout only; deliberately not a second chess rules implementation.
const START = [
  "rnbqkbnr", "pppppppp", "........", "........",
  "........", "........", "PPPPPPPP", "RNBQKBNR",
];
const FILES = "abcdefgh";
export function startingBoard(flipped = false) {
  const cells = [];
  for (let row = 0; row < 8; row++) for (let col = 0; col < 8; col++) {
    const rankIndex = flipped ? 7 - row : row;
    const fileIndex = flipped ? 7 - col : col;
    const piece = START[rankIndex][fileIndex];
    cells.push({
      square: FILES[fileIndex] + (8 - rankIndex),
      light: (rankIndex + fileIndex) % 2 === 0,
      piece: piece === "." ? null : (piece === piece.toUpperCase() ? "w" : "b") + piece.toUpperCase(),
      rankLabel: col === 0 ? String(8 - rankIndex) : "",
      fileLabel: row === 7 ? FILES[fileIndex] : "",
    });
  }
  return cells;
}
