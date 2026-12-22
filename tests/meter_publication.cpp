#include "../mpc/plugins/Focus DX/src/FocusDynamics.cpp"
#include <array>
#include <atomic>
#include <iostream>
#include <stdexcept>
namespace {
std::array<std::atomic<unsigned>,387> notifications{};
void require(bool value,const char* why){if(!value)throw std::runtime_error(why);}
VstIntPtr host(AEffect*,VstInt32 opcode,VstInt32 index,VstIntPtr,void*,float) {
    if(opcode==audioMasterVersion)return 2400;
    if(opcode==audioMasterGetSampleRate)return 44100;
    if(opcode==audioMasterGetBlockSize)return 128;
    if(opcode==audioMasterAutomate && index>=0 && index<387)++notifications[std::size_t(index)];
    return 0;
}
unsigned count(){unsigned result=0;for(auto& n:notifications)result+=n.load();return result;}
}
struct FocusQuickMatchTestAccess {
    static void stop(FocusDynamics& p){p.stopMeters.store(true);if(p.meterThread.joinable())p.meterThread.join();}
    static bool publish(FocusDynamics& p){p.metersDirty.store(true);return p.publishMeters();}
};
int main(){try{
    auto* effect=VSTPluginMain(host);require(effect!=nullptr,"native creation failed");
    auto& p=*static_cast<FocusDynamics*>(effect->object);FocusQuickMatchTestAccess::stop(p);
    for(auto& n:notifications)n.store(0);
    require(FocusQuickMatchTestAccess::publish(p),"initial meter floor not published");
    require(count()==4,"initial meter batch did not contain four lanes");
    const auto initial=count();
    for(int i=0;i<100;++i)require(!FocusQuickMatchTestAccess::publish(p),"unchanged silence caused redraw");
    require(count()==initial,"unchanged meter generated host traffic");
    p.set(FocusDynamics::OutL,-20.f);require(FocusQuickMatchTestAccess::publish(p),"meter movement lost");
    const auto moved=count();require(moved==initial+1,"changed lane notified unrelated meters");
    p.set(FocusDynamics::OutL,-19.9f);require(!FocusQuickMatchTestAccess::publish(p),"meter deadband ignored");
    p.set(FocusDynamics::OutL,-19.6f);require(FocusQuickMatchTestAccess::publish(p),"cumulative meter movement lost");
    for(float boundary:{-6.f,-3.f,0.f}){
        p.set(FocusDynamics::OutL,boundary-.05f);FocusQuickMatchTestAccess::publish(p);
        const auto before=count();p.set(FocusDynamics::OutL,boundary+.01f);
        require(FocusQuickMatchTestAccess::publish(p),"warning-color crossing suppressed");
        require(count()==before+1,"warning boundary did not notify exactly one lane");
    }
    p.set(FocusDynamics::OutL,-59.9f);FocusQuickMatchTestAccess::publish(p);
    p.set(FocusDynamics::OutL,-60.f);require(FocusQuickMatchTestAccess::publish(p),"final silence floor lost to deadband");
    require(!FocusQuickMatchTestAccess::publish(p),"settled final floor caused redraw");
    require(p.numParams()==387 && p.info().latencySamples==0,"meter update changed native contract");
    effect->dispatcher(effect,effClose,0,0,nullptr,0.f);
    std::cout<<"Native meter publication: stable silence, per-lane coalescing, cumulative changes and warning thresholds pass\n";
    return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
