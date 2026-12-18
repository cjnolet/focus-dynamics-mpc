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
    std::uint64_t failures=0, reciprocalChecks=0, floorChecks=0, changedChecks=0;
    double maxReciprocalProductError=0., maxIndependentDifference=0., maxStaticLookupDifference=0.;
    int resetCases=0, neutralOnsetCases=0, activeOnsetCases=0;
    for(int rate:{8000,44100,48000,88200,96000,192000}) {
        focus::Dynamics d; d.prepare(float(rate));
        failures+=d.thresholdDrive!=1. || d.thresholdAmplitude!=1.; ++resetCases;
        focus::Parameters p; p.auto_gain=false; p.knee=focus::Knee::Hard; p.speed=10.f;
        double independentAmplitude=1.;
        for(int n=0;n<4096;++n) {
            const float values[]={0.f,-6.f,-48.f,-12.f,0.f,-24.f,-1.2f,0.f};
            p.threshold=values[n/512];
            const double target=d.amplitudeFromDb(focus::quantizeThresholdDb(p.threshold));
            independentAmplitude+=(target-independentAmplitude)*d.controlSmoothing;
            float l=float(.2*std::sin(6.283185307179586*997.*n/rate));
            float r=float(.17*std::sin(6.283185307179586*301.*n/rate));
            d.process(&l,&r,1,p);
            failures+=d.thresholdAmplitude!=1./d.thresholdDrive;
            const double error=std::abs(d.thresholdDrive*d.thresholdAmplitude-1.);
            maxReciprocalProductError=std::max(maxReciprocalProductError,error);
            failures+=error>2.2204460492503131e-16;
            failures+=!std::isfinite(d.thresholdAmplitude)||d.thresholdAmplitude<=0.||d.thresholdAmplitude>1.;
            failures+=!std::isfinite(l)||!std::isfinite(r)||d.latencySamples()!=0;
            ++reciprocalChecks;
            const double sq=d.thresholdAmplitude*d.thresholdAmplitude, fourth=sq*sq;
            const double floor=fourth*fourth;
            for(std::size_t b=0;b<16;++b) {
                failures+=double(d.bandGain[b])+1e-7<floor||d.bandGain[b]>1.f;
                ++floorChecks;
            }
            const double diff=std::abs(independentAmplitude-d.thresholdAmplitude);
            maxIndependentDifference=std::max(maxIndependentDifference,diff);
            changedChecks+=diff>1e-6;
        }
        for(int step=0;step<=480;++step) {
            const float db=-.1f*float(step);
            const double difference=std::abs(double(d.amplitudeFromDb(db))-1./double(d.amplitudeFromDb(-db)));
            maxStaticLookupDifference=std::max(maxStaticLookupDifference,difference);
        }
        d.reset();
        failures+=d.thresholdDrive!=1.||d.thresholdAmplitude!=1.; ++resetCases;
        std::array<float,128> l{},r{}; l[17]=.25f;r[17]=-.125f;
        focus::Parameters neutral;neutral.threshold=0.f;neutral.auto_gain=false;neutral.knee=focus::Knee::Hard;
        d.process(l.data(),r.data(),l.size(),neutral);
        for(int n=0;n<128;++n) failures+=l[n]!=(n==17?.25f:0.f)||r[n]!=(n==17?-.125f:0.f);
        failures+=d.latencySamples()!=0||focus::Dynamics::latencyForSampleRate(float(rate))!=0;
        ++neutralOnsetCases;
        d.reset();l.fill(0.f);r.fill(0.f);l[17]=.25f;r[17]=-.125f;
        p.threshold=-42.f;p.output=-12.f;p.speed=1.f;
        d.process(l.data(),r.data(),l.size(),p);
        int first=-1;
        for(int n=0;n<128;++n) {
            failures+=!std::isfinite(l[n])||!std::isfinite(r[n]);
            if(first<0&&(l[n]!=0.f||r[n]!=0.f)) first=n;
        }
        failures+=first!=17||d.latencySamples()!=0;
        ++activeOnsetCases;
    }
    failures+=changedChecks==0;
    std::cout.precision(17);
    std::cout<<"{\"all_pass\":"<<(failures?"false":"true")<<",\"failures\":"<<failures
        <<",\"reciprocal_checks\":"<<reciprocalChecks<<",\"floor_checks\":"<<floorChecks
        <<",\"reset_cases\":"<<resetCases<<",\"neutral_onset_API0_cases\":"<<neutralOnsetCases
        <<",\"active_onset_API0_cases\":"<<activeOnsetCases
        <<",\"max_product_error\":"<<maxReciprocalProductError
        <<",\"max_independent_amplitude_difference\":"<<maxIndependentDifference
        <<",\"changed_samples\":"<<changedChecks
        <<",\"max_static_lookup_reciprocal_difference\":"<<maxStaticLookupDifference<<"}\n";
    return failures?1:0;
}
