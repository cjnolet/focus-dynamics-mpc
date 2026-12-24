#pragma once
// H053 exact serial transition/state codec. Publication is provided separately.
// FQCHv1/96 retains P/T. FQCHv2/136 adds Mix; old readers reject new length.
#include <array>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <limits>
#include <string_view>
#include <vector>
#include "quick_match_state.hpp"
#include "physical_unit_text.hpp"
namespace h007 {
using Bytes=std::vector<std::uint8_t>;
inline std::uint32_t bits(float x){std::uint32_t n;std::memcpy(&n,&x,4);return n;}
inline std::uint64_t bits(double x){std::uint64_t n;std::memcpy(&n,&x,8);return n;}
inline std::uint32_t at32(const std::uint8_t* p){std::uint32_t n=0;for(int i=0;i<4;++i)n|=std::uint32_t(p[i])<<(8*i);return n;}
inline std::uint64_t at64(const std::uint8_t* p){std::uint64_t n=0;for(int i=0;i<8;++i)n|=std::uint64_t(p[i])<<(8*i);return n;}
inline float f32(std::uint32_t n){float x;std::memcpy(&x,&n,4);return x;}
inline double f64(std::uint64_t n){double x;std::memcpy(&x,&n,8);return x;}
inline void put32(Bytes& b,std::uint32_t n){for(int i=0;i<4;++i)b.push_back(std::uint8_t(n>>(8*i)));}
inline void put64(Bytes& b,std::uint64_t n){for(int i=0;i<8;++i)b.push_back(std::uint8_t(n>>(8*i)));}
inline void replace32(Bytes& b,std::size_t p,std::uint32_t n){for(int i=0;i<4;++i)b[p+i]=std::uint8_t(n>>(8*i));}
inline double low(int a){return a==0?-18.:(a==1?-12.:0.);}
inline double high(int a){return a==2?100.:-low(a);}
inline double inverse(int a,double physical){return (physical-low(a))/((high(a)-low(a))*.001);}
inline double forward(int a,double s){const double v=low(a)+((high(a)-low(a))*.001)*s;const double i=std::floor(v);return a==2?i+std::floor((v-i)+.5):i+.1*std::floor((v-i)*10.+.5);}
inline bool textRaw(int a,const char* text,float& out){
 double x=0.;if(!focus::physicalText::parse(text,a==2?"%":"dB",x)||x<low(a)||x>high(a))return false;
 // Source order matters at half-tenth: inverse-state first, then /1000.
 out=float(inverse(a,x)/1000.);return true;
}
struct Delivery{float raw=.5f;double shell=500.,framework=500.,physical=0.,held=0.;};
using History=std::array<Delivery,3>;
inline bool same(const Delivery& a,const Delivery& b){return bits(a.raw)==bits(b.raw)&&bits(a.shell)==bits(b.shell)&&bits(a.framework)==bits(b.framework)&&bits(a.physical)==bits(b.physical)&&bits(a.held)==bits(b.held);}
inline Delivery reset(int a,float raw){Delivery d;d.raw=raw;d.shell=d.framework=double(raw)*1000.;d.physical=d.held=forward(a,d.shell);return d;}
inline bool write(Delivery& d,int a,float raw){
 if(!std::isfinite(raw)||raw<0.f||raw>1.f)return false;
 d.raw=raw;double s=double(raw)*1000.;if(s<0.)s=0.;else if(s>1000.)s=1000.;
 const bool dispatch=!(std::fabs(s-d.shell)<.01);
 if(dispatch){d.shell=s;if(d.framework!=s){d.framework=s;if(inverse(a,d.physical)!=s)d.physical=forward(a,s);if(std::fabs(d.physical-d.held)>=1.e-10)d.held=d.physical;}}
 return dispatch;
}
inline bool grid(int a,double x){if(a==2)return std::isfinite(x)&&x>=0.&&x<=100.&&std::floor(x)==x;for(int i=int(low(a));i<=int(high(a));++i)for(int j=0;j<10;++j){const double q=double(i)+.1*double(j);if(q>=low(a)&&q<=high(a)&&bits(q)==bits(x))return true;}return false;}
// A necessary bounded raw/text reachability relation, not a complete text-history proof.
// On raw input latest public state is within shell .01. On legal text, SDK raw is
// exactly the normalization of a .1-grid target between source forward endpoints
// for a suppressed current request, with one float-ULP allowance for G077's old
// algebraically equivalent text normalization operation order.
template<class Param> inline bool valid(int a,const Delivery& d,float publicRaw,const Param& p){
 if(!std::isfinite(d.raw)||bits(d.raw)!=bits(publicRaw)||d.raw<0.f||d.raw>1.f)return false;
 if(!std::isfinite(d.shell)||!std::isfinite(d.framework)||!std::isfinite(d.physical)||!std::isfinite(d.held))return false;
 if(d.shell<0.||d.shell>1000.||bits(d.shell)!=bits(d.framework)||!grid(a,d.physical)||bits(d.physical)!=bits(d.held))return false;
 if(bits(d.physical)!=bits(forward(a,d.shell))&&inverse(a,d.physical)!=d.framework)return false;
 if(std::fabs(double(publicRaw)*1000.-d.shell)<.01)return true;
 if(a==2)return false; // Mix has no canonical .1-dB text mirror adaptation.
 float rlo=float(std::max(0.,d.shell-.01)/1000.);
 float rhi=float(std::min(1000.,d.shell+.01)/1000.);
 rlo=std::max(0.f,std::nextafter(rlo,-std::numeric_limits<float>::infinity()));
 rhi=std::min(1.f,std::nextafter(rhi,std::numeric_limits<float>::infinity()));
 const double qlo=forward(a,double(rlo)*1000.),qhi=forward(a,double(rhi)*1000.);
 for(int i=int(low(a));i<=int(high(a));++i)for(int j=0;j<10;++j){const double q=double(i)+.1*double(j);if(q>=qlo&&q<=qhi&&q>=low(a)&&q<=high(a)&&bits(p.toNormalised(float(q)))==bits(publicRaw))return true;}
 return false;
}
template<class Plugin> inline bool hidden(const History& h,const Plugin& p){for(int a=0;a<3;++a){auto d=h[a];d.raw=p.getNormalised(a+5);if(!same(d,reset(a,d.raw)))return true;}return false;}
template<class Plugin> inline bool encode(const History& h,const Plugin& p,Bytes& out){
 History s=h;for(int a=0;a<3;++a){s[a].raw=p.getNormalised(a+5);if(!valid(a,s[a],s[a].raw,p.param(a+5)))return false;}
 const bool mixHidden=!same(s[2],reset(2,s[2].raw));const int axes=mixHidden?3:2;const std::uint32_t size=mixHidden?136:96;
 Bytes b;b.reserve(size);b.insert(b.end(),{'F','Q','C','H'});put32(b,mixHidden?2:1);put32(b,size);put32(b,mixHidden?7:3);
 for(int a=0;a<axes;++a){const auto& d=s[a];put32(b,a);put32(b,bits(d.raw));put64(b,bits(d.shell));put64(b,bits(d.framework));put64(b,bits(d.physical));put64(b,bits(d.held));}
 out=std::move(b);return true;
}
template<class Plugin> inline bool decode(const std::uint8_t* b,std::size_t n,const std::array<float,387>& publicRaw,const Plugin& p,History& out){
 if(!b||(n!=96&&n!=136)||std::memcmp(b,"FQCH",4))return false;
 const bool v1=n==96&&at32(b+4)==1&&at32(b+8)==96&&at32(b+12)==3;
 const bool v2=n==136&&at32(b+4)==2&&at32(b+8)==136&&at32(b+12)==7;
 if(!v1&&!v2)return false;
 History s;for(int a=0;a<3;++a)s[a]=reset(a,publicRaw[a+5]);
 for(int a=0;a<(v2?3:2);++a){const auto* q=b+16+40*a;if(at32(q)!=std::uint32_t(a))return false;auto& d=s[a];d.raw=f32(at32(q+4));d.shell=f64(at64(q+8));d.framework=f64(at64(q+16));d.physical=f64(at64(q+24));d.held=f64(at64(q+32));if(!valid(a,d,publicRaw[a+5],p.param(a+5)))return false;}
 out=s;return true;
}
struct Staged{History history;Bytes legacy;std::uint32_t version=0,extra=0;bool hasHistory=false;};
// Entire actual SDK base/control/tail validation completes before original SDK
// is called. One quiescent commit follows; no concurrent all-control transaction.
template<class Plugin> inline bool stage(const std::uint8_t* b,std::size_t n,const Plugin& p,Staged& out){
 if(!b||n<16||n>1024*1024||std::memcmp(b,"MPCP",4))return false;
 std::size_t at=4;auto need=[&](std::size_t c){return at<=n&&c<=n-at;};
 auto u32=[&](std::uint32_t& v){if(!need(4))return false;v=at32(b+at);at+=4;return true;};
 auto number=[&](float& v){std::uint32_t k;if(!u32(k))return false;v=f32(k);return std::isfinite(v);};
 Staged s;std::uint32_t records;if(!u32(s.version)||(s.version!=1&&s.version!=2)||!u32(records)||records>4096)return false;
 std::array<float,387> norm;for(int i=0;i<387;++i)norm[i]=p.getNormalised(i);
 bool legacyOutput=false;float legacyRaw=0.f;std::size_t outputValueAt=0;
 for(std::uint32_t k=0;k<records;++k){if(!need(1))return false;const auto len=b[at++];if(!need(len))return false;const std::string_view id(reinterpret_cast<const char*>(b+at),len);at+=len;const auto valueAt=at;float plain,raw=-1.f;if(!number(plain)||(s.version==2&&!number(raw)))return false;
  for(int i=0;i<387;++i)if(id==p.param(i).id){const auto& q=p.param(i);const bool current=raw>=0.f&&raw<=1.f&&std::fabs(q.toPlain(raw)-plain)<=1e-4f*(1.f+std::fabs(plain));norm[i]=current?raw:q.toNormalised(plain);
   if(i==0){auto old=q;old.min=-30.f;old.max=24.f;legacyOutput=!current&&s.version==2&&raw>=0.f&&raw<=1.f&&std::fabs(old.toPlain(raw)-plain)<=1e-4f*(1.f+std::fabs(plain));legacyRaw=raw;outputValueAt=valueAt;}
   break;}}
 const std::size_t lengthAt=at;if(!u32(s.extra)||s.extra!=n-at||(s.version==1&&s.extra))return false;
 const auto* e=b+at;const bool qm=s.extra==32||s.extra==128||s.extra==168;s.hasHistory=s.extra==96||s.extra==128||s.extra==136||s.extra==168;
 if(s.extra!=0&&!qm&&!s.hasHistory)return false;
 Bytes migratedQuickMatch;
 if(qm){focus::QuickMatchState::Value v;if(!focus::QuickMatchState::decode(e,32,v,legacyOutput))return false;
  if(legacyOutput){auto old=p.param(0);old.min=-30.f;old.max=24.f;
   if(!focus::QuickMatchState::sameNormalized(v.normalized,legacyRaw)||!focus::QuickMatchState::sameNormalized(old.toNormalised(float(v.exactDb)),legacyRaw))return false;
   v.exactDb=std::clamp(v.exactDb,-60.,12.);v.normalized=p.param(0).toNormalised(float(v.exactDb));
   norm[0]=v.normalized;
   focus::QuickMatchState::encode(v,migratedQuickMatch);
  } else if(!focus::QuickMatchState::sameNormalized(v.normalized,norm[0])||!focus::QuickMatchState::sameNormalized(p.param(0).toNormalised(float(v.exactDb)),v.normalized))return false;
  e+=32;}
 if(s.hasHistory){if(!decode(e,s.extra-(qm?32:0),norm,p,s.history))return false;}
 else for(int a=0;a<3;++a)s.history[a]=reset(a,norm[a+5]);
 s.legacy.assign(b,b+lengthAt+4);replace32(s.legacy,lengthAt,qm?32:0);if(qm){if(migratedQuickMatch.empty())s.legacy.insert(s.legacy.end(),b+at,b+at+32);else s.legacy.insert(s.legacy.end(),migratedQuickMatch.begin(),migratedQuickMatch.end());}
 if(!migratedQuickMatch.empty()){replace32(s.legacy,outputValueAt,bits(p.param(0).toPlain(norm[0])));replace32(s.legacy,outputValueAt+4,bits(norm[0]));}
 out=std::move(s);return true;
}
} // namespace h007
