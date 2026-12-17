#include <juce_audio_utils/juce_audio_utils.h>
#include <focus/dynamics.hpp>
#include <atomic>
#include <cstring>
#include <limits>

namespace {
using State = juce::AudioProcessorValueTreeState;
State::ParameterLayout layout() {
    State::ParameterLayout result;
    auto continuous = [&](const char* id, const char* name, float low, float high,
                          float step, float initial, const char* unit, float centre = 0.f) {
        juce::NormalisableRange<float> range(low, high, step);
        if (centre > low && centre < high) range.setSkewForCentre(centre);
        const bool continuousSpeed = step == 0.f && std::strcmp(id, "speed") == 0;
        if (step > 0.f || continuousSpeed) {
            // Keep JUCE's conversion and snap ordinal, then represent each
            // advertised decimal step by its nearest binary32 value.
            const auto originalRange = range;
            const double decimalScale = continuousSpeed ? 100. : (step == .01f ? 100. : (step == .1f ? 10. : 1.));
            range = juce::NormalisableRange<float>(
                low, high,
                [originalRange](float, float, float normalised) {
                    return originalRange.convertFrom0to1(normalised);
                },
                [originalRange](float, float, float plain) {
                    return originalRange.convertTo0to1(plain);
                },
                [originalRange, decimalScale, continuousSpeed](float, float, float plain) {
                    const float snapped = originalRange.snapToLegalValue(plain);
                    const float canonical = float(std::round(double(snapped) * decimalScale) / decimalScale);
                    if (continuousSpeed) {
                        // Preserve established decimal settings through the
                        // float normalised channel without stepping off-grid values.
                        const double bound = 8. * double(std::numeric_limits<float>::epsilon())
                                           * std::max(1., std::abs(double(snapped)));
                        if (std::abs(double(canonical) - double(snapped)) > bound) return snapped;
                    }
                    return canonical;
                });
            range.interval = originalRange.interval;
            range.skew = originalRange.skew;
            range.symmetricSkew = originalRange.symmetricSkew;
        }
        result.add(std::make_unique<juce::AudioParameterFloat>(
            juce::ParameterID{id, 1}, name, range, initial,
            juce::AudioParameterFloatAttributes()
                .withStringFromValueFunction([suffix = juce::String(unit), thresholdParameter = juce::String(id) == "threshold"](float value, int) {
                    if (thresholdParameter) value = focus::quantizeThresholdDb(value);
                    return juce::String(value, suffix == "ms" ? 2 : (suffix == "Hz" || suffix == "%" ? 0 : 1))
                         + " " + suffix;
                })
                .withValueFromStringFunction([thresholdParameter = juce::String(id) == "threshold"](const juce::String& text) {
                    const auto value = text.getFloatValue();
                    return thresholdParameter ? focus::quantizeThresholdDb(value) : value;
                })));
    };
    auto choice = [&](const char* id, const char* name, juce::StringArray values, int initial) {
        result.add(std::make_unique<juce::AudioParameterChoice>(
            juce::ParameterID{id, 1}, name, values, initial));
    };
    result.add(std::make_unique<juce::AudioParameterBool>(juce::ParameterID{"bypass", 1}, "Bypass", false));
    // Quantize the effective Threshold in the shared DSP so every host uses the same tie rule.
    continuous("threshold", "Threshold", -48, 0, 0.f, 0, "dB");
    choice("auto_gain", "Auto Gain", {"Manual ", "Auto "}, 1);
    continuous("output", "Output", -30, 24, .1f, 0, "dB");
    continuous("speed", "Speed", 1, 400, 0.f, 10, "ms", 10);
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
    const juce::String getName() const override { return "FOCUS Dynamics"; }
    bool acceptsMidi() const override { return false; }
    bool producesMidi() const override { return false; }
    double getTailLengthSeconds() const override { return 1.; } // IIR decay, independent of fixed signal latency.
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
        setLatencySamples(dsp.latencySamples());
        matchCorrection.store(0.f);
    }
    void releaseResources() override {}
    void reset() override {
        dsp.reset();
        matchCorrection.store(0.f);
    }
    juce::AudioProcessorParameter* getBypassParameter() const override { return state.getParameter("bypass"); }
    void processBlock(juce::AudioBuffer<float>& buffer, juce::MidiBuffer&) override { processAudio(buffer,false); }
    void processBlockBypassed(juce::AudioBuffer<float>& buffer, juce::MidiBuffer&) override { processAudio(buffer,true); }
    void processAudio(juce::AudioBuffer<float>& buffer,bool forceBypass) {
        juce::ScopedNoDenormals noDenormals;
        if (buffer.getNumChannels() != 2) { buffer.clear(); return; }
        focus::Parameters p;
        p.bypass = forceBypass || value(0) > .5f;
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

class Editor final : public juce::AudioProcessorEditor {
public:
    explicit Editor(Processor& owner) : AudioProcessorEditor(owner), controls(owner) {
        title.setText("FreqHeads | FOCUS Dynamics", juce::dontSendNotification);
        title.setJustificationType(juce::Justification::centredLeft);
        addAndMakeVisible(title);
        match.setButtonText("Quick Match");
        match.onClick = [&owner] { owner.applyQuickMatch(); };
        addAndMakeVisible(match);
        addAndMakeVisible(controls);
        setSize(580, 560);
        setResizable(true, true);
        setResizeLimits(480, 420, 1000, 1000);
    }
    void paint(juce::Graphics& g) override { g.fillAll(juce::Colour(0xff202428)); }
    void resized() override {
        auto area = getLocalBounds().reduced(12);
        auto header = area.removeFromTop(40);
        match.setBounds(header.removeFromRight(120).reduced(0, 4));
        title.setBounds(header);
        area.removeFromTop(8);
        controls.setBounds(area);
    }
private:
    juce::Label title;
    juce::TextButton match;
    juce::GenericAudioProcessorEditor controls;
};

juce::AudioProcessorEditor* Processor::createEditor() { return new Editor(*this); }
}

juce::AudioProcessor* JUCE_CALLTYPE createPluginFilter() { return new Processor(); }
