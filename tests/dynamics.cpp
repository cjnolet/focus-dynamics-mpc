#include <focus/dynamics.hpp>
#include <vector>
#include <cmath>
#include <iostream>
#include <algorithm>
#include <cstdlib>
#include <new>

static bool inAudioCallback=false;
void* operator new(std::size_t n) {if(inAudioCallback) std::abort();if(void* p=std::malloc(n)) return p;throw std::bad_alloc();}
void operator delete(void* p) noexcept {std::free(p);}
void operator delete(void* p,std::size_t) noexcept {std::free(p);}
void* operator new[](std::size_t n) {return ::operator new(n);}
void operator delete[](void* p) noexcept {std::free(p);}
void operator delete[](void* p,std::size_t) noexcept {std::free(p);}

int main() {
    if(focus::Dynamics::latencyForSampleRate(48000)!=1343 || focus::Dynamics::latencyForSampleRate(96000)!=2687) return 1;
    constexpr int frames=48000;
    auto render=[](focus::Parameters p,int block=512) {
        focus::Dynamics d;d.prepare(48000);const int delay=d.latencySamples();
        std::vector<float> l(frames+delay),r(frames+delay);
        for(int i=0;i<frames;++i) l[i]=r[i]=.5f*std::sin(float(i)*.13f);
        for(int offset=0;offset<int(l.size());offset+=block) {inAudioCallback=true;d.process(l.data()+offset,r.data()+offset,std::min(block,int(l.size())-offset),p);inAudioCallback=false;}
        for(std::size_t i=0;i<l.size();++i) if(!std::isfinite(l[i]) || std::abs(l[i]-r[i])>1e-6f) return std::vector<float>{};
        return std::vector<float>(l.begin()+delay,l.begin()+delay+frames);
    };
    auto difference=[](const std::vector<float>& a,const std::vector<float>& b) {
        if(a.size()!=frames || b.size()!=frames) return 100.f;
        float worst=0;for(int i=0;i<frames;++i) worst=std::max(worst,std::abs(a[i]-b[i]));return worst;
    };
    focus::Parameters p;p.auto_gain=false;auto dry=render(p);
    if(dry.size()!=frames) return 2;
    for(int i=0;i<frames;++i) if(std::abs(dry[i]-.5f*std::sin(float(i)*.13f))>1e-6f) return 3;
    p.threshold=-24;auto wet=render(p);if(difference(wet,dry)<.05f) return 4;
    for(int control=0;control<7;++control) {
        auto q=p;
        if(control==0) q.threshold=-12;if(control==1) q.auto_gain=true;if(control==2) q.output=3;
        if(control==3) q.speed=400;if(control==4) q.knee=focus::Knee::Hard;if(control==5) q.tilt=12;if(control==6) q.priority=12;
        if(difference(render(q),wet)<1e-5f) return 5;
    }
    auto q=p;q.mix=0;if(difference(render(q),dry)>1e-6f) return 6;
    q=p;q.bypass=true;q.output=24;if(difference(render(q),dry)>1e-6f) return 7;
    q=p;q.tilt=12;auto tilted=render(q);q.priority_on_off=false;if(difference(tilted,render(q))>1e-5f) return 8;
    if(difference(tilted,wet)<1e-5f) return 9;
    for(float gain:{-12.f,12.f}) {
        q=p;q.priority=gain;q.priority_type=focus::PriorityType::LowShelf;auto low=render(q);
        q.priority=-gain;q.priority_type=focus::PriorityType::HighShelf;
        if(difference(low,render(q))>1e-5f) return 10;
    }
    if(difference(wet,render(p,1))>1e-6f || difference(wet,render(p,37))>1e-6f) return 11;
    // Oversized output must be limited, including the delayed tail.
    q=p;q.threshold=0;q.output=24;auto loud=render(q);
    for(float x:loud) if(std::abs(x)>focus::PeakLimiter::ceiling+1e-5f) return 12;
    focus::Dynamics d;d.prepare(48000);std::vector<float> l(12000),r(12000);
    inAudioCallback=true;d.reset();d.process(l.data(),r.data(),l.size(),p);inAudioCallback=false;for(float x:l) if(x!=0) return 13;
    d.reset();
    for(std::size_t i=0;i<l.size();++i) {l[i]=.4f*std::sin(float(i)*.19f);r[i]=0.f;}
    inAudioCallback=true;d.process(l.data(),r.data(),l.size(),p);inAudioCallback=false;
    for(float x:r) if(std::abs(x)>1e-6f) return 14;
    std::cout<<"Spectral DSP controls, delay, limiting and variable-block tests passed\n";
}
