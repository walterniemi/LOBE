# Decisions

## Initial scaffold (2026-11-30)
- **Owner direction:** create folders, files and starter code in the new LOBE repository.
- **Implementation choice:** preserve the existing README; create a minimal, dependency-free HTML/CSS/ES module web prototype to evaluate reuse before committing to a native framework.
- **Boundary:** no live account, engine, database, production API or purchases. The preview adapter cannot create a real game.
- **Proposed, not settled:** Capacitor for iOS; exact service interfaces and account model after inspecting LobbyChess.
- **Verification:** `npm test` and `npm run dev` are the local checks. Record actual results when run; their presence alone is not evidence of a passing test.

## Board-first visual iteration (2026-11-30)
- Owner requested the real LobbyChess board and pieces, removal of web-style headers, and a clearer mobile view.
- Copied the twelve owner artwork SVGs unchanged; used exact LobbyChess square colors. Kept the original rules/engine unintegrated.
- Removed visible brand header and footer, placed navigation at the bottom, added board flip and algebraic coordinates. The desktop preview is constrained to a phone-like width.
- Settings are retained in memory across tabs; no account or persisted student data.
- Added orientation tests; runtime and device verification remain required.

## First interactive practice increment (2026-11-30)
- Owner selected LOBE Learner as a behavioral baseline and proposed opening arrows sized by popularity, win percentage or rating.
- Reused the website's chess.js library for local legal play, full in-memory history, undo and all four promotion choices. Free board is two-player local; no engine strength or AI reply is claimed.
- One curated knight/pawn exercise demonstrates a known legal capture, retry, and a locally saved replay. Other legal alternatives remain ungraded.
- Opening arrow prototype uses explicitly synthetic starting-position data, matching Explorer's count-based row shape, with plays, wins, score and rating modes. Live Explorer and Learner integration remain future work.
- Added six focused tests. Run tests and phone-width browser checks before further integration.

## Local engine (2026-11-30)
- Owner explicitly requires Stockfish to run on the customer device, not a LobbyChess server.
- Reuse the existing browser adapter and pinned downloader; prototype one Stockfish instance, one thread, 32 MB hash, serialized UCI searches, full game move history, 300 ms unrestricted-strength opponent search. The budget is a chosen prototype setting, not a measured latency or rating.
- Local reply mode is distinct from the existing mock level settings and curated lesson. Learner parity requires a subsequent port of the Python selector and calibration against the website.
- Guard against stale moves after reset/undo/navigation; fail closed on engine errors and validate replies with chess.js. No production connections. Actual WASM and iPhone testing pending.
