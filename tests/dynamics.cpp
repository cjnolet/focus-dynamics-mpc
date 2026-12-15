#include <focus/dynamics.hpp>
#include <array>
#include <cmath>
#include <iostream>

int main() {
 focus::Dynamics d; d.prepare(48000);
 std::array<float,4096> l{},r{},original{};
 for(std::size_t i=0;i<l.size();++i) original[i]=.5f*std::sin(float(i)*.13f);
 focus::Parameters p; p.auto_gain=false;
 l=r=original; d.process(l.data(),r.data(),l.size(),p);
 for(std::size_t i=0;i<l.size();++i)
  if(std::abs(l[i]-original[i])>1e-5f || std::abs(r[i]-original[i])>1e-5f) return 1;
 p.threshold=-24;
 for(int block=0;block<30;++block) {
  l=r=original; d.process(l.data(),r.data(),l.size(),p);
  for(std::size_t i=0;i<l.size();++i)
   if(!std::isfinite(l[i]) || std::abs(l[i]-r[i])>1e-6f) return 2;
 }
 float wetEnergy=0, dryEnergy=0;
 for(std::size_t i=0;i<l.size();++i) {wetEnergy+=l[i]*l[i]; dryEnergy+=original[i]*original[i];}
 if(wetEnergy>=dryEnergy*.7f) return 3;
 p.bypass=true; p.output=24; l=r=original;
 d.process(l.data(),r.data(),l.size(),p);
 if(l!=original || r!=original) return 4;
 p.bypass=false; p.output=0; p.mix=0; l=r=original;
 d.process(l.data(),r.data(),l.size(),p);
 if(l!=original || r!=original) return 5;
 d.prepare(48000); l.fill(0); r.fill(0); p.mix=100;
 d.process(l.data(),r.data(),l.size(),p);
 for(float x:l) if(x!=0) return 6;
 // Matching controls must affect audio, not merely exist in a parameter list.
 auto render=[&](focus::Parameters controls) {
  d.prepare(48000);
  for(int b=0;b<12;++b) {l=r=original; d.process(l.data(),r.data(),l.size(),controls);}
  return l;
 };
 auto reference=render(p);
 for(int control=0;control<7;++control) {
  auto q=p;
  if(control==0) q.threshold=-12;
  if(control==1) q.auto_gain=true;
  if(control==2) q.output=3;
  if(control==3) q.speed=400;
  if(control==4) q.knee=focus::Knee::Hard;
  if(control==5) q.tilt=12;
  if(control==6) q.priority=18;
  auto changed=render(q);
  float error=0;
  for(std::size_t i=0;i<changed.size();++i) error+=std::abs(changed[i]-reference[i]);
  if(error<1e-5f) {std::cerr<<"Inactive control "<<control<<'\n'; return 7;}
 }
 auto q=p; q.priority=12;
 auto enabled=render(q); q.priority_on_off=false;
 if(render(q)==enabled) return 8;
 q=p; q.priority=12;
 auto bell=render(q); q.priority_type=focus::PriorityType::HighShelf;
 if(render(q)==bell) return 9;
 q.priority_type=focus::PriorityType::Bell; q.priority_freq=100;
 if(render(q)==bell) return 10;
 render(p); auto matched=p; d.quickMatch(matched);
 if(!(matched.output>0 && matched.output<=24)) return 11;
 // The block renderer must preserve the sample-by-sample core result.
 d.prepare(48000); l=r=original; d.process(l.data(),r.data(),l.size(),p);
 auto block=l; d.prepare(48000); l=r=original;
 for(std::size_t i=0;i<l.size();++i) d.process(l.data()+i,r.data()+i,1,p);
 if(l!=block) return 12;
 // IDX's Priority switch gates the band shape, while Tilt remains active.
 q=p; q.priority=0; q.tilt=12; q.priority_on_off=true;
 auto tilted=render(q);q.priority_on_off=false;
 if(render(q)!=tilted) return 13;
 q.tilt=0;
 if(render(q)==tilted) return 14;
 // The measured IDX shelves are complementary under gain sign inversion.
 for(float gain : {-12.f,12.f}) {
  q=p;q.priority=gain;q.priority_type=focus::PriorityType::LowShelf;
  auto low=render(q);q.priority=-gain;q.priority_type=focus::PriorityType::HighShelf;
  auto high=render(q);
  for(std::size_t i=0;i<low.size();++i) if(std::abs(low[i]-high[i])>1e-5f) return 15;
 }
 std::cout<<"DSP control and block consistency tests passed\n";
}
