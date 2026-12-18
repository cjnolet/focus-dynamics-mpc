#include <focus/dynamics.hpp>
#include <array>
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <memory>
#include <new>

static bool countAllocations=false;
static std::size_t allocations=0;
void* operator new(std::size_t n) {
    if(countAllocations)++allocations;
    if(void* p=std::malloc(n))return p;
    throw std::bad_alloc();
}
void* operator new[](std::size_t n) {return ::operator new(n);}
void operator delete(void* p) noexcept {std::free(p);}
void operator delete[](void* p) noexcept {std::free(p);}
void operator delete(void* p,std::size_t) noexcept {std::free(p);}
void operator delete[](void* p,std::size_t) noexcept {std::free(p);}

namespace {
constexpr std::size_t frames=8192,event=1024;
struct Audio {std::array<float,frames> l{},r{};};
int checks=0,failures=0;
void check(bool ok,const char* what) {++checks;if(!ok){++failures;std::cerr<<"FAIL "<<what<<'\n';}}
focus::Parameters parameters(std::size_t segment,bool initialBypass,bool editBypass) {
    focus::Parameters p;
    p.threshold=-31.f;p.auto_gain=true;p.output=-7.f;p.speed=17.3f;
    p.knee=focus::Knee::Hard;p.priority=8.f;p.tilt=-4.f;p.mix=63.f;
    p.priority_freq=321.f;p.priority_type=focus::PriorityType::LowShelf;p.priority_on_off=true;
    p.bypass=initialBypass?segment<3:(segment>=2&&segment<5);
    if(p.bypass&&editBypass&&segment>0) {
        p.threshold=-3.f;p.auto_gain=false;p.output=23.f;p.speed=391.7f;
        p.knee=focus::Knee::Soft;p.priority=-17.f;p.tilt=11.f;
        p.priority_freq=17891.f;p.priority_type=focus::PriorityType::HighShelf;p.priority_on_off=false;
    }
    if(segment>=5) {p.threshold=-45.f;p.output=-19.f;p.knee=focus::Knee::Soft;p.speed=1.1f;}
    return p;
}
Audio run(focus::Dynamics& core,int block,bool initialBypass,bool editBypass,bool zeroCalls) {
    Audio audio;
    for(std::size_t i=0;i<frames;++i) {
        audio.l[i]=float(.61*std::sin(.071*double(i))+.09*std::cos(.31*double(i)));
        audio.r[i]=float(.49*std::sin(.071*double(i))-.09*std::cos(.31*double(i)));
    }
    countAllocations=true;
    for(std::size_t at=0;at<frames;) {
        auto p=parameters(at/event,initialBypass,editBypass);
        if(zeroCalls) {
            auto unused=p;unused.bypass=!p.bypass;unused.threshold=-48;unused.output=24;
            unused.mix=0;unused.auto_gain=!p.auto_gain;unused.priority=18;
            core.process(nullptr,nullptr,0,unused);
        }
        const auto n=std::min({std::size_t(block),frames-at,event-at%event});
        core.process(audio.l.data()+at,audio.r.data()+at,n,p);at+=n;
    }
    countAllocations=false;
    return audio;
}
bool equal(const Audio& a,const Audio& b) {return std::memcmp(&a,&b,sizeof(a))==0;}
}
int main() {
    for(int rate:{44100,48000,96000,192000})for(bool initiallyBypassed:{false,true}) {
        auto reference=std::make_unique<focus::Dynamics>();reference->prepare(float(rate));
        auto expected=run(*reference,128,initiallyBypassed,false,false);
        check(reference->latencySamples()==0,"API latency zero");
        for(int block:{1,37,128,511}) {
            auto core=std::make_unique<focus::Dynamics>();core->prepare(float(rate));
            auto actual=run(*core,block,initiallyBypassed,true,true);
            check(equal(actual,expected),"bypass wet edits + zero calls + partitions preserve causal output");
            check(std::all_of(actual.l.begin(),actual.l.end(),[](float x){return std::isfinite(x);})&&
                  std::all_of(actual.r.begin(),actual.r.end(),[](float x){return std::isfinite(x);}),"finite");
            countAllocations=true;core->reset();countAllocations=false;
            auto reset=run(*core,block,initiallyBypassed,false,false);
            check(equal(reset,expected),"reset equals fresh");
        }
    }
    check(allocations==0,"no process/reset allocations");
    std::cout<<checks<<" checks, "<<failures<<" failures, "<<allocations<<" process/reset allocations\n";
    return failures?1:0;
}
