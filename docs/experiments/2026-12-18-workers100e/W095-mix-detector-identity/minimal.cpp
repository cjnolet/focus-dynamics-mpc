#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <iostream>
#include <memory>
#include <vector>
#define private public
#include "focus/dynamics.hpp"
#undef private
static void need(bool v,const char* m){if(!v){std::cerr<<m<<"\n";std::exit(1);}}
static std::vector<float> rendered(float rate,std::size_t block){
 auto h=std::make_unique<focus::LiveDynamics>();h->prepare(rate);std::vector<float> v(2*4096);
 for(std::size_t at=0;at<4096;){std::size_t seg=at/512,z=std::min(at+block,(seg+1)*512);
 focus::Parameters p;p.threshold=-36;p.auto_gain=false;p.output=-12;p.mix=float((seg*37)%101);p.bypass=seg==3;p.speed=3.7f;p.priority=6.f;p.tilt=-1.3f;
 std::vector<float> l(z-at),r(z-at);for(std::size_t i=at;i<z;++i){l[i-at]=float(.2*std::sin(i*.173));r[i-at]=float(.13*std::cos(i*.077));}
 h->process(l.data(),r.data(),l.size(),p);for(std::size_t i=at;i<z;++i){v[2*i]=l[i-at];v[2*i+1]=r[i-at];}at=z;}
 return v;
}
int main(){std::size_t recurrence=0,envelopes=0,finite=0,blocks=0,onsets=0,empty=0,resets=0,event=0;double maxErr=0.;
 for(float rate:{8000.f,44100.f,48000.f,88200.f,96000.f,192000.f}){
 auto h=std::make_unique<focus::LiveDynamics>();h->prepare(rate);auto filters=h->analysis;std::array<double,16> e{};double m=1.;
 for(std::size_t i=0;i<4096;++i){focus::Parameters p;p.threshold=-36;p.auto_gain=false;p.output=-12;p.mix=float(((i/512)*37)%101);p.bypass=(i/512)==3;p.speed=3.7f;
 float l=float(.2*std::sin(i*.173)),r=float(.13*std::cos(i*.077));const double mid=.5*(double(l)+double(r));
 m+=(double(p.mix)*.01-m)*h->controlSmoothing;
 h->process(&l,&r,1,p);double err=std::abs(m-h->detectorMix);maxErr=std::max(maxErr,err);need(err<=8*std::numeric_limits<double>::epsilon()*(i+1),"mix recurrence");need(h->detectorMix>=0.&&h->detectorMix<=1.,"mix range");++recurrence;
 for(std::size_t b=0;b<16;++b){double a=std::abs(filters[b].process(h->detectorMix*mid))*double(h->detectorScale);e[b]+=(a-e[b])*double(a>e[b]?h->attackCoeff[b]:h->releaseCoeff[b]);need(e[b]==h->energy[b],"independent detector replay");++envelopes;need(std::isfinite(h->bandGain[b])&&h->bandGain[b]>0.f&&h->bandGain[b]<=1.f,"gain domain");++finite;}
 need(std::isfinite(l)&&std::isfinite(r)&&std::abs(l)<=.990001f&&std::abs(r)<=.990001f,"output finite");++finite;
 if(i==0){need(h->detectorMix<1.,"event sample response");++event;}}
 auto eold=h->energy;double mold=h->detectorMix;h->process(nullptr,nullptr,0,{});need(eold==h->energy&&mold==h->detectorMix,"empty state");++empty;
 h->reset();need(h->detectorMix==1.&&h->energy==std::array<double,16>{},"reset");++resets;
 auto a=rendered(rate,1);for(auto b:{37u,128u}){need(a==rendered(rate,b),"block identity");++blocks;}
 need(a==rendered(rate,1),"reset reproducibility");++resets;
 h->prepare(rate);focus::Parameters p;p.threshold=-36;p.auto_gain=false;p.output=-12;p.mix=63;std::array<float,64>l{},r{};l[17]=r[17]=.125f;h->process(l.data(),r.data(),64,p);std::size_t onset=64;for(std::size_t i=0;i<64;++i)if(l[i]!=0.f||r[i]!=0.f){onset=i;break;}need(onset==17&&h->latencySamples()==0,"onset API0");++onsets;
 }
 std::cout<<"{\"all_pass\":true,\"mix_recurrence_checks\":"<<recurrence<<",\"max_mix_error\":"<<maxErr<<",\"independent_envelope_checks\":"<<envelopes<<",\"finite_domain_checks\":"<<finite<<",\"block_comparisons\":"<<blocks<<",\"reset_checks\":"<<resets<<",\"empty_checks\":"<<empty<<",\"event_sample_checks\":"<<event<<",\"onset_API0_checks\":"<<onsets<<"}\n";
}
