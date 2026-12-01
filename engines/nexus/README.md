# LOBE-07 — NEXUS

**Foundational experiment:** Promotion readiness and attack-risk filtering may complement each other rather than simply add independent benefits.

## Initial configuration

| Field | Value |
| --- | --- |
| Variant | PA384 |
| Promotion / attack / interaction | 384 / 384 / 0 ordering points |
| Promotion predicate | `promotion_ready` |
| Attack predicate | `pawn_risk_filtered_major_attack` |
| Native source | [E047-PA-combined.patch](../../research/engine/patches/E047-PA-combined.patch) |
| Patch Git blob | `e159a27b774e44c4d4980411373d634fa7bf630e` |
| Status | Patch exists; build, tests and match not verified. |

The patch is an alternative **complete** patch against the pinned clean upstream revision, not a patch to stack onto Magnitude. Settings are not centipawns. No NNUE, capture, pruning or search changes are implied. See [shared protocol](../README.md) and [machine-readable configuration](engine.json).

## Controlled comparisons

Factorial M384/P384/A384/PA384, common openings. Interaction = PA384 - P384 - A384 + M384 on a common outcome scale.

Primary diagnostic: Factorial interaction, combined regressions, stage preservation and paired equal-time outcome.

## Variations

| Variant | Status | Intended change |
| --- | --- | --- |
| PA320 | Proposed; not implemented | Conservative combined predicates. |
| PA448 | Proposed; not implemented | Stronger combined predicates. |
| NEXUS-POL-R8 | Proposed; not implemented | Conditional stage-local integer POL rank 8 (quiet stage only). Compare SF, M384, SF+POL, M384+POL; no production search changes until native parity and overhead gates. |

Freeze any variation before opening selection and record source, patch, network, compiler and binary hashes. Avoid retesting duplicate binaries under new names. No variation is a demonstrated improvement.

## Promotion gate

1. Build and prove legal move/perft/UCI and disabled-component parity.
2. Record feature activations, common-qualified signed decision gain and actual nodes/time.
3. Screen at matched 10+0.1 with fresh reversed opening pairs. Compare with baseline and lineage controls.
4. Advance only when independent evidence justifies further investment. A small match is a screen, not a strength certificate.

No binaries, tests, training or matches are created or run by this registry.
