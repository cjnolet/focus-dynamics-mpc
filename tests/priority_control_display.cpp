#include "focus/priority_control_display.hpp"
#include "focus/dynamics.hpp"
#include <iostream>
#include <iomanip>
#include <cstdint>
#include <limits>
#include <stdexcept>

// This existing friend inspects the untouched audio implementation after it
// accepts controls. Expected curves are not rebuilt from the display helper.
namespace focus {
struct G004CoreTestAccess {
    static auto target(const Dynamics& core) {return priority::reciprocals(core.priorityCurve,1.);}
    static const auto& centers(const Dynamics& core) {return core.frequency;}
};
}
static void require(bool q,const char* why){if(!q)throw std::runtime_error(why);}
int main(){try{
    constexpr int points=184;std::uint64_t coreCases=0,bandChecks=0,curveChecks=0,domainCases=0;
    double minDb=0.,maxDb=0.,maxDecode=0.;std::uint64_t encodedClips=0;
    focus::Dynamics core;core.prepare(48000.f);
    focus::Parameters p;p.auto_gain=false;p.threshold=0.f;
    const std::array<float,17> gains{{-18.f,-17.95f,-12.05f,-12.f,-.15f,
        std::nextafter(-.05f,-1.f),-.05f,std::nextafter(-.05f,0.f),0.f,
        std::nextafter(.05f,0.f),.05f,std::nextafter(.05f,1.f),.15f,12.f,12.05f,17.95f,18.f}};
    const std::array<float,9> tilts{{-12.f,-11.95f,-6.05f,-.05f,0.f,.05f,6.05f,11.95f,12.f}};
    for(int type=0;type<3;++type)for(bool enabled:{false,true})
    for(float hz:{20.f,54.f,55.f,56.f,999.f,1000.f,20000.f})
    for(float g:gains)for(float tilt:tilts) {
        p.priority_type=focus::PriorityType(type);p.priority_on_off=enabled;
        p.priority_freq=hz;p.priority=g;p.tilt=tilt;
        core.reset();float left=0.f,right=0.f;core.process(&left,&right,1,p);
        const auto target=focus::G004CoreTestAccess::target(core);
        const auto bands=focus::ui::priorityDspThresholdBands(hz,g,tilt,type,enabled);
        const auto curve=focus::ui::priorityDspThresholdCurve<points>(hz,g,tilt,type,enabled);
        const auto centers=focus::ui::priorityDspBandCentersHz();
        for(int b=0;b<16;++b) {
            const double expected=20.*std::log10(16./double(target[b]));
            require(bands[b]==expected,"display differs from actual engine target weights");
            require(centers[b]==focus::G004CoreTestAccess::centers(core)[b],"display uses profile sampling points instead of detector band centers");
            require(focus::ui::priorityDspThresholdAtHz(bands,centers[b])==bands[b],"band-center interpolation changes engine value");
            ++bandChecks;
        }
        for(int i=0;i<points;++i) {
            require(std::isfinite(curve[i])&&curve[i]>=-18.f&&curve[i]<=18.f,"encoded curve escapes legacy monitor range");
            const double at=20.*std::pow(1000.,(i+.5)/points);
            const double actual=focus::ui::priorityDspThresholdAtHz(bands,at);
            const double decoded=double(curve[i])*focus::ui::priorityDspDisplayRangeDb/18.;
            const double bounded=std::clamp(actual,-focus::ui::priorityDspDisplayRangeDb,focus::ui::priorityDspDisplayRangeDb);
            maxDecode=std::max(maxDecode,std::abs(decoded-bounded));
            require(std::abs(decoded-bounded)<3.e-6,"legacy encoding changes display weighting beyond float rounding");
            ++curveChecks;
        }
        ++coreCases;
    }

    // A synthetic ramp distinguishes true log interpolation from linear-Hz,
    // nearest-band, or the old raw-profile frequency grid.
    std::array<double,16> ramp{};for(int b=0;b<16;++b)ramp[b]=double(b)-8.;
    const auto centers=focus::ui::priorityDspBandCentersHz();
    for(int b=1;b<16;++b) {
        const double midpoint=std::sqrt(centers[b-1]*centers[b]);
        require(std::abs(focus::ui::priorityDspThresholdAtHz(ramp,midpoint)-(ramp[b-1]+ramp[b])*.5)<1.e-12,"interpolation is not logarithmic in Hz");
    }
    require(focus::ui::priorityDspThresholdAtHz(ramp,20.)==ramp.front(),"left tail not held constant");
    require(focus::ui::priorityDspThresholdAtHz(ramp,20000.)==ramp.back(),"right tail not held constant");
    require(focus::ui::priorityDspDisplayEncode(-96.)==-18.f&&focus::ui::priorityDspDisplayEncode(96.)==18.f,"display overflow must clip to existing monitor endpoints");
    require(focus::ui::priorityDspDisplayEncode(-48.)==-18.f&&focus::ui::priorityDspDisplayEncode(48.)==18.f&&focus::ui::priorityDspDisplayEncode(24.)==9.f,"display range must decode as declared 48 dB");

    for(int type=0;type<3;++type)for(float g:{-18.f,-12.f,0.f,12.f,18.f})for(float tilt:{-12.f,0.f,12.f}) {
        const auto lo=focus::ui::priorityDspThresholdBands(20.f,g,tilt,type,true);
        require(lo==focus::ui::priorityDspThresholdBands(54.f,g,tilt,type,true)&&lo==focus::ui::priorityDspThresholdBands(55.f,g,tilt,type,true),"display lost actual 55 Hz kernel floor");
    }
    for(float tilt:{-12.f,0.f,12.f}) {
        const auto off=focus::ui::priorityDspThresholdBands(1000.f,0.f,tilt,0,false);
        for(int type=0;type<3;++type)for(float hz:{20.f,1000.f,20000.f})for(float g:{-18.f,18.f})
            require(off==focus::ui::priorityDspThresholdBands(hz,g,tilt,type,false),"disabled Priority still depends on handle or shape");
        if(tilt!=0.f)require(off.front()!=0.&&off.back()!=0.,"Priority Off incorrectly disables independent Tilt");
    }
    for(int type=0;type<3;++type)for(float hz:{20.f,1000.f,20000.f}) {
        const auto flat=focus::ui::priorityDspThresholdBands(hz,0.f,0.f,type,true);
        for(double v:flat)require(v==0.,"neutral weighting is not exactly flat");
    }
    // These signs fail with the old handle-anchored plot. The opposite detector
    // range must show the actual normalized threshold, not the handle offset.
    const auto low=focus::ui::priorityDspThresholdBands(1000.f,-12.f,0.f,1,true);
    const auto high=focus::ui::priorityDspThresholdBands(1000.f,-12.f,0.f,2,true);
    require(low.front()<-8.&&low.back()>3.,"low-shelf opposite-range threshold has old anchored sign");
    require(high.front()>4.&&high.back()<-7.,"high-shelf opposite-range threshold has old anchored sign");
    const auto lowCurve=focus::ui::priorityDspThresholdCurve<points>(1000.f,-12.f,0.f,1,true);
    const auto highCurve=focus::ui::priorityDspThresholdCurve<points>(1000.f,-12.f,0.f,2,true);
    require(lowCurve.back()>0.f&&highCurve.front()>0.f,"encoded curve retains old wrong opposite-range sign");

    for(float invalid:{-100000.f,100000.f,std::numeric_limits<float>::infinity(),-std::numeric_limits<float>::infinity(),std::numeric_limits<float>::quiet_NaN()})
    for(int type:{-100,0,2,100})for(bool enabled:{false,true}) {
        const auto bands=focus::ui::priorityDspThresholdBands(invalid,invalid,invalid,type,enabled);
        const auto curve=focus::ui::priorityDspThresholdCurve<points>(invalid,invalid,invalid,type,enabled);
        for(double v:bands)require(std::isfinite(v),"invalid controls produce nonfinite band weighting");
        for(float v:curve)require(std::isfinite(v)&&v>=-18.f&&v<=18.f,"invalid controls escape monitor bounds");
    }
    // Broad bounded-domain range audit. It includes all tenth-dB Priority values,
    // each integer Tilt and log-spaced corners; report rather than hide clipping.
    for(int type=0;type<3;++type)for(int gi=-180;gi<=180;++gi)for(int ti=-12;ti<=12;++ti)for(int fi=0;fi<=24;++fi) {
        const float hz=float(20.*std::pow(1000.,double(fi)/24.));
        const auto bands=focus::ui::priorityDspThresholdBands(hz,float(gi)*.1f,float(ti),type,true);
        for(double v:bands){require(std::isfinite(v),"bounded domain produced nonfinite weighting");minDb=std::min(minDb,v);maxDb=std::max(maxDb,v);if(std::abs(v)>focus::ui::priorityDspDisplayRangeDb)++encodedClips;}
        ++domainCases;
    }
    require(encodedClips==0,"48 dB display range clips bounded-domain audit");
    std::cout<<std::setprecision(17)<<"{\"pass\":true,\"actual_core_cases\":"<<coreCases
             <<",\"exact_band_checks\":"<<bandChecks<<",\"curve_decode_checks\":"<<curveChecks
             <<",\"max_decode_db_error\":"<<maxDecode<<",\"range_audit_cases\":"<<domainCases
             <<",\"range_audit_min_db\":"<<minDb<<",\"range_audit_max_db\":"<<maxDb
             <<",\"range_audit_clipped_bands\":"<<encodedClips<<",\"display_range_db\":"<<focus::ui::priorityDspDisplayRangeDb<<"}\n";
    return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
