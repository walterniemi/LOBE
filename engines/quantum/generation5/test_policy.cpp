// Pure arithmetic tests, no engine runs.
#include "lobe_flow_gen5.h"
#include <cassert>
#include <cmath>
using namespace Stockfish::FlowGen5;
int main() {
    assert(resonance(0,80,30,65,40)==100);
    assert(resonance(0,80,0,80,0)==108);
    assert(resonance(0,100,20,21,22)==100);
    assert(resonance(0,0,100,101,100)==100);
    assert(resonance(0,0,0,500,-500)==110);
    assert(conflict(-800,600)==219);
    assert(conflict(800,600)==0);
    assert(conflict(0,-1000)==0);
    assert(conflict(-800,600)==conflict(600,-800));
    assert(equilibrium(192,-800,600,false));
    assert(!equilibrium(736,-1,1,false));
    assert(!equilibrium(736,-800,600,true));
    assert(!equilibrium(736,600,-800,false));
    assert(elastic(12,6,100,4.0)==1.0);
    assert(elastic(12,6,63,20.0)==1.0);
    assert(elastic(12,6,100,10.0)<elastic(12,6,100,20.0));
    assert(elastic(20,6,500,30.0)<=1.1200001);
    assert(elastic(8,3,100,20.0)<elastic(14,3,100,20.0));
    assert(std::abs(diversity(4,1600,640000)-1.0)<1e-12);
    assert(diversity(4,1600,2560000)==0.0);
    assert(entropy_scale(4,4,1600,640000)==1.08);
    assert(entropy_scale(4,1,1600,2560000)==1.0);
    assert(entropy_scale(4,4,400,40000)==1.0);
    for(int d=1;d<40;++d) for(int n=1;n<40;++n) {
        assert(relieve(d,n,true,false)==(d<n?d+1:d));
        assert(relieve(d,n,true,true)==d);
        assert(relieve(d,n,false,false)==d);
    }
}
