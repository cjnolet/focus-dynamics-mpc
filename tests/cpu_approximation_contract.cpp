#include <focus/dynamics.hpp>
#include <array>
#include <vector>
#include <cmath>
#include <cstring>
#include <cstdio>
#include <cstdlib>
#include <new>
static bool watch=false;static unsigned allocations=0;
void* operator new(std::size_t n){if(watch)++allocations;if(void*p=std::malloc(n))return p;throw std::bad_alloc();}
void* operator new[](std::size_t n){return ::operator new(n);}
void operator delete(void*p) noexcept {std::free(p);}
void operator delete[](void*p) noexcept {std::free(p);}
static unsigned checks=0;
static void require(bool value){++checks;if(!value){std::fprintf(stderr,"failed check %u\n",checks);std::exit(1);}}
template<class T>static bool same(const T&a,const T&b){return sizeof(a)==sizeof(b)&&std::memcmp(&a,&b,sizeof(a))==0;}
static bool same(const std::vector<float>&a,const std::vector<float>&b){return a.size()==b.size()&&!std::memcmp(a.data(),b.data(),a.size()*sizeof(float));}
static void run(focus::Dynamics&d,std::vector<float>&l,std::vector<float>&r,unsigned block,focus::Parameters p){
 for(unsigned i=0;i<l.size();i+=block){const auto count=std::min<std::size_t>(block,l.size()-i);watch=true;d.process(l.data()+i,r.data()+i,count,p);watch=false;}
}
static void observers(const focus::Dynamics&a,const focus::Dynamics&b){require(same(a.currentBandGains(),b.currentBandGains()));require(same(a.gainReductionDb(),b.gainReductionDb()));require(same(a.detectorEnvelopes(),b.detectorEnvelopes()));require(same(a.quickMatchOffsetDb(),b.quickMatchOffsetDb()));}
int main(){
 constexpr unsigned n=8192;std::vector<float> il(n),ir(n);
 for(unsigned i=0;i<n/2;++i){il[i]=float(.2*std::sin(i*.071)+.07*std::cos(i*.013));ir[i]=float(.18*std::cos(i*.041));}
 unsigned reset=0,copy=0,alias=0,batch=0;
 for(float rate:{44100.f,48000.f,96000.f,192000.f}){
  focus::Parameters p;p.threshold=-36;p.priority=12;p.priority_freq=80;p.tilt=-7;p.speed=10;
  for(unsigned block:{1u,37u,128u,511u}){
   focus::Dynamics warm,fresh;warm.prepare(rate);fresh.prepare(rate);auto l=il,r=ir;run(warm,l,r,block,p);warm.reset();l=il;r=ir;auto fl=il,fr=ir;
   run(warm,l,r,block,p);run(fresh,fl,fr,block,p);require(same(l,fl)&&same(r,fr));observers(warm,fresh);++reset;
   auto copied=warm;l=il;r=ir;fl=il;fr=ir;run(warm,l,r,block,p);run(copied,fl,fr,block,p);require(same(l,fl)&&same(r,fr));observers(warm,copied);++copy;
   require(warm.latencySamples()==0);watch=true;warm.process(nullptr,nullptr,0,p);watch=false;
   // Exact overlap requires the scalar path; compare identical shared-buffer semantics.
   focus::Dynamics a,b;a.prepare(rate);b.prepare(rate);std::vector<float>x(n+1),y(n+1);for(unsigned i=0;i<n;++i)x[i]=y[i]=il[i];
   for(unsigned pos=0;pos<n;pos+=block){unsigned k=std::min(block,n-pos);watch=true;a.process(x.data()+pos,x.data()+pos+1,k,p);watch=false;for(unsigned j=0;j<k;++j)b.process(y.data()+pos+j,y.data()+pos+j+1,1,p);}
   require(same(x,y));++alias;
  }
#if defined(__clang__)
  focus::live::AnalysisBank scalar,tiled;scalar.prepare(rate);tiled.prepare(rate);
  for(unsigned pos=0;pos<n;pos+=32){std::array<double,32>x{};std::array<std::array<float,16>,32>y{};for(unsigned j=0;j<32;++j)x[j]=il[pos+j];tiled.processBlock<32>(x.data(),y.data(),32);for(unsigned j=0;j<32;++j)require(same(scalar.process(x[j]),y[j]));}++batch;
#endif
 }
 require(allocations==0);
 std::printf("{\"pass\":true,\"checks\":%u,\"reset_audio_and_observers\":%u,\"copy_continuation_audio_and_observers\":%u,\"partial_overlap_scalar_parity\":%u,\"analysis_batch_scalar_cases\":%u,\"process_cpp_allocations\":%u,\"rates\":[44100,48000,96000,192000],\"blocks\":[1,37,128,511],\"frames\":8192}\n",checks,reset,copy,alias,batch,allocations);
}
