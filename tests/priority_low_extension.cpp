#include "focus/priority_control_display.hpp"
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <stdexcept>

static void req(bool value,const char* why){if(!value)throw std::runtime_error(why);}
static double db(float product){return 20.*std::log10(double(product));}

int main(){try{
    unsigned cases=0,stageVertices=0,productVertices=0,commonColumns=0,lowColumns=0;
    double maxJoinError=0.;
    const auto grid=focus::priority::grid();
    for(int type=0;type<3;++type)for(bool enabled:{false,true})
    for(float hz:{20.f,50.f,55.f,56.f,1000.f,20000.f})
    for(float gain:{-18.f,-12.05f,-.05f,0.f,.05f,12.05f,18.f})
    for(float tilt:{-12.f,-.05f,0.f,.05f,12.f}) {
        const auto stages=focus::ui::priorityVisibleProfileStages(hz,gain,tilt,type,enabled);
        const auto core=focus::priority::combine(stages);
        const auto product=focus::ui::priorityVisibleProfileProduct(hz,gain,tilt,type,enabled);
        req(core.product==product,"continuation held controls differ from the actual raw product");
        for(const auto& stage:stages) {
            const auto row=focus::priority::stage(stage);
            for(std::size_t j=0;j<grid.size();++j) {
                req(focus::ui::priorityVisibleProfileStageAtHz(stage,grid[j])==row[j],
                    "single-frequency stage changed actual core rounding or arithmetic");
                ++stageVertices;
            }
        }
        for(std::size_t j=0;j<grid.size();++j) {
            req(focus::ui::priorityVisibleProfileProductAtHz(stages,grid[j])==product[j],
                "single-frequency product changed actual core stage/product rounding");
            ++productVertices;
        }
        const double firstDb=db(product.front());
        req(db(focus::ui::priorityVisibleProfileProductAtHz(stages,grid.front()))==firstDb,
            "analytical continuation does not join the first raw sample exactly");
        const double left=db(focus::ui::priorityVisibleProfileProductAtHz(stages,grid.front()-1.e-6));
        const double right=focus::ui::priorityVisibleProfileAtHz(product,grid.front()+1.e-6);
        maxJoinError=std::max(maxJoinError,std::max(std::abs(left-firstDb),std::abs(right-firstDb)));
        req(std::abs(left-firstDb)<1.e-4&&std::abs(right-firstDb)<1.e-4,
            "first-sample join has a discontinuity");
        const auto curve=focus::ui::priorityVisibleProfileCurve<184>(hz,gain,tilt,type,enabled);
        for(std::size_t i=0;i<curve.size();++i) {
            const double columnHz=20.*std::pow(1000.,(double(i)+.5)/curve.size());
            req(std::isfinite(curve[i])&&curve[i]>=-18.f&&curve[i]<=18.f,"continuation escaped monitor range");
            if(columnHz>=grid.front()) {
                req(curve[i]==focus::ui::priorityVisibleProfileEncodeDb(
                    focus::ui::priorityVisibleProfileAtHz(product,columnHz)),
                    "continuation changed the qualified common region");
                ++commonColumns;
            } else {
                req(curve[i]==focus::ui::priorityVisibleProfileEncodeDb(
                    db(focus::ui::priorityVisibleProfileProductAtHz(stages,columnHz))),
                    "low display column did not use the same physical kernel");
                ++lowColumns;
            }
        }
        ++cases;
    }

    double positive20=0.,positiveFirst=0.,negative20=0.,negativeFirst=0.;
    for(float gain:{-12.f,12.f}) {
        const auto stages=focus::ui::priorityVisibleProfileStages(50.f,gain,0.f,0,true);
        const double edge=db(focus::ui::priorityVisibleProfileProductAtHz(stages,20.));
        const double first=db(focus::ui::priorityVisibleProfileProductAtHz(stages,grid.front()));
        req(edge*gain>0.&&first*gain>0.,"low Bell continuation reversed direction");
        req(std::abs(edge)+2.<std::abs(first),"low Bell still forms a shelf-like plateau");
        req(std::abs(db(focus::ui::priorityVisibleProfileProductAtHz(stages,0.)))<1.e-6,
            "Bell continuation does not approach zero at DC");
        double previous=std::abs(edge);
        for(unsigned j=1;j<=200;++j) {
            const double hz=20.+(grid.front()-20.)*double(j)/200.;
            const double current=std::abs(db(focus::ui::priorityVisibleProfileProductAtHz(stages,hz)));
            req(current>=previous-1.e-5&&current-previous<.25,
                "low Bell roll-back is not smooth and monotonic toward zero");
            previous=current;
        }
        if(gain>0.f){positive20=edge;positiveFirst=first;}
        else {negative20=edge;negativeFirst=first;}
    }
    // The requested node stays at20/50/55Hz; the kernel's shared55Hz floor is
    // applied identically to both the accepted region and its continuation.
    for(int type=0;type<3;++type)for(float gain:{-12.f,12.f})for(float tilt:{-12.f,0.f,12.f}) {
        const auto a=focus::ui::priorityVisibleProfileCurve<184>(20.f,gain,tilt,type,true);
        req(a==focus::ui::priorityVisibleProfileCurve<184>(50.f,gain,tilt,type,true)
            &&a==focus::ui::priorityVisibleProfileCurve<184>(55.f,gain,tilt,type,true),
            "continuation lost the effective55Hz floor");
    }
    for(float invalid:{-100000.f,100000.f,std::numeric_limits<float>::infinity(),
                      -std::numeric_limits<float>::infinity(),std::numeric_limits<float>::quiet_NaN()})
    for(int type:{-100,0,2,100}) {
        const auto curve=focus::ui::priorityVisibleProfileCurve<184>(invalid,invalid,invalid,type,true);
        for(float value:curve)req(std::isfinite(value)&&value>=-18.f&&value<=18.f,
            "invalid held controls made a nonfinite continuation");
    }
    const auto neutral=focus::ui::priorityVisibleProfileCurve<184>(50.f,0.f,0.f,0,true);
    for(float value:neutral)req(value==0.f,"continuation changed the neutral profile");
    std::cout<<std::setprecision(17)<<"{\"pass\":true,\"control_cases\":"<<cases
        <<",\"stage_vertex_checks\":"<<stageVertices<<",\"product_vertex_checks\":"<<productVertices
        <<",\"common_region_columns_exact\":"<<commonColumns<<",\"analytic_low_columns\":"<<lowColumns
        <<",\"maximum_join_error_db\":"<<maxJoinError
        <<",\"bell_plus12_at20_db\":"<<positive20<<",\"bell_plus12_at_first_db\":"<<positiveFirst
        <<",\"bell_minus12_at20_db\":"<<negative20<<",\"bell_minus12_at_first_db\":"<<negativeFirst
        <<"}\n";
    return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
