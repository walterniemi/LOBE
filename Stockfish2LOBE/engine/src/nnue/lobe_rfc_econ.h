// SPDX-License-Identifier: GPL-3.0-or-later
#ifndef LOBE_RFC_ECON_H_INCLUDED
#define LOBE_RFC_ECON_H_INCLUDED
#include "lobe_rfc_live.h"

namespace Stockfish::Eval::NNUE::LobeRfc {

enum class EconomicPath { Bypass, Invalid, Zero, Delta, Rebuild };

// Bypass is not invalidation. The caller must preserve the prior slot exactly.
// MEMO uses the same admission threshold as E4, but never constructs deltas.
template<unsigned Threshold, bool Memo, typename Range, typename List>
EconomicPath economic_plan(bool valid, const LiveSnapshot& old, const Range& active,
                           LiveSnapshot& current, List& removed, List& added) {
    static_assert(Threshold == 0 || Threshold == 4 || Threshold == 8);
    if (active.size() <= Threshold) return EconomicPath::Bypass;
    if (!current.assign<false>(active)) return EconomicPath::Invalid;
    if constexpr (Memo) {
        if (valid && old.size == current.size
            && std::equal(old.ids.begin(), old.ids.begin() + old.size, current.ids.begin()))
            return EconomicPath::Zero;
        return EconomicPath::Rebuild;
    } else {
        switch (plan<false>(valid, old, current, removed, added)) {
        case Path::Zero: return EconomicPath::Zero;
        case Path::Delta: return EconomicPath::Delta;
        case Path::Rebuild: return EconomicPath::Rebuild;
        }
        return EconomicPath::Invalid;
    }
}

inline bool uses_cache(EconomicPath p) {
    return p == EconomicPath::Zero || p == EconomicPath::Delta || p == EconomicPath::Rebuild;
}

}  // namespace Stockfish::Eval::NNUE::LobeRfc
#endif
