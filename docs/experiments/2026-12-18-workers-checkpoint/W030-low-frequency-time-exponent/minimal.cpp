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
#include "selected_beta.hpp"
int main() {
    long long failures=0, domain=0, high=0, tfchecks=0;int onset=0;
    for(int rate:{8000,44100,48000,88200,96000,192000}) {
        focus::Dynamics d;d.prepare(float(rate));
        for(std::size_t b=0;b<16;++b) {
            const float expected=selectedBeta==.5?std::max(1.f,std::sqrt(500.f/d.frequency[b])):
                std::max(1.f,float(std::pow(500.f/d.frequency[b],selectedBeta)));
            failures+=d.timeFactor[b]!=expected;++tfchecks;
            failures+=!std::isfinite(d.timeFactor[b])||d.timeFactor[b]<1.f;
            for(std::size_t k=0;k<400;++k) {
                const auto a=d.attackTable[b][k],r=d.releaseTable[b][k];
                failures+=!std::isfinite(a)||!std::isfinite(r)||!(a>0.f&&a<1.f&&r>0.f&&r<1.f);domain+=2;
                if(d.frequency[b]>=500.f) {
                    failures+=d.timeFactor[b]!=1.f;
                    const float originalAttack=float(1.-std::exp(-1./(double(rate)*double(k+1)*.001)));
                    const float originalRelease=float(1.-std::exp(-1./(double(rate)*std::max(10.,2.*double(k+1))*.001)));
                    failures+=std::memcmp(&a,&originalAttack,sizeof(float))!=0;
                    failures+=std::memcmp(&r,&originalRelease,sizeof(float))!=0;high+=2;
                }
            }
        }
        d.reset();focus::Parameters p;p.threshold=0;p.auto_gain=false;p.output=0;p.mix=100;
        std::array<float,128> l{},r{};l[17]=.25f;r[17]=-.125f;
        d.process(l.data(),r.data(),128,p);
        for(int i=0;i<128;++i)failures+=l[i]!=(i==17?.25f:0.f)||r[i]!=(i==17?-.125f:0.f);
        failures+=d.latencySamples()!=0;++onset;
    }
    std::cout<<"{\"all_pass\":"<<(failures?"false":"true")<<",\"failures\":"<<failures
        <<",\"time_factor_checks\":"<<tfchecks<<",\"finite_domain_coefficient_checks\":"<<domain
        <<",\"high_band_exact_coefficient_checks\":"<<high<<",\"neutral_onset_API0_cases\":"<<onset<<"}\n";
    return failures?1:0;
}
