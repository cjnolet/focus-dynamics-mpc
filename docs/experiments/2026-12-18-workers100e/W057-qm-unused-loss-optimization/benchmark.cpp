#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <dlfcn.h>
#include <stdexcept>
struct Core {
    void* lib;void* (*create)(float);void (*free)(void*);
    void (*process)(void*,float*,float*,std::size_t,const float*);
    explicit Core(const char* path){
        lib=dlopen(path,RTLD_NOW|RTLD_LOCAL);if(!lib)throw std::runtime_error(dlerror());
        create=reinterpret_cast<decltype(create)>(dlsym(lib,"focus_core_new"));
        free=reinterpret_cast<decltype(free)>(dlsym(lib,"focus_core_free"));
        process=reinterpret_cast<decltype(process)>(dlsym(lib,"focus_core_process"));
        if(!create||!free||!process)throw std::runtime_error("Missing CAPI");
    }
    ~Core(){dlclose(lib);}
};
static volatile double checksum=0.;
static double run(Core& c,int program){
    constexpr int frames=96000,block=128;
    const std::array<std::array<float,12>,3> values={{{0,0,0,0,10,1,0,0,100,1000,0,0},
        {0,-30,1,18,10,1,0,0,35,1000,0,0},{0,-12,1,24,10,1,0,0,81,1000,0,0}}};
    std::array<float,128> inputL{},inputR{},l{},r{};
    for(int i=0;i<block;++i){inputL[i]=float(.3*std::sin(6.283185307179586*997*i/48000.));inputR[i]=float(.255*std::sin(6.283185307179586*431*i/48000.+.37));}
    void* h=c.create(48000);if(!h)throw std::runtime_error("Create failed");
    const auto begin=std::chrono::steady_clock::now();
    for(int at=0;at<frames;at+=block){l=inputL;r=inputR;c.process(h,l.data(),r.data(),block,values[program].data());}
    const double ns=std::chrono::duration<double,std::nano>(std::chrono::steady_clock::now()-begin).count()/frames;
    checksum+=l[31]+r[97];c.free(h);return ns;
}
int main(int argc,char**argv){
    try{
        if(argc!=4)throw std::runtime_error("Need E056 W046 candidate libraries");
        std::uint64_t fp;asm volatile("mrs %0, fpcr":"=r"(fp));const auto fz=fp|(std::uint64_t(1)<<24);asm volatile("msr fpcr, %0"::"r"(fz));
        Core e(argv[1]),b(argv[2]),c(argv[3]);std::array<Core*,3> cores={&e,&b,&c};
        std::puts("{\"programs\":[");
        for(int p=0;p<3;++p){
            for(int t=0;t<2;++t)for(int j=0;j<3;++j)run(*cores[(j+t)%3],p);
            std::array<std::array<double,9>,3> results{};
            for(int t=0;t<9;++t)for(int j=0;j<3;++j){const int k=(j+t)%3;results[k][t]=run(*cores[k],p);}
            if(p)std::puts(",");std::printf("{\"program\":%d,\"ns_per_frame\":[",p);
            for(int k=0;k<3;++k){if(k)std::putchar(',');std::putchar('[');for(int t=0;t<9;++t){if(t)std::putchar(',');std::printf("%.17g",results[k][t]);}std::putchar(']');}
            std::printf("]}");
        }
        asm volatile("msr fpcr, %0"::"r"(fp));std::puts("],\"MPC_CPU_measured\":false}");return 0;
    }catch(const std::exception&e){std::fprintf(stderr,"%s\n",e.what());return 2;}
}
