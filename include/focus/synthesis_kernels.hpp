#pragma once
#include "synthesis_geometry.hpp"
#include <array>
#include <cmath>
#include <complex>
#include <cstddef>
#include <vector>
#include <algorithm>

namespace focus::detail {
// Preparation only; this routine never uses reference samples or measured taps.
// Return band-major physical N-tap kernels, lag -N/2+1..+N/2.
inline std::vector<float> makeSynthesisKernels(double sampleRate, int n) {
    const int m = int(SynthesisGeometry::denseMultiplier) * n;
    constexpr std::size_t bands = 16;
    const SynthesisGeometry generator;
    std::vector<std::array<double,18>> weights(std::size_t(m/2 + 1));
    for (int k=0; k<=m/2; ++k)
        weights[std::size_t(k)] = generator.normalizedWeightsForBin(
            std::size_t(k),sampleRate,std::size_t(m));
    using C = std::complex<double>;
    std::vector<C> values(std::size_t(m),C{}),twiddles(std::size_t(m/2),C{});
    std::vector<int> reverse(std::size_t(m),0);
    for (int k=0; k<m/2; ++k) {
        const double a=6.283185307179586476925286766559*double(k)/double(m);
        twiddles[std::size_t(k)]=C(std::cos(a),std::sin(a));
    }
    for (int i=0,j=0;i<m;++i) {
        reverse[std::size_t(i)]=j;int bit=m>>1;
        while(bit && (j&bit)){j^=bit;bit>>=1;}if(bit)j^=bit;
    }
    std::vector<double> window(std::size_t(n),0.);
    for (int i=0;i<n;++i)
        window[std::size_t(i)] = generator.cropWindowForLag(i-n/2+1,n);
    std::vector<float> kernels(bands*std::size_t(n),0.f);
    for (std::size_t b=0;b<bands;++b) {
        const std::size_t profile=b+2;
        for (int k=0;k<=m/2;++k) {
            const auto& q=weights[std::size_t(k)];
            const double h=b==0?q[0]+q[1]+q[2]:q[profile];
            values[std::size_t(k)]=C(h,0.);
            if(k>0 && k<m/2)values[std::size_t(m-k)]=C(h,0.);
        }
        for(int i=0;i<m;++i)if(reverse[std::size_t(i)]>i)
            std::swap(values[std::size_t(i)],values[std::size_t(reverse[std::size_t(i)])]);
        for(int width=2;width<=m;width*=2) {
            const int half=width/2,step=m/width;
            for(int start=0;start<m;start+=width)for(int j=0;j<half;++j) {
                const C a=values[std::size_t(start+j)];
                const C z=values[std::size_t(start+j+half)]*twiddles[std::size_t(j*step)];
                values[std::size_t(start+j)]=a+z;values[std::size_t(start+j+half)]=a-z;
            }
        }
        for(int i=0;i<n;++i) {
            const int lag=i-n/2+1;const int index=lag<0?m+lag:lag;
            kernels[b*std::size_t(n)+std::size_t(i)]=
                float(values[std::size_t(index)].real()/double(m)*window[std::size_t(i)]);
        }
    }
    return kernels;
}
}
