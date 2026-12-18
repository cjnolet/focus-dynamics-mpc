#include <focus/dynamics.hpp>
#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <stdexcept>
struct Result {float selected;double error;unsigned clips;};
Result render(int rate,float initial,float mix,bool click,float constant=0.f) {
    focus::Dynamics dsp;dsp.prepare(float(rate));focus::Parameters p;
    p.threshold=0;p.auto_gain=false;p.output=click?initial:constant;
    p.mix=mix;p.priority_on_off=false;p.knee=focus::Knee::Hard;
    const double a=1.-std::exp(-1./(double(rate)*.3));double input=0,output=0;
    std::array<float,128> left{},right{};unsigned clips=0;
    const int event=rate*3/2,end=rate*2;
    for(int at=0;at<end;){
        if(at==event)p.threshold=-12.f;
        int n=std::min(128,end-at);if(at<event)n=std::min(n,event-at);
        for(int i=0;i<n;++i){left[i]=.3f;right[i]=.3f;input+=a*(double(.3f)*.3f-input);}
        dsp.process(left.data(),right.data(),n,p);
        for(int i=0;i<n;++i){
            if(!std::isfinite(left[i])||!std::isfinite(right[i]))throw std::runtime_error("nonfinite");
            output+=a*(.5*(double(left[i])*left[i]+double(right[i])*right[i])-output);
            if(at+i<event)clips+=(std::abs(left[i])>=.989999f)+(std::abs(right[i])>=.989999f);
        }
        at+=n;
    }
    if(click)dsp.quickMatch(p);
    if(p.threshold!=-12.f||p.auto_gain||p.mix!=mix||p.priority_on_off||p.knee!=focus::Knee::Hard||dsp.latencySamples())throw std::runtime_error("contract changed");
    return {p.output,10.*std::log10(output/input),clips};
}
int main(){
    try{std::cout<<std::setprecision(17)<<"{\"cases\":[";bool first=true,pass=true;double maximum=0.;
        for(int rate:{48000,96000})for(float initial:{17.25f,23.35f})for(float mix:{35.f,100.f}){
            const auto actual=render(rate,initial,mix,true);
            const auto replay=render(rate,initial,mix,false,actual.selected);
            const auto low=render(rate,initial,mix,false,-30.f),high=render(rate,initial,mix,false,24.f);
            const bool ok=actual.clips>0&&std::abs(replay.error)<=.1&&low.error<=0&&high.error>=0;
            pass=pass&&ok;maximum=std::max(maximum,std::abs(replay.error));
            if(!first)std::cout<<',';first=false;
            std::cout<<"{\"rate\":"<<rate<<",\"initial_output\":"<<initial<<",\"mix\":"<<mix<<",\"selected_output\":"<<actual.selected
                <<",\"initial_clipped\":"<<actual.clips<<",\"recent_error_dB\":"<<replay.error<<",\"low\":"<<low.error<<",\"high\":"<<high.error<<",\"pass\":"<<(ok?"true":"false")<<'}';
        }
        std::cout<<"],\"checks\":8,\"maximum_error_dB\":"<<maximum<<",\"all_pass\":"<<(pass?"true":"false")<<"}\n";return pass?0:1;
    }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 2;}
}
