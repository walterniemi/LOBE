// SPDX-License-Identifier: GPL-3.0-or-later
#ifndef LOBE_LIVE_HISTORY_H_INCLUDED
#define LOBE_LIVE_HISTORY_H_INCLUDED
#include "lobe_history_reinforcement.h"
#include "lobe_replay.h"

namespace Stockfish::Search::LobeLiveHistory {
using LobeHistoryReinforcement::Operation;
using LobeHistoryReinforcement::Plan;
using LobeReplay::Record;
enum Status { Unreached=0, Ready=1, NonTT=2, BadConfig=3, BadCertificate=4, BadContext=5, BadPlan=6, FailedPreflight=7 };
struct Config {
    unsigned mask=0, strength=0;
    bool valid=false;
    bool parse(const char* input) {
        *this=Config{};
        if(!input)return false;
        std::istringstream in(input); char extra;
        if(!(in>>mask>>strength)||mask>15||strength>200||(in>>extra))return false;
        return valid=true;
    }
};
struct Coordinates {
    int color=0, ply=1, move=0, continuation=0, pawn=0, piece=0, square=0;
    int main=0, low=0, cont=0, pawnh=0;
};
constexpr int base_bonus(int depth) {return depth>=7?695:112*depth;}
constexpr int continuation_bonus(int base,int before) {
    return (base*750/1024)*520*(before>0?103:94)/65536+73;
}
inline bool build_plan(Plan& out,const Config& cfg,int depth,bool quiet,const Coordinates& c) {
    out=Plan{};
    if(!cfg.valid||cfg.mask>15||cfg.strength>200||depth<1||depth>255)return false;
    out.mask=cfg.mask;
    if(quiet) {
        if(c.ply!=1||c.move<=0||c.move>=65536||c.piece<=0||c.piece>=16||c.piece==8||c.square!=(c.move&63))return false;
        const int base=base_bonus(depth);
        const std::array<Operation,4> native{{
            {1,c.color,c.move,0,c.main,base,0},
            {2,c.ply,c.move,0,c.low,base*712/1024,0},
            {3,c.continuation,c.piece,c.square,c.cont,continuation_bonus(base,c.cont),0},
            {4,c.pawn,c.piece,c.square,c.pawnh,base*1104/1024,0}
        }};
        for(auto o:native) {
            o.bonus=o.bonus*int(cfg.strength)/100;
            // Check range before evaluating arithmetic on untrusted values.
            if(o.before< -o.bound()||o.before>o.bound())return false;
            o.after=o.updated();
            if(!o.valid())return false;
            out.ops[out.count++]=o;
        }
    }
    return out.parsed=true;
}
struct Live {
    Config config;
    std::uint64_t originalKey=0;
    Status status=Unreached;
    int source=0, depth=0, ttMove=0, quiet=0;
    bool certify(const Record& r,std::uint64_t currentKey,int requested,int childBeta,int rootValue) {
        source=r.reason;depth=r.effective;ttMove=r.ttMove;quiet=int(r.quietHooks);
        if(!config.valid){status=BadConfig;return false;}
        if(r.reason!=LobeReplay::TT){status=NonTT;return false;}
        // Same board; actual top-level TT return; no descendant search or TT
        // writes. No speculative replay or extrapolation of hindsight depth.
        if(currentKey!=originalKey||r.calls!=1||r.qcalls||r.nodes||r.writes||r.changed||r.penalties||r.penaltyChanged
           ||r.correction||r.correctionChanged||r.ttHit!=1||r.requested!=requested||r.hindsight!=requested
           ||r.effective!=requested||requested<1||requested>255||r.ttValue!=r.returned
           ||r.returned!= -rootValue||r.ttValue<childBeta||!(r.ttBound&2)
           ||r.ttDepth<=requested-int(r.ttValue<=childBeta)||r.probes<1||r.probes>2
           ||r.ttMove<0||r.ttMove>=65536||r.quietHooks>1||r.continuationHooks>1
           ||(r.quietHooks&&r.ttMove==0)||r.history!=4*r.quietHooks||r.stopAfter<=1) {
            status=BadCertificate;return false;
        }
        status=Ready;return true;
    }
    void dump(const Plan& plan) const {
        std::fprintf(stderr,"LOBE_H4A status=%d source=%d depth=%d tt_move=%d quiet=%d key=%llu mask=%u strength=%u count=%u\n",
            int(status),source,depth,ttMove,quiet,(unsigned long long)originalKey,config.mask,config.strength,plan.count);
        if(status==Ready)for(unsigned i=0;i<plan.count;++i){const auto& o=plan.ops[i];
            std::fprintf(stderr,"LOBE_H4A_PLAN seq=%u table=%d context=%d a=%d b=%d before=%d bonus=%d after=%d\n",
                i,o.table,o.context,o.a,o.b,o.before,o.bonus,o.after);
        }
    }
};
} // namespace Stockfish::Search::LobeLiveHistory
#endif
