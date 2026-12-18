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
#undef private

std::array<float,16> rawOracle(focus::Dynamics& d,const focus::Parameters& p) {
    std::array<float,16> a{};
    for(std::size_t b=0;b<a.size();++b) {
        if(p.priority_type==focus::PriorityType::Bell) {
            const float oct=d.fastLog2(d.frequency[b]/std::clamp(p.priority_freq,20.f,20000.f));
            a[b]=p.priority_on_off?std::clamp(p.priority,-18.f,18.f)*d.bellWeight(oct-(-0.618470812487771f))*(0.9741608787921046f):0.f;
        } else {
            const float priority=p.priority_on_off?std::clamp(p.priority,-18.f,18.f):0.f;
            const float amplitude=d.power10(priority/40.f);
            const float center=std::clamp(p.priority_freq,20.f,20000.f)*0.7071067811865475f;
            const float ratio=d.frequency[b]/center,ratio2=ratio*ratio;
            const float num=(amplitude-ratio2)*(amplitude-ratio2)+amplitude*ratio2;
            const float den=(1.f-amplitude*ratio2)*(1.f-amplitude*ratio2)+amplitude*ratio2;
            a[b]=priority*.5f+10.f*d.log10Approx(num/den);
            if(p.priority_type==focus::PriorityType::HighShelf)a[b]=priority-a[b];
        }
    }
    return a;
}
std::array<float,16> normalizeOracle(focus::Dynamics& d,const focus::Parameters& p) {
    float combined=0.f,tiltRef=0.f,tiltEnergy=0.f;
    std::array<float,16> c{};
    const float factor=p.priority_type==focus::PriorityType::Bell?22.235610575870407f:20.f;
    for(std::size_t b=0;b<c.size();++b) {
        const float oct=d.fastLog2(d.frequency[b]/1000.f);
        const float v=std::clamp(p.tilt,-12.f,12.f)*std::clamp((oct-(0.0f))*(0.2274437799520002f),-1.f,1.f);
        tiltEnergy+=d.power10(v/10.f);
        c[b]=float(d.rawPriorityCurrent[b])+v;
        combined+=d.power10(c[b]/factor);tiltRef+=d.power10(v/factor);
    }
    const float normalize=factor*d.log10Approx(combined/std::max(tiltRef,1e-15f))+(0.45191603584026113f)*10.f*d.log10Approx(tiltEnergy/float(c.size()));
    for(auto& v:c)v=d.amplitudeFromDb(v-normalize);
    return c;
}
int main() {
    std::uint64_t failures=0,slopeChecks=0,closedChecks=0,rawChecks=0,normalizationChecks=0,domainChecks=0,discreteChecks=0,endpointChecks=0;
    double maxSlope=0.,maxClosed=0.;int firstChanges=0,neutralOnsets=0,activeOnsets=0;
    std::cout.precision(17);std::cout<<"{\"steps\":[";bool comma=false;
    for(int rate:{8000,44100,48000,88200,96000,192000}) {
        focus::Dynamics d;d.prepare(float(rate));const double oracle=1./(double(rate)/TEST_DBPS);
        failures+=std::abs(d.rawPriorityStep-oracle)>8*std::numeric_limits<double>::epsilon()*std::max(1.,oracle)||!std::isfinite(d.rawPriorityStep)||d.rawPriorityStep<=0.;
        focus::Parameters p;p.threshold=-30.f;p.auto_gain=false;p.priority=7.f;p.tilt=-2.f;p.priority_freq=710.f;p.knee=focus::Knee::Hard;
        float l=0.f,r=0.f;d.process(&l,&r,0,p);failures+=d.curveValid||d.rawPriorityRamping;
        d.process(&l,&r,1,p);const auto firstRaw=rawOracle(d,p);
        for(std::size_t b=0;b<16;++b){failures+=d.rawPriorityTarget[b]!=firstRaw[b]||d.rawPriorityCurrent[b]!=double(firstRaw[b])||d.curveAmplitude[b]!=d.curveEndpoint[b];++rawChecks;}
        for(float target:{-13.f,-12.7f,18.f}) {
            const auto start=d.rawPriorityCurrent;p.priority=target;int first=-1,settled=-1;
            for(int n=1;n<=32768;++n) {
                const auto before=d.rawPriorityCurrent;l=r=0.f;d.process(&l,&r,1,p);
                const auto raw=rawOracle(d,p);const auto expectedCurve=normalizeOracle(d,p);bool changed=false,all=true;
                for(std::size_t b=0;b<16;++b) {
                    failures+=d.rawPriorityTarget[b]!=raw[b];++rawChecks;
                    const double t=double(raw[b]),delta=t-before[b],moved=d.rawPriorityCurrent[b]-before[b];
                    const double expected=std::copysign(std::min(std::abs(delta),oracle),delta);
                    const double slope=std::abs(moved-expected);maxSlope=std::max(maxSlope,slope);failures+=slope>16*std::numeric_limits<double>::epsilon()*std::max({1.,std::abs(before[b]),std::abs(t)});++slopeChecks;
                    const double distance=t-start[b],closed=start[b]+std::copysign(std::min(std::abs(distance),double(n)*oracle),distance);
                    const double error=std::abs(d.rawPriorityCurrent[b]-closed)/std::max({1.,std::abs(start[b]),std::abs(t)});
                    maxClosed=std::max(maxClosed,error);failures+=std::abs(d.rawPriorityCurrent[b]-closed)>32*std::numeric_limits<double>::epsilon()*(n+1)*std::max({1.,std::abs(start[b]),std::abs(t),double(n)*oracle});++closedChecks;
                    failures+=d.rawPriorityCurrent[b]<std::min(start[b],t)-1e-12||d.rawPriorityCurrent[b]>std::max(start[b],t)+1e-12;
                    failures+=d.curveAmplitude[b]!=expectedCurve[b];++normalizationChecks;
                    if(n>=int(std::ceil(std::abs(distance)/oracle))+2)failures+=d.rawPriorityCurrent[b]!=t;
                    failures+=!std::isfinite(d.curveAmplitude[b])||d.curveAmplitude[b]<1e-6f||d.curveAmplitude[b]>1000.f;++domainChecks;
                    changed=changed||d.rawPriorityCurrent[b]!=start[b];all=all&&d.rawPriorityCurrent[b]==t;
                    if(!d.rawPriorityRamping){failures+=d.curveAmplitude[b]!=d.curveEndpoint[b];++endpointChecks;}
                }
                if(changed&&first<0)first=n-1;if(all&&settled<0)settled=n-1;
                if(settled>=0 && n>=settled+3)break;
            }
            failures+=first!=0||settled<0;++firstChanges;
            if(comma)std::cout<<",";comma=true;
            std::cout<<"{\"rate\":"<<rate<<",\"priority\":"<<target<<",\"first_change_sample\":"<<first<<",\"settled_sample\":"<<settled<<"}";
        }
        // Mid-ramp retarget and instantaneous Tilt use the same global law.
        p.priority=-18.f;d.process(&l,&r,1,p);const auto before=d.rawPriorityCurrent;
        p.priority=10.f;p.priority_freq=5700.f;p.tilt=4.f;d.process(&l,&r,1,p);
        const auto expected=normalizeOracle(d,p);
        for(std::size_t b=0;b<16;++b) {
            const double delta=double(d.rawPriorityTarget[b])-before[b];
            failures+=std::abs((d.rawPriorityCurrent[b]-before[b])-std::copysign(std::min(std::abs(delta),oracle),delta))>16*std::numeric_limits<double>::epsilon()*std::max({1.,std::abs(before[b]),std::abs(double(d.rawPriorityTarget[b]))});
            failures+=d.curveAmplitude[b]!=expected[b];++normalizationChecks;
        }
        // Shape and enable are immediate snaps even during travel.
        for(auto type:{focus::PriorityType::LowShelf,focus::PriorityType::HighShelf,focus::PriorityType::Bell})
        for(bool enable:{false,true}) {
            p.priority_type=type;p.priority_on_off=enable;d.process(&l,&r,1,p);
            const auto raw=rawOracle(d,p);failures+=d.rawPriorityRamping;
            for(std::size_t b=0;b<16;++b){failures+=d.rawPriorityCurrent[b]!=double(raw[b])||d.rawPriorityTarget[b]!=raw[b]||d.curveAmplitude[b]!=d.curveEndpoint[b];++discreteChecks;}
        }
        d.reset();failures+=d.curveValid||d.rawPriorityRamping;
        for(std::size_t b=0;b<16;++b)failures+=d.rawPriorityCurrent[b]!=0.||d.rawPriorityTarget[b]!=0.f||d.rawTilt[b]!=0.f||d.curveAmplitude[b]!=1.f||d.curveEndpoint[b]!=1.f;
        for(auto type:{focus::PriorityType::Bell,focus::PriorityType::LowShelf,focus::PriorityType::HighShelf})
        for(float hz:{20.f,1000.f,20000.f})for(float priority:{-18.f,0.f,18.f})for(float tilt:{-12.f,0.f,12.f})for(bool enabled:{false,true}) {
            p.priority_type=type;p.priority_freq=hz;p.priority=priority;p.tilt=tilt;p.priority_on_off=enabled;d.process(&l,&r,1,p);
            for(std::size_t b=0;b<16;++b){failures+=!std::isfinite(d.rawPriorityCurrent[b])||!std::isfinite(d.rawPriorityTarget[b])||!std::isfinite(d.curveAmplitude[b])||d.curveAmplitude[b]<1e-6f||d.curveAmplitude[b]>1000.f;++domainChecks;}
        }
        focus::Parameters neutral;neutral.threshold=0.f;neutral.auto_gain=false;neutral.knee=focus::Knee::Hard;
        std::array<float,128>a{},b{};a[17]=.25f;b[17]=-.125f;d.reset();d.process(a.data(),b.data(),a.size(),neutral);
        for(int n=0;n<128;++n)failures+=a[n]!=(n==17?.25f:0.f)||b[n]!=(n==17?-.125f:0.f);
        failures+=d.latencySamples()!=0;++neutralOnsets;
        d.reset();a={};b={};a[17]=.25f;b[17]=-.125f;d.process(a.data(),b.data(),a.size(),p);
        int onset=-1;for(int n=0;n<128;++n)if(a[n]!=0.f||b[n]!=0.f){onset=n;break;}
        failures+=onset!=17||d.latencySamples()!=0;++activeOnsets;
    }
    std::cout<<"],\"all_pass\":"<<(failures?"false":"true")<<",\"failures\":"<<failures<<",\"slope_checks\":"<<slopeChecks<<",\"max_slope_error\":"<<maxSlope
      <<",\"closed_checks\":"<<closedChecks<<",\"max_closed_scaled_error\":"<<maxClosed<<",\"raw_target_checks\":"<<rawChecks<<",\"normalization_checks\":"<<normalizationChecks
      <<",\"domain_checks\":"<<domainChecks<<",\"discrete_snap_checks\":"<<discreteChecks<<",\"exact_endpoint_checks\":"<<endpointChecks<<",\"event_sample0_cases\":"<<firstChanges
      <<",\"neutral_impulse_API0\":"<<neutralOnsets<<",\"active_impulse_API0\":"<<activeOnsets<<"}\n";
    return failures?1:0;
}
