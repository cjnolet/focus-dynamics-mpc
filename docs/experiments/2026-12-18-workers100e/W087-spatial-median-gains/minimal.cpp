#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <iostream>
#define private public
#include <focus/dynamics.hpp>
#include "baseline_dynamics_for_test.hpp"
#undef private

using Bands = std::array<float,16>;
static Bands sortedMedian(const Bands& raw) {
    Bands result=raw;
    for(std::size_t b=1;b+1<raw.size();++b) {
        std::array<float,3> values{raw[b-1],raw[b],raw[b+1]};
        std::sort(values.begin(),values.end());result[b]=values[1];
    }
    return result;
}
static focus::Parameters controls(int segment) {
    focus::Parameters p;p.threshold=-42.f;p.auto_gain=false;p.speed=1.f;
    p.knee=segment?focus::Knee::Soft:focus::Knee::Hard;
    if(segment>1) {p.priority=12.f;p.tilt=-5.f;p.priority_freq=317.f;p.output=9.f;p.mix=37.f;}
    return p;
}
static baseline_focus::Parameters baselineControls(int segment) {
    const auto p=controls(segment);baseline_focus::Parameters q;
    q.threshold=p.threshold;q.auto_gain=p.auto_gain;q.speed=p.speed;
    q.knee=segment?baseline_focus::Knee::Soft:baseline_focus::Knee::Hard;
    q.priority=p.priority;q.tilt=p.tilt;q.priority_freq=p.priority_freq;
    q.output=p.output;q.mix=p.mix;return q;
}
static float sample(int n,int rate,int channel) {
    return float((n<733?.4:.13)*std::sin(6.2831853071795864769*(channel?2113.:997.)*n/rate)
        +.06*std::sin(6.2831853071795864769*107.*n/rate));
}
int main() {
    std::uint64_t failures=0,ordering=0,uniform=0,invariants=0,staticChecks=0;
    std::uint64_t getterChecks=0,routeChecks=0,changedGainSamples=0,blocks=0,resets=0;
    int onsetCases=0;double maxRouteError=0.;
    const std::array<float,8> values{1e-20f,.001f,.01f,.1f,.5f,.9f,std::nextafter(1.f,0.f),1.f};
    for(float a:values)for(float b:values)for(float c:values) {
        Bands raw{};raw.fill(.5f);raw[7]=a;raw[8]=b;raw[9]=c;
        const auto actual=focus::Dynamics::spatialMedianGains(raw),expected=sortedMedian(raw);
        for(std::size_t j=0;j<16;++j) {failures+=actual[j]!=expected[j];++ordering;}
        failures+=actual.front()!=raw.front()||actual.back()!=raw.back();invariants+=2;
        failures+=actual[8]<std::min({a,b,c})||actual[8]>std::max({a,b,c});++invariants;
    }
    for(float value:values) {
        Bands raw;raw.fill(value);const auto actual=focus::Dynamics::spatialMedianGains(raw);
        for(std::size_t b=0;b<16;++b) {failures+=actual[b]!=value;++uniform;}
    }
    Bands ascending{};for(std::size_t b=0;b<16;++b)ascending[b]=float(b+1)/16.f;
    failures+=focus::Dynamics::spatialMedianGains(ascending)!=ascending;++staticChecks;
    std::reverse(ascending.begin(),ascending.end());
    failures+=focus::Dynamics::spatialMedianGains(ascending)!=ascending;++staticChecks;
    const auto fixed=focus::Dynamics::spatialMedianGains(ascending);
    for(int n=0;n<128;++n) {failures+=focus::Dynamics::spatialMedianGains(ascending)!=fixed;++staticChecks;}
    for(int rate:{8000,44100,48000,88200,96000,192000}) {
        focus::Dynamics d;d.prepare(float(rate));baseline_focus::Dynamics base;base.prepare(float(rate));
        for(int n=0;n<2048;++n) {
            const int segment=n/683;const auto p=controls(segment);
            const std::array<float,2> input{sample(n,rate,0),sample(n,rate,1)};
            float l=input[0],r=input[1],bl=l,br=r;auto shelf=d.shelves;
            d.process(&l,&r,1,p);base.process(&bl,&br,1,baselineControls(segment));
            const auto expected=sortedMedian(d.currentBandGains());
            double wet[2]={input[0],input[1]};
            for(std::size_t edge=0;edge<15;++edge) {
                shelf[edge].setPoleRatio(d.sixthRoot(expected[edge+1]/expected[edge]));
                wet[0]=shelf[edge].process(wet[0],0);wet[1]=shelf[edge].process(wet[1],1);
            }
            wet[0]*=expected.back();wet[1]*=expected.back();
            for(int channel=0;channel<2;++channel) {
                const float reference=float(std::clamp(double(input[channel])+d.blend*(d.gain*wet[channel]-double(input[channel])),-.99,.99));
                const double error=std::abs(double(channel?r:l)-reference);
                maxRouteError=std::max(maxRouteError,error);failures+=error!=0.;++routeChecks;
            }
            for(std::size_t b=0;b<16;++b) {
                failures+=d.currentBandGains()[b]!=base.currentBandGains()[b];
                failures+=d.detectorEnvelopes()[b]!=base.detectorEnvelopes()[b];
                failures+=d.gainReductionDb()[b]!=base.gainReductionDb()[b];getterChecks+=3;
                failures+=!std::isfinite(expected[b])||expected[b]<1e-20f||expected[b]>1.f;++invariants;
                changedGainSamples+=expected[b]!=d.currentBandGains()[b];
            }
            failures+=!std::isfinite(l)||!std::isfinite(r);
        }
        constexpr int length=1536;
        std::array<std::array<float,length>,2> reference{};
        for(int block:{1,37,128}) {
            focus::Dynamics x;x.prepare(float(rate));std::array<std::array<float,length>,2> audio{};
            for(int n=0;n<length;++n)for(int c=0;c<2;++c)audio[c][n]=sample(n,rate,c);
            for(int start=0;start<length;start+=512)for(int n=start;n<start+512;n+=block)
                x.process(audio[0].data()+n,audio[1].data()+n,std::size_t(std::min(block,start+512-n)),controls(start/512));
            if(block==1)reference=audio;else {failures+=audio!=reference;++blocks;}
            if(block==128) {
                x.reset();for(int n=0;n<length;++n)for(int c=0;c<2;++c)audio[c][n]=sample(n,rate,c);
                for(int start=0;start<length;start+=512)for(int n=start;n<start+512;n+=128)
                    x.process(audio[0].data()+n,audio[1].data()+n,128,controls(start/512));
                failures+=audio!=reference;++resets;
            }
        }
        for(bool active:{false,true}) {
            focus::Dynamics x;x.prepare(float(rate));std::array<float,128> l{},r{};
            l[17]=.25f;r[17]=-.125f;focus::Parameters p;
            p.auto_gain=false;p.knee=focus::Knee::Hard;p.threshold=active?-42.f:0.f;
            x.process(l.data(),r.data(),l.size(),p);
            int onset=-1;for(int n=0;n<128;++n)if(l[n]!=0.f||r[n]!=0.f){onset=n;break;}
            failures+=onset!=17||x.latencySamples()!=0||focus::Dynamics::latencyForSampleRate(float(rate))!=0;
            if(!active)for(int n=0;n<128;++n) {failures+=l[n]!=(n==17?.25f:0.f)||r[n]!=(n==17?-.125f:0.f);++uniform;}
            ++onsetCases;
        }
    }
    failures+=changedGainSamples==0;
    std::cout.precision(17);
    std::cout<<"{\"all_pass\":"<<(failures?"false":"true")<<",\"failures\":"<<failures
        <<",\"independent_sorted_order_checks\":"<<ordering<<",\"uniform_exact_checks\":"<<uniform
        <<",\"endpoint_and_domain_checks\":"<<invariants<<",\"static_repeat_checks\":"<<staticChecks
        <<",\"raw_getter_baseline_exact_checks\":"<<getterChecks<<",\"actual_audio_route_checks\":"<<routeChecks
        <<",\"max_route_error\":"<<maxRouteError<<",\"changed_effective_band_samples\":"<<changedGainSamples
        <<",\"bitexact_block_comparisons\":"<<blocks<<",\"bitexact_reset_replays\":"<<resets
        <<",\"neutral_active_onset17_API0_cases\":"<<onsetCases<<"}\n";
    return failures?1:0;
}
