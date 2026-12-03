// SPDX-License-Identifier: GPL-3.0-or-later
#ifndef LOBE_HISTORY_ABLATION_H_INCLUDED
#define LOBE_HISTORY_ABLATION_H_INCLUDED
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstddef>
namespace Stockfish::Search::LobeHistoryAblation {
enum Action { P0=0, R0=1, R1=2, H=3, B=4, HB=5 };
enum Table { Main=1, LowPly=2, Continuation=3, Pawn=4 };
constexpr bool suppress(int a) { return a==H || a==HB; }
constexpr bool restore(int a) { return a==B || a==HB; }
constexpr bool safe_cadence(int before,int after,std::uint64_t nodes,unsigned calls,unsigned qcalls,bool stopped) {
    return before>1 && after==before-1 && nodes==0 && calls==1 && qcalls==0 && !stopped;
}
struct Mutation { int hook=0,table=0; std::uint64_t context=0; int a=0,b=0,before=0,bonus=0,after=0; };
struct Journal {
    int action=0,hook=0,quiet=0,continuation=0,skippedQuiet=0,skippedContinuation=0;
    int restored=0,postCounter=0,context=-1;
    const void* rootContinuation=nullptr;
    std::array<Mutation,32> entries{};
    std::size_t size=0;
    bool overflow=false,unknownContext=false;
    bool admit(int kind) {
        if(kind==1) ++quiet; else ++continuation;
        if(!suppress(action))return true;
        if(kind==1)++skippedQuiet;else ++skippedContinuation;
        return false;
    }
    void add(Mutation m) {if(size==entries.size())overflow=true;else entries[size++]=m;}
};
inline thread_local Journal* active=nullptr;
struct Scope {
    Journal* previous;
    explicit Scope(Journal* j):previous(active){active=j;}
    ~Scope(){active=previous;}
    Scope(const Scope&)=delete; Scope& operator=(const Scope&)=delete;
};
struct Hook {
    Journal* j; int previous=0; bool run=true;
    explicit Hook(int kind,bool top):j(top?active:nullptr){if(j){previous=j->hook;run=j->admit(kind);j->hook=kind;}}
    ~Hook(){if(j)j->hook=previous;}
    Hook(const Hook&)=delete; Hook& operator=(const Hook&)=delete;
};
template<class Entry> void update(Entry& e,int bonus,int table,std::uint64_t context,int a,int b){
    if(active && active->hook){int before=e;e<<bonus;active->add({active->hook,table,context,a,b,before,bonus,int(e)});}
    else e<<bonus;
}
inline std::uint64_t continuation_context(const void* p){
    if(!active || !active->hook)return 0;
    if(p!=active->rootContinuation || active->context<0){active->unknownContext=true;return UINT64_MAX;}
    return std::uint64_t(active->context);
}
inline void dump(const Journal& j){
    std::fprintf(stderr,"LOBE_H action=%d quiet=%d continuation=%d skipped_quiet=%d skipped_continuation=%d restored=%d post_counter=%d entries=%zu overflow=%d unknown_context=%d\n",j.action,j.quiet,j.continuation,j.skippedQuiet,j.skippedContinuation,j.restored,j.postCounter,j.size,int(j.overflow),int(j.unknownContext));
    for(std::size_t i=0;i<j.size;++i){const auto& m=j.entries[i];std::fprintf(stderr,"LOBE_H_MUT seq=%zu hook=%d table=%d context=%llu a=%d b=%d before=%d bonus=%d after=%d\n",i,m.hook,m.table,(unsigned long long)m.context,m.a,m.b,m.before,m.bonus,m.after);}
}
} // namespace Stockfish::Search::LobeHistoryAblation
#endif
