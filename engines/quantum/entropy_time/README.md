# ENTROPY-TIME minimal admission
Exact Gen V FLOW-ENTROPY time policy without QREL ordering. Clean patch consists of unchanged Gen V header and search.cpp patch only. Diagnostic twin emits UCI info strings with multiplier, weights, soft budget and kernel duration. No NNUE, move ordering, reduction or hard time changes.

Build three binaries (clean SF19, ENTROPY-TIME, trace twin). Sequential admission uses six earlier Gen V games, roots and available ply 20/60 positions, preserving history. Fixed 200k-node search tests inactive behavior and throughput; ordinary clocks 10+0.1 and 1+0.1 test activation. No concurrent review workload. Fixed-node NPS is not active-policy overhead; timing changes are noisy. Review report before any matches.

```powershell
cd C:\Users\walte\chessprogram\LOBE-OCTET
git fetch origin refs/heads/research/entropy-time-admission:refs/remotes/origin/research/entropy-time-admission
git worktree add --detach ../LOBE-ENTROPY-TIME origin/research/entropy-time-admission
cd ../LOBE-ENTROPY-TIME
py -3 -u engines/quantum/entropy_time/check_patches.py
py -3 -u engines/quantum/entropy_time/build_entropy.py --build
py -3 -u engines/quantum/entropy_time/admission.py --archive ..\LOBE-Arena\flow-generation5-study-v1-20261202T072049305278Z.zip --cpu 0 --run
```

Report: LOBE-Arena/entropy-time-admission.json. Native compilation, runtime and Windows tests pending. No other Gen VI policies built.
