# LOBE-08 — QUANTUM

**Foundational experiment:** A classical nonlinear interaction between two binary features can improve ordering relative to additive weights.

## Initial configuration

| Field | Value |
| --- | --- |
| Variant | QIMO |
| Promotion / attack / interaction | 256 / 256 / 256 ordering points |
| Promotion predicate | `original_seventh_proxy` |
| Attack predicate | `major_attack` |
| Native source | [E020-E-qimo.patch](../../research/engine/patches/E020-E-qimo.patch) |
| Patch Git blob | `972700c34e37380ea078cdc1267dbda18b0f6e4e` |
| Status | Patch exists; build, tests and match not verified. |

The patch is an alternative **complete** patch against the pinned clean upstream revision, not a patch to stack onto Magnitude. Settings are not centipawns. No NNUE, capture, pruning or search changes are implied. See [shared protocol](../README.md) and [machine-readable configuration](engine.json).

## Controlled comparisons

M384 (same both-active bonus), E020-D (same individual weights, zero interaction), E020-G negative-interaction control. No quantum computation claim.

Primary diagnostic: Four feature strata (00/01/10/11), interaction contrast, signed ranking and runtime cost.

## Variations

| Variant | Status | Intended change |
| --- | --- | --- |
| QIMO-D | Existing patch; unverified | Isolate interaction from single-feature weights. |
| QIMO-G | Existing patch; unverified | Negative interaction control; not assumed stronger. |
| QIMO-I128 | Proposed; not implemented | Smaller positive interaction. |
| QUANTUM-ISA-R8 | Proposed; not implemented | Conditional signed rank-8 relational model; compare ordinary factorized/product-pooling controls at matched bytes and cycles. |

Freeze any variation before opening selection and record source, patch, network, compiler and binary hashes. Avoid retesting duplicate binaries under new names. No variation is a demonstrated improvement.

## Promotion gate

1. Build and prove legal move/perft/UCI and disabled-component parity.
2. Record feature activations, common-qualified signed decision gain and actual nodes/time.
3. Screen at matched 10+0.1 with fresh reversed opening pairs. Compare with baseline and lineage controls.
4. Advance only when independent evidence justifies further investment. A small match is a screen, not a strength certificate.

No binaries, tests, training or matches are created or run by this registry.
