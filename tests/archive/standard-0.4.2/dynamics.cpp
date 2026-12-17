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
        // Static comparisons begin after the measured 20 ms gain/Mix ramps settle.
        std::vector<float> settleL(24000),settleR(24000);
        inAudioCallback=true;d.process(settleL.data(),settleR.data(),settleL.size(),p);inAudioCallback=false;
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
    // Output and Auto Gain act on the wet branch only; settled Mix 0 is unity.
    for(auto knee:{focus::Knee::Hard,focus::Knee::Soft}) {
        q=p;q.mix=0;q.output=24;q.auto_gain=true;q.knee=knee;
        if(difference(render(q),dry)>1e-6f) return 21;
    }
    // Measured steady Auto/Manual ratios at -24 dB; avoid the limiter ceiling.
    for(auto knee:{focus::Knee::Hard,focus::Knee::Soft}) {
        q=p;q.output=-18;q.knee=knee;
        const auto manual=render(q);q.auto_gain=true;const auto automatic=render(q);
        const double observed=knee==focus::Knee::Hard?1.43673622626:1.82334804506;
        double power=0,cross=0;
        for(int i=12000;i<frames;++i) {power+=double(manual[i])*manual[i];cross+=double(automatic[i])*manual[i];}
        if(power<1e-8 || std::abs(cross/power-observed)>2e-5) return 22;
    }
    q=p;q.bypass=true;q.output=24;if(difference(render(q),dry)>1e-6f) return 7;
    q=p;q.tilt=12;auto tilted=render(q);q.priority_on_off=false;if(difference(tilted,render(q))>1e-5f) return 8;
    if(difference(tilted,wet)<1e-5f) return 9;
    for(float gain:{-12.f,12.f}) {
        q=p;q.priority=gain;q.priority_type=focus::PriorityType::LowShelf;auto low=render(q);
        q.priority=-gain;q.priority_type=focus::PriorityType::HighShelf;
        if(difference(low,render(q))>1e-5f) return 10;
    }
    // Tilt is global: disabled or neutral Priority cannot move its fixed pivot.
    for(float tilt:{-12.f,12.f}) for(bool enabled:{false,true}) {
        q=p;q.tilt=tilt;q.priority_on_off=enabled;q.priority=enabled?0.f:18.f;
        const auto reference=render(q);
        for(float frequency:{20.f,250.f,4000.f,20000.f}) {
            q.priority_freq=frequency;
            if(difference(reference,render(q))>1e-6f) return 16;
        }
    }
    // Reciprocal shelves remain equivalent when combined with nonzero Tilt.
    for(float frequency:{250.f,4000.f}) for(float gain:{6.f,18.f}) for(float tilt:{-6.f,6.f}) {
        q=p;q.priority_freq=frequency;q.priority=gain;q.tilt=tilt;q.priority_type=focus::PriorityType::LowShelf;
        const auto low=render(q);
        q.priority=-gain;q.priority_type=focus::PriorityType::HighShelf;
        if(difference(low,render(q))>1e-6f) return 17;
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
    // IDX links its spectral detector from the coherent mid signal: a
    // polarity-inverted stereo pair retains its dry level at active threshold.
    for(int block:{1,37,512}) {
        focus::Dynamics anti;anti.prepare(48000);const int delay=anti.latencySamples();
        std::vector<float> al(frames+delay),ar(frames+delay);
        for(int i=0;i<frames;++i) {al[i]=.4f*std::sin(float(i)*.13f);ar[i]=-al[i];}
        for(int offset=0;offset<int(al.size());offset+=block) {inAudioCallback=true;anti.process(al.data()+offset,ar.data()+offset,std::min(block,int(al.size())-offset),p);inAudioCallback=false;}
        for(int i=0;i<frames;++i) if(std::abs(al[i+delay]-.4f*std::sin(float(i)*.13f))>2e-6f || std::abs(al[i+delay]+ar[i+delay])>1e-6f) return 15;
    }
    // Exercise the analysis/synthesis path just below the Hard threshold.
    // Threshold zero bypasses it, so dry/reset tests alone cannot establish unity.
    for(float rate:{8000.f,12000.f,12001.f,24000.f,24001.f,44100.f,48000.f,48001.f,96000.f,96001.f,192000.f}) {
        focus::Dynamics whole,split;whole.prepare(rate);split.prepare(rate);
        const int delay=whole.latencySamples(),length=8192+delay;
        std::vector<float> input(length),a(length),ar(length),b(length),br(length);
        for(int i=0;i<8192;++i) input[i]=.02f*(std::sin(.071f*i)+.3f*std::sin(.317f*i));
        a=ar=b=br=input;
        focus::Parameters unity;unity.auto_gain=false;unity.knee=focus::Knee::Hard;unity.threshold=-.001f;
        auto process=[&](focus::Dynamics& engine,std::vector<float>& left,std::vector<float>& right,int block) {
            for(int offset=0;offset<length;offset+=block) {
                inAudioCallback=true;engine.process(left.data()+offset,right.data()+offset,std::min(block,length-offset),unity);inAudioCallback=false;
            }
        };
        process(whole,a,ar,128);process(split,b,br,37);
        if(delay!=focus::Dynamics::latencyForSampleRate(rate)) return 18;
        for(int i=0;i<8192;++i) if(!std::isfinite(a[i+delay]) || std::abs(a[i+delay]-input[i])>1e-6f || std::abs(a[i+delay]-b[i+delay])>1e-6f) return 19;
        inAudioCallback=true;whole.reset();inAudioCallback=false;
        a=ar=input;process(whole,a,ar,17);
        for(int i=0;i<length;++i) if(std::abs(a[i]-b[i])>1e-6f) return 20;
    }
    // Observed IDX Soft Threshold-to-zero behavior reaches dry smoothly;
    // a rejected prototype retained attenuation then jumped at about 610 ms.
    for(int block:{37,512}) {
        constexpr int change=48033,total=change+48000;
        focus::Dynamics neutral;neutral.prepare(48000);const int delay=neutral.latencySamples();
        std::vector<float> input(total),left(total),right(total);
        for(int i=0;i<total;++i)input[i]=.25f*float(std::sin(6.283185307179586*1200.*double(i)/48000.));
        left=right=input;focus::Parameters controls;controls.auto_gain=false;controls.threshold=-24;controls.priority_on_off=false;
        for(int at=0;at<total;) {
            if(at==change)controls.threshold=0;
            const int end=at<change?change:total,count=std::min(block,end-at);
            inAudioCallback=true;neutral.process(left.data()+at,right.data()+at,count,controls);inAudioCallback=false;at+=count;
        }
        for(int i=change+16800;i<total;++i)if(std::abs(left[i]-input[i-delay])>2e-6f) {
            std::cerr<<"Soft Threshold zero failed to settle to dry without a late gain jump\n";return 23;
        }
        for(int i=change+1;i<total;++i)if(std::abs(left[i]-left[i-1])>.045f) {
            std::cerr<<"Soft Threshold zero produced a discontinuous transition\n";return 24;
        }
    }
    // Effective Threshold ticks observed through IDX's public normalized API.
    // Include the float normalization roundtrip used by the MPC/VST hosts.
    for(const auto tick:std::array<std::array<float,2>,8>{{{{-.05f,-.1f}},{{-.15f,-.2f}},{{-.25f,-.3f}},{{-.35f,-.4f}},{{-.249f,-.2f}},{{-.251f,-.3f}},{{-48.1f,-48.f}},{{.1f,0.f}}}}) {
        for(bool normalized:{false,true}) {
            focus::Dynamics actual,expected;actual.prepare(48000);expected.prepare(48000);
            constexpr int n=8192;std::vector<float> al(n),ar(n),el(n),er(n);
            for(int i=0;i<n;++i)al[i]=ar[i]=el[i]=er[i]=.25f*float(std::sin(6.283185307179586*1200.*double(i)/48000.));
            focus::Parameters a;a.auto_gain=false;a.priority_on_off=false;
            a.threshold=normalized?-48.f+48.f*((tick[0]+48.f)/48.f):tick[0];auto e=a;e.threshold=tick[1];
            inAudioCallback=true;actual.process(al.data(),ar.data(),n,a);expected.process(el.data(),er.data(),n,e);inAudioCallback=false;
            for(int i=0;i<n;++i)if(al[i]!=el[i] || ar[i]!=er[i]) {
                std::cerr<<"Observed Threshold tick differs after host normalization: "<<tick[0]<<"\n";return 25;
            }
        }
    }
    std::cout<<"Spectral DSP controls, delay, limiting and variable-block tests passed\n";
}
