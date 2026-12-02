# Research charter

Objective: improve chess strength at constrained computation (initial research targets: 100,000 nodes and approximately 200 ms; separately measured, not assumed equivalent). Optimize generality, ARM64 latency, memory and correctness. Every subsystem is open to investigation, including already strong ones.

S000 is immutable as a reference. Preserve exact source/network hashes. One hypothesis and one control per initial experiment. No unsupported ratings, autonomous batches, deployment or app changes. Existing LOBE charter and owner authority remain binding. Source code may be modified under its license; retain provenance and notices. C/C++ rewrites require correctness and performance evidence, not language preference.

Promotion requires reproducible correctness and independent strength or efficiency evidence. Negative and inconclusive results belong in the record. Test combined modifications separately.
