#include "lobe_replay.h"
#include <cstdlib>
#include <iostream>
using namespace Stockfish::Search::LobeReplay;
void check(bool b){if(!b)std::abort();}
int main(){
    Target t; check(t.parse("2 e8e2 42 10 2 8 9 -146 -152 4 10556 10556"));
    check(t.pre(42,10,2,8,9,-146,10556)); check(!t.pre(41,10,2,8,9,-146,10556));
    check(t.post(-152,10556,4,true)); check(!t.pre(42,10,2,8,9,-146,10556));
    check(!t.parse("2 e8e2 42 10 2 8 9 -146 -152 4 10556 10556 extra"));
    check(!t.parse(nullptr));
    for(int i=0;i<10000;++i){
        Record r;
        {Scope scope(&r); Call outer(8); outer.hindsight(9); outer.tt(true,10,2,152,123,100);
        {Call samePly(5); check(samePly.finish(Futility,4,5)==4); history(1024,i%100,i%100+1,1);}
        check(r.reason==Unknown); history(7183,10,10,0); tt_mutation(false,true);tt_mutation(true,false);
        outer.finish(TT,152,9);}
        check(!active && !nesting && r.calls==2 && r.reason==TT && r.requested==8 && r.effective==9 && r.hindsight==9);
        check(r.history==2 && r.historyChanged==1 && r.correction==1 && r.correctionChanged==1 && r.writes==1 && r.changed==1 && r.penalties==1 && r.penaltyChanged==0);
        stack_delta(r,std::array<int,3>{1,2,3},std::array<int,3>{1,0,4});check(r.stackChanged==2);
    }
    std::cout<<"Replay: 10000 scoped provenance cases and target validation passed\n";
}
