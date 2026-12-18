#include <focus/dynamics.hpp>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <stdexcept>

namespace {
void need(bool b,const char* s){if(!b)throw std::runtime_error(s);}
std::uint32_t bits(float x){std::uint32_t n;std::memcpy(&n,&x,4);return n;}
struct Meter {
    double a,p=0.;explicit Meter(int rate):a(1.-std::exp(-1./(rate*.3))){}
    void add(float l,float r){p+=a*(.5*(double(l)*l+double(r)*r)-p);}
};
struct Config {float output,mix,level;bool automatic;int history;};
const std::array<Config,6> configs{{
    {-3.75f,100.f,.08f,false,1},{.2499990463256836f,35.f,.15f,false,2},
    {-1.2500005960464478f,75.f,.3f,true,1},{.75f,100.f,.92f,false,3},
    {8.25f,35.f,.8f,true,2},{-.025f,100.f,.92f,true,3}
}};
struct Result{float selected;double error;std::uint64_t clipped=0;};
Result stream(const Config& c,int rate,bool click,float constant=0.f) {
    focus::Dynamics dsp;dsp.prepare(float(rate));
    focus::Parameters p;p.threshold=-24.f;p.output=click?c.output:constant;
    p.auto_gain=c.automatic;p.mix=c.mix;p.priority_on_off=false;
    p.knee=focus::Knee::Hard;
    Meter in(rate),out(rate);
    std::array<float,128> l{},r{};
    const int end=rate*2,event=rate*3/2;
    std::uint64_t clipped=0;
    for(int at=0;at<end;) {
        if(at==event){
            if(c.history==1)p.threshold=-30.f;
            if(c.history==2)p.mix=63.f;
            if(c.history==3)p.knee=focus::Knee::Soft;
        }
        int n=std::min(128,end-at);if(at<event)n=std::min(n,event-at);
        for(int i=0;i<n;++i){l[i]=c.level;r[i]=c.level;in.add(l[i],r[i]);}
        dsp.process(l.data(),r.data(),n,p);
        for(int i=0;i<n;++i){need(std::isfinite(l[i])&&std::isfinite(r[i]),"nonfinite");out.add(l[i],r[i]);clipped+=(std::abs(l[i])>=.989999f)+(std::abs(r[i])>=.989999f);}
        at+=n;
    }
    const auto before=p;
    if(click)dsp.quickMatch(p);
    need(p.threshold==before.threshold&&p.mix==before.mix&&p.auto_gain==before.auto_gain&&p.knee==before.knee,"other control changed");
    need(std::isfinite(p.output)&&p.output>=-30.f&&p.output<=24.f,"illegal Output");
    need(dsp.latencySamples()==0,"latency");
    return {p.output,10.*std::log10(out.p/in.p),clipped};
}
}
int main(){
    try{
        unsigned neutral=0,rawAuthority=0,quantizedAnchors=0,recent=0;
        double maximum=0.;std::cout<<std::setprecision(17)<<"{\"cases\":[";
        bool first=true;
        for(int rate:{48000,96000}) {
            for(float raw:{-.025f,.025f}) {
                focus::Dynamics dsp;dsp.prepare(float(rate));
                focus::Parameters p;p.threshold=0;p.auto_gain=false;p.priority_on_off=false;p.output=raw;
                std::array<float,128> l{},r{};
                for(int at=0;at<rate;++at){float l=.08f,r=-.08f;dsp.process(&l,&r,1,p);need(l==.08f&&r==-.08f,"quantized neutral not unity");}
                const auto b=bits(p.output);dsp.quickMatch(p);need(bits(p.output)==b,"raw neutral moved");++neutral;
                p.output=raw<0?-.035f:.035f;const auto requested=bits(p.output);dsp.quickMatch(p);
                need(bits(p.output)!=requested,"unprocessed raw request inherited neutral authority");++rawAuthority;
            }
            for(auto c:configs) {
                const auto chosen=stream(c,rate,true);
                const auto low=stream(c,rate,false,-30),high=stream(c,rate,false,24);
                need(low.error<=0&&high.error>=0,"fresh bracket missing");
                const auto replay=stream(c,rate,false,chosen.selected);
                maximum=std::max(maximum,std::abs(replay.error));++recent;
                if(!first)std::cout<<',';first=false;
                std::cout<<"{\"rate\":"<<rate<<",\"initial_output\":"<<c.output<<",\"mix\":"<<c.mix
                    <<",\"automatic\":"<<(c.automatic?"true":"false")<<",\"history\":"<<c.history
                    <<",\"selected\":"<<chosen.selected<<",\"recent_error\":"<<replay.error
                    <<",\"initial_clipped\":"<<chosen.clipped<<",\"within_point1dB\":"<<(std::abs(replay.error)<=.1?"true":"false")<<'}';
            }
        }
        for(auto pair:std::array<std::array<float,2>,7>{{{{-3.75f,-3.7f}},{{.2499990463256836f,.2f}},{{-1.2500005960464478f,-1.3f}},{{.75f,.8f}},{{8.25f,8.3f}},{{-.025f,0.f}},{{24.f,24.f}}}}) {
            need(bits(focus::quantizeOutputDb(pair[0]))==bits(pair[1]),"fixed-law anchor changed");++quantizedAnchors;
        }
        std::cout<<"],\"neutral_raw_checks\":"<<neutral<<",\"unprocessed_raw_authority_checks\":"<<rawAuthority
            <<",\"quantizer_anchors\":"<<quantizedAnchors<<",\"recent_checks\":"<<recent
            <<",\"maximum_error_dB\":"<<maximum<<",\"all_pass\":"<<(maximum<=.1?"true":"false")<<"}\n";
        return maximum<=.1?0:1;
    }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 2;}
}
