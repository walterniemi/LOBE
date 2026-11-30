# Local development

Requires Node.js 22 or newer. No npm install is needed for the initial shell.

```sh
npm test
npm run dev
```

Open http://127.0.0.1:8851/ on the development computer. The server intentionally binds to loopback and serves only known assets. Use a local browser's device emulation first; real-device networking or a native build requires an explicit development setup.

Choose Play, select a level and assistance, and press Preview session. The adapter returns preview settings only. The seven navigation destinations are present; only Play has interactive setup. There is no playable chess engine, real student data, native package, account or billing integration.

## Board preview update
The preview now serves all 12 original piece SVGs locally. Flip board rotates the visual position and coordinates; it does not make a move. Navigation sits at the bottom and the marketing header/footer are removed. Use browser device emulation at common widths (320, 375, 390, 430 CSS px). Tests cover board orientation and the existing mock contract; browser and real-device testing are separate.

## Interactive increment
Play defaults to a local two-player legal board. Tap a piece and a highlighted destination; promotion offers four choices. Undo, Reset and Flip are available. Try a lesson opens a curated knight-and-pawn exercise: try Ne4 (or Show mistake), Watch, Try again and capture on d5. Save replay stores the exercise ID only in localStorage; Replays can reopen it. Openings demonstrates four arrow modes with synthetic first-move counts. No engine, production API or real learner-level behavior yet. The original session settings are still a mock.

## Local Stockfish preview
Run `npm run fetch-engine` once (Python 3 required). It downloads pinned Stockfish-web 0.5.0 and NNUE artifacts from their upstream hosts, verifies SHA-256 and writes `app/engine/` (ignored by git). Then run `npm test` and `npm run dev`. Open http://127.0.0.1:8851/ and choose Stockfish in Play. Play White; the browser searches and replies as Black. No position is sent to a server. The local HTTP server serves files only and supplies COOP/COEP for SharedArrayBuffer. This mode uses unrestricted strength with a 300 ms move budget, not the Learner policy. No engine download is initiated automatically from the application. Engine errors stop play rather than fabricating moves. Reset and Undo invalidate late replies; changing tabs discards the current board as before. For a fatal timeout, reload after resolving the error. Check iOS isolation and native integration separately.
