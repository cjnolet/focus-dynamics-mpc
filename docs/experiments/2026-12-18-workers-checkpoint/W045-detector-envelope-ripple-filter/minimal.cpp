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
    std::uint64_t failures=0, coefficientChecks=0, recurrenceChecks=0, resetChecks=0;
    std::uint64_t lawChecks=0, domainChecks=0, getterChecks=0, changedSamples=0;
    double maxCoefficientError=0.,maxRecurrenceError=0.;
    int neutralCases=0,activeOnsetCases=0;
    for(int rate:{8000,44100,48000,88200,96000,192000}) {
        focus::Dynamics d; d.prepare(float(rate));
        for(std::size_t b=0;b<16;++b) {
            const double expected=-std::expm1(-6.283185307179586476925286766559*double(d.frequency[b])/double(rate));
            const double error=std::abs(d.energyRippleCoeff[b]-expected);
            maxCoefficientError=std::max(maxCoefficientError,error);
            failures+=error>2e-16; ++coefficientChecks;
            failures+=!(d.energyRippleCoeff[b]>0. && d.energyRippleCoeff[b]<=1.); ++domainChecks;
            failures+=d.filteredEnergy[b]!=0. || d.energy[b]!=0.; ++resetChecks;
        }
        focus::Parameters p; p.threshold=-42.f;p.speed=1.f;p.auto_gain=false;p.knee=focus::Knee::Hard;
        for(int n=0;n<4096;++n) {
            const auto before=d.filteredEnergy;
            float left=float(.25*std::sin(6.2831853071795864769*997.*n/rate));
            float right=float(.19*std::sin(6.2831853071795864769*301.*n/rate));
            if(n==1024) {p.priority=12.f;p.tilt=-6.f;}
            if(n==2048) {p.knee=focus::Knee::Soft;p.threshold=-24.f;}
            if(n==3072) {p.speed=400.f;p.priority_on_off=false;}
            d.process(&left,&right,1,p);
            const double sq=d.thresholdAmplitude*d.thresholdAmplitude, four=sq*sq;
            failures+=&d.detectorEnvelopes()!=&d.energy; ++getterChecks;
            for(std::size_t b=0;b<16;++b) {
                // Independent affine scalar evaluation of the same causal pole.
                const double expected=(1.-d.energyRippleCoeff[b])*before[b]+d.energyRippleCoeff[b]*d.energy[b];
                const double error=std::abs(d.filteredEnergy[b]-expected);
                maxRecurrenceError=std::max(maxRecurrenceError,error);
                failures+=error>2e-15*(1.+std::abs(d.energy[b])+std::abs(before[b])); ++recurrenceChecks;
                const double lo=std::min(before[b],d.energy[b]),hi=std::max(before[b],d.energy[b]);
                failures+=!std::isfinite(d.filteredEnergy[b]) || d.filteredEnergy[b]<0. || d.filteredEnergy[b]<lo-1e-15 || d.filteredEnergy[b]>hi+1e-15; ++domainChecks;
                changedSamples+=d.filteredEnergy[b]!=d.energy[b];
                const double t=double(d.curveAmplitude[b])/d.thresholdDrive;
                const double hard=std::min(1.,t/std::max(d.filteredEnergy[b],1e-30));
                const double soft=t/(t+d.filteredEnergy[b]);
                const double old=hard+d.kneeValue*(soft-hard);
                const double reciprocal=std::min(1.,t/std::max(d.filteredEnergy[b]+d.kneeValue*t,1e-30));
                const double shaped=(d.kneeValue==0.||d.kneeValue==1.)?old:old+.0625*(reciprocal-old);
                const float target=float(std::clamp(std::max(four*four,shaped),1e-20,1.));
                failures+=d.bandGain[b]!=target; ++lawChecks;
                failures+=!std::isfinite(d.bandGain[b])||d.bandGain[b]<1e-20f||d.bandGain[b]>1.f;
                failures+=d.detectorEnvelopes()[b]!=d.energy[b]; ++getterChecks;
            }
            failures+=!std::isfinite(left)||!std::isfinite(right);
        }
        d.reset();
        for(std::size_t b=0;b<16;++b) {failures+=d.filteredEnergy[b]!=0.||d.energy[b]!=0.||d.bandGain[b]!=1.f;++resetChecks;}
        focus::Parameters neutral;neutral.threshold=0.f;neutral.auto_gain=false;neutral.knee=focus::Knee::Hard;
        std::array<float,128> l{},r{}; l[17]=.25f;r[17]=-.125f;
        d.process(l.data(),r.data(),128,neutral);
        for(int n=0;n<128;++n)failures+=l[n]!=(n==17?.25f:0.f)||r[n]!=(n==17?-.125f:0.f);
        failures+=d.latencySamples()!=0||focus::Dynamics::latencyForSampleRate(float(rate))!=0;++neutralCases;
        d.reset();l.fill(0.f);r.fill(0.f);l[17]=.25f;r[17]=-.125f;
        p.threshold=-42.f;p.output=-12.f;p.speed=1.f;p.knee=focus::Knee::Hard;p.priority_on_off=false;p.tilt=0.f;
        d.process(l.data(),r.data(),128,p);
        int first=-1;for(int n=0;n<128;++n) {failures+=!std::isfinite(l[n])||!std::isfinite(r[n]);if(first<0&&(l[n]!=0.f||r[n]!=0.f))first=n;}
        failures+=first!=17||d.latencySamples()!=0;++activeOnsetCases;
    }
    failures+=changedSamples==0;
    std::cout.precision(17);
    std::cout<<"{\"all_pass\":"<<(failures?"false":"true")<<",\"failures\":"<<failures
        <<",\"coefficient_expm1_oracle_checks\":"<<coefficientChecks<<",\"coefficient_max_error\":"<<maxCoefficientError
        <<",\"independent_affine_recurrence_checks\":"<<recurrenceChecks<<",\"recurrence_max_error\":"<<maxRecurrenceError
        <<",\"direct_gain_law_checks_across_control_steps\":"<<lawChecks
        <<",\"reset_checks\":"<<resetChecks<<",\"finite_convex_domain_checks\":"<<domainChecks
        <<",\"raw_energy_getter_checks\":"<<getterChecks<<",\"filtered_differs_from_raw_band_samples\":"<<changedSamples
        <<",\"neutral_impulse_onset_and_API0_cases\":"<<neutralCases
        <<",\"active_impulse_onset_and_API0_cases\":"<<activeOnsetCases<<"}\n";
    return failures?1:0;
}
