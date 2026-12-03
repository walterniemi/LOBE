#include "lobe_h4_observatory.h"
#include <iostream>
#include <random>
using namespace Stockfish::Search::LobeH4Observatory;
void check(bool b){if(!b)std::abort();}
int main(){
    Observer o;o.reset(true);
    std::mt19937 rng(19081);
    for(int i=0;i<100000;++i){
        Count b=rng()%300001,n=rng()%350001;
        int d=1+int(rng()%20),nom=1+int(rng()%20),iter=int(rng()%20),ord=int(rng()%40);
        bool root=rng()%2;
        bool expected=root&&iter>=6&&ord>=2&&d<nom&&b>=50000&&n<b&&b-n>=5000&&b-n>=b/10;
        check(o.candidate(root,451,iter,ord,d,nom,b,n)==expected);
    }
    check(reserve(50000,45000)&&!reserve(50000,45001)&&reserve(100000,90000)&&!reserve(100000,90001));
    for(unsigned i=1;i<=256;++i){auto& e=o.entry(i);e.visits=i;e.effort=i*10;}
    for(unsigned i=1;i<=256;++i)check(o.entry(i).visits==i&&o.entry(i).effort==i*10);
    for(unsigned i=1;i<=Observer::MaxTrials;++i)check(o.next()==i);
    o.reset(false);check(!o.on&&!o.baseline&&o.size==0&&o.trials==0&&!o.candidate(true,451,8,2,3,4,100000,10000));
    std::cout<<"H4B: 100000 candidate gates, reserve boundaries, 256 entries and 8192 trial ordinals passed\n";
}
