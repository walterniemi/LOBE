/* Lichess's Stockfish 19 build, behind the Worker interface EngineController expects.
   The engine itself is AGPL-3.0-or-later; see /static/engine/LICENSE and
   https://github.com/lichess-org/stockfish-web

   The old vendored engine was a classic Worker script: `new Worker(url)`, talk by
   postMessage. This one is an ES module you instantiate on the main thread, which then
   spawns its own pthread workers for the search. Rather than rewrite the controller's
   state machine around that, this presents the same four-method surface it already uses:
   postMessage, onmessage, onerror, terminate.

   Two things differ from the old engine and both matter:

   1. It REQUIRES SharedArrayBuffer, so the page must be cross-origin isolated. There is
      no single-threaded build to fall back on. `available()` reports that up front so the
      page can say so plainly instead of failing at load.
   2. The network is not baked into the binary. It is fetched and handed over with
      setNnueBuffer before any search, which is exactly why the download is 1.6MB rather
      than 7MB. */
(function (root) {
  const BASE = '/static/engine/';

  // i8x16.relaxed_swizzle. Where it is supported the relaxed build runs measurably
  // faster; where it is not, loading that build would fail outright.
  const RELAXED_SIMD = new Uint8Array([
    0, 97, 115, 109, 1, 0, 0, 0, 1, 5, 1, 96, 0, 1, 123, 3, 2, 1, 0,
    10, 15, 1, 13, 0, 65, 1, 253, 15, 65, 2, 253, 15, 253, 128, 2, 11]);

  function relaxed() {
    try { return WebAssembly.validate(RELAXED_SIMD); } catch { return false; }
  }

  /** Why live analysis cannot run here, or '' when it can. */
  function unavailable() {
    if (location.protocol === 'file:')
      return 'Start with START_WINDOWS.bat or python serve.py so the engine can load.';
    if (typeof SharedArrayBuffer === 'undefined' || root.crossOriginIsolated !== true)
      return 'Live analysis needs a cross-origin isolated page. The stored evaluations below are unaffected.';
    return '';
  }

  // One engine for the life of the page. The controller tears its "worker" down on every
  // Stop and settings change; rebuilding the module each time would refetch and re-JIT
  // several megabytes for nothing.
  let booted = null;

  function boot() {
    return booted ??= (async () => {
      const why = unavailable();
      if (why) throw new Error(why);
      const stem = 'sf_19_smallnet' + (relaxed() ? '_relaxed-simd' : '');
      const mod = await import(BASE + stem + '.js');
      const sf = await mod.default({ locateFile: f => BASE + f });
      // The engine names the network it wants; fetch that rather than hardcoding it, so
      // a package bump cannot leave us feeding it the wrong one.
      const net = sf.getRecommendedNnue();
      if (net) {
        const r = await fetch(BASE + net);
        if (!r.ok) throw new Error('Could not load the engine network (' + net + ').');
        sf.setNnueBuffer(new Uint8Array(await r.arrayBuffer()));
      }
      return sf;
    })().catch(e => { booted = null; throw e; });
  }

  function createEngine() {
    let sf = null, queued = [], dead = false;
    const api = {
      onmessage: null,
      onerror: null,
      postMessage(cmd) {
        if (dead) return;
        if (sf) sf.uci(cmd); else queued.push(cmd);
      },
      terminate() {
        // Detach, do not destroy: the module is reused by the next start. ucinewgame is
        // what actually honours the settings dialog's promise to clear the hash.
        api.onmessage = null; api.onerror = null;
        if (sf) { try { sf.uci('stop'); sf.uci('ucinewgame'); } catch { } }
      }
    };
    boot().then(engine => {
      if (api.onmessage === null && api.onerror === null) return;  // terminated while loading
      sf = engine;
      sf.listen = line => api.onmessage && api.onmessage({ data: line });
      sf.onError = msg => api.onerror && api.onerror(msg);
      for (const cmd of queued.splice(0)) sf.uci(cmd);
    }).catch(err => {
      dead = true;
      if (api.onerror) api.onerror(err);
    });
    return api;
  }

  root.StockfishWeb = { createEngine, unavailable, relaxed, name: 'Stockfish 19' };
})(typeof window !== 'undefined' ? window : globalThis);
