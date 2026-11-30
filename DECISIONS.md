# Decisions

## Initial scaffold (2026-11-30)
- **Owner direction:** create folders, files and starter code in the new LOBE repository.
- **Implementation choice:** preserve the existing README; create a minimal, dependency-free HTML/CSS/ES module web prototype to evaluate reuse before committing to a native framework.
- **Boundary:** no live account, engine, database, production API or purchases. The preview adapter cannot create a real game.
- **Proposed, not settled:** Capacitor for iOS; exact service interfaces and account model after inspecting LobbyChess.
- **Verification:** `npm test` and `npm run dev` are the local checks. Record actual results when run; their presence alone is not evidence of a passing test.
