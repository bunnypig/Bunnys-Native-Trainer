#include "bunny_pad.h"
#include <cassert>
#include <iostream>
int main() {
    using namespace bunny;
    Pad p;
    assert(!p.step(0,false,0).toggle);
    assert(p.step(combo,false,10).toggle);
    assert(!p.step(combo,true,100).toggle);
    assert(p.step(0,true,120).buttons==0);
    assert(p.step(0x40,true,130).buttons==0x40);
    assert(p.step(0x40,true,479).buttons==0);
    assert(p.step(0x40,true,480).buttons==0x40);
    assert(p.step(0x40,true,569).buttons==0);
    assert(p.step(0x40,true,570).buttons==0x40);
    assert(p.step(0,true,571).buttons==0);
    assert(p.step(4,true,572).buttons==4);
    assert(p.step(4,true,2000).buttons==0);
    assert(p.step(0,true,2001).buttons==0);
    assert(p.step(8,true,2002).buttons==8);
    assert(p.step(0,false,2003).buttons==0);
    assert(p.step(0x80,false,2004).buttons==0);
    assert(p.step(combo,false,2005).toggle);
    assert(p.step(0x100,true,2006).buttons==0);
    assert(p.step(0,true,2007).buttons==0);
    assert(p.step(0x100,true,2008).buttons==0x100);
    Pad initial;
    assert(!initial.step(combo,false,0).toggle);
    assert(!initial.step(combo,false,1).toggle);
    initial.step(0,false,2);assert(initial.step(combo,false,3).toggle);
    std::cout << "Controller state tests: 22 assertions passed\n";
}
