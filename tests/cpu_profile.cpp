#include "../mpc/plugins/Focus DX/src/FocusDynamics.cpp"
#include <iostream>
#include <memory>
#include <stdexcept>
namespace {void require(bool value,const char* message){if(!value)throw std::runtime_error(message);}}
struct FocusQuickMatchTestAccess {
    static void stop(FocusDynamics& p){p.stopMeters.store(true,std::memory_order_release);if(p.meterThread.joinable())p.meterThread.join();}
    static void tick(FocusDynamics& p,unsigned mode){auto w=p.cpuProfile.worker(mode);p.publishSpectra();w.finish();p.cpuProfile.service(p.spectrum);}
    static auto fft(const FocusDynamics& p){return p.spectrum.fftCount();}
    static auto captured(const FocusDynamics& p){return p.spectrum.capturedFrames();}
    static void finish(FocusDynamics& p){p.cpuProfile.service(p.spectrum,true);}
    static std::string json(const FocusDynamics& p){return p.cpuProfile.measurements().json();}
};
int main(){try{
    auto p=std::make_unique<FocusDynamics>();FocusQuickMatchTestAccess::stop(*p);
    require(p->numParams()==387&&p->numPrograms()==4,"native inventory changed");
    require(p->info().uniqueId==MPC_FOURCC('F','Q','s','g'),"UID changed");
    p->prepare(48000.,512);p->set(FocusDynamics::Threshold,-24);p->set(FocusDynamics::AutoGain,0);
    std::array<float,512> left{},right{},outLeft{},outRight{};std::size_t position=0;
    for(unsigned mode:{0u,1u,2u,0u}){
        p->set(FocusDynamics::SpectrumMode,float(mode));FocusQuickMatchTestAccess::tick(*p,mode);
        const auto beforeFft=FocusQuickMatchTestAccess::fft(*p),beforeCapture=FocusQuickMatchTestAccess::captured(*p);
        for(unsigned block=0;block<96;++block){
            const int n=block%3==0?37:block%3==1?128:512;
            if(block==48)p->set(FocusDynamics::Priority,float(mode)+3.f);
            for(int i=0;i<n;++i){left[i]=float(.4*std::sin(double(position+i)*.13));right[i]=float(.3*std::cos(double(position+i)*.057));}
            const float* in[]{left.data(),right.data()};float* out[]{outLeft.data(),outRight.data()};
            mpc::ProcessContext context;context.inputs=in;context.outputs=out;context.numInputs=context.numOutputs=2;context.numFrames=n;context.sampleRate=48000.;
            {mpc::ScopedDenormalsOff flush;p->process(context);}position+=std::size_t(n);
            if(block%8==7)FocusQuickMatchTestAccess::tick(*p,mode);
        }
        if(mode==1)require(FocusQuickMatchTestAccess::fft(*p)>beforeFft&&FocusQuickMatchTestAccess::captured(*p)>beforeCapture,"Live profiler did not exercise FFT/capture");
        else require(FocusQuickMatchTestAccess::fft(*p)==beforeFft&&FocusQuickMatchTestAccess::captured(*p)==beforeCapture,"Off/Freeze performed FFT/capture");
    }
    FocusQuickMatchTestAccess::finish(*p);std::cout<<FocusQuickMatchTestAccess::json(*p)<<'\n';return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
