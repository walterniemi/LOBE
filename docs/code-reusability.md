# Reuse inventory (pending source assessment)

Candidate sources in the existing LobbyChess repository:

| Capability | Candidate component | Next check |
|---|---|---|
| Game review | static/js/game_review.js | Extract dependencies and history semantics |
| Grading | static/js/move_classifier.js | Preserve version and evidence contracts |
| Game metrics | static/js/game_score.js | Verify parity and missing-evaluation handling |
| Guided correction | static/js/walkthrough.js | Board events, all promotion choices |
| Backend | FastAPI routes and services | Auth, request/response contracts, ownership |
| Openings, tactics, endings, Profile | Locate actual modules | Inventory and device-test before reuse |

No code has been copied from these modules. Existing functionality is a reuse candidate, not a guarantee of mobile compatibility. Resolve licensing before transferring assets or dependencies.
