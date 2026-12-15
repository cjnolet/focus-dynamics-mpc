#include "../plugin/PriorityView.h"
#include <iostream>

namespace {
class TestProcessor final : public juce::AudioProcessor {
public:
    const juce::String getName() const override { return "PriorityViewTest"; }
    void prepareToPlay(double,int) override {}
    void releaseResources() override {}
    void processBlock(juce::AudioBuffer<float>&,juce::MidiBuffer&) override {}
    bool acceptsMidi() const override { return false; }
    bool producesMidi() const override { return false; }
    double getTailLengthSeconds() const override { return 0; }
    bool hasEditor() const override { return false; }
    juce::AudioProcessorEditor* createEditor() override { return nullptr; }
    int getNumPrograms() override { return 1; }
    int getCurrentProgram() override { return 0; }
    void setCurrentProgram(int) override {}
    const juce::String getProgramName(int) override { return {}; }
    void changeProgramName(int,const juce::String&) override {}
    void getStateInformation(juce::MemoryBlock&) override {}
    void setStateInformation(const void*,int) override {}
};
struct Gestures final : juce::AudioProcessorParameter::Listener {
    int starts=0,ends=0;
    void parameterValueChanged(int,float) override {}
    void parameterGestureChanged(int,bool start) override { if(start) ++starts; else ++ends; }
};
}

int main(int argc,char** argv) {
    juce::ScopedJuceInitialiser_GUI gui;
    TestProcessor processor;
    juce::AudioProcessorValueTreeState::ParameterLayout layout;
    layout.add(std::make_unique<juce::AudioParameterFloat>("priority_freq","Priority Freq",20.f,20000.f,1000.f));
    layout.add(std::make_unique<juce::AudioParameterFloat>("priority","Priority",-18.f,18.f,0.f));
    layout.add(std::make_unique<juce::AudioParameterFloat>("tilt","Tilt",-12.f,12.f,0.f));
    layout.add(std::make_unique<juce::AudioParameterChoice>("priority_type","Priority Type",juce::StringArray{"Bell","Lo-Shelf","Hi-Shelf"},0));
    layout.add(std::make_unique<juce::AudioParameterChoice>("priority_on_off","Priority On/Off",juce::StringArray{"Off","On"},1));
    juce::AudioProcessorValueTreeState state(processor,nullptr,"Test",std::move(layout));
    Gestures gestures;
    state.getParameter("priority_freq")->addListener(&gestures);
    state.getParameter("priority")->addListener(&gestures);
    auto read=[&](const char* key) { return state.getRawParameterValue(key)->load(); };
    focus_ui::PriorityView view(state);view.setSize(760,260);
    auto event=[&](juce::Point<float> point) {
        return juce::MouseEvent(juce::Desktop::getInstance().getMainMouseSource(),point,
            juce::ModifierKeys(juce::ModifierKeys::leftButtonModifier),1,0,0,0,0,
            &view,&view,juce::Time::getCurrentTime(),point,juce::Time::getCurrentTime(),1,true);
    };
    auto check=[&](float hz,float db) { return std::abs(read("priority_freq")-hz)<.1f && std::abs(read("priority")-db)<.001f; };
    view.mouseDown(event({44,38}));
    if(!check(20,18)) return 1;
    view.mouseDrag(event({740,200}));
    if(!check(20000,-18)) return 2;
    view.mouseDrag(event({-100,-100}));
    if(!check(20,18)) return 3;
    view.mouseUp(event({-100,-100}));
    view.mouseDoubleClick(event({400,100}));
    if(!check(1000,0)) return 4;
    if(gestures.starts!=4 || gestures.ends!=4) return 5;
    const float x=44+696*focus_ui::frequencyPosition(1000);
    const float y=38+162*focus_ui::gainPosition(6);
    view.mouseDown(event({x,y}));view.mouseUp(event({x,y}));
    if(!check(1000,6)) return 6;
    if(argc>1) {
        const auto file=juce::File(juce::String::fromUTF8(argv[1]));
        juce::FileOutputStream output(file);
        if(!output.openedOk()) return 7;
        output.setPosition(0);output.truncate();
        if(!juce::PNGImageFormat().writeImageToStream(view.createComponentSnapshot(view.getLocalBounds()),output)) return 7;
    }
    // External knob/automation changes update the same parameter state.
    auto* gain=state.getParameter("priority");gain->setValueNotifyingHost(gain->convertTo0to1(-6));
    if(!check(1000,-6)) return 8;
    if(argc>2) {
        juce::FileOutputStream output(juce::File(juce::String::fromUTF8(argv[2])));
        if(!output.openedOk()) return 10;
        output.setPosition(0);output.truncate();
        if(!juce::PNGImageFormat().writeImageToStream(view.createComponentSnapshot(view.getLocalBounds()),output)) return 10;
    }
    if(gestures.starts!=gestures.ends) return 9;
    state.getParameter("priority_freq")->removeListener(&gestures);
    state.getParameter("priority")->removeListener(&gestures);
    std::cout<<"Priority graph gestures, bounds, polarity, reset, and parameter synchronization passed\n";
}
