#pragma once
#include "desktop_xml_state_v2.hpp"
#include "history_parameter.hpp"
#include <set>
namespace h062::desktopHistory {
using Status=h038::desktopXml::Status;using State=juce::AudioProcessorValueTreeState;
constexpr const char*tag="FOCUS_CONTROL_HISTORY";
constexpr const char*versionedRoot="FocusDynamicsHistoryV1";
constexpr std::array<const char*,3>ids{{"priority","tilt","mix"}};
struct Proxy{
 const State& state;const h031::Snapshot& snapshot;
 struct Parameter{const juce::RangedAudioParameter*value;float toNormalised(float x)const{return value->convertTo0to1(x);}};
 float getNormalised(int i)const{return snapshot.publicRaw[i-5];}
 Parameter param(int i)const{return {state.getParameter(ids[i-5])};}
};
// Add duplicate-attribute validation to the pre-existing strict XML envelope.
// No DTD, entity resolver, comments, text or recursive external data is used.
inline Status parseXml(const juce::String& input,juce::ValueTree& out){
 const auto s=input.trim().toStdString();if(s.size()>65536)return {false,"xml-size"};
 auto name=[](char c){return std::isalnum(static_cast<unsigned char>(c))||c=='_'||c=='-'||c==':'||c=='.';};
 for(std::size_t p=0;p<s.size();){
  if(s[p]!='<'){++p;continue;}++p;
  if(p<s.size()&&s[p]=='?'){auto e=s.find("?>",p);if(e==std::string::npos)return {false,"declaration"};p=e+2;continue;}
  if(p<s.size()&&s[p]=='/'){auto e=s.find('>',p);if(e==std::string::npos)return {false,"close"};p=e+1;continue;}
  auto begin=p;while(p<s.size()&&name(s[p]))++p;if(p==begin)return {false,"tag"};std::set<std::string>seen;
  while(p<s.size()){
   bool space=false;while(p<s.size()&&std::isspace(static_cast<unsigned char>(s[p]))){space=true;++p;}
   if(p<s.size()&&s[p]=='>'){++p;break;}
   if(p+1<s.size()&&s[p]=='/'&&s[p+1]=='>'){p+=2;break;}
   if(!space)return {false,"attribute-space"};begin=p;while(p<s.size()&&name(s[p]))++p;
   if(p==begin||!seen.insert(s.substr(begin,p-begin)).second||seen.size()>32)return {false,"duplicate-or-invalid-attribute"};
   while(p<s.size()&&std::isspace(static_cast<unsigned char>(s[p])))++p;
   if(p==s.size()||s[p++]!='=')return {false,"attribute-equal"};
   while(p<s.size()&&std::isspace(static_cast<unsigned char>(s[p])))++p;
   if(p==s.size()||(s[p]!='\''&&s[p]!='"'))return {false,"attribute-quote"};const char quote=s[p++];
   while(p<s.size()&&s[p]!=quote)++p;if(p==s.size())return {false,"attribute-end"};++p;
  }
 }
 juce::String normalized=input.trim();bool versioned=false;
 auto raw=normalized.toStdString();std::size_t root=0;if(raw.compare(0,5,"<?xml")==0){auto end=raw.find("?>");if(end==std::string::npos)return {false,"declaration"};root=end+2;}while(root<raw.size()&&std::isspace(static_cast<unsigned char>(raw[root])))++root;
 const std::string opening=std::string("<")+versionedRoot,closing=std::string("</")+versionedRoot+">";
 if(raw.compare(root,opening.size(),opening)==0){
  const auto after=root+opening.size();if(after>=raw.size()||(!std::isspace(static_cast<unsigned char>(raw[after]))&&raw[after]!='>'))return {false,"history-root-name"};
  if(raw.size()<closing.size()||raw.compare(raw.size()-closing.size(),closing.size(),closing)!=0)return {false,"history-root-close"};
  raw.replace(raw.size()-closing.size(),closing.size(),"</FocusDynamics>");raw.replace(root,opening.size(),"<FocusDynamics");normalized=juce::String::fromUTF8(raw.data(),int(raw.size()));versioned=true;
 }
 juce::ValueTree parsed;const auto status=h038::desktopXml::parseXml(normalized,parsed);if(!status.ok)return status;
 if(versioned){juce::ValueTree wrapped(versionedRoot);wrapped.copyPropertiesAndChildrenFrom(parsed,nullptr);out=std::move(wrapped);}else out=std::move(parsed);return {true,"ok"};
}
inline h007::Bytes payload(const h031::Snapshot& s){
 h007::Bytes b;b.insert(b.end(),{'F','Q','C','H'});h007::put32(b,2);h007::put32(b,136);h007::put32(b,7);
 for(int a=0;a<3;++a){const auto&d=s.history[a];h007::put32(b,a);h007::put32(b,h007::bits(s.publicRaw[a]));h007::put64(b,h007::bits(d.shell));h007::put64(b,h007::bits(d.framework));h007::put64(b,h007::bits(d.physical));h007::put64(b,h007::bits(d.held));}return b;
}
inline juce::String hex(const h007::Bytes&b){juce::String s;for(auto v:b)s+=h038::desktopXml::hex(v);return s;}
inline bool unhex(const juce::var&v,h007::Bytes&out){if(!v.isString()||v.toString().length()!=272)return false;auto s=v.toString();h007::Bytes b;b.reserve(136);for(int i=0;i<272;i+=2){std::uint8_t n;if(!h038::desktopXml::parseHex(juce::var(s.substring(i,i+2)),n))return false;b.push_back(n);}out=std::move(b);return true;}
inline bool validate(const State&state,const h031::Snapshot&s){Proxy p{state,s};for(int a=0;a<3;++a)if(!h007::valid(a,s.history[a],s.publicRaw[a],p.param(a+5)))return false;return true;}
struct Staged{h038::desktopXml::Staged base;h031::Snapshot history;bool hadHistory=false;};
inline Status stage(const juce::ValueTree&input,const State&state,Staged&out){
 Staged s;juce::ValueTree extension;const bool versioned=input.hasType(versionedRoot);juce::ValueTree ordinary;
 if(versioned){ordinary=juce::ValueTree("FocusDynamics");ordinary.copyPropertiesAndChildrenFrom(input,nullptr);}else ordinary=input.createCopy();
 for(auto child:ordinary)if(child.hasType(tag)){if(extension.isValid())return {false,"duplicate-history"};extension=child;}
 if(versioned!=extension.isValid())return {false,"history-root-payload-binding"};
 if(extension.isValid())ordinary.removeChild(extension,nullptr);
 if(!h038::desktopXml::stage(ordinary,state,s.base).ok)return {false,"ordinary-state"};
 for(int a=0;a<3;++a){auto child=s.base.ordinary.getChildWithProperty("id",ids[a]);double v;if(!h038::desktopXml::number(child["value"],v))return {false,"history-prefix"};s.history.publicRaw[a]=state.getParameter(ids[a])->convertTo0to1(float(v));s.history.history[a]=h007::reset(a,s.history.publicRaw[a]);}
 if(extension.isValid()){
  if(extension.getNumProperties()!=3||extension.getNumChildren()!=0||!extension["version"].isString()||extension["version"].toString()!="1"||!extension["id"].isString()||extension["id"].toString()!="FOCUS_CONTROL_HISTORY_V1")return {false,"history-schema"};
  h007::Bytes b;if(!unhex(extension["payload_le"],b)||h007::at32(b.data()+4)!=2)return {false,"history-payload"};
  std::array<float,387>raw{};
  for(int a=0;a<3;++a){raw[a+5]=h007::f32(h007::at32(b.data()+16+40*a+4));s.history.publicRaw[a]=raw[a+5];auto*param=state.getParameter(ids[a]);double prefix;if(!h038::desktopXml::number(s.base.ordinary.getChildWithProperty("id",ids[a])["value"],prefix)||h007::bits(param->convertFrom0to1(raw[a+5]))!=h007::bits(float(prefix)))return {false,"history-prefix-binding"};}
  Proxy proxy{state,s.history};if(!h007::decode(b.data(),b.size(),raw,proxy,s.history.history))return {false,"history-invariants"};s.hadHistory=true;
 }
 out=std::move(s);return {true,"ok"};
}
inline Status save(State&state,const h038::DesktopOutputParameter&output,const h031::Snapshot&snapshot,juce::ValueTree&out){
 if(!validate(state,snapshot))return {false,"history-invalid"};juce::ValueTree tree;auto status=h038::desktopXml::save(state,output,tree);if(!status.ok)return status;
 for(int i=tree.getNumChildren();--i>=0;)if(tree.getChild(i).hasType(tag))tree.removeChild(i,nullptr);
 bool needed=false;
 for(int a=0;a<3;++a){auto*p=state.getParameter(ids[a]);const auto plain=p->convertFrom0to1(snapshot.publicRaw[a]);tree.getChildWithProperty("id",ids[a]).setProperty("value",plain,nullptr);const auto legacy=h007::reset(a,p->convertTo0to1(plain));if(!h007::same(snapshot.history[a],legacy))needed=true;}
 if(needed){juce::ValueTree extension(tag);extension.setProperty("version","1",nullptr);extension.setProperty("id","FOCUS_CONTROL_HISTORY_V1",nullptr);extension.setProperty("payload_le",hex(payload(snapshot)),nullptr);tree.appendChild(extension,nullptr);}
 if(needed){juce::ValueTree versioned(versionedRoot);versioned.copyPropertiesAndChildrenFrom(tree,nullptr);out=std::move(versioned);}else out=std::move(tree);return {true,"ok"};
}
}
