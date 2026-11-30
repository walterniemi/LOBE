# Agent instructions

Read README.md, CHARTER.md and DECISIONS.md before proposing work.

- The owner retains final authority. Do not infer ongoing GitHub write permission from the initial scaffold request. No writes to either existing LobbyChess repository.
- Check whether a component exists before implementing it again. Keep reusable chess logic in one maintained implementation.
- Start with the smallest test that can falsify a claim. Do not run expensive engine batches without owner approval.
- Never invent chess evidence, player results, capabilities or test outcomes. Mark fixtures and mocks clearly.
- Keep mock, development and production environments separate. No secrets or live backend calls in the scaffold.
- Preserve accessibility and mobile interaction. Check rules for all promotion choices, terminal positions and history-dependent draws.
- Do not deploy, configure billing or access production accounts/data without specific authorization.
- Keep decisions and verified limitations visible. Do not silently remove features or rewrite existing work.
