#include <algorithm>
#include <array>
#include <cmath>
#include <complex>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <iostream>
#include <vector>
#define private public
#include <focus/dynamics.hpp>
#undef private

int main() {
    std::uint64_t failures=0, domainChecks=0, resetChecks=0, blockChecks=0;
    int neutralCases=0, activeCases=0;
    std::cout.precision(17);
    std::cout << "{\"filters\":[";
    bool comma=false;
    for (int rate : {8000,44100,48000,88200,96000,192000}) {
        focus::Dynamics d;
        d.prepare(float(rate));
        for (std::size_t b=0;b<16;++b) {
            const auto& a=d.analysis[b];
            if (comma) std::cout << ',';
            comma=true;
            std::cout << "{\"rate\":" << rate << ",\"band\":" << b
                      << ",\"frequency\":" << d.frequency[b]
                      << ",\"original_lower\":" << (b?d.crossovers[b-1]:0.)
                      << ",\"original_upper\":" << (b+1<16?d.crossovers[b]:double(rate)*.5)
                      << ",\"mode\":" << int(a.mode)
                      << ",\"disabled\":" << (a.disabled?"true":"false")
                      << ",\"scale\":" << a.scale << ",\"sections\":[";
            for (std::size_t j=0;j<3;++j) {
                const auto& s=a.sections[j];
                if (j) std::cout << ',';
                std::cout << "{\"k\":" << s.k << ",\"a1\":" << s.a1
                          << ",\"a2\":" << s.a2 << ",\"a3\":" << s.a3 << '}';
                failures+=!std::isfinite(s.k)||!std::isfinite(s.a1)||!std::isfinite(s.a2)||!std::isfinite(s.a3);
                ++domainChecks;
                failures+=s.s1!=0.||s.s2!=0.;
                ++resetChecks;
            }
            std::cout << "]}";
            failures+=!std::isfinite(a.scale)||a.scale<=0.;
            ++domainChecks;
        }
        std::vector<float> inputL(1536),inputR(1536);
        for (int n=0;n<1536;++n) {
            inputL[n]=float(.29*std::sin(.073*n)+.07*std::cos(.23*n));
            inputR[n]=float(.23*std::cos(.041*n)-.05*std::sin(.19*n));
        }
        auto process=[&](int block) {
            d.reset();
            auto l=inputL,r=inputR;
            for (int segment=0;segment<3;++segment) {
                focus::Parameters p;
                p.threshold=segment==0?-42.f:(segment==1?-24.f:-48.f);
                p.speed=segment==0?1.f:(segment==1?400.f:1.371f);
                p.knee=segment==1?focus::Knee::Soft:focus::Knee::Hard;
                p.auto_gain=segment==2;
                p.output=segment==2?12.f:0.f;
                p.mix=segment==1?37.f:100.f;
                p.priority=segment==2?12.f:0.f;
                p.tilt=segment==2?-6.f:0.f;
                for (int at=segment*512;at<(segment+1)*512;at+=block) {
                    d.process(l.data()+at,r.data()+at,std::min(block,(segment+1)*512-at),p);
                    for (std::size_t b=0;b<16;++b) {
                        failures+=!std::isfinite(d.energy[b])||d.energy[b]<0.;
                        failures+=!std::isfinite(d.bandGain[b])||d.bandGain[b]<1e-20f||d.bandGain[b]>1.f;
                        ++domainChecks;
                    }
                }
            }
            for (int n=0;n<1536;++n) {
                failures+=!std::isfinite(l[n])||!std::isfinite(r[n]);
                ++domainChecks;
            }
            return std::make_pair(l,r);
        };
        const auto one=process(1), irregular=process(37), fixed=process(128), replay=process(128);
        for (const auto* value : {&irregular,&fixed,&replay}) {
            failures+=value->first!=one.first||value->second!=one.second;
            ++blockChecks;
        }
        d.reset();
        for (std::size_t b=0;b<16;++b) {
            failures+=d.energy[b]!=0.||d.bandGain[b]!=1.f;
            ++resetChecks;
            for (const auto& s:d.analysis[b].sections) {
                failures+=s.s1!=0.||s.s2!=0.;++resetChecks;
            }
        }
        for (bool active : {false,true}) {
            d.reset();
            std::array<float,128> l{},r{};
            l[17]=.25f;r[17]=-.125f;
            focus::Parameters p;
            p.threshold=active?-42.f:0.f;p.auto_gain=false;p.knee=focus::Knee::Hard;
            p.priority_on_off=false;p.speed=1.f;
            d.process(l.data(),r.data(),128,p);
            int first=-1;
            for (int n=0;n<128;++n) {
                failures+=!std::isfinite(l[n])||!std::isfinite(r[n]);
                if (first<0&&(l[n]!=0.f||r[n]!=0.f))first=n;
                if (!active)failures+=l[n]!=(n==17?.25f:0.f)||r[n]!=(n==17?-.125f:0.f);
            }
            failures+=first!=17||d.latencySamples()!=0||focus::Dynamics::latencyForSampleRate(float(rate))!=0;
            if (active)++activeCases;else ++neutralCases;
        }
    }
    std::cout << "],\"all_pass\":" << (failures?"false":"true")
              << ",\"failures\":" << failures << ",\"finite_domain_checks\":" << domainChecks
              << ",\"reset_checks\":" << resetChecks << ",\"bitexact_block_reset_comparisons\":" << blockChecks
              << ",\"neutral_onset17_API0_cases\":" << neutralCases
              << ",\"active_onset17_API0_cases\":" << activeCases << "}\n";
    return failures?1:0;
}
