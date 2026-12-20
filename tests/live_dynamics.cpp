#include <focus/dynamics.hpp>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <limits>
#include <new>
#include <vector>

namespace {
bool inAudio=false;
std::size_t audioAllocations=0,audioDeallocations=0;
int checks=0,failures=0;
void check(bool ok,const char* label) {
    ++checks;if(!ok){++failures;std::cerr<<"FAIL "<<label<<'\n';}
}
void process(focus::Dynamics& d,float* l,float* r,std::size_t n,const focus::Parameters& p) {
    inAudio=true;d.process(l,r,n,p);inAudio=false;
}
void reset(focus::Dynamics& d){inAudio=true;d.reset();inAudio=false;}
struct Audio {std::vector<float> l,r;explicit Audio(int n):l(n),r(n){}};
Audio input(int rate,int frames) {
    Audio x(frames);for(int i=0;i<frames;++i){double t=double(i)/rate;
        x.l[i]=float(.16*std::sin(6.283185307179586*113*t)+.11*std::sin(6.283185307179586*997*t));
        x.r[i]=float(.13*std::sin(6.283185307179586*173*t+.21)+.09*std::sin(6.283185307179586*2371*t));
    }return x;
}
void render(focus::Dynamics& d,Audio& x,int block,const focus::Parameters& p) {
    for(int at=0;at<int(x.l.size());at+=block)process(d,x.l.data()+at,x.r.data()+at,std::min(block,int(x.l.size())-at),p);
}
double error(const Audio& a,const Audio& b) {
    double e=0.;for(std::size_t i=0;i<a.l.size();++i)e=std::max({e,std::abs(double(a.l[i])-b.l[i]),std::abs(double(a.r[i])-b.r[i])});return e;
}
bool identical(const Audio& a,const Audio& b) {
    return a.l.size()==b.l.size()&&std::memcmp(a.l.data(),b.l.data(),a.l.size()*sizeof(float))==0&&std::memcmp(a.r.data(),b.r.data(),a.r.size()*sizeof(float))==0;
}
bool bounded(const Audio& a) {for(std::size_t i=0;i<a.l.size();++i)if(!std::isfinite(a.l[i])||!std::isfinite(a.r[i])||std::abs(a.l[i])>.990001f||std::abs(a.r[i])>.990001f)return false;return true;}
double rms(const Audio& a,int first=0) {double e=0.;for(int i=first;i<int(a.l.size());++i)e+=.5*(double(a.l[i])*a.l[i]+double(a.r[i])*a.r[i]);return std::sqrt(e/double(a.l.size()-first));}
focus::Parameters active() {focus::Parameters p;p.threshold=-24;p.auto_gain=false;p.priority_on_off=false;return p;}
Audio settled(int rate,focus::Parameters p) {
    focus::Dynamics d;d.prepare(float(rate));Audio silence(rate);render(d,silence,128,p);
    auto x=input(rate,rate/2);render(d,x,128,p);return x;
}
void latency() {
    for(int rate:{8000,44100,48000,96000,192000}) {
        focus::Dynamics d;d.prepare(float(rate));check(d.latencySamples()==0&&focus::Dynamics::latencyForSampleRate(float(rate))==0,"reported latency is zero");
        for(bool conditioned:{false,true}) {
            reset(d);auto p=active();p.threshold=conditioned?-30.f:0.f;p.knee=focus::Knee::Hard;
            if(conditioned){Audio tone(rate/2);for(int i=0;i<int(tone.l.size());++i)tone.l[i]=tone.r[i]=.25f*float(std::cos(6.283185307179586*1000.*i/rate));render(d,tone,37,p);}
            const int event=17;Audio x(2048);if(conditioned)for(int i=0;i<int(x.l.size());++i)x.l[i]=x.r[i]=.25f*float(std::cos(6.283185307179586*1000.*(i+rate/2)/rate));
            x.l[event]+=.015625f;x.r[event]-=.015625f;render(d,x,37,p);
            int onset=-1,thresholdOnset=-1,peak=0;double maximum=0.;for(int i=0;i<int(x.l.size());++i){const double side=.5*(double(x.l[i])-x.r[i]);if(onset<0&&side!=0.)onset=i;if(thresholdOnset<0&&std::abs(side)>1e-8)thresholdOnset=i;if(std::abs(side)>maximum){maximum=std::abs(side);peak=i;}}
            check(onset==event,"cold/conditioned side impulse has no queued onset");
            // Peak and causal onset are separate measurements. An active filter
            // may move its peak naturally; its onset must not acquire a FIFO.
            if(!conditioned)check(peak==event,"neutral impulse peak is on the input event");
            std::cout<<"latency rate="<<rate<<" conditioned="<<conditioned<<" causal_onset="<<onset-event<<" threshold_1e8_onset="<<thresholdOnset-event<<" peak="<<peak-event<<'\n';
        }
    }
}
void lifecycleAndBlocks() {
    for(int rate:{44100,48000,96000}) {
        auto p=active();p.mix=63;p.output=9;p.priority=6;p.priority_on_off=true;p.tilt=-3;
        const auto original=input(rate,rate/3+31);focus::Dynamics d;d.prepare(float(rate));auto expected=original;render(d,expected,128,p);
        for(int block:{1,37,511}) {
            focus::Dynamics fresh,split;fresh.prepare(float(rate));split.prepare(float(rate));
            auto same=original;render(fresh,same,block,p);
            auto alternate=p;alternate.bypass=true;alternate.output=-30;
            std::array<unsigned char,sizeof(split)> before{};std::memcpy(before.data(),&split,sizeof(split));
            process(split,nullptr,nullptr,0,alternate);
            check(std::memcmp(before.data(),&split,sizeof(split))==0,"zero-count call changes no object bytes");
            auto actual=original;render(split,actual,block,p);
            check(identical(same,actual),"empty call preserves same-schedule stream");
            // A no-reset negative must fail the same exact oracle.
            auto notReset=original;render(split,notReset,block,p);
            check(!identical(same,notReset),"same-schedule oracle rejects omitted reset");
            reset(split);actual=original;render(split,actual,block,p);
            check(identical(same,actual),"reset reproduces fresh stream at the SAME callback schedule");
            std::memcpy(before.data(),&split,sizeof(split));process(split,nullptr,nullptr,0,alternate);
            check(std::memcmp(before.data(),&split,sizeof(split))==0,"warm zero-count call changes no object bytes");
            // Callback-tail finite snaps are intentionally schedule dependent.
            // Preserve this diagnostic; cross-schedule equality is not a gate.
            std::cout<<"partition rate="<<rate<<" block="<<block<<" versus128_peak="<<error(expected,same)<<'\n';
        }
        // Bypass crossfades from the reset blend. Test its settled quiet route;
        // retain the cold discrepancy rather than treating it as a dry wire.
        auto bypass=p;bypass.bypass=true;focus::Dynamics off;off.prepare(float(rate));
        auto cold=original;render(off,cold,37,bypass);
        std::cout<<"bypass rate="<<rate<<" cold_dry_peak="<<error(cold,original)<<'\n';
        Audio silence(rate);render(off,silence,37,bypass);auto dry=original;render(off,dry,37,bypass);
        check(identical(dry,original),"settled quiet Bypass routes dry samples exactly");
        check(error(expected,dry)>1e-5,"Bypass routing oracle rejects active-route calibration");
        auto zero=original;for(std::size_t i=0;i<zero.l.size();++i)zero.r[i]=-zero.l[i];
        auto neutral=zero;focus::Dynamics anti;anti.prepare(float(rate));auto q=active();q.threshold=-42;q.knee=focus::Knee::Hard;
        render(anti,zero,37,q);
        // Detector rejection and neutral synthesis are independent contracts.
        check(std::all_of(anti.detectorEnvelopes().begin(),anti.detectorEnvelopes().end(),[](double v){return v==0.;}),"opposite polarity leaves all detector envelopes zero");
        check(std::all_of(anti.currentBandGains().begin(),anti.currentBandGains().end(),[](float v){return v==1.f;}),"opposite polarity leaves dynamic gains unity");
        std::array<focus::live::Shelf,15> shelves;double hz=60.;
        for(auto& shelf:shelves){shelf.prepare(double(float(hz)),rate);hz*=1.4903335588875872;}
        for(std::size_t i=0;i<neutral.l.size();++i){double l=neutral.l[i],r=neutral.r[i];for(auto& shelf:shelves){l=shelf.process(l,0);r=shelf.process(r,1);}neutral.l[i]=float(std::clamp(float(l),-.99f,.99f));neutral.r[i]=float(std::clamp(float(r),-.99f,.99f));}
        check(identical(zero,neutral),"opposite-polarity output equals neutral synthesis cascade");
        // process() is explicitly in-place. Compare it with an ordinary host
        // copy into output buffers, as the native adapter does.
        focus::Dynamics a,b;a.prepare(float(rate));b.prepare(float(rate));auto direct=original,copy=original;
        render(a,direct,37,p);std::array<float,37> l{},r{};for(int at=0;at<int(copy.l.size());at+=37){int n=std::min(37,int(copy.l.size())-at);std::copy_n(original.l.data()+at,n,l.data());std::copy_n(original.r.data()+at,n,r.data());process(b,l.data(),r.data(),n,p);std::copy_n(l.data(),n,copy.l.data()+at);std::copy_n(r.data(),n,copy.r.data()+at);}check(identical(direct,copy),"in-place and copied-output host paths agree");
    }
}
void controls() {
    constexpr int rate=48000;auto p=active();const auto base=settled(rate,p);
    for(int which=0;which<9;++which){auto q=p;if(which==0)q.threshold=-12;if(which==1)q.auto_gain=true;if(which==2)q.output=3;if(which==3)q.speed=400;if(which==4)q.knee=focus::Knee::Hard;if(which==5)q.tilt=9;if(which==6){q.priority_on_off=true;q.priority=12;}if(which==7)q.mix=35;if(which==8){q.priority_on_off=true;q.priority=12;q.priority_type=focus::PriorityType::HighShelf;}check(error(base,settled(rate,q))>1e-5,"an audio control changes the rendered signal");}
    auto q=p;q.priority_on_off=true;q.priority=12;auto low=q;low.priority_freq=150;auto high=q;high.priority_freq=6000;check(error(settled(rate,low),settled(rate,high))>1e-5,"Priority frequency moves its processing emphasis");
    q=p;q.priority_on_off=false;q.priority=18;q.priority_freq=40;auto q2=q;q2.priority_freq=12000;q2.priority=-18;check(identical(settled(rate,q),settled(rate,q2)),"disabled Priority ignores its handle");
    q=p;q.output=24;q.mix=0;auto unity=q;unity.output=-30;unity.auto_gain=true;check(error(settled(rate,q),settled(rate,unity))<1e-7,"settled Mix0 ignores Output and Auto Gain");
    // Clamp comparisons test public physical ranges, without inspecting private state.
    auto outside=p;outside.output=90;outside.threshold=-80;outside.speed=.01f;outside.priority=99;outside.tilt=-99;outside.mix=150;outside.priority_freq=1;outside.priority_on_off=true;
    auto endpoint=outside;endpoint.output=24;endpoint.threshold=-48;endpoint.speed=1;endpoint.priority=18;endpoint.tilt=-12;endpoint.mix=100;endpoint.priority_freq=20;check(identical(settled(rate,outside),settled(rate,endpoint)),"out-of-range physical controls clamp to endpoints");
    auto bad=p;bad.output=std::numeric_limits<float>::quiet_NaN();bad.threshold=std::numeric_limits<float>::infinity();bad.speed=-std::numeric_limits<float>::infinity();check(bounded(settled(rate,bad)),"nonfinite physical controls do not create nonfinite audio");
    for(float mix:{35.f,100.f}){q=p;q.threshold=0;q.output=24;q.mix=mix;focus::Dynamics d;d.prepare(rate);Audio constant(rate/2);std::fill(constant.l.begin(),constant.l.end(),.5f);std::fill(constant.r.begin(),constant.r.end(),-.4f);render(d,constant,128,q);check(bounded(constant)&&std::abs(constant.l.back()-.99f)<2e-7f&&std::abs(constant.r.back()+.99f)<2e-7f,"strong Output is clipped at the observed .99 ceiling at full/partial Mix");}
    // Strong coherent versus opposite-polarity signals exercise the actual
    // linked detector; identical channels remain identical under processing.
    focus::Dynamics coherent;coherent.prepare(rate);Audio same(rate/2);for(int i=0;i<int(same.l.size());++i)same.l[i]=same.r[i]=.25f*float(std::cos(6.283185307179586*1000.*i/rate));const double before=rms(same);render(coherent,same,128,p);check(rms(same,rate/4)<before*.8,"coherent mid drives audible gain reduction");check(std::memcmp(same.l.data(),same.r.data(),same.l.size()*sizeof(float))==0,"identical stereo channels remain identical");
    for(const auto tick:std::array<std::array<float,2>,4>{{{{-.05f,-.1f}},{{-.15f,-.2f}},{{-.249f,-.2f}},{{-.251f,-.3f}}}})check(focus::quantizeThresholdDb(-48.f+48.f*((tick[0]+48.f)/48.f))==tick[1],"host-normalized Threshold retains observed tenth-dB ticks");
}
}
void* operator new(std::size_t n){if(inAudio)++audioAllocations;if(void* p=std::malloc(n?n:1))return p;throw std::bad_alloc();}
void* operator new[](std::size_t n){return ::operator new(n);}
void operator delete(void* p)noexcept{if(inAudio)++audioDeallocations;std::free(p);}
void operator delete[](void* p)noexcept{::operator delete(p);}
void operator delete(void* p,std::size_t)noexcept{::operator delete(p);}
void operator delete[](void* p,std::size_t)noexcept{::operator delete(p);}
void* operator new(std::size_t n,std::align_val_t alignment){if(inAudio)++audioAllocations;void* p=nullptr;if(posix_memalign(&p,static_cast<std::size_t>(alignment),n?n:1)==0)return p;throw std::bad_alloc();}
void* operator new[](std::size_t n,std::align_val_t alignment){return ::operator new(n,alignment);}
void operator delete(void* p,std::align_val_t)noexcept{if(inAudio)++audioDeallocations;std::free(p);}
void operator delete[](void* p,std::align_val_t alignment)noexcept{::operator delete(p,alignment);}
void operator delete(void* p,std::size_t,std::align_val_t alignment)noexcept{::operator delete(p,alignment);}
void operator delete[](void* p,std::size_t,std::align_val_t alignment)noexcept{::operator delete(p,alignment);}
int main(){latency();lifecycleAndBlocks();controls();check(audioAllocations==0&&audioDeallocations==0,"prepared process/reset makes no C++ allocations or deallocations");std::cout<<checks<<" checks, "<<failures<<" failures\n";return failures?1:0;}
