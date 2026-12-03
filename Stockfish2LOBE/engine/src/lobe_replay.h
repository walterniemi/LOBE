// SPDX-License-Identifier: GPL-3.0-or-later
#ifndef LOBE_REPLAY_H_INCLUDED
#define LOBE_REPLAY_H_INCLUDED
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>

namespace Stockfish::Search::LobeReplay {
using Count = std::uint64_t;
struct Target {
    char move[6]{};
    int action=0, attempt=0, iteration=0, order=0, reduced=0, nominal=0, alpha=0, original=0, support=0;
    unsigned long long start=0, end=0;
    bool enabled=false, reached=false, matched=false;
    bool parse(const char* s) {
        *this=Target{};
        if(!s) return false;
        char extra=0;
        if(std::sscanf(s,"%d %5s %d %d %d %d %d %d %d %d %llu %llu %c",
           &action,move,&attempt,&iteration,&order,&reduced,&nominal,&alpha,&original,&support,&start,&end,&extra)!=12)
            return false;
        const auto n=std::strlen(move);
        constexpr int maxAction=
#if defined(LOBE_SCR_H4A2)
            8;
#elif defined(LOBE_SCR_H4A)
            7;
#elif defined(LOBE_SCR_H1)
            6;
#elif defined(LOBE_SCR_H)
            5;
#else
            2;
#endif
        enabled=action>=0 && action<=maxAction && (n==4 || n==5) && attempt>0 && iteration>=6 && order>=2
            && reduced>=1 && reduced<nominal && original<=alpha && support>=0 && start<=end;
        return enabled;
    }
    bool pre(int a,int i,int o,int d,int n,int x,Count nodes) const {
        return enabled && !reached && a==attempt && i==iteration && o==order && d==reduced && n==nominal && x==alpha && nodes==start;
    }
    bool post(int v,Count nodes,unsigned leaders,bool valid) {
        reached=true;
        matched=valid && v==original && nodes==end && leaders==unsigned(support);
        return matched;
    }
};
enum Reason { Unknown=0, Qsearch=1, Repetition=2, StopDrawMax=3, MateWindow=4, TT=5, TB=6, Razor=7, Futility=8, Null=9, ProbCut=10, Singular=11, Aborted=12, Full=13 };
struct Record {
    int requested=0, hindsight=-1, effective=-1, reason=Unknown, returned=0;
    int ttHit=-1, ttDepth=0, ttBound=0, ttValue=0, ttMove=0, ttEval=0;
    int stopBefore=0, stopAfter=0;
    Count nodes=0, calls=0, qcalls=0, probes=0, writes=0, changed=0, penalties=0, penaltyChanged=0;
    Count history=0, historyChanged=0, correction=0, correctionChanged=0, quietHooks=0, continuationHooks=0;
    Count stackChanged=0, digest=UINT64_C(14695981039346656037);
    void mix(Count x) { digest=(digest^x)*UINT64_C(1099511628211); }
};
inline thread_local Record* active=nullptr;
inline thread_local unsigned nesting=0;
struct Scope {
    Record* previous;
    unsigned previousNesting;
    explicit Scope(Record* r):previous(active),previousNesting(nesting) { active=r; nesting=0; }
    ~Scope(){active=previous; nesting=previousNesting;}
    Scope(const Scope&)=delete;
    Scope& operator=(const Scope&)=delete;
};
struct Call {
    Record* r=active;
    bool top=false;
    explicit Call(int depth) {
        if(r){top=nesting++==0; ++r->calls; if(top)r->requested=depth;}
    }
    ~Call(){if(r)--nesting;}
    int finish(Reason why,int value,int depth) const {
        if(top){r->reason=why;r->returned=value;r->effective=depth;}
        return value;
    }
    void hindsight(int d) const {if(top)r->hindsight=d;}
    void tt(bool hit,int depth,int bound,int value,int move,int eval) const {
        if(top){r->ttHit=hit;r->ttDepth=depth;r->ttBound=bound;r->ttValue=value;r->ttMove=move;r->ttEval=eval;}
    }
};
inline void history(int bound,int before,int after,int bonus) {
    if(!active)return;
    auto& r=*active;
    ++r.history; r.historyChanged+=before!=after;
    if(bound==1024){++r.correction;r.correctionChanged+=before!=after;}
    r.mix(1);r.mix(bound);r.mix(before);r.mix(after);r.mix(bonus);
}
inline void tt_mutation(bool penalty,bool changed) {
    if(!active)return;
    auto& r=*active;
    if(penalty){++r.penalties;r.penaltyChanged+=changed;}
    else {++r.writes;r.changed+=changed;}
    r.mix(penalty?3:2);r.mix(changed);
}
template<std::size_t N>
void stack_delta(Record& r,const std::array<int,N>& a,const std::array<int,N>& b) {
    for(std::size_t i=0;i<N;++i)if(a[i]!=b[i]){++r.stackChanged;r.mix(4);r.mix(i);r.mix(a[i]);r.mix(b[i]);}
}
inline void dump(const char* phase,const Record& r) {
    std::fprintf(stderr,"LOBE_REPLAY_PROV phase=%s requested=%d hindsight=%d effective=%d reason=%d returned=%d tt_hit=%d tt_depth=%d tt_bound=%d tt_value=%d tt_move=%d tt_eval=%d stop_before=%d stop_after=%d nodes=%llu calls=%llu qcalls=%llu probes=%llu writes=%llu changed=%llu penalties=%llu penalty_changed=%llu history=%llu history_changed=%llu correction=%llu correction_changed=%llu quiet_hooks=%llu continuation_hooks=%llu stack_changed=%llu digest=%llu\n",phase,r.requested,r.hindsight,r.effective,r.reason,r.returned,r.ttHit,r.ttDepth,r.ttBound,r.ttValue,r.ttMove,r.ttEval,r.stopBefore,r.stopAfter,(unsigned long long)r.nodes,(unsigned long long)r.calls,(unsigned long long)r.qcalls,(unsigned long long)r.probes,(unsigned long long)r.writes,(unsigned long long)r.changed,(unsigned long long)r.penalties,(unsigned long long)r.penaltyChanged,(unsigned long long)r.history,(unsigned long long)r.historyChanged,(unsigned long long)r.correction,(unsigned long long)r.correctionChanged,(unsigned long long)r.quietHooks,(unsigned long long)r.continuationHooks,(unsigned long long)r.stackChanged,(unsigned long long)r.digest);
}
} // namespace Stockfish::Search::LobeReplay
#endif
