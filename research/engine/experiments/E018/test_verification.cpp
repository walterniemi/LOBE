#include "lobe_verification.h"
#include <cassert>
#include <iostream>
using Stockfish::LobeVerification::State;
int main() {
    State s;
    s.observe(1,2,true); assert(!s.take(1,4,3,4,10000,100000));
    s.enabled=true;
    s.observe(1,2,true); s.observe(1,3,true); s.observe(2,4,true);
    assert(!s.take(1,4,3,4,10000,100000));
    assert(!s.take(2,5,3,4,10000,100000));
    assert(!s.take(1,5,4,4,10000,100000));
    assert(!s.take(1,5,3,4,95000,100000));
    assert(!s.take(1,5,3,4,10000,49999));
    assert(s.take(1,5,3,4,10000,100000));
    assert(!s.take(1,5,3,4,10000,100000));
    State t; t.enabled=true;
    t.observe(1,2,true); t.observe(1,3,false); t.observe(2,4,true);
    assert(!t.take(1,5,3,4,10000,100000));
    t={}; t.enabled=true;
    t.observe(1,2,true); t.observe(1,3,true); t.observe(2,4,true);
    t.observe(2,5,true); assert(!t.take(1,6,3,4,10000,100000));
    std::cout << "E018 policy tests passed\n";
}
