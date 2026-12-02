# Stockfish2LOBE

Surgical engine evolution: preserve, understand, instrument, hypothesize, replace, validate, integrate, rewrite.

This is a research-only branch of LOBE, descended from main at 39ec1aa75db87e5f34cda3bac3028782b5d26440. It does not change the application, current research branches or original Stockfish submodule. No production integration is authorized by this scaffold.

## Layout
- `engine/`: editable, byte-identical Stockfish source (119 files), committed directly in this branch.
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
- `tools/`: source import and verification.

## Getting started

    git fetch origin
    git switch Stockfish2LOBE
    git submodule update --init research/engine/upstream/stockfish
    python Stockfish2LOBE/tools/import_stockfish.py --verify

Read [CHARTER](CHARTER.md), [UPSTREAM](UPSTREAM.md), [ROADMAP](ROADMAP.md), [EXPERIMENT_PROTOCOL](EXPERIMENT_PROTOCOL.md), [atlas](atlas/README.md) and [experiment registry](experiments/registry.csv). Reuse the existing LOBE arena and harness where appropriate. No new competitive results are claimed.

The full editable source is committed and Git tree/blob identity is verified. Original network verification, native builds and runtime parity remain pending. See [tools](tools/README.md) for optional local verification or recovery of a clean mirror. Do not publish binaries or alter other branches without separate approval.

## Active development

[Dual-axis architecture](DUAL_AXIS.md) and [S016 RFC profiler](experiments/S016-RFC/SPEC.md). The pristine S000 source is retained at commit `99cbdc174bba11581872255d325dc29d6fdb663b`. The current branch adds compile-time opt-in research instrumentation; do not confuse it with verified runtime parity.
