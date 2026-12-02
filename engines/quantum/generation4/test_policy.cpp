// Pure arithmetic tests, no engine runs.
#include "lobe_flow_gen4.h"
#include <cassert>
using namespace Stockfish::FlowGen4;
int main() {
    assert(range5(10,-5,20,0,15)==25);
    assert(reflex_percent(10,5,16)==92);
    assert(reflex_percent(9,5,16)==100);
    assert(reflex_percent(10,4,16)==100);
    assert(reflex_percent(10,5,17)==100);
    assert(pulse_percent(8,3,64)==104);
    assert(pulse_percent(8,3,200)==112);
    assert(pulse_percent(7,3,200)==100);
    assert(pulse_percent(8,2,200)==100);
    assert(pulse_percent(8,3,63)==100);
    assert(retry_penalty(2,8,true)==1);
    assert(retry_penalty(1,8,true)==1);
    assert(retry_penalty(2,7,true)==2);
    assert(retry_penalty(2,8,false)==2);
    assert(committee(192,-512,256,false));
    assert(committee(192,256,-1024,false));
    assert(!committee(191,-512,256,false));
    assert(!committee(512,-512,-512,false));
    assert(!committee(512,-512,256,true));
    for (int d=1;d<40;++d) for (int n=1;n<40;++n) {
        assert(relieve(d,n,true,false)==(d<n?d+1:d));
        assert(relieve(d,n,true,true)==d);
        assert(relieve(d,n,false,false)==d);
    }
}
