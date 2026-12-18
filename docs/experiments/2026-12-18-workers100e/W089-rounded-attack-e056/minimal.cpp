#include <algorithm>
#include <array>
#include <cmath>
#include <complex>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <limits>
#include <vector>
#define private public
#include <focus/dynamics.hpp>
#undef private

static bool same(float a, float b) { return std::memcmp(&a, &b, sizeof(a)) == 0; }
static double physical(float value) {
    const double normalized = double(float(std::log(double(value))/std::log(400.)));
    return std::exp(normalized*std::log(400.));
}
static std::size_t indexFor(float value) {
    return std::size_t(std::clamp(std::floor(physical(value)+.5),1.,400.))-1;
}

int main() {
    std::uint64_t failures=0, integerChecks=0, fractionalChecks=0, domainChecks=0;
    std::uint64_t cacheChecks=0, resetChecks=0, blockChecks=0, onsetChecks=0, sanitizedChecks=0;
    std::cout.precision(17);
    for (int rate : {8000,44100,48000,88200,96000,192000}) {
        focus::Dynamics d;
        d.prepare(float(rate));
        for (unsigned k=1; k<=400; ++k) {
            d.setDesiredSpeed(float(k));
            const auto i=std::size_t(k-1), next=std::min(std::size_t(399),i+1);
            const float t=0.f;
            for (std::size_t b=0; b<d.bands; ++b) {
                const float a=d.attackTable[b][i]+t*(d.attackTable[b][next]-d.attackTable[b][i]);
                const float r=d.releaseTable[b][i]+t*(d.releaseTable[b][next]-d.releaseTable[b][i]);
                failures+=!same(a,d.attackCoeff[b]);
                failures+=!same(r,d.releaseCoeff[b]);
                integerChecks+=2;
            }
            failures+=!same(d.desiredSpeed,float(k)); ++cacheChecks;
        }
        std::vector<float> values={1.f,400.f,1.499f,1.501f,2.499f,2.501f,3.499f,3.501f};
        for (int k=1; k<400; ++k) {
            const float half=float(k)+.5f;
            values.push_back(std::nextafter(half,0.f));
            values.push_back(half);
            values.push_back(std::nextafter(half,400.f));
        }
        for (float v : values) {
            const auto selected=indexFor(v);
            failures+=selected>399; ++domainChecks;
            d.setDesiredSpeed(v);
            const float at=v-1.f;
            const auto i=std::size_t(at), next=std::min(std::size_t(399),i+1);
            const float t=at-float(i);
            for (std::size_t b=0; b<d.bands; ++b) {
                const float a=d.attackTable[b][selected];
                const float r=d.releaseTable[b][i]+t*(d.releaseTable[b][next]-d.releaseTable[b][i]);
                failures+=!same(a,d.attackCoeff[b]);
                failures+=!same(r,d.releaseCoeff[b]); fractionalChecks+=2;
                failures+=!std::isfinite(d.attackCoeff[b])||!std::isfinite(d.releaseCoeff[b]);
                failures+=d.attackCoeff[b]<=0.f||d.attackCoeff[b]>1.f||d.releaseCoeff[b]<=0.f||d.releaseCoeff[b]>1.f;
                domainChecks+=2;
            }
            failures+=!same(v,d.desiredSpeed); ++cacheChecks;
            const auto attacks=d.attackCoeff, releases=d.releaseCoeff;
            d.setDesiredSpeed(v);
            failures+=attacks!=d.attackCoeff||releases!=d.releaseCoeff||!same(v,d.desiredSpeed); ++cacheChecks;
        }
        std::vector<float> inL(1536),inR(1536);
        for (int n=0; n<1536; ++n) {
            inL[n]=float(.29*std::sin(.073*n)+.07*std::cos(.23*n));
            inR[n]=float(.23*std::cos(.041*n)-.05*std::sin(.19*n));
        }
        auto process=[&](int block) {
            d.reset();
            auto l=inL,r=inR;
            for (int segment=0; segment<3; ++segment) {
                focus::Parameters p;
                p.threshold=segment==0?-42.f:(segment==1?-24.f:-48.f);
                p.speed=segment==0?1.5f:(segment==1?5.501f:399.5f);
                p.knee=segment==1?focus::Knee::Soft:focus::Knee::Hard;
                p.auto_gain=segment==2;p.output=segment==2?12.f:0.f;
                p.mix=segment==1?37.f:100.f;p.priority=segment==2?12.f:0.f;p.tilt=segment==2?-6.f:0.f;
                const float originalSpeed=p.speed;
                for (int at=segment*512; at<(segment+1)*512; at+=block)
                    d.process(l.data()+at,r.data()+at,std::min(block,(segment+1)*512-at),p);
                failures+=!same(p.speed,originalSpeed); ++cacheChecks;
            }
            for (int n=0; n<1536; ++n) {
                failures+=!std::isfinite(l[n])||!std::isfinite(r[n]); ++domainChecks;
            }
            return std::make_pair(l,r);
        };
        const auto one=process(1), irregular=process(37), fixed=process(128), repeat=process(128);
        for (const auto* result : {&irregular,&fixed,&repeat}) {
            failures+=result->first!=one.first||result->second!=one.second; ++blockChecks;
        }
        d.reset();failures+=d.desiredSpeed!=-1.f||d.initialized;resetChecks+=2;
        for (std::size_t b=0; b<d.bands; ++b) {
            failures+=d.energy[b]!=0.||d.bandGain[b]!=1.f;resetChecks+=2;
        }
        for (float raw : {-4.f,0.f,401.f,std::numeric_limits<float>::infinity(),
                          -std::numeric_limits<float>::infinity(),std::numeric_limits<float>::quiet_NaN()}) {
            d.reset();std::array<float,32> l{},r{};l[17]=.25f;r[17]=-.125f;
            focus::Parameters p;p.speed=raw;p.threshold=-42.f;p.auto_gain=false;
            d.process(l.data(),r.data(),l.size(),p);
            const float expected=std::isfinite(raw)?std::clamp(raw,1.f,400.f):10.f;
            failures+=!same(expected,d.desiredSpeed);++sanitizedChecks;
        }
        for (bool active : {false,true}) {
            d.reset();std::array<float,128> l{},r{};l[17]=.25f;r[17]=-.125f;
            focus::Parameters p;p.threshold=active?-42.f:0.f;p.auto_gain=false;p.knee=focus::Knee::Hard;
            p.priority_on_off=false;p.speed=1.5f;
            d.process(l.data(),r.data(),l.size(),p);
            int first=-1;
            for (int n=0;n<128;++n) {
                failures+=!std::isfinite(l[n])||!std::isfinite(r[n]);
                if (first<0&&(l[n]!=0.f||r[n]!=0.f))first=n;
                if (!active)failures+=l[n]!=(n==17?.25f:0.f)||r[n]!=(n==17?-.125f:0.f);
            }
            failures+=first!=17||d.latencySamples()!=0||focus::Dynamics::latencyForSampleRate(float(rate))!=0;
            ++onsetChecks;
        }
    }
    std::cout << "{\"all_pass\":" << (failures?"false":"true") << ",\"failures\":" << failures
              << ",\"integer_coefficient_bit_checks\":" << integerChecks
              << ",\"fractional_attack_round_release_linear_checks\":" << fractionalChecks
              << ",\"finite_domain_checks\":" << domainChecks << ",\"cache_physical_value_checks\":" << cacheChecks
              << ",\"reset_checks\":" << resetChecks << ",\"block_reset_bitexact_comparisons\":" << blockChecks
              << ",\"signal_onset17_API0_cases\":" << onsetChecks << ",\"sanitized_speed_checks\":" << sanitizedChecks
              << ",\"public_mapping_examples\":[";
    bool comma=false;
    for (float v : {1.499f,1.5f,1.501f,2.5f,3.5f,5.5f,10.5f,399.5f}) {
        if(comma)std::cout<<',';comma=true;
        std::cout << "{\"physical_float\":" << v << ",\"normalized_float\":"
                  << double(float(std::log(double(v))/std::log(400.)))
                  << ",\"public_reconstructed_double\":" << physical(v)
                  << ",\"selected_ms\":" << (indexFor(v)+1) << '}';
    }
    std::cout << "]}\n";
    return failures?1:0;
}
