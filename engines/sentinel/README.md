# LOBE-06 — SENTINEL

**Foundational experiment:** Suppressing the major-piece attack bonus when an enemy pawn attacks the destination avoids misleading tactical priority.

## Initial configuration

| Field | Value |
| --- | --- |
| Variant | A384 |
| Promotion / attack / interaction | 384 / 384 / 0 ordering points |
| Promotion predicate | `original_seventh_proxy` |
| Attack predicate | `pawn_risk_filtered_major_attack` |
| Native source | [E047-A-attack-filter.patch](../../research/engine/patches/E047-A-attack-filter.patch) |
| Patch Git blob | `72caedf42261d833045a03039864a014126ecbdf` |
| Status | Patch exists; build, tests and match not verified. |

The patch is an alternative **complete** patch against the pinned clean upstream revision, not a patch to stack onto Magnitude. Settings are not centipawns. No NNUE, capture, pruning or search changes are implied. See [shared protocol](../README.md) and [machine-readable configuration](engine.json).

## Controlled comparisons

M384 (same weights, unfiltered attack), plus pinned SF19.

Primary diagnostic: Filtered/unfiltered cases, false suppression of sound moves, tactical regressions, runtime cost.

## Variations

| Variant | Status | Intended change |
| --- | --- | --- |
| A320 | Proposed; not implemented | Lower intensity, same filter. |
| A448 | Proposed; not implemented | Higher intensity, same filter. |
| SENTINEL-RISK | Proposed; not implemented | Conditional offline calibrated RISK + VOC successor; no timed activation until independent benefit and hard-budget enforcement established. |

Freeze any variation before opening selection and record source, patch, network, compiler and binary hashes. Avoid retesting duplicate binaries under new names. No variation is a demonstrated improvement.

## Promotion gate

1. Build and prove legal move/perft/UCI and disabled-component parity.
2. Record feature activations, common-qualified signed decision gain and actual nodes/time.
3. Screen at matched 10+0.1 with fresh reversed opening pairs. Compare with baseline and lineage controls.
4. Advance only when independent evidence justifies further investment. A small match is a screen, not a strength certificate.

No binaries, tests, training or matches are created or run by this registry.
