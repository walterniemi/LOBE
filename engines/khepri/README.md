# LOBE-05 — KHEPRI

**Foundational experiment:** Seventh-rank moves with a vacant forward promotion square are more useful to prioritize than the original seventh-rank proxy.

## Initial configuration

| Field | Value |
| --- | --- |
| Variant | P384 |
| Promotion / attack / interaction | 384 / 384 / 0 ordering points |
| Promotion predicate | `promotion_ready` |
| Attack predicate | `major_attack` |
| Native source | [E047-P-promotion-ready.patch](../../research/engine/patches/E047-P-promotion-ready.patch) |
| Patch Git blob | `2c748691a38c1fbf37e57209048cd80471b7c2d2` |
| Status | Patch exists; build, tests and match not verified. |

The patch is an alternative **complete** patch against the pinned clean upstream revision, not a patch to stack onto Magnitude. Settings are not centipawns. No NNUE, capture, pruning or search changes are implied. See [shared protocol](../README.md) and [machine-readable configuration](engine.json).

## Controlled comparisons

M384 (same weights, original predicate), plus pinned SF19.

Primary diagnostic: Promotion-ready position coverage, false positives (including unsafe promotion), signed regret and equal-time gain.

## Variations

| Variant | Status | Intended change |
| --- | --- | --- |
| P320 | Proposed; not implemented | Lower intensity on unchanged readiness predicate. |
| P448 | Proposed; not implemented | Higher intensity on unchanged readiness predicate. |
| KHEPRI-ACQ003 | Proposed; not implemented | Conditional teacher-acquired N004 dataset lineage. Depth-selective evidence plus randomized audits is offline only, not a gameplay heuristic. |

Freeze any variation before opening selection and record source, patch, network, compiler and binary hashes. Avoid retesting duplicate binaries under new names. No variation is a demonstrated improvement.

## Promotion gate

1. Build and prove legal move/perft/UCI and disabled-component parity.
2. Record feature activations, common-qualified signed decision gain and actual nodes/time.
3. Screen at matched 10+0.1 with fresh reversed opening pairs. Compare with baseline and lineage controls.
4. Advance only when independent evidence justifies further investment. A small match is a screen, not a strength certificate.

No binaries, tests, training or matches are created or run by this registry.
