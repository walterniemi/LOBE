# LOBE-04 — TITAN

**Foundational experiment:** A larger additive tactical ordering bias can be beneficial at very short budgets, but may over-prioritize weak pawn threats.

## Initial configuration

| Field | Value |
| --- | --- |
| Variant | M512 |
| Promotion / attack / interaction | 512 / 512 / 0 ordering points |
| Promotion predicate | `original_seventh_proxy` |
| Attack predicate | `major_attack` |
| Native source | [E048-M512.patch](../../research/engine/patches/E048-M512.patch) |
| Patch Git blob | `77fc9e75b0b01387e881028f732a15a9c2b41e86` |
| Status | Patch exists; build, tests and match not verified. |

The patch is an alternative **complete** patch against the pinned clean upstream revision, not a patch to stack onto Magnitude. Settings are not centipawns. No NNUE, capture, pruning or search changes are implied. See [shared protocol](../README.md) and [machine-readable configuration](engine.json).

## Controlled comparisons

M448 and M384; keep check bonus, history, captures and reductions unchanged.

Primary diagnostic: Consequential wins and losses, severe tactical regressions, cutoff quality and time forfeits.

## Variations

| Variant | Status | Intended change |
| --- | --- | --- |
| M512-A384 | Proposed; not implemented | High promotion emphasis, moderate attack emphasis. |
| M512-P384 | Proposed; not implemented | Moderate promotion emphasis, high attack emphasis. |
| TITAN-N004-EFF | Proposed; not implemented | Conditional consequence-weighted N004 network; compare matched value and uniform-rank arms on common data. |

Freeze any variation before opening selection and record source, patch, network, compiler and binary hashes. Avoid retesting duplicate binaries under new names. No variation is a demonstrated improvement.

## Promotion gate

1. Build and prove legal move/perft/UCI and disabled-component parity.
2. Record feature activations, common-qualified signed decision gain and actual nodes/time.
3. Screen at matched 10+0.1 with fresh reversed opening pairs. Compare with baseline and lineage controls.
4. Advance only when independent evidence justifies further investment. A small match is a screen, not a strength certificate.

No binaries, tests, training or matches are created or run by this registry.
