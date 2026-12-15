#include <juce_audio_utils/juce_audio_utils.h>
#include <focus/dynamics.hpp>
#include <atomic>
#include "PriorityView.h"
#if FOCUS_HAS_BRAND_LOGO
 #include "FocusBrandAssets.h"
#endif

namespace {
using State = juce::AudioProcessorValueTreeState;
State::ParameterLayout layout() {
    State::ParameterLayout result;
    auto continuous = [&](const char* id, const char* name, float low, float high,
                          float step, float initial, const char* unit, float centre = 0.f) {
        juce::NormalisableRange<float> range(low, high, step);
        if (centre > low && centre < high) range.setSkewForCentre(centre);
        result.add(std::make_unique<juce::AudioParameterFloat>(
            juce::ParameterID{id, 1}, name, range, initial,
            juce::AudioParameterFloatAttributes()
                .withStringFromValueFunction([suffix = juce::String(unit)](float value, int) {
                    return juce::String(value, suffix == "ms" ? 2 : (suffix == "Hz" || suffix == "%" ? 0 : 1))
                         + " " + suffix;
                })
                .withValueFromStringFunction([](const juce::String& text) { return text.getFloatValue(); })));
    };
    auto choice = [&](const char* id, const char* name, juce::StringArray values, int initial) {
        result.add(std::make_unique<juce::AudioParameterChoice>(
            juce::ParameterID{id, 1}, name, values, initial));
    };
    result.add(std::make_unique<juce::AudioParameterBool>(juce::ParameterID{"bypass", 1}, "Bypass", false));
    continuous("threshold", "Threshold", -48, 0, .1f, 0, "dB");
    choice("auto_gain", "Auto Gain", {"Manual ", "Auto "}, 1);
    continuous("output", "Output", -30, 24, .1f, 0, "dB");
    continuous("speed", "Speed", 1, 400, .01f, 10, "ms", 10);
    choice("knee", "Knee", {"Hard ", "Soft "}, 1);
    continuous("priority", "Priority", -18, 18, .1f, 0, "dB");
    continuous("tilt", "Tilt", -12, 12, .1f, 0, "dB");
    continuous("mix", "Mix", 0, 100, 1, 100, "%");
    continuous("priority_freq", "Priority Freq", 20, 20000, 1, 1000, "Hz", 1000);
    choice("priority_type", "Priority Type", {"Bell ", "Lo-Shelf ", "Hi-Shelf "}, 0);
    choice("priority_on_off", "Priority On/Off", {"Off ", "On "}, 1);
    return result;
}

class Processor final : public juce::AudioProcessor {
public:
    Processor() : AudioProcessor(BusesProperties().withInput("Input", juce::AudioChannelSet::stereo(), true)
                                                 .withOutput("Output", juce::AudioChannelSet::stereo(), true)),
                  state(*this, nullptr, "FocusDynamics", layout()) {
        const char* ids[] = {"bypass", "threshold", "auto_gain", "output", "speed", "knee",
                            "priority", "tilt", "mix", "priority_freq", "priority_type", "priority_on_off"};
        for (std::size_t i = 0; i < values.size(); ++i) values[i] = state.getRawParameterValue(ids[i]);
    }
    const juce::String getName() const override { return "Focus Dynamics"; }
    bool acceptsMidi() const override { return false; }
    bool producesMidi() const override { return false; }
    double getTailLengthSeconds() const override { return 0.; }
    int getNumPrograms() override { return 1; }
    int getCurrentProgram() override { return 0; }
    void setCurrentProgram(int) override {}
    const juce::String getProgramName(int) override { return "Full Reset"; }
    void changeProgramName(int, const juce::String&) override {}
    bool isBusesLayoutSupported(const BusesLayout& buses) const override {
        return buses.getMainInputChannelSet() == juce::AudioChannelSet::stereo()
            && buses.getMainOutputChannelSet() == juce::AudioChannelSet::stereo();
    }
    void prepareToPlay(double sampleRate, int) override {
        dsp.prepare(static_cast<float>(sampleRate));
        matchCorrection.store(0.f);
    }
    void releaseResources() override {}
    void reset() override {
        dsp.prepare(static_cast<float>(getSampleRate()));
        matchCorrection.store(0.f);
    }
    juce::AudioProcessorParameter* getBypassParameter() const override { return state.getParameter("bypass"); }
    void processBlock(juce::AudioBuffer<float>& buffer, juce::MidiBuffer&) override {
        juce::ScopedNoDenormals noDenormals;
        if (buffer.getNumChannels() != 2) { buffer.clear(); return; }
        focus::Parameters p;
        p.bypass = value(0) > .5f;
        p.threshold = value(1);
        p.auto_gain = value(2) > .5f;
        p.output = value(3);
        p.speed = value(4);
        p.knee = value(5) > .5f ? focus::Knee::Soft : focus::Knee::Hard;
        p.priority = value(6);
        p.tilt = value(7);
        p.mix = value(8);
        p.priority_freq = value(9);
        p.priority_type = static_cast<focus::PriorityType>(juce::jlimit(0, 2, static_cast<int>(value(10))));
        p.priority_on_off = value(11) > .5f;
        dsp.process(buffer.getWritePointer(0), buffer.getWritePointer(1),
                    static_cast<std::size_t>(buffer.getNumSamples()), p);
        if (p.bypass) matchCorrection.store(0.f, std::memory_order_relaxed);
        else {
            float previous = p.output;
            dsp.quickMatch(p);
            matchCorrection.store(p.output - previous, std::memory_order_relaxed);
        }
    }
    void applyQuickMatch() {
        auto* output = state.getParameter("output");
        const float target = juce::jlimit(-30.f, 24.f, value(3) + matchCorrection.load(std::memory_order_relaxed));
        output->beginChangeGesture();
        output->setValueNotifyingHost(output->convertTo0to1(target));
        output->endChangeGesture();
    }
    bool hasEditor() const override { return true; }
    State& parameters() noexcept { return state; }
    juce::AudioProcessorEditor* createEditor() override;
    void getStateInformation(juce::MemoryBlock& data) override {
        if (auto xml = state.copyState().createXml()) copyXmlToBinary(*xml, data);
    }
    void setStateInformation(const void* data, int bytes) override {
        if (auto xml = getXmlFromBinary(data, bytes))
            if (xml->hasTagName(state.state.getType())) state.replaceState(juce::ValueTree::fromXml(*xml));
    }
private:
    float value(std::size_t i) const noexcept { return values[i]->load(std::memory_order_relaxed); }
    State state;
    std::array<std::atomic<float>*, 12> values{};
    focus::Dynamics dsp;
    std::atomic<float> matchCorrection{0.f};
};

class BrandMark final : public juce::Component {
public:
    void paint(juce::Graphics& g) override {
       #if FOCUS_HAS_BRAND_LOGO
        const auto image=juce::ImageCache::getFromMemory(FocusBrandAssets::freqheadslogo_png,
                                                        FocusBrandAssets::freqheadslogo_pngSize);
        g.drawImage(image,getLocalBounds().toFloat(),juce::RectanglePlacement::centred);
       #else
        g.setColour(juce::Colours::white);
        g.setFont(juce::Font(juce::FontOptions(28.f)));
        g.drawText("FreqHeads",getLocalBounds(),juce::Justification::centredRight);
       #endif
    }
};

class Editor final : public juce::AudioProcessorEditor {
public:
    explicit Editor(Processor& owner) : AudioProcessorEditor(owner), priority(owner.parameters()), controls(owner) {
        title.setText("Focus Dynamics", juce::dontSendNotification);
        title.setJustificationType(juce::Justification::centredLeft);
        addAndMakeVisible(title);
        brand.setInterceptsMouseClicks(false, false);
        addAndMakeVisible(brand);
        match.setButtonText("Quick Match");
        match.onClick = [&owner] { owner.applyQuickMatch(); };
        addAndMakeVisible(match);
        addAndMakeVisible(priority);
        addAndMakeVisible(controls);
        setSize(760, 856);
        setResizable(true, true);
        setResizeLimits(680, 720, 1200, 1200);
    }
    void paint(juce::Graphics& g) override { g.fillAll(juce::Colour(0xff202428)); }
    void resized() override {
        auto area = getLocalBounds().reduced(12);
        auto header = area.removeFromTop(76);
        brand.setBounds(header.removeFromRight(264));
        header.removeFromRight(16);
        match.setBounds(header.removeFromRight(120).withSizeKeepingCentre(120, 32));
        header.removeFromRight(12);
        title.setBounds(header);
        area.removeFromTop(8);
        priority.setBounds(area.removeFromTop(260));
        area.removeFromTop(12);
        controls.setBounds(area);
    }
private:
    juce::Label title;
    BrandMark brand;
    juce::TextButton match;
    focus_ui::PriorityView priority;
    juce::GenericAudioProcessorEditor controls;
};

juce::AudioProcessorEditor* Processor::createEditor() { return new Editor(*this); }
}

juce::AudioProcessor* JUCE_CALLTYPE createPluginFilter() { return new Processor(); }
