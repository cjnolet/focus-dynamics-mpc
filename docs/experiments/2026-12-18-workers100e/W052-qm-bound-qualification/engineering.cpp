#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <new>
#include <focus/live_analysis.hpp>
#include <focus/live_shelf.hpp>
#define private public
#include <focus/dynamics.hpp>
#undef private
static bool armed=false;
static std::size_t allocations=0;
void* operator new(std::size_t n) {if(armed)++allocations;if(void*p=std::malloc(n))return p;throw std::bad_alloc();}
void* operator new[](std::size_t n){return ::operator new(n);}
void operator delete(void*p)noexcept{std::free(p);}
void operator delete[](void*p)noexcept{std::free(p);}
static void req(bool b){if(!b)std::abort();}
static std::uint32_t bits(float x){std::uint32_t n;std::memcpy(&n,&x,4);return n;}
static std::uint64_t render(int rate,int block){
    focus::Dynamics d;d.prepare(float(rate));focus::Parameters p;
    p.threshold=-30;p.auto_gain=true;p.output=18;p.mix=35;p.speed=23.7f;
    std::array<float,128>l{},r{};std::uint64_t h=1469598103934665603ULL;
    for(int at=0;at<2*rate;){
        if(at==rate/2||at==rate){armed=true;d.quickMatch(p);armed=false;h^=bits(p.output);}
        const int stop=at<rate/2?rate/2:at<rate?rate:2*rate,n=std::min(block,stop-at);
        for(int i=0;i<n;++i){double t=double(at+i)/rate;l[i]=float(.3*std::sin(6.283185307179586*997*t));r[i]=float(.4*std::sin(6.283185307179586*431*t+.2));}
        armed=true;d.process(l.data(),r.data(),n,p);armed=false;
        for(int i=0;i<n;++i)for(float x:{l[i],r[i]}){req(std::isfinite(x));h^=bits(x);h*=1099511628211ULL;}
        req(d.latencySamples()==0);at+=n;
    }
    armed=true;d.reset();armed=false;
    req(d.inputPower==0&&d.outputPower==0&&d.wetPower==0&&d.dryWetPower==0);
    for(int j=0;j<65;++j)req(d.virtualPower[j]==0&&d.virtualGain[j]==1&&d.virtualClipLoss[j]==0);
    return h;
}
int main(){
    std::uint64_t fp;asm volatile("mrs %0, fpcr":"=r"(fp));const auto fz=fp|(std::uint64_t(1)<<24);asm volatile("msr fpcr, %0"::"r"(fz));
    for(int rate:{44100,48000,96000}){const auto a=render(rate,128);req(a==render(rate,37)&&a==render(rate,1));}
    for(int g=0;g<7;++g){focus::Dynamics d;d.prepare(48000);d.inputPower=.01;d.wetPower=.005;d.dryWetPower=.002;d.blend=.35;focus::Parameters p;p.mix=35;p.output=3.25f;const auto before=bits(p.output);
        if(g==0)p.bypass=true;if(g==1)p.mix=0;if(g==2)d.inputPower=0;if(g==3)d.wetPower=0;if(g==4)d.dryWetPower=NAN;if(g==5)d.blend=0;if(g==6)d.blend=NAN;
        armed=true;d.quickMatch(p);armed=false;req(bits(p.output)==before);}
    for(int j=0;j<64;++j){focus::Dynamics d;d.prepare(48000);for(int k=0;k<65;++k)d.virtualPower[k]=double(k+1);d.inputPower=j+1.25;int authority=0;const double selected=d.counterfactualOutput(-30.,&authority);const double low=std::pow(10.,(-30.+54.*j/64.)/20.),high=std::pow(10.,(-30.+54.*(j+1)/64.)/20.);req(authority==2&&std::abs(selected-20.*std::log10(low+.25*(high-low)))<1e-12);}
    req(allocations==0);asm volatile("msr fpcr, %0"::"r"(fp));
    std::puts("{\"all_pass\":true,\"guards\":7,\"rate_partition_pairs\":6,\"selection_cells\":64,\"reset_checked\":true,\"allocations\":0,\"API_latency\":0}");
}
