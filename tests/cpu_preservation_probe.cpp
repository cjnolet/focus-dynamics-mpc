// One Focus recipe per process; DSP Lab owns byte comparison and scratch cleanup.
#include <focus/dynamics.hpp>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <algorithm>
template<class T>void emit(T x){if(!std::isfinite(double(x)))std::abort();std::fwrite(&x,sizeof(x),1,stdout);}
int main(int argc,char**argv){
 const float rate=argc>1?std::strtof(argv[1],nullptr):48000.f;
 const int block=argc>2?std::atoi(argv[2]):128;
 if(block<1||block>511)return 2;
 focus::Dynamics dsp;dsp.prepare(rate);focus::Parameters p;
 p.threshold=-36;p.priority=18;p.tilt=12;p.speed=10;p.auto_gain=false;
 std::array<float,511> l{},r{};
 for(int phase=0;phase<7;++phase){
  std::fprintf(stderr,"phase=%d rate=%.0f block=%d\n",phase,double(rate),block);
  if(phase==5)dsp.reset();
  p.priority_type=static_cast<focus::PriorityType>(phase%3);
  p.priority_freq=phase%2?50.f:14000.f;p.priority_on_off=phase!=5;
  p.priority=phase%2?-18.f:18.f;p.tilt=phase%2?-12.f:12.f;
  p.speed=phase==3?1.f:phase==4?400.f:10.f;
  p.bypass=phase==2;p.mix=phase==4?0.f:phase==6?37.f:100.f;
  p.auto_gain=phase==5;p.output=phase==4?24.f:0.f;
  const int frames=(phase==0||phase==5)?40000:(phase==2||phase==4)?50000:12000;
  for(int at=0;at<frames;at+=block){
   const int n=std::min(block,frames-at);
   for(int i=0;i<n;++i){
    const double t=double(at+i)/rate;
    const bool silent=phase==0||phase==2||phase==4||phase==5;
    l[i]=silent?0.f:float(.29*std::sin(631.7*t)+.11*std::cos(17612.7*t));
    r[i]=silent?0.f:float(-.21*std::cos(6121.3*t)+.17*std::sin(2831.9*t));
    if(phase==6){l[i]*=1e-34f;r[i]=(at+i)%5?-l[i]:-0.f;}
   }
   dsp.process(l.data(),r.data(),std::size_t(n),p);
   std::fwrite(l.data(),sizeof(float),std::size_t(n),stdout);
   std::fwrite(r.data(),sizeof(float),std::size_t(n),stdout);
   if((at/block)%32==0){
    for(auto v:dsp.detectorEnvelopes())emit(v);
    for(auto v:dsp.currentBandGains())emit(v);
    for(auto v:dsp.gainReductionDb())emit(v);
    emit(dsp.quickMatchOffsetDb());
   }
  }
 }
 emit(dsp.latencySamples());
}
