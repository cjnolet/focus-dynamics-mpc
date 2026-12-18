#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <limits>
#include <new>
#include <vector>
#include <focus/live_analysis.hpp>
#include <focus/live_shelf.hpp>
#define private public
#include <focus/dynamics.hpp>
#undef private
extern "C" {
void* oracle_review_create(float,const float*);void oracle_review_free(void*);void oracle_review_set(void*,const float*);
void oracle_review_process(void*,float*,float*,std::size_t);
void* e056_review_create(float,const float*);void e056_review_free(void*);void e056_review_process(void*,float*,float*,std::size_t);
}
static bool armed=false;static std::size_t allocations=0;
void* operator new(std::size_t n){if(armed)++allocations;if(void*p=std::malloc(n))return p;throw std::bad_alloc();}
void* operator new[](std::size_t n){return ::operator new(n);}void operator delete(void*p)noexcept{std::free(p);}void operator delete[](void*p)noexcept{std::free(p);}void operator delete(void*p,std::size_t)noexcept{std::free(p);}void operator delete[](void*p,std::size_t)noexcept{std::free(p);}
static void require(bool b,const char*t){if(!b){std::cerr<<t<<'\n';std::exit(2);}}
static uint32_t bits(float x){uint32_t n;std::memcpy(&n,&x,4);return n;}
static void hash(uint64_t&h,float x){h^=bits(x);h*=1099511628211ULL;}
static void fz(){uint64_t v;asm volatile("mrs %0, fpcr":"=r"(v));v|=uint64_t(1)<<24;asm volatile("msr fpcr, %0"::"r"(v));}
static void sample(int at,int rate,float&l,float&r){const double t=double(at)/rate;l=float(.57*std::sin(6.283185307179586*997*t)+.31*std::sin(6.283185307179586*107*t));r=float(.53*std::sin(6.283185307179586*431*t+.2)-.29*std::sin(6.283185307179586*2909*t));if(at%701<7){l+=1.8f;r-=1.4f;}}
struct Run{uint64_t hash=1469598103934665603ULL;std::array<float,2>click{};};
static Run render(int rate,int block){focus::Dynamics d;d.prepare(float(rate));focus::Parameters p;p.threshold=-24;p.auto_gain=true;p.output=18;p.speed=23.7f;p.mix=35;p.priority_on_off=false;std::array<float,128>l{},r{};Run result;
 for(int at=0;at<2*rate;){if(at==rate/2||at==rate){armed=true;d.quickMatch(p);armed=false;result.click[at==rate?1:0]=p.output;}int stop=at<rate/2?rate/2:at<rate?rate:2*rate,n=std::min(block,stop-at);for(int i=0;i<n;++i)sample(at+i,rate,l[i],r[i]);armed=true;d.process(l.data(),r.data(),std::size_t(n),p);armed=false;for(int i=0;i<n;++i){require(std::isfinite(l[i])&&std::isfinite(r[i]),"nonfinite audio");hash(result.hash,l[i]);hash(result.hash,r[i]);}const double bound=d.inputPower*d.wetPower;require(d.dryWetPower*d.dryWetPower<=bound+1e-10*std::max(1.,bound),"PSD covariance");require(d.latencySamples()==0,"latency");at+=n;}
 armed=true;d.reset();armed=false;require(d.inputPower==0&&d.wetPower==0&&d.dryWetPower==0,"resetmoments");for(int j=0;j<33;++j)require(d.virtualGain[j]==1&&d.virtualPower[j]==0&&d.virtualClipLoss[j]==0,"resetbank");return result;}
static double benchmark(bool baseline,int trial){const int rate=48000,frames=24000;focus::Parameters p;p.threshold=-30;p.output=18;p.mix=35;p.auto_gain=true;p.priority_on_off=false;float v[]={0,-30,1,18,10,1,0,0,35,1000,0,0};focus::Dynamics d;d.prepare(float(rate));void*h=baseline?e056_review_create(float(rate),v):nullptr;std::array<float,128>l{},r{};auto start=std::chrono::steady_clock::now();for(int at=0;at<frames;at+=128){int n=std::min(128,frames-at);for(int i=0;i<n;++i)sample(at+i+trial*frames,rate,l[i],r[i]);armed=true;if(baseline)e056_review_process(h,l.data(),r.data(),n);else d.process(l.data(),r.data(),n,p);armed=false;}double ns=std::chrono::duration<double,std::nano>(std::chrono::steady_clock::now()-start).count()/frames;if(h)e056_review_free(h);return ns;}
int main(int argc,char**argv){fz();require(argc==2,"fixtures");int rows=0,fail=0;double pd,pw,cross,m,threshold,expected,maxerr=0;int hard,automatic;std::ifstream f(argv[1]);while(f>>pd>>pw>>cross>>m>>threshold>>hard>>automatic>>expected){focus::Dynamics d;d.prepare(48000);d.inputPower=pd;d.outputPower=.01;d.wetPower=pw;d.dryWetPower=cross;d.blend=m;focus::Parameters p;p.mix=float(m*100);p.threshold=float(threshold);p.auto_gain=automatic;p.knee=hard?focus::Knee::Hard:focus::Knee::Soft;p.output=-6;armed=true;d.quickMatch(p);armed=false;double e=std::abs(double(p.output)-expected);maxerr=std::max(maxerr,e);if(e>8e-6)++fail;++rows;}require(rows==675&&fail==0,"analytic fixtures");
 for(int guard=0;guard<7;++guard){focus::Dynamics d;d.prepare(48000);d.inputPower=.01;d.wetPower=.005;d.dryWetPower=.002;d.blend=.35;focus::Parameters p;p.mix=35;p.output=3.25f;auto before=bits(p.output);if(guard==0)p.bypass=true;if(guard==1)p.mix=0;if(guard==2)d.inputPower=0;if(guard==3)d.wetPower=0;if(guard==4)d.dryWetPower=std::numeric_limits<double>::quiet_NaN();if(guard==5)d.blend=0;if(guard==6)d.blend=std::numeric_limits<double>::quiet_NaN();d.virtualClipLoss.fill(10.);armed=true;d.quickMatch(p);armed=false;require(before==bits(p.output),"guard");}
 for(int rate:{44100,48000,96000}){auto a=render(rate,128),b=render(rate,37),c=render(rate,1);require(a.hash==b.hash&&a.hash==c.hash&&a.click==b.click&&a.click==c.click,"partition");}
 focus::Dynamics d;d.prepare(48000);focus::Parameters p;p.threshold=-12;p.auto_gain=false;p.output=18;p.mix=35;p.knee=focus::Knee::Hard;p.priority_on_off=false;std::array<void*,33>oracle{};std::array<double,33>power{},loss{};float v[]={0,-12,0,0,10,0,0,0,35,1000,0,0};for(int j=0;j<33;++j){v[3]=float(-30.+54.*j/32.);oracle[j]=oracle_review_create(48000,v);require(oracle[j],"oraclealloc");}
 double maxPower=0,maxLossRelative=0;int comparisons=0;for(int at=0;at<24000;++at){if(at==8000||at==16000){p.threshold=at==8000?-24.f:-18.f;p.auto_gain=true;p.knee=at==8000?focus::Knee::Soft:focus::Knee::Hard;p.mix=at==8000?100.f:35.f;v[1]=p.threshold;v[2]=1;v[5]=float(p.knee);v[8]=p.mix;for(int j=0;j<33;++j){v[3]=float(-30.+54.*j/32.);oracle_review_set(oracle[j],v);}}
 float inl,inr;sample(at,48000,inl,inr);float l=inl,r=inr;armed=true;d.process(&l,&r,1,p);armed=false;for(int j=0;j<33;++j){float ol=inl,orr=inr;armed=true;oracle_review_process(oracle[j],&ol,&orr,1);armed=false;const double pl=ol,pr=orr,cl=std::clamp(pl,-.99,.99),cr=std::clamp(pr,-.99,.99);const double po=.5*(cl*cl+cr*cr),ls=.5*(std::max(0.,pl*pl-cl*cl)+std::max(0.,pr*pr-cr*cr));power[j]+=d.meterSmoothing*(po-power[j]);loss[j]+=d.meterSmoothing*(ls-loss[j]);if(at%128==127||at==23999){const double pe=std::abs(power[j]-d.virtualPower[j]);const double le=std::abs(loss[j]-d.virtualClipLoss[j])/(1.+loss[j]);maxPower=std::max(maxPower,pe);maxLossRelative=std::max(maxLossRelative,le);require(pe<=1e-7,"constantOutput clippedpoweroracle");require(le<=1e-7,"constantOutput cliplossoracle");require(d.virtualPower[j]>=0&&d.virtualClipLoss[j]>=0,"nonnegativepower");++comparisons;}}}
 for(auto h:oracle)oracle_review_free(h);
 require(allocations==0,"process/click/reset allocated");std::array<double,5>base{},cand{};for(int t=0;t<5;++t){base[t]=benchmark(true,t);cand[t]=benchmark(false,t);}auto bs=base,cs=cand;std::sort(bs.begin(),bs.end());std::sort(cs.begin(),cs.end());
 std::cout.precision(17);std::cout<<"{\"all_pass\":true,\"Decimal_rows\":"<<rows<<",\"math_failures\":"<<fail<<",\"max_analytic_db_error\":"<<maxerr<<",\"guards\":7,\"rate_partition_pairs\":6,\"PSD_checks\":true,\"reset_bank_checked\":true,\"process_click_reset_allocations\":"<<allocations<<",\"oracle_comparisons\":"<<comparisons<<",\"oracle_max_power_error\":"<<maxPower<<",\"oracle_max_cliploss_relative_error\":"<<maxLossRelative<<",\"bank_arrays_bytes\":"<<4*33*sizeof(double)<<",\"candidate_object_bytes\":"<<sizeof(focus::Dynamics)<<",\"latency\":0,\"microbenchmark\":{\"trials\":5,\"frames_per_trial\":24000,\"E056_median_ns_per_frame\":"<<bs[2]<<",\"candidate_median_ns_per_frame\":"<<cs[2]<<",\"ratio\":"<<cs[2]/bs[2]<<",\"E056_min\":"<<bs.front()<<",\"E056_max\":"<<bs.back()<<",\"candidate_min\":"<<cs.front()<<",\"candidate_max\":"<<cs.back()<<",\"MPC_CPU_measured\":false}}\n";
}
