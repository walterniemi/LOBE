// Independent research server; never edits or invokes production server.
import http from "node:http";
import {readFile} from "node:fs/promises";
const root=new URL("../../../../../",import.meta.url);
const files=new Map([["/",["index.html","text/html"]],["/page.mjs",["page.mjs","text/javascript"]],
  ["/pilot.mjs",["pilot.mjs","text/javascript"]],["/lifecycle.mjs",["lifecycle.mjs","text/javascript"]],["/session.mjs",["session.mjs","text/javascript"]]]);
const assets=new Map([["/app/vendor/engine-adapter.js",["app/vendor/engine-adapter.js","text/javascript"]]]);
for(const [name,type] of [["sf_19_smallnet.js","text/javascript"],["sf_19_smallnet.wasm","application/wasm"],
  ["sf_19_smallnet_relaxed-simd.js","text/javascript"],["sf_19_smallnet_relaxed-simd.wasm","application/wasm"],
  ["nn-61e7af4bb97d.nnue","application/octet-stream"],["LICENSE","text/plain"]])
  assets.set("/static/engine/"+name,["app/engine/"+name,type]);
http.createServer(async(req,res)=>{
  for(const [k,v] of Object.entries({"Cross-Origin-Opener-Policy":"same-origin","Cross-Origin-Embedder-Policy":"require-corp",
    "Cross-Origin-Resource-Policy":"same-origin","Cache-Control":"no-store","X-Content-Type-Options":"nosniff"}))res.setHeader(k,v);
  if(!["GET","HEAD"].includes(req.method)){res.writeHead(405);res.end();return;}
  const path=(req.url||"/").split("?")[0],entry=files.get(path)||assets.get(path);
  if(!entry){res.writeHead(404);res.end();return;}
  try{const b=await readFile(new URL(entry[0],files.has(path)?import.meta.url:root));
    res.writeHead(200,{"Content-Type":entry[1]});res.end(req.method==="HEAD"?undefined:b);
  }catch(e){res.writeHead(e.code==="ENOENT"?404:500);res.end("Research asset unavailable");}
}).listen(8852,"127.0.0.1",()=>console.log("E025-B research: http://127.0.0.1:8852"));
