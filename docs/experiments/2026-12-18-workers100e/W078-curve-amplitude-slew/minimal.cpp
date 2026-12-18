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
    std::uint64_t failures=0,snap=0,reset=0,domain=0,closed=0,rateBound=0;
    std::uint64_t exactEndpoints=0,noOvershoot=0,negative=0,retargets=0;
    double maxClosedBudgetFraction=0.,maxRateStepError=0.;
    std::cout.precision(17);
    std::cout<<"{\"steps\":[";
    bool first=true;
    for(int rate:{8000,44100,48000,88200,96000,192000}) {
        focus::Dynamics d;d.prepare(float(rate));
        failures+=!(d.curveAmplitudeStep>0.&&std::isfinite(d.curveAmplitudeStep));
        for(int scenario=0;scenario<3;++scenario) {
            d.reset();
            focus::Parameters p;p.threshold=-22.1f;p.auto_gain=false;
            p.knee=focus::Knee::Hard;p.speed=37.f;p.priority_freq=1510.f;
            p.priority=scenario==0?0.f:(scenario==1?-18.f:18.f);
            float l=0.f,r=0.f;d.process(&l,&r,0,p);
            failures+=d.curveValid;
            d.process(&l,&r,1,p);
            for(std::size_t b=0;b<16;++b) {
                failures+=d.curveAmplitude[b]!=d.curveTarget[b]||d.curveAmplitudeState[b]!=double(d.curveTarget[b]);++snap;
            }
            const auto start=d.curveAmplitudeState;
            p.priority=scenario==0?.3f:(scenario==1?18.f:-18.f);
            d.updateCurve(p);
            const auto target=d.curveTarget;
            std::size_t longest=0;
            for(std::size_t b=0;b<16;++b)longest=std::max(longest,std::size_t(std::ceil(std::abs(double(target[b])-start[b])/d.curveAmplitudeStep))+2);
            int firstChange=-1,arrival=-1;
            for(std::size_t n=1;n<=longest;++n) {
                const auto before=d.curveAmplitudeState;
                l=r=0.f;d.process(&l,&r,1,p);
                bool changed=false,arrived=true;
                for(std::size_t b=0;b<16;++b) {
                    const double t=double(target[b]),s=start[b],actual=d.curveAmplitudeState[b];
                    const double delta=t-s;
                    const double travelled=std::min(std::abs(delta),double(n)*d.curveAmplitudeStep);
                    const double oracle=s+std::copysign(travelled,delta);
                    // Each repeated addition contributes <= eps*scale; include the
                    // independent product/min/subtract oracle and clamp boundary.
                    const double scale=std::max({1.,std::abs(s),std::abs(t)});
                    const double budget=8.*double(n+2)*std::numeric_limits<double>::epsilon()*scale;
                    const double error=std::abs(actual-oracle);
                    maxClosedBudgetFraction=std::max(maxClosedBudgetFraction,error/budget);
                    failures+=error>budget;++closed;
                    failures+=actual<std::min(s,t)||actual>std::max(s,t);++noOvershoot;
                    const double moved=std::abs(actual-before[b]);
                    const double stepError=std::max(0.,moved-d.curveAmplitudeStep);
                    maxRateStepError=std::max(maxRateStepError,stepError);
                    failures+=stepError>2.*std::numeric_limits<double>::epsilon()*scale;++rateBound;
                    failures+=d.curveAmplitude[b]!=float(actual);
                    changed=changed||d.curveAmplitude[b]!=float(s);
                    arrived=arrived&&(d.curveAmplitude[b]==target[b]&&actual==t);
                    if(n==longest) {failures+=d.curveAmplitude[b]!=target[b]||actual!=t;++exactEndpoints;}
                    if(n==1&&std::abs(delta)>2*d.curveAmplitudeStep) {
                        failures+=actual==t;++negative;
                    }
                }
                if(changed&&firstChange<0)firstChange=int(n)-1;
                if(arrived&&arrival<0)arrival=int(n)-1;
            }
            failures+=firstChange!=0||arrival<0;
            if(!first)std::cout<<",";first=false;
            std::cout<<"{\"rate\":"<<rate<<",\"scenario\":"<<scenario
                     <<",\"kind\":\""<<(scenario==0?"small_0_to_p0p3":(scenario==1?"large_m18_to_p18":"large_p18_to_m18"))
                     <<"\",\"amplitude_step\":"<<d.curveAmplitudeStep
                     <<",\"first_float_change_sample\":"<<firstChange
                     <<",\"all_bands_exact_arrival_sample\":"<<arrival<<"}";
            // Genuine mid-ramp retarget: retain current amplitude, never restart
            // at the old endpoint and never overshoot the new target.
            p.priority=-18.f;l=r=0.f;d.process(&l,&r,1,p);
            const auto before=d.curveAmplitudeState;
            p.priority=2.f;l=r=0.f;d.process(&l,&r,1,p);
            for(std::size_t b=0;b<16;++b) {
                const double actual=d.curveAmplitudeState[b],t=d.curveTarget[b];
                failures+=actual<std::min(before[b],t)||actual>std::max(before[b],t);
                failures+=std::abs(actual-before[b])>d.curveAmplitudeStep+2e-14*std::max(1.,std::abs(t));++retargets;
            }
        }
        d.reset();
        for(std::size_t b=0;b<16;++b) {
            failures+=d.curveAmplitude[b]!=1.f||d.curveTarget[b]!=1.f||d.curveAmplitudeState[b]!=1.;++reset;
        }
        failures+=d.curveValid;
        focus::Parameters p;
        for(auto type:{focus::PriorityType::Bell,focus::PriorityType::LowShelf,focus::PriorityType::HighShelf})
        for(float hz:{20.f,1000.f,20000.f})for(float priority:{-18.f,0.f,18.f})for(float tilt:{-12.f,0.f,12.f})for(bool enabled:{false,true}) {
            p.priority_type=type;p.priority_freq=hz;p.priority=priority;p.tilt=tilt;p.priority_on_off=enabled;
            float l=0.f,r=0.f;d.process(&l,&r,1,p);
            for(std::size_t b=0;b<16;++b) {
                failures+=!std::isfinite(d.curveTarget[b])||d.curveTarget[b]<1e-6f||d.curveTarget[b]>1000.f;
                failures+=!std::isfinite(d.curveAmplitudeState[b])||d.curveAmplitudeState[b]<1e-6||d.curveAmplitudeState[b]>1000.;domain+=2;
            }
        }
        for(bool active:{false,true}) {
            std::array<float,128> l{},r{};l[17]=.25f;r[17]=-.125f;
            d.reset();focus::Parameters q;q.auto_gain=false;q.knee=focus::Knee::Hard;
            if(active) {q.threshold=-30.f;q.priority=7.f;q.tilt=-2.f;}
            d.process(l.data(),r.data(),128,q);
            int onset=-1;for(int n=0;n<128;++n)if(l[n]!=0.f||r[n]!=0.f){onset=n;break;}
            failures+=onset!=17||d.latencySamples()!=0;
            if(!active)for(int n=0;n<128;++n)failures+=l[n]!=(n==17?.25f:0.f)||r[n]!=(n==17?-.125f:0.f);
        }
    }
    failures+=negative==0;
    std::cout<<"],\"all_pass\":"<<(failures?"false":"true")<<",\"failures\":"<<failures
             <<",\"first_target_snap_checks\":"<<snap<<",\"reset_checks\":"<<reset
             <<",\"finite_domain_checks\":"<<domain<<",\"closed_form_checks\":"<<closed
             <<",\"closed_form_max_budget_fraction\":"<<maxClosedBudgetFraction
             <<",\"per_sample_rate_checks\":"<<rateBound<<",\"max_step_excess_roundoff\":"<<maxRateStepError
             <<",\"no_overshoot_checks\":"<<noOvershoot<<",\"exact_endpoint_checks\":"<<exactEndpoints
             <<",\"instant_target_negative_checks\":"<<negative<<",\"mid_ramp_retarget_checks\":"<<retargets
             <<",\"neutral_impulse_API0_cases\":6,\"active_impulse_API0_cases\":6}\n";
    return failures?1:0;
}
