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
    std::uint64_t failures=0, enabled=0, disabled=0, responseChecks=0, recurrenceChecks=0, clampSamples=0;
    double maxDCError=0.,maxNotchResponse=0.,maxRecurrenceError=0.;
    int blockComparisons=0,resetReplays=0,neutralCases=0,activeCases=0,edgeCases=0;
    constexpr double pi=3.1415926535897932384626433832795;
    for(int rate:{8000,44100,48000,88200,96000,192000}) {
        focus::Dynamics d;d.prepare(float(rate));
        for(std::size_t b=0;b<16;++b) {
            auto f=d.rectifierNotch[b];
            failures+=f.s1!=0.||f.s2!=0.;
            if(!f.enabled) {++disabled;failures+=f.process(.25)!=.25;continue;}
            ++enabled;
            const double radius=std::sqrt(f.a2);
            failures+=!(radius>0.&&radius<1.)||!std::isfinite(f.b0)||!std::isfinite(f.b1)||!std::isfinite(f.a1);
            const double dc=(f.b0+f.b1+f.b2)/(1.+f.a1+f.a2);
            maxDCError=std::max(maxDCError,std::abs(dc-1.));
            failures+=std::abs(dc-1.)>2e-9;++responseChecks;
            const double alias=std::abs(std::remainder(2.*double(d.frequency[b]),double(rate)));
            const auto z=std::polar(1.,-2.*pi*alias/rate);
            const double h=std::abs((f.b0+f.b1*z+f.b2*z*z)/(1.+f.a1*z+f.a2*z*z));
            maxNotchResponse=std::max(maxNotchResponse,h);failures+=h>2e-9;++responseChecks;
            double x1=0.,x2=0.,y1=0.,y2=0.,peak=0.;
            for(int n=0;n<257;++n) {
                const double x=(n%79==0?.8:std::abs(.25*std::sin(2.*pi*997.*n/rate)));
                const double y=f.b0*x+f.b1*x1+f.b2*x2-f.a1*y1-f.a2*y2;
                const double expected=std::max(0.,y),actual=f.process(x);
                peak=std::max(peak,std::abs(y));
                const double error=std::abs(expected-actual);
                maxRecurrenceError=std::max(maxRecurrenceError,error);
                failures+=error>2e-11*(1.+peak)||!std::isfinite(actual)||actual<0.;
                clampSamples+=y<0.;++recurrenceChecks;
                x2=x1;x1=x;y2=y1;y1=y;
            }
            f.reset();failures+=f.s1!=0.||f.s2!=0.;
        }
        focus::Parameters p;p.threshold=-42.f;p.output=-12.f;p.auto_gain=false;p.speed=1.f;p.knee=focus::Knee::Hard;
        constexpr std::size_t N=1536;
        std::array<float,N> left{},right{};
        for(std::size_t n=0;n<N;++n) {
            left[n]=float(.25*std::sin(2.*pi*997.*n/rate));
            right[n]=float(.19*std::sin(2.*pi*301.*n/rate));
        }
        auto a=left,b=right;d.process(a.data(),b.data(),N,p);
        for(std::size_t n=0;n<N;++n)failures+=!std::isfinite(a[n])||!std::isfinite(b[n]);
        for(std::size_t band=0;band<16;++band)failures+=!std::isfinite(d.energy[band])||d.energy[band]<0.||!std::isfinite(d.bandGain[band])||d.bandGain[band]<=0.||d.bandGain[band]>1.f;
        for(std::size_t block:{1,37,128}) {
            focus::Dynamics q;q.prepare(float(rate));auto c=left,e=right;
            for(std::size_t n=0;n<N;n+=block)q.process(c.data()+n,e.data()+n,std::min(block,N-n),p);
            failures+=std::memcmp(a.data(),c.data(),sizeof(a))!=0||std::memcmp(b.data(),e.data(),sizeof(b))!=0;++blockComparisons;
        }
        d.reset();auto c=left,e=right;d.process(c.data(),e.data(),N,p);
        failures+=std::memcmp(a.data(),c.data(),sizeof(a))!=0||std::memcmp(b.data(),e.data(),sizeof(b))!=0;++resetReplays;
        d.reset();
        for(std::size_t band=0;band<16;++band)failures+=d.energy[band]!=0.||d.bandGain[band]!=1.f||d.rectifierNotch[band].s1!=0.||d.rectifierNotch[band].s2!=0.;
        std::array<float,128> l{},r{};l[17]=.25f;r[17]=-.125f;
        focus::Parameters neutral;neutral.auto_gain=false;neutral.threshold=0.f;neutral.knee=focus::Knee::Hard;
        d.process(l.data(),r.data(),128,neutral);
        for(int n=0;n<128;++n)failures+=l[n]!=(n==17?.25f:0.f)||r[n]!=(n==17?-.125f:0.f);
        failures+=d.latencySamples()!=0||focus::Dynamics::latencyForSampleRate(float(rate))!=0;++neutralCases;
        d.reset();l.fill(0.f);r.fill(0.f);l[17]=.25f;r[17]=-.125f;
        d.process(l.data(),r.data(),128,p);
        int first=-1;for(int n=0;n<128;++n) {failures+=!std::isfinite(l[n])||!std::isfinite(r[n]);if(first<0&&(l[n]!=0.f||r[n]!=0.f))first=n;}
        failures+=first!=17||d.latencySamples()!=0;++activeCases;
        for(int edge=0;edge<2;++edge) {
            focus::Dynamics::RectifierNotch q;q.prepare(edge?double(rate)*.5:100.,edge?100.:0.,rate);
            failures+=q.enabled||q.process(.25)!=.25||q.s1!=0.||q.s2!=0.;++edgeCases;
        }
    }
    failures+=clampSamples==0||enabled==0||disabled==0;
    std::cout.precision(17);
    std::cout<<"{\"all_pass\":"<<(failures?"false":"true")<<",\"failures\":"<<failures
        <<",\"enabled_rate_bands\":"<<enabled<<",\"disabled_rate_bands\":"<<disabled
        <<",\"DC_and_notch_response_checks\":"<<responseChecks<<",\"max_DC_error\":"<<maxDCError
        <<",\"max_notch_response\":"<<maxNotchResponse<<",\"DF1_DF2_checks\":"<<recurrenceChecks
        <<",\"max_recurrence_error\":"<<maxRecurrenceError<<",\"negative_unclamped_forcing_samples\":"<<clampSamples
        <<",\"block_comparisons\":"<<blockComparisons<<",\"reset_replays\":"<<resetReplays
        <<",\"neutral_onset_API0_cases\":"<<neutralCases<<",\"active_onset_API0_cases\":"<<activeCases
        <<",\"edge_passthrough_cases\":"<<edgeCases<<"}\n";
    return failures?1:0;
}
