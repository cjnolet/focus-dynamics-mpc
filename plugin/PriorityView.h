#pragma once
#include <juce_audio_utils/juce_audio_utils.h>
#include "PriorityCoordinates.h"

namespace focus_ui {
class PriorityView final : public juce::Component, private juce::Timer {
public:
    explicit PriorityView(juce::AudioProcessorValueTreeState& parameters)
        : state(parameters), frequency(*state.getParameter("priority_freq")),
          gain(*state.getParameter("priority")) {
        setMouseCursor(juce::MouseCursor::CrosshairCursor);
        setTitle("Priority frequency and gain");
        setDescription("Drag left or right for 20 Hz to 20 kHz; up or down for +18 to -18 dB. Double-click to reset.");
        startTimerHz(30);
    }
    ~PriorityView() override { finishGesture(); }
    void paint(juce::Graphics& g) override {
        const auto area = plotBounds();
        g.setColour(juce::Colour(0xff15191e));
        g.fillRoundedRectangle(getLocalBounds().toFloat(), 8.f);
        g.setColour(juce::Colour(0xffd5d9e0));
        g.setFont(13.f);
        g.drawText("PRIORITY  |  Drag frequency / boost or attenuation", 12, 4, getWidth()-24, 24, juce::Justification::centredLeft);
        const bool active = get("priority_on_off") > .5f;
        for(float db : {-18.f, -12.f, -6.f, 0.f, 6.f, 12.f, 18.f}) {
            const auto y = area.getY() + area.getHeight() * gainPosition(db);
            g.setColour(juce::Colour(db == 0.f ? 0xff69707b : 0xff303741));
            g.drawHorizontalLine(juce::roundToInt(y), area.getX(), area.getRight());
            g.setColour(juce::Colour(0xffaeb5bf));
            g.drawText((db > 0 ? "+" : "") + juce::String(db, 0), 0, juce::roundToInt(y)-8, 36, 16, juce::Justification::centredRight);
        }
        for(float hz : {20.f, 50.f, 100.f, 200.f, 500.f, 1000.f, 2000.f, 5000.f, 10000.f, 20000.f}) {
            const auto x = area.getX() + area.getWidth() * frequencyPosition(hz);
            g.setColour(juce::Colour(0xff303741));
            g.drawVerticalLine(juce::roundToInt(x), area.getY(), area.getBottom());
            g.setColour(juce::Colour(0xffaeb5bf));
            g.drawText(hz >= 1000 ? juce::String(hz/1000, 0)+"k" : juce::String(hz, 0),
                       juce::roundToInt(x)-22, juce::roundToInt(area.getBottom())+4, 44, 20, juce::Justification::centred);
        }
        const float hz = get("priority_freq"), db = get("priority"), tilt = get("tilt");
        const auto colour = juce::Colour(active ? 0xffb88aff : 0xff777e89);
        juce::Path curve;
        for(int i=0;i<=256;++i) {
            const float u = float(i)/256.f, octaves = std::log2(frequencyAt(u)/hz);
            float weight = std::exp(-.5f*octaves*octaves);
            const int type = juce::roundToInt(get("priority_type"));
            if(type==1) weight=1.f/(1.f+std::exp(2.f*octaves));
            if(type==2) weight=1.f/(1.f+std::exp(-2.f*octaves));
            const float value = active ? db*weight + tilt*std::clamp(octaves/5.f,-1.f,1.f) : 0.f;
            const float x = area.getX()+u*area.getWidth();
            const float y = area.getY()+gainPosition(value)*area.getHeight();
            if(i==0) curve.startNewSubPath(x,y); else curve.lineTo(x,y);
        }
        g.setColour(colour);
        g.strokePath(curve, juce::PathStrokeType(2.f));
        const juce::Point<float> handle(area.getX()+frequencyPosition(hz)*area.getWidth(),
                                        area.getY()+gainPosition(db)*area.getHeight());
        g.setColour(colour.withAlpha(.15f));g.fillEllipse(handle.x-14,handle.y-14,28,28);
        g.setColour(colour);g.fillEllipse(handle.x-6,handle.y-6,12,12);
        g.setColour(juce::Colour(0xfff1ebff));g.drawEllipse(handle.x-6,handle.y-6,12,12,1.5f);
        g.setColour(juce::Colour(0xffd5d9e0));
        const auto readout = juce::String(hz,0)+" Hz   "+(db>0?"+":"")+juce::String(db,1)+" dB"+(active?"":"   |   Priority off");
        g.drawText(readout, 40, getHeight()-24, getWidth()-56, 20, juce::Justification::centredRight);
    }
    void mouseDown(const juce::MouseEvent& e) override {
        if(!e.mods.isLeftButtonDown() || !plotBounds().expanded(10.f).contains(e.position)) return;
        frequency.beginChangeGesture();gain.beginChangeGesture();dragging=true;setPosition(e.position);
    }
    void mouseDrag(const juce::MouseEvent& e) override { if(dragging) setPosition(e.position); }
    void mouseUp(const juce::MouseEvent&) override { finishGesture(); }
    void visibilityChanged() override { if(!isShowing()) finishGesture(); }
    void mouseDoubleClick(const juce::MouseEvent&) override {
        finishGesture();
        frequency.beginChangeGesture();gain.beginChangeGesture();
        frequency.setValueNotifyingHost(frequency.convertTo0to1(1000.f));
        gain.setValueNotifyingHost(gain.convertTo0to1(0.f));
        frequency.endChangeGesture();gain.endChangeGesture();repaint();
    }
private:
    float get(const char* id) const { return state.getRawParameterValue(id)->load(); }
    juce::Rectangle<float> plotBounds() const { return {44.f,38.f,std::max(1.f,float(getWidth())-64.f),std::max(1.f,float(getHeight())-98.f)}; }
    void timerCallback() override { repaint(); }
    void setPosition(juce::Point<float> position) {
        const auto area=plotBounds();
        frequency.setValueNotifyingHost(frequency.convertTo0to1(frequencyAt((position.x-area.getX())/area.getWidth())));
        gain.setValueNotifyingHost(gain.convertTo0to1(gainAt((position.y-area.getY())/area.getHeight())));
        repaint();
    }
    void finishGesture() { if(dragging) {frequency.endChangeGesture();gain.endChangeGesture();dragging=false;} }
    juce::AudioProcessorValueTreeState& state;
    juce::RangedAudioParameter& frequency;
    juce::RangedAudioParameter& gain;
    bool dragging=false;
};
}
