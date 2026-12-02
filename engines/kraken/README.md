# LOBE-03 — KRAKEN

**Foundational experiment:** Moderately greater quiet-pawn threat priority improves discovery of consequential threats before a short search expires.

## Initial configuration

| Field | Value |
| --- | --- |
| Variant | M448 |
| Promotion / attack / interaction | 448 / 448 / 0 ordering points |
| Promotion predicate | `original_seventh_proxy` |
| Attack predicate | `major_attack` |
| Native source | [E048-M448.patch](../../research/engine/patches/E048-M448.patch) |
| Patch Git blob | `e6405d0a18ab28c28d192aacaae4ddac58e2a132` |
| Status | Patch exists; build, tests and match not verified. |

The patch is an alternative **complete** patch against the pinned clean upstream revision, not a patch to stack onto Magnitude. Settings are not centipawns. No NNUE, capture, pruning or search changes are implied. See [shared protocol](../README.md) and [machine-readable configuration](engine.json).

## Controlled comparisons

M384 and M320; compare only on common opening pairs and same hardware.

Primary diagnostic: Early leader discovery, qualified sibling ranking, harmful changes and equal-time score.

## Variations

| Variant | Status | Intended change |
| --- | --- | --- |
| M416 | Proposed; not implemented | Intermediate intensity. |
| M480 | Proposed; not implemented | Higher intensity without changing features. |
| KRAKEN-N004-RANK | Proposed; not implemented | Conditional future uniform sibling-ranking NNUE successor; same architecture and frozen accepted dataset. Needs training/export/native parity. |

Freeze any variation before opening selection and record source, patch, network, compiler and binary hashes. Avoid retesting duplicate binaries under new names. No variation is a demonstrated improvement.

## Promotion gate

1. Build and prove legal move/perft/UCI and disabled-component parity.
2. Record feature activations, common-qualified signed decision gain and actual nodes/time.
3. Screen at matched 10+0.1 with fresh reversed opening pairs. Compare with baseline and lineage controls.
4. Advance only when independent evidence justifies further investment. A small match is a screen, not a strength certificate.

No binaries, tests, training or matches are created or run by this registry.
