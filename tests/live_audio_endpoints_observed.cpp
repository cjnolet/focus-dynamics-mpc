#include <focus/dynamics.hpp>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <iostream>

// Sparse literal observations from eight local IDX LIVE Stereo probes,
// 2026-12-16. The constants below are the measured first SIDE output divided
// only by the original .25 SIDE input amplitude. They are not values computed
// from a shelf formula or captured dense audio/IR arrays.
// Development plan SHA256:
// e863f8779a83161fd178f487ffff5e8d5a4aae928ce28d50f57243f985c2f4ed
// Reference RUN SHA256:
// 9d228e51df23d216a05b0d182e151c3747b06c1482ac3eaa19a2b9c8572d9e81
// Independent observation report SHA256:
// 2bdafb5cb1a9ed3f1cac094799b73154dbf8dba12869b7b55c255e824fb3826b
// These are regression anchors for observed endpoint behavior. They do not
// certify a complete waveform match, detector internals or interior spacing.
namespace {
int checks=0,failures=0;
constexpr double tolerance=2e-5;
constexpr float midAmplitude=.125f,sideAmplitude=.25f;
struct Observation {
    int rate;
    float threshold;
    bool nyquist;
    double firstSideOverInput;
};
constexpr std::array<Observation,8> observations{{
    {48000,-24.f,false,.9981420040130615},
    {48000,-36.f,false,.9937503039836884},
    {48000,-24.f,true, .7053172588348389},
    {48000,-36.f,true, .32642896473407745},
    {96000,-24.f,false,.9990706145763397},
    {96000,-36.f,false,.9968699514865875},
    {96000,-24.f,true, .6130343079566956},
    {96000,-36.f,true, .21840553730726242}
}};
void check(bool ok,const char* label,const Observation& observation,int block) {
    ++checks;
    if(!ok) {
        ++failures;
        std::cerr<<"FAIL "<<label<<" rate="<<observation.rate
                 <<" signal="<<(observation.nyquist?"nyquist":"dc")
                 <<" threshold="<<observation.threshold<<" block="<<block<<'\n';
    }
}
struct Result {
    float left=0.f,right=0.f;
    bool prefixSideZero=true,finite=true;
    int sideOnset=-1;
    double normalizedFirstSide() const {
        return .5*(double(left)-double(right))/double(sideAmplitude);
    }
};
Result render(focus::Dynamics& core,const Observation& observation,int block) {
    focus::Parameters p;
    p.bypass=false;p.threshold=observation.threshold;p.auto_gain=false;
    p.output=0.f;p.speed=10.f;p.knee=focus::Knee::Hard;
    p.priority=0.f;p.tilt=0.f;p.mix=100.f;p.priority_freq=1000.f;
    p.priority_type=focus::PriorityType::Bell;p.priority_on_off=false;
    // The original streams begin at sample0 with these constant controls.
    // The first SIDE pulse is at exactly .8s, an even Nyquist phase. Stopping
    // after that original sample cannot affect its causal measured output.
    const int pulse=observation.rate*4/5;
    const int count=pulse+1;
    std::array<float,512> left{},right{};
    Result result;
    for(int at=0;at<count;) {
        const int n=std::min(block,count-at);
        for(int i=0;i<n;++i) {
            const int frame=at+i;
            const float mid=observation.nyquist&&(frame&1)?-midAmplitude:midAmplitude;
            left[std::size_t(i)]=right[std::size_t(i)]=mid;
            if(frame==pulse) {
                left[std::size_t(i)]+=sideAmplitude;
                right[std::size_t(i)]-=sideAmplitude;
            }
        }
        core.process(left.data(),right.data(),std::size_t(n),p);
        for(int i=0;i<n;++i) {
            const int frame=at+i;
            const float l=left[std::size_t(i)],r=right[std::size_t(i)];
            result.finite=result.finite&&std::isfinite(l)&&std::isfinite(r);
            if(frame<pulse&&l!=r)result.prefixSideZero=false;
            if(result.sideOnset<0&&l!=r)result.sideOnset=frame;
            if(frame==pulse){result.left=l;result.right=r;}
        }
        at+=n;
    }
    return result;
}
}
int main() {
    double maximumError=0.;
    for(const auto& observation:observations) {
        Result samplewise;
        for(int block:{1,37,512}) {
            focus::Dynamics core;
            core.prepare(float(observation.rate));
            check(core.latencySamples()==0&&
                  focus::Dynamics::latencyForSampleRate(float(observation.rate))==0,
                  "reported latency is zero",observation,block);
            const Result actual=render(core,observation,block);
            const double error=std::abs(actual.normalizedFirstSide()-observation.firstSideOverInput);
            maximumError=std::max(maximumError,error);
            check(actual.finite&&error<=tolerance,"observed normalized first SIDE",observation,block);
            if(error>tolerance)std::cerr<<"  actual="<<actual.normalizedFirstSide()
                <<" observed="<<observation.firstSideOverInput<<" tolerance="<<tolerance<<'\n';
            check(actual.prefixSideZero&&actual.sideOnset==observation.rate*4/5,
                  "first SIDE starts on the original pulse sample",observation,block);
            if(block==1)samplewise=actual;
            else check(actual.left==samplewise.left&&actual.right==samplewise.right,
                       "first SIDE is bit-exact across callback partitions",observation,block);
            core.reset();
            const Result repeated=render(core,observation,block);
            check(repeated.finite&&repeated.prefixSideZero&&repeated.sideOnset==actual.sideOnset&&
                  repeated.left==actual.left&&repeated.right==actual.right,
                  "reset reproduces the observed first SIDE stream",observation,block);
            std::cout<<"endpoint rate="<<observation.rate<<" signal="<<(observation.nyquist?"nyquist":"dc")
                     <<" threshold="<<observation.threshold<<" block="<<block
                     <<" normalized_error="<<error<<'\n';
        }
    }
    std::cout<<checks<<" endpoint checks, "<<failures<<" failures, maximum_normalized_error="
             <<maximumError<<'\n';
    return failures?1:0;
}
