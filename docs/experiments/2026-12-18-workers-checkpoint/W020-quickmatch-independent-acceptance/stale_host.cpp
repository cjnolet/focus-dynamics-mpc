#define main imported_native_main
#include "native_quickmatch.cpp"
#undef main
#include <focus/spectrum_analyzer.hpp>
#define private public
#include "source/mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp"
#undef private
namespace stale {
struct Event{int parameter=0;float emitted=0,beforeGetter=0,afterGetter=0;};
std::array<Event,8> events{};unsigned count=0;bool capture=false,mirror=false;
VstIntPtr callback(AEffect*e,VstInt32 op,VstInt32 index,VstIntPtr v,void* ptr,float value){
 if(capture&&op==audioMasterAutomate&&(index==0||index==12)){
  require(count<events.size(),"event overflow");auto&x=events[count++];x.parameter=index;x.emitted=value;x.beforeGetter=e->getParameter(e,index);
  // One legitimate owned host policy: reflect accepted plugin automation into
  // its current parameter state through the VST setter. This is explicitly a
  // simulated host policy, not an observation about MPC or every VST host.
  if(mirror)e->setParameter(e,index,value);
  x.afterGetter=e->getParameter(e,index);return 1;
 }
 return host(e,op,index,v,ptr,value);
}
struct Owned{
 AEffect*e;FOCUSDynamics*p;
 explicit Owned(int rate){hostRate=rate;e=VSTPluginMain(callback);require(e,"entry");p=static_cast<FOCUSDynamics*>(e->object);call(e,effSetSampleRate,0,0,nullptr,float(rate));call(e,effSetBlockSize,0,128);call(e,effOpen);call(e,effMainsChanged,0,1);p->stopMeters.store(true,std::memory_order_release);if(p->meterThread.joinable())p->meterThread.join();}
 ~Owned(){if(e){capture=false;call(e,effMainsChanged,0,0);call(e,effClose);}}
};
uint32_t bits(float f){uint32_t u;std::memcpy(&u,&f,4);return u;}
void run(int rate,bool restore,bool echo){
 Owned o(rate);capture=false;mirror=echo;count=0;
 set(o.e,0,9.f);auto saved=state(o.e);const float desiredB=o.e->getParameter(o.e,0);
 set(o.e,0,-3.f);const float publishedA=o.e->getParameter(o.e,0);o.p->publishMatchSnapshot(publishedA,true);
 require(o.p->matchNotifications.load()&FOCUSDynamics::MatchOutput,"pendingA");
 if(restore){require(call(o.e,effSetChunk,0,saved.bytes.size(),saved.bytes.data())==1,"restoreB");require(samePersistent(saved,state(o.e)),"savedB restore parity");}
 else set(o.e,0,9.f);
 const float beforeDrain=o.e->getParameter(o.e,0);require(beforeDrain==desiredB&&desiredB!=publishedA,"B must be newer and distinct");
 capture=true;uint64_t drained=0;std::thread worker([&]{drained=o.p->publishMatchNotifications();});worker.join();capture=false;
 const float final=o.e->getParameter(o.e,0);require(count==2&&events[0].parameter==0&&events[1].parameter==12,"Output then reset event count");
 require(events[0].emitted==publishedA&&events[0].beforeGetter==desiredB&&events[1].emitted==0,"diagnostic observed values");
 std::cout<<"{\"rate\":"<<rate<<",\"sequence\":"<<quote(restore?"pendingA-state_restoreB-drain":"pendingA-host_writeB-drain")<<",\"host_policy\":"<<quote(echo?"mirror_automate_via_setter":"passive_record_only")<<",\"published_A_normalized\":"<<publishedA<<",\"newer_B_normalized\":"<<desiredB<<",\"getter_before_drain\":"<<beforeDrain<<",\"emitted_Output\":"<<events[0].emitted<<",\"Output_getter_at_callback\":"<<events[0].beforeGetter<<",\"Output_getter_after_callback\":"<<events[0].afterGetter<<",\"final_Output_getter\":"<<final<<",\"emitted_reset\":"<<events[1].emitted<<",\"stale_callback_confirmed\":"<<(events[0].emitted!=events[0].beforeGetter?"true":"false")<<",\"newer_B_retained\":"<<(final==desiredB?"true":"false")<<",\"newer_B_overwritten_by_A\":"<<(final==publishedA?"true":"false")<<",\"drain_bits_match_A\":"<<(uint32_t(drained)==bits(publishedA)?"true":"false")<<",\"mailbox_empty_after_drain\":"<<(o.p->matchNotifications.load()==0?"true":"false")<<'}';
}
}
int main(){try{std::cout<<std::setprecision(17)<<"{\"cases\":[";bool first=true;for(int rate:{44100,48000,88200,96000})for(bool restore:{false,true})for(bool echo:{false,true}){if(!first)std::cout<<',';first=false;stale::run(rate,restore,echo);}std::cout<<"],\"case_count\":16,\"candidate_unchanged\":true,\"no_audio_files\":true,\"real_MPC_host_observed\":false}\n";return 0;}catch(const std::exception&e){std::cerr<<"DIAGNOSTIC_FAILURE "<<e.what()<<'\n';return 2;}}
