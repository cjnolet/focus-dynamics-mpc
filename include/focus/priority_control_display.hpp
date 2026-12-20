#pragma once
#include "priority_curve.hpp"

// UI only: requested Priority control shape, anchored to its XY editing handle.
// This is neither the normalized per-band threshold nor measured gain reduction.
namespace focus::ui {
inline double priorityControlMagnitude(const priority::Stage& s,double hz) noexcept {
    if(!s.enabled || s.db==0.)return 1.;
    const double gain=std::pow(10.,s.db*.05),a=std::sqrt(gain),v=std::sqrt(a);
    const double q=(s.q*priority::qFactor)*priority::qFactor;
    // The editing curve follows its declared 20..20000 Hz handle. The audio
    // kernel separately clamps its corner to 55 Hz and samples 16 detector bands.
    const double r=hz/s.hz,negativeSquare=0.-r*r;
    const double nc=s.type==0?a/(q*.5):v/q;
    const double dc=s.type==0?1./(a*(q*.5)):1./(v*q);
    double nr,dr;
    if(s.type==0){nr=1.+negativeSquare;dr=1.+negativeSquare;}
    else if(s.type==1){nr=a+negativeSquare;dr=1./a+negativeSquare;}
    else{nr=1.+a*negativeSquare;dr=1.+negativeSquare/a;}
    const double ni=nc*r,di=dc*r,inv=1./(dr*dr+di*di);
    const double re=(dr*nr+di*ni)*inv,im=(dr*ni-di*nr)*inv;
    return std::sqrt(re*re+im*im);
}
inline double priorityControlProfile(double hz,double frequency,double gain,
                                     double tilt,int type,bool enabled) noexcept {
    auto stages=priority::defaults();
    stages[0].db=-tilt;stages[5].db=tilt;
    stages[1].db=gain;stages[1].hz=frequency;
    stages[1].type=std::clamp(type,0,2);stages[1].enabled=enabled;
    double magnitude=1.;
    for(const auto& stage:stages)magnitude*=priorityControlMagnitude(stage,hz);
    return 20.*std::log10(std::max(magnitude,1.e-30));
}
// Stable nearest-even policy for the small finite pixel-coordinate domain.
// Unlike nearbyint, the tie decision does not depend on the ambient rounding mode.
inline int priorityControlNearestEven(float value) noexcept {
    const double lower=std::floor(double(value));
    const double fraction=double(value)-lower;
    const auto integer=static_cast<int>(lower);
    return fraction<.5?integer:fraction>.5?integer+1:
        (integer%2==0?integer:integer+1);
}
template<std::size_t Points,std::size_t ColumnPixels=5>
inline std::size_t priorityControlColumn(float normalizedX) noexcept {
    static_assert(Points>0 && ColumnPixels>0,"a display needs columns and pixels");
    const float x=std::isfinite(normalizedX)?std::clamp(normalizedX,0.f,1.f):.5f;
    // Match the owned renderer's float multiply, 24px image offset, and
    // nearest-even placement. The volatile boundary prevents a fused multiply
    // subtraction from skipping the renderer's binary32 product rounding.
    const volatile float scaled=x*float(Points*ColumnPixels);
    const float left=scaled-12.f;
    const int center=priorityControlNearestEven(left)+12;
    return std::min(Points-1,static_cast<std::size_t>(std::max(center,0))/ColumnPixels);
}
template<std::size_t Points,std::size_t ColumnPixels=5>
inline std::array<float,Points> priorityControlCurve(float normalizedX,float normalizedY,
                                                    float tilt,int type,bool enabled) noexcept {
    static_assert(Points>0 && ColumnPixels>0,"a display needs columns and pixels");
    const auto unit=[](float v,double fallback){return std::isfinite(v)?std::clamp(double(v),0.,1.):fallback;};
    const double x=unit(normalizedX,.5),y=unit(normalizedY,.5);
    const double gain=-18.+36.*y,frequency=20.*std::pow(1000.,x);
    const double safeTilt=std::isfinite(tilt)?std::clamp(double(tilt),-12.,12.):0.;
    std::array<double,Points> raw{};std::array<float,Points> out{};
    for(std::size_t i=0;i<Points;++i)
        raw[i]=priorityControlProfile(20.*std::pow(1000.,(double(i)+.5)/Points),frequency,gain,safeTilt,type,enabled);
    // TUI renders separate full-width horizontal strips, not connecting lines.
    // Reference the strip under the renderer's rounded 24px bullseye center.
    // One common dB offset preserves frequency ratios before display clipping.
    const auto column=priorityControlColumn<Points,ColumnPixels>(float(x));
    const double reference=enabled?raw[column]:priorityControlProfile(1000.,frequency,0.,safeTilt,type,false);
    const double anchor=enabled?gain:0.;
    for(std::size_t i=0;i<Points;++i)out[i]=float(std::clamp(anchor+raw[i]-reference,-18.,18.));
    return out;
}
} // namespace focus::ui
