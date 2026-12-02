# S016 — Relational Finny Cache, increment 1

Status: standalone kernel tested; opt-in native observation path prepared, not built. No weights or evaluated values changed.

Pinned source: refresh function reconstructs combined FullThreats/PP_3Wide active indices after updating cached piece-square weights. Relational indices depend on perspective and king file half (OrientTBL[ksq] XOR 56*perspective). Four snapshots per existing per-thread AccumulatorCaches, invalidated by clear(). Sorted multisets retain repeated indices. Difference returns removed and added occurrences in bounded arrays. Capacity 256; accepted combined indices 0..64367. No allocation in kernel. This is an observation cache, NOT the proposed live relational accumulator.

## Standalone test
From engine research directory Stockfish2LOBE:
    g++ -std=c++17 -O2 -Wall -Wextra -Werror -pedantic -I engine/src/nnue experiments/S016-RFC/test_rfc.cpp -o rfc_test
    ./rfc_test
Repeat with -O1 -g -fsanitize=undefined (where supported). Independent histogram, exact minimal delta count, modular uint16/uint32 lanes, repeated indices, empty and full capacity, invalid IDs and snapshot reset. This is synthetic arithmetic, not actual NNUE parity.

## Native profiling
Build in separate clean checkout from pristine S000 and this commit, with same compiler, ARCH, network and options. In this candidate use upstream Makefile's EXTRACXXFLAGS=-DLOBE_RFC_PROFILE (all translation units, clean build). Without define the new profiling members and calls are absent. Example from engine/src:
    make -j2 build ARCH=x86-64-avx2 EXTRACXXFLAGS=-DLOBE_RFC_PROFILE
Choose an actual supported ARCH on your hardware. Original NNUE must be available and verified; the example may fetch missing networks via normal upstream build rules. Do not use this example to overwrite a baseline executable. Native build is pending.
Run fixed-node bench / root suite with Threads=1 and Hash=32, capture stderr, quit cleanly. Compare deterministic outputs with original and macro-off builds. No tournament launched.

On cache destruction the diagnostic emits one LOBE_RFC_PROFILE summary per active cache. evaluations counts accumulator evaluate calls; refreshes counts full refresh calls only (one perspective per call); warm counts prior valid snapshots of same orientation; rejected counts invalid/oversized snapshots. full_vectors and min_vectors exclude rejected snapshots; min_vectors = sum of min(current_count, delta_count) for warm and current_count for cold. warm_delta_vectors is summed over warm calls only. beneficial counts strictly fewer vector updates before overhead. refresh_ns measures full original refresh including PSQ work, not isolated relational runtime; shadow_ns measures profiling sorting/diff overhead. Timers perturb execution; do not claim speed from this build. Aggregate counts across all cache summaries, retain raw stderr; reject or explain nonzero rejected. Profile with sampling hardware counters separately for actual relational cost and Amdahl share; refresh_ns / wall time is only a diagnostic upper-bound proxy with one worker, not exact RFC opportunity.

## Next gate
Use overlap and actual cycles to decide whether a live relational accumulator is justified. If justified, separately implement zero-bias relational int16 and all eight PSQT sums, same SIMD wrap semantics, cold rebuild/cheaper multiset delta, network invalidation, no loss of multiplicities. Compare every coordinate against original across real legal sequences, king-half changes, castling, EP, promotions and make/unmake. Reject any unexplained mismatch or net throughput regression. No live RFC yet.

## Increment II — live candidate (native build pending)

Build LOBE_RFC_LIVE for general sort; add LOBE_RFC_FAST for insertion sort on <=16 indices and early identical-prefix check. LOBE_RFC_VERIFY adds original-order full reconstruction and checks each of 1024 coordinates and eight PSQT buckets on every full refresh, with fatal mismatch even in release builds. Both live modes use existing SIMD kernels, four zero-bias relational slots, invalidated in cache.clear(), prefix-only snapshot copies, and zero/delta/rebuild paths. Rebuild if delta count is not strictly smaller than active count (not an empirically calibrated cycle model). Invalid snapshot falls back to original evaluation and invalidates the slot. No network or search changes. The verification build reports path counts, actual relational weight-vector applications (excludes verification copies and combine cost), active and warm-delta histograms. The separate original shadow profile remains available. Full native build, native parity and speed remain pending. See RUN_LIVE.md for test procedure.

## Increment III — economic admission

E0/E4/E8 bypass active counts <=0/4/8 before sorting or multiset comparison. Use original native in-place accumulation and preserve the last admitted slot (snapshot, relational lanes, PSQT, valid flag). Invalid admitted snapshots invalidate their slot; network clear invalidates all. MEMO has E4 admission but only exact sorted multiset hits, no delta construction; misses rebuild/store as before. All admitted rebuilds still incur separate cache construction. Compare II_LIVE (frozen Increment II) and OFF against these four variants; no FAST small-list change in this experiment. VERIFY checks all full-refresh lanes, including bypasses. Count bypass, retained (valid slots preserved), bypass_vectors and actual applied vector counts; do not interpret MEMO's omitted delta histogram as zero differences. See RUN_ECON.md. Full native build and timing pending.
