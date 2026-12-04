#pragma once
// RD-002 shared instrumentation and admission control
// (Stockfish2LOBE/evidence/RD-002-enhancement-plan.md §3.1).
//
// Compile modes (at most one, except PARENT may combine with DIAG):
//   (none)              competitive build of the enhanced model
//   LOBE_RD2_OFF        mechanism compiled out; must be bench-identical to pristine S000
//   LOBE_RD2_PARENT     reproduces the frozen parent exactly (the enhancement disabled)
//   LOBE_RD2_DIAG       counters only; search identical to the build without DIAG
//   LOBE_RD2_ADMIT      randomized admission among predicate events (p from LOBE_RD2_P, default 1/2)
//   LOBE_RD2_PLACEBO    laboratory placebo: events drawn at random from the guard population at rate
//                       LOBE_RD2_RATE (required), then randomized admission with LOBE_RD2_P
//
// Counters never influence search. The coin is a pure function of (position key, move, ply, seed): no RNG
// state and no dependence on node counts or time. Probabilities are in units of 1/65536.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>

namespace RD2 {
using U = std::uint64_t;

#ifdef LOBE_RD2_OFF
inline constexpr bool enabled = false;
#else
inline constexpr bool enabled = true;
#endif
#ifdef LOBE_RD2_PARENT
inline constexpr bool parent = true;
#else
inline constexpr bool parent = false;
#endif
#ifdef LOBE_RD2_ADMIT
inline constexpr bool admit_mode = true;
#else
inline constexpr bool admit_mode = false;
#endif
#ifdef LOBE_RD2_PLACEBO
inline constexpr bool placebo_mode = true;
#else
inline constexpr bool placebo_mode = false;
#endif
#if defined(LOBE_RD2_DIAG) || defined(LOBE_RD2_ADMIT) || defined(LOBE_RD2_PLACEBO)
inline constexpr bool diag = true;
#else
inline constexpr bool diag = false;
#endif
inline constexpr bool randomized = admit_mode || placebo_mode;

static_assert(!(admit_mode && placebo_mode), "ADMIT and PLACEBO are exclusive");
static_assert(!(parent && randomized), "PARENT reproduces the frozen parent only");
static_assert(enabled || !(parent || diag), "OFF excludes every other mode");

inline constexpr const char* mode_name = !enabled     ? "off"
                                       : placebo_mode ? "placebo"
                                       : admit_mode   ? "admit"
                                       : parent       ? (diag ? "parent-diag" : "parent")
                                       : diag         ? "diag"
                                                      : "comp";

// ---------------------------------------------------------------- probabilities (randomized modes only)
inline unsigned env_probability(const char* name, long fallback) {
    const char* s = std::getenv(name);
    long        v = fallback;
    if (s && *s)
    {
        char* end = nullptr;
        v         = std::strtol(s, &end, 10);
        if (*end)
            v = -1;
    }
    if (v < 0 || v > 65536)
    {
        std::fprintf(stderr, "RD2 invalid or missing %s (0..65536 required)\n", name);
        std::abort();
    }
    return unsigned(v);
}
inline unsigned p_admit() {
    static const unsigned v = env_probability("LOBE_RD2_P", 32768);
    return v;
}
inline unsigned p_rate() {
    static const unsigned v = env_probability("LOBE_RD2_RATE", -1);
    return v;
}
// Placebo relief magnitude in reduction units (G3X laboratory placebo only), calibrated on D2-cal so the
// placebo's mean dose matches the predicate events' mean relief. Required in that mode.
inline int placebo_relief() {
    static const int v = int(env_probability("LOBE_RD2_RELIEF", -1));
    return v;
}

// ---------------------------------------------------------------- deterministic coin
constexpr U mix64(U x) {  // splitmix64 finalizer
    x ^= x >> 30;
    x *= 0xbf58476d1ce4e5b9ULL;
    x ^= x >> 27;
    x *= 0x94d049bb133111ebULL;
    x ^= x >> 31;
    return x;
}
inline constexpr U SEED_ADMIT   = 0x52443030322d4131ULL;  // "RD002-A1"
inline constexpr U SEED_PLACEBO = 0x52443030322d5031ULL;  // "RD002-P1"
constexpr unsigned coin(U key, unsigned move, int ply, U seed) {
    return unsigned(mix64(key ^ (U(move) * 0x9e3779b97f4a7c15ULL) ^ (U(unsigned(ply)) << 56) ^ seed)
                    & 0xffffU);
}

// Event class for one candidate event: 0 none, 1 treated, 2 withheld.
// guard: the population on which the mechanism could act; pred: the mechanism's predicate.
inline int decide(bool guard, bool pred, U key, unsigned move, int ply) {
    if constexpr (!enabled)
        return 0;
    else if constexpr (placebo_mode)
    {
        if (!guard || coin(key, move, ply, SEED_PLACEBO) >= p_rate())
            return 0;
        return coin(key, move, ply, SEED_ADMIT) < p_admit() ? 1 : 2;
    }
    else if constexpr (admit_mode)
    {
        if (!guard || !pred)
            return 0;
        return coin(key, move, ply, SEED_ADMIT) < p_admit() ? 1 : 2;
    }
    else
        return guard && pred ? 1 : 0;
}

// ---------------------------------------------------------------- native arithmetic helpers (unit-tested)
// Child depth after S000's hindsight adjustment (search.cpp:867-870).
constexpr int hindsight(int d, int priorReduction, bool opponentWorsening, bool evalSumAbove166) {
    if (priorReduction >= 3 && !opponentWorsening)
        ++d;
    if (priorReduction >= 2 && d >= 2 && evalSumAbove166)
        --d;
    return d;
}
// Delivered dose of a +1 relief: child depth with relief and reported reduction `seenR`, minus native.
constexpr int dose(int dNative, int nativeR, int seenR, bool ow, bool e) {
    return hindsight(dNative + 1, seenR, ow, e) - hindsight(dNative, nativeR, ow, e);
}
// NEXUS-GEN2 DISSENT relief and boundary rule.
constexpr int  g2_relief(int recentSum) { return 512 + std::min(512, (recentSum - 2048) / 8); }
constexpr bool g2_cross(int r, int relief) { return (r - relief) / 1024 < r / 1024; }

// ---------------------------------------------------------------- counters
enum Counter {
    guard, eligible, applied, withheld,
    raise_t, raise_w, cut_t, cut_w, best_t, best_w, nodes_t, nodes_w,
    dose0, dose1, dose2, doseother, pdose0, pdose1, pdose2, pdoseother,
    g2cross, rescue_t, rescue_w,
    node_t, node_w, node_nodes_t, node_nodes_w, node_cut_t, node_cut_w, node_cutidx_t, node_cutidx_w,
    detected, deferred, deferred_emitted, ord_errors, list_overflow,
    relief_sum, native_d1,
    count
};
inline constexpr const char* names[count] = {
    "guard", "eligible", "applied", "withheld",
    "raise_t", "raise_w", "cut_t", "cut_w", "best_t", "best_w", "nodes_t", "nodes_w",
    "dose0", "dose1", "dose2", "doseother", "pdose0", "pdose1", "pdose2", "pdoseother",
    "g2cross", "rescue_t", "rescue_w",
    "node_t", "node_w", "node_nodes_t", "node_nodes_w", "node_cut_t", "node_cut_w", "node_cutidx_t",
    "node_cutidx_w",
    "detected", "deferred", "deferred_emitted", "ord_errors", "list_overflow",
    "relief_sum", "native_d1"};

struct State {
    std::array<U, count>             c{};
    std::array<std::int16_t, 256>    relief{};  // native reduction of a treated LMR event, by parent ply
};
inline thread_local State state{};

inline void reset() {
    if constexpr (diag)
        state = State{};
}
inline void add(Counter k, U n = 1) {
    if constexpr (diag)
        state.c[k] += n;
    else
    {
        (void) k;
        (void) n;
    }
}
inline void report() {
    if constexpr (diag)
    {
        std::fprintf(stderr, "RD2 mode=%s", mode_name);
        if constexpr (randomized)
            std::fprintf(stderr, " p=%u", p_admit());
        if constexpr (placebo_mode)
            std::fprintf(stderr, " rate=%u", p_rate());
        if (std::getenv("LOBE_RD2_RELIEF"))
            std::fprintf(stderr, " relief=%d", placebo_relief());
        for (unsigned i = 0; i < count; ++i)
            std::fprintf(stderr, " %s=%llu", names[i], static_cast<unsigned long long>(state.c[i]));
        std::fputc('\n', stderr);
    }
}

// Event outcome after the move's complete search (re-searches included).
inline void outcome(int cls, bool raised, bool cut, U nodes) {
    if constexpr (diag)
    {
        if (cls == 1)
        {
            state.c[raise_t] += raised;
            state.c[cut_t] += cut;
            state.c[nodes_t] += nodes;
        }
        else if (cls == 2)
        {
            state.c[raise_w] += raised;
            state.c[cut_w] += cut;
            state.c[nodes_w] += nodes;
        }
    }
    else
    {
        (void) cls;
        (void) raised;
        (void) cut;
        (void) nodes;
    }
}

// Dose classification: the parent marks a treated LMR search; the child classifies at its hindsight step.
inline void mark(int ply, int nativeR) {
    if constexpr (diag)
    {
        if (ply >= 0 && ply < 256)
            state.relief[ply] = std::int16_t(nativeR);
    }
    else
    {
        (void) ply;
        (void) nativeR;
    }
}
inline void unmark(int ply) {
    if constexpr (diag)
    {
        if (ply >= 0 && ply < 256)
            state.relief[ply] = 0;
    }
    else
        (void) ply;
}
// depthIn is the child's input depth (native depth + 1). parentRule: the reported reduction is newDepth - d.
inline void classify(int parentPly, int depthIn, bool ow, bool e) {
    if constexpr (diag)
    {
        if (parentPly < 0 || parentPly >= 256 || !state.relief[parentPly])
            return;
        const int R           = state.relief[parentPly];
        state.relief[parentPly] = 0;
        const int dn          = depthIn - 1;
        const int active      = dose(dn, R, parent ? R - 1 : R, ow, e);
        const int parentRule  = dose(dn, R, R - 1, ow, e);
        add(active == 0 ? dose0 : active == 1 ? dose1 : active == 2 ? dose2 : doseother);
        add(parentRule == 0 ? pdose0 : parentRule == 1 ? pdose1 : parentRule == 2 ? pdose2 : pdoseother);
    }
    else
    {
        (void) parentPly;
        (void) depthIn;
        (void) ow;
        (void) e;
    }
}

// Per-node attribution of the final best move to treated or withheld events. Empty in non-DIAG builds.
template<bool D>
struct NodeLogT {
    std::array<std::uint16_t, 32> t{}, w{};
    int                           nt = 0, nw = 0;
    void                          note(int cls, std::uint16_t move) {
        auto& list = cls == 1 ? t : w;
        int&  n    = cls == 1 ? nt : nw;
        if (cls != 1 && cls != 2)
            return;
        if (n < int(list.size()))
            list[n++] = move;
        else
            add(list_overflow);
    }
    void finish(std::uint16_t best) {
        if (!best)
            return;
        if (std::find(t.begin(), t.begin() + nt, best) != t.begin() + nt)
            add(best_t);
        else if (std::find(w.begin(), w.begin() + nw, best) != w.begin() + nw)
            add(best_w);
    }
};
template<>
struct NodeLogT<false> {
    void note(int, std::uint16_t) {}
    void finish(std::uint16_t) {}
};
using NodeLog = NodeLogT<diag>;

}  // namespace RD2
