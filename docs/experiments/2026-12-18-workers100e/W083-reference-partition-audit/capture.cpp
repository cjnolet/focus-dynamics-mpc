#include "physical_controls.hpp"
#include <fstream>
#include <iostream>
#include <map>
#include <vector>
#include <stdexcept>
namespace {
juce::var object(){return juce::var(new juce::DynamicObject());}
void put(juce::var& v,juce::Identifier k,juce::var x){v.getDynamicObject()->setProperty(k,x);}
juce::String idOf(juce::AudioProcessorParameter* p){if(auto* h=dynamic_cast<juce::HostedAudioProcessorParameter*>(p))return h->getParameterID();return {};}
std::map<juce::String,juce::AudioProcessorParameter*> parameters(juce::AudioPluginInstance& plugin){std::map<juce::String,juce::AudioProcessorParameter*> p;for(auto* q:plugin.getParameters())p[idOf(q)]=q;return p;}
juce::var set(std::map<juce::String,juce::AudioProcessorParameter*>& params,const juce::var& controls){auto readbacks=object();for(const auto& kv:controls.getDynamicObject()->getProperties()){
 const auto key=kv.name.toString(),id=probe::idFor(key);auto it=params.find(id);if(it==params.end())throw std::runtime_error("Required public ID missing");auto* q=it->second;const float n=probe::normalized(key,kv.value);q->beginChangeGesture();q->setValueNotifyingHost(n);q->endChangeGesture();const float a=q->getValue();if(std::abs(a-n)>2e-6f)throw std::runtime_error("Normalized readback mismatch");
 auto row=object();put(row,"physical_request",kv.value);put(row,"public_id",id);put(row,"parameter_name",q->getName(128));put(row,"normalized_requested",double(n));put(row,"normalized_readback",double(a));put(row,"display_readback",q->getCurrentValueAsText());
 if(!kv.value.isString() && !kv.value.isBool()){
  const double inverse=probe::inversePhysical(key,a);put(row,"inverse_physical_readback",inverse);put(row,"inverse_physical_delta",inverse-double(kv.value));
  if(std::abs(inverse-double(kv.value))>2e-5*std::max(1.,std::abs(double(kv.value))))throw std::runtime_error("Inverse physical normalized readback mismatch");
  const juce::String exact(double(kv.value),12);const float parser=q->getValueForText(exact);put(row,"independent_public_exact_text_parser_normalized",double(parser));put(row,"parser_delta",double(parser-n));
  if(std::abs(parser-n)>2e-5f)throw std::runtime_error(("Public physical normalization mismatch for "+key+": normalized "+juce::String(n,9)+" parser "+juce::String(parser,9)).toStdString());
 }
 put(readbacks,key,row);
}return readbacks;}
}
int main(int argc,char** argv){try{
 if(argc!=2)return 2;juce::ScopedJuceInitialiser_GUI init;const juce::File planFile(juce::String::fromUTF8(argv[1]));const auto root=planFile.getParentDirectory();const auto plan=juce::JSON::parse(planFile);const auto component=plan["reference_component"].toString();
 juce::AudioPluginFormatManager manager;manager.addFormat(std::make_unique<juce::VST3PluginFormatHeadless>());juce::OwnedArray<juce::PluginDescription> types;manager.getFormat(0)->findAllTypesForFile(types,plan["reference_bundle"].toString());juce::PluginDescription selected;bool found=false;for(auto* d:types)if(d->name==component){selected=*d;found=true;break;}if(!found)throw std::runtime_error("Exact Live component absent");
 auto report=object();put(report,"protocol","Public headless JUCE exact normalized physical setter; raw selectable processBlock partition <=128, prepare maximum128; parameter-adjustment diagnostic, fresh instance eachcase; no editor/audio device; reported latency recorded before/after every segment");put(report,"component",selected.name);put(report,"reviewer_plan_sha256",plan["reviewer_plan_sha256"]);put(report,"complete",false);juce::Array<juce::var> preflight;
 // Validate every normalization against the plugin's independent public exact
 // numeric parser before ANY audio processing. These instances produce no audio.
 for(const auto& c:*plan["cases"].getArray()){
  juce::String error;auto plugin=manager.createPluginInstance(selected,double(c["rate"]),128,error);if(!plugin)throw std::runtime_error(error.toStdString());plugin->setPlayConfigDetails(2,2,double(c["rate"]),128);plugin->prepareToPlay(double(c["rate"]),128);auto params=parameters(*plugin);auto row=object();put(row,"name",c["name"]);juce::Array<juce::var> events;
  for(const auto& controls:*c["controls"].getArray())events.add(set(params,controls));put(row,"readbacks",events);preflight.add(row);plugin->releaseResources();
 }
 put(report,"preflight",preflight);root.getChildFile("HOST-REPORT.json").replaceWithText(juce::JSON::toString(report,true));std::cout<<"All physical normalized controls preflight pass before any audio"<<std::endl;
 juce::Array<juce::var> rows;
 for(const auto& c:*plan["cases"].getArray()){
  juce::String error;const double rate=double(c["rate"]);auto plugin=manager.createPluginInstance(selected,rate,128,error);if(!plugin)throw std::runtime_error(error.toStdString());plugin->setPlayConfigDetails(2,2,rate,128);plugin->prepareToPlay(rate,128);auto params=parameters(*plugin);const auto file=juce::File(c["input_f32"].toString());const auto frames=int(c["frames"]);std::vector<float>x(size_t(frames)*2),y(x.size());std::ifstream in(file.getFullPathName().toStdString(),std::ios::binary);if(!in.read((char*)x.data(),std::streamsize(x.size()*sizeof(float))))throw std::runtime_error("Input read failure");
  std::vector<int> partition{128};
  if(c.hasProperty("process_partition")){partition.clear();const auto* pattern=c["process_partition"].getArray();if(!pattern||pattern->isEmpty())throw std::runtime_error("Invalid process partition");for(const auto& v:*pattern){if(!v.isInt()||int(v)<1||int(v)>128)throw std::runtime_error("Partition must be integer1..128");partition.push_back(int(v));}}
  size_t partitionAt=0;int processCalls=0,minCall=128,maxCall=0;uint64_t scheduleHash=1469598103934665603ULL;
  juce::AudioBuffer<float> audio(2,128);juce::MidiBuffer midi;juce::Array<juce::var> events;const auto* bounds=c["bounds"].getArray();const auto* settings=c["controls"].getArray();
  for(int j=0;j<settings->size();++j){int frame=int((*bounds)[j]),end=int((*bounds)[j+1]);auto ev=object();put(ev,"frame",frame);put(ev,"readbacks",set(params,(*settings)[j]));put(ev,"reported_latency_before_segment",plugin->getLatencySamples());
   while(frame<end){const int count=std::min(partition[partitionAt++%partition.size()],end-frame);++processCalls;minCall=std::min(minCall,count);maxCall=std::max(maxCall,count);scheduleHash=(scheduleHash^uint64_t(count))*1099511628211ULL;audio.setSize(2,count,false,false,true);for(int i=0;i<count;++i)for(int ch=0;ch<2;++ch)audio.setSample(ch,i,x[size_t(frame+i)*2+ch]);midi.clear();plugin->processBlock(audio,midi);for(int i=0;i<count;++i)for(int ch=0;ch<2;++ch){const float v=audio.getSample(ch,i);if(!std::isfinite(v))throw std::runtime_error("Nonfinite reference audio");y[size_t(frame+i)*2+ch]=v;}frame+=count;}
   put(ev,"reported_latency_after_segment",plugin->getLatencySamples());events.add(ev);
  }
  const auto output=root.getChildFile(c["name"].toString()+"-reference.f32");std::ofstream out(output.getFullPathName().toStdString(),std::ios::binary);out.write((char*)y.data(),std::streamsize(y.size()*sizeof(float)));out.close();auto row=object();put(row,"name",c["name"]);put(row,"rate",rate);put(row,"frames",frames);put(row,"output",output.getFileName());put(row,"reported_latency_samples",plugin->getLatencySamples());put(row,"events",events);juce::Array<juce::var> patternReport;for(const int v:partition)patternReport.add(v);put(row,"process_partition",patternReport);put(row,"prepare_maximum",128);put(row,"process_calls",processCalls);put(row,"minimum_process_count",minCall);put(row,"maximum_process_count",maxCall);put(row,"schedule_fnv1a64_decimal",juce::String(scheduleHash));rows.add(row);put(report,"cases",rows);root.getChildFile("HOST-REPORT.json").replaceWithText(juce::JSON::toString(report,true));plugin->releaseResources();std::cout<<c["name"].toString()<<" latency "<<plugin->getLatencySamples()<<std::endl;
 }
 put(report,"complete",true);root.getChildFile("HOST-REPORT.json").replaceWithText(juce::JSON::toString(report,true));return 0;
}catch(const std::exception& e){std::cerr<<"CAPTURE ERROR: "<<e.what()<<std::endl;return 5;}}
