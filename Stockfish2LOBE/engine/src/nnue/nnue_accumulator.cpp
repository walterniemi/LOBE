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

#include "nnue_accumulator.h"

#include <algorithm>
#include <cassert>
#include <new>

#include "../bitboard.h"
#include "../misc.h"
#include "../position.h"
#include "../types.h"
#include "nnue_architecture.h"
#include "nnue_common.h"
#include "nnue_feature_transformer.h"  // IWYU pragma: keep
#include "simd.h"

#ifdef LOBE_FLA_T
    #include "lobe_fla_tile.h"
    #include <cstdio>
    #include <cstdlib>
    #if LOBE_FLA_T < 1 || LOBE_FLA_T > 3
        #error "FLA-T mode must be 1 (T2S), 2 (T2A), or 3 (T23)"
    #endif
    #if !defined(VECTOR) || defined(USE_RVV)
        #error "Initial FLA-T requires fixed-width native SIMD"
    #endif
    #if defined(LOBE_FLA_PROFILE) || defined(LOBE_RFC_LIVE) || defined(LOBE_RFC_PROFILE)
        #error "Run FLA-T alone"
    #endif
#elif defined(LOBE_FLA_VERIFY)
    #error "FLA verification requires a tile candidate"
#endif

#if defined(LOBE_FLA_PROFILE) && (defined(LOBE_RFC_LIVE) || defined(LOBE_RFC_PROFILE))
    #error "Run S017 independently with RFC disabled"
#endif

#if defined(LOBE_RFC_ECON) && !defined(LOBE_RFC_LIVE)
    #error "LOBE_RFC_ECON requires LOBE_RFC_LIVE"
#endif
#if defined(LOBE_RFC_ECON) && (!defined(LOBE_RFC_BYPASS) || defined(LOBE_RFC_FAST))
    #error "Economic candidates require an explicit bypass threshold and the general sort control"
#endif
#if defined(LOBE_RFC_MEMO) && !defined(LOBE_RFC_ECON)
    #error "LOBE_RFC_MEMO requires LOBE_RFC_ECON"
#endif
#if defined(LOBE_RFC_MEMO) && LOBE_RFC_BYPASS != 4
    #error "MEMO uses threshold four for the matched E4 comparison"
#endif

#if defined(LOBE_RFC_LIVE)
    #include <cstdlib>
    #include <cstdio>
    #if !defined(VECTOR) && !defined(USE_RVV)
        #error "S016 live RFC requires a native wrapping SIMD accumulator"
    #endif
    #if defined(LOBE_RFC_PROFILE)
        #error "Build live RFC and shadow profiling separately"
    #endif
#elif defined(LOBE_RFC_FAST) || defined(LOBE_RFC_VERIFY)
    #error "LOBE_RFC_FAST and LOBE_RFC_VERIFY require LOBE_RFC_LIVE"
#endif

namespace Stockfish::Eval::NNUE {

using namespace SIMD;

namespace {
#ifdef LOBE_FLA_T
constexpr bool fla_length(usize n) {
    return n == 2 || (LOBE_FLA_T == 3 && n == 3);
}
template<unsigned N, bool Both>
bool fla_fuse(Color p, Square ksq, Square blackKsq, const FeatureTransformer& ft,
              AccumulatorState* states);
#endif

template<bool Forward>
void update_accumulator_incremental(Color                     perspective,
                                    const FeatureTransformer& featureTransformer,
                                    const Square              ksq,
                                    AccumulatorState&         target_state,
                                    const AccumulatorState&   computed);

void update_accumulator_incremental_both(const FeatureTransformer& featureTransformer,
                                         Square                    white_ksq,
                                         Square                    black_ksq,
                                         AccumulatorState&         target_state,
                                         const AccumulatorState&   computed);

void update_accumulator_refresh_cache(Color                     perspective,
                                      const FeatureTransformer& featureTransformer,
                                      const Position&           pos,
                                      AccumulatorState&         accumulatorState,
                                      AccumulatorCaches&        cache);

void update_accumulator_hybrid(Color                     perspective,
                               const Position&           pos,
                               const FeatureTransformer& featureTransformer,
                               AccumulatorState&         target,
                               const AccumulatorState&   computed,
                               AccumulatorCaches&        cache);
}

const AccumulatorState& AccumulatorStack::latest() const noexcept { return accumulators[size - 1]; }

AccumulatorState& AccumulatorStack::mut_latest() noexcept { return accumulators[size - 1]; }

void AccumulatorStack::reset() noexcept {
#ifdef LOBE_FLA_PROFILE
    fla.shadow.reset();
#endif
    accumulators[0].dirtyPiece = {};
    new (&accumulators[0].dirtyThreats) DirtyThreats;
    new (&accumulators[0].dirtyPawnPairs) DirtyPawnPairs;
    accumulators[0].computed.fill(false);
    size = 1;
}

Dirties& AccumulatorStack::push() noexcept {
    assert(size < MaxSize);
    auto& st = accumulators[size];
#ifdef LOBE_FLA_PROFILE
    fla.shadow.push(size);
#endif
    st.computed.fill(false);
    new (&st.dirtyThreats) DirtyThreats;
    new (&st.dirtyPawnPairs) DirtyPawnPairs;
    size++;
    return st;
}

void AccumulatorStack::pop() noexcept {
    assert(size > 1);
#ifdef LOBE_FLA_PROFILE
    fla.shadow.pop(size - 1);
#endif
    size--;
}

void AccumulatorStack::evaluate(const Position&           pos,
                                const FeatureTransformer& featureTransformer,
                                // Silence spurious warning on GCC 10
                                [[maybe_unused]] AccumulatorCaches& cache) noexcept {
#ifdef LOBE_RFC_PROFILE
    ++cache.rfcProfile.evaluations;
#endif
    const usize last_white = find_last_usable_accumulator(WHITE);
    const usize last_black = find_last_usable_accumulator(BLACK);
#ifdef LOBE_FLA_PROFILE
    fla_observe(pos,last_white,last_black);
    const auto nativeStart = FlaProfile::Clock::now();
#endif

    if (accumulators[last_white].computed[WHITE] && accumulators[last_black].computed[BLACK])
        forward_update_incremental_both(pos, featureTransformer, last_white, last_black);
    else
    {
        evaluate_side(WHITE, pos, featureTransformer, cache, last_white);
        evaluate_side(BLACK, pos, featureTransformer, cache, last_black);
    }
#ifdef LOBE_FLA_PROFILE
    fla.evalNs += static_cast<FlaProfile::Count>(std::chrono::duration_cast<std::chrono::nanoseconds>(FlaProfile::Clock::now() - nativeStart).count());
#endif
}

void AccumulatorStack::evaluate_side(Color                     perspective,
                                     const Position&           pos,
                                     const FeatureTransformer& featureTransformer,
                                     AccumulatorCaches&        cache,
                                     usize                     last_usable_accum) noexcept {

    constexpr int MIN_PC_COUNT_HYBRID = 15;

    if (accumulators[last_usable_accum].computed[perspective])
        forward_update_incremental(perspective, pos, featureTransformer, last_usable_accum);

    else
    {
        const auto& dirtyPiece = latest().dirtyPiece;

        if (dirtyPiece.pc == make_piece(perspective, KING)
            && accumulators[size - 2].computed[perspective]
            && pos.count<ALL_PIECES>() >= MIN_PC_COUNT_HYBRID
            && ((int(dirtyPiece.from) & 0b100) == (int(dirtyPiece.to) & 0b100))
            && dirtyPiece.add_sq == SQ_NONE  // excludes castling
        )
        {
            update_accumulator_hybrid(perspective, pos, featureTransformer, mut_latest(),
                                      accumulators[size - 2], cache);
            return;
        }

        update_accumulator_refresh_cache(perspective, featureTransformer, pos, mut_latest(), cache);
        backward_update_incremental(perspective, pos, featureTransformer, last_usable_accum);
    }
}

// Find the earliest usable accumulator, this can either be a computed accumulator or the accumulator
// state just before a change that requires full refresh.
usize AccumulatorStack::find_last_usable_accumulator(Color perspective) const noexcept {

    for (usize curr_idx = size - 1; curr_idx > 0; curr_idx--)
    {
        if (accumulators[curr_idx].computed[perspective])
            return curr_idx;

        // Threat feature set refreshes require a king move across the center, i.e.,
        // a subset of halfka refreshes
        if (PSQFeatureSet::requires_refresh(accumulators[curr_idx].dirtyPiece, perspective))
            return curr_idx;
    }

    return 0;
}

#ifdef LOBE_FLA_T
template<bool Both>
bool AccumulatorStack::fla_attempt(Color p, Square ksq, Square blackKsq,
                                   const FeatureTransformer& ft, usize begin, usize end, [[maybe_unused]] unsigned kind) {
    const auto n = end - begin;
    assert(fla_length(n));
#ifdef LOBE_FLA_VERIFY
    ++flaTileAudit.attempted[kind][n-2];
#endif
    bool fused;
    if constexpr (LOBE_FLA_T == 3)
        fused = n == 3 ? fla_fuse<3,Both>(p,ksq,blackKsq,ft,accumulators.data()+begin)
                       : fla_fuse<2,Both>(p,ksq,blackKsq,ft,accumulators.data()+begin);
    else
        fused = fla_fuse<2,Both>(p,ksq,blackKsq,ft,accumulators.data()+begin);
#ifdef LOBE_FLA_VERIFY
    flaTileAudit.fused[kind][n-2] += fused;
#endif
    return fused;
}
#ifdef LOBE_FLA_VERIFY
AccumulatorStack::FlaTileAudit::~FlaTileAudit() {
    for (unsigned k=0;k<3;++k)
        for (unsigned i=0;i<2;++i)
            if (attempted[k][i])
                std::fprintf(stderr,"LOBE_FLA_TILE kind=%u length=%u attempted=%llu fused=%llu checkpoints=%llu\n",
                    k,i+2,attempted[k][i],fused[k][i],fused[k][i]*(i+2)*(k==2?2:1));
}
#endif
#endif

void AccumulatorStack::forward_update_incremental(Color                     perspective,
                                                  const Position&           pos,
                                                  const FeatureTransformer& featureTransformer,
                                                  const usize               begin) noexcept {

    assert(begin < accumulators.size());
    assert(accumulators[begin].computed[perspective]);

    const Square ksq = pos.square<KING>(perspective);

#if defined(LOBE_FLA_T) && LOBE_FLA_T >= 2
    if (fla_length(size-1-begin)
        && fla_attempt<false>(perspective,ksq,ksq,featureTransformer,begin,size-1,0))
        return;
#endif
    for (usize next = begin + 1; next < size; next++)
        update_accumulator_incremental<true>(perspective, featureTransformer, ksq,
                                             accumulators[next], accumulators[next - 1]);

    assert(latest().computed[perspective]);
}

void AccumulatorStack::backward_update_incremental(Color                     perspective,
                                                   const Position&           pos,
                                                   const FeatureTransformer& featureTransformer,
                                                   const usize               end) noexcept {

    assert(end < accumulators.size());
    assert(end < size);
    assert(latest().computed[perspective]);

    const Square ksq = pos.square<KING>(perspective);

    for (i64 next = i64(size) - 2; next >= i64(end); next--)
        update_accumulator_incremental<false>(perspective, featureTransformer, ksq,
                                              accumulators[next], accumulators[next + 1]);

    assert(accumulators[end].computed[perspective]);
}

void AccumulatorStack::forward_update_incremental_both(const Position&           pos,
                                                       const FeatureTransformer& featureTransformer,
                                                       usize                     white_begin,
                                                       usize black_begin) noexcept {

    assert(white_begin < size);
    assert(black_begin < size);
    assert(accumulators[white_begin].computed[WHITE]);
    assert(accumulators[black_begin].computed[BLACK]);

    const Square white_ksq    = pos.square<KING>(WHITE);
    const Square black_ksq    = pos.square<KING>(BLACK);
    const usize  shared_begin = std::max(white_begin, black_begin);

    // Catch up the lagging perspective, then traverse the common suffix once.
#if defined(LOBE_FLA_T) && LOBE_FLA_T >= 2
    if (!(fla_length(shared_begin-white_begin)
        && fla_attempt<false>(WHITE,white_ksq,white_ksq,featureTransformer,white_begin,shared_begin,1)))
#endif
    for (usize next = white_begin + 1; next <= shared_begin; ++next)
        update_accumulator_incremental<true>(WHITE, featureTransformer, white_ksq,
                                             accumulators[next], accumulators[next - 1]);
#if defined(LOBE_FLA_T) && LOBE_FLA_T >= 2
    if (!(fla_length(shared_begin-black_begin)
        && fla_attempt<false>(BLACK,black_ksq,black_ksq,featureTransformer,black_begin,shared_begin,1)))
#endif
    for (usize next = black_begin + 1; next <= shared_begin; ++next)
        update_accumulator_incremental<true>(BLACK, featureTransformer, black_ksq,
                                             accumulators[next], accumulators[next - 1]);

#ifdef LOBE_FLA_T
    if (fla_length(size-1-shared_begin)
        && fla_attempt<true>(WHITE,white_ksq,black_ksq,featureTransformer,shared_begin,size-1,2))
        return;
#endif
    for (usize next = shared_begin + 1; next < size; ++next)
        update_accumulator_incremental_both(featureTransformer, white_ksq, black_ksq,
                                            accumulators[next], accumulators[next - 1]);

    assert(latest().computed[WHITE]);
    assert(latest().computed[BLACK]);
}

#ifdef LOBE_FLA_PROFILE
AccumulatorStack::FlaProfile::~FlaProfile() {
    if (!evaluations) return;
    Count pending=0;
    for (const auto& s : shadow.omitted) for (bool b : s) pending += b;
    std::fprintf(stderr,
      "LOBE_FLA_PROFILE evaluations=%llu already=%llu refresh=%llu hybrid=%llu native_forward=%llu native_backward=%llu shadow_forward=%llu shadow_backward=%llu shadow_refresh=%llu shadow_hybrid=%llu skipped=%llu rematerialized=%llu discarded=%llu pending=%llu eval_ns=%llu diagnostic_ns=%llu\n",
      evaluations, already, refresh, hybrid, nativeForward, nativeBackward,
      shadow.forward, shadow.backward, shadow.refresh, shadow.hybrid,
      shadow.skipped, shadow.rematerialized, shadow.discarded, pending, evalNs, diagnosticNs);
    for (unsigned k=0;k<4;++k) {
        for (usize n=1;n<MaxSize;++n)
            if (histogram[k][n])
                std::fprintf(stderr,"LOBE_FLA_CHAIN %u %zu %llu\n",k,std::size_t(n),histogram[k][n]);
        const auto& w=work[k];
        std::fprintf(stderr,
          "LOBE_FLA_WORK kind=%u eligible=%llu transitions=%llu psq_raw=%llu psq_net=%llu threat_raw=%llu threat_net=%llu pawn_raw=%llu pawn_net=%llu endpoint_raw=%llu endpoint_net=%llu endpoint_checked=%llu endpoint_mismatch=%llu discontinuity=%llu capacity=%llu boundary=%llu\n",
          k,w.eligible,w.transitions,w.psqRaw,w.psqNet,w.threatRaw,w.threatNet,w.pawnRaw,w.pawnNet,
          w.endpointRaw,w.endpointNet,w.endpointChecked,w.endpointMismatch,w.discontinuity,w.capacity,w.boundary);
    }
}

void AccumulatorStack::fla_observe(const Position& pos, usize white, usize black) {
    const auto start=FlaProfile::Clock::now();
    ++fla.evaluations;
    const usize last=size-1;
    fla.already += latest().computed[WHITE] + latest().computed[BLACK];
    const auto& dirty=latest().dirtyPiece;
    auto hybrid=[&](unsigned p) {
        return dirty.pc == make_piece(Color(p),KING)
          && pos.count<ALL_PIECES>() >= 15
          && ((int(dirty.from)&4)==(int(dirty.to)&4))
          && dirty.add_sq==SQ_NONE;
    };
    fla.shadow.evaluate(last,
      [&](usize i,unsigned p) {
          return PSQFeatureSet::requires_refresh(accumulators[i].dirtyPiece,Color(p));
      }, hybrid);
    const std::array<usize,2> anchor{white,black};
    if (accumulators[white].computed[WHITE] && accumulators[black].computed[BLACK]) {
        const auto shared=std::max(white,black);
        for (Color p : {WHITE,BLACK}) {
            fla_record(p,pos.square<KING>(p),anchor[p],shared,LobeFla::Kind::Catchup);
            fla_record(p,pos.square<KING>(p),shared,last,LobeFla::Kind::Shared);
        }
    } else for (Color p : {WHITE,BLACK}) {
        if (accumulators[anchor[p]].computed[p])
            fla_record(p,pos.square<KING>(p),anchor[p],last,LobeFla::Kind::Single);
        else if (last && accumulators[last-1].computed[p] && hybrid(unsigned(p))) ++fla.hybrid;
        else {
            ++fla.refresh;
            fla_record(p,pos.square<KING>(p),anchor[p],last,LobeFla::Kind::Backward);
        }
    }
    fla.diagnosticNs += static_cast<FlaProfile::Count>(
      std::chrono::duration_cast<std::chrono::nanoseconds>(FlaProfile::Clock::now()-start).count());
}

void AccumulatorStack::fla_record(Color perspective, Square ksq, usize lo, usize hi,
                                  LobeFla::Kind kind) {
    const auto n=hi-lo;
    if (!n) return;
    const auto k=unsigned(kind);
    ++fla.histogram[k][n];
    if (kind==LobeFla::Kind::Backward) fla.nativeBackward+=n;
    else fla.nativeForward+=n;
    auto& w=fla.work[k];
    // Bounded exact cancellation sample: length 2 and 3 only. Long chains
    // still contribute to the full chain histogram and native transition totals.
    if (n>=2 && n<=3) {
        LobeFla::Delta psq, threat, pawn;
        bool ok=true, compatible=true, continuous=true;
        for (usize i=lo+1;i<=hi;++i) {
            const auto& state=accumulators[i];
            if (PSQFeatureSet::requires_refresh(state.dirtyPiece,perspective)) {
                compatible=false; break;
            }
            PSQFeatureSet::IndexList pr,pa;
            ThreatFeatureSet::IndexList tr,ta,qr,qa;
            PSQFeatureSet::append_changed_indices(perspective,ksq,state.dirtyPiece,pr,pa);
            ThreatFeatureSet::append_changed_indices(perspective,ksq,state.dirtyThreats,tr,ta);
            PairFeatureSet::append_changed_indices(perspective,ksq,state.dirtyPawnPairs,qr,qa);
            ok=psq.append(pr,pa) && threat.append(tr,ta) && pawn.append(qr,qa) && ok;
            if (i>lo+1)
                for (unsigned p=0;p<COLOR_NB;++p)
                    continuous &= accumulators[i-1].dirtyPawnPairs.after[p] == state.dirtyPawnPairs.before[p];
        }
        if (!compatible) ++w.boundary;
        else if (!ok) ++w.capacity;
        else {
            ++w.eligible; w.transitions+=n;
            w.psqRaw+=psq.count(); w.threatRaw+=threat.count(); w.pawnRaw+=pawn.count();
            psq.cancel(); threat.cancel(); pawn.cancel();
            w.psqNet+=psq.count(); w.threatNet+=threat.count(); w.pawnNet+=pawn.count();
            if (!continuous) ++w.discontinuity;
            else {
                DirtyPawnPairs endpoint{};
                for (unsigned p=0;p<COLOR_NB;++p) {
                    endpoint.before[p]=accumulators[lo+1].dirtyPawnPairs.before[p];
                    endpoint.after[p]=accumulators[hi].dirtyPawnPairs.after[p];
                }
                ThreatFeatureSet::IndexList er,ea;
                PairFeatureSet::append_changed_indices(perspective,ksq,endpoint,er,ea);
                LobeFla::Delta direct;
                if (!direct.append(er,ea)) ++w.capacity;
                else {
                    ++w.endpointChecked;
                    w.endpointRaw+=direct.count();
                    direct.cancel(); w.endpointNet+=direct.count();
                    w.endpointMismatch+=!direct.equal(pawn);
                }
            }
        }
    }
}
#endif

namespace {

constexpr IndexType Dimensions = FeatureTransformer::OutputDimensions;

#ifdef USE_RVV

struct Tiling {
    static constexpr int NumRegs     = 1;
    static constexpr int NumPsqtRegs = 1;
};

using Tile     = vint16m8_t;
using PsqtTile = vint32m1_t;

sf_always_inline Tile load_tile(IndexType j, const i16* data) {
    usize vl = __riscv_vsetvl_e16m8(Dimensions - j);
    return __riscv_vle16_v_i16m8(data + j, vl);
}

sf_always_inline void store_tile(IndexType j, i16* dest, Tile acc) {
    usize vl = __riscv_vsetvl_e16m8(Dimensions - j);
    __riscv_vse16_v_i16m8(dest + j, acc, vl);
}

sf_always_inline PsqtTile load_psqt(IndexType j, const i32* data) {
    usize vl = __riscv_vsetvl_e32m1(PSQTBuckets - j);
    return __riscv_vle32_v_i32m1(data + j, vl);
}

sf_always_inline void store_psqt(IndexType j, i32* dest, PsqtTile psqt) {
    usize vl = __riscv_vsetvl_e32m1(PSQTBuckets - j);
    __riscv_vse32_v_i32m1(dest + j, psqt, vl);
}

sf_always_inline void increment_index(IndexType& j) { j += __riscv_vsetvl_e16m8(Dimensions - j); }

sf_always_inline void increment_psqt_index(IndexType& j) {
    j += __riscv_vsetvl_e32m1(PSQTBuckets - j);
}

template<int sign>
sf_always_inline Tile apply(IndexType j, Tile acc, const i16* data) {
    static_assert(sign == 1 || sign == -1);
    usize      vl       = __riscv_vsetvl_e16m8(Dimensions - j);
    vint16m8_t data_vec = __riscv_vle16_v_i16m8(data + j, vl);
    if constexpr (sign == +1)
        acc = __riscv_vadd_vv_i16m8(acc, data_vec, vl);
    else
        acc = __riscv_vsub_vv_i16m8(acc, data_vec, vl);
    return acc;
}

template<int sign>
sf_always_inline PsqtTile apply(IndexType j, PsqtTile acc, const i32* data) {
    static_assert(sign == 1 || sign == -1);
    usize      vl       = __riscv_vsetvl_e32m1(PSQTBuckets - j);
    vint32m1_t data_vec = __riscv_vle32_v_i32m1(data + j, vl);
    if constexpr (sign == +1)
        acc = __riscv_vadd_vv_i32m1(acc, data_vec, vl);
    else
        acc = __riscv_vsub_vv_i32m1(acc, data_vec, vl);
    return acc;
}

template<int sign>
sf_always_inline Tile apply_threat_features(IndexType                          j,
                                            Tile                               acc,
                                            const ThreatFeatureSet::IndexList& list,
                                            const FeatureTransformer&          ft) {
    static_assert(sign == 1 || sign == -1);
    usize vl = __riscv_vsetvl_e16m8(Dimensions - j);
    for (int i = 0; i < list.ssize(); ++i)
    {
        const i8* column =
          reinterpret_cast<const i8*>(&ft.threatAndPpWeights[list[i] * Dimensions + j]);
        vint8m4_t weight_vec = __riscv_vle8_v_i8m4(column, vl);
        if constexpr (sign == +1)
            acc = __riscv_vwadd_wv_i16m8(acc, weight_vec, vl);
        else
            acc = __riscv_vwsub_wv_i16m8(acc, weight_vec, vl);
    }
    return acc;
}

#else  // VECTOR or non VECTOR

    #ifdef VECTOR

using Tiling = SIMDTiling<Dimensions, Dimensions, PSQTBuckets>;

    #else

// Treat scalar impl as degenerate size-1 vector
struct Tiling {
    static constexpr int NumRegs        = 1;
    static constexpr int NumPsqtRegs    = 1;
    static constexpr int TileHeight     = 1;
    static constexpr int PsqtTileHeight = 1;
};

using vec_t      = i16;
using vec_i8_t   = i8;
using psqt_vec_t = i32;

        #define vec_add_16(a, b) ((a) + (b))
        #define vec_sub_16(a, b) ((a) - (b))
        #define vec_add_psqt_32(a, b) ((a) + (b))
        #define vec_sub_psqt_32(a, b) ((a) - (b))
        #define vec_convert_8_16(a) (i16(a))

    #endif

struct PsqtTile {
    psqt_vec_t inner[Tiling::NumPsqtRegs];
    auto&      operator[](int i) { return inner[i]; }
};

struct Tile {
    vec_t inner[Tiling::NumRegs];
    auto& operator[](int i) { return inner[i]; }
};

sf_always_inline Tile load_tile(IndexType j, const i16* data) {
    Tile  acc;
    auto* column = reinterpret_cast<const vec_t*>(&data[j]);
    for (IndexType k = 0; k < Tiling::NumRegs; ++k)
        acc[k] = column[k];
    return acc;
}

sf_always_inline void store_tile(IndexType j, i16* dest, Tile acc) {
    auto* column = reinterpret_cast<vec_t*>(&dest[j]);
    for (IndexType k = 0; k < Tiling::NumRegs; ++k)
        column[k] = acc[k];
}

sf_always_inline PsqtTile load_psqt(IndexType j, const i32* data) {
    PsqtTile psqt;
    auto*    column = reinterpret_cast<const psqt_vec_t*>(&data[j]);
    for (IndexType k = 0; k < Tiling::NumPsqtRegs; ++k)
        psqt[k] = column[k];
    return psqt;
}

sf_always_inline void store_psqt(IndexType j, i32* dest, PsqtTile psqt) {
    auto* column = reinterpret_cast<psqt_vec_t*>(&dest[j]);
    for (IndexType k = 0; k < Tiling::NumPsqtRegs; ++k)
        column[k] = psqt[k];
}

sf_always_inline void increment_index(IndexType& j) { j += Tiling::TileHeight; }

sf_always_inline void increment_psqt_index(IndexType& j) { j += Tiling::PsqtTileHeight; }

template<int sign>
sf_always_inline Tile apply_threat_features(IndexType                          j,
                                            Tile                               acc,
                                            const ThreatFeatureSet::IndexList& list,
                                            const FeatureTransformer&          ft) {
    static_assert(sign == 1 || sign == -1);

    for (int i = 0; i < list.ssize(); ++i)
    {
        auto* column =
          reinterpret_cast<const vec_i8_t*>(&ft.threatAndPpWeights[list[i] * Dimensions + j]);
    #ifdef USE_NEON
        for (IndexType k = 0; k < Tiling::NumRegs; k += 2)
        {
            if constexpr (sign == +1)
            {
                acc[k]     = vaddw_s8(acc[k], vget_low_s8(column[k / 2]));
                acc[k + 1] = vaddw_high_s8(acc[k + 1], column[k / 2]);
            }
            else
            {
                acc[k]     = vsubw_s8(acc[k], vget_low_s8(column[k / 2]));
                acc[k + 1] = vsubw_high_s8(acc[k + 1], column[k / 2]);
            }
        }
    #elif defined(USE_LSX) && !defined(USE_LASX)
        for (IndexType k = 0; k < Tiling::NumRegs; k += 2)
        {
            if constexpr (sign == +1)
            {
                const __m128i weight = __lsx_vld(reinterpret_cast<const void*>(&column[k]), 0);
                acc[k]               = vec_add_16(acc[k], __lsx_vsllwil_h_b(weight, 0));
                acc[k + 1]           = vec_add_16(acc[k + 1], __lsx_vexth_h_b(weight));
            }
            else
            {
                const __m128i weight = __lsx_vld(reinterpret_cast<const void*>(&column[k]), 0);
                acc[k]               = vec_sub_16(acc[k], __lsx_vsllwil_h_b(weight, 0));
                acc[k + 1]           = vec_sub_16(acc[k + 1], __lsx_vexth_h_b(weight));
            }
        }
    #else
        for (IndexType k = 0; k < Tiling::NumRegs; ++k)
            if constexpr (sign == +1)
                acc[k] = vec_add_16(acc[k], vec_convert_8_16(column[k]));
            else
                acc[k] = vec_sub_16(acc[k], vec_convert_8_16(column[k]));
    #endif
    }

    return acc;
}

template<int sign>
sf_always_inline Tile apply(IndexType j, Tile acc, const i16* data) {
    const auto* column = reinterpret_cast<const vec_t*>(data + j);
    for (IndexType k = 0; k < Tiling::NumRegs; ++k)
        if constexpr (sign == +1)
            acc[k] = vec_add_16(acc[k], column[k]);
        else
            acc[k] = vec_sub_16(acc[k], column[k]);
    return acc;
}

template<int sign>
sf_always_inline PsqtTile apply(IndexType j, PsqtTile acc, const i32* data) {
    const auto* column = reinterpret_cast<const psqt_vec_t*>(data + j);
    for (IndexType k = 0; k < Tiling::NumPsqtRegs; ++k)
        if constexpr (sign == +1)
            acc[k] = vec_add_psqt_32(acc[k], column[k]);
        else
            acc[k] = vec_sub_psqt_32(acc[k], column[k]);
    return acc;
}

#endif

template<int sign, bool Incremental = false>
sf_always_inline Tile apply_psq_features(IndexType                       j,
                                         Tile                            acc,
                                         const PSQFeatureSet::IndexList& list,
                                         const FeatureTransformer&       ft) {
    static_assert(sign == 1 || sign == -1);
    if constexpr (Incremental)
    {
        assert(list.size() == 1 || list.size() == 2);
        acc = apply<sign>(j, acc, &ft.weights[list[0] * Dimensions]);
        if (list.size() > 1)
            acc = apply<sign>(j, acc, &ft.weights[list[1] * Dimensions]);
        return acc;
    }
    for (int i = 0; i < list.ssize(); ++i)
        acc = apply<sign>(j, acc, &ft.weights[list[i] * Dimensions]);
    return acc;
}

template<int sign, typename IdxType, usize MaxLen>
sf_always_inline PsqtTile apply_psqt(IndexType                         j,
                                     PsqtTile                          acc,
                                     const ValueList<IdxType, MaxLen>& list,
                                     const PSQTWeightType*             weights) {
    static_assert(sign == 1 || sign == -1);
    for (int i = 0; i < list.ssize(); ++i)
        acc = apply<sign>(j, acc, &weights[list[i] * PSQTBuckets]);
    return acc;
}

void apply_combined(Color                              perspective,
                    const FeatureTransformer&          featureTransformer,
                    const AccumulatorState&            from,
                    AccumulatorState&                  to,
                    const PSQFeatureSet::IndexList&    psqAdded,
                    const PSQFeatureSet::IndexList&    psqRemoved,
                    const ThreatFeatureSet::IndexList& thrAdded,
                    const ThreatFeatureSet::IndexList& thrRemoved) {

    const auto& fromAcc = from.accumulation[perspective];
    auto&       toAcc   = to.accumulation[perspective];

    const auto& fromPsqtAcc = from.psqtAccumulation[perspective];
    auto&       toPsqtAcc   = to.psqtAccumulation[perspective];

    Tile     acc;
    PsqtTile psqt;

    for (IndexType j = 0; j < Dimensions; increment_index(j))
    {
        acc = load_tile(j, fromAcc.data());

        acc = apply_psq_features<-1, true>(j, acc, psqRemoved, featureTransformer);
        acc = apply_psq_features<+1, true>(j, acc, psqAdded, featureTransformer);

        acc = apply_threat_features<-1>(j, acc, thrRemoved, featureTransformer);
        acc = apply_threat_features<+1>(j, acc, thrAdded, featureTransformer);

        store_tile(j, toAcc.data(), acc);
    }

    for (IndexType j = 0; j < PSQTBuckets; increment_psqt_index(j))
    {
        psqt = load_psqt(j, fromPsqtAcc.data());

        psqt = apply_psqt<-1>(j, psqt, psqRemoved, featureTransformer.psqtWeights.data());
        psqt = apply_psqt<+1>(j, psqt, psqAdded, featureTransformer.psqtWeights.data());

        psqt =
          apply_psqt<-1>(j, psqt, thrRemoved, featureTransformer.threatAndPpPsqtWeights.data());
        psqt = apply_psqt<+1>(j, psqt, thrAdded, featureTransformer.threatAndPpPsqtWeights.data());

        store_psqt(j, toPsqtAcc.data(), psqt);
    }
}

template<bool Forward>
void update_accumulator_incremental(Color                     perspective,
                                    const FeatureTransformer& featureTransformer,
                                    const Square              ksq,
                                    AccumulatorState&         target_state,
                                    const AccumulatorState&   computed) {

    assert(computed.computed[perspective]);
    assert(!target_state.computed[perspective]);

    // The size must be enough to contain the largest possible update.
    // That might depend on the feature set and generally relies on the
    // feature set's update cost calculation to be correct and never allow
    // updates with more added/removed features than MaxActiveDimensions.
    PSQFeatureSet::IndexList    psqRemoved, psqAdded;
    ThreatFeatureSet::IndexList thrRemoved, thrAdded;

    const auto& dirtyPiece     = Forward ? target_state.dirtyPiece : computed.dirtyPiece;
    const auto& dirtyThreats   = Forward ? target_state.dirtyThreats : computed.dirtyThreats;
    const auto& dirtyPawnPairs = Forward ? target_state.dirtyPawnPairs : computed.dirtyPawnPairs;

    // Used solely for prefetching
    const auto* threatPpBase = &featureTransformer.threatAndPpWeights[0];
    IndexType   pfStride     = FeatureTransformer::OutputDimensions;

    if constexpr (Forward)
    {
        ThreatFeatureSet::append_changed_indices(perspective, ksq, dirtyThreats, thrRemoved,
                                                 thrAdded, threatPpBase, pfStride);
        PairFeatureSet::append_changed_indices(perspective, ksq, dirtyPawnPairs, thrRemoved,
                                               thrAdded, threatPpBase, pfStride);
        PSQFeatureSet::append_changed_indices(perspective, ksq, dirtyPiece, psqRemoved, psqAdded);
    }
    else
    {
        ThreatFeatureSet::append_changed_indices(perspective, ksq, dirtyThreats, thrAdded,
                                                 thrRemoved, threatPpBase, pfStride);
        PairFeatureSet::append_changed_indices(perspective, ksq, dirtyPawnPairs, thrAdded,
                                               thrRemoved, threatPpBase, pfStride);
        PSQFeatureSet::append_changed_indices(perspective, ksq, dirtyPiece, psqAdded, psqRemoved);
    }

    apply_combined(perspective, featureTransformer, computed, target_state, psqAdded, psqRemoved,
                   thrAdded, thrRemoved);

    target_state.computed[perspective] = true;
}

void update_accumulator_incremental_both(const FeatureTransformer& featureTransformer,
                                         Square                    white_ksq,
                                         Square                    black_ksq,
                                         AccumulatorState&         target_state,
                                         const AccumulatorState&   computed) {

    assert(computed.computed[WHITE]);
    assert(computed.computed[BLACK]);
    assert(!target_state.computed[WHITE]);
    assert(!target_state.computed[BLACK]);

    PSQFeatureSet::IndexList    psq_removed[COLOR_NB], psq_added[COLOR_NB];
    ThreatFeatureSet::IndexList thr_removed[COLOR_NB], thr_added[COLOR_NB];

    const auto* threat_pp_base = &featureTransformer.threatAndPpWeights[0];
    const auto  pf_stride      = FeatureTransformer::OutputDimensions;

    ThreatFeatureSet::append_changed_indices_both(
      white_ksq, black_ksq, target_state.dirtyThreats, thr_removed[WHITE], thr_added[WHITE],
      thr_removed[BLACK], thr_added[BLACK], threat_pp_base, pf_stride);
    PairFeatureSet::append_changed_indices_both(
      white_ksq, black_ksq, target_state.dirtyPawnPairs, thr_removed[WHITE], thr_added[WHITE],
      thr_removed[BLACK], thr_added[BLACK], threat_pp_base, pf_stride);
    PSQFeatureSet::append_changed_indices(WHITE, white_ksq, target_state.dirtyPiece,
                                          psq_removed[WHITE], psq_added[WHITE]);
    PSQFeatureSet::append_changed_indices(BLACK, black_ksq, target_state.dirtyPiece,
                                          psq_removed[BLACK], psq_added[BLACK]);

    apply_combined(WHITE, featureTransformer, computed, target_state, psq_added[WHITE],
                   psq_removed[WHITE], thr_added[WHITE], thr_removed[WHITE]);
    apply_combined(BLACK, featureTransformer, computed, target_state, psq_added[BLACK],
                   psq_removed[BLACK], thr_added[BLACK], thr_removed[BLACK]);

    target_state.computed[WHITE] = true;
    target_state.computed[BLACK] = true;
}

#ifdef LOBE_FLA_T
struct FlaStep {
    PSQFeatureSet::IndexList pr, pa;
    ThreatFeatureSet::IndexList tr, ta;
};

template<unsigned N>
void fla_apply(Color p, const FeatureTransformer& ft, AccumulatorState* states,
               const FlaStep (&d)[N]) {
    LobeFla::tile_major<N>(Dimensions,
      [](IndexType& j) { increment_index(j); },
      [&](IndexType j) { return load_tile(j,states[0].accumulation[p].data()); },
      [&](IndexType j, Tile acc, unsigned i) {
          acc = apply_psq_features<-1,true>(j,acc,d[i].pr,ft);
          acc = apply_psq_features<+1,true>(j,acc,d[i].pa,ft);
          acc = apply_threat_features<-1>(j,acc,d[i].tr,ft);
          return apply_threat_features<+1>(j,acc,d[i].ta,ft);
      },
      [&](IndexType j, Tile acc, unsigned i) {
          store_tile(j,states[i+1].accumulation[p].data(),acc);
      });
    LobeFla::tile_major<N>(IndexType(PSQTBuckets),
      [](IndexType& j) { increment_psqt_index(j); },
      [&](IndexType j) { return load_psqt(j,states[0].psqtAccumulation[p].data()); },
      [&](IndexType j, PsqtTile acc, unsigned i) {
          acc = apply_psqt<-1>(j,acc,d[i].pr,ft.psqtWeights.data());
          acc = apply_psqt<+1>(j,acc,d[i].pa,ft.psqtWeights.data());
          acc = apply_psqt<-1>(j,acc,d[i].tr,ft.threatAndPpPsqtWeights.data());
          return apply_psqt<+1>(j,acc,d[i].ta,ft.threatAndPpPsqtWeights.data());
      },
      [&](IndexType j, PsqtTile acc, unsigned i) {
          store_psqt(j,states[i+1].psqtAccumulation[p].data(),acc);
      });
    for (unsigned i=1;i<=N;++i) states[i].computed[p]=true;
}

template<unsigned N, bool Both>
bool fla_fuse(Color p, Square ksq, Square blackKsq, const FeatureTransformer& ft,
              AccumulatorState* states) {
    constexpr unsigned perspectives = Both ? 2 : 1;
    const std::array<Color,perspectives> colors = [&] {
        if constexpr (Both) return std::array<Color,2>{WHITE,BLACK};
        else return std::array<Color,1>{p};
    }();
    // Check all preconditions before touching any actual accumulator.
    for (Color side : colors) {
        if (!states[0].computed[side]) return false;
        for (unsigned i=1;i<=N;++i) {
            const auto& dirty=states[i].dirtyPiece;
            if (states[i].computed[side] || PSQFeatureSet::requires_refresh(dirty,side)
                || (type_of(dirty.pc)==KING && dirty.add_sq!=SQ_NONE))
                return false;
        }
    }
#ifdef LOBE_FLA_VERIFY
    // Re-run the actual, unchanged native sequential operations first,
    // then copy ONLY initialized perspective arrays (never dirty-list tails).
    struct Expected {
        std::array<i16,L1> acc;
        std::array<i32,PSQTBuckets> psqt;
    };
    Expected expected[perspectives][N];
    for (unsigned i=1;i<=N;++i) {
        if constexpr (Both)
            update_accumulator_incremental_both(ft,ksq,blackKsq,states[i],states[i-1]);
        else
            update_accumulator_incremental<true>(p,ft,ksq,states[i],states[i-1]);
        for (unsigned s=0;s<perspectives;++s) {
            Color side=colors[s];
            if (!states[i].computed[side]) std::abort();
            expected[s][i-1].acc=states[i].accumulation[side];
            expected[s][i-1].psqt=states[i].psqtAccumulation[side];
        }
    }
    for (unsigned i=1;i<=N;++i)
        for (Color side:colors) states[i].computed[side]=false;
#endif
    // Per-ply native lists, not a merged or sorted delta. Shared extraction
    // remains joint for the two perspectives, with original prefetch.
    FlaStep d[perspectives][N];
    const auto* base=ft.threatAndPpWeights.data();
    const auto stride=FeatureTransformer::OutputDimensions;
    for (unsigned i=0;i<N;++i) {
        const auto& state=states[i+1];
        auto& a=d[0][i];
        if constexpr (Both) {
            auto& b=d[1][i];
            ThreatFeatureSet::append_changed_indices_both(ksq,blackKsq,state.dirtyThreats,
                a.tr,a.ta,b.tr,b.ta,base,stride);
            PairFeatureSet::append_changed_indices_both(ksq,blackKsq,state.dirtyPawnPairs,
                a.tr,a.ta,b.tr,b.ta,base,stride);
            PSQFeatureSet::append_changed_indices(WHITE,ksq,state.dirtyPiece,a.pr,a.pa);
            PSQFeatureSet::append_changed_indices(BLACK,blackKsq,state.dirtyPiece,b.pr,b.pa);
        } else {
            ThreatFeatureSet::append_changed_indices(p,ksq,state.dirtyThreats,a.tr,a.ta,base,stride);
            PairFeatureSet::append_changed_indices(p,ksq,state.dirtyPawnPairs,a.tr,a.ta,base,stride);
            PSQFeatureSet::append_changed_indices(p,ksq,state.dirtyPiece,a.pr,a.pa);
        }
    }
    for (unsigned s=0;s<perspectives;++s)
        fla_apply<N>(colors[s],ft,states,d[s]);
#ifdef LOBE_FLA_VERIFY
    for (unsigned s=0;s<perspectives;++s)
        for (unsigned i=0;i<N;++i) {
            Color side=colors[s];
            if (!states[i+1].computed[side]) std::abort();
            for (unsigned j=0;j<L1;++j)
                if (expected[s][i].acc[j]!=states[i+1].accumulation[side][j]) {
                    std::fprintf(stderr,"LOBE_FLA_MISMATCH length=%u ply=%u perspective=%u lane=%u expected=%d actual=%d\n",
                        N,i+1,unsigned(side),j,int(expected[s][i].acc[j]),int(states[i+1].accumulation[side][j]));
                    std::abort();
                }
            for (unsigned j=0;j<PSQTBuckets;++j)
                if (expected[s][i].psqt[j]!=states[i+1].psqtAccumulation[side][j]) {
                    std::fprintf(stderr,"LOBE_FLA_MISMATCH length=%u ply=%u perspective=%u psqt=%u expected=%d actual=%d\n",
                        N,i+1,unsigned(side),j,int(expected[s][i].psqt[j]),int(states[i+1].psqtAccumulation[side][j]));
                    std::abort();
                }
        }
#endif
    return true;
}
#endif

Bitboard get_changed_pieces(const std::array<Piece, SQUARE_NB>& oldPieces,
                            const std::array<Piece, SQUARE_NB>& newPieces) {
#if defined(USE_AVX2)
    static_assert(sizeof(Piece) == 1);
    Bitboard sameBB = 0;

    for (int i = 0; i < 64; i += 32)
    {
        const __m256i old_v = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(&oldPieces[i]));
        const __m256i new_v = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(&newPieces[i]));
        const __m256i cmpEqual  = _mm256_cmpeq_epi8(old_v, new_v);
        const u32     equalMask = _mm256_movemask_epi8(cmpEqual);
        sameBB |= static_cast<Bitboard>(equalMask) << i;
    }
    return ~sameBB;
#elif defined(USE_LASX)
    static_assert(sizeof(Piece) == 1);

    Bitboard changed = 0;

    for (int i = 0; i < 64; i += 32)
    {
        const __m256i old_v = __lasx_xvld(reinterpret_cast<const void*>(&oldPieces[i]), 0);
        const __m256i new_v = __lasx_xvld(reinterpret_cast<const void*>(&newPieces[i]), 0);
        const __m256i diff  = __lasx_xvxor_v(old_v, new_v);
        const __m256i mask  = __lasx_xvmsknz_b(diff);
        const auto    lo    = __lasx_xvpickve2gr_d(mask, 0);
        const auto    hi    = __lasx_xvpickve2gr_d(mask, 2);

        changed |= (static_cast<Bitboard>(lo) | (static_cast<Bitboard>(hi) << 16)) << i;
    }

    return changed;
#elif defined(USE_LSX)
    static_assert(sizeof(Piece) == 1);

    Bitboard changed = 0;

    for (int i = 0; i < 64; i += 16)
    {
        const __m128i old_v = __lsx_vld(reinterpret_cast<const void*>(&oldPieces[i]), 0);
        const __m128i new_v = __lsx_vld(reinterpret_cast<const void*>(&newPieces[i]), 0);
        const __m128i diff  = __lsx_vxor_v(old_v, new_v);
        const __m128i mask  = __lsx_vmsknz_b(diff);

        changed |= static_cast<Bitboard>(__lsx_vpickve2gr_d(mask, 0)) << i;
    }

    return changed;
#elif defined(USE_NEON)
    uint8x16x4_t old_v = vld4q_u8(reinterpret_cast<const u8*>(oldPieces.data()));
    uint8x16x4_t new_v = vld4q_u8(reinterpret_cast<const u8*>(newPieces.data()));
    auto         cmp   = [=](const int i) { return vceqq_u8(old_v.val[i], new_v.val[i]); };

    uint8x16_t cmp0_1 = vsriq_n_u8(cmp(1), cmp(0), 1);
    uint8x16_t cmp2_3 = vsriq_n_u8(cmp(3), cmp(2), 1);
    uint8x16_t merged = vsriq_n_u8(cmp2_3, cmp0_1, 2);
    merged            = vsriq_n_u8(merged, merged, 4);
    uint8x8_t sameBB  = vshrn_n_u16(vreinterpretq_u16_u8(merged), 4);

    return ~vget_lane_u64(vreinterpret_u64_u8(sameBB), 0);
#elif defined(USE_SSE2)
    Bitboard sameBB = 0;

    for (int i = 0; i < 64; i += 16)
    {
        const __m128i old_v = _mm_loadu_si128(reinterpret_cast<const __m128i*>(&oldPieces[i]));
        const __m128i new_v = _mm_loadu_si128(reinterpret_cast<const __m128i*>(&newPieces[i]));
        const __m128i same  = _mm_cmpeq_epi8(old_v, new_v);

        sameBB |= static_cast<Bitboard>(_mm_movemask_epi8(same)) << i;
    }

    return ~sameBB;
#elif defined(USE_RVV)

    #define IMPL(mx, bx) \
        return __riscv_vmv_x_s_u64m1_u64(__riscv_vreinterpret_v_u8m1_u64m1( \
          __riscv_vreinterpret_v_b##bx##_u8m1(__riscv_vmsne_vv_i8m##mx##_b##bx( \
            __riscv_vle8_v_i8m##mx(reinterpret_cast<const i8*>(oldPieces.data()), 64), \
            __riscv_vle8_v_i8m##mx(reinterpret_cast<const i8*>(newPieces.data()), 64), 64))))


    usize vl = __riscv_vsetvlmax_e8m1();
    if (vl >= 64)
        IMPL(1, 8);
    else if (vl == 32)
        IMPL(2, 4);
    else
        IMPL(4, 2);

    #undef IMPL

#else
    Bitboard changed = 0;

    for (Square sq = SQUARE_ZERO; sq < SQUARE_NB; ++sq)
        changed |= static_cast<Bitboard>(oldPieces[sq] != newPieces[sq]) << sq;

    return changed;
#endif
}

// Updates accumulator for a king move, and also updates the accumulator cache
// for the new king position.
void update_accumulator_hybrid(Color                     perspective,
                               const Position&           pos,
                               const FeatureTransformer& featureTransformer,
                               AccumulatorState&         target,
                               const AccumulatorState&   computed,
                               AccumulatorCaches&        cache) {
    const auto& dirtyPiece = target.dirtyPiece;

    assert(dirtyPiece.pc == make_piece(perspective, KING));
    assert(dirtyPiece.to != SQ_NONE);
    assert((int(dirtyPiece.from) & 0b100) == (int(dirtyPiece.to) & 0b100));
    assert(computed.computed[perspective]);
    assert(!target.computed[perspective]);

    const Square oldKsq = dirtyPiece.from;
    const Square newKsq = dirtyPiece.to;
    assert(oldKsq != newKsq);

    const auto& currentPieces  = pos.piece_array();
    auto        previousPieces = currentPieces;  // copies 64 bytes!

    Bitboard previousPieceBB = pos.pieces();

    assert(previousPieces[newKsq] == dirtyPiece.pc);

    if (dirtyPiece.remove_sq != SQ_NONE)
    {
        assert(dirtyPiece.remove_sq == newKsq);
        previousPieces[newKsq] = dirtyPiece.remove_pc;
    }
    else
    {
        previousPieces[newKsq] = NO_PIECE;
        previousPieceBB &= ~square_bb(newKsq);
    }

    assert(previousPieces[oldKsq] == NO_PIECE);
    previousPieces[oldKsq] = make_piece(perspective, KING);
    previousPieceBB |= square_bb(oldKsq);

    const auto& oldEntry = cache[oldKsq][perspective];
    auto&       newEntry = cache[newKsq][perspective];

    // "Remove" means we need to remove them from the cache entry,
    // "Add" means add them to the entry to get the accumulator we want
    PSQFeatureSet::IndexList oldRemove, oldAdd, newRemove, newAdd;

    Bitboard oldChangedBB = get_changed_pieces(oldEntry.pieces, previousPieces);
    Bitboard oldRemovedBB = oldChangedBB & oldEntry.pieceBB;
    Bitboard oldAddedBB   = oldChangedBB & previousPieceBB;

    Bitboard newChangedBB = get_changed_pieces(newEntry.pieces, currentPieces);
    Bitboard newRemovedBB = newChangedBB & newEntry.pieceBB;
    Bitboard newAddedBB   = newChangedBB & pos.pieces();

#if defined(USE_AVX512ICL)
    PSQFeatureSet::write_indices(oldEntry.pieces, previousPieces, oldRemovedBB, oldAddedBB,
                                 perspective, oldKsq, oldRemove, oldAdd);
    PSQFeatureSet::write_indices(newEntry.pieces, currentPieces, newRemovedBB, newAddedBB,
                                 perspective, newKsq, newRemove, newAdd);
#else
    while (oldRemovedBB)
    {
        Square sq = pop_lsb(oldRemovedBB);
        oldRemove.push_back(
          PSQFeatureSet::make_index(perspective, sq, oldEntry.pieces[sq], oldKsq));
    }
    while (oldAddedBB)
    {
        Square sq = pop_lsb(oldAddedBB);
        oldAdd.push_back(PSQFeatureSet::make_index(perspective, sq, previousPieces[sq], oldKsq));
    }
    while (newRemovedBB)
    {
        Square sq = pop_lsb(newRemovedBB);
        newRemove.push_back(
          PSQFeatureSet::make_index(perspective, sq, newEntry.pieces[sq], newKsq));
    }
    while (newAddedBB)
    {
        Square sq = pop_lsb(newAddedBB);
        newAdd.push_back(PSQFeatureSet::make_index(perspective, sq, currentPieces[sq], newKsq));
    }
#endif

    ThreatFeatureSet::IndexList thrRemoved, thrAdded;  // also contain pp indices
    const auto*                 threatPpBase = &featureTransformer.threatAndPpWeights[0];
    IndexType                   pfStride     = FeatureTransformer::OutputDimensions;
    ThreatFeatureSet::append_changed_indices(perspective, newKsq, target.dirtyThreats, thrRemoved,
                                             thrAdded, threatPpBase, pfStride);
    PairFeatureSet::append_changed_indices(perspective, newKsq, target.dirtyPawnPairs, thrRemoved,
                                           thrAdded, threatPpBase, pfStride);

    const auto& fromAcc = computed.accumulation[perspective];
    auto&       toAcc   = target.accumulation[perspective];

    const auto& fromPsqtAcc = computed.psqtAccumulation[perspective];
    auto&       toPsqtAcc   = target.psqtAccumulation[perspective];

    Tile     acc;
    PsqtTile psqt;

    for (IndexType j = 0; j < Dimensions; increment_index(j))
    {
        acc = load_tile(j, newEntry.accumulation.data());

        acc = apply_psq_features<-1>(j, acc, newRemove, featureTransformer);
        acc = apply_psq_features<+1>(j, acc, newAdd, featureTransformer);

        store_tile(j, newEntry.accumulation.data(), acc);

        // adding the old accumulator adds (most of) the threats and pp weights that we need
        acc = apply<1>(j, acc, fromAcc.data());
        // But we have added a whole bunch of psq weights for the wrong king bucket which
        // we need to remove
        // first we remove the cached psq accumulation for the old king position...
        acc = apply<-1>(j, acc, oldEntry.accumulation.data());

        // ... then we adjust
        acc = apply_psq_features<+1>(j, acc, oldRemove, featureTransformer);
        acc = apply_psq_features<-1>(j, acc, oldAdd, featureTransformer);

        acc = apply_threat_features<-1>(j, acc, thrRemoved, featureTransformer);
        acc = apply_threat_features<+1>(j, acc, thrAdded, featureTransformer);

        store_tile(j, toAcc.data(), acc);
    }

    for (IndexType j = 0; j < PSQTBuckets; increment_psqt_index(j))
    {
        psqt = load_psqt(j, &newEntry.psqtAccumulation[0]);

        psqt = apply_psqt<-1>(j, psqt, newRemove, featureTransformer.psqtWeights.data());
        psqt = apply_psqt<+1>(j, psqt, newAdd, featureTransformer.psqtWeights.data());

        store_psqt(j, &newEntry.psqtAccumulation[0], psqt);

        psqt = apply<+1>(j, psqt, &fromPsqtAcc[0]);
        psqt = apply<-1>(j, psqt, &oldEntry.psqtAccumulation[0]);

        psqt = apply_psqt<+1>(j, psqt, oldRemove, featureTransformer.psqtWeights.data());
        psqt = apply_psqt<-1>(j, psqt, oldAdd, featureTransformer.psqtWeights.data());

        psqt =
          apply_psqt<-1>(j, psqt, thrRemoved, featureTransformer.threatAndPpPsqtWeights.data());
        psqt = apply_psqt<+1>(j, psqt, thrAdded, featureTransformer.threatAndPpPsqtWeights.data());

        store_psqt(j, toPsqtAcc.data(), psqt);
    }

    newEntry.pieces  = currentPieces;
    newEntry.pieceBB = pos.pieces();

    target.computed[perspective] = true;
}

// HalfKA data comes from the Finny table entry, while the threats are built
// from the active threat features
void update_accumulator_refresh_cache(Color                     perspective,
                                      const FeatureTransformer& featureTransformer,
                                      const Position&           pos,
                                      AccumulatorState&         accumulator,
                                      AccumulatorCaches&        cache) {

#ifdef LOBE_RFC_PROFILE
    const auto rfcStart = LobeRfc::Profile::Clock::now();
#endif
    const Square             ksq   = pos.square<KING>(perspective);
    auto&                    entry = cache[ksq][perspective];
    PSQFeatureSet::IndexList removed, added;

    const Bitboard changedBB = get_changed_pieces(entry.pieces, pos.piece_array());
    Bitboard       removedBB = changedBB & entry.pieceBB;
    Bitboard       addedBB   = changedBB & pos.pieces();

#if defined(USE_AVX512ICL)
    PSQFeatureSet::write_indices(entry.pieces, pos.piece_array(), removedBB, addedBB, perspective,
                                 ksq, removed, added);
#else
    while (removedBB)
    {
        Square sq = pop_lsb(removedBB);
        removed.push_back(PSQFeatureSet::make_index(perspective, sq, entry.pieces[sq], ksq));
    }
    while (addedBB)
    {
        Square sq = pop_lsb(addedBB);
        added.push_back(PSQFeatureSet::make_index(perspective, sq, pos.piece_on(sq), ksq));
    }
#endif

    entry.pieceBB = pos.pieces();
    entry.pieces  = pos.piece_array();

    ThreatFeatureSet::IndexList active;
    ThreatFeatureSet::append_active_indices(perspective, pos, active);
    PairFeatureSet::append_active_indices(perspective, pos, active);

#ifdef LOBE_RFC_LIVE
    static_assert(FeatureTransformer::ThreatAndPpDimensions == 64368);
    auto& rel = cache.rfcLive[2 * unsigned(perspective) + ((unsigned(ksq) & 4U) != 0)];
    LobeRfc::LiveSnapshot snapshot;
    ThreatFeatureSet::IndexList relRemoved, relAdded;
#ifndef LOBE_RFC_ECON
#ifdef LOBE_RFC_FAST
    constexpr bool fast = true;
#else
    constexpr bool fast = false;
#endif
#endif
    const bool wasValid = rel.valid;
#ifdef LOBE_RFC_ECON
#ifdef LOBE_RFC_MEMO
    constexpr bool memo = true;
#else
    constexpr bool memo = false;
#endif
    const auto economicPath = LobeRfc::economic_plan<LOBE_RFC_BYPASS, memo>(
        wasValid, rel.snapshot, active, snapshot, relRemoved, relAdded);
    const bool bypass = economicPath == LobeRfc::EconomicPath::Bypass;
    const bool usable = LobeRfc::uses_cache(economicPath);
    const bool rebuild = economicPath == LobeRfc::EconomicPath::Rebuild;
    const bool changed = economicPath != LobeRfc::EconomicPath::Zero;
#else
    constexpr bool bypass = false;
    const bool usable = snapshot.assign<fast>(active);
    const auto path = usable ? LobeRfc::plan<fast>(wasValid, rel.snapshot, snapshot, relRemoved, relAdded)
                             : LobeRfc::Path::Rebuild;
    const bool rebuild = path == LobeRfc::Path::Rebuild;
    const bool changed = path != LobeRfc::Path::Zero;
#endif
    if (usable && rebuild) {
        rel.accumulation.fill(0);
        rel.psqt.fill(0);
    }
#ifdef LOBE_RFC_VERIFY
    auto& audit = cache.rfcAudit;
    if (bypass) {
        ++audit.bypass;
        audit.retained += wasValid;
        audit.bypassVectors += active.size();
    } else if (!usable) ++audit.fallback;
    else if (rebuild) ++audit.rebuild;
    else if (changed) ++audit.delta;
    else ++audit.zero;
    audit.originalVectors += active.size();
    audit.appliedVectors += !usable || rebuild ? active.size() : relRemoved.size() + relAdded.size();
    ++audit.activeHistogram[active.size()];
    // MEMO does not calculate a multiset delta on misses.
#ifndef LOBE_RFC_MEMO
    if (usable && wasValid) ++audit.deltaHistogram[relRemoved.size() + relAdded.size()];
#endif
    alignas(CacheLineSize) std::array<i16, L1> expectedAcc;
    alignas(CacheLineSize) std::array<i32, PSQTBuckets> expectedPsqt;
#endif
#endif

    accumulator.computed[perspective] = true;

    Tile     acc;
    PsqtTile psqt;

    for (IndexType j = 0; j < Dimensions; increment_index(j))
    {
        acc = load_tile(j, entry.accumulation.data());

        acc = apply_psq_features<-1>(j, acc, removed, featureTransformer);
        acc = apply_psq_features<+1>(j, acc, added, featureTransformer);

        store_tile(j, &entry.accumulation[0], acc);

#ifdef LOBE_RFC_LIVE
#ifdef LOBE_RFC_VERIFY
        store_tile(j, expectedAcc.data(), apply_threat_features<+1>(j, acc, active, featureTransformer));
#endif
        if (usable) {
            if (changed) {
                Tile relational = load_tile(j, rel.accumulation.data());
                if (rebuild)
                    relational = apply_threat_features<+1>(j, relational, active, featureTransformer);
                else {
                    relational = apply_threat_features<-1>(j, relational, relRemoved, featureTransformer);
                    relational = apply_threat_features<+1>(j, relational, relAdded, featureTransformer);
                }
                store_tile(j, rel.accumulation.data(), relational);
            }
            acc = apply<+1>(j, acc, rel.accumulation.data());
        } else
            acc = apply_threat_features<+1>(j, acc, active, featureTransformer);
#else
        acc = apply_threat_features<+1>(j, acc, active, featureTransformer);
#endif

        store_tile(j, accumulator.accumulation[perspective].data(), acc);
    }

    for (IndexType j = 0; j < PSQTBuckets; increment_psqt_index(j))
    {
        psqt = load_psqt(j, entry.psqtAccumulation.data());

        psqt = apply_psqt<-1>(j, psqt, removed, featureTransformer.psqtWeights.data());
        psqt = apply_psqt<+1>(j, psqt, added, featureTransformer.psqtWeights.data());

        store_psqt(j, entry.psqtAccumulation.data(), psqt);

#ifdef LOBE_RFC_LIVE
        const auto* rw = featureTransformer.threatAndPpPsqtWeights.data();
#ifdef LOBE_RFC_VERIFY
        store_psqt(j, expectedPsqt.data(), apply_psqt<+1>(j, psqt, active, rw));
#endif
        if (usable) {
            if (changed) {
                PsqtTile relational = load_psqt(j, rel.psqt.data());
                if (rebuild)
                    relational = apply_psqt<+1>(j, relational, active, rw);
                else {
                    relational = apply_psqt<-1>(j, relational, relRemoved, rw);
                    relational = apply_psqt<+1>(j, relational, relAdded, rw);
                }
                store_psqt(j, rel.psqt.data(), relational);
            }
            psqt = apply<+1>(j, psqt, rel.psqt.data());
        } else
            psqt = apply_psqt<+1>(j, psqt, active, rw);
#else
        psqt = apply_psqt<+1>(j, psqt, active, featureTransformer.threatAndPpPsqtWeights.data());
#endif

        store_psqt(j, accumulator.psqtAccumulation[perspective].data(), psqt);
    }
#ifdef LOBE_RFC_LIVE
    if (usable && changed) rel.snapshot = snapshot;
    // A bypass must not destroy a valuable, mutually consistent cached snapshot/sum.
    if (!bypass) rel.valid = usable;
#ifdef LOBE_RFC_VERIFY
    for (std::size_t i = 0; i < expectedAcc.size(); ++i)
        if (expectedAcc[i] != accumulator.accumulation[perspective][i]) {
            std::fprintf(stderr, "LOBE_RFC_MISMATCH accumulator perspective=%u square=%u lane=%zu expected=%d actual=%d\n",
                         unsigned(perspective), unsigned(ksq), i, int(expectedAcc[i]), int(accumulator.accumulation[perspective][i]));
            std::abort();
        }
    for (std::size_t i = 0; i < expectedPsqt.size(); ++i)
        if (expectedPsqt[i] != accumulator.psqtAccumulation[perspective][i]) {
            std::fprintf(stderr, "LOBE_RFC_MISMATCH psqt perspective=%u square=%u bucket=%zu expected=%d actual=%d\n",
                         unsigned(perspective), unsigned(ksq), i, int(expectedPsqt[i]), int(accumulator.psqtAccumulation[perspective][i]));
            std::abort();
        }
    ++audit.checked;
#endif
#endif
#ifdef LOBE_RFC_PROFILE
    cache.rfcProfile.observe(unsigned(perspective), unsigned(ksq), active, rfcStart);
#endif
}

}

}
