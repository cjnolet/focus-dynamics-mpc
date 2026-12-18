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
    double maxCoefficientError=0.,maxRecurrenceError=0.;
    int neutralCases=0;
    for(int rate:{8000,44100,48000,88200,96000,192000}) {
        focus::Dynamics d; d.prepare(float(rate));
        for(std::size_t b=0;b<16;++b) {
            const double expected=-std::expm1(-6.283185307179586476925286766559*double(d.frequency[b])/double(rate));
            const double error=std::abs(d.bandGainSmoothing[b]-expected);
            maxCoefficientError=std::max(maxCoefficientError,error);
            failures+=error>2e-16; ++coefficientChecks;
            failures+=!(d.bandGainSmoothing[b]>0. && d.bandGainSmoothing[b]<=1.); ++domainChecks;
            failures+=d.bandGainState[b]!=1. || d.bandGain[b]!=1.f; ++unityChecks;
        }
        focus::Parameters p; p.threshold=-42.f;p.speed=1.f;p.auto_gain=false;p.knee=focus::Knee::Hard;
        for(int n=0;n<4096;++n) {
            const auto before=d.bandGainState;
            float left=float(.25*std::sin(6.2831853071795864769*997.*n/rate));
            float right=left;
            if(n==2048)p.knee=focus::Knee::Soft;
            d.process(&left,&right,1,p);
            const double sq=d.thresholdAmplitude*d.thresholdAmplitude, four=sq*sq;
            for(std::size_t b=0;b<16;++b) {
                const double t=double(d.curveAmplitude[b])/d.thresholdDrive;
                const double hard=std::min(1.,t/std::max(d.energy[b],1e-30));
                const double soft=t/(t+d.energy[b]);
                const double old=hard+d.kneeValue*(soft-hard);
                const double reciprocal=std::min(1.,t/std::max(d.energy[b]+d.kneeValue*t,1e-30));
                const double shaped=(d.kneeValue==0.||d.kneeValue==1.)?old:old+.0625*(reciprocal-old);
                const float target=float(std::clamp(std::max(four*four,shaped),1e-20,1.));
                const double expected=target==1.f?1.:before[b]+(double(target)-before[b])*d.bandGainSmoothing[b];
                const double error=std::abs(d.bandGainState[b]-expected);
                maxRecurrenceError=std::max(maxRecurrenceError,error);
                failures+=error!=0. || d.bandGain[b]!=float(expected); ++recurrenceChecks;
                failures+=!std::isfinite(d.bandGainState[b]) || d.bandGainState[b]<1e-20 || d.bandGainState[b]>1.; ++domainChecks;
            }
            failures+=!std::isfinite(left)||!std::isfinite(right);
        }
        // Exercise production target==1 after deliberately nonunity smoothing state.
        d.reset(); d.bandGainState.fill(.25); d.bandGain.fill(.25f);
        focus::Parameters neutral;neutral.threshold=0.f;neutral.auto_gain=false;neutral.knee=focus::Knee::Hard;
        float zero=0.f,other=0.f; d.process(&zero,&other,1,neutral);
        for(std::size_t b=0;b<16;++b) {failures+=d.bandGainState[b]!=1.||d.bandGain[b]!=1.f;++unityChecks;}
        d.bandGainState.fill(.125);d.reset();
        for(std::size_t b=0;b<16;++b) {failures+=d.bandGainState[b]!=1.||d.bandGain[b]!=1.f;++unityChecks;}
        std::array<float,128> l{},r{}; l[17]=.25f;r[17]=-.125f;
        d.process(l.data(),r.data(),128,neutral);
        for(int n=0;n<128;++n)failures+=l[n]!=(n==17?.25f:0.f)||r[n]!=(n==17?-.125f:0.f);
        failures+=d.latencySamples()!=0||focus::Dynamics::latencyForSampleRate(float(rate))!=0;++neutralCases;
    }
    std::cout.precision(17);
    std::cout<<"{\"all_pass\":"<<(failures?"false":"true")<<",\"failures\":"<<failures
        <<",\"coefficient_expm1_oracle_checks\":"<<coefficientChecks<<",\"coefficient_max_error\":"<<maxCoefficientError
        <<",\"actual_process_recurrence_checks\":"<<recurrenceChecks<<",\"recurrence_max_error\":"<<maxRecurrenceError
        <<",\"unity_target_and_reset_checks\":"<<unityChecks<<",\"finite_convex_domain_checks\":"<<domainChecks
        <<",\"neutral_impulse_onset_and_API0_cases\":"<<neutralCases<<"}\n";
    return failures?1:0;
}
