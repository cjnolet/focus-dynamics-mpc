#include <algorithm>
#include <array>
#include <cmath>
#include <complex>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#define private public
#include <focus/dynamics.hpp>
#undef private
#include <cstdlib>
#include <iostream>
#include <memory>
#include <new>

static bool counting=false;
static std::size_t allocations=0;
void* operator new(std::size_t n) {if(counting)++allocations;if(void* p=std::malloc(n))return p;throw std::bad_alloc();}
void* operator new[](std::size_t n) {return ::operator new(n);}
void operator delete(void* p) noexcept {std::free(p);}
void operator delete[](void* p) noexcept {std::free(p);}
void operator delete(void* p,std::size_t) noexcept {std::free(p);}
void operator delete[](void* p,std::size_t) noexcept {std::free(p);}
extern "C" {void* focus_core_new(float);void focus_core_free(void*);int focus_core_latency(void*);void focus_core_reset(void*);}
namespace {
int checks=0,failures=0;
void check(bool ok,const char* message) {++checks;if(!ok){++failures;std::cerr<<"FAIL "<<message<<'\n';}}
template<class T> bool same(const T& a,const T& b) {return std::memcmp(&a,&b,sizeof(T))==0;}
constexpr std::size_t frames=8192,event=1024;
struct Audio {std::array<float,frames> l{},r{};};
focus::Parameters params(std::size_t s,bool initial) {
    focus::Parameters p;p.bypass=initial?s<3:(s>=2&&s<5);
    p.threshold=s%2?-43.f:-17.f;p.output=s%2?19.f:-7.f;p.auto_gain=s%3!=0;
    p.speed=s%2?391.7f:1.1f;p.knee=s%2?focus::Knee::Hard:focus::Knee::Soft;
    p.priority=s%2?-17.f:11.f;p.tilt=s%2?11.f:-4.f;p.priority_freq=s%2?17891.f:321.f;
    p.priority_type=s%2?focus::PriorityType::HighShelf:focus::PriorityType::LowShelf;
    p.priority_on_off=s%3!=1;p.mix=s%2?17.f:91.f;return p;
}
Audio run(focus::Dynamics& core,int block,bool initial,bool zero) {
    Audio a;
    for(std::size_t i=0;i<frames;++i){a.l[i]=float(.61*std::sin(.071*double(i))+.09*std::cos(.31*double(i)));a.r[i]=float(.49*std::sin(.071*double(i))-.09*std::cos(.31*double(i)));}
    counting=true;
    for(std::size_t at=0;at<frames;) {
        auto p=params(at/event,initial);
        if(zero){auto unused=p;unused.bypass=!p.bypass;unused.output=24;unused.speed=1;unused.mix=0;core.process(nullptr,nullptr,0,unused);}
        auto n=std::min({std::size_t(block),frames-at,event-at%event});
        core.process(a.l.data()+at,a.r.data()+at,n,p);at+=n;
    }
    counting=false;return a;
}
}
int main() {
    for(int rate:{44100,48000,96000,192000}) {
        for(bool initial:{false,true}) {
            auto ref=std::make_unique<focus::Dynamics>();ref->prepare(float(rate));
            auto expected=run(*ref,128,initial,false);
            for(int block:{1,37,128,511}) {
                auto core=std::make_unique<focus::Dynamics>();core->prepare(float(rate));
                auto actual=run(*core,block,initial,true);
                check(same(actual,expected),"partition and zero-block identity");
                check(std::all_of(actual.l.begin(),actual.l.end(),[](float x){return std::isfinite(x);})&&std::all_of(actual.r.begin(),actual.r.end(),[](float x){return std::isfinite(x);}),"finite");
                counting=true;core->reset();counting=false;
                check(same(run(*core,block,initial,false),expected),"reset equals fresh");
            }
        }
        auto core=std::make_unique<focus::Dynamics>();core->prepare(float(rate));
        std::array<float,1024> l{},r{};
        for(std::size_t i=0;i<l.size();++i){l[i]=float(.8*std::sin(.017*double(i))+.1);r[i]=float(.5*std::cos(.031*double(i))+.1);}
        auto p=params(0,false);core->process(l.data(),r.data(),l.size(),p);
        const auto held=core->heldWetParameters;
        const auto analysis=core->analysis;const auto energy=core->energy;const auto gains=core->bandGain;const auto shelves=core->shelves;
        const auto drive=core->thresholdDrive,amp=core->thresholdAmplitude,knee=core->kneeValue,gain=core->gain,target=core->heldGainTarget;
        p=params(3,false);p.bypass=true;
        double expectedDrive=drive,expectedAmp=amp,expectedKnee=knee,expectedGain=gain;
        const double dt=core->amplitudeFromDb(-focus::quantizeThresholdDb(held.threshold)),at=core->amplitudeFromDb(focus::quantizeThresholdDb(held.threshold));
        for(std::size_t i=0;i<l.size();++i){expectedDrive+=(dt-expectedDrive)*core->controlSmoothing;expectedAmp+=(at-expectedAmp)*core->controlSmoothing;expectedKnee+=((held.knee==focus::Knee::Soft?1.:0.)-expectedKnee)*core->controlSmoothing;expectedGain+=(target-expectedGain)*core->controlSmoothing;l[i]=float(.9*std::sin(.021*double(i)));r[i]=float(.7*std::cos(.011*double(i)));}
        counting=true;core->process(l.data(),r.data(),l.size(),p);counting=false;
        check(same(core->analysis,analysis),"entire analysis filter state paused");check(same(core->energy,energy),"envelopes paused");check(same(core->bandGain,gains),"band gains paused");
        check(!same(core->shelves,shelves),"audio shelves keep processing");
        check(core->thresholdDrive==expectedDrive&&core->thresholdAmplitude==expectedAmp&&core->kneeValue==expectedKnee,"20ms Threshold and Knee states continue toward W013 held wet targets");
        check(core->gain==expectedGain&&core->heldGainTarget==target,"master gain continues to W010 held target");
        check(core->desiredSpeed==held.speed&&core->curvePriority==held.priority&&core->curveTilt==held.tilt&&core->curveFrequency==held.priority_freq&&core->curveType==held.priority_type,"Speed and curve setters use exact W013 held wet parameters");
        check(same(core->heldWetParameters,held)&&core->wetParametersValid,"all sanitized wet Parameters hold during requested Bypass");
        p.bypass=false;core->process(l.data(),r.data(),1,p);
        check(!same(core->analysis,analysis)&&!same(core->energy,energy),"detector resumes on first active sample");
        core->reset();const auto initialAnalysis=core->analysis;p.bypass=true;
        core->process(l.data(),r.data(),l.size(),p);
        check(same(core->analysis,initialAnalysis),"initial Bypass analysis held at reset");
        check(std::all_of(core->energy.begin(),core->energy.end(),[](double x){return x==0.;})&&std::all_of(core->bandGain.begin(),core->bandGain.end(),[](float x){return x==1.f;}),"initial Bypass envelopes zero and gains unity");
        void* api=focus_core_new(float(rate));check(api&&focus_core_latency(api)==0,"CAPI latency zero");focus_core_reset(api);check(focus_core_latency(api)==0,"CAPI reset latency zero");focus_core_free(api);
    }
    check(allocations==0,"zero process/reset allocations");
    std::cout<<checks<<" checks, "<<failures<<" failures, "<<allocations<<" process/reset allocations\n";return failures?1:0;
}
