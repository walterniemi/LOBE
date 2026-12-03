// SPDX-License-Identifier: GPL-3.0-or-later
#include "lobe_decision_trace.h"
#include <cstdlib>
#include <iostream>
#include <random>
using namespace Stockfish::Search::LobeDecision;
static void check(bool b){if(!b)std::abort();}
int main(){
    Trace<8,4,4,4> t;
    t.reset(true); t.begin();
    t.record(Iteration{7,4,20,100,true});
    t.record(Iteration{7,4,20,110,true});
    t.record(Iteration{7,5,20,120,false});
    Visit v; v.move=7; v.iteration=6; v.attempt=1; v.nominal=5; v.reduced=3;
    v.alpha=20; v.reducedValue=20; v.cost=50; v.lmr=v.reducedComplete=v.complete=true;
    t.record(v); check(t.visits[0].prior.leaders==1 && t.visits[0].rejected());
    v.complete=false; t.record(v); check(!t.visits[1].rejected() && t.visits[1].prior.rejections==1);
    v.complete=true; v.reduced=5; t.record(v); check(!t.visits[2].rejected());
    t.record(Iteration{8,7,30,200,true});
    check(t.get(7)->effort==100 && t.get(7)->visits==2 && t.get(7)->leaders==1);
    t.reset(true); check(t.get(7)->effort==0 && t.get(7)->leaders==0 && t.sequence==0);
    std::mt19937 rng(19019);
    unsigned rejected=0, complete=0; Count effort=0;
    for(unsigned i=0;i<10000;++i){
        v.complete=rng()%2; v.lmr=rng()%2; v.reducedComplete=rng()%2;
        v.nominal=int(rng()%8); v.reduced=int(rng()%8); v.alpha=int(rng()%100); v.reducedValue=int(rng()%100);
        v.cost=rng()%200; bool r=v.complete&&v.lmr&&v.reducedComplete&&v.reduced<v.nominal&&v.reducedValue<=v.alpha;
        check(v.rejected()==r); rejected+=r; complete+=v.complete; effort+=v.complete?v.cost:0;
        t.record(v);
    }
    check(t.nv==8 && t.dropped==9992 && t.get(7)->rejections==rejected && t.get(7)->visits==complete && t.get(7)->effort==effort);
    std::cout<<"SCR: 10000 randomized evidence cases plus lifecycle and overflow checks passed\n";
}
