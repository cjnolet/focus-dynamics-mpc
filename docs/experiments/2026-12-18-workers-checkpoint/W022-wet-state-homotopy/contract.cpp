#include <focus/dynamics.hpp>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstring>
#include <iostream>
#include <memory>
#include <vector>
struct Pair { float l,r; };
std::vector<Pair> input(int rate) {
    std::vector<Pair> x(12000); unsigned seed=0x1245789u;
    for (std::size_t n=31;n<x.size();++n) {
        seed^=seed<<13;seed^=seed>>17;seed^=seed<<5;
        const double v=.16*(2.*double(seed)/4294967295.-1.);
        x[n]={float(v+.09*std::sin(6.283185307179586*731.*double(n)/rate)),float(-.7*v+.07*std::cos(6.283185307179586*1771.*double(n)/rate))};
    }
    return x;
}
std::vector<Pair> run(focus::Dynamics& h, const std::vector<Pair>& x, int block, bool neutral, bool& latency) {
    std::vector<Pair> y(x.size());std::array<float,512> l{},r{};
    for (std::size_t start=0;start<x.size();) {
        const std::size_t event=(start/3000+1)*3000;
        const auto n=std::min({std::size_t(block),x.size()-start,event-start});
        for(std::size_t k=0;k<n;++k){l[k]=x[start+k].l;r[k]=x[start+k].r;}
        focus::Parameters p;p.threshold=neutral?0.f:std::array<float,4>{-44.9f,-20.f,-36.f,-5.f}[start/3000];
        p.auto_gain=false;p.output=0.f;p.mix=100.f;p.speed=std::array<float,4>{1.f,23.7f,400.f,10.f}[start/3000];
        p.knee=(start/3000)%2?focus::Knee::Soft:focus::Knee::Hard;p.priority_on_off=!neutral;
        p.priority=neutral?0.f:std::array<float,4>{-18.f,18.f,7.f,0.f}[start/3000];
        p.tilt=neutral?0.f:std::array<float,4>{12.f,-12.f,-3.f,0.f}[start/3000];
        p.priority_freq=1377.f;p.priority_type=focus::PriorityType::Bell;
        latency&=h.latencySamples()==0;h.process(l.data(),r.data(),n,p);latency&=h.latencySamples()==0;
        for(std::size_t k=0;k<n;++k)y[start+k]={l[k],r[k]};start+=n;
    }
    return y;
}
int main(){bool passed=true;int blocks=0,resets=0,neutrality=0,onsets=0;bool latency=true,finite=true;
    for(int rate:{8000,44100,48000,88200,96000,192000}){
        auto x=input(rate);auto h=std::make_unique<focus::Dynamics>();h->prepare(float(rate));
        auto y=run(*h,x,128,false,latency);
        for(auto p:y)finite&=std::isfinite(p.l)&&std::isfinite(p.r);
        for(int block:{1,37,512}){auto b=std::make_unique<focus::Dynamics>();b->prepare(float(rate));auto z=run(*b,x,block,false,latency);passed&=std::memcmp(y.data(),z.data(),y.size()*sizeof(Pair))==0;++blocks;}
        h->reset();auto reset=run(*h,x,128,false,latency);passed&=std::memcmp(y.data(),reset.data(),y.size()*sizeof(Pair))==0;++resets;
        auto n=std::make_unique<focus::Dynamics>();n->prepare(float(rate));auto z=run(*n,x,128,true,latency);
        passed&=std::memcmp(x.data(),z.data(),x.size()*sizeof(Pair))==0;++neutrality;
        std::size_t onset=x.size();for(std::size_t k=0;k<z.size();++k)if(z[k].l!=0.f||z[k].r!=0.f){onset=k;break;}
        passed&=onset==31;++onsets;
    }
    passed&=latency&&finite;
    std::cout<<"{\"passed\":"<<(passed?"true":"false")<<",\"block_bitexact_rows\":"<<blocks<<",\"reset_bitexact_rows\":"<<resets<<",\"threshold0_exact_neutral_rows\":"<<neutrality<<",\"input_relative_onset_rows\":"<<onsets<<",\"latency_zero\":"<<(latency?"true":"false")<<",\"finite\":"<<(finite?"true":"false")<<"}\n";return passed?0:1;
}
