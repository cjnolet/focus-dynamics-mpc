// Focus-specific transport recipe; DSP Lab owns float stream validation.
#include <focus/dynamics.hpp>
#include <array>
#include <cstdio>
#include <cstdlib>
#include <cmath>
int main(int argc,char**argv){
 if(argc!=16)return 2;
 const float rate=std::strtof(argv[1],nullptr);const int block=std::atoi(argv[2]);
 if(block<1||block>511)return 3;
 focus::Dynamics d;d.prepare(rate);focus::Parameters p;
 p.bypass=std::atoi(argv[3]);p.threshold=std::strtof(argv[4],nullptr);p.auto_gain=std::atoi(argv[5]);p.output=std::strtof(argv[6],nullptr);
 p.speed=std::strtof(argv[7],nullptr);p.knee=std::atoi(argv[8])?focus::Knee::Soft:focus::Knee::Hard;
 p.priority=std::strtof(argv[9],nullptr);p.tilt=std::strtof(argv[10],nullptr);p.mix=std::strtof(argv[11],nullptr);p.priority_freq=std::strtof(argv[12],nullptr);
 p.priority_type=static_cast<focus::PriorityType>(std::atoi(argv[13]));p.priority_on_off=std::atoi(argv[14]);
 const int automation=std::atoi(argv[15]);unsigned position=0;
 std::array<float,1022> inter{};std::array<float,511> l{},r{};
 while(const auto items=std::fread(inter.data(),2*sizeof(float),block,stdin)){
  if(automation){const int epoch=(position/8192)%4;p.priority=epoch%2?-18.f:18.f;p.tilt=epoch%2?-12.f:12.f;p.priority_freq=epoch%2?35.f:16000.f;p.priority_type=static_cast<focus::PriorityType>(epoch%3);p.speed=epoch%2?1.f:400.f;}
  for(std::size_t i=0;i<items;++i){l[i]=inter[2*i];r[i]=inter[2*i+1];}
  d.process(l.data(),r.data(),items,p);
  for(std::size_t i=0;i<items;++i){inter[2*i]=l[i];inter[2*i+1]=r[i];}
  if(std::fwrite(inter.data(),2*sizeof(float),items,stdout)!=items)return 4;
  position+=unsigned(items);
 }
 return d.latencySamples()!=0;
}
