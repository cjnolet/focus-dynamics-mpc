#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstring>
#include <iostream>
#include <memory>
#include <vector>
#include <focus/dynamics.hpp>

std::vector<float> run(float rate,int block,bool resetCheck,bool& pass) {
    auto d=std::make_unique<focus::Dynamics>(); d->prepare(rate);
    auto once=[&]() {
        std::vector<float> l(16384),r(16384),result(32768);
        for(int n=0;n<16384;++n) {l[n]=float(.12*std::sin(.071*n)+.03*std::cos(.003*n)); r[n]=float(.09*std::sin(.059*n)-.03*std::cos(.009*n));}
        const int bounds[]={0,701,3091,8129,16384};
        for(int k=0;k<4;++k) {
            focus::Parameters p; p.threshold=-42.f+4.f*k; p.output=float(k); p.auto_gain=k&1;
            p.speed=k==0?1.f:(k==1?10.37f:(k==2?40.f:400.f)); p.knee=k&1?focus::Knee::Hard:focus::Knee::Soft;
            p.priority=float(k)-2.f; p.tilt=2.f-k;
            for(int n=bounds[k];n<bounds[k+1];n+=block) d->process(l.data()+n,r.data()+n,std::min(block,bounds[k+1]-n),p);
        }
        for(int n=0;n<16384;++n) {result[2*n]=l[n]; result[2*n+1]=r[n]; pass=pass&&std::isfinite(l[n])&&std::isfinite(r[n]);}
        return result;
    };
    auto out=once(); if(resetCheck) {d->reset(); pass=pass&&(out==once());} return out;
}
int main() {
    bool pass=true; int comparisons=0,resets=0;
    for(float rate:{8000.f,44100.f,48000.f,88200.f,96000.f,192000.f}) {
        auto base=run(rate,1,true,pass); ++resets;
        for(int block:{37,128,512}) {pass=pass&&(base==run(rate,block,true,pass)); ++comparisons; ++resets;}
    }
    std::cout<<"{\"complete\":true,\"all_pass\":"<<(pass?"true":"false")<<",\"block_comparisons\":"<<comparisons<<",\"reset_replays\":"<<resets<<"}\n";
    return pass?0:1;
}
