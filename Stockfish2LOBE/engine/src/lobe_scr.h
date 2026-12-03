// SPDX-License-Identifier: GPL-3.0-or-later
#ifndef LOBE_SCR_H_INCLUDED
#define LOBE_SCR_H_INCLUDED
#include <array>
#include <cstdint>
#include <cstddef>

namespace Stockfish::Search::LobeScr {
using Count = std::uint64_t;
enum class Policy { Random=1, Gap=2, Memory=3, MemoryGap=4 };
struct Support { unsigned move=0, count=0; int depth=0; };
struct Event {
    unsigned move=0, support=0;
    int iteration=0, order=0, reduced=0, nominal=0, alpha=0, original=0, recovered=0, final=0;
    Count before=0, after=0, visitEnd=0;
    bool completed=false, pv=false, visitComplete=false;
};
struct Controller {
    std::array<Support,256> memory{};
    std::size_t size=0;
    Count budget=0, rng=0, eligible=0, matched=0;
    bool enabled=false, spent=false, overflow=false;
    Event event{};
    void reset(bool on, Count cap, Count seed) {
        size=0; budget=cap; rng=seed; eligible=matched=0;
        enabled=on; spent=overflow=false; event={};
    }
    unsigned support(unsigned move) const {
        for(std::size_t i=0;i<size;++i) if(memory[i].move==move) return memory[i].count;
        return 0;
    }
    void observe(unsigned move, int depth, bool qualified) {
        if(!enabled || spent || !qualified || !move) return;
        for(std::size_t i=0;i<size;++i) if(memory[i].move==move) {
            if(depth>memory[i].depth) { ++memory[i].count; memory[i].depth=depth; }
            return;
        }
        if(size==memory.size()) { overflow=true; return; }
        memory[size++]={move,1,depth};
    }
    Count random_word() {
        Count z=(rng+=UINT64_C(0x9e3779b97f4a7c15));
        z=(z^(z>>30))*UINT64_C(0xbf58476d1ce4e5b9);
        z=(z^(z>>27))*UINT64_C(0x94d049bb133111eb);
        return z^(z>>31);
    }
    template<Policy P>
    bool admit(unsigned move,int iteration,int order,int reduced,int nominal,int alpha,int value,Count nodes,bool valid) {
        if(!enabled || spent || overflow || !valid || !move || iteration<6 || order<2
            || reduced<1 || reduced>=nominal || value>alpha || budget<50000 || nodes>=budget
            || budget-nodes<5000 || budget-nodes<budget/10) return false;
        ++eligible;
        const auto leaders=support(move);
        const bool gap=std::int64_t(alpha)-value<=32;
        bool take=false;
        if constexpr(P==Policy::Random) take=random_word()%160==0;
        if constexpr(P==Policy::Gap) take=gap;
        if constexpr(P==Policy::Memory) take=leaders>0;
        if constexpr(P==Policy::MemoryGap) take=leaders>0 && gap;
        if(!take) return false;
        ++matched; spent=true;
        event.move=move; event.support=leaders; event.iteration=iteration; event.order=order;
        event.reduced=reduced; event.nominal=nominal; event.alpha=alpha; event.original=value; event.before=nodes;
        return true;
    }
};
} // namespace Stockfish::Search::LobeScr
#endif
