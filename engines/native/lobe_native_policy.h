// SPDX-License-Identifier: GPL-3.0-or-later
#ifndef LOBE_NATIVE_POLICY_H_INCLUDED
#define LOBE_NATIVE_POLICY_H_INCLUDED

namespace Stockfish::LobeNative {

// All coefficients are frozen experimental internal units, not UCI cp.
// Signed cross terms distinguish supported opportunities from pawn risk.
constexpr int relation(bool fork, bool support, bool risk) noexcept {
    return 192 * int(fork) + 64 * int(support) - 96 * int(risk)
         + 256 * int(fork && support) - 320 * int(fork && risk);
}

// Apply a marginal, not absolute, relationship score to a quiet knight move.
constexpr int relation_delta(bool oldFork, bool oldSupport, bool oldRisk,
                             bool newFork, bool newSupport, bool newRisk) noexcept {
    return relation(newFork,newSupport,newRisk) - relation(oldFork,oldSupport,oldRisk);
}

// The threat proxy is a pawn attack on a non-pawn piece not pawn-supported.
// White-black difference is converted to the mover's perspective by the caller.
constexpr int exposure(int minors, int majors) noexcept {
    return 12 * minors + 24 * majors;
}
constexpr int risk_residual(int own, int enemy) noexcept {
    const int raw = enemy - own;
    return raw < -96 ? -96 : raw > 96 ? 96 : raw;
}

// One ordinary LMR relief per root search, not an independent extension or
// separate search. The existing search stop/time mechanism remains authoritative.
struct Relief {
    bool enabled = false;
    bool spent = false;
    constexpr bool take(bool root, bool checking, bool quiet, int iteration,
                        int reduced, int nominal, bool stopped) noexcept {
        if (!enabled || spent || !root || !checking || !quiet || stopped
            || iteration < 6 || reduced >= nominal)
            return false;
        spent = true;
        return true;
    }
};

static_assert(relation(false,false,false) == 0);
static_assert(relation(true,true,false) == 512);
static_assert(relation(true,false,true) == -224);
static_assert(relation_delta(false,false,false,true,true,false) == 512);
static_assert(risk_residual(120,0) == -96);
static_assert(risk_residual(0,120) == 96);
static_assert(risk_residual(24,24) == 0);
}
#endif
