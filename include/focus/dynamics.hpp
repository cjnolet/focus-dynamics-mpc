#pragma once
#include <array>
#include <algorithm>
#include <cmath>
#include <cstddef>

namespace focus {
struct Parameters {
    float amount = 0.4f, tilt = 0.f, mix = 1.f;
    float inputDb = 0.f, outputDb = 0.f;
    bool hard = false, delta = false;
};

class Dynamics {
public:
    static constexpr std::size_t bands = 24;
    void prepare(float sampleRate) noexcept {
        sr = std::clamp(sampleRate, 8000.f, 192000.f);
        for (std::size_t i=0;i<bands-1;++i) {
            float f=30.f*std::pow(std::min(18000.f,sr*.45f)/30.f,float(i)/float(bands-2));
            pole[i]=1.f-std::exp(-6.283185307f*f/sr);
        }
        state={}; energy={}; reduction={}; slow={};
    }
    void process(float* left,float* right,std::size_t n,Parameters p) noexcept {
        const float amount=std::clamp(p.amount,0.f,1.f);
        const float mix=std::clamp(p.mix,0.f,1.f);
        const float in=std::pow(10.f,std::clamp(p.inputDb,-24.f,24.f)/20.f);
        const float out=std::pow(10.f,std::clamp(p.outputDb,-24.f,24.f)/20.f);
        const float attack=coeff(p.hard?0.003f:0.015f), release=coeff(p.hard?0.06f:0.18f);
        const float baseline=coeff(0.8f);
        for(std::size_t s=0;s<n;++s) {
            float x[2]={left[s]*in,right[s]*in};
            float b[2][bands]{};
            for(int c=0;c<2;++c) {
                float prev=0;
                for(std::size_t i=0;i<bands-1;++i) {
                    auto& z=state[c][i];
                    z+=pole[i]*(x[c]-z);
                    b[c][i]=z-prev; prev=z;
                }
                b[c][bands-1]=x[c]-prev;
            }
            float wet[2]={};
            for(std::size_t i=0;i<bands;++i) {
                float e=.5f*(b[0][i]*b[0][i]+b[1][i]*b[1][i]);
                energy[i]+=(e-energy[i])*(e>energy[i]?attack:release);
                slow[i]+=baseline*(energy[i]-slow[i]);
            }
            for(std::size_t i=0;i<bands;++i) {
                float neighbor=(slow[i?i-1:i]+slow[std::min(i+1,bands-1)])*.5f;
                float excess=10.f*std::log10((energy[i]+1e-10f)/(neighbor+1e-10f));
                float bias=std::clamp(p.tilt,-1.f,1.f)*(2.f*float(i)/float(bands-1)-1.f)*4.f;
                float target=std::clamp((excess+bias-3.f)*amount*.65f,0.f,12.f);
                reduction[i]+=(target-reduction[i])*(target>reduction[i]?attack:release);
                float g=std::pow(10.f,-reduction[i]/20.f);
                if(amount==0.f) g=1.f;
                for(int c=0;c<2;++c) wet[c]+=b[c][i]*g;
            }
            left[s]=out*(p.delta?mix*(x[0]-wet[0]):x[0]+mix*(wet[0]-x[0]));
            right[s]=out*(p.delta?mix*(x[1]-wet[1]):x[1]+mix*(wet[1]-x[1]));
        }
    }
    // Read only on audio thread; host must publish a synchronized copy for UI.
    const std::array<float,bands>& gainReductionDb() const noexcept {return reduction;}
private:
    float coeff(float seconds) const noexcept {return 1.f-std::exp(-1.f/(sr*seconds));}
    float sr=48000.f;
    std::array<float,bands-1> pole{};
    std::array<std::array<float,bands-1>,2> state{};
    std::array<float,bands> energy{},slow{},reduction{};
};
}
