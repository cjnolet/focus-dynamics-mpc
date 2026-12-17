#include <focus/dynamics.hpp>
#include <algorithm>
#include <array>
#include <cmath>
#include <iostream>
#include <vector>

// Sparse scalar observations from local IDX Live control probes, 2026-12-16.
// These are literal measured transfer ratios, not an expected-value formula
// copied from the implementation. No reference audio or recovered IR is used.
// Source manifest: /tmp/focus-idx-live-controls-20261216/probes/FREEZE.json
// sha256: 5af7d308d2c073674b052fd9948829e9cdce555ad26baa2f9b5483675469b070
// See archive/standard-0.4.2/README.md for the separate Standard test policy.
namespace {
int checks=0,failures=0;
void near(double actual,double observed,double tolerance,const char* label,int rate,int offset) {
    ++checks;
    if(!std::isfinite(actual)||std::abs(actual-observed)>tolerance) {
        ++failures;
        std::cerr<<"FAIL "<<label<<" rate="<<rate<<" offset="<<offset
                 <<" actual="<<actual<<" observed="<<observed<<" tolerance="<<tolerance<<'\n';
    }
}
struct TransferObservation {
    int rate,event;
    bool mixStep;
    std::array<double,3> ratio;
};
constexpr std::array<TransferObservation,4> transfers{{
    {48000,24517,false,{{.5035995011193543,.7925447379664846,2.0217331296586565}}},
    {96000,48997,false,{{.502393880346516,.6517608828811846,1.4597271134132679}}},
    {48000,24517,true, {{1.9942254841184142,1.8701218615828794,1.3421696893739552}}},
    {96000,48997,true, {{1.9947447270971579,1.9305897944244301,1.5835572657188637}}}
}};
constexpr std::array<int,3> offsets{{0,128,1024}};
void transfer(const TransferObservation& observation,int block) {
    focus::Dynamics core;core.prepare(float(observation.rate));
    focus::Parameters p;p.threshold=0;p.knee=focus::Knee::Hard;
    p.auto_gain=false;p.priority_on_off=false;p.output=observation.mixStep?6.f:-6.f;
    const int count=observation.event+offsets.back()+1;
    // Quiet constant probes isolate this neutral, unclipped scalar gain path.
    // They validate measured timing/gain, not the captured dense waveform.
    constexpr float inputL=.02f,inputR=.015f;
    std::vector<float> left(count,inputL),right(count,inputR);
    for(int at=0;at<count;) {
        if(at==observation.event) {
            if(observation.mixStep)p.mix=0;else p.output=9;
        }
        const int next=at<observation.event?observation.event:count;
        const int n=std::min(block,next-at);
        core.process(left.data()+at,right.data()+at,std::size_t(n),p);at+=n;
    }
    for(std::size_t i=0;i<offsets.size();++i) {
        const int at=observation.event+offsets[i];
        near(double(left[at])/inputL,observation.ratio[i],2e-5,
             observation.mixStep?"observed direct Mix response L":"observed direct Output response L",observation.rate,offsets[i]);
        near(double(right[at])/inputR,observation.ratio[i],2e-5,
             observation.mixStep?"observed direct Mix response R":"observed direct Output response R",observation.rate,offsets[i]);
    }
}
struct MakeupObservation {focus::Knee knee;float threshold;double db;};
constexpr std::array<MakeupObservation,4> makeups{{
    {focus::Knee::Hard,-24,3.1475408449977427},
    {focus::Knee::Hard,-42,9.04918016672611},
    {focus::Knee::Soft,-24,5.217392664326219},
    {focus::Knee::Soft,-42,9.56521828758192}
}};
double energy(int rate,const MakeupObservation& observation,bool automatic) {
    focus::Dynamics core;core.prepare(float(rate));
    focus::Parameters p;p.threshold=observation.threshold;p.knee=observation.knee;
    p.auto_gain=automatic;p.output=-18;p.mix=100;p.priority_on_off=false;
    std::array<float,128> left{},right{};
    // Matched silent pre-roll settles the final gain before the common probe.
    for(int at=0;at<rate;) {const int n=std::min(128,rate-at);left.fill(0);right.fill(0);core.process(left.data(),right.data(),n,p);at+=n;}
    double sum=0.;
    for(int at=0;at<rate/2;) {
        const int n=std::min(128,rate/2-at);
        for(int i=0;i<n;++i) {
            const double t=double(at+i)/rate;
            left[i]=float(.004*std::sin(6.283185307179586*997*t));
            right[i]=float(.003*std::sin(6.283185307179586*173*t+.2));
        }
        core.process(left.data(),right.data(),n,p);
        for(int i=0;i<n;++i)if(at+i>=rate/4)sum+=double(left[i])*left[i]+double(right[i])*right[i];
        at+=n;
    }
    return sum;
}
}
int main() {
    // Includes a samplewise callback and two sizes that cross control events.
    // The event remains sample-exact for every partition; no host-block staging.
    for(const auto& observation:transfers)for(int block:{1,37,512})transfer(observation,block);
    for(int rate:{44100,48000,96000})for(const auto& observation:makeups) {
        const double manual=energy(rate,observation,false),automatic=energy(rate,observation,true);
        near(10.*std::log10(automatic/manual),observation.db,1e-4,"observed Auto/Manual makeup",rate,int(observation.threshold));
    }
    std::cout<<checks<<" measured scalar checks, "<<failures<<" failures\n";
    return failures?1:0;
}
