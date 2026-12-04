#include "lobe_calibration.h"
#include <algorithm>
#include <cassert>
#include <limits>
using namespace LobeCalibration;
int main() {
    Memory m;
    assert(m.magnitude(1)==0);
    assert(error(100,-100)==200 && error(-100,100)==200);
    assert(error(5000,-5000)==1024);
    assert(error(std::numeric_limits<int>::min(),std::numeric_limits<int>::max())==1024);
    m.update(1,1024);
    assert(m.res[1]==2048 && m.magnitude(1)==128);
    assert(m.magnitude(1+Size)==128 && m.magnitude(2)==0);
    for (int i=0;i<1000;++i) m.update(1,1024);
    assert(m.res[1]==16377 && m.magnitude(1)==1023);
    for (int i=0;i<1000;++i) m.update(1,0);
    assert(m.res[1]==7 && m.magnitude(1)==0);
    for (int v=0;v<=16384;++v)
        for (int e: {0,1,64,512,1024}) {
            int n=next(v,e);
            assert(n>=0 && n<=16384);
            assert(n>=std::min(v,16*e) && n<=std::max(v,16*e));
        }
    m.clear(); assert(m.res[1]==0);
#ifdef LOBE20_COUNT
    Counters a,b;
    a.observe(0,128); a.observe(100,50);
    a.consume(0,100,50,true); a.consume(1,1,0,false); a.consume(2,100,25,false);
    b.add(a); b.add(a);
    assert(b.updates==4 && b.applied==4 && b.rescued==2 && b.sum_u==400);
    assert(b.n[0]==2 && b.n[1]==2 && b.absolute_error[0]==256 && b.absolute_error[1]==100);
#endif
}
