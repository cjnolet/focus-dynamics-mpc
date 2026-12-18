#include <cmath>
#include <cstddef>
#include <cstdint>
// Independent raw-float stereo meter. Does not include any FOCUS header.
extern "C" void w042_meter(const float* x,const float* y,std::size_t n,double a,
                            double* s,std::uint64_t* c) {
    for(std::size_t i=0;i<n;++i) {
        double pi=0.,po=0.;
        for(std::size_t k=0;k<2;++k) {
            const double xx=x[2*i+k],yy=y[2*i+k];
            pi+=.5*xx*xx;po+=.5*yy*yy;
            ++c[0];if(std::abs(yy)>=.989999)++c[1];
            if(std::abs(yy)>=.99)++c[2];
        }
        s[0]+=a*(pi-s[0]);s[1]+=a*(po-s[1]);
        s[2]+=2.*pi;s[3]+=2.*po;
    }
}
