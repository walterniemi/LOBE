// LOBE-20 experimental helpers. Distributed under GPL-3.0-or-later.
#pragma once
#include <algorithm>
#include <cstdint>
#ifdef LOBE20_COUNT
#include <iostream>
#endif
namespace Stockfish::Lobe20 {
#ifdef LOBE20_OFF
inline constexpr bool enabled = false;
#else
inline constexpr bool enabled = true;
#endif
#ifdef LOBE20_INCREMENTAL_OFF
inline constexpr bool pruneEnabled = false;
#else
inline constexpr bool pruneEnabled = enabled;
#endif
#ifdef LOBE20_SUCCESSOR_OFF
inline constexpr bool successorEnabled = false;
#else
inline constexpr bool successorEnabled = enabled;
#endif
inline constexpr bool consensus(int c0,int c1){return c0>0 && c1>0;}
inline constexpr bool economy(int nominal,int reduced){return nominal-reduced>=2;}
inline constexpr bool salvage(int depth,int deficit){return depth<12 && deficit>=0 && deficit<112;}
inline constexpr bool surprise(bool lower,int value,int beta){return lower && value>=beta;}
inline constexpr int optionalityWindow=2;
inline constexpr int score(int g,int c0,int c1) {
    return (2236*g+1160*c0+1082*c1)/1024;
}
inline constexpr bool dissent(int g,int c0,int c1,int w) {
    return g<0 && c0+c1>=2048 && w<=0;
}
inline constexpr int relief(int c0,int c1) {
    return 512+std::min(512,(c0+c1-2048)/8);
}
inline constexpr bool crosses(int r,int rho) {
    return rho>0 && (r-rho)/1024<r/1024;
}
inline constexpr int hindsight(int d,int r,bool worsening,bool sum) {
    if(r>=3&&!worsening) ++d;
    if(r>=2&&d>=2&&sum) --d;
    return d;
}
enum Metric { eligible,predicate,applied,child_reached,dose0,dose1,dose2,dose_other,
    alpha_raise,cutoff,research,completed,subtree_nodes,prune_eligible,prune_adjust,
    futility_rescue,see_rescue,rescued_search,rescued_alpha,rescued_cutoff,
    deferred_emitted,quiet_cutoff,tt_examined,tt_failed,depth1,successor_eligible,successor_selected,successor_changed,quiet_promoted,COUNT_METRICS };
#ifdef LOBE20_COUNT
inline thread_local std::uint64_t counters[COUNT_METRICS]{};
struct Dose { int native=0, reduction=0; bool pending=false; };
inline thread_local Dose pending{};
inline void add(Metric m,std::uint64_t n=1){counters[m]+=n;}
inline void reset(){std::fill_n(counters,COUNT_METRICS,0);pending={};}
inline void mark(int d,int r){pending={d,r,true};}
inline Dose take(){Dose p=pending;pending={};return p;}
inline void observe(Dose p,int effective,bool worsening,bool sum){
    if(!p.pending)return;
    add(child_reached);
    int v=effective-hindsight(p.native,p.reduction,worsening,sum);
    add(v==0?dose0:v==1?dose1:v==2?dose2:dose_other);
}
inline void report(){
    constexpr const char* names[]={"eligible","predicate","applied","child_reached","dose0","dose1","dose2","dose_other",
      "alpha_raise","cutoff","research","completed","subtree_nodes","prune_eligible","prune_adjust",
      "futility_rescue","see_rescue","rescued_search","rescued_alpha","rescued_cutoff",
      "deferred_emitted","quiet_cutoff","tt_examined","tt_failed","depth1",
      "successor_eligible","successor_selected","successor_changed","quiet_promoted"};
    static_assert(sizeof(names)/sizeof(*names)==COUNT_METRICS);
    std::cerr<<"LOBE20";
    for(int i=0;i<COUNT_METRICS;++i)std::cerr<<" "<<names[i]<<"="<<counters[i];
    std::cerr<<std::endl;
}
#else
struct Dose {};
inline void add(Metric,std::uint64_t=1){}
inline void reset(){}
inline void mark(int,int){}
inline Dose take(){return {};}
inline void observe(Dose,int,bool,bool){}
inline void report(){}
#endif
}
