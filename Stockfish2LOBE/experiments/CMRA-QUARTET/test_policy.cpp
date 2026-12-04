#include "lobe_cmra.h"
#include <cassert>
#include <iostream>
int main() {
 using namespace CMRA;
 static_assert(credit_multiplier(500,1200)==288);
 static_assert(credit_multiplier(600,1200)==272);
 static_assert(credit_multiplier(1200,1200)==256);
 static_assert(credit_multiplier(2000,1200)==240);
 static_assert(credit_multiplier(2500,1200)==224);
 static_assert(credit_multiplier(0,0)==256);
 reset();
 for(int i=0;i<8;++i) assert(learn(6,3,true,false,1200)==256);
 assert(learn(6,3,true,false,500)==288);
 assert(learn(6,3,true,true,500)==256); // distinct reference
 static_assert(mirror_pressure(3000,-2400,3000)==556);
 static_assert(mirror_pressure(4000,-8000,3000)==1024);
 static_assert(mirror_pressure(3000,2400,3000)==0);
 static_assert(mirror_pressure(-3000,-2400,3000)==0);
 static_assert(mirror_pressure(3000,-2400,-1)==0);
 static_assert(mirror_cross(1700,556,4,6));
 static_assert(!mirror_cross(1024,556,4,6));
 static_assert(!mirror_cross(1700,556,2,6));
 static_assert(!mirror_cross(1700,556,6,6));
 static_assert(marginal(100,80,4,7));
 static_assert(marginal(100,100,4,7));
 static_assert(marginal(100,36,4,7));
 static_assert(!marginal(100,35,4,7));
 static_assert(!marginal(100,110,4,7));
 static_assert(!marginal(100,80,7,7));
 static_assert(affordable(100000,80000,500,750));
 static_assert(!affordable(100000,85000,500,750));
 static_assert(!affordable(100000,80000,2000,0));
 static_assert(!affordable(100000,80000,500,751));
 static_assert(anchor_signal(5,8,6,7,true,true));
 static_assert(!anchor_signal(8,8,7,7,true,true));
 static_assert(!anchor_signal(5,8,5,7,true,true));
 static_assert(!anchor_signal(5,8,6,7,false,true));
 static_assert(!anchor_signal(5,8,6,7,true,false));
 std::cout<<"CMRA policy arithmetic and reference tests passed\n";
}
