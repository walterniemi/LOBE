# LOBE-01 — MAGNITUDE

**Foundational experiment:** A sparse additive pawn-threat ordering bonus improves short-budget search without changing evaluation.

## Initial configuration

| Field | Value |
| --- | --- |
| Variant | M384 |
| Promotion / attack / interaction | 384 / 384 / 0 ordering points |
| Promotion predicate | `original_seventh_proxy` |
| Attack predicate | `major_attack` |
| Native source | [E020-F-magnitude.patch](../../research/engine/patches/E020-F-magnitude.patch) |
| Patch Git blob | `c5bf688fb65554caa24146508d3cee4ecc96ee50` |
| Status | Frozen binary documented; local availability not verified. |

The patch is an alternative **complete** patch against the pinned clean upstream revision, not a patch to stack onto Magnitude. Settings are not centipawns. No NNUE, capture, pruning or search changes are implied. See [shared protocol](../README.md) and [machine-readable configuration](engine.json).

## Controlled comparisons

Pinned unmodified SF19; use M384 as family control for predicate and intensity changes.

Primary diagnostic: First-move cutoff rate, feature activation strata and signed decision gain; native time and paired match score.

## Variations

| Variant | Status | Intended change |
| --- | --- | --- |
| M384-P256 | Proposed; not implemented | Reduce only seventh-rank proxy weight. |
| M384-A256 | Proposed; not implemented | Reduce only major-attack weight. |

Freeze any variation before opening selection and record source, patch, network, compiler and binary hashes. Avoid retesting duplicate binaries under new names. No variation is a demonstrated improvement.

## Promotion gate

1. Build and prove legal move/perft/UCI and disabled-component parity.
2. Record feature activations, common-qualified signed decision gain and actual nodes/time.
3. Screen at matched 10+0.1 with fresh reversed opening pairs. Compare with baseline and lineage controls.
4. Advance only when independent evidence justifies further investment. A small match is a screen, not a strength certificate.

No binaries, tests, training or matches are created or run by this registry.
