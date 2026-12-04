#include "lobe20.h"
#include <cassert>
#include <initializer_list>
int main() {
    using namespace Stockfish::Lobe20;
    static_assert(depth_weight(3)==4096 && depth_weight(4)==2731 && depth_weight(7)==2731 && depth_weight(8)==1365);
    static_assert(context_weight(-21846)==1365 && context_weight(-21845)==4096 && context_weight(21845)==4096 && context_weight(21846)==1365);
    for (auto arm : {Arm::PA,Arm::SAFE,Arm::DEPTH,Arm::CONTEXT})
      for (bool p : {false,true}) for (bool a : {false,true})
       for (bool safe : {false,true}) for (int d : {1,3,4,7,8,30})
        for (int h : {-44366,-21846,-21845,0,21845,21846,44366}) {
          const int w=arm==Arm::DEPTH ? depth_weight(d) : arm==Arm::CONTEXT ? context_weight(h) : 4096;
          const int v=bonus(arm,p,a,safe,d,h);
          assert(v==(arm==Arm::SAFE&&!safe?0:w*(int(p)+int(a))));
          assert(v>=0 && v<=8192);
        }
    for (bool p : {false,true}) for (bool n : {false,true}) for (bool tt : {false,true})
      for (int d : {-1,0,1,8}) assert(eligible(p,n,tt,d)==(p&&n&&!tt&&d>0));
}
