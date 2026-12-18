#include <cstddef>
extern "C" double reduce(double p,double a,std::size_t n){double s=0.;for(std::size_t j=0;j<n;++j)s=s+a*(p-s);return s;}
