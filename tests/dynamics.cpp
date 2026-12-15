#include <focus/dynamics.hpp>
#include <array>
#include <cmath>
#include <iostream>
int main() {
    focus::Dynamics d;
    d.prepare(48000);
    std::array<float,1024> l{},r{},original{};
    for(std::size_t i=0;i<l.size();++i) l[i]=r[i]=original[i]=.5f*std::sin(float(i)*.13f);
    focus::Parameters p; p.amount=0;
    d.process(l.data(),r.data(),l.size(),p);
    for(std::size_t i=0;i<l.size();++i)
        if(std::abs(l[i]-original[i])>1e-5f || std::abs(r[i]-original[i])>1e-5f) return 1;
    p.amount=1;
    for(int block=0;block<100;++block) {
        l=r=original;
        d.process(l.data(),r.data(),l.size(),p);
        for(std::size_t i=0;i<l.size();++i)
            if(!std::isfinite(l[i]) || std::abs(l[i]-r[i])>1e-6f) return 2;
    }
    p.mix=0; l=r=original;
    d.process(l.data(),r.data(),l.size(),p);
    if(l!=original || r!=original) return 3;
    d.prepare(48000); l.fill(0);r.fill(0);p.mix=1;
    d.process(l.data(),r.data(),l.size(),p);
    for(float x:l) if(x!=0) return 4;
    std::cout<<"DSP smoke tests passed\n";
}
