// SPDX-License-Identifier: GPL-3.0-or-later
#ifndef LOBE_H4_OBSERVATORY_H_INCLUDED
#define LOBE_H4_OBSERVATORY_H_INCLUDED
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>

namespace Stockfish::Search::LobeH4Observatory {
using Count=std::uint64_t;
inline bool reserve(Count budget,Count used) {
    return budget>=50000 && used<budget && budget-used>=5000 && budget-used>=budget/10;
}
struct Entry { unsigned move=0, visits=0, rejected=0; Count effort=0; };
struct Observer {
    static constexpr unsigned MaxTrials=8192;
    std::array<Entry,256> entries{};
    unsigned size=0, trials=0, admitted=0, ready=0, empty=0;
    bool on=false, baseline=false;
    void reset(bool enabled){*this=Observer{};on=enabled;}
    bool candidate(bool root,unsigned move,int iteration,int order,int depth,int nominal,Count budget,Count used) const {
        return on&&root&&move&&iteration>=6&&order>=2&&depth>=1&&depth<nominal&&reserve(budget,used);
    }
    Entry& entry(unsigned move) {
        for(unsigned i=0;i<size;++i)if(entries[i].move==move)return entries[i];
        if(!move||size==entries.size())std::abort();
        entries[size].move=move;
        return entries[size++];
    }
    unsigned next() { if(trials>=MaxTrials)std::abort(); return ++trials; }
    void dump(Count nodes,const char* best,bool overflow) const {
        std::fprintf(stderr,"LOBE_H4B_SUMMARY trials=%u admitted=%u ready=%u empty=%u nodes=%llu best=%s overflow=%d\n",
            trials,admitted,ready,empty,(unsigned long long)nodes,best,int(overflow));
    }
};
} // namespace Stockfish::Search::LobeH4Observatory
#endif
