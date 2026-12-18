#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <iostream>
#include <memory>
#include <focus/dynamics.hpp>
int main() {
    auto d=std::make_unique<focus::Dynamics>(); d->prepare(48000.f);
    focus::Parameters p; p.threshold=-42.f; p.speed=1.f; p.knee=focus::Knee::Hard;
    std::array<float,128> l{},r{}; double checksum=0.;
    auto begin=std::chrono::steady_clock::now();
    for(int block=0;block<3000;++block) {
        for(int n=0;n<128;++n) {l[n]=float(.15*std::sin(.071*(128*block+n))); r[n]=float(.13*std::cos(.057*(128*block+n)));}
        d->process(l.data(),r.data(),128,p); checksum+=l[0]+r[127];
    }
    double seconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-begin).count();
    std::cout.precision(17);
    std::cout<<"{\"seconds\":"<<seconds<<",\"frames\":384000,\"rate\":48000,\"checksum\":"<<checksum<<"}\n";
}
