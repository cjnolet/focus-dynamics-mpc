#include <algorithm>
#include <array>
#include <cmath>
#include <complex>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <limits>
#include <memory>
#define private public
#include <focus/dynamics.hpp>
#undef private

void identity(focus::Dynamics& d) {
    for (auto& a : d.analysis) {
        a.disabled=false; a.scale=1.; a.mode=focus::live::AnalysisBand::Mode::high;
        for (auto& s : a.sections) s.a1=s.a2=s.a3=s.k=s.s1=s.s2=0.;
    }
}

int main() {
    constexpr double norm=.9003163161571061;
    long long failures=0, scalarChecks=0, closedChecks=0, endpointChecks=0, finiteChecks=0, resetChecks=0;
    int onsetChecks=0, vectors=0;
    double maxScalar=0., maxClosed=0.;
    failures+=std::abs(norm-2.*std::sqrt(2.)/std::acos(-1.))>2e-16;
    for (float rate : {8000.f,44100.f,48000.f,88200.f,96000.f,192000.f}) {
        for (float speed : {1.f,10.37f,400.f}) {
            auto d=std::make_unique<focus::Dynamics>(); d->prepare(rate); identity(*d); d->setDesiredSpeed(speed);
            focus::Parameters p; p.bypass=true; p.auto_gain=false; p.speed=speed;
            std::array<double,16> scalar{}, segmentStart{};
            for (int n=0;n<768;++n) {
                const int segment=n/256;
                const float value=segment==0?.125f:(segment==1?.03125f:-.25f);
                const double raw=std::abs(double(value))*double(d->detectorScale);
                if (n%256==0) segmentStart=scalar;
                for (int b=0;b<16;++b) {
                    const double observable=(b==0||b==15)?raw:std::pow(norm*raw,2);
                    const double coeff=double(observable>scalar[b]?d->attackCoeff[b]:d->releaseCoeff[b]);
                    scalar[b]=scalar[b]*(1.-coeff)+coeff*observable;
                    const double closed=observable+(segmentStart[b]-observable)*std::pow(1.-coeff,n%256+1);
                    maxClosed=std::max(maxClosed,std::abs(closed-scalar[b])); ++closedChecks;
                }
                float left=value,right=value; d->process(&left,&right,1,p);
                for (int b=0;b<16;++b) {
                    const double expected=(b==0||b==15)?scalar[b]:std::sqrt(std::max(0.,scalar[b]));
                    maxScalar=std::max(maxScalar,std::abs(expected-d->detectorEnvelopes()[b]));
                    failures+=!std::isfinite(d->detectorEnvelopes()[b])||d->detectorEnvelopes()[b]<0.;
                    ++scalarChecks; ++finiteChecks;
                }
            }
            d->reset();
            for (double a:d->detectorEnvelopes()) {failures+=a!=0.; ++resetChecks;}
            ++vectors;

            // Physical low/high analysis filters, original absolute-EMA endpoint law.
            d->prepare(rate); d->setDesiredSpeed(speed);
            auto filters=d->analysis; std::array<double,2> endpoint{};
            for (int n=0;n<2048;++n) {
                // DC, Nyquist, then a deterministic alternating mixed signal.
                const float value=n<512?.125f:(n<1024?(n&1?-.125f:.125f):float(.12*std::sin(.079*n)+.03*(n&1?-1.:1.)));
                const int bs[2]={0,15};
                for (int j=0;j<2;++j) {
                    const int b=bs[j];
                    const double instant=std::abs(filters[b].process(value))*double(d->detectorScale);
                    const double old=endpoint[j];
                    endpoint[j]=old+(instant-old)*double(instant>old?d->attackCoeff[b]:d->releaseCoeff[b]);
                }
                float left=value,right=value; d->process(&left,&right,1,p);
                for(int j=0;j<2;++j) {failures+=endpoint[j]!=d->detectorEnvelopes()[bs[j]]; ++endpointChecks;}
                for(double a:d->detectorEnvelopes()) {failures+=!std::isfinite(a)||a<0.; ++finiteChecks;}
            }
        }
        for (int mode=0;mode<3;++mode) {
            auto d=std::make_unique<focus::Dynamics>(); d->prepare(rate);
            focus::Parameters p; p.bypass=mode==0; p.auto_gain=false; p.threshold=mode==2?-30.f:0.f;
            float left[128]{},right[128]{}; left[17]=.125f; right[17]=-.0625f;
            d->process(left,right,128,p);
            for(int n=0;n<17;++n) failures+=left[n]!=0.f||right[n]!=0.f;
            failures+=left[17]==0.f||right[17]==0.f||!std::isfinite(left[17])||!std::isfinite(right[17]);
            failures+=d->latencySamples()!=0||d->latencyForSampleRate(rate)!=0; ++onsetChecks;
        }
    }
    failures+=maxScalar>1e-12||maxClosed>1e-12;
    std::cout.precision(17);
    std::cout<<"{\"complete\":true,\"all_pass\":"<<(failures?"false":"true")<<",\"failures\":"<<failures
        <<",\"normalization\":"<<norm<<",\"scalar_vectors\":"<<vectors<<",\"scalar_amplitude_checks\":"<<scalarChecks
        <<",\"closed_form_checks\":"<<closedChecks<<",\"maximum_independent_scalar_amplitude_error\":"<<maxScalar
        <<",\"maximum_closed_form_state_error\":"<<maxClosed<<",\"physical_endpoint_bitexact_checks\":"<<endpointChecks
        <<",\"finite_nonnegative_checks\":"<<finiteChecks<<",\"zero_reset_checks\":"<<resetChecks
        <<",\"input_relative_onset_and_API0_cases\":"<<onsetChecks
        <<",\"scalar_precision\":\"IEEE binary64; alternate convex arithmetic plus analytic closed form\"}\n";
    return failures?1:0;
}
