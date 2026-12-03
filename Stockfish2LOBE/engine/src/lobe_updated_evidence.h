// SPDX-License-Identifier: GPL-3.0-or-later
#ifndef LOBE_UPDATED_EVIDENCE_H_INCLUDED
#define LOBE_UPDATED_EVIDENCE_H_INCLUDED
#include <cstdint>
#include <cstdio>

namespace Stockfish::Search::LobeUpdatedEvidence {
// Pure eligibility arithmetic, deliberately limited to the verified one-ply
// reduction domain. Values supplied by native search have already been normalized.
struct Evidence {
    int path=0, stage=0, reject=0, requested=0, reduction=0, depth=0, beta=0, returned=0;
    int hit=0, ttDepth=0, ttBound=0, ttValue=0, ttEval=0, ttMove=0;
    int successorHit=0, successorValue=0, successorValid=0, restored=0, moves=0;
    std::uint64_t key=0, successorKey=0, probes=0;
    bool begin(int d,int r,int b,int v,bool guards) {
        path=2;requested=d;reduction=r;depth=d;beta=b;returned=v;
        if(!guards||r!=1||d<7||d>255||v<b){reject=1;return false;}
        stage=1;return true;
    }
    bool primary(bool h,int td,int bound,int value,int eval,int move,bool guards) {
        hit=int(h);ttDepth=td;ttBound=bound;ttValue=value;ttEval=eval;ttMove=move;
        if(stage!=1||reject||!h||!guards||move<=0||move>=65536||value!=returned||value<beta
           ||!(bound&2)||td<=depth-int(value<=beta)){reject=2;return false;}
        stage=2;return true;
    }
    bool successor(bool h,int raw,bool valid,bool boardRestored) {
        successorHit=int(h);successorValue=raw;successorValid=int(valid);restored=int(boardRestored);
        if(stage!=2||reject||!boardRestored||(valid&&-std::int64_t(raw)<beta)){reject=3;return false;}
        stage=3;return true;
    }
    void dump() const {
        std::fprintf(stderr,"LOBE_H4A2 path=%d stage=%d reject=%d requested=%d reduction=%d depth=%d beta=%d returned=%d hit=%d tt_depth=%d tt_bound=%d tt_value=%d tt_eval=%d tt_move=%d successor_hit=%d successor_value=%d successor_valid=%d restored=%d moves=%d key=%llu successor_key=%llu probes=%llu\n",
            path,stage,reject,requested,reduction,depth,beta,returned,hit,ttDepth,ttBound,ttValue,ttEval,ttMove,
            successorHit,successorValue,successorValid,restored,moves,(unsigned long long)key,(unsigned long long)successorKey,(unsigned long long)probes);
    }
};
} // namespace Stockfish::Search::LobeUpdatedEvidence
#endif
