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
void* operator new(std::size_t n) {if(countAllocations)++allocations;if(void* p=std::malloc(n))return p;throw std::bad_alloc();}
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
focus::Parameters parameters(std::size_t segment,bool initialBypass,bool editOutput) {
    focus::Parameters p;
    p.threshold=-31.f;p.auto_gain=true;p.output=-7.f;p.speed=17.3f;
    p.knee=focus::Knee::Hard;p.priority=8.f;p.tilt=-4.f;p.mix=63.f;
    p.priority_freq=321.f;p.priority_type=focus::PriorityType::LowShelf;p.priority_on_off=true;
    p.bypass=initialBypass?segment<3:(segment>=2&&segment<5);
    if(p.bypass&&editOutput)p.output=23.f;
    if(segment==3) {p.threshold=-3.f;p.auto_gain=false;p.knee=focus::Knee::Soft;}
    if(segment==4) {p.threshold=-45.f;p.auto_gain=true;p.knee=focus::Knee::Soft;}
    if(segment>=5) {p.threshold=-45.f;p.output=-19.f;p.knee=focus::Knee::Soft;p.speed=1.1f;}
    return p;
}
Audio run(focus::Dynamics& core,int block,bool initialBypass,bool editOutput,bool zeroCalls) {
    Audio audio;
    for(std::size_t i=0;i<frames;++i) {
        audio.l[i]=float(.61*std::sin(.071*double(i))+.09*std::cos(.31*double(i)));
        audio.r[i]=float(.49*std::sin(.071*double(i))-.09*std::cos(.31*double(i)));
    }
    countAllocations=true;
    for(std::size_t at=0;at<frames;) {
        auto p=parameters(at/event,initialBypass,editOutput);
        if(zeroCalls) {auto unused=p;unused.bypass=!p.bypass;unused.threshold=-48;unused.output=24;unused.mix=0;unused.auto_gain=!p.auto_gain;core.process(nullptr,nullptr,0,unused);}
        const auto n=std::min({std::size_t(block),frames-at,event-at%event});
        core.process(audio.l.data()+at,audio.r.data()+at,n,p);at+=n;
    }
    countAllocations=false;
    return audio;
}
bool equal(const Audio& a,const Audio& b) {return std::memcmp(&a,&b,sizeof(a))==0;}
// Independent SIDE-only transfer: mid=0 leaves exact unity wet path. Use the
// public table's documented .005dB interpolation, not a private state read.
float amplitude(float db) {
    if(db==0.f)return 1.f;
    const double at=(std::clamp(double(db),-120.,60.)+120.)*200.;
    const auto i=std::size_t(at);const double f=at-double(i);
    const float a=float(std::pow(10.,(-120.+.005*double(i))/20.));
    const float b=float(std::pow(10.,(-120.+.005*double(i+1))/20.));
    return float(double(a)+f*(double(b)-double(a)));
}
void algebra(int rate) {
    auto core=std::make_unique<focus::Dynamics>();core->prepare(float(rate));
    double gain=1.,blend=1.,heldOutput=0.;
    const double alpha=1.-std::exp(-1./(double(rate)*.020));
    double maximum=0.;bool makeupChangedDuringBypass=false;
    for(std::size_t i=0;i<frames;++i) {
        auto p=parameters(i/event,false,true);
        p.priority=0;p.tilt=0;p.priority_on_off=false;
        if(!p.bypass)heldOutput=p.output;
        const float threshold=focus::quantizeThresholdDb(p.threshold);
        const float makeup=p.auto_gain?std::max(0.f,p.knee==focus::Knee::Hard?(-threshold-14.4f)/3.05f:(-threshold-2.4f)/4.14f):0.f;
        if(p.bypass&&i/event==3&&makeup==0.f)makeupChangedDuringBypass=true;
        gain+=(double(amplitude(float(heldOutput)+makeup))-gain)*alpha;
        blend+=((p.bypass?0.:double(p.mix)*.01)-blend)*alpha;
        const double m=p.bypass?blend*blend:blend;
        const float in=.0001f;float l=in,r=-in;
        countAllocations=true;core->process(&l,&r,1,p);countAllocations=false;
        const float want=float(std::clamp(double(in)+m*(gain*double(in)-double(in)),-.99,.99));
        maximum=std::max(maximum,std::abs(double(l)-want));
        check(l==-r,"SIDE symmetry");
    }
    check(makeupChangedDuringBypass,"makeup transition exercised during bypass");
    check(maximum<=2e-10,"Output-only latch independent SIDE formula");
    std::cout<<"rate "<<rate<<" SIDE formula max "<<maximum<<'\n';
}
}
int main() {
    for(int rate:{44100,48000,96000,192000}) {
        algebra(rate);
        for(bool initial:{false,true}) {
            auto ref=std::make_unique<focus::Dynamics>();ref->prepare(float(rate));auto expected=run(*ref,128,initial,false,false);
            check(ref->latencySamples()==0,"API latency zero");
            for(int block:{1,37,128,511}) {
                auto core=std::make_unique<focus::Dynamics>();core->prepare(float(rate));auto actual=run(*core,block,initial,true,true);
                check(equal(actual,expected),"bypass-only Output edits and zero calls preserve output at every partition");
                check(std::all_of(actual.l.begin(),actual.l.end(),[](float x){return std::isfinite(x);})&&std::all_of(actual.r.begin(),actual.r.end(),[](float x){return std::isfinite(x);}),"finite");
                countAllocations=true;core->reset();countAllocations=false;
                check(equal(run(*core,block,initial,false,false),expected),"reset equals fresh");
            }
        }
    }
    check(allocations==0,"zero process/reset allocations");
    std::cout<<checks<<" checks, "<<failures<<" failures, "<<allocations<<" process/reset allocations\n";
    return failures?1:0;
}
