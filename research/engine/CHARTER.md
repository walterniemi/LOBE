# LOBE Engine Research

## E000 — frozen baseline

Owner-approved research branch: research/stockfish-e000. The application main branch is not part of this experiment. Never deploy or merge without separate owner approval.

- Reference: official Stockfish 19, tag sf_19, commit edb0d9db6731067ec50ce619ff372b463bc4dd5d.
- Source is an upstream Git submodule; retain all copyright, AUTHORS and GPL-3.0-or-later notices. Any distributed modified engine must satisfy its license. Application licensing and App Store compatibility are separate review gates.
- Engine computation runs on the customer's device. No production service or account access for experiments.
- E000 changes no engine source. Build, record and test first. Each future experiment changes one defined hypothesis, preserves the baseline and reports regressions.
- Owner and ChatGPT learn/design/implement together; Claude independently audits code, correctness and performance. Sol may evaluate user-facing behavior.
- No claim of stronger play, lower energy or Elo without comparative evidence. Do not begin expensive benchmark runs without explicit approval.

## Sequence

E000: native build, correctness smoke, fixed-depth search signature, build provenance.
E001: educational opponent profiles (reuse Learner design; separate analytical strength).
E002: mobile search budgeting.
E003: educational evidence.
E004: candidate selection.
E005: search efficiency.
E006: reproducible WebAssembly build and device validation.

Release gate: independent audit, regression testing, repeatable comparison, documented license compliance and explicit owner approval.
