#include "lobe_updated_evidence.h"
#include <cstdlib>
#include <iostream>
#include <random>
using Stockfish::Search::LobeUpdatedEvidence::Evidence;
void check(bool ok){if(!ok)std::abort();}
int main(){
    std::mt19937 rng(19079);
    for(int i=0;i<100000;++i){
        int d=7+int(rng()%60),b=int(rng()%2001)-1000,v=b+int(rng()%3)-1;
        int td=d+int(rng()%5)-2,bound=int(rng()%4),r=int(rng()%4);
        bool h=rng()%2, guards=rng()%2;
        Evidence e;bool begin=e.begin(d,r,b,v,guards);
        check(begin==(guards&&r==1&&v>=b));
        bool p=e.primary(h,td,bound,v,0,451,guards);
        check(p==(begin&&h&&(bound&2)&&td>d-(v==b)));
        int raw=-b+int(rng()%3)-1;bool valid=rng()%2,restored=rng()%2;
        bool s=e.successor(true,raw,valid,restored);
        check(s==(p&&restored&&(!valid||-raw>=b)));
        check((e.stage==3)==s);
    }
    for(int b:{-362,-299,-281,273}){
        Evidence e;check(e.begin(9,1,b,b,true));check(e.primary(true,9,2,b,0,451,true));
        check(e.successor(false,32002,false,true));
        e={};check(e.begin(9,1,b,b,true));check(!e.primary(true,8,2,b,0,451,true));
        e={};check(e.begin(9,1,b,b+1,true));check(!e.primary(true,9,2,b+1,0,451,true));
        e={};check(e.begin(9,1,b,b,true));check(e.primary(true,9,2,b,0,451,true));check(!e.successor(true,-b+1,true,true));
    }
    std::cout<<"H4A2: 100000 randomized gate chains and 16 boundary scenarios passed\n";
}
