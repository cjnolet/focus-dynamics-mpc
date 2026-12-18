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
    std::uint64_t failures=0,coefficientChecks=0,recurrenceChecks=0,closedChecks=0;
    std::uint64_t snapChecks=0,resetChecks=0,domainChecks=0,negativeChecks=0;
    double maxCoefficientError=0.,maxRecurrenceScaledError=0.,maxClosedScaledError=0.;
    int neutralOnsets=0,activeOnsets=0,causalCurveChanges=0;
    std::cout.precision(17);
    std::cout<<"{\"step_responses\":[";
    bool first=true;
    for(int rate:{8000,44100,48000,88200,96000,192000}) {
        focus::Dynamics d;d.prepare(float(rate));
        const double coefficientOracle=-std::expm1(-1./(double(rate)*.010));
        const double coefficientError=std::abs(d.curveSmoothing-coefficientOracle);
        maxCoefficientError=std::max(maxCoefficientError,coefficientError);
        failures+=coefficientError>2e-16;++coefficientChecks;
        failures+=!(d.curveSmoothing>0.&&d.curveSmoothing<1.);
        focus::Parameters p;p.threshold=-30.f;p.auto_gain=false;p.priority=7.f;p.tilt=-2.f;
        p.priority_freq=710.f;p.knee=focus::Knee::Hard;
        float zero=0.f,other=0.f;d.process(&zero,&other,0,p);
        failures+=d.curveValid; // Zero-length calls do not initialize a target.
        d.process(&zero,&other,1,p);
        const auto start=d.curveAmplitude;
        for(std::size_t b=0;b<16;++b) {
            failures+=d.curveAmplitude[b]!=d.curveTarget[b]||d.curveStage1[b]!=double(d.curveTarget[b])||d.curveStage2[b]!=double(d.curveTarget[b]);++snapChecks;
        }
        p.priority=-13.f;p.tilt=8.f;p.priority_freq=5700.f;p.priority_type=focus::PriorityType::HighShelf;
        const double c=d.curveSmoothing,q=1.-c;
        int firstChange=-1,crossing=-1;
        for(int n=1;n<=8192;++n) {
            const auto before1=d.curveStage1,before2=d.curveStage2;
            zero=other=0.f;d.process(&zero,&other,1,p);
            bool changed=false;
            for(std::size_t b=0;b<16;++b) {
                const double target=d.curveTarget[b];
                const double expected1=q*before1[b]+c*target;
                const double expected2=q*before2[b]+c*expected1;
                const double scale=std::max({1.,std::abs(target),std::abs(before1[b]),std::abs(before2[b])});
                const double error=std::max(std::abs(d.curveStage1[b]-expected1),std::abs(d.curveStage2[b]-expected2))/scale;
                maxRecurrenceScaledError=std::max(maxRecurrenceScaledError,error);
                failures+=error>8e-14;recurrenceChecks+=2;
                const double closed1=target+(double(start[b])-target)*std::pow(q,double(n));
                const double closed2=target+(double(start[b])-target)*std::pow(q,double(n))*(1.+double(n)*c);
                const double closedScale=std::max({1.,std::abs(target),std::abs(double(start[b]))});
                const double closedError=std::max(std::abs(d.curveStage1[b]-closed1),std::abs(d.curveStage2[b]-closed2))/closedScale;
                maxClosedScaledError=std::max(maxClosedScaledError,closedError);
                failures+=closedError>2e-10;closedChecks+=2;
                failures+=d.curveAmplitude[b]!=float(d.curveStage2[b]);
                failures+=!std::isfinite(d.curveStage1[b])||!std::isfinite(d.curveStage2[b]);
                failures+=d.curveStage2[b]<std::min(double(start[b]),target)-1e-12||d.curveStage2[b]>std::max(double(start[b]),target)+1e-12;
                domainChecks+=3;
                changed=changed||d.curveAmplitude[b]!=start[b];
                if(n==1&&std::abs(double(start[b])-target)>.01) {
                    // An instantaneous curve implementation fails this condition.
                    failures+=d.curveAmplitude[b]==d.curveTarget[b];++negativeChecks;
                }
            }
            if(changed&&firstChange<0)firstChange=n-1;
            const double target=d.curveTarget[0],fraction=(d.curveStage2[0]-double(start[0]))/(target-double(start[0]));
            if(crossing<0&&fraction>=1.-std::exp(-1.))crossing=n-1;
        }
        failures+=firstChange!=0||crossing<0;++causalCurveChanges;
        if(!first)std::cout<<",";first=false;
        std::cout<<"{\"rate\":"<<rate<<",\"first_float_curve_change_sample\":"<<firstChange<<",\"curve_63p2_crossing_sample\":"<<crossing<<"}";
        d.reset();
        for(std::size_t b=0;b<16;++b) {
            failures+=d.curveAmplitude[b]!=1.f||d.curveTarget[b]!=1.f||d.curveStage1[b]!=1.||d.curveStage2[b]!=1.;++resetChecks;
        }
        failures+=d.curveValid;
        for(auto type:{focus::PriorityType::Bell,focus::PriorityType::LowShelf,focus::PriorityType::HighShelf})
        for(float hz:{20.f,1000.f,20000.f})for(float priority:{-18.f,0.f,18.f})for(float tilt:{-12.f,0.f,12.f})for(bool enabled:{false,true}) {
            p.priority_type=type;p.priority_freq=hz;p.priority=priority;p.tilt=tilt;p.priority_on_off=enabled;
            zero=other=0.f;d.process(&zero,&other,1,p);
            for(std::size_t b=0;b<16;++b) {
                failures+=!std::isfinite(d.curveTarget[b])||d.curveTarget[b]<1e-6f||d.curveTarget[b]>1000.f;
                failures+=!std::isfinite(d.curveAmplitude[b])||d.curveAmplitude[b]<1e-6f||d.curveAmplitude[b]>1000.f;
                domainChecks+=2;
            }
        }
        focus::Parameters neutral;neutral.threshold=0.f;neutral.auto_gain=false;neutral.knee=focus::Knee::Hard;
        std::array<float,128> l{},r{};l[17]=.25f;r[17]=-.125f;
        d.reset();d.process(l.data(),r.data(),128,neutral);
        for(int n=0;n<128;++n)failures+=l[n]!=(n==17?.25f:0.f)||r[n]!=(n==17?-.125f:0.f);
        failures+=d.latencySamples()!=0;++neutralOnsets;
        d.reset();l={};r={};l[17]=.25f;r[17]=-.125f;
        p.priority_on_off=true;d.process(l.data(),r.data(),128,p);
        int onset=-1;for(int n=0;n<128;++n)if(l[n]!=0.f||r[n]!=0.f){onset=n;break;}
        failures+=onset!=17||d.latencySamples()!=0;++activeOnsets;
    }
    failures+=negativeChecks==0;
    std::cout<<"],\"all_pass\":"<<(failures?"false":"true")<<",\"failures\":"<<failures
        <<",\"coefficient_checks\":"<<coefficientChecks<<",\"coefficient_max_error\":"<<maxCoefficientError
        <<",\"affine_recurrence_checks\":"<<recurrenceChecks<<",\"recurrence_max_scaled_error\":"<<maxRecurrenceScaledError
        <<",\"independent_closed_form_checks\":"<<closedChecks<<",\"closed_form_max_scaled_error\":"<<maxClosedScaledError
        <<",\"first_target_snap_checks\":"<<snapChecks<<",\"reset_checks\":"<<resetChecks
        <<",\"finite_convex_domain_checks\":"<<domainChecks<<",\"instant_target_negative_control_checks\":"<<negativeChecks
        <<",\"causal_curve_step_cases\":"<<causalCurveChanges<<",\"neutral_impulse_API0_cases\":"<<neutralOnsets<<",\"active_impulse_API0_cases\":"<<activeOnsets<<"}\n";
    return failures?1:0;
}
