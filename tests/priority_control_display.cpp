#include "focus/priority_control_display.hpp"
#include <iostream>
#include <cstdint>
#include <limits>
#include <stdexcept>
static void require(bool q,const char* why){if(!q)throw std::runtime_error(why);}
int main(){try{
 constexpr int points=184;std::uint64_t cases=0,kernelChecks=0,pairs=0;double maxAnchor=0.,maxPair=0.;
 // Fixed actual-JUCE-renderer vectors, not a duplicate helper formula.
 // These float half-pixel positions rounded into the adjacent strip before
 // the successor: double half-up is not the renderer's float nearest-even.
 struct PixelCase{float x;int column;};
 for(const auto c:std::array<PixelCase,5>{{{0.f,0},{.03750000149011612f,6},
      {.4831521809101105f,88},{.5f,92},{1.f,183}}}) {
  for(int type=0;type<3;++type)for(float y:{0.f,.15833333f,.5f,.84166667f,1.f})for(float tilt:{-12.f,0.f,12.f}) {
   const auto curve=focus::ui::priorityControlCurve<points>(c.x,y,tilt,type,true);
   const double error=std::abs(double(curve[c.column])-(-18.+36.*double(y)));
   maxAnchor=std::max(maxAnchor,error);require(error<2.e-6,"actual-renderer anchor gain regression");
  }
 }
 // The broad sweep below gates shape/finite/relative-weight contracts. The
 // independent optional JUCE-header audit gates actual renderer geometry.
 // Compare the UI's continuous equation to the current actual kernel at every
 // published grid point. Below55 the editor intentionally follows its raw handle.
 for(int type=0;type<3;++type)for(double f:{55.,100.,1000.,20000.})for(double g:{-18.,-12.,0.,12.,18.})for(double q:{.6,2.}){
  focus::priority::Stage s{g,f,q,type,true};const auto bins=focus::priority::grid();const auto core=focus::priority::stage(s);
  for(int i=0;i<34;++i){require(float(focus::ui::priorityControlMagnitude(s,bins[i]))==core[i],"UI response differs from current kernel equation");++kernelChecks;}
 }
 for(int type=0;type<3;++type)for(int pixel=0;pixel<=1840;++pixel)for(float y:{0.f,.15833333f,.5f,.84166667f,1.f})for(float tilt:{-12.f,-6.f,0.f,6.f,12.f}){
  const float x=float(pixel)/1840.f;const double gain=-18.+36.*double(y),frequency=20.*std::pow(1000.,double(x));
  const auto curve=focus::ui::priorityControlCurve<points>(x,y,tilt,type,true);
  for(float v:curve)require(std::isfinite(v)&&v>=-18.f&&v<=18.f,"curve is not finite or escapes display");
  // The common reference must retain relative frequency weights, except at
  // the documented display clip. Check well-separated real plot columns.
  for(int i:{0,31,93,150}){const int j=i+17;if(std::abs(curve[i])<17.9f&&std::abs(curve[j])<17.9f){
   const double a=focus::ui::priorityControlProfile(20.*std::pow(1000.,(i+.5)/points),frequency,gain,tilt,type,true);
   const double b=focus::ui::priorityControlProfile(20.*std::pow(1000.,(j+.5)/points),frequency,gain,tilt,type,true);
   const double e=std::abs((double(curve[i])-double(curve[j]))-(a-b));maxPair=std::max(maxPair,e);require(e<2.e-6,"reference changes pairwise weights");++pairs;
  }}++cases;
 }
 for(float tilt:{-12.f,0.f,12.f}){const auto base=focus::ui::priorityControlCurve<points>(.5f,.5f,tilt,0,false);
  for(float x:{0.f,.123456f,.9f,1.f})for(float y:{0.f,.2f,1.f})for(int type=0;type<3;++type)
   require(base==focus::ui::priorityControlCurve<points>(x,y,tilt,type,false),"Priority Off still depends on stored shape/handle");
 }
 for(float v:{-10.f,10.f,std::numeric_limits<float>::infinity(),std::numeric_limits<float>::quiet_NaN()})for(float y:{v,.5f}){
  const auto c=focus::ui::priorityControlCurve<points>(v,y,v,99,true);for(float q:c)require(std::isfinite(q)&&q>=-18&&q<=18,"invalid input escapes UI bounds");
 }
 const auto neutral=focus::ui::priorityControlCurve<points>(.3f,.5f,0,0,true);for(float v:neutral)require(v==0,"neutral Priority not flat");
 std::cout<<"{\"pass\":true,\"shape_sweep_cases\":"<<cases<<",\"kernel_point_checks\":"<<kernelChecks<<",\"unclipped_pair_checks\":"<<pairs<<",\"max_anchor_db_error\":"<<maxAnchor<<",\"max_pair_db_error\":"<<maxPair<<"}\n";
 return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
