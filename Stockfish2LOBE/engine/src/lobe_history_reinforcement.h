// SPDX-License-Identifier: GPL-3.0-or-later
#ifndef LOBE_HISTORY_REINFORCEMENT_H_INCLUDED
#define LOBE_HISTORY_REINFORCEMENT_H_INCLUDED
#include <array>
#include <cstdint>
#include <cstdlib>
#include <cstdio>
#include <sstream>
namespace Stockfish::Search::LobeHistoryReinforcement {
struct Operation {
    int table=0, context=0, a=0, b=0, before=0, bonus=0, after=0;
    bool same(const Operation& o) const {return table==o.table && context==o.context && a==o.a && b==o.b;}
    int bound() const {return table<=2?7183:table==3?30000:8192;}
    bool valid() const {
        if(table<1||table>4||context<0||a<0||b<0)return false;
        if(table<=2){if(context>=(table==1?2:5)||a>=65536||b!=0)return false;}
        else if(context>=(table==3?4096:8192)||a>=16||b>=64)return false;
        return before>=-bound()&&before<=bound()&&after>=-bound()&&after<=bound()&&updated()==after;
    }
    int updated() const {
        int d=bound(), c=bonus<-d?-d:bonus>d?d:bonus;
        return before+c-before*std::abs(c)/d;
    }
};
struct Plan {
    std::array<Operation,32> ops{};
    unsigned mask=0,count=0,applied=0,changed=0;
    bool parsed=false,attempted=false,validated=false;
    int stopBefore=0,stopAfter=0,score=0;
    std::uint64_t nodesBefore=0,nodesAfter=0;
    bool parse(const char* input) {
        *this=Plan{}; if(!input)return false;
        std::istringstream in(input);
        if(!(in>>mask>>count)||mask>15||count>ops.size())return false;
        for(unsigned i=0;i<count;++i){auto& o=ops[i];
            if(!(in>>o.table>>o.context>>o.a>>o.b>>o.before>>o.bonus>>o.after)||!o.valid())return false;
        }
        char extra; if(in>>extra)return false;
        return parsed=true;
    }
    bool selected(const Operation& o) const {return (mask&(1u<<(o.table-1)))!=0;}
    // Resolve and validate the full archived sequence before any write. Aliased
    // logical coordinates use the preceding simulated value, even if masked out.
    template<class Read,class Apply> bool execute(Read read,Apply apply) {
        attempted=true;
        if(!parsed||validated||count>ops.size()||mask>15)return false;
        for(unsigned i=0;i<count;++i){const auto& o=ops[i];if(!o.valid())return false;
            int v=read(o);
            for(unsigned j=0;j<i;++j)if(ops[j].same(o))v=ops[j].after;
            if(v!=o.before)return false;
        }
        validated=true;
        for(unsigned i=0;i<count;++i){const auto& o=ops[i];if(!selected(o))continue;
            // Single-thread native update; an impossible mismatch must stop the run.
            if(read(o)!=o.before||apply(o)!=o.after)std::abort();
            ++applied;changed+=o.before!=o.after;
        }
        return true;
    }
    void dump() const {
        std::fprintf(stderr,"LOBE_H1 mask=%u count=%u parsed=%d attempted=%d validated=%d applied=%u changed=%u stop_before=%d stop_after=%d nodes_before=%llu nodes_after=%llu score=%d\n",mask,count,int(parsed),int(attempted),int(validated),applied,changed,stopBefore,stopAfter,(unsigned long long)nodesBefore,(unsigned long long)nodesAfter,score);
        if(validated)for(unsigned i=0;i<count;++i){const auto& o=ops[i];if(selected(o))
            std::fprintf(stderr,"LOBE_H1_MUT seq=%u table=%d context=%d a=%d b=%d before=%d bonus=%d after=%d\n",i,o.table,o.context,o.a,o.b,o.before,o.bonus,o.after);
        }
    }
};
} // namespace Stockfish::Search::LobeHistoryReinforcement
#endif
