#ifdef NDEBUG
#undef NDEBUG
#endif
#include <array>
#include <cassert>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <limits>
#include <string>
#include <thread>
#include <vector>
#include "../mpc/plugins/Focus DX/src/FocusDynamics.cpp"

// Existing owned friend seam, not a production ABI addition.
struct FocusQuickMatchTestAccess {
    static focus::Parameters delivered(const FocusDynamics& p){return p.deliveredControls;}
    static focus::Dynamics::DeliveredOutputTarget output(const FocusDynamics& p){return p.deliveredOutput;}
    static std::uint32_t errors(const FocusDynamics& p){return p.deliveryFailures.load();}
    static std::uint32_t sequence(const FocusDynamics& p){return p.controlSequence.load();}
    static void exhaust(FocusDynamics& p){p.controlSequence.store(0xfffffffeu);}
    static void bypassStoreWindow(FocusDynamics& p,bool bypass){p.values_[FocusDynamics::Bypass]->store(bypass?1.f:0.f);}
};

static VstIntPtr host(AEffect*,VstInt32 op,VstInt32,VstIntPtr,void* ptr,float) {
    if(op==1)return 2400;
    if(op==2)return 0x46517367;
    if(op==16)return 44100;
    if(op==17)return 512;
    if((op==32 || op==33) && ptr){std::strcpy(static_cast<char*>(ptr),"Owned native probe");return 1;}
    if(op==13 || op==42)return 1;
    return 0;
}
struct Instance {
    AEffect* e=VSTPluginMain(host);
    FocusDynamics& p=*static_cast<FocusDynamics*>(e->object);
    Instance(){assert(e && e->numParams==387 && e->numPrograms==4);dispatch(effOpen);dispatch(effSetSampleRate,0,0,nullptr,44100);dispatch(effSetBlockSize,0,512);dispatch(effSetProgram,0,0);}
    ~Instance(){dispatch(effStopProcess);dispatch(effMainsChanged,0,0);dispatch(effClose);}
    VstIntPtr dispatch(VstInt32 opcode,VstInt32 index=0,VstIntPtr value=0,void* ptr=nullptr,float opt=0){return e->dispatcher(e,opcode,index,value,ptr,opt);}
    void set(int index,const char* text){assert(dispatch(effString2Parameter,index,0,const_cast<char*>(text))==1);assert(!(FocusQuickMatchTestAccess::sequence(p)&1u));}
    void initial(const char* frequency="20") {
        const std::pair<int,const char*> values[]={{11,"0"},{1,"-24"},{2,"Manual "},{0,"0"},{3,"10"},{4,"Soft "},{5,"18"},{6,"-12"},{7,"100"},{8,frequency},{9,"Lo-Shelf "},{10,"On "}};
        for(const auto& pair:values)set(pair.first,pair.second);
    }
    void start(){dispatch(effMainsChanged,0,1);dispatch(effStartProcess);}
    double frequency(){return focus::nativePriorityFrequency(e->getParameter(e,8));}
    std::string display(){char text[128]{};dispatch(effGetParamDisplay,8,0,text);return text;}
    std::vector<std::uint8_t> save(){void* data=nullptr;auto n=dispatch(effGetChunk,0,0,&data);assert(n>=8944);return {static_cast<std::uint8_t*>(data),static_cast<std::uint8_t*>(data)+n};}
    void load(const std::vector<std::uint8_t>& state){assert(dispatch(effSetChunk,0,VstIntPtr(state.size()),const_cast<std::uint8_t*>(state.data()))==1);}
};

static std::uint64_t checks=0,compared=0;
static void block(Instance& x,focus::Dynamics& expected,std::size_t offset,float expectedFrequency) {
    std::array<float,512> left,right,copyLeft,copyRight,outLeft{},outRight{};
    for(unsigned i=0;i<512;++i){
        const double t=double(offset+i)/44100.;
        left[i]=float(.13*std::sin(2*3.141592653589793*83*t)+.08*std::sin(2*3.141592653589793*2107*t));
        right[i]=float(.11*std::sin(2*3.141592653589793*117*t)+.07*std::sin(2*3.141592653589793*6911*t));
    }
    copyLeft=left;copyRight=right;float* in[]={left.data(),right.data()};float* out[]={outLeft.data(),outRight.data()};
    x.e->processReplacing(x.e,in,out,512);
    const auto p=FocusQuickMatchTestAccess::delivered(x.p);
    assert(p.priority_freq==expectedFrequency);++checks;
    expected.process(copyLeft.data(),copyRight.data(),512,p,FocusQuickMatchTestAccess::output(x.p));
    assert(std::memcmp(copyLeft.data(),outLeft.data(),sizeof(copyLeft))==0);
    assert(std::memcmp(copyRight.data(),outRight.data(),sizeof(copyRight))==0);
    compared+=1024;checks+=2;
}

int main(){
    std::vector<std::uint8_t> saved;
    {
        Instance x;assert(std::abs(x.frequency()-1000.)<.5);++checks;x.initial();x.start();
        focus::Dynamics expected;expected.prepare(44100.f);
        block(x,expected,0,20);block(x,expected,512,20);
        x.set(5,"-8.1");x.set(6,"3.2");x.set(8,"55");x.set(9,"Bell ");
        block(x,expected,1024,55);assert(x.frequency()==20.);assert(x.display()=="20");checks+=2;
        block(x,expected,1536,20);
        x.set(6,"-8.3");x.set(8,"62");x.set(9,"Lo-Shelf ");x.set(5,"7.4");
        block(x,expected,2048,62);assert(x.frequency()==20.);++checks;
        block(x,expected,2560,20);saved=x.save();
        const float before=x.e->getParameter(x.e,8);
        x.e->setParameter(x.e,8,std::numeric_limits<float>::quiet_NaN());
        assert(x.e->getParameter(x.e,8)==before);++checks;
        x.set(8,"55");block(x,expected,3072,55);assert(x.frequency()==55.);++checks;
        x.e->setParameter(x.e,8,x.e->getParameter(x.e,8));block(x,expected,3584,55);assert(x.frequency()==55.);++checks;
        assert(FocusQuickMatchTestAccess::errors(x.p)==0);++checks;
    }
    {
        Instance x;x.load(saved);assert(x.frequency()==20.);++checks;x.start();
        focus::Dynamics expected;expected.prepare(44100.f);block(x,expected,0,20);
        for(unsigned i=0;i<120;++i){
            x.dispatch(effSetProgram,0,i%4);x.load(saved);assert(x.frequency()==20.);++checks;
            auto roundtrip=x.save();assert(roundtrip.size()>=8944);++checks;
            std::this_thread::sleep_for(std::chrono::milliseconds(1));
        }
        assert(FocusQuickMatchTestAccess::errors(x.p)==0);++checks;
    }
    // A non20 stale low-frequency notice must preserve its real source Hz.
    for(const auto low: {"37","54"}) {
        Instance x;x.initial(low);x.start();focus::Dynamics expected;expected.prepare(44100.f);
        const float hz=std::strtof(low,nullptr);block(x,expected,0,hz);block(x,expected,512,hz);
        x.set(5,"-8.1");x.set(8,"1000");block(x,expected,1024,1000);
        assert(x.frequency()==hz);++checks;block(x,expected,1536,hz);
        assert(FocusQuickMatchTestAccess::errors(x.p)==0);++checks;
    }
    {
        Instance x;x.initial("1000");x.start();focus::Dynamics expected;expected.prepare(44100.f);
        block(x,expected,0,1000);x.set(8,"4000");
        // Emulate a concurrent SDK store whose parameterChanged publication
        // has not completed. One frozen ingress image must govern BOTH trim
        // and held/bypassed DSP, not this uncommitted SDK mirror value.
        FocusQuickMatchTestAccess::bypassStoreWindow(x.p,true);
        block(x,expected,512,4000);
        assert(!FocusQuickMatchTestAccess::delivered(x.p).bypass);++checks;
        FocusQuickMatchTestAccess::bypassStoreWindow(x.p,false);
        assert(FocusQuickMatchTestAccess::errors(x.p)==0);++checks;
    }
    {
        Instance x;const float old=x.e->getParameter(x.e,8);FocusQuickMatchTestAccess::exhaust(x.p);
        x.e->setParameter(x.e,8,0.f);assert(x.e->getParameter(x.e,8)==old);++checks;
        assert(FocusQuickMatchTestAccess::errors(x.p)==1);++checks;
        assert(FocusQuickMatchTestAccess::sequence(x.p)==0xfffffffeu);++checks;
    }
    std::printf("{\"pass\":true,\"checks\":%llu,\"core_compared_channel_samples\":%llu,\"vendor_loads\":0,\"scope\":\"actual-owned-ABI block-freeze/echo/state/live-meter/same-value/exhaustion; not IDX acceptance\"}\n",(unsigned long long)checks,(unsigned long long)compared);
}
