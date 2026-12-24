#include <array>
#include <cmath>
#include <cstdio>
#include <stdexcept>
#include <vector>
#include "../mpc/plugins/Focus DX/src/FocusDynamics.cpp"

struct FocusQuickMatchTestAccess {
    static auto output(FocusDynamics& p){return p.outputAuthority.read(1);}
};
static void require(bool ok,const char* why){if(!ok)throw std::runtime_error(why);}
static VstIntPtr host(AEffect*,VstInt32 op,VstInt32,VstIntPtr,void*,float){return op==audioMasterVersion?2400:op==audioMasterGetSampleRate?48000:op==audioMasterGetBlockSize?128:0;}
struct Instance {
    AEffect* e=VSTPluginMain(host);
    FocusDynamics& p=*static_cast<FocusDynamics*>(e->object);
    Instance(){call(effOpen);call(effSetSampleRate,0,0,nullptr,48000);call(effSetBlockSize,0,128);}
    ~Instance(){call(effMainsChanged,0,0);call(effClose);}
    VstIntPtr call(int op,int index=0,VstIntPtr value=0,void* data=nullptr,float option=0){return e->dispatcher(e,op,index,value,data,option);}
    double settle(float input){
        std::array<float,128> l{},r{},ol{},orr{};
        for(int block=0;block<375;++block){l.fill(input);r.fill(-input);float* in[]={l.data(),r.data()};float* out[]={ol.data(),orr.data()};e->processReplacing(e,in,out,128);}
        return ol.back();
    }
};
static h007::Bytes oldState(float output,float input,bool quickMatch){
    auto old=mpc::floatParam("output","Output",-30,24,0,"dB",1);
    h007::Bytes b{'M','P','C','P'};h007::put32(b,2);h007::put32(b,2);
    for(auto pair:{std::pair<const char*,float>{"output",output},{"input_gain",input}}){
        const std::string id=pair.first;const float n=old.toNormalised(pair.second);
        b.push_back(std::uint8_t(id.size()));b.insert(b.end(),id.begin(),id.end());
        h007::put32(b,h007::bits(old.toPlain(n)));h007::put32(b,h007::bits(n));
    }
    h007::Bytes extra;if(quickMatch)focus::QuickMatchState::encode({old.toNormalised(output),double(output)},extra);
    h007::put32(b,std::uint32_t(extra.size()));b.insert(b.end(),extra.begin(),extra.end());return b;
}
int main(){try{
    unsigned checks=0;
    {
        Instance x;
        for(int gain:{0,384}){
            require(x.p.param(gain).min==-60 && x.p.param(gain).max==12,"gain range");
            require(std::abs(x.p.get(gain))<1e-4,"gain must default to 0 dB");
            for(float db:{-60.f,-48.f,-30.f,0.f,6.f,12.f}){x.p.set(gain,db);require(std::abs(x.p.get(gain)-db)<1e-4,"gain physical roundtrip");++checks;}
            x.p.set(gain,24);require(x.p.get(gain)==12,"gain upper clamp");
            x.p.set(gain,-90);require(x.p.get(gain)==-60,"gain lower clamp");
        }
        for(int meter:{13,14,385,386})require(x.p.param(meter).min==-60 && x.p.param(meter).max==12,"meter range must equal fader range");
    }
    for(bool exact:{false,true})for(float db:{-30.f,-18.1f,0.f,6.f,12.f,24.f}){
        Instance x;auto old=oldState(db,db,exact);
        require(x.call(effSetChunk,0,VstIntPtr(old.size()),old.data())==1,"legacy state restore");
        const double expected=std::clamp(double(db),-60.,12.);
        require(std::abs(x.p.get(0)-expected)<1e-4 && std::abs(x.p.get(384)-expected)<1e-4,"legacy gain must migrate in dB");
        require(std::abs(FocusQuickMatchTestAccess::output(x.p).effectiveDb-expected)<1e-5,"legacy exact gain migration");
        void* bytes=nullptr;const auto size=x.call(effGetChunk,0,0,&bytes);
        require(size>0 && bytes,"new chunk save");h007::Bytes saved(static_cast<std::uint8_t*>(bytes),static_cast<std::uint8_t*>(bytes)+size);
        require(x.call(effSetChunk,0,VstIntPtr(saved.size()),saved.data())==1,"new chunk roundtrip");++checks;
    }
    for(int gain:{0,384})for(float db:{-60.f,-48.f,0.f,12.f}){
        Instance x;x.p.set(2,0);x.p.set(gain,db);x.call(effMainsChanged,0,1);
        const double actual=x.settle(.01f),expected=.01*std::pow(10.,double(db)/20.);
        require(std::abs(actual-expected)<=std::max(2e-10,std::abs(expected)*2e-5),"gain transfer must reach the requested new endpoints");++checks;
    }
    for(bool lower:{false,true}){Instance x;auto bad=oldState(lower?-30.f:0.f,0,true);h007::Bytes extra;focus::QuickMatchState::encode({lower?0.f:30.f/54.f,lower?-40.:13.},extra);
     std::copy(extra.begin(),extra.end(),bad.end()-32);
     require(x.call(effSetChunk,0,VstIntPtr(bad.size()),bad.data())==0,"mismatched legacy exact gain must reject");
     require(std::abs(x.p.get(0))<1e-4 && std::abs(x.p.get(384))<1e-4,"invalid legacy state must not change gain");++checks;}
    {Instance x;x.p.set(384,12);x.call(effMainsChanged,0,1);x.settle(16);require(x.p.get(385)==12 && x.p.get(386)==12,"input meter must saturate at +12 dBFS");++checks;}
    std::printf("{\"gain_range\":[-60,12],\"meter_range\":[-60,12],\"default_gain_db\":0,\"actual_native_checks\":%u,\"passed\":true}\n",checks);
    return 0;
}catch(const std::exception& e){std::fprintf(stderr,"%s\n",e.what());return 1;}}
