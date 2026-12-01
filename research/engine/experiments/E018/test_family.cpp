#include "family_policy.h"
#include <cassert>
#include <iostream>
using Stockfish::LobeVerification::State;
State armed(int mode) {
    State s; s.enabled=true; s.mode=mode;
    s.observe(1,2,true);s.observe(1,3,true);s.observe(2,4,true);
    assert(s.arms==1);return s;
}
int main() {
    auto s=armed(1);assert(s.take(1,5,4,8,10000,100000)==1);
    assert(!s.take(1,5,4,8,10000,100000));
    s=armed(1);s.observe(2,5,true);assert(s.expired==1);
    assert(!s.take(1,6,4,8,10000,100000));
    s=armed(2);s.observe(2,5,true);
    assert(s.take(1,6,4,8,10000,100000)==1);
    s=armed(2);s.observe(1,5,true);assert(s.recovered==1);
    assert(!s.take(1,6,4,8,10000,100000));
    s=armed(2);s.observe(2,5,true);s.observe(2,6,true);
    assert(s.expired==1 && !s.take(1,7,4,8,10000,100000));
    s=armed(2);s.observe(2,5,false);assert(s.invalidated==1);
    s=armed(3);assert(s.take(1,5,4,8,10000,100000)==2);
    s=armed(3);assert(s.take(1,5,5,8,10000,100000)==1);
    s=armed(3);assert(!s.take(1,5,8,8,10000,100000));
    assert(s.unreduced==1);
    assert(!s.take(1,5,4,8,95000,100000));assert(s.budgetRejected==1);
    s={};s.enabled=true;s.mode=4;
    assert(!s.take(7,4,4,8,10000,100000));
    assert(s.take(7,5,4,8,10000,100000)==1);
    std::cout<<"E018 family policy tests passed\n";
}
