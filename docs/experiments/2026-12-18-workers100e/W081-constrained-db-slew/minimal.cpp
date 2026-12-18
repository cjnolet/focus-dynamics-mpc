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

int main() {
    std::uint64_t failures=0,slopeChecks=0,closedChecks=0,snapChecks=0,domainChecks=0;
    double maxSlopeError=0.,maxClosedScaledError=0.;
    int neutralOnsets=0,activeOnsets=0,firstEventChanges=0;
    std::cout.precision(17);
    std::cout<<"{\"step_cases\":[";
    bool first=true;
    for(int rate:{8000,44100,48000,88200,96000,192000}) {
        focus::Dynamics d;d.prepare(float(rate));
        // Algebraically independent coefficient oracle, same physical units.
        const double oracle=1./(double(rate)/double(TEST_DBPS));
        const double eps=std::numeric_limits<double>::epsilon();
        failures+=std::abs(d.curveDbStep-oracle)>8.*eps*std::max(1.,oracle);
        failures+=!std::isfinite(d.curveDbStep)||d.curveDbStep<=0.;
        focus::Parameters p;p.threshold=-30.f;p.auto_gain=false;p.priority=7.f;
        p.tilt=-2.f;p.priority_freq=710.f;p.knee=focus::Knee::Hard;
        float l=0.f,r=0.f;d.process(&l,&r,0,p);failures+=d.curveValid;
        d.process(&l,&r,1,p);
        for(std::size_t b=0;b<16;++b) {
            failures+=d.curveAmplitude[b]!=d.curveTarget[b]||d.curveCurrentDb[b]!=d.curveTargetDb[b];
            failures+=d.curveTargetDb[b]!=20.*std::log10(double(d.curveTarget[b]));++snapChecks;
        }
        for(float newPriority:{-13.f,-12.7f,18.f}) {
            const auto start=d.curveCurrentDb;
            p.priority=newPriority;
            int firstChange=-1,lastSettled=-1;
            for(int n=1;n<=int(std::ceil(64.*rate/double(TEST_DBPS)))+4;++n) {
                const auto before=d.curveCurrentDb;
                l=r=0.f;d.process(&l,&r,1,p);
                bool changed=false,allSettled=true;
                for(std::size_t b=0;b<16;++b) {
                    const double target=d.curveTargetDb[b],delta=target-before[b];
                    const double moved=d.curveCurrentDb[b]-before[b];
                    const double expectedMove=std::copysign(std::min(std::abs(delta),d.curveDbStep),delta);
                    const double slopeError=std::abs(moved-expectedMove);
                    maxSlopeError=std::max(maxSlopeError,slopeError);
                    failures+=slopeError>16.*eps*std::max({1.,std::abs(before[b]),std::abs(target)});++slopeChecks;
                    const double distance=target-start[b];
                    const double closed=start[b]+std::copysign(std::min(std::abs(distance),double(n)*oracle),distance);
                    const double scale=std::max({1.,std::abs(start[b]),std::abs(target),double(n)*oracle});
                    const double error=std::abs(d.curveCurrentDb[b]-closed)/scale;
                    maxClosedScaledError=std::max(maxClosedScaledError,error);
                    failures+=error>32.*eps*double(n+1);++closedChecks;
                    failures+=d.curveCurrentDb[b]<std::min(start[b],target)-1e-12||d.curveCurrentDb[b]>std::max(start[b],target)+1e-12;
                    if(d.curveCurrentDb[b]==target)failures+=d.curveAmplitude[b]!=d.curveTarget[b];
                    else failures+=d.curveAmplitude[b]!=d.amplitudeFromDb(float(d.curveCurrentDb[b]));
                    failures+=!std::isfinite(d.curveAmplitude[b])||d.curveAmplitude[b]<=0.f;
                    if(n>=int(std::ceil(std::abs(distance)/oracle))+3)failures+=d.curveCurrentDb[b]!=target;
                    domainChecks+=4;
                    changed=changed||d.curveCurrentDb[b]!=start[b];
                    allSettled=allSettled&&d.curveCurrentDb[b]==target;
                }
                if(changed&&firstChange<0)firstChange=n-1;
                if(allSettled&&lastSettled<0)lastSettled=n-1;
            }
            failures+=firstChange!=0||lastSettled<0;++firstEventChanges;
            if(!first)std::cout<<",";first=false;
            std::cout<<"{\"rate\":"<<rate<<",\"new_priority\":"<<newPriority<<",\"first_state_change_sample\":"<<firstChange<<",\"all_bands_settled_sample\":"<<lastSettled<<"}";
        }
        d.reset();failures+=d.curveValid;
        for(std::size_t b=0;b<16;++b)failures+=d.curveAmplitude[b]!=1.f||d.curveTarget[b]!=1.f||d.curveCurrentDb[b]!=0.||d.curveTargetDb[b]!=0.;
        for(auto type:{focus::PriorityType::Bell,focus::PriorityType::LowShelf,focus::PriorityType::HighShelf})
        for(float hz:{20.f,1000.f,20000.f})for(float priority:{-18.f,0.f,18.f})for(float tilt:{-12.f,0.f,12.f})for(bool enabled:{false,true}) {
            p.priority_type=type;p.priority_freq=hz;p.priority=priority;p.tilt=tilt;p.priority_on_off=enabled;
            l=r=0.f;d.process(&l,&r,1,p);
            for(std::size_t b=0;b<16;++b) {
                failures+=!std::isfinite(d.curveTarget[b])||d.curveTarget[b]<1e-6f||d.curveTarget[b]>1000.f;
                failures+=!std::isfinite(d.curveTargetDb[b])||!std::isfinite(d.curveCurrentDb[b]);
                failures+=!std::isfinite(d.curveAmplitude[b])||d.curveAmplitude[b]<1e-6f||d.curveAmplitude[b]>1000.f;
                domainChecks+=3;
            }
        }
        focus::Parameters neutral;neutral.threshold=0.f;neutral.auto_gain=false;neutral.knee=focus::Knee::Hard;
        std::array<float,128> a{},b{};a[17]=.25f;b[17]=-.125f;
        d.reset();d.process(a.data(),b.data(),a.size(),neutral);
        for(int n=0;n<128;++n)failures+=a[n]!=(n==17?.25f:0.f)||b[n]!=(n==17?-.125f:0.f);
        failures+=d.latencySamples()!=0;++neutralOnsets;
        d.reset();a={};b={};a[17]=.25f;b[17]=-.125f;
        d.process(a.data(),b.data(),a.size(),p);
        int onset=-1;for(int n=0;n<128;++n)if(a[n]!=0.f||b[n]!=0.f){onset=n;break;}
        failures+=onset!=17||d.latencySamples()!=0;++activeOnsets;
    }
    std::cout<<"],\"all_pass\":"<<(failures?"false":"true")<<",\"failures\":"<<failures
      <<",\"slope_checks\":"<<slopeChecks<<",\"max_slope_absolute_error\":"<<maxSlopeError
      <<",\"closed_form_checks\":"<<closedChecks<<",\"max_closed_form_scaled_error\":"<<maxClosedScaledError
      <<",\"exact_first_target_snap_checks\":"<<snapChecks<<",\"domain_checks\":"<<domainChecks
      <<",\"event_sample_update_cases\":"<<firstEventChanges<<",\"neutral_impulse_API0_cases\":"<<neutralOnsets
      <<",\"active_impulse_API0_cases\":"<<activeOnsets<<"}\n";
    return failures?1:0;
}
