#include <focus/dynamics.hpp>
#include <vector>
#include <cmath>
#include <cstring>
#include <iostream>
struct Audio {std::vector<float> l,r;explicit Audio(int n):l(n),r(n){}};
Audio input(int rate){Audio x(8192);for(int n=0;n<8192;++n){x.l[n]=float(.3*std::sin(6.283185307179586*997*n/rate));x.r[n]=float(.2*std::sin(6.283185307179586*137*n/rate));}return x;}
void render(focus::Dynamics& d,Audio& x,int mode){
    focus::Parameters p;p.threshold=-42;p.speed=1;p.auto_gain=true;p.mix=63;
    for(int a=0;a<8192;){const int next=(a/2048+1)*2048;int z=mode==0?1:(mode==1?128:1+(a*17+43)%257);z=std::min({z,next-a,8192-a});
        if(a>=2048){p.priority=12;p.priority_freq=333;p.tilt=-7;}
        if(a>=4096){p.knee=focus::Knee::Hard;p.speed=71.37f;p.output=8;}
        if(a>=6144){p.threshold=-18;p.mix=22;p.auto_gain=false;}
        d.process(x.l.data()+a,x.r.data()+a,z,p);a+=z;
    }
}
bool exact(const Audio&a,const Audio&b){return std::memcmp(a.l.data(),b.l.data(),a.l.size()*sizeof(float))==0&&std::memcmp(a.r.data(),b.r.data(),a.r.size()*sizeof(float))==0;}
int main(){int failures=0,checks=0;for(int rate:{8000,44100,48000,88200,96000,192000}){
    focus::Dynamics d;d.prepare(float(rate));auto base=input(rate);render(d,base,0);
    for(int mode:{1,2}){focus::Dynamics x;x.prepare(float(rate));auto y=input(rate);render(x,y,mode);failures+=!exact(base,y);++checks;
        x.reset();y=input(rate);render(x,y,mode);failures+=!exact(base,y);++checks;
        for(float v:y.l)failures+=!std::isfinite(v);for(float v:y.r)failures+=!std::isfinite(v);failures+=x.latencySamples()!=0;
    }
}std::cout<<"{\"all_pass\":"<<(failures?"false":"true")<<",\"failures\":"<<failures<<",\"block_reset_comparisons\":"<<checks<<"}\n";return failures?1:0;}
