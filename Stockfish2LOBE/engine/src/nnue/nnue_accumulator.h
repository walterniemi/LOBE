/*
  Stockfish, a UCI chess playing engine derived from Glaurung 2.1
  Copyright (C) 2004-2026 The Stockfish developers (see AUTHORS file)

  Stockfish is free software: you can redistribute it and/or modify
  it under the terms of the GNU General Public License as published by
  the Free Software Foundation, either version 3 of the License, or
  (at your option) any later version.

  Stockfish is distributed in the hope that it will be useful,
  but WITHOUT ANY WARRANTY; without even the implied warranty of
  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
  GNU General Public License for more details.

  You should have received a copy of the GNU General Public License
  along with this program.  If not, see <http://www.gnu.org/licenses/>.
*/

// Class for difference calculation of NNUE evaluation function

#ifndef NNUE_ACCUMULATOR_H_INCLUDED
#define NNUE_ACCUMULATOR_H_INCLUDED

#include <array>
#include <cstddef>
#include <cstring>

#include "../types.h"
#include "../misc.h"
#include "nnue_architecture.h"
#include "nnue_common.h"

#ifdef LOBE_FLA_PROFILE
    #include "lobe_fla.h"
    #include <chrono>
    #include <cstdio>
#endif

#ifdef LOBE_RFC_PROFILE
    #include "lobe_rfc.h"
#endif
#ifdef LOBE_RFC_LIVE
    #include "lobe_rfc_live.h"
    #ifdef LOBE_RFC_ECON
        #include "lobe_rfc_econ.h"
    #endif
    #ifdef LOBE_RFC_VERIFY
        #include <cstdio>
    #endif
#endif

namespace Stockfish {
class Position;
}

namespace Stockfish::Eval::NNUE {

struct alignas(CacheLineSize) Accumulator;

class FeatureTransformer;

// Class that holds the result of affine transformation of input features,
// combined HalfKA + Threats
struct alignas(CacheLineSize) Accumulator {
    std::array<std::array<i16, L1>, COLOR_NB>          accumulation;
    std::array<std::array<i32, PSQTBuckets>, COLOR_NB> psqtAccumulation;
    std::array<bool, COLOR_NB>                         computed = {};
};


// AccumulatorCaches struct provides per-thread accumulator caches, where each
// cache contains multiple entries for each of the possible king squares.
// When the accumulator needs to be refreshed, the cached entry is used to more
// efficiently update the accumulator, instead of rebuilding it from scratch.
// This idea, was first described by Luecx (author of Koivisto) and
// is commonly referred to as "Finny Tables".
struct AccumulatorCaches {
    template<typename Network>
    AccumulatorCaches(const Network& network) {
        clear(network);
    }

    struct alignas(CacheLineSize) Entry {
        std::array<BiasType, L1>                accumulation;
        std::array<PSQTWeightType, PSQTBuckets> psqtAccumulation;
        std::array<Piece, SQUARE_NB>            pieces;
        Bitboard                                pieceBB;

        // To initialize a refresh entry, we set all its bitboards empty,
        // so we put the biases in the accumulation, without any weights on top
        void clear(const std::array<BiasType, L1>& biases) {
            accumulation = biases;
            std::memset(reinterpret_cast<std::byte*>(this) + offsetof(Entry, psqtAccumulation), 0,
                        sizeof(Entry) - offsetof(Entry, psqtAccumulation));
        }
    };

    template<typename Network>
    void clear(const Network& network) {
#ifdef LOBE_RFC_PROFILE
        rfcProfile.invalidate();
#endif
#ifdef LOBE_RFC_LIVE
        for (auto& slot : rfcLive) slot.valid = false;
#endif
        for (auto& entries1D : entries)
            for (auto& entry : entries1D)
                entry.clear(network.featureTransformer.biases);
    }

    std::array<Entry, COLOR_NB>& operator[](Square sq) { return entries[sq]; }

    std::array<std::array<Entry, COLOR_NB>, SQUARE_NB> entries;
#ifdef LOBE_RFC_PROFILE
    LobeRfc::Profile rfcProfile;
#endif
#ifdef LOBE_RFC_LIVE
    struct alignas(CacheLineSize) RelationalEntry {
        alignas(CacheLineSize) std::array<i16, L1> accumulation{};
        alignas(CacheLineSize) std::array<i32, PSQTBuckets> psqt{};
        LobeRfc::LiveSnapshot snapshot;
        bool valid = false;
    };
    std::array<RelationalEntry, 4> rfcLive;
#ifdef LOBE_RFC_VERIFY
    struct RfcAudit {
        unsigned long long zero = 0, delta = 0, rebuild = 0, fallback = 0, checked = 0;
        unsigned long long bypass = 0, retained = 0, bypassVectors = 0;
        unsigned long long originalVectors = 0, appliedVectors = 0;
        std::array<unsigned long long, 257> activeHistogram{};
        std::array<unsigned long long, 513> deltaHistogram{};
        ~RfcAudit() {
            if (!(zero + delta + rebuild + fallback + bypass)) return;
            std::fprintf(stderr, "LOBE_RFC_VERIFY zero=%llu delta=%llu rebuild=%llu fallback=%llu checked=%llu original_vectors=%llu applied_vectors=%llu bypass=%llu retained=%llu bypass_vectors=%llu\n",
                         zero, delta, rebuild, fallback, checked, originalVectors, appliedVectors, bypass, retained, bypassVectors);
            for (std::size_t i = 0; i < activeHistogram.size(); ++i)
                if (activeHistogram[i]) std::fprintf(stderr, "LOBE_RFC_ACTIVE %zu %llu\n", i, activeHistogram[i]);
            for (std::size_t i = 0; i < deltaHistogram.size(); ++i)
                if (deltaHistogram[i]) std::fprintf(stderr, "LOBE_RFC_DELTA %zu %llu\n", i, deltaHistogram[i]);
        }
    } rfcAudit;
#endif
#endif
};


struct AccumulatorState: public Accumulator, Dirties {};

class AccumulatorStack {
   public:
    static constexpr usize MaxSize = MAX_PLY + 1;

    [[nodiscard]] const AccumulatorState& latest() const noexcept;

    void     reset() noexcept;
    Dirties& push() noexcept;
    void     pop() noexcept;

    void evaluate(const Position&           pos,
                  const FeatureTransformer& featureTransformer,
                  // Silence spurious warning on GCC 10
                  [[maybe_unused]] AccumulatorCaches& cache) noexcept;

   private:
    [[nodiscard]] AccumulatorState& mut_latest() noexcept;

    void evaluate_side(Color                     perspective,
                       const Position&           pos,
                       const FeatureTransformer& featureTransformer,
                       // Silence spurious warning on GCC 10
                       [[maybe_unused]] AccumulatorCaches& cache,
                       usize                               last_usable_accum) noexcept;

    [[nodiscard]] usize find_last_usable_accumulator(Color perspective) const noexcept;

    void forward_update_incremental(Color                     perspective,
                                    const Position&           pos,
                                    const FeatureTransformer& featureTransformer,
                                    const usize               begin) noexcept;

    void backward_update_incremental(Color                     perspective,
                                     const Position&           pos,
                                     const FeatureTransformer& featureTransformer,
                                     const usize               end) noexcept;

    void forward_update_incremental_both(const Position&           pos,
                                         const FeatureTransformer& featureTransformer,
                                         usize                     white_begin,
                                         usize                     black_begin) noexcept;

#ifdef LOBE_FLA_T
    template<bool Both>
    bool fla_attempt(Color p, Square whiteOrSingleKsq, Square blackKsq,
                     const FeatureTransformer& ft, usize begin, usize end, unsigned kind);
#ifdef LOBE_FLA_VERIFY
    struct FlaTileAudit {
        // Kinds: 0 single, 1 catch-up, 2 shared. Length index n-2.
        unsigned long long attempted[3][2]{}, fused[3][2]{};
        ~FlaTileAudit();
    } flaTileAudit;
#endif
#endif
    std::array<AccumulatorState, MaxSize> accumulators;
#ifdef LOBE_FLA_PROFILE
    struct FlaProfile {
        using Count = unsigned long long;
        using Clock = std::chrono::steady_clock;
        LobeFla::Shadow<MaxSize> shadow;
        std::array<std::array<Count,MaxSize>,4> histogram{};
        struct Work {
            Count eligible=0, transitions=0, psqRaw=0, psqNet=0, threatRaw=0, threatNet=0;
            Count pawnRaw=0, pawnNet=0, endpointRaw=0, endpointNet=0, endpointChecked=0;
            Count endpointMismatch=0, discontinuity=0, capacity=0, boundary=0;
        };
        std::array<Work,4> work{};
        Count evaluations=0, already=0, refresh=0, hybrid=0, nativeForward=0, nativeBackward=0;
        Count evalNs=0, diagnosticNs=0;
        ~FlaProfile();
    } fla;
    void fla_record(Color perspective, Square ksq, usize lo, usize hi, LobeFla::Kind kind);
    void fla_observe(const Position& pos, usize white, usize black);
#endif
    usize                                 size = 1;
};

}  // namespace Stockfish::Eval::NNUE

#endif  // NNUE_ACCUMULATOR_H_INCLUDED
