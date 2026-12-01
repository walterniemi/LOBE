# LOBE-02 — VELOCITY

**Foundational experiment:** Smaller ordering perturbations retain useful baseline history information and reduce wasted search.

## Initial configuration

| Field | Value |
| --- | --- |
| Variant | M320 |
| Promotion / attack / interaction | 320 / 320 / 0 ordering points |
| Promotion predicate | `original_seventh_proxy` |
| Attack predicate | `major_attack` |
| Native source | [E048-M320.patch](../../research/engine/patches/E048-M320.patch) |
| Patch Git blob | `e4e82ff03bb17961591e62125c7900c0d7c10a91` |
| Status | Patch exists; build, tests and match not verified. |

The patch is an alternative **complete** patch against the pinned clean upstream revision, not a patch to stack onto Magnitude. Settings are not centipawns. No NNUE, capture, pruning or search changes are implied. See [shared protocol](../README.md) and [machine-readable configuration](engine.json).

## Controlled comparisons

M384 and pinned SF19; compare with same predicates and unchanged network.

Primary diagnostic: Nodes to same reference move, elapsed time, NPS and quiet-stage cutoff rate.

## Variations

| Variant | Status | Intended change |
| --- | --- | --- |
| M288 | Proposed; not implemented | Lower intensity only. |
| M352 | Proposed; not implemented | Intermediate intensity only. |

Freeze any variation before opening selection and record source, patch, network, compiler and binary hashes. Avoid retesting duplicate binaries under new names. No variation is a demonstrated improvement.

## Promotion gate

1. Build and prove legal move/perft/UCI and disabled-component parity.
2. Record feature activations, common-qualified signed decision gain and actual nodes/time.
3. Screen at matched 10+0.1 with fresh reversed opening pairs. Compare with baseline and lineage controls.
4. Advance only when independent evidence justifies further investment. A small match is a screen, not a strength certificate.

No binaries, tests, training or matches are created or run by this registry.
