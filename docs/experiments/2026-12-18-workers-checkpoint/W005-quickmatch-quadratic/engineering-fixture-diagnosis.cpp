#include <algorithm>
#include <array>
#include <cmath>
#include <complex>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <limits>
#include <new>
#include <string>
#include <focus/live_analysis.hpp>
#include <focus/live_shelf.hpp>
#define private public
#include <focus/dynamics.hpp>
#undef private

static bool armed=false;
static std::size_t allocations=0;
void* operator new(std::size_t n) {
    if(armed)++allocations;
    if(void* p=std::malloc(n))return p;throw std::bad_alloc();
}
void* operator new[](std::size_t n) {return ::operator new(n);}
void operator delete(void* p) noexcept {std::free(p);}
void operator delete[](void* p) noexcept {std::free(p);}
void operator delete(void* p,std::size_t) noexcept {std::free(p);}
void operator delete[](void* p,std::size_t) noexcept {std::free(p);}

static void require(bool b,const char* text) {if(!b){std::cerr<<text<<'\n';std::exit(2);}}
static std::uint32_t bits(float x) {std::uint32_t n;std::memcpy(&n,&x,4);return n;}
static void hash(std::uint64_t& h,float x) {h^=bits(x);h*=1099511628211ULL;}
struct Run {std::uint64_t hash=1469598103934665603ULL;float click=0;};
static Run render(int rate,int block) {
    focus::Dynamics d;d.prepare(float(rate));focus::Parameters p;
    p.threshold=-24;p.auto_gain=true;p.output=-6;p.speed=23.7f;p.mix=35;p.priority_on_off=false;
    std::array<float,128> l{},r{};Run run;
    for(int at=0;at<2*rate;) {
        if(at==rate){armed=true;d.quickMatch(p);armed=false;run.click=p.output;}
        int stop=at<rate?rate:2*rate,n=std::min(block,stop-at);
        for(int i=0;i<n;++i){double t=double(at+i)/rate;l[i]=float(.07*std::sin(6.283185307179586*997*t)+.03*std::sin(6.283185307179586*107*t));r[i]=float(.06*std::sin(6.283185307179586*431*t+.2)-.02*std::sin(6.283185307179586*2909*t));}
        armed=true;d.process(l.data(),r.data(),std::size_t(n),p);armed=false;
        for(int i=0;i<n;++i){require(std::isfinite(l[i])&&std::isfinite(r[i]),"nonfinite audio");hash(run.hash,l[i]);hash(run.hash,r[i]);}
        require(d.latencySamples()==0,"latency");at+=n;
    }
    d.reset();require(d.inputPower==0.&&d.outputPower==0.&&d.wetPower==0.&&d.dryWetPower==0.,"statistics reset");
    return run;
}
int main(int argc,char** argv) {
    require(argc==2,"expected Decimal fixture path");std::ifstream input(argv[1]);require(bool(input),"fixture open");
    int rows=0;double pd,pw,cross,m,threshold;int hard,automatic;double expected;double maximum=0.;
    while(input>>pd>>pw>>cross>>m>>threshold>>hard>>automatic>>expected) {
        focus::Dynamics d;d.prepare(48000);d.inputPower=pd;d.outputPower=.01;d.wetPower=pw;d.dryWetPower=cross;d.blend=m;
        focus::Parameters p;p.mix=float(m*100.);p.threshold=float(threshold);p.auto_gain=automatic;p.knee=hard?focus::Knee::Hard:focus::Knee::Soft;p.output=-6;
        armed=true;d.quickMatch(p);armed=false;
        require(std::isfinite(p.output)&&p.output>=-30&&p.output<=24,"range");double e=std::abs(double(p.output)-expected);maximum=std::max(maximum,e);if(e>8e-6)std::cerr<<"MISMATCH row="<<rows<<" pd="<<pd<<" pw="<<pw<<" cross="<<cross<<" m="<<m<<" hard="<<hard<<" auto="<<automatic<<" threshold="<<threshold<<" expected="<<expected<<" actual="<<p.output<<" error="<<e<<"\n";++rows;
    }
    require(rows>100,"fixture coverage");int guards=0;
    for(int guard=0;guard<7;++guard) {
        focus::Dynamics d;d.prepare(48000);d.inputPower=.01;d.wetPower=.005;d.dryWetPower=.002;d.blend=.35;d.outputPower=.001;
        focus::Parameters p;p.mix=35;p.output=3.25f;const auto before=bits(p.output);
        if(guard==0)p.bypass=true;
        if(guard==1)p.mix=0;
        if(guard==2)d.inputPower=0;
        if(guard==3)d.wetPower=0;
        if(guard==4)d.dryWetPower=std::numeric_limits<double>::quiet_NaN();
        if(guard==5)d.blend=0;
        if(guard==6)d.blend=std::numeric_limits<double>::quiet_NaN();
        armed=true;d.quickMatch(p);armed=false;require(bits(p.output)==before,"guard modified output");++guards;
    }
    for(int rate:{44100,48000,96000}){const auto a=render(rate,128),b=render(rate,37);require(a.hash==b.hash&&bits(a.click)==bits(b.click),"block partition");}
    require(allocations==0,"process/click allocated");
    std::cout<<"{\"all_pass\":true,\"Decimal_rows\":"<<rows<<",\"maximum_output_db_error\":"<<maximum<<",\"guards\":"<<guards<<",\"partition_rate_pairs\":3,\"process_click_allocations\":"<<allocations<<",\"latency\":0}\n";
}
