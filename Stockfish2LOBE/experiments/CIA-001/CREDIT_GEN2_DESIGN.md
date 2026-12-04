# CREDIT Gen2: proposed design (not implemented, not built, not approved)

Three independent arms, each a separate patch against pristine S000. No combinations. Gen1 context buckets, eligibility guards, eight-observation warm-up, EMA divisor 16 and Q8 multiplier table (224..288) stay unchanged unless listed.

Notation: for cutoff i in context bucket c, b = native positive main-history bonus, C = subtree cost, f = multiplier.

| Arm | Single change | Proposed definition |
|---|---|---|
| CREDIT-N | Reward-weighted normalization | b' = b f / mu_c, mu_c = sum(b f) / sum(b) over **earlier** qualifying cutoffs in c; mu_c = 1 until warm |
| CREDIT-L | Logarithmic cost reference | EMA of log2(C) (fixed point); f chosen from the ratio C / 2^reference using Gen1 thresholds |
| CREDIT-R | Outlier-resistant reference | Once warm, update the Gen1 EMA with C clipped to [mean/4, 4 mean]; classify with unclipped C |

## Caveats to settle
- The offline formula sums over the whole bucket. An engine must be causal, so CREDIT-N is only approximately reward neutral; measure the residual.
- Integer rounding adds its own bias. Specify rounding and test it.
- The L and R definitions are proposals made here; the original CREDIT proposal attachment was not available.
- log2 averaging gives a geometric-mean reference, which sits below the arithmetic mean on skewed costs and so may shift rewards downward. N is not applied to L or R.

## Stored-history instrumentation (all arms, DIAG only)
At the main-history write: read entry `before`; apply the native bonus to a local copy; apply the adjusted bonus to the real entry. Count, per bucket:
- requested: sum of native b and adjusted b'
- stored: sum of (copy - before) and (entry - before), signed and absolute
- writes where b differs from b' but the stored result does not

This is a one-write counterfactual. Later decay, saturation and search divergence are not captured.

## Gates before any games
Standalone arithmetic tests; OFF-twin bench parity with S000; DIAG bench parity with the competitive binary; activation audit on positions **other than** the CIA-001 124; thresholds frozen before competition.
