import http from "node:http";
import { readFile } from "node:fs/promises";

const files = new Map([
  ["/", ["../app/index.html", "text/html"]],
  ["/app/index.html", ["../app/index.html", "text/html"]],
  ["/app/styles.css", ["../app/styles.css", "text/css"]],
  ["/app/main.mjs", ["../app/main.mjs", "text/javascript"]],
  ["/app/board-lab.mjs", ["../app/board-lab.mjs", "text/javascript"]],
  ["/app/services/local-engine.mjs", ["../app/services/local-engine.mjs", "text/javascript"]],
  ["/app/vendor/engine-adapter.js", ["../app/vendor/engine-adapter.js", "text/javascript"]],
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
for (const [name,type] of [
  ["sf_19_smallnet.js","text/javascript"],
  ["sf_19_smallnet.wasm","application/wasm"],
  ["sf_19_smallnet_relaxed-simd.js","text/javascript"],
  ["sf_19_smallnet_relaxed-simd.wasm","application/wasm"],
  ["nn-61e7af4bb97d.nnue","application/octet-stream"],
  ["LICENSE","text/plain"],
]) files.set("/static/engine/"+name,["../app/engine/"+name,type]);
const port = Number(process.env.PORT || 8851);
const server = http.createServer(async (req, res) => {
  res.setHeader("Cross-Origin-Opener-Policy", "same-origin");
  res.setHeader("Cross-Origin-Embedder-Policy", "require-corp");
  res.setHeader("Cross-Origin-Resource-Policy", "same-origin");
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
  } catch (error) {
    res.writeHead(error.code==="ENOENT"?404:500); res.end("Development asset unavailable");
  }
});
server.listen(port, "127.0.0.1", () => console.log("LOBE preview: http://127.0.0.1:" + server.address().port));
