#pragma once
#include <algorithm>
#include <cmath>

namespace focus {
// Owned scalar form of the independently established real-world round trip.
// The binary64 operation order preserves the piecewise scale at boundaries.
inline double buttonOutputTarget(double x) noexcept {
    if(!std::isfinite(x))return x;
    x=std::clamp(x,-60.,12.);
    if(x < -30.) {const double whole=std::floor(x);return whole+.1*std::floor((x-whole)*10.+.5);}
    double s;
    if(x<=-30.)s=0.;
    else if(x>=24.)s=1000.;
    else if(x==0.)s=500.;
    else if(x<0.)s=0.+((x-(-30.))*500.)/30.;
    else s=500.+((x-0.)*500.)/24.;
    s=std::clamp(s,0.,1000.);
    double v;
    if(s<=0.)v=-30.;
    else if(s>=1000.)v=24.;
    else if(s==500.)v=0.;
    else if(s<500.)v=-30.+((s-0.)*30.)/500.;
    else v=0.+((s-500.)*24.)/500.;
    const double i=std::floor(v);
    return i+.1*std::floor((v-i)*10.+.5);
}
}
