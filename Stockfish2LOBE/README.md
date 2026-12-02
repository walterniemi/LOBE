# Stockfish2LOBE

Surgical engine evolution: preserve, understand, instrument, hypothesize, replace, validate, integrate, rewrite.

This is a research-only branch of LOBE, descended from main at 39ec1aa75db87e5f34cda3bac3028782b5d26440. It does not change the application, current research branches or original Stockfish submodule. No production integration is authorized by this scaffold.

## Layout
- `engine/`: intended editable mirror of pinned Stockfish (see source import status in UPSTREAM.md).
- `lobe/`: experimental C++/C modules, with stable narrow interfaces.
- `atlas/`: mathematical source map and research records.
- `experiments/`: one isolated hypothesis per surgical experiment.
- `patches/`: reversible diffs relative to the exact baseline.
- `benchmarks/`: correctness, fixed-node, equal-time and hardware protocols.
- `training/`: FORGE, confidence and NNUE training protocols.
- `evidence/`: manifests, raw-output locations and results.
- `mobile/`: ARM64/NEON profiling and performance.
- `native/`: independent implementation experiments after parity.
- `licenses/`: provenance and distribution obligations.

## Research entry points
Read [CHARTER](CHARTER.md), [UPSTREAM](UPSTREAM.md), [ROADMAP](ROADMAP.md), [EXPERIMENT_PROTOCOL](EXPERIMENT_PROTOCOL.md), [atlas](atlas/README.md) and [experiment registry](experiments/registry.csv). Use the existing LOBE arena and harness where appropriate rather than duplicating them. No new competitive results are claimed.

Checkout: `git switch Stockfish2LOBE` after fetching origin. Run source and artifact checks before any match. Build from the editable source only after source import is verified. Do not publish binaries or alter other branches without separate approval.
