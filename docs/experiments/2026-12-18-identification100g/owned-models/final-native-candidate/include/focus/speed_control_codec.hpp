#pragma once
#include <algorithm>
#include <cmath>
namespace focus {
// Wrapper-owned public normalized control interpretation, not physical DSP.
class NativeSpeedControlCodec {
public:
    NativeSpeedControlCodec() noexcept { reset(); }
    void reset() noexcept {
        physical_=10.; coefficient_=10.; frameworkState_=inverse(10.);
        shellState_=frameworkState_; haveNormalized_=false;
    }
    float fromNormalized(float normalized) noexcept {
        if(!std::isfinite(normalized)) return float(coefficient_);
        normalized=std::clamp(normalized,0.f,1.f);
        if(haveNormalized_ && normalized==normalized_) return float(coefficient_);
        normalized_=normalized;haveNormalized_=true;
        const double state=std::clamp(double(normalized)*1000.,0.,1000.);
        if(std::abs(state-shellState_)<.01) return float(coefficient_);
        shellState_=state;
        if(state==frameworkState_)return float(coefficient_);
        frameworkState_=state;
        const double previous=physical_;
        if(inverse(physical_)!=state) {
            const double value=std::pow(std::pow(400.,.001),state);
            const double integer=std::floor(value);
            physical_=integer+std::floor((value-integer)+.5);
        }
        if(std::abs(physical_-previous)>=1.e-10)coefficient_=physical_;
        return float(coefficient_);
    }
    double currentPhysical() const noexcept{return coefficient_;}
private:
    static double inverse(double physical) noexcept {
        return std::log(physical)/std::log(std::pow(400.,.001));
    }
    double physical_=10.,coefficient_=10.,frameworkState_=0.,shellState_=0.;
    float normalized_=0.f;bool haveNormalized_=false;
};
}
