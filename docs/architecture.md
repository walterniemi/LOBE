# Architecture (proposal)

```text
Mobile web shell / future native container
                 |
        LOBE service interface
           /             \
   Mock adapter       Future real adapter
  (local only)       (not implemented)
                            |
                     Approved backend APIs
```

The prototype uses native browser ES modules. `shared/contracts.mjs` validates the preview session request, `app/services/mock-lobe.mjs` supplies explicitly synthetic service behavior, and `app/main.mjs` owns presentation. `scripts/serve.mjs` is a local-only development server.

A future adapter may reuse LobbyChess services through a documented API; do not connect to production until authentication, authorization, environments and data boundaries are agreed. Decide between Capacitor and alternatives after a device prototype. Do not duplicate the production grader or engine in this shell.

Future real contracts: session lifecycle, position plus history, move submission, coach evidence, review, practice and progress. No public API paths, credentials, or compatibility assumptions have been established.
