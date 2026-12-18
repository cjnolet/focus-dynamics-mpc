#include <focus/dynamics.hpp>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <vector>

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
std::vector<float> render(int sr,bool irregular,bool reset) {
    focus::Dynamics core;core.prepare(float(sr));
    if(reset) {
        std::array<float,128> l{},r{};l.fill(.3f);r.fill(-.07f);
        core.process(l.data(),r.data(),l.size(),controls(3));core.reset();
    }
    const int span=std::max(1,sr*7/100),total=span*7;
    std::vector<float> result;result.reserve(std::size_t(total)*2);
    std::array<float,512> l{},r{};int at=0,block=0;
    const std::array<int,6> sizes={1,37,129,511,63,256};
    while(at<total) {
        const int section=at/span;
        const int n=std::min({irregular?sizes[block++%6]:128,total-at,(section+1)*span-at});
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
}
int main() {
    int failures=0,partition=0,resets=0,neutral=0,onsets=0;
    long long finiteSamples=0,nonfinite=0;
    for(int sr:{8000,44100,48000,88200,96000,192000}) {
        auto a=render(sr,false,false),b=render(sr,true,false),c=render(sr,false,true);
        bool same=a.size()==b.size()&&std::memcmp(a.data(),b.data(),a.size()*sizeof(float))==0;
        bool reset=a.size()==c.size()&&std::memcmp(a.data(),c.data(),a.size()*sizeof(float))==0;
        ++partition;++resets;failures+=!same;failures+=!reset;
        for(float v:a){++finiteSamples;if(!std::isfinite(v))++nonfinite;}
        focus::Dynamics core;core.prepare(float(sr));focus::Parameters p;
        p.threshold=0;p.output=0;p.auto_gain=false;p.mix=100;p.knee=focus::Knee::Soft;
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
    std::cout<<"{\"all_pass\":"<<(failures?"false":"true")<<",\"failures\":"<<failures
      <<",\"partition_comparisons\":"<<partition<<",\"reset_comparisons\":"<<resets
      <<",\"threshold_zero_exact_cases\":"<<neutral<<",\"onset_API_zero_cases\":"<<onsets
      <<",\"processed_channel_samples\":"<<finiteSamples<<",\"nonfinite_samples\":"<<nonfinite<<"}\n";
    return failures?1:0;
}
