// Focus-owned full-control preservation recipe. Integer/bit-derived inputs are
// invariant under the campaign's compiler-policy trials; no input libm calls.
#include <focus/dynamics.hpp>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
template<class T> void emit(T x) {
    if (!std::isfinite(double(x))) std::abort();
    std::fwrite(&x,sizeof(x),1,stdout);
}
float fromBits(std::uint32_t bits) { float value; std::memcpy(&value,&bits,sizeof(value)); return value; }
void authority(focus::Dynamics& dsp) {
    float raw=0.;double exact=0.;
    const bool valid=dsp.quickMatchOutputState(raw,exact);emit(int(valid));
    if(valid){emit(raw);emit(exact);}
    emit(dsp.quickMatchOffsetDb());
}
int main(int argc,char**argv) {
    const float rate=argc>1?std::strtof(argv[1],nullptr):48000.f;
    const int block=argc>2?std::atoi(argv[2]):128;
    if(block<1||block>511)return 2;
    focus::Dynamics dsp;dsp.prepare(rate);
    std::array<float,511> left{},right{};
    std::uint32_t rng=0x35fc721u,clock=0;
    constexpr float thresholds[4]={0.f,-12.f,-24.f,-48.f};
    constexpr float speeds[4]={1.f,10.f,33.333f,400.f};
    constexpr float frequencies[5]={20.f,50.f,83.f,895.f,20000.f};
    for(int phase=0;phase<22;++phase) {
        std::fprintf(stderr,"grid phase=%d rate=%.0f block=%d\n",phase,double(rate),block);
        if(phase==10)dsp.reset();
        if(phase==20)dsp.prepare(rate==44100.f?96000.f:44100.f);
        focus::Parameters p;
        p.threshold=thresholds[phase%4];p.speed=speeds[phase%4];
        p.priority_type=static_cast<focus::PriorityType>(phase%3);
        p.priority_freq=frequencies[phase%5];p.priority=phase%2?18.f:-18.f;
        p.tilt=phase%2?-12.f:12.f;p.auto_gain=phase%3!=1;
        p.knee=phase%2?focus::Knee::Hard:focus::Knee::Soft;
        // Compare audio arithmetic at physical gains supported by BOTH
        // revisions. Current-only range/clamp contracts live in gain_range.cpp.
        p.output=phase%3==0?12.f:phase%3==1?-30.f:0.f;
        p.mix=phase%4==0?0.f:phase%4==1?37.f:100.f;
        p.bypass=phase==8;p.priority_on_off=phase!=11;
        if(phase==0){p=focus::Parameters{};}
        if(phase==1||phase==2){p.threshold=-48.f;p.mix=100.f;}
        if(phase==5){p.threshold=-48.f;p.speed=1.f;p.priority=8.8f;p.priority_freq=83.f;p.tilt=0.;p.mix=100.;}
        if(phase==6){p.threshold=-48.f;p.speed=10.f;p.priority=-.9f;p.priority_freq=895.f;p.tilt=0.;p.mix=100.;}
        if(phase==12){p.mix=-0.f;p.output=-0.f;p.priority=-0.f;p.tilt=-0.f;}
        if(phase==13){const float nan=fromBits(0x7fc02345u);p.threshold=p.output=p.priority=p.speed=p.mix=p.priority_freq=nan;p.tilt=std::numeric_limits<float>::infinity();}
        if(phase==14){p.bypass=false;p.output=0.f;p.mix=100.f;dsp.applyQuickMatch(p);emit(p.output);authority(dsp);}
        if(phase==15||phase==16){p.output=.1f;p.mix=100.f;p.auto_gain=false;p.threshold=-48.f;}
        if(phase==21){p.threshold=-90.f;p.output=12.f;p.speed=900.f;p.priority=99.f;p.tilt=-99.f;p.mix=190.f;p.priority_freq=30000.f;}
        const int frames=(phase==0||phase==19)?8192:4096;
        for(int at=0;at<frames;at+=block) {
            const int n=std::min(block,frames-at);
            for(int i=0;i<n;++i,++clock) {
                rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;
                const int noiseL=int(rng&65535)-32768;
                rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;
                const int noiseR=int(rng&65535)-32768;
                const unsigned ramp=(clock*23u)&4095u;
                const int tri=int(ramp<2048u?ramp:4096u-ramp)-1024;
                left[i]=float(noiseL+tri*16)*0x1p-17f;
                right[i]=float(noiseR-tri*8)*0x1p-17f;
                if(phase==17){left[i]*=32.f;right[i]*=32.f;}
                if(phase==18){left[i]=fromBits((rng&65535u)|0x80000000u);right[i]=fromBits(rng&65535u);}
                if(phase==19){left[i]=-0.f;right[i]=0.f;}
                if(phase==13 && i%17==0){left[i]=fromBits(0x7fc01234u);right[i]=-std::numeric_limits<float>::infinity();}
            }
            if(phase==15||phase==16) {
                const double db=(phase==15?.101:.104)+((at/block)&1)*.002;
                dsp.process(left.data(),right.data(),std::size_t(n),p,{db});
            } else dsp.process(left.data(),right.data(),std::size_t(n),p);
            for(int i=0;i<n;++i){emit(left[i]);emit(right[i]);}
            if((at/block)%16==0){
                for(auto v:dsp.detectorEnvelopes())emit(v);
                for(auto v:dsp.currentBandGains())emit(v);
                for(auto v:dsp.gainReductionDb())emit(v);
                authority(dsp);
            }
        }
    }
    emit(dsp.latencySamples());
}
