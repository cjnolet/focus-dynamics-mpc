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
    std::uint64_t failures=0, coefficientChecks=0, recurrenceChecks=0, unityChecks=0, domainChecks=0;
    std::uint64_t closedFormChecks=0, nonunityChecks=0;
    double maxCoefficientError=0.,maxRecurrenceError=0.,maxClosedFormError=0.;
    int neutralCases=0,activeCases=0;
    std::cout.precision(17);
    std::cout<<"{\"causal_log_reduction_step_response\":[";
    bool first=true;
    for(int rate:{8000,44100,48000,88200,96000,192000}) {
        focus::Dynamics d;d.prepare(float(rate));
        for(std::size_t b=0;b<16;++b) {
            const double expected=-std::expm1(-6.283185307179586476925286766559*double(d.frequency[b])/double(rate));
            const double error=std::abs(d.bandGainSmoothing[b]-expected);
            maxCoefficientError=std::max(maxCoefficientError,error);
            failures+=error>2e-16;++coefficientChecks;
            failures+=!(d.bandGainSmoothing[b]>0. && d.bandGainSmoothing[b]<=1.);++domainChecks;
            failures+=d.logGainState[b]!=0.||d.bandGain[b]!=1.f;++unityChecks;
            // Independent constant-target geometric closed form, using pow rather
            // than log/exp of a recursively updated state. This is a scalar
            // equation check; actual-process recurrence is checked separately.
            const double target=.25,c=d.bandGainSmoothing[b],pole=1.-c;
            double state=0.;int crossing=-1;
            for(int n=0;n<4096;++n) {
                state+=(std::log(target)-state)*c;
                const double gain=std::exp(state);
                const double expectedGain=std::pow(target,1.-std::pow(pole,double(n+1)));
                const double e=std::abs(gain-expectedGain);
                maxClosedFormError=std::max(maxClosedFormError,e);failures+=e>2e-13;++closedFormChecks;
                if(crossing<0 && state/std::log(target)>=1.-std::exp(-1.))crossing=n;
            }
            failures+=crossing<0;
            if(!first)std::cout<<",";first=false;
            std::cout<<"{\"rate\":"<<rate<<",\"band\":"<<b<<",\"frequency\":"<<d.frequency[b]
                <<",\"coefficient\":"<<c<<",\"first_changed_gain_sample\":0,\"log_reduction_63p2_crossing_sample\":"<<crossing<<"}";
        }
        focus::Parameters p;p.threshold=-42.f;p.speed=1.f;p.auto_gain=false;p.knee=focus::Knee::Hard;
        for(int n=0;n<4096;++n) {
            const auto before=d.logGainState;
            float left=float(.25*std::sin(6.2831853071795864769*997.*n/rate)),right=left;
            if(n==2048)p.knee=focus::Knee::Soft;
            d.process(&left,&right,1,p);
            const double sq=d.thresholdAmplitude*d.thresholdAmplitude,four=sq*sq;
            for(std::size_t b=0;b<16;++b) {
                const double t=double(d.curveAmplitude[b])/d.thresholdDrive;
                const double hard=std::min(1.,t/std::max(d.energy[b],1e-30));
                const double soft=t/(t+d.energy[b]);
                const double old=hard+d.kneeValue*(soft-hard);
                const double reciprocal=std::min(1.,t/std::max(d.energy[b]+d.kneeValue*t,1e-30));
                const double shaped=(d.kneeValue==0.||d.kneeValue==1.)?old:old+.0625*(reciprocal-old);
                const float target=float(std::clamp(std::max(four*four,shaped),1e-20,1.));
                // Affine form is independent of the production delta-update form.
                const double expected=target==1.f?0.:(1.-d.bandGainSmoothing[b])*before[b]+d.bandGainSmoothing[b]*std::log(double(target));
                const double e=std::abs(d.logGainState[b]-expected);
                maxRecurrenceError=std::max(maxRecurrenceError,e);
                failures+=e>2e-14;++recurrenceChecks;
                const double expectedGain=std::exp(expected);
                failures+=std::abs(double(d.bandGain[b])-expectedGain)>double(std::numeric_limits<float>::epsilon())*expectedGain;
                failures+=!std::isfinite(d.logGainState[b])||d.logGainState[b]>0.||d.logGainState[b]<std::log(double(float(1e-20)))-2e-14;
                failures+=!std::isfinite(d.bandGain[b])||d.bandGain[b]<float(1e-20)||d.bandGain[b]>1.f;++domainChecks;
                nonunityChecks+=target!=1.f;
            }
            failures+=!std::isfinite(left)||!std::isfinite(right);
        }
        d.reset();d.logGainState.fill(std::log(.25));d.bandGain.fill(.25f);
        focus::Parameters neutral;neutral.threshold=0.f;neutral.auto_gain=false;neutral.knee=focus::Knee::Hard;
        float zero=0.f,other=0.f;d.process(&zero,&other,1,neutral);
        for(std::size_t b=0;b<16;++b) {failures+=d.logGainState[b]!=0.||d.bandGain[b]!=1.f;++unityChecks;}
        d.logGainState.fill(std::log(.125));d.reset();
        for(std::size_t b=0;b<16;++b) {failures+=d.logGainState[b]!=0.||d.bandGain[b]!=1.f;++unityChecks;}
        std::array<float,128> l{},r{};l[17]=.25f;r[17]=-.125f;
        d.process(l.data(),r.data(),128,neutral);
        for(int n=0;n<128;++n)failures+=l[n]!=(n==17?.25f:0.f)||r[n]!=(n==17?-.125f:0.f);
        failures+=d.latencySamples()!=0||focus::Dynamics::latencyForSampleRate(float(rate))!=0;++neutralCases;
        d.reset();l={};r={};l[17]=.25f;r[17]=-.125f;d.process(l.data(),r.data(),128,p);
        int firstOutput=-1;for(int n=0;n<128;++n)if(l[n]!=0.f||r[n]!=0.f) {firstOutput=n;break;}
        failures+=firstOutput!=17||d.latencySamples()!=0;++activeCases;
    }
    failures+=nonunityChecks==0;
    std::cout<<"],\"all_pass\":"<<(failures?"false":"true")<<",\"failures\":"<<failures
        <<",\"coefficient_expm1_oracle_checks\":"<<coefficientChecks<<",\"coefficient_max_error\":"<<maxCoefficientError
        <<",\"actual_process_affine_recurrence_checks\":"<<recurrenceChecks<<",\"recurrence_max_error\":"<<maxRecurrenceError
        <<",\"closed_form_geometric_gain_checks\":"<<closedFormChecks<<",\"closed_form_max_error\":"<<maxClosedFormError
        <<",\"nonunity_target_checks\":"<<nonunityChecks<<",\"unity_target_and_reset_checks\":"<<unityChecks
        <<",\"finite_log_gain_domain_checks\":"<<domainChecks<<",\"neutral_impulse_onset_and_API0_cases\":"<<neutralCases
        <<",\"active_impulse_onset_and_API0_cases\":"<<activeCases<<"}\n";
    return failures?1:0;
}
