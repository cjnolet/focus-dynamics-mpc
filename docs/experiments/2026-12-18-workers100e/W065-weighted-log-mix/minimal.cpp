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
    std::uint64_t failures=0, rawChecks=0, recurrenceChecks=0, outputChecks=0;
    std::uint64_t domainChecks=0, endpointChecks=0, geometricChecks=0, onsetCases=0;
    double maxGeometricDifference=0.,maxOutputError=0.;
    for(double b:{0.,.01,.19,.37,.63,.99,1.})
    for(double g:{.03162277660168379,.1,1.,10.,64.})
    for(double a:{1e-20,1e-8,.01,.25,.9,1.}) {
        const double master=(1.-b)+b*g,w=b*g/master;
        const double e=std::pow(a,w),independent=std::exp(w*std::log(a));
        const double error=std::abs(e-independent);
        maxGeometricDifference=std::max(maxGeometricDifference,error);
        failures+=!(master>0.&&std::isfinite(master)&&w>=0.&&w<=1.&&e>=a*(1.-1e-14)&&e<=1.);
        failures+=error>2e-15;
        domainChecks+=1;geometricChecks+=1;
        if(b==0.) {failures+=master!=1.||e!=1.;++endpointChecks;}
        if(b==1.) {failures+=master!=g||w!=1.||e!=a;++endpointChecks;}
        if(a==1.) {failures+=e!=1.;++endpointChecks;}
    }
    for(int rate:{8000,44100,48000,88200,96000,192000}) {
        focus::Dynamics d; d.prepare(float(rate));
        failures+=d.blend!=1.||d.gain!=1.||d.latencySamples()!=0;
        for(int n=0;n<4096;++n) {
            focus::Parameters p;
            const int phase=n/512;
            p.threshold=phase==0?0.f:-42.f;p.speed=phase%2?1.f:10.f;
            p.auto_gain=phase%2;p.output=phase%3==0?-18.f:6.f;
            p.knee=phase%2?focus::Knee::Hard:focus::Knee::Soft;
            p.mix=phase==0?100.f:(phase==1?63.f:(phase==2?0.f:37.f));
            p.bypass=phase==4;
            const double oldGain=d.gain,oldBlend=d.blend;
            const auto oldShelves=d.shelves;
            const float in[2]={float(.25*std::sin(6.2831853071795864769*997.*n/rate)),float(.19*std::cos(6.2831853071795864769*619.*n/rate))};
            float left=in[0],right=in[1];d.process(&left,&right,1,p);
            const float makeup=p.auto_gain?std::max(0.f,p.knee==focus::Knee::Hard?(-p.threshold-14.4f)/3.05f:(-p.threshold-2.4f)/4.14f):0.f;
            const double gainTarget=d.amplitudeFromDb(p.output+makeup);
            const double expectedGain=oldGain+(gainTarget-oldGain)*d.controlSmoothing;
            const double target=p.bypass?0.:double(p.mix)*.01;
            const double expectedBlend=oldBlend+(target-oldBlend)*(p.bypass?d.bypassSmoothing:d.controlSmoothing);
            failures+=d.gain!=expectedGain||d.blend!=expectedBlend;recurrenceChecks+=2;
            const double sq=d.thresholdAmplitude*d.thresholdAmplitude,four=sq*sq;
            for(std::size_t band=0;band<16;++band) {
                const double t=double(d.curveAmplitude[band])/d.thresholdDrive;
                const double hard=std::min(1.,t/std::max(d.energy[band],1e-30));
                const double soft=t/(t+d.energy[band]);
                const double old=hard+d.kneeValue*(soft-hard);
                const double reciprocal=std::min(1.,t/std::max(d.energy[band]+d.kneeValue*t,1e-30));
                const double shaped=(d.kneeValue==0.||d.kneeValue==1.)?old:old+.0625*(reciprocal-old);
                const float raw=float(std::clamp(std::max(four*four,shaped),1e-20,1.));
                failures+=d.currentBandGains()[band]!=raw;++rawChecks;
            }
            const double master=(1.-d.blend)+d.blend*d.gain,w=d.blend*d.gain/master;
            std::array<float,16> effective{};
            for(std::size_t band=0;band<16;++band) {
                effective[band]=d.blend==1.?d.bandGain[band]:float(std::pow(double(d.bandGain[band]),w));
                failures+=!(std::isfinite(effective[band])&&effective[band]>0.f&&effective[band]<=1.f);++domainChecks;
            }
            auto oracle=oldShelves;double wet[2]={in[0],in[1]};
            for(std::size_t edge=0;edge<15;++edge) {
                const float ratio=d.sixthRoot(effective[edge+1]/effective[edge]);
                oracle[edge].setPoleRatio(ratio);
                for(std::size_t channel=0;channel<2;++channel)wet[channel]=oracle[edge].process(wet[channel],channel);
            }
            for(std::size_t channel=0;channel<2;++channel) {
                wet[channel]*=effective.back();
                const float expected=float(d.blend==1.?
                    std::clamp(double(in[channel])+d.blend*(d.gain*wet[channel]-double(in[channel])),-.99,.99):
                    std::clamp(master*wet[channel],-.99,.99));
                const float actual=channel?right:left;
                const double error=std::abs(double(actual)-expected);
                maxOutputError=std::max(maxOutputError,error);
                failures+=error!=0.||!std::isfinite(actual);++outputChecks;
            }
        }
        d.reset();failures+=d.blend!=1.||d.gain!=1.;
        for(float raw:d.currentBandGains()){failures+=raw!=1.f;++endpointChecks;}
        for(float mix:{0.f,63.f,100.f}) {
            d.reset();focus::Parameters p;p.mix=mix;p.auto_gain=false;p.threshold=-48.f;p.knee=focus::Knee::Hard;
            std::array<float,128> l{},r{};l[17]=.25f;r[17]=-.125f;
            d.process(l.data(),r.data(),128,p);
            int first=-1;
            for(int i=0;i<128;++i)if(l[i]!=0.f||r[i]!=0.f){first=i;break;}
            failures+=first!=17||d.latencySamples()!=0||focus::Dynamics::latencyForSampleRate(float(rate))!=0;++onsetCases;
        }
        // Force the mathematically exact b0 state to exercise active compression
        // and old shelf history, rather than relying on asymptotic settling.
        d.blend=0.;d.initialized=true;
        focus::Parameters dry;dry.mix=0.f;dry.threshold=-48.f;dry.output=24.f;
        float l=.25f,r=-.125f;d.process(&l,&r,1,dry);
        failures+=l!=.25f||r!=-.125f||d.blend!=0.;++endpointChecks;
        focus::Parameters invalid;invalid.threshold=std::numeric_limits<float>::quiet_NaN();
        invalid.mix=std::numeric_limits<float>::infinity();invalid.output=-std::numeric_limits<float>::infinity();
        l=std::numeric_limits<float>::quiet_NaN();r=std::numeric_limits<float>::infinity();
        d.process(&l,&r,1,invalid);failures+=!std::isfinite(l)||!std::isfinite(r);domainChecks+=2;
    }
    std::cout.precision(17);
    std::cout<<"{\"all_pass\":"<<(failures?"false":"true")<<",\"failures\":"<<failures
        <<",\"raw_gain_getter_checks\":"<<rawChecks<<",\"control_recurrence_checks\":"<<recurrenceChecks
        <<",\"actual_process_reconstruction_checks\":"<<outputChecks<<",\"max_output_error\":"<<maxOutputError
        <<",\"finite_positive_domain_checks\":"<<domainChecks<<",\"endpoint_reset_checks\":"<<endpointChecks
        <<",\"geometric_exp_log_checks\":"<<geometricChecks<<",\"max_geometric_difference\":"<<maxGeometricDifference
        <<",\"onset_API0_cases\":"<<onsetCases<<"}\n";
    return failures?1:0;
}
