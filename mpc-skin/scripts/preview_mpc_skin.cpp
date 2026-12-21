// Offline rendering of the Focus MPC skin tree and fixed assets.
// Native widgets use reference geometry/JUCE look-and-feel approximations.
// This is a layout preview, not a screenshot or pixel-accurate MPC theme.
#include <juce_gui_basics/juce_gui_basics.h>
#include <dsp_lab/ui_plotter.hpp>
#include <dsp_lab/ui_scalar_widgets.hpp>
#include <focus/spectrum_display.hpp>
#include <cmath>
#include <map>
#include <iostream>
#include <stdexcept>

namespace {
using juce::String;using juce::var;
String text(const var& object,const char* key) { return object.getProperty(key,{}).toString(); }
juce::Rectangle<int> rectangle(String bounds) {
 auto values=juce::StringArray::fromTokens(bounds," ","");
 if(values.size()!=4)return{};
 // Native Absolute bounds round outward, including fractional/negative origins.
 const double x=values[0].getDoubleValue(),y=values[1].getDoubleValue();
 const double w=values[2].getDoubleValue(),h=values[3].getDoubleValue();
 const int left=int(std::floor(x)),top=int(std::floor(y));
 return {left,top,int(std::ceil(x+w))-left,int(std::ceil(y+h))-top};
}
struct Parameter { String name,value;float normalized=0;int choices=0; };
class Renderer {
public:
 explicit Renderer(const juce::File& skin,const juce::File& parameters,bool demoMeters,bool demoSpectrum,bool demoFocus):directory(skin),demoFocusSpeed(demoFocus) {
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
  if(demoMeters) {values[13].normalized=59.5f/66;values[14].normalized=52.f/66;values[385].normalized=63.f/66;values[386].normalized=58.5f/66;}
  if(demoSpectrum) {
   // Illustrative Focus display levels, not a captured audio measurement.
   // Only the read-only monitor values in this offline renderer are changed.
   values[199].normalized=.5f;
   std::array<float,focus::SpectrumAnalyzer::points> raw{};
   for(int bin=0;bin<92;++bin) {
    const double position=double(bin)/91.;
    const double envelope=.11+.61*std::exp(-std::pow((position-.39)/.3,2.));
    const double detail=.75+.16*std::sin(bin*1.73)+.09*std::cos(bin*.67);
    raw[bin]=float(juce::jlimit(0.,1.,envelope*detail))*72.f-72.f;
   }
   const auto trace=focus::ui::spectrumDisplayLevels(raw);
   for(int bin=0;bin<92;++bin) {
    values[200+bin].normalized=(trace[bin]+72.f)/72.f;
    // Neutral default processing: show the same illustrative contour above.
    values[292+bin].normalized=values[200+bin].normalized;
   }
  }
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
  if(inverted)handle=resolve(handle.substring(7),handles);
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
  // NonZero transforms the numeric value. It inherits validity, so it cannot
  // hide a zero-valued control through additionalInvalidatingHandles.
  if(handle.startsWith("NonZero/"))return handleValid(handle.substring(8),handles);
  if(handle.startsWith("Invert/"))return handleValid(handle.substring(7),handles);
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
  if(handle=="Invalid")return false;
  if(handle.startsWith("Parameter "))return values.count(handle.substring(10).getIntValue())!=0;
  return true;
 }
 void entry(juce::Graphics& g,const var& node,Handles handles) {
  if(text(node["bounds"],"whenVisible")=="WhenFocussed" &&
      (!demoFocusSpeed || resolve("Data",handles)!="Parameter 3"))return;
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
   const auto style=text(data,"knobType");
   if(style=="GenericNoLabel" || style=="GenericLegacy") {
    // The MPC supplies its actual theme. JUCE's generic drawing shows layout.
    juce::Slider knob;knob.setSliderStyle(juce::Slider::RotaryVerticalDrag);
    knob.setRange(0.,1.);knob.setValue(p.normalized,juce::dontSendNotification);
    constexpr float pi=juce::MathConstants<float>::pi;
    knob.getLookAndFeel().drawRotarySlider(g,0,0,r.getWidth(),r.getHeight(),
                                         p.normalized,pi*1.25f,pi*2.75f,knob);
   } else if(style=="FilmStrip") {
    auto image=load(text(data,"filmStrip"));int frames=int(data["numFrames"]);
    if(image.isValid()&&frames>0) {
     int height=image.getHeight()/frames;
     int frame=juce::jlimit(0,frames-1,juce::roundToInt(p.normalized*float(frames-1)));
     g.drawImageAt(image.getClippedImage({0,frame*height,image.getWidth(),height}),0,0);
    }
   }
  } else if(type=="Slider" && text(data,"sliderType")=="ColourBar") {
   if(bool(data.getProperty("isBipolar",false)))
    throw std::runtime_error("Bipolar ColourBar is not qualified by this preview");
   const auto axis=text(data,"direction")=="Vertical"?dsp_lab::ui::ScalarDirection::Up:
                                                       dsp_lab::ui::ScalarDirection::Right;
   const auto bar=dsp_lab::ui::scalarColourBarGeometry(p.normalized,
                                                  area.getWidth(),area.getHeight(),axis);
   g.setColour(juce::Colour::fromString(text(data,"backgroundColour")));g.fillRect(area);
   if(bar.valid) {
    g.setColour(juce::Colour::fromString(text(data,"valueColour")));
    g.fillRect(juce::Rectangle<float>(float(bar.rect.x),float(bar.rect.y),
                                     float(bar.rect.width),float(bar.rect.height)));
   }
   g.setColour(juce::Colour::fromString(text(data,"outlineColour")));g.drawRect(area,1.f);
  } else if(type=="Slider" && text(data,"sliderType")=="TrackAndThumb") {
   auto thumb=load(text(data,"thumbImage"));
   if(!thumb.isValid())throw std::runtime_error("TrackAndThumb preview needs its fixed thumb image");
   const bool vertical=text(data,"direction")=="Vertical";
   const float tw=float(thumb.getWidth()),th=float(thumb.getHeight());
   const float availableWidth=area.getWidth()-tw,availableHeight=area.getHeight()-th;
   const auto axis=vertical?dsp_lab::ui::PlotterDirection::Up:dsp_lab::ui::PlotterDirection::Right;
   const auto position=dsp_lab::ui::scalarPlotterGeometry(p.normalized,0.,1.,0.,
       juce::jmax(1.f,availableWidth),juce::jmax(1.f,availableHeight),axis);
   if(bool(data.getProperty("thumbTrackVisible",true))) {
    g.setColour(juce::Colour(0xff667182));
    if(vertical)g.drawLine(area.getCentreX(),th*.5f,area.getCentreX(),area.getHeight()-th*.5f,2.f);
    else g.drawLine(tw*.5f,area.getCentreY(),area.getWidth()-tw*.5f,area.getCentreY(),2.f);
   }
   const float x=vertical?(area.getWidth()-tw)*.5f:float(position.lineStart.x);
   const float y=vertical?float(position.lineStart.y):(area.getHeight()-th)*.5f;
   g.drawImageAt(thumb,juce::roundToInt(x),juce::roundToInt(y));
  } else if(type=="Plotter") {
   // MPC Plotters consume vector providers. Ordinary VST parameters expose
   // scalars; simulating a scalar Plotter here hid the first preview's bug.
   throw std::runtime_error("Native vector-provider Plotter requires actual-host validation");
  } else if(type=="HaloDisplay") {
   throw std::runtime_error("Halo placement requires actual-device validation; the prior approximation was wrong");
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
   // A v3 peak-hold cap is a native rectangle even with all images empty.
   // A direct parameter handle gives the instantaneous level (no Hold/).
   if(text(data,"inactiveImage").isNotEmpty() || text(data,"peakImage").isNotEmpty()
       || text(data,"rmsImage").isNotEmpty())
    throw std::runtime_error("Image-based Meter is outside this scalar-widget preview");
   const auto direction=text(data,"direction");
   using Direction=dsp_lab::ui::ScalarDirection;
   const auto axis=direction=="Down"?Direction::Down:direction=="Left"?Direction::Left:
                   direction=="Right"?Direction::Right:Direction::Up;
   const auto hold=parameter(text(data,"peakHoldHandle"),handles).normalized;
   const auto cap=dsp_lab::ui::scalarMeterCapGeometry(hold,0.,1.,
       area.getWidth(),area.getHeight(),axis,double(data.getProperty("peakHoldSize",1)),
       bool(data.getProperty("invert",false)));
   if(cap.valid) {
    g.setColour(juce::Colour::fromString(text(data,"peakHoldColour")));
    g.fillRect(juce::Rectangle<float>(float(cap.rect.x),float(cap.rect.y),
                                    float(cap.rect.width),float(cap.rect.height)));
   }
  } else if(type=="XYPad") {
   auto x=parameter(text(data,"xPositionHandle"),handles).normalized;
   // MPC XYPad uses a bottom-to-top Y axis (confirmed on MPC XL).
   auto y=1.f-parameter(text(data,"yPositionHandle"),handles).normalized;
   auto image=load(text(data,"image"));
   g.drawImageAt(image,juce::roundToInt(x*r.getWidth()-image.getWidth()*.5f),juce::roundToInt(y*r.getHeight()-image.getHeight()*.5f));
  } else if(type=="Focus") {
   // Optional illustrative Speed selection; actual MPC focus routing is a
   // hardware interaction check, not something this image renderer tests.
   g.setColour(juce::Colour::fromString(text(data,"outlineColour")));
   g.drawRect(area.reduced(.5f),float(data.getProperty("outlineThickness",1.)));
  } else {
   auto found=definitions.find(type);
   if(found!=definitions.end()) {
    if(!data.hasProperty("handleName"))throw std::runtime_error("Custom component missing required handleName: "+text(component,"name").toStdString());
    definition(g,found->second,handles,r.getWidth(),r.getHeight());
   }
  }
 }
 juce::File directory;var tree;
 bool demoFocusSpeed=false;
 std::map<String,var> definitions;std::map<int,Parameter> values;std::map<String,juce::Image> images;
};
}
int main(int argc,char** argv) {
 if(argc<4 || argc>7) {std::cerr<<"Usage: FocusSkinPreview SKIN_DIR PARAMS_JSON OUTPUT_DIR [--demo-meters] [--demo-spectrum] [--demo-focus-speed]\n";return 1;}
 bool demoMeters=false,demoSpectrum=false,demoFocus=false;
 for(int i=4;i<argc;++i) {
  if(String(argv[i])=="--demo-meters")demoMeters=true;
  else if(String(argv[i])=="--demo-spectrum")demoSpectrum=true;
  else if(String(argv[i])=="--demo-focus-speed")demoFocus=true;
  else {std::cerr<<"Unknown preview option: "<<argv[i]<<'\n';return 1;}
 }
 juce::ScopedJuceInitialiser_GUI gui;
 try {
  Renderer renderer(juce::File::getCurrentWorkingDirectory().getChildFile(argv[1]),juce::File::getCurrentWorkingDirectory().getChildFile(argv[2]),demoMeters,demoSpectrum,demoFocus);
  return renderer.render(juce::File::getCurrentWorkingDirectory().getChildFile(argv[3]))?0:2;
 } catch(const std::exception& error) { std::cerr<<error.what()<<'\n';return 2; }
}
