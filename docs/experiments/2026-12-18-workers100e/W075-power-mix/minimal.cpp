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
    double maxResponseError=0.,maxFirstError=0.,maxMixRecurrenceError=0.,maxResponseBound=0.,maxResponseBudgetFraction=0.;
    std::uint64_t scalarRows=0; double maxScalarError=0.;
    for(double m:{0.,.000001,.1,.37,.63,.9,.999999,1.})
      for(double g:{.03162277660168379,1.,15.848931924611133,500.})
        for(double raw:{1e-20,1e-6,.01,.1,.5,.9,1.}) {
            const double master=m==1.?g:1.-m+m*g;
            const double w=m*g/master;
            const double defined=m==1.?raw:std::sqrt((1.-w)+w*raw*raw);
            const double independent=std::hypot(std::sqrt(1.-w),std::sqrt(w)*raw);
            const double err=std::abs(defined-independent);
            maxScalarError=std::max(maxScalarError,err);
            failures+=err>64.*std::numeric_limits<double>::epsilon()*(1.+independent);
            failures+=!std::isfinite(defined)||defined<=0.||defined>1.||w<0.||w>1.||master<=0.;
            const double arithmetic=(1.-w)+w*raw;
            failures+=defined+64.*std::numeric_limits<double>::epsilon()<arithmetic;
            const float stored=float(defined);
            failures+=std::abs(double(stored)-independent)>2.*std::numeric_limits<float>::epsilon()*(1.+independent);
            failures+=(m==0.&&stored!=1.f)||(m==1.&&stored!=float(raw));
            ++scalarRows;
        }
    constexpr double pi=3.1415926535897932384626433832795;
    for(int rate:{8000,44100,48000,88200,96000,192000}) {
        for(float mix:{0.f,37.f,63.f,100.f}) for(float out:{-30.f,0.f,24.f}) for(auto knee:{focus::Knee::Hard,focus::Knee::Soft}) {
            focus::Dynamics d; d.prepare(float(rate));
            focus::Parameters p; p.threshold=-42.f;p.auto_gain=true;p.output=out;p.mix=mix;p.knee=knee;p.speed=1.f;
            d.mixBlend=double(mix)*.01;
            for(std::size_t j=0;j<16;++j)d.energy[j]=.1*std::pow(1.4,double(j));
            float l=.125f,r=-.0625f;
            d.process(&l,&r,1,p);
            const bool full=d.mixBlend==1.;
            const double master=full?d.gain:(1.-d.mixBlend)+d.mixBlend*d.gain;
            std::array<float,16> e=d.bandGain;
            if(!full)for(std::size_t j=0;j<16;++j) {
                const double weight=d.mixBlend*d.gain/master;
                const double raw=double(d.bandGain[j]);
                // Independent hypot form: sqrt((1-w)+w*a*a).
                const double independent=std::hypot(std::sqrt(1.-weight),std::sqrt(weight)*raw);
                const double defined=std::sqrt((1.-weight)+weight*raw*raw);
                failures+=std::abs(defined-independent)>64.*std::numeric_limits<double>::epsilon()*(1.+independent);
                e[j]=float(defined);
            }
            failures+=!std::isfinite(master)||master<=0.||d.mixBlend<0.||d.mixBlend>1.||d.blend<0.||d.blend>1.;
            std::array<double,3> omega={.005*2*pi,.07*2*pi,.31*2*pi};
            std::array<std::complex<double>,3> expected={master*double(e.back()),master*double(e.back()),master*double(e.back())};
            auto actual=expected;
            std::array<double,3> responseBudget={0.,0.,0.};
            double first=.125;
            for(std::size_t edge=0;edge<15;++edge) {
                const float ratio=d.sixthRoot(e[edge+1]/e[edge]);
                for(const auto& s:d.shelves[edge].sections) {
                    const double pole=s.zero*double(ratio),den=1.+pole*s.k+pole*pole;
                    // Independent full numerator coefficients, rather than residual differences.
                    const double b0=(1.+s.zero*s.k+s.zero*s.zero)/den;
                    const double b1=2.*(s.zero*s.zero-1.)/den;
                    const double b2=(1.-s.zero*s.k+s.zero*s.zero)/den;
                    const double a1=2.*(pole*pole-1.)/den,a2=(1.-pole*s.k+pole*pole)/den;
                    first*=s.identity?1.:(1.+s.c0);
                    for(std::size_t f=0;f<omega.size();++f) {
                        const auto z=std::polar(1.,-omega[f]);
                        const auto denominator=1.+a1*z+a2*z*z;
                        const auto expectedSection=(b0+b1*z+b2*z*z)/denominator;
                        const auto actualSection=1.+(s.c0+s.c1*z+s.c2*z*z)/(1.+s.a1*z+s.a2*z*z);
                        // <=64 real operations per coefficient/complex expression,
                        // plus factor8 for both independent rounded expressions.
                        const double delta=512.*std::numeric_limits<double>::epsilon()*(1.+std::abs(b0)+std::abs(b1)+std::abs(b2)+std::abs(a1)+std::abs(a2)+std::abs(s.c0)+std::abs(s.c1)+std::abs(s.c2));
                        const double margin=std::abs(denominator)-delta;
                        failures+=margin<=0.;
                        const double local=delta*(1.+std::abs(expectedSection))/std::max(margin,std::numeric_limits<double>::min());
                        responseBudget[f]=responseBudget[f]*std::abs(actualSection)+std::abs(expected[f])*local+
                            512.*std::numeric_limits<double>::epsilon()*(1.+std::abs(expected[f])*std::abs(expectedSection)+std::abs(actual[f])*std::abs(actualSection));
                        expected[f]*=expectedSection;
                        actual[f]*=actualSection;
                    }
                }
            }
            first*=e.back();
            const double y=full?std::clamp(.125+d.blend*(d.gain*first-.125),-.99,.99):std::clamp(.125+d.blend*(master*first-.125),-.99,.99);
            const double firstError=std::abs(double(l)-double(float(y)));
            maxFirstError=std::max(maxFirstError,firstError);failures+=firstError>2.*std::numeric_limits<float>::epsilon()*(1.+std::abs(y));
            for(std::size_t f=0;f<omega.size();++f) {
                const double err=std::abs(expected[f]-actual[f]);
                maxResponseError=std::max(maxResponseError,err);
                maxResponseBound=std::max(maxResponseBound,responseBudget[f]);
                maxResponseBudgetFraction=std::max(maxResponseBudgetFraction,err/responseBudget[f]);
                failures+=err>responseBudget[f];++frequencyChecks;
            }
            for(std::size_t j=0;j<16;++j)failures+=!std::isfinite(e[j])||e[j]<=0.f||e[j]>1.f||d.currentBandGains()[j]!=d.bandGain[j];
            ++staticRows;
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
                failures+=recurrenceError>recurrenceBound||active.mixBlend!=bypassed.mixBlend||bypassed.blend!=expectedQ;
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
        d.reset();p.threshold=std::numeric_limits<float>::quiet_NaN();p.output=std::numeric_limits<float>::infinity();p.mix=-std::numeric_limits<float>::infinity();
        p.speed=std::numeric_limits<float>::quiet_NaN();l.fill(.1f);r.fill(-.05f);l[0]=p.threshold;r[0]=p.output;
        d.process(l.data(),r.data(),128,p);
        for(int n=0;n<128;++n) {failures+=!std::isfinite(l[n])||!std::isfinite(r[n]);finiteSamples+=2;}
    }
    std::cout.precision(17);
    std::cout<<"{\"all_pass\":"<<(failures?"false":"true")<<",\"failures\":"<<failures
        <<",\"scalar_power_oracle_rows\":"<<scalarRows<<",\"max_scalar_power_error\":"<<maxScalarError
        <<",\"static_control_rows\":"<<staticRows<<",\"constant_frequency_checks\":"<<frequencyChecks
        <<",\"max_complex_response_bound\":"<<maxResponseBound<<",\"max_complex_budget_fraction\":"<<maxResponseBudgetFraction
        <<",\"max_complex_response_error\":"<<maxResponseError<<",\"max_first_float_error\":"<<maxFirstError
        <<",\"finite_channel_samples\":"<<finiteSamples<<",\"block_comparisons\":"<<partitions
        <<",\"independent_Mix_Bypass_samples\":"<<independentSamples
        <<",\"max_independent_Mix_recurrence_error\":"<<maxMixRecurrenceError
        <<",\"reset_replays\":"<<resets<<",\"zero_calls\":"<<zeroCalls<<",\"input_relative_onset_API0_cases\":"<<onsets<<"}\n";
    return failures?1:0;
}
