// Focus-specific finite workload for DSP Lab serial A/B timing and checksums.
// In-memory signals only; no reference plugin and no production source edits.
#include <focus/dynamics.hpp>
#include <array>
#include <cmath>
#include <csignal>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
int main(int argc,char**argv){

 const int mode=argc>1?std::atoi(argv[1]):0;
 focus::Dynamics dsp;dsp.prepare(44100.f);
 focus::Parameters p;p.auto_gain=true;p.threshold=mode==0?0.f:-48.f;
 p.priority=9.2f;p.priority_freq=79.f;p.tilt=-5.7f;p.speed=argc>3?std::strtof(argv[3],nullptr):10.f;p.priority_type=focus::PriorityType::LowShelf;p.bypass=mode==2;
 std::array<float,128> left{},right{},sourceL{},sourceR{};
 std::uint32_t rng=0x42fc31;
 for(int i=0;i<128;++i){rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;
  const float n=(float(rng&65535)/32768.f-1.f)*.15f;
  sourceL[i]=mode==3?0.f:n+.3f*std::sin(i*.19f);sourceR[i]=mode==3?0.f:-n+.25f*std::cos(i*.11f);}
 std::uint64_t blocks=0;double sum=0;
 const std::uint64_t iterations=argc>2?std::strtoull(argv[2],nullptr,10):10000;
 for(;blocks<iterations;){left=sourceL;right=sourceR;dsp.process(left.data(),right.data(),128,p);sum+=double(left[blocks&127])+right[(blocks+37)&127];++blocks;}
 std::printf("mode=%d blocks=%llu checksum=%.17g finite=%d\n",mode,(unsigned long long)blocks,sum,int(std::isfinite(sum)));
 return std::isfinite(sum)?0:1;
}
