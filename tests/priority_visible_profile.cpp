#include "focus/priority_control_display.hpp"
#include "focus/dynamics.hpp"
#include "focus/frequency_control_codec.hpp"
#include <iostream>
#include <iomanip>
#include <limits>
#include <stdexcept>
#include <cstdint>
namespace focus {struct G004CoreTestAccess {static const auto& rawProduct(const Dynamics& d){return d.priorityCurve.product;}};}
static void req(bool value,const char* why){if(!value)throw std::runtime_error(why);}
int main(){try{
    unsigned coreCases=0,productChecks=0,vertexChecks=0,finiteChecks=0;
    focus::Dynamics core;core.prepare(48000.f);focus::Parameters p;p.auto_gain=false;
    for(int type=0;type<3;++type)for(bool enabled:{false,true})for(float hz:{20.f,54.f,55.f,56.f,1000.f,20000.f})for(float gain:{-18.f,-12.05f,-.05f,0.f,.05f,12.05f,18.f})for(float tilt:{-12.f,-.05f,0.f,.05f,12.f}) {
        p.priority_type=focus::PriorityType(type);p.priority_on_off=enabled;p.priority_freq=hz;p.priority=gain;p.tilt=tilt;core.reset();float l=0.f,r=0.f;core.process(&l,&r,1,p);
        const auto product=focus::ui::priorityVisibleProfileProduct(hz,gain,tilt,type,enabled);const auto& actual=focus::G004CoreTestAccess::rawProduct(core);req(product==actual,"visible raw product differs from actual engine component");
        const auto grid=focus::priority::grid();for(std::size_t j=0;j<grid.size();++j){const double expected=20.*std::log10(double(actual[j]));req(focus::ui::priorityVisibleProfileAtHz(product,grid[j])==expected,"raw sample vertex was normalized, anchored or shifted");++vertexChecks;}productChecks+=34;++coreCases;
    }
    // Owned synthetic data distinguishes the accepted dB/log-frequency rule
    // from linear-magnitude or linear-Hz interpolation without vendor traces.
    std::array<float,34> synthetic;synthetic.fill(4.f);synthetic[0]=1.f;
    const auto sampleHz=focus::priority::grid();
    const double geometricMid=std::sqrt(sampleHz[0]*sampleHz[1]);
    const double expectedMidDb=6.020599913279624;
    req(std::abs(focus::ui::priorityVisibleProfileAtHz(synthetic,geometricMid)-expectedMidDb)<1.e-12,
        "profile interpolation is not linear in dB over log frequency");
    const double arithmeticMid=(sampleHz[0]+sampleHz[1])*.5;
    req(std::abs(focus::ui::priorityVisibleProfileAtHz(synthetic,arithmeticMid)-expectedMidDb)>.1,
        "profile interpolation silently became linear in Hz");
    const auto pos=focus::ui::priorityVisibleProfileProduct(1000.f,12.f,0.f,0,true),neg=focus::ui::priorityVisibleProfileProduct(1000.f,-12.f,0.f,0,true);
    req(focus::ui::priorityVisibleProfileAtHz(pos,1000.)>11.&&focus::ui::priorityVisibleProfileAtHz(neg,1000.)<-11.,"Bell direction or raw amount is wrong");
    for(const auto& product:{pos,neg})for(double hz:{20.,20000.})req(std::abs(focus::ui::priorityVisibleProfileAtHz(product,hz))<.2,"Bell gained a global anchor/normalizer offset");
    for(int type:{1,2})for(float gain:{-18.f,-12.f,-6.f,6.f,12.f,18.f}) {
        const auto product=focus::ui::priorityVisibleProfileProduct(1000.f,gain,0.f,type,true);const double opposite=focus::ui::priorityVisibleProfileAtHz(product,type==1?20000.:20.);req(std::abs(opposite)<.2,"shelf opposite tail gained a global offset");
        const double corner=focus::ui::priorityVisibleProfileAtHz(product,1000.);req(std::abs(corner-double(gain)*.5)<.8,"shelf corner does not reflect raw half-amount");req(std::abs(corner-gain)>2.,"shelf was forced through full-gain handle");
    }
    for(float tilt:{-12.f,0.f,12.f}) {
        const auto off=focus::ui::priorityVisibleProfileProduct(1000.f,0.f,tilt,0,false);
        for(int type=0;type<3;++type)for(float hz:{20.f,1000.f,20000.f})for(float gain:{-18.f,18.f})req(off==focus::ui::priorityVisibleProfileProduct(hz,gain,tilt,type,false),"PriorityOff depends on stored shape/handle");
        if(tilt)req(focus::ui::priorityVisibleProfileAtHz(off,20.)*tilt<0.&&focus::ui::priorityVisibleProfileAtHz(off,20000.)*tilt>0.,"PriorityOff disabled or inverted independentTilt");
    }
    const auto floor20=focus::ui::priorityVisibleProfileProduct(20.f,-12.f,6.f,1,true);req(floor20==focus::ui::priorityVisibleProfileProduct(54.f,-12.f,6.f,1,true)&&floor20==focus::ui::priorityVisibleProfileProduct(55.f,-12.f,6.f,1,true),"lost actual55Hz kernel floor");
    // Native one-Hz target is delivered by the unchanged caller, not a second
    // normalized-frequency law inside the display helper.
    for(float n:{0.f,.1234567f,.5f,.56632334f,.999999f,1.f}){const float hz=focus::nativePriorityFrequency(n);req(hz==std::floor(hz),"caller target is not native one-Hz");const auto product=focus::ui::priorityVisibleProfileProduct(hz,6.f,0.f,0,true);for(float v:product)req(std::isfinite(v)&&v>0.f,"native target made nonfinite profile");}
    for(int type=0;type<3;++type)for(float hz:{20.f,55.f,1000.f,20000.f})for(float gain:{-18.f,-6.f,0.f,6.f,18.f})for(float tilt:{-12.f,0.f,12.f})for(bool enabled:{false,true}){const auto curve=focus::ui::priorityVisibleProfileCurve<184>(hz,gain,tilt,type,enabled);for(float db:curve){req(std::isfinite(db)&&db>=-18.f&&db<=18.f,"visible curve exceeds preserved monitor range");++finiteChecks;}}
    for(float invalid:{-100000.f,100000.f,std::numeric_limits<float>::infinity(),-std::numeric_limits<float>::infinity(),std::numeric_limits<float>::quiet_NaN()})for(int type:{-100,0,2,100}){const auto curve=focus::ui::priorityVisibleProfileCurve<184>(invalid,invalid,invalid,type,true);for(float db:curve)req(std::isfinite(db)&&db>=-18.f&&db<=18.f,"invalid controls escape visible bounds");}
    const auto neutral=focus::ui::priorityVisibleProfileCurve<184>(1000.f,0.f,0.f,0,true);for(float db:neutral)req(db==0.f,"neutral raw profile not flat");
    // The actual renderer has two transparent out-of-view sentinels. Valid
    // endpoints retain their original visible boundary frames.
    req(focus::ui::priorityVisibleProfileFrames==243,"curve frame contract changed");
    for(double db:{-18.,-12.,-6.,0.,6.,12.,18.}) {
        const float encoded=focus::ui::priorityVisibleProfileEncodeDb(db);
        const int frame=int(std::floor((double(encoded)+18.)/36.*242.+.5));
        req(frame>=1&&frame<=241,"in-view sample selected an invisible frame");
        const double decoded=18.*double(frame-121)/120.;
        req(std::abs(decoded-db)<=.075001,"visible sprite quantization changed physical dB scale");
    }
    for(double db:{-100.,-18.0001,18.0001,100.}) {
        const float encoded=focus::ui::priorityVisibleProfileEncodeDb(db);
        const int frame=int(std::floor((double(encoded)+18.)/36.*242.+.5));
        req(frame==(db<0.?0:242),"out-of-view line was flattened onto a visible edge");
    }
    const auto clipped=focus::ui::priorityVisibleProfileCurve<184>(1000.f,18.f,-12.f,1,true);
    unsigned outside=0;for(float db:clipped)outside+=db==-18.f||db==18.f;
    req(outside>1,"strong Priority/Tilt never clips its out-of-view profile");
    // Old normalized-threshold diagnostics remain available and distinct.
    const auto diagnostic=focus::ui::priorityDspThresholdBands(1000.f,-12.f,0.f,1,true);req(diagnostic.front()<-8.&&diagnostic.back()>3.&&focus::ui::priorityDspDisplayRangeDb==48.,"preserved threshold diagnostic changed");
    std::cout<<std::setprecision(17)<<"{\"pass\":true,\"actual_core_cases\":"<<coreCases<<",\"raw_product_checks\":"<<productChecks<<",\"raw_vertex_checks\":"<<vertexChecks<<",\"finite_range_points\":"<<finiteChecks<<",\"clip_sentinel_frames\":2}\n";return 0;
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
