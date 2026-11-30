// The engine-independent, deliberately narrow first teaching exercise.
export const LESSON = Object.freeze({
  id: "knight-pawn-01",
  fen: "4k3/8/8/3p4/8/2N5/8/4K3 w - - 0 1",
  mistake: "c3e4",
  reply: "d5e4",
  goal: "c3d5",
  prompt: "White to move. Can your knight capture the black pawn safely?",
  explanation: "Ne4 leaves your knight on e4, where the black pawn on d5 can capture it.",
  success: "Nxd5 captures the pawn. Your knight survives. Black has no pawn left.",
});
export function playUci(game, uci) {
  if (typeof uci !== "string" || !/^[a-h][1-8][a-h][1-8][qrbn]?$/.test(uci)) return null;
  return game.move({ from: uci.slice(0,2), to: uci.slice(2,4), promotion: uci[4] });
}
export function legalChoices(game, from, to) {
  return game.moves({ verbose: true }).filter(m => m.from === from && m.to === to);
}
export function lessonOutcome(move) {
  const uci = move.from + move.to + (move.promotion || "");
  return uci === LESSON.mistake ? "mistake" : uci === LESSON.goal ? "success" : "ungraded";
}
export function lessonDemonstration(Chess) {
  const game = new Chess(LESSON.fen);
  const first = playUci(game, LESSON.mistake);
  if (!first) throw Error("Illegal lesson move");
  const afterMistake = game.fen();
  const reply = playUci(game, LESSON.reply);
  if (!reply || reply.captured !== "n") throw Error("Invalid lesson consequence");
  return { afterMistake, afterReply: game.fen(), first, reply };
}
