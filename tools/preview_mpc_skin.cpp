// Offline rendering of the actual MPC skin tree and its native control assets.
// This is a layout preview, not a screenshot from MPC hardware.
#include <juce_gui_basics/juce_gui_basics.h>
#include <map>
#include <iostream>
#include <stdexcept>

namespace {
using juce::String;using juce::var;
String text(const var& object,const char* key) { return object.getProperty(key,{}).toString(); }
juce::Rectangle<int> rectangle(String bounds) {
 auto values=juce::StringArray::fromTokens(bounds," ","");
 if(values.size()!=4)return{};
 return {juce::roundToInt(values[0].getFloatValue()),juce::roundToInt(values[1].getFloatValue()),
         juce::roundToInt(values[2].getFloatValue()),juce::roundToInt(values[3].getFloatValue())};
}
struct Parameter { String name,value;float normalized=0;int choices=0; };
class Renderer {
public:
 explicit Renderer(const juce::File& skin,const juce::File& parameters,bool demoMeters):directory(skin) {
  tree=juce::JSON::parse(skin.getChildFile("TUI.json"));
  auto defs=tree["pageData"]["componentDefinitions"]["localComponentDefinitions"];
  if(auto* list=defs.getArray())for(auto d:*list)definitions[text(d,"key")]=d["value"];
  auto meta=juce::JSON::parse(parameters);
  auto metadata=meta["params"];
  if(!metadata.isArray())metadata=meta["parameters"];
  if(auto* list=metadata.getArray())for(auto p:*list) {
   Parameter value;value.name=text(p,"name");value.value=text(p,"display");value.normalized=float(p["default"]);
   value.choices=p["choices"].isArray()?p["choices"].size():0;
   values[int(p["index"])]=value;
  }
  if(demoMeters) {values[13].normalized=48.f/66;values[14].normalized=42.f/66;values[385].normalized=51.f/66;values[386].normalized=45.f/66;}
 }
 bool render(const juce::File& output) {
  if(values.empty()) {std::cerr<<"No parameter metadata found\n";return false;}
  auto tabs=tree["pageData"]["tabs"];
  if(!tabs.isArray())return false;
  output.createDirectory();
  for(auto tab:*tabs.getArray()) {
   juce::Image image(juce::Image::ARGB,1280,628,true);juce::Graphics graphics(image);
   definition(graphics,tab["componentDefinition"],{},1280,628);
   auto path=output.getChildFile(text(tab,"tabName").toLowerCase()+".png");
   juce::FileOutputStream stream(path);stream.setPosition(0);stream.truncate();
   if(!juce::PNGImageFormat().writeImageToStream(image,stream))return false;
   std::cout<<path.getFullPathName()<<'\n';
  }
  return true;
 }
private:
 using Handles=std::map<String,String>;
 String resolve(String handle,const Handles& handles) {
  for(int i=0;i<8;++i) {auto f=handles.find(handle);if(f==handles.end()||f->second==handle)break;handle=f->second;}
  return handle;
 }
 Parameter parameter(String handle,const Handles& handles) {
  handle=resolve(handle,handles);
  for(const char* modifier:{"WithPrefix[","WithSuffix["})if(handle.startsWith(modifier)) {
   const int end=handle.indexOf("]/");
   if(end>=0) {
    auto result=parameter(handle.substring(end+2),handles);
    auto decoration=handle.substring(String(modifier).length(),end);
    result.value=String(modifier)=="WithPrefix["?decoration+result.value:result.value+decoration;
    return result;
   }
  }
  bool inverted=handle.startsWith("Invert/");
  if(inverted)handle=handle.substring(7);
  Parameter result;
  if(handle.startsWith("Parameter "))result=values[handle.substring(10).getIntValue()];
  if(inverted)result.normalized=1-result.normalized;
  return result;
 }
 juce::Image load(String name) {
  auto found=images.find(name);if(found!=images.end())return found->second;
  auto image=juce::ImageFileFormat::loadFrom(directory.getChildFile(name));images[name]=image;return image;
 }
 void definition(juce::Graphics& g,const var& def,const Handles& handles,int w,int h) {
  auto background=def["backgroundData"]["unfocussed"];
  auto colour=text(background,"colour");if(colour.isNotEmpty())g.fillAll(juce::Colour::fromString(colour));
  auto filename=text(background,"image");if(filename.isNotEmpty())g.drawImage(load(filename),juce::Rectangle<float>(0,0,float(w),float(h)));
  auto children=def["componentsData"];
  if(auto* list=children.getArray())for(auto child:*list)entry(g,child,handles);
 }
 bool handleValid(String handle,const Handles& handles) {
  handle=resolve(handle,handles);
  if(handle.startsWith("NonZero/"))return parameter(handle.substring(8),handles).normalized!=0.f;
  auto fields=juce::StringArray::fromTokens(handle,"/","");
  if(fields.size()>=4 && fields[0]=="IndexedEnabling") {
   const int count=fields[2].getIntValue();
   const int step=juce::jlimit(0,count-1,juce::roundToInt(parameter(fields.joinIntoString("/",3),handles).normalized*float(count-1)));
   return step==fields[1].getIntValue();
  }
  if(fields.size()>=5 && fields[0]=="RangedEnabling") {
   const int count=fields[3].getIntValue();
   const int step=juce::jlimit(0,count-1,juce::roundToInt(parameter(fields.joinIntoString("/",4),handles).normalized*float(count-1)));
   return step>=fields[1].getIntValue() && step<=fields[2].getIntValue();
  }
  return true;
 }
 void entry(juce::Graphics& g,const var& node,Handles handles) {
  if(text(node["bounds"],"whenVisible")=="WhenFocussed")return;
  auto invalidating=node["bounds"]["additionalInvalidatingHandles"];
  if(auto* list=invalidating.getArray())for(auto item:*list)if(!handleValid(item.toString(),handles))return;
  auto mapping=node["handle remapping"]["map"];
  if(auto* list=mapping.getArray())for(auto item:*list)handles[text(item,"key")]=resolve(text(item,"value"),handles);
  auto r=rectangle(text(node["bounds"],"bounds"));if(r.isEmpty())return;
  juce::Graphics::ScopedSaveState state(g);g.setOrigin(r.getX(),r.getY());g.reduceClipRegion(0,0,r.getWidth(),r.getHeight());
  auto component=node["componentData"];auto type=text(component,"type");auto data=component["data"];
  const auto area=juce::Rectangle<float>(0,0,float(r.getWidth()),float(r.getHeight()));
  auto p=parameter(text(data,"handleName"),handles);
  if(type=="Label") {
   auto style=data["textStyle"];auto font=style["font"];
   String content=text(data,"text");
   if(text(data,"type")=="Value")content=p.value;
   else if(text(data,"type")=="Name")content=p.name;
   g.setColour(juce::Colour::fromString(text(style,"colour")));
   auto face=juce::Font(juce::FontOptions(float(font["height"])));face.setTypefaceName(text(font,"name"));face.setTypefaceStyle(text(font,"style"));g.setFont(face);
   auto justification=text(style,"justification");
   int align=justification.contains("right")?juce::Justification::centredRight:
             justification.contains("horizontallyCentred")?juce::Justification::centred:juce::Justification::centredLeft;
   g.drawFittedText(content,r.withPosition(0,0),juce::Justification(align),1,.75f);
  } else if(type=="Knob") {
   auto image=load(text(data,"filmStrip"));int frames=int(data["numFrames"]);
   if(image.isValid()&&frames>0) {
    int height=image.getHeight()/frames;
    int frame=juce::jlimit(0,frames-1,juce::roundToInt(p.normalized*float(frames-1)));
    g.drawImageAt(image.getClippedImage({0,frame*height,image.getWidth(),height}),0,0);
   }
  } else if(type=="Image") {
   auto image=load(text(data,"image"));
   int frames=int(data["numFrames"]);
   if(image.isValid() && text(data,"imageType")=="FilmStrip" && frames>0) {
    int height=image.getHeight()/frames;
    int frame=juce::jlimit(0,frames-1,juce::roundToInt(p.normalized*float(frames-1)));
    g.drawImageAt(image.getClippedImage({0,frame*height,image.getWidth(),height}),0,0);
   } else if(image.isValid())g.drawImage(image,area,juce::RectanglePlacement::stretchToFit);
  } else if(type=="Button") {
   int count=int(data["numButtonsInGroup"]),id=int(data["buttonId"]);
   bool active=count<=1?p.normalized>.5f:juce::roundToInt(p.normalized*float(count-1))==id;
   auto image=load(text(data,active?"onImage":"offImage"));if(image.isValid())g.drawImageAt(image,0,0);
  } else if(type=="Meter") {
   auto inactive=load(text(data,"inactiveImage"));g.drawImageAt(inactive,0,0);
   auto level=parameter(text(data,"peakHandle"),handles).normalized;
   auto active=load(text(data,"peakImage"));
   int height=juce::roundToInt(juce::jlimit(0.f,1.f,level)*r.getHeight());
   juce::Graphics::ScopedSaveState meterClip(g);
   g.reduceClipRegion(0,r.getHeight()-height,r.getWidth(),height);
   g.drawImageAt(active,0,0);
  } else if(type=="XYPad") {
   auto x=parameter(text(data,"xPositionHandle"),handles).normalized;
   // MPC XYPad uses a bottom-to-top Y axis (confirmed on MPC XL).
   auto y=1.f-parameter(text(data,"yPositionHandle"),handles).normalized;
   auto image=load(text(data,"image"));
   g.drawImageAt(image,juce::roundToInt(x*r.getWidth()-image.getWidth()*.5f),juce::roundToInt(y*r.getHeight()-image.getHeight()*.5f));
  } else if(type!="Focus") {
   auto found=definitions.find(type);
   if(found!=definitions.end()) {
    if(!data.hasProperty("handleName"))throw std::runtime_error("Custom component missing required handleName: "+text(component,"name").toStdString());
    definition(g,found->second,handles,r.getWidth(),r.getHeight());
   }
  }
 }
 juce::File directory;var tree;
 std::map<String,var> definitions;std::map<int,Parameter> values;std::map<String,juce::Image> images;
};
}
int main(int argc,char** argv) {
 if(argc<4 || argc>5) {std::cerr<<"Usage: FocusSkinPreview SKIN_DIR PARAMS_JSON OUTPUT_DIR [--demo-meters]\n";return 1;}
 juce::ScopedJuceInitialiser_GUI gui;
 try {
  Renderer renderer(juce::File::getCurrentWorkingDirectory().getChildFile(argv[1]),juce::File::getCurrentWorkingDirectory().getChildFile(argv[2]),argc==5 && String(argv[4])=="--demo-meters");
  return renderer.render(juce::File::getCurrentWorkingDirectory().getChildFile(argv[3]))?0:2;
 } catch(const std::exception& error) { std::cerr<<error.what()<<'\n';return 2; }
}
