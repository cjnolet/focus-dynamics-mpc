#include <focus/dynamics.hpp>
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <new>
#include <vector>

static bool inAudio=false;
void* operator new(std::size_t n) {if(inAudio)std::abort();if(void* p=std::malloc(n))return p;throw std::bad_alloc();}
void operator delete(void* p) noexcept {std::free(p);}
void operator delete(void* p,std::size_t) noexcept {std::free(p);}
void* operator new[](std::size_t n) {return ::operator new(n);}
void operator delete[](void* p) noexcept {std::free(p);}
void operator delete[](void* p,std::size_t) noexcept {std::free(p);}

struct Golden {int rate,event,latency,index[4];double ratio[4];};
// Observed IDX raw-output ratios. Provenance and reference hashes are in
// 2026-12-15-native-gain-clock-goldens.json. These are not implementation formulas.
static const Golden goldens[]={
    {44100,0,1343,{1343,1407,2225,3989},{0.45401850798767451,0.43982184543807457,0.32580532861810912,0.26128704778001566}},
    {44100,127,1343,{1343,1407,2225,3989},{0.45401850798767451,0.43982184543807457,0.32580532861810912,0.26128704778001566}},
    {44100,128,1343,{1343,1407,2225,3989},{0.48569702697613149,0.46928349068649466,0.33745908467007618,0.26286421931231513}},
    {48000,0,1343,{1343,1407,2303,4223},{0.47672876291115795,0.46218332004956869,0.3341614110580402,0.26241797609071382}},
    {48000,127,1343,{1343,1407,2303,4223},{0.47672876291115795,0.46218332004956869,0.3341614110580402,0.26241797609071382}},
    {48000,128,1343,{1343,1407,2303,4223},{0.50889771637836956,0.49227733334028723,0.34599577384432645,0.26401966469033805}},
    {96000,0,2687,{2687,2815,4607,8447},{0.47672433912882967,0.46217768554786637,0.33415808157976157,0.26241702148505347}},
    {96000,255,2687,{2687,2815,4607,8447},{0.47672433912882967,0.46217768554786637,0.33415808157976157,0.26241702148505347}},
    {96000,256,2687,{2687,2815,4607,8447},{0.50889347886056036,0.49227286299182915,0.34599223481846381,0.26401847725402888}},
};

int main() {
    constexpr float input=.02f;
    constexpr double tolerance=1.5e-5;
    for(const auto& g:goldens) for(int block:{1,37,512}) for(bool dirty:{false,true}) {
        focus::Dynamics d;d.prepare(float(g.rate));
        if(d.latencySamples()!=g.latency) return 1;
        const int frames=g.rate*12/100;
        std::vector<float> l(frames,input),r(frames,input),primeL(2017,.12f),primeR(2017,.09f);
        focus::Parameters p;p.threshold=0;p.auto_gain=false;p.priority_on_off=false;
        if(dirty) {
            auto q=p;q.threshold=-36;q.auto_gain=true;q.knee=focus::Knee::Hard;
            q.output=9;q.mix=12;q.speed=400;
            inAudio=true;d.process(primeL.data(),primeR.data(),primeL.size(),q);d.reset();inAudio=false;
        }
        inAudio=true;
        d.process(l.data(),r.data(),0,p);
        for(int at=0;at<frames;) {
            const bool changed=at>=g.event;
            p.output=changed?-12.f:0.f;
            d.process(l.data()+at,r.data()+at,0,p);
            const int end=changed?frames:g.event;
            const int count=std::min(block,end-at);
            d.process(l.data()+at,r.data()+at,std::size_t(count),p);at+=count;
        }
        inAudio=false;
        for(int k=0;k<4;++k) {
            const double measured=double(l[g.index[k]])/double(input);
            if(!std::isfinite(measured) || std::abs(measured-g.ratio[k])>tolerance || l[g.index[k]]!=r[g.index[k]]) {
                std::cerr<<"Observed IDX gain-clock mismatch: rate="<<g.rate<<" event="<<g.event
                         <<" block="<<block<<" reset="<<dirty<<" index="<<g.index[k]
                         <<" expected="<<g.ratio[k]<<" actual="<<measured<<"\n";
                return 2;
            }
        }
    }
    std::cout<<"Observed IDX gain startup/clock, dirty reset, zero-frame, variable-block and allocation checks passed\n";
}
