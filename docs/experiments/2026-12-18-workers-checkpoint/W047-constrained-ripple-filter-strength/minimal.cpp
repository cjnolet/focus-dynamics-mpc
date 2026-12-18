#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <iostream>
#include "selected_alpha.hpp"
#define private public
#include <focus/dynamics.hpp>
#undef private

int main() {
    std::uint64_t failures=0, coefficients=0, recurrences=0, domains=0, getters=0, resets=0, laws=0;
    double maxCoefficient=0.,maxRecurrence=0.;int neutral=0,active=0;
    for(int rate:{8000,44100,48000,88200,96000,192000}) {
        focus::Dynamics d;d.prepare(float(rate));
#if !W047_ALPHA_ZERO
        for(std::size_t b=0;b<16;++b) {
            const double expected=-std::expm1(-6.283185307179586476925286766559*double(d.frequency[b])/(double(rate)*selectedAlpha));
            const double error=std::abs(d.energyRippleCoeff[b]-expected);
            maxCoefficient=std::max(maxCoefficient,error);failures+=error>2e-16;++coefficients;
            failures+=!(d.energyRippleCoeff[b]>0.&&d.energyRippleCoeff[b]<=1.);++domains;
            failures+=d.filteredEnergy[b]!=0.;++resets;
        }
#endif
        focus::Parameters p;p.threshold=-42.f;p.speed=1.f;p.auto_gain=false;p.knee=focus::Knee::Hard;
        for(int n=0;n<4096;++n) {
#if !W047_ALPHA_ZERO
            const auto before=d.filteredEnergy;
#endif
            float l=float(.25*std::sin(6.2831853071795864769*997.*n/rate));
            float r=float(.19*std::sin(6.2831853071795864769*301.*n/rate));
            if(n==1024){p.priority=12.f;p.tilt=-6.f;}
            if(n==2048){p.knee=focus::Knee::Soft;p.threshold=-24.f;}
            if(n==3072){p.speed=400.f;p.priority_on_off=false;}
            d.process(&l,&r,1,p);
            failures+=&d.detectorEnvelopes()!=&d.energy;++getters;
            const double sq=d.thresholdAmplitude*d.thresholdAmplitude,four=sq*sq;
            for(std::size_t b=0;b<16;++b) {
                double effective=d.energy[b];
#if !W047_ALPHA_ZERO
                const double expected=(1.-d.energyRippleCoeff[b])*before[b]+d.energyRippleCoeff[b]*d.energy[b];
                const double error=std::abs(d.filteredEnergy[b]-expected);maxRecurrence=std::max(maxRecurrence,error);
                failures+=error>2e-15*(1.+std::abs(d.energy[b])+std::abs(before[b]));++recurrences;
                const double lo=std::min(before[b],d.energy[b]),hi=std::max(before[b],d.energy[b]);
                failures+=!std::isfinite(d.filteredEnergy[b])||d.filteredEnergy[b]<0.||d.filteredEnergy[b]<lo-1e-15||d.filteredEnergy[b]>hi+1e-15;++domains;
                effective=d.filteredEnergy[b];
#endif
                failures+=!std::isfinite(d.energy[b])||d.energy[b]<0.;++domains;
                failures+=d.detectorEnvelopes()[b]!=d.energy[b];++getters;
                const double t=double(d.curveAmplitude[b])/d.thresholdDrive;
                const double hard=std::min(1.,t/std::max(effective,1e-30));
                const double soft=t/(t+effective),old=hard+d.kneeValue*(soft-hard);
                const double reciprocal=std::min(1.,t/std::max(effective+d.kneeValue*t,1e-30));
                const double shaped=(d.kneeValue==0.||d.kneeValue==1.)?old:old+.0625*(reciprocal-old);
                const float target=float(std::clamp(std::max(four*four,shaped),1e-20,1.));
                failures+=d.bandGain[b]!=target;++laws;
            }
            failures+=!std::isfinite(l)||!std::isfinite(r);
        }
        d.reset();for(std::size_t b=0;b<16;++b){failures+=d.energy[b]!=0.||d.bandGain[b]!=1.f;++resets;
#if !W047_ALPHA_ZERO
            failures+=d.filteredEnergy[b]!=0.;++resets;
#endif
        }
        focus::Parameters p0;p0.threshold=0.f;p0.auto_gain=false;p0.knee=focus::Knee::Hard;
        std::array<float,128> l{},r{};l[17]=.25f;r[17]=-.125f;
        d.process(l.data(),r.data(),128,p0);
        for(int n=0;n<128;++n)failures+=l[n]!=(n==17?.25f:0.f)||r[n]!=(n==17?-.125f:0.f);
        failures+=d.latencySamples()!=0||focus::Dynamics::latencyForSampleRate(float(rate))!=0;++neutral;
        d.reset();l.fill(0.f);r.fill(0.f);l[17]=.25f;r[17]=-.125f;
        p.threshold=-42.f;p.output=-12.f;p.speed=1.f;p.knee=focus::Knee::Hard;p.priority_on_off=false;p.tilt=0.f;
        d.process(l.data(),r.data(),128,p);int first=-1;
        for(int n=0;n<128;++n){failures+=!std::isfinite(l[n])||!std::isfinite(r[n]);if(first<0&&(l[n]!=0.f||r[n]!=0.f))first=n;}
        failures+=first!=17||d.latencySamples()!=0;++active;
    }
    std::cout.precision(17);
    std::cout<<"{\"all_pass\":"<<(failures?"false":"true")<<",\"alpha\":"<<selectedAlpha<<",\"failures\":"<<failures
      <<",\"coefficient_checks\":"<<coefficients<<",\"coefficient_max_error\":"<<maxCoefficient
      <<",\"recurrence_checks\":"<<recurrences<<",\"recurrence_max_error\":"<<maxRecurrence
      <<",\"convex_nonnegative_domain_checks\":"<<domains<<",\"raw_getter_checks\":"<<getters
      <<",\"direct_law_checks\":"<<laws<<",\"reset_checks\":"<<resets
      <<",\"neutral_onset_API0_cases\":"<<neutral<<",\"active_onset_API0_cases\":"<<active<<"}\n";
    return failures?1:0;
}
