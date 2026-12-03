// SPDX-License-Identifier: GPL-3.0-or-later
#ifndef LOBE_DECISION_TRACE_H_INCLUDED
#define LOBE_DECISION_TRACE_H_INCLUDED
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstdio>

namespace Stockfish::Search::LobeDecision {
using Count = std::uint64_t;
struct Evidence {
    unsigned leaders=0, rejections=0, visits=0;
    int lastSupport=0, lastReject=0;
    Count effort=0;
};
struct Visit {
    unsigned move=0, attempt=0;
    int iteration=0, effective=0, order=0, nominal=0, reduced=0;
    int alpha=0, beta=0, reducedValue=0, value=0, history=0, correction=0;
    Count before=0, reducedNodes=0, cost=0;
    bool lmr=false, reducedComplete=false, deeper=false, pv=false, complete=false;
    bool capture=false, check=false, inCheck=false, ttMove=false;
    Evidence prior{};
    bool rejected() const {
        return complete && lmr && reducedComplete && reduced<nominal && reducedValue<=alpha;
    }
};
struct Attempt {
    unsigned id=0, leader=0;
    int iteration=0, effective=0, alpha=0, beta=0, value=0;
    Count before=0, after=0;
    bool complete=false;
};
struct Iteration {
    unsigned leader=0;
    int depth=0, value=0;
    Count nodes=0;
    bool qualified=false;
};
template<std::size_t V=16384,std::size_t A=2048,std::size_t I=256,std::size_t M=256>
struct Trace {
    std::array<Visit,V> visits;
    std::array<Attempt,A> attempts;
    std::array<Iteration,I> iterations;
    struct Entry { unsigned move=0; Evidence evidence{}; };
    std::array<Entry,M> memory{};
    std::size_t nv=0, na=0, ni=0, nm=0;
    unsigned sequence=0;
    Count dropped=0;
    bool enabled=false;
    void reset(bool on) { nv=na=ni=nm=0; sequence=0; dropped=0; enabled=on; }
    Evidence* get(unsigned move) {
        for(std::size_t i=0;i<nm;++i) if(memory[i].move==move) return &memory[i].evidence;
        if(!move || nm==M) { ++dropped; return nullptr; }
        memory[nm]={move,{}}; return &memory[nm++].evidence;
    }
    void begin() { ++sequence; }
    void record(Visit v) {
        if(auto* e=get(v.move)) {
            v.prior=*e;
            if(v.complete) {
                ++e->visits; e->effort+=v.cost;
                if(v.rejected()) { ++e->rejections; e->lastReject=v.iteration; }
            }
        }
        if(nv<V) visits[nv++]=v; else ++dropped;
    }
    void record(Attempt a) { if(na<A) attempts[na++]=a; else ++dropped; }
    void record(Iteration i) {
        if(i.qualified) if(auto* e=get(i.leader))
            if(i.depth>e->lastSupport) { ++e->leaders; e->lastSupport=i.depth; }
        if(ni<I) iterations[ni++]=i; else ++dropped;
    }
    template<typename MoveName>
    void dump(MoveName name, Count nodes, unsigned best) const {
        if(!enabled) return;
        std::fprintf(stderr,"LOBE_SCR_SUMMARY visits=%zu attempts=%zu iterations=%zu candidates=%zu dropped=%llu nodes=%llu best=%s\n",nv,na,ni,nm,(unsigned long long)dropped,(unsigned long long)nodes,name(best).c_str());
        for(std::size_t i=0;i<na;++i) {
            const auto& a=attempts[i];
            std::fprintf(stderr,"LOBE_SCR_ATTEMPT id=%u iteration=%d effective=%d alpha=%d beta=%d value=%d before=%llu after=%llu complete=%d leader=%s\n",a.id,a.iteration,a.effective,a.alpha,a.beta,a.value,(unsigned long long)a.before,(unsigned long long)a.after,int(a.complete),name(a.leader).c_str());
        }
        for(std::size_t i=0;i<nv;++i) {
            const auto& v=visits[i];
            std::fprintf(stderr,"LOBE_SCR_VISIT move=%s attempt=%u iteration=%d effective=%d order=%d nominal=%d reduced=%d alpha=%d beta=%d reduced_value=%d value=%d history=%d correction=%d before=%llu reduced_nodes=%llu cost=%llu lmr=%d reduced_complete=%d deeper=%d pv=%d complete=%d capture=%d check=%d in_check=%d tt=%d rejected=%d prior_leaders=%u prior_rejections=%u prior_visits=%u last_support=%d last_reject=%d prior_effort=%llu\n",name(v.move).c_str(),v.attempt,v.iteration,v.effective,v.order,v.nominal,v.reduced,v.alpha,v.beta,v.reducedValue,v.value,v.history,v.correction,(unsigned long long)v.before,(unsigned long long)v.reducedNodes,(unsigned long long)v.cost,int(v.lmr),int(v.reducedComplete),int(v.deeper),int(v.pv),int(v.complete),int(v.capture),int(v.check),int(v.inCheck),int(v.ttMove),int(v.rejected()),v.prior.leaders,v.prior.rejections,v.prior.visits,v.prior.lastSupport,v.prior.lastReject,(unsigned long long)v.prior.effort);
        }
        for(std::size_t j=0;j<ni;++j) {
            const auto& i=iterations[j];
            std::fprintf(stderr,"LOBE_SCR_ITER iteration=%d leader=%s value=%d nodes=%llu qualified=%d\n",i.depth,name(i.leader).c_str(),i.value,(unsigned long long)i.nodes,int(i.qualified));
        }
    }
};
} // namespace Stockfish::Search::LobeDecision
#endif
