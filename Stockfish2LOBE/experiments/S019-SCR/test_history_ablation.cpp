#include "lobe_history_ablation.h"
#include <cstdlib>
#include <iostream>
#include <random>
using namespace Stockfish::Search::LobeHistoryAblation;
void check(bool x){if(!x)std::abort();}
struct Entry { int value=0; operator int()const{return value;} void operator<<(int b){value+=b-value*std::abs(b)/7183;} };
int main(){
    std::mt19937 rng(19039);
    for(int i=0;i<10000;++i){
        Journal j;j.action=int(rng()%6);Entry e{int(rng()%10000)-5000};int before=e;int bonus=int(rng()%1000)-500;
        {Scope s(&j); {Hook h(1,true);if(h.run)update(e,bonus,Main,1,5,0);} {Hook nested(2,false);check(nested.run);}}
        check(!active && !j.hook && j.quiet==1 && j.continuation==0 && j.skippedQuiet==int(suppress(j.action)));
        check(j.size==std::size_t(!suppress(j.action)) && int(e)==(suppress(j.action)?before:before+bonus-before*std::abs(bonus)/7183));
        int c=int(rng()%512);bool stop=rng()%2;check(safe_cadence(c,c-1,0,1,0,stop)==(c>1&&!stop));
        check(!safe_cadence(c,c-1,1,1,0,false)&&!safe_cadence(c,c-1,0,2,0,false));
    }
    Journal j; j.rootContinuation=&j;j.context=99; {Scope s(&j);Hook h(1,true);check(continuation_context(&j)==99);check(continuation_context(nullptr)==UINT64_MAX);for(int i=0;i<33;++i)j.add({});}
    check(j.overflow&&j.unknownContext&&j.size==32);
    std::cout<<"S019-H: 10000 randomized hook, journal and cadence cases passed\n";
}
