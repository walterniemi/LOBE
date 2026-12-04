# CALIBRATION source verification receipt

**Implementation:** 460fe95aa706bf91111d4d7765259cb534e39638  
**Upstream:** SF20-dev 96b1f64ec4b4bf725e6e5443fe99d14bac003f81

## Completed checks
- Retrieved exact committed helper and unit-test source from GitHub. Local files matched Git blob SHA-1: helper 0e0aaac33b25b57ea507459fad7c079cd338dba8; unit test a845960acd87241376a48e241939371fc8c6c113.
- GCC 14.2.0, C++17, -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=undefined: helper tests passed in COMP, OFF and COUNT configurations (three successful process exits). These are standalone helper tests, not engine builds.
- Arithmetic tests cover sign symmetry, extreme score difference, clipping, initial state, aliasing, decay, saturation, 32 KiB size and 81,925 bounded update cases; COUNT tests cover bin and margin-counter aggregation.
- Parsed committed patch (e5072f62a95666ae8f9aa918c8e34a4c3b44996d), verified every declared old/new hunk length and matched all 12 hunks against the exact upstream source blobs; forward and reverse replay restored the original bytes. This is a source-context check, not a native git apply invocation.

## Not yet completed
Native engine compilation, actual git apply/reverse/reapply, perft, S020/OFF bench and trace parity, COMP/COUNT parity, natural activation, overhead measurement, game execution and strength validation. A verified full NNUE hash and file are required on the build host. No tournament or remote job was launched.

## Research boundary
The estimator is clipped mean absolute residual, not statistical variance, and the targets are selectively observed search scores. Diagnostic bins support descriptive checks, not independent predictive validation. Full-key aliasing, alternative decay, context refinement and causal economic analysis are future separately frozen experiments; they are not implemented as competitive variants. Do not optimize constants from screening results.
