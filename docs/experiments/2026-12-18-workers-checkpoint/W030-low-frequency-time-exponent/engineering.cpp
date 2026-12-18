#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <iostream>
#include <vector>
#define private public
#include <focus/dynamics.hpp>
#undef private
#include "selected_beta.hpp"
constexpr double selectedAlpha=1.;

namespace {
focus::Parameters controls(int section) {
    focus::Parameters p;
    const std::array<float,7> thresholds={-24.f,0.f,-48.f,-.1f,-33.7f,0.f,-12.4f};
    const std::array<float,5> speeds={1.f,400.f,37.f,1.371f,23.7f};
    p.threshold=thresholds[section%7];p.speed=speeds[section%5];
    p.knee=section%2?focus::Knee::Hard:focus::Knee::Soft;
    p.auto_gain=section%3==0;p.output=section%2?18.f:-15.f;
    p.mix=section%3==0?47.f:100.f;p.priority=float((section%5)-2)*6.f;
    p.priority_type=static_cast<focus::PriorityType>(section%3);
    p.priority_freq=section%2?1700.f:83.f;p.tilt=section%2?4.f:-5.f;
    p.priority_on_off=section%4!=0;p.bypass=section%6==4;
    return p;
}
std::vector<float> render(int sr,int partition,bool reset) {
    focus::Dynamics core;core.prepare(float(sr));
    if(reset) {
        std::array<float,128> l{},r{};l.fill(.3f);r.fill(-.07f);
        core.process(l.data(),r.data(),l.size(),controls(3));core.reset();
    }
    const int span=std::max(1,sr*3/100),total=span*7;
    std::vector<float> result;result.reserve(std::size_t(total)*2);
    std::array<float,512> l{},r{};int at=0,block=0;
    const std::array<int,6> sizes={1,37,129,511,63,256};
    while(at<total) {
        const int section=at/span;
        const int request=partition==0?128:(partition==1?1:(partition==2?37:sizes[block++%6]));
        const int n=std::min({request,total-at,(section+1)*span-at});
        for(int i=0;i<n;++i) {
            const double t=double(at+i)/sr;
            l[i]=float(.47*std::sin(6.283185307179586*107*t+.23)+.11*std::sin(6.283185307179586*3167*t));
            r[i]=float(.39*std::sin(6.283185307179586*173*t+.61)-.09*std::sin(6.283185307179586*1411*t));
        }
        core.process(l.data(),r.data(),std::size_t(n),controls(section));
        for(int i=0;i<n;++i){result.push_back(l[i]);result.push_back(r[i]);}
        at+=n;
    }
    return result;
}
bool same(float a,float b) {return std::memcmp(&a,&b,sizeof(float))==0;}
}

int main() {
    long long failures=0,tables=0,domains=0,steps=0,finiteSamples=0,nonfinite=0;
    int partitions=0,resets=0,neutral=0,onsets=0;long long ratioChecks=0;double maxRatioError=0.;
    double maxStepError=0.;
    const std::array<float,10> speeds={1.f,1.25f,1.5f,2.5f,3.501f,10.25f,24.999996185302734f,37.125f,399.75f,400.f};
    for(int sr:{8000,44100,48000,88200,96000,192000}) {
        focus::Dynamics core;core.prepare(float(sr));
        for(std::size_t b=0;b<16;++b) {
            float previousAttack=1.f,previousRelease=1.f;
            const float expectedFactor=selectedBeta==.5?std::max(1.f,std::sqrt(500.f/core.frequency[b])):std::max(1.f,float(std::pow(500.f/core.frequency[b],selectedBeta)));
            failures+=core.timeFactor[b]!=expectedFactor;
            for(std::size_t k=0;k<400;++k) {
                const double ms=double(k+1);
                const float attack=selectedAlpha==1.?
                    float(1.-std::exp(-1./(double(sr)*ms*.001*double(core.timeFactor[b])))):
                    float(1.-std::exp(-1./(double(sr)*ms*.001*double(core.timeFactor[b])*selectedAlpha)));
                const float release=selectedAlpha==1.?
                    float(1.-std::exp(-1./(double(sr)*std::max(10.,2.*ms)*.001*double(core.timeFactor[b])))):
                    float(1.-std::exp(-1./(double(sr)*std::max(10.,2.*ms)*.001*double(core.timeFactor[b])*selectedAlpha)));
                failures+=!same(attack,core.attackTable[b][k]);
                failures+=!same(release,core.releaseTable[b][k]);tables+=2;
                failures+=!(attack>0.f&&attack<1.f&&release>0.f&&release<1.f);
                failures+=attack>previousAttack||release>previousRelease;domains+=2;
                previousAttack=attack;previousRelease=release;
                const double attackTau=ms*double(core.timeFactor[b])*selectedAlpha;
                const double releaseTau=std::max(10.,2.*ms)*double(core.timeFactor[b])*selectedAlpha;
                const double ratioError=std::abs(releaseTau/attackTau-std::max(10.,2.*ms)/ms);
                maxRatioError=std::max(maxRatioError,ratioError);failures+=ratioError>2e-14;++ratioChecks;
            }
        }
        for(float speed:speeds) {
            core.setDesiredSpeed(speed);
            const float at=speed-1.f,t=at-float(std::size_t(at));
            const auto index=std::size_t(at),next=std::min(std::size_t(399),index+1);
            for(std::size_t b=0;b<16;++b) {
                const float attack=core.attackTable[b][index]+t*(core.attackTable[b][next]-core.attackTable[b][index]);
                const float release=core.releaseTable[b][index]+t*(core.releaseTable[b][next]-core.releaseTable[b][index]);
                failures+=!same(attack,core.attackCoeff[b])||!same(release,core.releaseCoeff[b]);
                for(double c:{double(attack),double(release)}) {
                    double state=.125;const double target=.875;
                    for(int n=1;n<=1024;++n) {
                        state+=(target-state)*c;
                        const double exact=target+(.125-target)*std::pow(1.-c,n);
                        const double error=std::abs(state-exact);
                        maxStepError=std::max(error,maxStepError);failures+=error>2e-12;
                        failures+=!(state>=.125&&state<=.875&&std::isfinite(state));++steps;
                    }
                    state=.875;
                    for(int n=1;n<=1024;++n) {
                        state+=(.125-state)*c;
                        const double exact=.125+(.875-.125)*std::pow(1.-c,n);
                        const double error=std::abs(state-exact);
                        maxStepError=std::max(error,maxStepError);failures+=error>2e-12;
                        failures+=!(state>=.125&&state<=.875&&std::isfinite(state));++steps;
                    }
                }
            }
        }
        const auto a=render(sr,0,false);
        for(int partition:{1,2,3}) {
            const auto b=render(sr,partition,false);++partitions;
            failures+=a.size()!=b.size()||std::memcmp(a.data(),b.data(),a.size()*sizeof(float))!=0;
        }
        const auto reset=render(sr,0,true);++resets;
        failures+=a.size()!=reset.size()||std::memcmp(a.data(),reset.data(),a.size()*sizeof(float))!=0;
        for(float v:a){++finiteSamples;if(!std::isfinite(v))++nonfinite;}
        core.reset();focus::Parameters p;p.threshold=0;p.output=0;p.auto_gain=false;p.mix=100;p.knee=focus::Knee::Soft;
        std::array<float,128> l{},r{};l.fill(.25f);r.fill(-.125f);
        core.process(l.data(),r.data(),l.size(),p);
        bool exact=true;for(int i=0;i<128;++i)exact=exact&&l[i]==.25f&&r[i]==-.125f;
        ++neutral;failures+=!exact;
        core.reset();l.fill(0);r.fill(0);l[17]=r[17]=.25f;
        core.process(l.data(),r.data(),l.size(),p);
        int first=-1;for(int i=0;i<128;++i)if(l[i]!=0.f&&first<0)first=i;
        ++onsets;failures+=first!=17||core.latencySamples()!=0;
    }
    failures+=nonfinite!=0;
    std::cout.precision(17);
    std::cout<<"{\"all_pass\":"<<(failures?"false":"true")<<",\"failures\":"<<failures
      <<",\"table_bitexact_checks\":"<<tables<<",\"coefficient_domain_checks\":"<<domains
      <<",\"closed_form_step_samples\":"<<steps<<",\"max_closed_form_error\":"<<maxStepError
      <<",\"partition_comparisons\":"<<partitions<<",\"reset_comparisons\":"<<resets
      <<",\"threshold_zero_exact_cases\":"<<neutral<<",\"onset_API_zero_cases\":"<<onsets
      <<",\"physical_tau_ratio_checks\":"<<ratioChecks<<",\"max_physical_tau_ratio_error\":"<<maxRatioError
      <<",\"processed_channel_samples\":"<<finiteSamples<<",\"nonfinite_samples\":"<<nonfinite<<"}\n";
    return failures?1:0;
}
