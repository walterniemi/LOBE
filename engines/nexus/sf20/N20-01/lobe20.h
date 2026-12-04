// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <cstdint>
#ifdef LOBE20_COUNT
#include <algorithm>
#include <cstdlib>
#include <iostream>
#endif
namespace Stockfish::Lobe20 {
enum class Arm { PA, SAFE, DEPTH, CONTEXT };
#ifdef LOBE20_OFF
inline constexpr bool enabled = false;
#else
inline constexpr bool enabled = true;
#endif
constexpr int depth_weight(int d) noexcept { return d <= 3 ? 4096 : d <= 7 ? 2731 : 1365; }
constexpr int context_weight(int h) noexcept { return h >= -21845 && h <= 21845 ? 4096 : 1365; }
constexpr int bonus(Arm arm, bool p, bool a, bool safe, int d, int h) noexcept {
    if (arm == Arm::SAFE && !safe) return 0;
    const int w = arm == Arm::DEPTH ? depth_weight(d) :
                  arm == Arm::CONTEXT ? context_weight(h) : 4096;
    return w * (int(p) + int(a));
}
constexpr bool eligible(bool pawn, bool normal, bool tt, int d) noexcept {
    return pawn && normal && !tt && d > 0;
}
enum Metric { eligible_moves, p00, p01, p10, p11, h_weak, h_strong, depth_shallow, depth_mid, depth_deep, see_calls, see_pass, applied, bonus_total, score_neg_large, score_neg_small, score_pos_small, score_pos_large, gap_le384, gap_le4096, gap_le8192, gap_gt8192, gap_no_peer, sort_boundary, good_boundary, lists, changed_lists, rank_displaced, COUNT_METRICS };
#ifdef LOBE20_COUNT
inline thread_local std::uint64_t counters[COUNT_METRICS]{};
inline void add(Metric m, std::uint64_t n = 1) noexcept { counters[m] += n; }
inline void reset() noexcept { std::fill_n(counters, COUNT_METRICS, 0); }
inline void report() {
    constexpr const char* names[] = {"eligible_moves","p00","p01","p10","p11","h_weak","h_strong","depth_shallow","depth_mid","depth_deep","see_calls","see_pass","applied","bonus_total","score_neg_large","score_neg_small","score_pos_small","score_pos_large","gap_le384","gap_le4096","gap_le8192","gap_gt8192","gap_no_peer","sort_boundary","good_boundary","lists","changed_lists","rank_displaced"};
    static_assert(sizeof(names)/sizeof(*names) == COUNT_METRICS);
    std::cerr << "LOBE20";
    for (int i=0; i<COUNT_METRICS; ++i) std::cerr << ' ' << names[i] << '=' << counters[i];
    std::cerr << std::endl;
}
#else
inline void reset() noexcept {}
inline void report() noexcept {}
#endif
}
