#include <algorithm>
#include <array>
#include <cmath>
#include <complex>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <iostream>
#define private public
#include <focus/dynamics.hpp>
#undef private

int main() {
    std::uint64_t failures=0, staticRows=0, frequencyChecks=0, finiteSamples=0;
    int partitions=0,resets=0,onsets=0,zeroCalls=0;
    std::uint64_t independentSamples=0;
    double maxResponseError=0.,maxFirstError=0.,maxMixRecurrenceError=0.,maxBoundFraction=0.,maxAlgebraError=0.;
    std::uint64_t domainChecks=0,zeroMixSamples=0;
    constexpr double eps=std::numeric_limits<double>::epsilon();
    constexpr double pi=3.1415926535897932384626433832795;
    for(int rate:{8000,44100,48000,88200,96000,192000}) {
        // Constant-frequency fullB/A versus residual-form response with a
        // prospective rounding budget including denominator conditioning.
        for(double m:{0.,.37,.63,1.})for(double g:{.03162277660168379,1.,63.09573444801933})for(int profile:{0,1,2}) {
            focus::Dynamics d;d.prepare(float(rate));
            const double master=m==1.?g:(1.-m)+m*g,w=m==1.?1.:m*g/master;
            std::array<float,16> raw{},e{};
            for(std::size_t j=0;j<16;++j) {
                raw[j]=float(profile==0?1.:(profile==1?.08+.8*double(j)/15.:.9-.75*double(j)/15.));
                e[j]=m==1.?raw[j]:float(1./((1.-w)+w/double(raw[j])));
                const double independent=double(raw[j])/((1.-w)*double(raw[j])+w);
                const double algebraError=std::abs(double(e[j])-independent);
                maxAlgebraError=std::max(maxAlgebraError,algebraError);
                failures+=algebraError>2.*std::numeric_limits<float>::epsilon()*std::max(independent,1e-30);
                failures+=!std::isfinite(e[j])||e[j]<=0.f||e[j]>1.f||e[j]<raw[j];++domainChecks;
            }
            failures+=!std::isfinite(master)||master<=0.||w<0.||w>1.;
            for(double omega:{.005*2*pi,.07*2*pi,.31*2*pi}) {
                const auto z=std::polar(1.,-omega);
                std::complex<double> expected=master*double(e.back()),actual=expected;
                double budget=0.;
                for(std::size_t edge=0;edge<15;++edge) {
                    const float ratio=d.sixthRoot(e[edge+1]/e[edge]);d.shelves[edge].setPoleRatio(ratio);
                    for(const auto& section:d.shelves[edge].sections) {
                        const double pole=section.zero*double(ratio),den=1.+pole*section.k+pole*pole;
                        const double b0=(1.+section.zero*section.k+section.zero*section.zero)/den,b1=2.*(section.zero*section.zero-1.)/den,b2=(1.-section.zero*section.k+section.zero*section.zero)/den;
                        const double a1=2.*(pole*pole-1.)/den,a2=(1.-pole*section.k+pole*pole)/den;
                        const auto A=1.+a1*z+a2*z*z,B=b0+b1*z+b2*z*z;
                        const auto independent=B/A,residual=1.+(section.c0+section.c1*z+section.c2*z*z)/(1.+section.a1*z+section.a2*z*z);
                        const double normA=1.+std::abs(a1)+std::abs(a2),normB=std::abs(b0)+std::abs(b1)+std::abs(b2),normR=std::abs(section.c0)+std::abs(section.c1)+std::abs(section.c2);
                        // 128eps conservatively covers coefficient construction,
                        // complex sums/products/division and denominator conditioning.
                        const double local=128.*eps*((normA+normB+normR)/std::abs(A)+std::abs(independent)*normA/std::abs(A));
                        budget=budget*std::abs(residual)+(std::abs(expected)+budget)*local;
                        expected*=independent;actual*=residual;
                    }
                }
                const double err=std::abs(expected-actual);maxResponseError=std::max(maxResponseError,err);
                maxBoundFraction=std::max(maxBoundFraction,err/std::max(budget,1e-300));failures+=err>budget;++frequencyChecks;
            }
            ++staticRows;
        }
        // Independent algebra across deep compression and exact endpoints.
        for(double raw:{1e-20,.001,.01,.1,.5,1.})for(double w:{0.,.01,.37,.63,.99,1.}) {
            const double a=1./((1.-w)+w/raw),b=raw/((1.-w)*raw+w);
            failures+=!std::isfinite(a)||a<=0.||a>1.||a<raw;
            failures+=std::abs(a-b)>32.*eps*std::max(a,b);++domainChecks;
        }
        // First event sample uses a separately reconstructed full numerator B0.
        for(float mix:{0.f,37.f,63.f,100.f})for(float out:{-30.f,0.f,24.f})for(auto knee:{focus::Knee::Hard,focus::Knee::Soft}) {
            focus::Dynamics d;d.prepare(float(rate));focus::Parameters p;p.threshold=-42.f;p.auto_gain=true;p.output=out;p.mix=mix;p.knee=knee;p.speed=1.f;
            float l=.125f,r=-.0625f;d.process(&l,&r,1,p);
            const bool full=d.mixBlend==1.;const double master=full?d.gain:(1.-d.mixBlend)+d.mixBlend*d.gain,w=full?1.:d.mixBlend*d.gain/master;
            auto e=d.bandGain;
            if(!full)for(std::size_t j=0;j<16;++j)e[j]=float(double(d.bandGain[j])/((1.-w)*double(d.bandGain[j])+w));
            double first=.125;
            for(std::size_t edge=0;edge<15;++edge)for(const auto& section:d.shelves[edge].sections) {
                const float ratio=d.sixthRoot(e[edge+1]/e[edge]);const double pole=section.zero*double(ratio),den=1.+pole*section.k+pole*pole;
                first*=(1.+section.zero*section.k+section.zero*section.zero)/den;
            }
            first*=e.back();const double internal=full?d.gain*first:master*first;
            const double predicted=std::clamp(.125+d.blend*(internal-.125),-.99,.99);
            const double err=std::abs(double(l)-predicted);maxFirstError=std::max(maxFirstError,err);
            // float band casts, final float output and two binary64 expressions.
            failures+=err>32.*std::numeric_limits<float>::epsilon()*(1.+std::abs(predicted));
        }
        focus::Parameters p;p.threshold=-37.f;p.output=17.f;p.auto_gain=true;p.mix=37.f;p.speed=1.f;
        constexpr std::size_t N=1536;
        std::array<float,N> left{},right{};
        for(std::size_t n=0;n<N;++n) {left[n]=float(.25*std::sin(2*pi*997*n/rate));right[n]=float(.19*std::sin(2*pi*301*n/rate));}
        focus::Dynamics d;d.prepare(float(rate));auto a=left,b=right;d.process(a.data(),b.data(),N,p);
        for(std::size_t n=0;n<N;++n) {failures+=!std::isfinite(a[n])||!std::isfinite(b[n]);finiteSamples+=2;}
        for(std::size_t block:{1,37,128}) {
            focus::Dynamics q;q.prepare(float(rate));auto c=left,e=right;
            for(std::size_t n=0;n<N;n+=block)q.process(c.data()+n,e.data()+n,std::min(block,N-n),p);
            failures+=std::memcmp(a.data(),c.data(),sizeof(a))!=0||std::memcmp(b.data(),e.data(),sizeof(b))!=0;++partitions;
        }
        d.reset();auto c=left,e=right;d.process(c.data(),e.data(),N,p);
        failures+=std::memcmp(a.data(),c.data(),sizeof(a))!=0||std::memcmp(b.data(),e.data(),sizeof(b))!=0;++resets;
        d.reset();d.process(nullptr,nullptr,0,p);failures+=d.initialized||d.blend!=1.||d.mixBlend!=1.||d.gain!=1.||d.clock!=0;++zeroCalls;
        std::array<float,128> l{},r{};l[17]=.25f;r[17]=-.125f;d.process(l.data(),r.data(),128,p);
        int first=-1;for(int n=0;n<128;++n) {failures+=!std::isfinite(l[n])||!std::isfinite(r[n]);if(first<0&&(l[n]!=0.f||r[n]!=0.f))first=n;}
        failures+=first!=17||d.latencySamples()!=0||focus::Dynamics::latencyForSampleRate(float(rate))!=0;++onsets;
        d.reset();l.fill(0.f);r.fill(0.f);l[17]=.25f;r[17]=-.125f;
        focus::Parameters neutral;neutral.auto_gain=false;neutral.threshold=0.f;neutral.knee=focus::Knee::Hard;neutral.mix=37.f;
        d.process(l.data(),r.data(),128,neutral);
        for(int n=0;n<128;++n)failures+=l[n]!=(n==17?.25f:0.f)||r[n]!=(n==17?-.125f:0.f);
        // Bypass never changes internal Mix, raw detector/bands, or synthesis state.
        // Test starting active and starting bypassed, enter10ms and leave20ms.
        for(bool initialBypass:{false,true}) {
            focus::Dynamics active,bypassed;active.prepare(float(rate));bypassed.prepare(float(rate));
            double expectedM=1.,expectedQ=initialBypass?0.:1.;
            for(std::size_t n=0;n<2048;++n) {
                focus::Parameters v;v.threshold=-37.f;v.output=17.f;v.speed=1.25f;
                v.mix=n<256?63.f:(n<1024?0.f:37.f);v.knee=focus::Knee::Hard;
                const bool requested=n<512?initialBypass:(n<1280?!initialBypass:initialBypass);
                auto w=v;w.bypass=requested;
                float al=float(.125*std::sin(2*pi*997*n/rate)),ar=float(.19*std::cos(2*pi*301*n/rate));
                float bl=al,br=ar;
                active.process(&al,&ar,1,v);bypassed.process(&bl,&br,1,w);
                expectedM+=(double(v.mix)*.01-expectedM)*active.controlSmoothing;
                expectedQ+=((requested?0.:1.)-expectedQ)*(requested?active.bypassSmoothing:active.controlSmoothing);
                const double recurrenceError=std::max(std::abs(active.mixBlend-expectedM),std::abs(bypassed.mixBlend-expectedM));
                maxMixRecurrenceError=std::max(maxMixRecurrenceError,recurrenceError);
                // Two independently optimized bounded binary64 recurrences:
                // per-update difference <= 8 epsilon, nonexpansive propagation.
                const double recurrenceBound=8.*std::numeric_limits<double>::epsilon()*double(n+1);
                failures+=recurrenceError>recurrenceBound||active.mixBlend!=bypassed.mixBlend||std::abs(bypassed.blend-expectedQ)>recurrenceBound;
                failures+=active.gain!=bypassed.gain||active.thresholdDrive!=bypassed.thresholdDrive;
                failures+=active.currentBandGains()!=bypassed.currentBandGains();
                failures+=active.detectorEnvelopes()!=bypassed.detectorEnvelopes();
                failures+=active.gainReductionDb()!=bypassed.gainReductionDb();
                for(std::size_t e=0;e<15;++e)for(std::size_t j=0;j<3;++j) {
                    const auto& a=active.shelves[e].sections[j];const auto& b=bypassed.shelves[e].sections[j];
                    failures+=a.c0!=b.c0||a.c1!=b.c1||a.c2!=b.c2||a.a1!=b.a1||a.a2!=b.a2||a.identity!=b.identity;
                    failures+=a.x1!=b.x1||a.x2!=b.x2||a.e1!=b.e1||a.e2!=b.e2||a.unityRun!=b.unityRun||a.once!=b.once||a.seenActive!=b.seenActive;
                }
                failures+=!std::isfinite(al)||!std::isfinite(ar)||!std::isfinite(bl)||!std::isfinite(br);
                ++independentSamples;
            }
        }
        d.reset();d.mixBlend=0.;p.mix=0.;
        for(int n=0;n<128;++n) {
            float l=float(.125*std::sin(2*pi*997*(n+1)/rate)),r=-.5f*l,al=l,ar=r;
            d.process(&l,&r,1,p);failures+=l!=al||r!=ar;++zeroMixSamples;
        }
        d.reset();p.threshold=std::numeric_limits<float>::quiet_NaN();p.output=std::numeric_limits<float>::infinity();p.mix=-std::numeric_limits<float>::infinity();
        p.speed=std::numeric_limits<float>::quiet_NaN();l.fill(.1f);r.fill(-.05f);l[0]=p.threshold;r[0]=p.output;
        d.process(l.data(),r.data(),128,p);
        for(int n=0;n<128;++n) {failures+=!std::isfinite(l[n])||!std::isfinite(r[n]);finiteSamples+=2;}
    }
    std::cout.precision(17);
    std::cout<<"{\"all_pass\":"<<(failures?"false":"true")<<",\"failures\":"<<failures
        <<",\"static_control_rows\":"<<staticRows<<",\"constant_frequency_checks\":"<<frequencyChecks
        <<",\"max_complex_response_error\":"<<maxResponseError
        <<",\"max_roundoff_bound_fraction\":"<<maxBoundFraction<<",\"max_harmonic_float_algebra_error\":"<<maxAlgebraError
        <<",\"domain_checks\":"<<domainChecks<<",\"exact_zero_Mix_wire_samples\":"<<zeroMixSamples<<",\"max_first_float_error\":"<<maxFirstError
        <<",\"finite_channel_samples\":"<<finiteSamples<<",\"block_comparisons\":"<<partitions
        <<",\"independent_Mix_Bypass_samples\":"<<independentSamples
        <<",\"max_independent_Mix_recurrence_error\":"<<maxMixRecurrenceError
        <<",\"reset_replays\":"<<resets<<",\"zero_calls\":"<<zeroCalls<<",\"input_relative_onset_API0_cases\":"<<onsets<<"}\n";
    return failures?1:0;
}
