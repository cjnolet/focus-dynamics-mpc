#pragma once
#include <array>
#include <algorithm>
#include <cmath>
#include <complex>
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace focus {
enum class Knee { Hard, Soft };
enum class PriorityType { Bell, LowShelf, HighShelf };

// Names and user-facing units match the IDX VST3 audio parameters.
struct Parameters {
    bool bypass = false;
    float threshold = 0.f;       // dB, -48 .. 0
    bool auto_gain = true;       // Manual / Auto
    float output = 0.f;          // dB, -30 .. 24
    float speed = 10.f;          // ms, 1 .. 400
    Knee knee = Knee::Soft;
    float priority = 0.f;        // dB, -18 .. 18
    float tilt = 0.f;            // dB, -12 .. 12
    float mix = 100.f;           // percent, 0 .. 100
    float priority_freq = 1000.f;// Hz, 20 .. 20000
    PriorityType priority_type = PriorityType::Bell;
    bool priority_on_off = true;
};

// Offline calibration constants, not additional user controls.
struct Calibration {
    float ratio = 0.7984393f;
    float threshold_offset = 0.0643509f;
    float release_multiplier = 1.f;
    float knee_width = 6.f;
};

class Dynamics {
public:
    static constexpr std::size_t bands = 24;
    void prepare(float sampleRate) noexcept {
        sr = std::clamp(sampleRate, 8000.f, 192000.f);
        // Tables keep transcendental functions out of the per-sample ARM loop.
        for(std::size_t i=0;i<logTable.size();++i)
            logTable[i]=std::log2(1.f+float(i)/256.f);
        for(std::size_t i=0;i<gainTable.size();++i)
            gainTable[i]=std::pow(10.f,-48.f*float(i)/1024.f/20.f);
        std::array<float,bands-1> cutoff{};
        for (std::size_t i=0;i<bands-1;++i) {
            cutoff[i]=30.f*std::pow(std::min(18000.f,sr*.45f)/30.f,float(i)/float(bands-2));
            pole[i]=1.f-std::exp(-6.283185307f*cutoff[i]/sr);
        }
        for(std::size_t i=0;i<bands;++i) {
            frequency[i]=i==0?15.f:(i==bands-1?std::sqrt(cutoff.back()*sr*.5f):std::sqrt(cutoff[i-1]*cutoff[i]));
            auto z=std::polar(1.f,-6.283185307f*frequency[i]/sr);
            auto lp=[&](std::size_t j) {return pole[j]/(1.f-(1.f-pole[j])*z);};
            auto response=i==0?lp(0):(i==bands-1?1.f-lp(i-1):lp(i)-lp(i-1));
            normalization[i]=1.f/std::max(std::norm(response),1e-8f);
        }
        state={}; energy={}; reduction={}; inputPower=outputPower=0.f;
    }
    void setCalibration(Calibration c) noexcept { calibration=c; }
    // Momentary input/output match action. Host publishes the changed Output value.
    void quickMatch(Parameters& p) const noexcept {
        if(inputPower>1e-12f && outputPower>1e-12f)
            p.output=std::clamp(p.output+10.f*std::log10(inputPower/outputPower),-30.f,24.f);
    }
    void process(float* left,float* right,std::size_t n,Parameters p) noexcept {
        if(p.bypass) return;
        const float mix=std::clamp(p.mix,0.f,100.f)*.01f;
        const float threshold=std::clamp(p.threshold,-48.f,0.f);
        const float speed=std::clamp(p.speed,1.f,400.f)*.001f;
        const float attack=coeff(speed), release=coeff(speed*calibration.release_multiplier);
        const float meter=coeff(.3f);
        const float makeup=p.auto_gain?std::max(0.f,(-threshold-2.4f)/4.14f):0.f;
        const float out=std::pow(10.f,(std::clamp(p.output,-30.f,24.f)+makeup)/20.f);
        const float limit=std::pow(10.f,-.01f/20.f);
        std::array<float,bands> thresholdDb{};
        const bool usePriority=p.priority_on_off && p.priority!=0.f;
        float priorityEnergy=0.f;
        for(std::size_t i=0;i<bands;++i) {
            float octaves=std::log2(frequency[i]/std::clamp(p.priority_freq,20.f,20000.f));
            float weight=std::exp(-.5f*octaves*octaves);
            if(p.priority_type==PriorityType::LowShelf) weight=1.f/(1.f+std::exp(2.f*octaves));
            if(p.priority_type==PriorityType::HighShelf) weight=1.f/(1.f+std::exp(-2.f*octaves));
            // Positive tilt lowers the low-frequency threshold (brighter output).
            float curve=std::clamp(p.tilt,-12.f,12.f)*std::clamp(octaves/5.f,-1.f,1.f);
            const float shape=usePriority?std::clamp(p.priority,-18.f,18.f)*weight:0.f;
            curve+=shape;
            if(usePriority) priorityEnergy+=std::pow(10.f,shape/10.f);
            thresholdDb[i]=threshold+curve+calibration.threshold_offset;
        }
        // Normalize the shaping energy, not the user parameter. Opposite shelf
        // shapes with opposite gains then define the same threshold curve.
        const float priorityNormalize=usePriority?10.f*std::log10(priorityEnergy/float(bands)):0.f;
        for(auto& thresholdValue:thresholdDb) thresholdValue-=priorityNormalize;
        for(std::size_t s=0;s<n;++s) {
            float x[2]={left[s],right[s]};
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
                float e=.5f*(b[0][i]*b[0][i]+b[1][i]*b[1][i])*normalization[i];
                energy[i]+=(e-energy[i])*(e>energy[i]?attack:release);
                float excess=powerDb(energy[i]+1e-12f)+3.0103f-thresholdDb[i];
                float compressed=std::max(0.f,excess);
                const float width=std::max(1.f,calibration.knee_width);
                if(p.knee==Knee::Soft && excess>-width*.5f && excess<width*.5f)
                    compressed=(excess+width*.5f)*(excess+width*.5f)/(2.f*width);
                float target=threshold==0.f?0.f:std::clamp(compressed*calibration.ratio,0.f,48.f);
                reduction[i]+=(target-reduction[i])*(target>reduction[i]?attack:release);
                float g=threshold==0.f?1.f:attenuation(reduction[i]);
                for(int c=0;c<2;++c) wet[c]+=b[c][i]*g;
            }
            left[s]=std::clamp(out*(x[0]+mix*(wet[0]-x[0])),-limit,limit);
            right[s]=std::clamp(out*(x[1]+mix*(wet[1]-x[1])),-limit,limit);
            inputPower+=meter*(.5f*(x[0]*x[0]+x[1]*x[1])-inputPower);
            outputPower+=meter*(.5f*(left[s]*left[s]+right[s]*right[s])-outputPower);
        }
    }
    const std::array<float,bands>& gainReductionDb() const noexcept {return reduction;}
private:
    float powerDb(float power) const noexcept {
        std::uint32_t bits;
        std::memcpy(&bits,&power,sizeof(bits));
        const int exponent=int((bits>>23)&255)-127;
        const std::uint32_t mantissa=bits&0x7fffff;
        const auto index=mantissa>>15;
        const float fraction=float(mantissa&0x7fff)/32768.f;
        return 3.0102999566f*(float(exponent)+logTable[index]+fraction*(logTable[index+1]-logTable[index]));
    }
    float attenuation(float db) const noexcept {
        const float position=std::clamp(db,0.f,48.f)*(1024.f/48.f);
        const auto index=std::min(std::size_t(position),std::size_t(1023));
        return gainTable[index]+(position-float(index))*(gainTable[index+1]-gainTable[index]);
    }
    float coeff(float seconds) const noexcept {return 1.f-std::exp(-1.f/(sr*seconds));}
    float sr=48000.f, inputPower=0.f, outputPower=0.f;
    Calibration calibration{};
    std::array<float,bands-1> pole{};
    std::array<float,bands> frequency{},normalization{},energy{},reduction{};
    std::array<std::array<float,bands-1>,2> state{};
    std::array<float,257> logTable{};
    std::array<float,1025> gainTable{};
};
}
