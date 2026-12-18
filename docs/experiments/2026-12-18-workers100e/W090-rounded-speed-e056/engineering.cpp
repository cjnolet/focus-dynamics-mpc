#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <cstdio>
#define private public
#include <focus/dynamics.hpp>
#undef private
int main() {
    std::uint64_t coefficients=0, domain=0, cache=0, failures=0;
    for (float rate : {8000.f,44100.f,48000.f,88200.f,96000.f,192000.f}) {
        focus::LiveDynamics c; c.prepare(rate);
        for (unsigned n=1;n<=400;++n) {
            c.setDesiredSpeed(float(n));
            for (std::size_t b=0;b<c.bands;++b) {
                const float a=c.attackTable[b][n-1],r=c.releaseTable[b][n-1];
                coefficients+=2;
                failures+=std::memcmp(&a,&c.attackCoeff[b],sizeof(float))!=0;
                failures+=std::memcmp(&r,&c.releaseCoeff[b],sizeof(float))!=0;
            }
        }
        auto check = [&](float v) {
            c.setDesiredSpeed(v);
            const double norm=double(float(std::log(double(v))/std::log(400.)));
            const double physical=std::exp(norm*std::log(400.));
            const auto i=std::size_t(std::clamp(std::floor(physical+.5),1.,400.))-1;
            ++domain; ++cache;
            failures+=i>=400 || c.desiredSpeed!=v;
            for (std::size_t b=0;b<c.bands;++b) {
                failures+=!(std::isfinite(c.attackCoeff[b])&&c.attackCoeff[b]>0.f&&c.attackCoeff[b]<=1.f);
                failures+=!(std::isfinite(c.releaseCoeff[b])&&c.releaseCoeff[b]>0.f&&c.releaseCoeff[b]<=1.f);
                failures+=c.attackCoeff[b]!=c.attackTable[b][i] || c.releaseCoeff[b]!=c.releaseTable[b][i];
            }
        };
        for (unsigned n=0;n<=39900;++n) check(1.f+.01f*float(n));
        for (unsigned n=1;n<400;++n) {
            const float h=float(n)+.5f;
            check(std::nextafter(h,0.f)); check(h); check(std::nextafter(h,400.f));
        }
    }
    std::printf("{\"integer_coefficient_comparisons\":%llu,\"domain_speed_checks\":%llu,\"physical_cache_checks\":%llu,\"failures\":%llu}\n",coefficients,domain,cache,failures);
    return failures?1:0;
}
