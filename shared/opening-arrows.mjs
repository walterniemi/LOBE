// Synthetic fixture for UI development; never present these as tournament statistics.
// The row shape mirrors LobbyChess app/explorer/shape.py.
export const OPENING_DEMO = Object.freeze([
  { uci:"e2e4",san:"e4",games:4600,white_wins:1748,draws:1610,black_wins:1242,avg_mover_elo:2510 },
  { uci:"d2d4",san:"d4",games:3230,white_wins:1292,draws:1098,black_wins:840,avg_mover_elo:2530 },
  { uci:"g1f3",san:"Nf3",games:1260,white_wins:491,draws:466,black_wins:303,avg_mover_elo:2560 },
  { uci:"c2c4",san:"c4",games:580,white_wins:244,draws:186,black_wins:150,avg_mover_elo:2490 },
  { uci:"b2b3",san:"b3",games:110,white_wins:39,draws:27,black_wins:44,avg_mover_elo:2380 },
]);
export const DEMO_POSITION_GAMES = 10000; // Includes other moves not displayed.
export const ARROW_MODES = Object.freeze([
  ["popular","Plays"],["wins","Win %"],["score","Score"],["rating","Rating"],
]);
export function metric(row, mode, side, positionGames) {
  if (!row || !Number.isFinite(row.games) || row.games <= 0) return null;
  const wins = side === "b" ? row.black_wins : row.white_wins;
  switch (mode) {
    case "popular": return Number.isFinite(positionGames) && positionGames > 0 ? 100 * row.games / positionGames : null;
    case "wins": return Number.isFinite(wins) ? 100 * wins / row.games : null;
    case "score": return Number.isFinite(wins) && Number.isFinite(row.draws) ? 100 * (wins + row.draws / 2) / row.games : null;
    case "rating": return Number.isFinite(row.avg_mover_elo) ? row.avg_mover_elo : null;
    default: return null;
  }
}
export function arrowRows(rows, mode, side, positionGames) {
  const values = rows.map(row => ({...row, value: metric(row,mode,side,positionGames)}))
    .filter(row => Number.isFinite(row.value)).sort((a,b) => b.value-a.value);
  if (!values.length) return [];
  const max=values[0].value, min=values[values.length-1].value;
  return values.map(row => ({...row, width: mode==="popular"
    ? 0.07 + 0.24 * Math.sqrt(max>0 ? row.value/max : 0)
    : 0.07 + 0.24 * (max===min ? 0.5 : (row.value-min)/(max-min))}));
}
export function squareCenter(square, flipped=false) {
  if (!/^[a-h][1-8]$/.test(square)) throw Error("Invalid square");
  const f=square.charCodeAt(0)-97, r=Number(square[1]);
  return flipped ? [7-f+0.5,r-0.5] : [f+0.5,8-r+0.5];
}
