#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <limits>
#include <vector>
// Expose only the owned experimental classes, after their standard headers.
#define private public
#include <focus/live_shelf.hpp>
#include "baseline_shelf.hpp"
#undef private

namespace {
constexpr std::array<double,3> qs={.5176380902050415247,.7071067811865475244,1.9318516525781365735};
constexpr std::array<double,6> rates={8000,44100,48000,88200,96000,192000};
constexpr std::array<double,4> frequencies={20,73,1000,8000};
constexpr std::array<double,7> ratios={.0001,.1,.5,1.,2.,10.,10000.};
struct Count {std::uint64_t rows=0,failures=0;double max=0.;void add(bool pass,double error=0.){++rows;failures+=!pass;if(std::isfinite(error))max=std::max(max,error);}};
double sample(int n){return .2*std::sin(.31*n)+.1*std::cos(.177*n);}
double normError(double a,double b){return std::abs(a-b)/(1.+std::abs(b));}
void outputCount(const char* name,const Count& c){std::cout<<'"'<<name<<"\":{\"rows\":"<<c.rows<<",\"failures\":"<<c.failures<<",\"max_error\":"<<c.max<<'}';}
}

int main(){
    Count section,shelf,domain,transport,setters,reset,channels,cycles;
    double minA2=1.,minBound=1.,minJury=1.;
    // Fixed transfer: compare the exact accepted residual implementation at
    // constant coefficients, rather than compare two forms of the new map.
    for(double sr:rates)for(double f:frequencies)for(double r:ratios){
        for(double q:qs){
            focus::live::ShelfSection n;baseline::live::ShelfSection o;n.prepare(f,sr,q);o.prepare(f,sr,q);n.setPoleRatio(r);o.setPoleRatio(r);
            double error=0.,peak=0.;
            for(int i=0;i<4096;++i){const double x=i==0?.25:(i<256?sample(i):0.);double a=n.process(x,0),b=o.process(x,0);error=std::max(error,std::abs(a-b));peak=std::max(peak,std::abs(b));}
            section.add(std::isfinite(error)&&error<=1e-8+1e-8*peak,error);
        }
        focus::live::Shelf n;baseline::live::Shelf o;n.prepare(f,sr);o.prepare(f,sr);n.setPoleRatio(r);o.setPoleRatio(r);
        double error=0.,peak=0.;for(int i=0;i<4096;++i){double x=i==0?.25:(i<256?sample(i):0.);double a=n.process(x,0),b=o.process(x,0);error=std::max(error,std::abs(a-b));peak=std::max(peak,std::abs(b));}
        shelf.add(std::isfinite(error)&&error<=1e-8+1e-8*peak,error);
    }
    for(double sr:rates)for(double f:frequencies)for(double q:qs){
        focus::live::ShelfSection n;n.prepare(f,sr,q);const double bound=(2.-1./q)/(2.+1./q);minBound=std::min(minBound,bound);
        std::vector<double> rs(ratios.begin(),ratios.end());rs.insert(rs.end(),{.999999,1.000001,.01,100.,1./n.zero});
        for(double r:rs){n.setPoleRatio(r);minA2=std::min(minA2,n.a2);const double jury=std::min({1.+n.a1+n.a2,1.-n.a1+n.a2,1.-n.a2});minJury=std::min(minJury,jury);
            domain.add(std::isfinite(n.a1)&&std::isfinite(n.a2)&&n.a2>=bound-2e-15&&n.a2>0.&&n.a2<1.&&jury>0.);
        }
    }
    // Isolated coordinate updates: arbitrary states and nonzero input history
    // show that this preserves only the feedback future, not the old DF2T tail.
    for(double sr:rates)for(double f:frequencies)for(double q:qs)for(double a:ratios)for(double b:ratios){
        focus::live::ShelfSection n;n.prepare(f,sr,q);n.setPoleRatio(a);n.e1={.123,-.37};n.e2={-.271,.41};n.x1={.11,.13};n.x2={-.07,.09};
        auto original=n;std::array<double,2> h1{},h2{};
        for(int c=0;c<2;++c){h1[c]=-n.a1*n.e1[c]-n.a2*n.e2[c];h2[c]=-n.a1*h1[c]-n.a2*n.e1[c];}
        n.setPoleRatio(b);
        double error=0.;for(int c=0;c<2;++c){double one=-n.a1*n.e1[c]-n.a2*n.e2[c];double two=-n.a1*one-n.a2*n.e1[c];error=std::max({error,normError(one,h1[c]),normError(two,h2[c])});}
        transport.add(error<=1e-11&&n.x1==original.x1&&n.x2==original.x2&&n.unityRun==original.unityRun&&n.seenActive==original.seenActive&&n.once==original.once,error);
        const auto same=n;for(int i=0;i<5;++i)n.setPoleRatio(b);
        setters.add(n.e1==same.e1&&n.e2==same.e2&&n.x1==same.x1&&n.x2==same.x2&&n.unityRun==same.unityRun&&n.once==same.once);
        auto path=original,direct=original;path.setPoleRatio(b);path.setPoleRatio(.731);direct.setPoleRatio(.731);
        double pathError=0.;for(int c=0;c<2;++c){pathError=std::max({pathError,normError(path.e1[c],direct.e1[c]),normError(path.e2[c],direct.e2[c])});}
        setters.add(pathError<=1e-10,pathError);
    }
    for(double sr:rates)for(double f:frequencies)for(double q:qs){
        focus::live::ShelfSection n;n.prepare(f,sr,q);const auto untouched=n;
        for(int i=0;i<256;++i){n.setPoleRatio(i%17==0?1.:.5+.003*(i%67));n.process(sample(i),0);}
        channels.add(n.e1[1]==untouched.e1[1]&&n.e2[1]==untouched.e2[1]&&n.x1[1]==0.&&n.x2[1]==0.&&n.unityRun[1]==0&&n.once[1]==false);
        n.reset();focus::live::ShelfSection fresh;fresh.prepare(f,sr,q);n.setPoleRatio(1.);fresh.setPoleRatio(1.);
        bool equal=true;for(int i=0;i<512;++i){const double r=i%7==0?1.:.43+.001*(i%153);n.setPoleRatio(r);fresh.setPoleRatio(r);double a=n.process(sample(i),0),b=fresh.process(sample(i),0);equal=equal&&a==b;}
        reset.add(equal);
    }
    struct Pattern{std::array<double,4> ratios;int dwell;};
    const std::array<Pattern,4> patterns={{{{.1,10.,1.,1.},1},{{.5,2.,1.,1.},17},{{.999999,1.000001,1.,1.},1},{{.01,100.,.5,2.},37}}};
    std::cout<<std::setprecision(17)<<"{\"static\":{";outputCount("section",section);std::cout<<',';outputCount("shelf",shelf);std::cout<<"},";
    outputCount("domain",domain);std::cout<<",\"minimum_a2\":"<<minA2<<",\"analytic_lower_bound\":"<<minBound<<",\"minimum_jury_margin\":"<<minJury<<',';
    outputCount("transport",transport);std::cout<<',';outputCount("setters",setters);std::cout<<',';outputCount("reset",reset);std::cout<<',';outputCount("channels",channels);std::cout<<",\"cycle_records\":[";
    bool first=true;
    for(double sr:{44100.,48000.,96000.,192000.})for(double f:{73.,1000.,8000.})for(double q:qs)for(std::size_t pi=0;pi<patterns.size();++pi){
        focus::live::ShelfSection n;n.prepare(f,sr,q);const auto& p=patterns[pi];int nonfinite=-1;double peak=0.;
        for(int i=0;i<65536;++i){n.setPoleRatio(p.ratios[(i/p.dwell)%4]);double y=n.process(i<64?sample(i):0.,0);if(!std::isfinite(y)||!std::isfinite(n.e1[0])||!std::isfinite(n.e2[0])){nonfinite=i;break;}peak=std::max(peak,std::abs(y));}
        cycles.add(nonfinite<0);if(!first)std::cout<<',';first=false;std::cout<<"{\"rate\":"<<sr<<",\"hz\":"<<f<<",\"q\":"<<q<<",\"pattern\":"<<pi<<",\"first_nonfinite\":"<<nonfinite<<",\"maximum_finite_output\":"<<peak<<'}';
    }
    const bool prerequisite=section.failures==0&&shelf.failures==0&&domain.failures==0&&transport.failures==0&&setters.failures==0&&reset.failures==0&&channels.failures==0;
    std::cout<<"],";outputCount("cycles",cycles);std::cout<<",\"prerequisite_pass\":"<<(prerequisite?"true":"false")<<",\"all_pass\":"<<(prerequisite&&cycles.failures==0?"true":"false")<<"}\n";
    return prerequisite&&cycles.failures==0?0:1;
}
