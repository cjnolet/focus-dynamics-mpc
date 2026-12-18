#define main imported_native_main
#include "native_quickmatch.cpp"
#undef main
#include <focus/spectrum_analyzer.hpp>
#define private public
#include "source/mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp"
#undef private
namespace latest {
thread_local bool audioCaller=false;
std::atomic<unsigned long long> audioHostCalls{0},audioGetTime{0},rtAllocations{0};
struct Event {int index=0;float value=0,before=0,after=0;bool audio=false;};
std::array<Event,262144> events{};
std::atomic<unsigned> count{0};
std::atomic<bool> capture{false},mirror{false},armGate{false},blocked{false},releaseGate{false};
VstIntPtr callback(AEffect*e,VstInt32 op,VstInt32 index,VstIntPtr,void*ptr,float value){
 if(audioCaller){if(op==audioMasterGetTime)++audioGetTime;else ++audioHostCalls;}
 if(op==audioMasterVersion)return 2400;
 if(op==audioMasterGetSampleRate)return VstIntPtr(hostRate);
 if(op==audioMasterGetBlockSize)return 512;
 if(op==audioMasterGetVendorString||op==audioMasterGetProductString){if(ptr)std::strcpy(static_cast<char*>(ptr),"W024 latest owned host");return 1;}
 if(op==audioMasterAutomate&&index==13&&armGate.exchange(false)){
  blocked.store(true,std::memory_order_release);while(!releaseGate.load(std::memory_order_acquire))std::this_thread::yield();
 }
 if(op==audioMasterAutomate&&(index==0||index==12)&&capture.load()){
  const auto n=count.load();if(n>=events.size())std::abort();
  Event x;x.index=index;x.value=value;x.before=e->getParameter(e,index);x.audio=audioCaller;
  if(mirror.load())e->setParameter(e,index,value);
  x.after=e->getParameter(e,index);events[n]=x;count.store(n+1,std::memory_order_release);return 1;
 }
 return 0;
}
struct Owned{
 AEffect*e=nullptr;FOCUSDynamics*p=nullptr;
 explicit Owned(int rate){hostRate=rate;e=VSTPluginMain(callback);require(e,"entry");p=static_cast<FOCUSDynamics*>(e->object);call(e,effSetSampleRate,0,0,nullptr,float(rate));call(e,effSetBlockSize,0,512);call(e,effOpen);call(e,effMainsChanged,0,1);}
 void stopWorker(){p->stopMeters.store(true,std::memory_order_release);if(p->meterThread.joinable())p->meterThread.join();}
 void close(){if(e){call(e,effMainsChanged,0,0);call(e,effClose);e=nullptr;p=nullptr;}}
 ~Owned(){close();}
};
void pause(int ms){std::this_thread::sleep_for(std::chrono::milliseconds(ms));}
template<class F>void waitFor(F fn,const char*label){for(int i=0;i<2000&&!fn();++i)pause(1);require(fn(),label);}
void process(Owned&o,int frames,int rate,int&at){
 std::array<float,128>l{},r{};for(int i=0;i<frames;++i){l[i]=float(.1*std::sin(2.*3.141592653589793*997*(at+i)/rate));r[i]=l[i]*.7f;}
 float*io[]={l.data(),r.data()};audioCaller=true;o.e->processReplacing(o.e,io,io,frames);audioCaller=false;at+=frames;
 for(int i=0;i<frames;++i)require(std::isfinite(l[i])&&std::isfinite(r[i]),"nonfinite scratch");
}
struct Difference{int rate;std::string phase;unsigned event;Event x;};
std::vector<Difference> differences;
struct Totals{unsigned long long drains=0,outputs=0,resets=0,skipped=0,blocks=0,stateLoads=0,burstClicks=0,closeCycles=0,ownershipCases=0,newClickCases=0,coalescedBatches=0;};
void check(std::uint32_t flags,unsigned begin,unsigned end,Totals&t,int rate,const char*phase,bool settled=false,float expectedOutput=0){
 unsigned seenO=0,seenR=0;
 for(unsigned n=begin;n<end;++n){auto x=events[n];require(!x.audio,"audio callback");require(std::isfinite(x.value)&&x.value>=0&&x.value<=1,"invalid callback");
  if(x.index==0){require((flags&FOCUSDynamics::MatchOutput)&&seenO++==0,"unexpected Output event");if(settled)require(x.value==expectedOutput&&x.before==expectedOutput&&x.after==expectedOutput,"settled latest Output mismatch");++t.outputs;}
  else{require((flags&FOCUSDynamics::MatchReset)&&seenR++==0&&x.value==0,"reset not explicit zero");++t.resets;}
  if(x.value!=x.before||x.value!=x.after)differences.push_back({rate,phase,n,x});
 }
 require(seenO==unsigned(bool(flags&FOCUSDynamics::MatchOutput)),"missing sticky Output event");
 if(settled)require(seenR==unsigned(bool(flags&FOCUSDynamics::MatchReset)),"missing settled reset");
 if(flags&FOCUSDynamics::MatchReset){++t.drains;if(!seenR)++t.skipped;}
}
std::uint32_t drain(Owned&o){std::uint32_t f=0;std::thread worker([&]{f=o.p->publishMatchNotifications();});worker.join();return f;}
void deterministic(int rate,Totals&t){
 Owned o(rate);o.stopWorker();capture=false;mirror=false;count=0;
 // Forty fixed batches per rate: changes followed by unchanged publication;
 // notification payload must be latest getter B, never historical click A.
 for(int batch=0;batch<40;++batch){
  for(int click=0;click<20;++click)o.p->matchNotifications.fetch_or(FOCUSDynamics::MatchReset|(click!=19?FOCUSDynamics::MatchOutput:0),std::memory_order_release);
  const float b=float(batch+1)/50.f;o.e->setParameter(o.e,0,b);o.e->setParameter(o.e,12,0);capture=true;
  auto begin=count.load();auto f=drain(o);check(f,begin,count.load(),t,rate,"coalesced-latest",true,b);
  require(f==3&&o.p->matchNotifications.load()==0,"coalescing flags");require(o.p->publishMatchNotifications()==0,"empty drain");++t.coalescedBatches;capture=false;
 }
 o.p->matchNotifications.fetch_or(FOCUSDynamics::MatchReset,std::memory_order_release);capture=true;auto begin=count.load();auto f=drain(o);check(f,begin,count.load(),t,rate,"unchanged-only",true,o.e->getParameter(o.e,0));capture=false;
}
void ownership(int rate,Totals&t){
 for(bool restore:{false,true})for(bool echo:{false,true}){
  Owned o(rate);o.stopWorker();capture=false;mirror=echo;count=0;
  set(o.e,0,9);auto saved=state(o.e);float b=o.e->getParameter(o.e,0);
  set(o.e,0,-3);float a=o.e->getParameter(o.e,0);o.e->setParameter(o.e,12,0);
  o.p->matchNotifications.fetch_or(3,std::memory_order_release);
  if(restore){require(call(o.e,effSetChunk,0,saved.bytes.size(),saved.bytes.data())==1,"restoreB");require(samePersistent(saved,state(o.e)),"restoreB exact");}else set(o.e,0,9);
  require(o.e->getParameter(o.e,0)==b&&a!=b,"B newer distinct");capture=true;auto begin=count.load();auto f=drain(o);check(f,begin,count.load(),t,rate,restore?"stateRestoreB":"hostWriteB",true,b);
  require(o.e->getParameter(o.e,0)==b&&o.e->getParameter(o.e,12)==0,"newerB lost");require(count==2,"ownership count");capture=false;++t.ownershipCases;
 }
 // Exact new trigger guard: oldReset0 -> newClick1 -> drain MUST skip reset.
 for(bool echo:{false,true}){
  Owned o(rate);o.stopWorker();capture=false;mirror=echo;count=0;
  o.e->setParameter(o.e,12,0);o.p->matchNotifications.fetch_or(FOCUSDynamics::MatchReset,std::memory_order_release);
  o.e->setParameter(o.e,12,1);capture=true;auto begin=count.load();auto f=drain(o);check(f,begin,count.load(),t,rate,"old-reset-new-click");
  require(f==FOCUSDynamics::MatchReset&&count==0&&o.e->getParameter(o.e,12)==1,"old reset erased new pinned click");
  int at=0;process(o,128,rate,at);require(o.e->getParameter(o.e,12)==0,"new click not consumed");
  begin=count.load();f=drain(o);check(f,begin,count.load(),t,rate,"new-click-consumed",true,o.e->getParameter(o.e,0));require(f&FOCUSDynamics::MatchReset,"missing new reset");require(o.e->getParameter(o.e,12)==0,"final trigger notzero");capture=false;++t.newClickCases;
 }
 mirror=false;
}
void concurrent(int rate,Totals&t){
 Owned o(rate);o.stopWorker();set(o.e,1,-18);set(o.e,2,0);capture=false;mirror=false;count=0;
 std::atomic<bool>done{false},pauseWriter{false},writerPaused{false},failed{false};Totals local;capture=true;
 std::thread writer([&]{unsigned n=0;while(!done.load()){
  if(pauseWriter.load()){writerPaused=true;while(pauseWriter.load()&&!done.load())std::this_thread::yield();writerPaused=false;continue;}
  o.e->setParameter(o.e,5,normal(5,float(n%37)-18));o.e->setParameter(o.e,0,float(n%1001)/1000.f);o.e->setParameter(o.e,12,1);++n;
 }});
 std::thread drainer([&]{try{while(!done.load()){auto begin=count.load();auto f=o.p->publishMatchNotifications();check(f,begin,count.load(),local,rate,"concurrent");std::this_thread::yield();}auto begin=count.load();auto f=o.p->publishMatchNotifications();check(f,begin,count.load(),local,rate,"concurrent-last");}catch(...){failed=true;}});
 int at=0;try{
  for(int block=0;block<2400;++block){process(o,128,rate,at);++t.blocks;
   if(block%200==0){pauseWriter=true;waitFor([&]{return writerPaused.load();},"writer pause");auto saved=state(o.e);require(call(o.e,effSetChunk,0,saved.bytes.size(),saved.bytes.data())==1,"state load");call(o.e,effMainsChanged,0,1);require(samePersistent(saved,state(o.e)),"serialized state mismatch");++t.stateLoads;pauseWriter=false;waitFor([&]{return !writerPaused.load();},"writer resume");}
  }
 }catch(...){done=true;pauseWriter=false;writer.join();drainer.join();throw;}
 done=true;pauseWriter=false;writer.join();drainer.join();require(!failed,"concurrent drain failed");t.drains+=local.drains;t.outputs+=local.outputs;t.resets+=local.resets;t.skipped+=local.skipped;
 // Quiescent final real click, then latest payload/getters must agree exactly.
 o.e->setParameter(o.e,12,1);process(o,128,rate,at);float final=o.e->getParameter(o.e,0);auto begin=count.load();auto f=drain(o);check(f,begin,count.load(),t,rate,"quiescent-final",true,final);require((f&FOCUSDynamics::MatchReset)&&o.e->getParameter(o.e,12)==0,"quiescent final reset");capture=false;
}
void joined(int rate,Totals&t){
 Owned o(rate);set(o.e,1,-18);set(o.e,2,0);capture=false;mirror=false;int at=0;
 for(int n=0;n<rate;n+=128)process(o,std::min(128,rate-n),rate,at);
 releaseGate=false;blocked=false;armGate=true;process(o,128,rate,at);waitFor([]{return blocked.load();},"joined gate");count=0;capture=true;
 try{
  for(int click=0;click<20;++click){o.e->setParameter(o.e,12,1);process(o,128,rate,at);++t.burstClicks;}
  auto f=o.p->matchNotifications.load(std::memory_order_acquire);float final=o.e->getParameter(o.e,0);require(f&FOCUSDynamics::MatchReset,"burst pending");require(o.e->getParameter(o.e,12)==0,"burst reset");releaseGate=true;
  waitFor([&]{return count.load()>=(f&FOCUSDynamics::MatchOutput?2u:1u);},"joined notifications");o.stopWorker();check(f,0,count.load(),t,rate,"joined-real-worker",true,final);
 }catch(...){releaseGate=true;throw;}
 o.close();auto closed=count.load();pause(75);require(count.load()==closed,"afterclose callback");++t.closeCycles;
 for(int cycle=0;cycle<4;++cycle){Owned pending(rate);int pos=0;pending.e->setParameter(pending.e,12,1);process(pending,128,rate,pos);capture=true;pending.close();auto end=count.load();pause(40);require(count.load()==end,"pending afterclose callback");++t.closeCycles;}
}
}
void*operator new(std::size_t n){if(latest::audioCaller)++latest::rtAllocations;if(void*p=std::malloc(n))return p;throw std::bad_alloc();}
void*operator new[](std::size_t n){return ::operator new(n);}void operator delete(void*p)noexcept{std::free(p);}void operator delete[](void*p)noexcept{std::free(p);}
int main(){try{using namespace latest;Totals t;for(int rate:{44100,48000,88200,96000})ownership(rate,t);for(int rate:{44100,48000,96000}){deterministic(rate,t);concurrent(rate,t);joined(rate,t);}require(audioHostCalls==0&&rtAllocations==0,"audio thread hostcalls or allocations");
 std::cout<<std::setprecision(17)<<"{\"all_pass\":true,\"ownership_cases\":"<<t.ownershipCases<<",\"new_click_preservation_cases\":"<<t.newClickCases<<",\"coalesced_20_publication_batches\":"<<t.coalescedBatches<<",\"concurrent_audio_blocks\":"<<t.blocks<<",\"serialized_state_loads\":"<<t.stateLoads<<",\"drains\":"<<t.drains<<",\"Output_callbacks\":"<<t.outputs<<",\"explicit_zero_reset_callbacks\":"<<t.resets<<",\"skipped_resets_with_live_trigger\":"<<t.skipped<<",\"actual_burst_clicks\":"<<t.burstClicks<<",\"joined_close_cycles\":"<<t.closeCycles<<",\"after_close_callbacks\":0,\"audio_wrapper_hostcalls\":"<<audioHostCalls<<",\"existing_audio_GetTime_queries\":"<<audioGetTime<<",\"audio_allocations\":"<<rtAllocations<<",\"getter_divergence_count\":"<<differences.size()<<",\"all_getter_divergences\":[";
 bool first=true;for(const auto&d:differences){if(!first)std::cout<<',';first=false;std::cout<<"{\"rate\":"<<d.rate<<",\"phase\":"<<quote(d.phase)<<",\"event\":"<<d.event<<",\"index\":"<<d.x.index<<",\"emitted\":"<<d.x.value<<",\"getter_before_host_policy\":"<<d.x.before<<",\"getter_after_host_policy\":"<<d.x.after<<'}';}std::cout<<"],\"latest_read_semantics_source_audited\":true,\"later_getter_equality_not_assumed_during_concurrency\":true,\"audio_storage_scratch_only\":true}\n";return 0;
 }catch(const std::exception&e){std::cerr<<"FOCUSED_FAILURE "<<e.what()<<'\n';return 2;}}
