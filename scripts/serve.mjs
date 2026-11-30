import http from "node:http";
import { readFile } from "node:fs/promises";

const files = new Map([
  ["/", ["../app/index.html", "text/html"]],
  ["/app/index.html", ["../app/index.html", "text/html"]],
  ["/app/styles.css", ["../app/styles.css", "text/css"]],
  ["/app/main.mjs", ["../app/main.mjs", "text/javascript"]],
  ["/app/board-lab.mjs", ["../app/board-lab.mjs", "text/javascript"]],
  ["/app/vendor/chess.cjs", ["../app/vendor/chess.cjs", "text/javascript"]],
  ["/shared/teaching.mjs", ["../shared/teaching.mjs", "text/javascript"]],
  ["/shared/opening-arrows.mjs", ["../shared/opening-arrows.mjs", "text/javascript"]],
  ["/app/services/mock-lobe.mjs", ["../app/services/mock-lobe.mjs", "text/javascript"]],
  ["/shared/contracts.mjs", ["../shared/contracts.mjs", "text/javascript"]],
  ["/shared/board-preview.mjs", ["../shared/board-preview.mjs", "text/javascript"]],
]);
for (const name of ["wK","wQ","wR","wB","wN","wP","bK","bQ","bR","bB","bN","bP"]) {
  files.set("/app/assets/chesspieces/" + name + ".svg",
    ["../app/assets/chesspieces/" + name + ".svg", "image/svg+xml"]);
}
const port = Number(process.env.PORT || 8851);
const server = http.createServer(async (req, res) => {
  if (!["GET", "HEAD"].includes(req.method)) {
    res.writeHead(405, { Allow: "GET, HEAD" }); res.end(); return;
  }
  const path = (req.url || "/").split("?")[0];
  const file = files.get(path);
  if (!file) { res.writeHead(404); res.end("Not found"); return; }
  try {
    const body = await readFile(new URL(file[0], import.meta.url));
    res.writeHead(200, {
      "Content-Type": file[1] + "; charset=utf-8",
      "Cache-Control": "no-store",
      "X-Content-Type-Options": "nosniff",
    });
    res.end(req.method === "HEAD" ? undefined : body);
  } catch {
    res.writeHead(500); res.end("Development asset unavailable");
  }
});
server.listen(port, "127.0.0.1", () => console.log("LOBE preview: http://127.0.0.1:" + server.address().port));
