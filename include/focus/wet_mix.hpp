#pragma once
#include <cmath>
#include <cstdint>

namespace focus {
// Empirical IDX wet-gain and Mix control response. Both smooth in linear
// amplitude/value; Output and automatic makeup affect the wet branch only.
class WetMix {
public:
    void prepare(float sampleRate,std::uint32_t controlBlock) noexcept {
        smoothing=1.-std::exp(-1./(.02*double(sampleRate)));
        controlMask=controlBlock-1;
        blockDecay=std::exp(-double(controlBlock)/(.02*double(sampleRate)));
        reset();
    }
    void reset() noexcept {
        gain=blend=1.;gainTarget=blendTarget=1.f;limiterBlend=1.f;clock=0;
    }
    float blendValue() const noexcept {return limiterBlend;}
    float apply(float dry,float wet) const noexcept {
        return dry+static_cast<float>(blend)*(static_cast<float>(gain)*wet-dry);
    }
    void advance(float desiredGain,float desiredMix) noexcept {
        // Targets are sampled at the end of the measured native control block.
        // Advancing after audio makes its first ramped sample the next sample.
        if((clock&controlMask)==controlMask) {gainTarget=desiredGain;blendTarget=desiredMix;
            limiterBlend=static_cast<float>(double(blendTarget)+(blend-double(blendTarget))*blockDecay);}
        gain+=(double(gainTarget)-gain)*smoothing;
        blend+=(double(blendTarget)-blend)*smoothing;
        if(std::abs(double(gainTarget)-gain)<1e-12) gain=gainTarget;
        if(std::abs(double(blendTarget)-blend)<1e-12) blend=blendTarget;
        ++clock;
    }
private:
    double gain=1.,blend=1.,smoothing=0.,blockDecay=0.;
    float gainTarget=1.f,blendTarget=1.f,limiterBlend=1.f;
    std::uint32_t clock=0,controlMask=127;
};
}
