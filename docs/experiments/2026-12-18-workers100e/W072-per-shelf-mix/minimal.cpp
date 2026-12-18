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
    std::uint64_t failures=0,staticRows=0,frequencyChecks=0,finiteSamples=0,independentSamples=0,zeroWeightSamples=0;
    int partitions=0,resets=0,onsets=0,zeroCalls=0;
    double maxResponseError=0.,maxBoundFraction=0.,maxMError=0.,maxFirstError=0.;
    constexpr double pi=3.1415926535897932384626433832795,eps=std::numeric_limits<double>::epsilon();
    for(int rate:{8000,44100,48000,88200,96000,192000}) {
        // Static product of15whole mixed BW6 shelves; each raw shelf is3 original SOS.
        for(double m:{0.,.37,.63,1.})for(double g:{.03162277660168379,1.,63.09573444801933})for(int profile:{0,1,2}) {
            focus::Dynamics d;d.prepare(float(rate));
            std::array<float,16> raw{};
            for(std::size_t b=0;b<16;++b)raw[b]=float(profile==0?1.:(profile==1?.08+.8*double(b)/15.:.9-.75*double(b)/15.));
            const double master=m==1.?g:(1.-m)+m*g,w=m==1.?1.:m*g/master,top=(1.-w)+w*double(raw.back());
            failures+=!std::isfinite(master)||master<=0.||w<0.||w>1.;
            for(double omega:{.005*2*pi,.07*2*pi,.31*2*pi}) {
                const auto z=std::polar(1.,-omega);
                std::complex<double> actual=master*top,expected=actual;
                double budget=0.;
                for(std::size_t e=0;e<15;++e) {
                    const float ratio=d.sixthRoot(raw[e+1]/raw[e]);d.shelves[e].setPoleRatio(ratio);
                    std::complex<double> rawExpected=1.,rawActual=1.;
                    double rawBudget=0.;
                    for(const auto& s:d.shelves[e].sections) {
                        const double pole=s.zero*double(ratio),den=1.+pole*s.k+pole*pole;
                        const double b0=(1.+s.zero*s.k+s.zero*s.zero)/den,b1=2.*(s.zero*s.zero-1.)/den,b2=(1.-s.zero*s.k+s.zero*s.zero)/den;
                        const double a1=2.*(pole*pole-1.)/den,a2=(1.-pole*s.k+pole*pole)/den;
                        const auto A=1.+a1*z+a2*z*z,B=b0+b1*z+b2*z*z;
                        const auto independent=B/A;
                        const auto residual=1.+(s.c0+s.c1*z+s.c2*z*z)/(1.+s.a1*z+s.a2*z*z);
                        const double normA=1.+std::abs(a1)+std::abs(a2),normB=std::abs(b0)+std::abs(b1)+std::abs(b2),normR=std::abs(s.c0)+std::abs(s.c1)+std::abs(s.c2);
                        // Conservative prospective128eps covers coefficient construction,
                        // complex sums/products/division and denominator conditioning.
                        const double local=128.*eps*((normA+normB+normR)/std::abs(A)+std::abs(independent)*normA/std::abs(A));
                        rawBudget=rawBudget*std::abs(residual)+(std::abs(rawExpected)+rawBudget)*local;
                        rawExpected*=independent;rawActual*=residual;
                        failures+=s.a1!=a1||s.a2!=a2;
                    }
                    const auto independent=(1.-w)+w*rawExpected;
                    const auto mixed=1.+w*(rawActual-1.);
                    const double local=w*rawBudget+32.*eps*(1.+std::abs(rawActual)+std::abs(rawExpected));
                    budget=budget*std::abs(mixed)+(std::abs(expected)+budget)*local;
                    expected*=independent;actual*=mixed;
                }
                const double error=std::abs(expected-actual);maxResponseError=std::max(maxResponseError,error);
                maxBoundFraction=std::max(maxBoundFraction,error/std::max(budget,1e-300));failures+=error>budget;++frequencyChecks;
            }
            ++staticRows;
        }
        // First event sample independently uses raw B0/A0 and local interpolation.
        for(float mix:{0.f,37.f,63.f,100.f})for(float out:{-30.f,0.f,24.f})for(auto knee:{focus::Knee::Hard,focus::Knee::Soft}) {
            focus::Dynamics d;d.prepare(float(rate));focus::Parameters p;p.threshold=-42.f;p.auto_gain=true;p.output=out;p.mix=mix;p.knee=knee;p.speed=1.f;
            float l=.125f,r=-.0625f;d.process(&l,&r,1,p);
            const bool full=d.mixBlend==1.;const double master=full?d.gain:(1.-d.mixBlend)+d.mixBlend*d.gain,w=full?1.:d.mixBlend*d.gain/master;
            double first=.125;
            for(std::size_t e=0;e<15;++e) {
                double rawShelf=1.;
                for(const auto& s:d.shelves[e].sections) {
                    const float ratio=d.sixthRoot(d.bandGain[e+1]/d.bandGain[e]);const double pole=s.zero*double(ratio),den=1.+pole*s.k+pole*pole;
                    const double b0=(1.+s.zero*s.k+s.zero*s.zero)/den;
                    rawShelf*=b0;
                }
                first*=((1.-w)+w*rawShelf);
            }
            const double internal=full?d.gain*(first*d.bandGain.back()):master*((1.-w)+w*double(d.bandGain.back()))*first;
            const double predicted=std::clamp(.125+d.blend*(internal-.125),-.99,.99);
            const double error=std::abs(double(l)-predicted);maxFirstError=std::max(maxFirstError,error);
            failures+=error>8.*std::numeric_limits<float>::epsilon()*(1.+std::abs(predicted));
        }
        focus::Parameters p;p.threshold=-37.f;p.output=17.f;p.auto_gain=true;p.mix=37.f;p.speed=1.f;
        constexpr std::size_t N=1536;std::array<float,N> left{},right{};
        for(std::size_t n=0;n<N;++n){left[n]=float(.25*std::sin(2*pi*997*n/rate));right[n]=float(.19*std::sin(2*pi*301*n/rate));}
        focus::Dynamics d;d.prepare(float(rate));auto a=left,b=right;d.process(a.data(),b.data(),N,p);
        for(std::size_t n=0;n<N;++n){failures+=!std::isfinite(a[n])||!std::isfinite(b[n]);finiteSamples+=2;}
        for(std::size_t block:{1,37,128}){focus::Dynamics q;q.prepare(float(rate));auto c=left,e=right;for(std::size_t n=0;n<N;n+=block)q.process(c.data()+n,e.data()+n,std::min(block,N-n),p);failures+=std::memcmp(a.data(),c.data(),sizeof(a))!=0||std::memcmp(b.data(),e.data(),sizeof(b))!=0;++partitions;}
        d.reset();auto c=left,e=right;d.process(c.data(),e.data(),N,p);failures+=std::memcmp(a.data(),c.data(),sizeof(a))!=0||std::memcmp(b.data(),e.data(),sizeof(b))!=0;++resets;
        d.reset();d.process(nullptr,nullptr,0,p);failures+=d.initialized||d.blend!=1.||d.mixBlend!=1.||d.gain!=1.||d.clock!=0;++zeroCalls;
        std::array<float,128> l{},r{};l[17]=.25f;r[17]=-.125f;d.process(l.data(),r.data(),128,p);int first=-1;
        for(int n=0;n<128;++n){failures+=!std::isfinite(l[n])||!std::isfinite(r[n]);if(first<0&&(l[n]!=0.f||r[n]!=0.f))first=n;}
        failures+=first!=17||d.latencySamples()!=0||focus::Dynamics::latencyForSampleRate(float(rate))!=0;++onsets;
        d.reset();l.fill(0.f);r.fill(0.f);l[17]=.25f;r[17]=-.125f;focus::Parameters neutral;neutral.auto_gain=false;neutral.threshold=0.f;neutral.knee=focus::Knee::Hard;neutral.mix=37.f;d.process(l.data(),r.data(),128,neutral);
        for(int n=0;n<128;++n)failures+=l[n]!=(n==17?.25f:0.f)||r[n]!=(n==17?-.125f:0.f);
        for(bool initialBypass:{false,true}) {
            focus::Dynamics active,bypassed;active.prepare(float(rate));bypassed.prepare(float(rate));double expectedM=1.,expectedQ=initialBypass?0.:1.;
            for(std::size_t n=0;n<2048;++n) {
                focus::Parameters v;v.threshold=-37.f;v.output=17.f;v.speed=1.25f;v.mix=n<256?63.f:(n<1024?0.f:37.f);v.knee=focus::Knee::Hard;
                const bool requested=n<512?initialBypass:(n<1280?!initialBypass:initialBypass);auto w=v;w.bypass=requested;
                float al=float(.125*std::sin(2*pi*997*n/rate)),ar=float(.19*std::cos(2*pi*301*n/rate)),bl=al,br=ar;active.process(&al,&ar,1,v);bypassed.process(&bl,&br,1,w);
                expectedM+=(double(v.mix)*.01-expectedM)*active.controlSmoothing;expectedQ+=((requested?0.:1.)-expectedQ)*(requested?active.bypassSmoothing:active.controlSmoothing);
                // Independent compiler arithmetic may differ by O(eps); bounded-state
                // updates add <=8eps each and propagation is nonexpansive.
                const double bound=8.*eps*double(n+1);maxMError=std::max({maxMError,std::abs(active.mixBlend-expectedM),std::abs(bypassed.mixBlend-expectedM)});
                failures+=std::abs(active.mixBlend-expectedM)>bound||std::abs(bypassed.mixBlend-expectedM)>bound||std::abs(bypassed.blend-expectedQ)>bound;
                failures+=active.mixBlend!=bypassed.mixBlend||active.gain!=bypassed.gain||active.thresholdDrive!=bypassed.thresholdDrive||active.currentBandGains()!=bypassed.currentBandGains()||active.detectorEnvelopes()!=bypassed.detectorEnvelopes()||active.gainReductionDb()!=bypassed.gainReductionDb();
                for(std::size_t edge=0;edge<15;++edge)for(std::size_t j=0;j<3;++j){const auto& a=active.shelves[edge].sections[j];const auto& b=bypassed.shelves[edge].sections[j];failures+=a.c0!=b.c0||a.c1!=b.c1||a.c2!=b.c2||a.a1!=b.a1||a.a2!=b.a2||a.identity!=b.identity;failures+=a.x1!=b.x1||a.x2!=b.x2||a.e1!=b.e1||a.e2!=b.e2||a.unityRun!=b.unityRun||a.once!=b.once||a.seenActive!=b.seenActive;}
                failures+=!std::isfinite(al)||!std::isfinite(ar)||!std::isfinite(bl)||!std::isfinite(br);++independentSamples;
            }
        }
        // Exact zero Mix: output is wire; each shelf first SOS consumes input while all3SOS advance.
        d.reset();d.mixBlend=0.;p.mix=0.;
        std::array<focus::live::Shelf,15> rawReferences{};
        for(std::size_t edge=0;edge<15;++edge)rawReferences[edge].prepare(d.crossovers[edge],rate);
        for(int n=0;n<128;++n) {
            float x=float(.125*std::sin(2*pi*997*(n+1)/rate)),y=-.5f*x,xx=x,yy=y;
            d.process(&x,&y,1,p);failures+=x!=xx||y!=yy;
            for(std::size_t edge=0;edge<15;++edge) {
                auto& reference=rawReferences[edge];
                reference.setPoleRatio(d.sixthRoot(d.bandGain[edge+1]/d.bandGain[edge]));
                reference.process(double(xx),0);reference.process(double(yy),1);
                for(std::size_t j=0;j<3;++j) {
                    const auto& a=d.shelves[edge].sections[j];const auto& b=reference.sections[j];
                    failures+=a.x1!=b.x1||a.x2!=b.x2||a.e1!=b.e1||a.e2!=b.e2||a.unityRun!=b.unityRun||a.once!=b.once||a.seenActive!=b.seenActive;
                }
            }
            ++zeroWeightSamples;
        }
        d.reset();p.threshold=std::numeric_limits<float>::quiet_NaN();p.output=std::numeric_limits<float>::infinity();p.mix=-std::numeric_limits<float>::infinity();p.speed=std::numeric_limits<float>::quiet_NaN();l.fill(.1f);r.fill(-.05f);l[0]=p.threshold;r[0]=p.output;d.process(l.data(),r.data(),128,p);for(int n=0;n<128;++n){failures+=!std::isfinite(l[n])||!std::isfinite(r[n]);finiteSamples+=2;}
    }
    std::cout.precision(17);std::cout<<"{\"all_pass\":"<<(failures?"false":"true")<<",\"failures\":"<<failures<<",\"static_control_rows\":"<<staticRows<<",\"constant_frequency_checks\":"<<frequencyChecks<<",\"max_complex_response_error\":"<<maxResponseError<<",\"max_roundoff_bound_fraction\":"<<maxBoundFraction<<",\"max_first_sample_error\":"<<maxFirstError<<",\"finite_channel_samples\":"<<finiteSamples<<",\"block_comparisons\":"<<partitions<<",\"independent_Mix_Bypass_samples\":"<<independentSamples<<",\"max_independent_Mix_recurrence_error\":"<<maxMError<<",\"exact_zero_Mix_causal_samples\":"<<zeroWeightSamples<<",\"reset_replays\":"<<resets<<",\"zero_calls\":"<<zeroCalls<<",\"input_relative_onset_API0_cases\":"<<onsets<<"}\n";return failures?1:0;
}
