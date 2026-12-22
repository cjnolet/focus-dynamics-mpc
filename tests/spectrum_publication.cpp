#include "../mpc/plugins/Focus DX/src/FocusDynamics.cpp"
#include <iostream>
#include <memory>
#include <stdexcept>

namespace {
void require(bool condition,const char* message) {
    if(!condition)throw std::runtime_error(message);
}
}

// Exercise the actual production publisher after joining its sole worker.
struct FocusQuickMatchTestAccess {
    static void stop(FocusDynamics& p) {
        p.stopMeters.store(true,std::memory_order_release);
        if(p.meterThread.joinable())p.meterThread.join();
    }
    static void publish(FocusDynamics& p) {p.publishSpectra();}
    static std::size_t bytes(FocusDynamics& p) {return p.spectrum.allocatedBytes();}
    static std::uint64_t allocations(FocusDynamics& p) {return p.spectrum.allocationCount();}
    static std::uint64_t releases(FocusDynamics& p) {return p.spectrum.releaseCount();}
    static std::uint64_t fftCount(FocusDynamics& p) {return p.spectrum.fftCount();}
    static std::uint64_t capturedFrames(FocusDynamics& p) {return p.spectrum.capturedFrames();}
    static auto expectedInput(FocusDynamics& p) {
        return focus::ui::spectrumDisplayLevels(p.spectrum.inputLevels(),p.spectrum.activeDisplayPoints());
    }
    static auto expectedOutput(FocusDynamics& p) {
        return focus::ui::spectrumDisplayLevels(p.spectrum.outputLevels(),p.spectrum.activeDisplayPoints());
    }
};

int main() {try {
    std::size_t compared=0;
    for(float rate:{8000.f,48000.f,96000.f}) {
        auto live=std::make_unique<FocusDynamics>(),off=std::make_unique<FocusDynamics>();
        auto volumeOnly=std::make_unique<FocusDynamics>();
        FocusQuickMatchTestAccess::stop(*live);FocusQuickMatchTestAccess::stop(*off);
        FocusQuickMatchTestAccess::stop(*volumeOnly);
        live->prepare(rate,512);off->prepare(rate,512);
        volumeOnly->prepare(rate,512);
        FocusQuickMatchTestAccess::publish(*off);
        require(FocusQuickMatchTestAccess::bytes(*off)==0 &&
                FocusQuickMatchTestAccess::allocations(*off)==0,"native default Off allocated spectrum buffers");
        for(auto* p:{live.get(),off.get()}) {
            p->set(FocusDynamics::Threshold,-20);p->set(FocusDynamics::Priority,8);
            p->set(FocusDynamics::Tilt,4);p->set(FocusDynamics::AutoGain,0);
        }
        live->set(FocusDynamics::SpectrumMode,1);
        FocusQuickMatchTestAccess::publish(*live);
        const auto firstGeneration=FocusQuickMatchTestAccess::allocations(*live);
        require(FocusQuickMatchTestAccess::bytes(*live)==focus::SpectrumAnalyzer::bufferBytes() &&
                firstGeneration==1,"native Live did not allocate spectrum buffers once");
        // Actual native negative calibration: a settled global output change
        // must not qualify as evidence of frequency-selective processing.
        volumeOnly->set(FocusDynamics::Threshold,0);
        volumeOnly->set(FocusDynamics::AutoGain,0);
        volumeOnly->set(FocusDynamics::Output,-3);
        volumeOnly->set(FocusDynamics::SpectrumMode,1);
        FocusQuickMatchTestAccess::publish(*volumeOnly);
        std::array<float,512> l{},r{},liveL{},liveR{},offL{},offR{},volumeL{},volumeR{};
        const int pattern[]{37,512,128,511};std::size_t position=0;
        auto render=[&](int frames,bool silent=false) {
            for(int i=0;i<frames;++i) {
                const double t=double(position+i)/rate;
                l[i]=silent?0.f:float(.34*std::sin(6283.185307179586*t)+.09*std::sin(1105.840614063607*t));
                r[i]=silent?0.f:float(-.27*std::sin(6283.185307179586*t)+.1*std::cos(19854.865569444293*t));
            }
            const float* inputs[]{l.data(),r.data()};
            for(int pass=0;pass<3;++pass) {
                float* outputs[]{pass==0?liveL.data():pass==1?offL.data():volumeL.data(),
                                 pass==0?liveR.data():pass==1?offR.data():volumeR.data()};
                mpc::ProcessContext context;context.inputs=inputs;context.outputs=outputs;
                context.numInputs=context.numOutputs=2;context.numFrames=frames;context.sampleRate=rate;
                auto* processor=pass==0?live.get():pass==1?off.get():volumeOnly.get();
                mpc::ScopedDenormalsOff flush;processor->process(context);
            }
            for(int i=0;i<frames;++i)require(liveL[i]==offL[i] && liveR[i]==offR[i],"spectrum mode changed audio samples");
            compared+=std::size_t(frames)*2;position+=std::size_t(frames);
        };
        for(int block=0;block<64;++block) {
            render(pattern[block%4]);
            if(block%4==3) {
                FocusQuickMatchTestAccess::publish(*live);
                FocusQuickMatchTestAccess::publish(*volumeOnly);
            }
        }
        const auto in=FocusQuickMatchTestAccess::expectedInput(*live);
        const auto out=FocusQuickMatchTestAccess::expectedOutput(*live);
        bool visible=false,different=false;
        for(int i=0;i<focus::SpectrumAnalyzer::points;++i) {
            require(std::abs(live->get(FocusDynamics::InputSpectrumStart+i)-in[i])<=.50002f,"input trace not smoothed by actual publisher");
            require(std::abs(live->get(FocusDynamics::OutputSpectrumStart+i)-out[i])<=.50002f,"output trace not smoothed by actual publisher");
            visible=visible||in[i]>-60;different=different||std::abs(in[i]-out[i])>1;
        }
        require(visible && different,"spectrum wiring oracle did not exercise distinct non-silent traces");
        const auto volumeInput=FocusQuickMatchTestAccess::expectedInput(*volumeOnly);
        const auto volumeOutput=FocusQuickMatchTestAccess::expectedOutput(*volumeOnly);
        require(volumeInput==in,"volume-only calibration did not capture the same input");
        // Select bins from input energy only. Never discard a difficult output
        // bin. Spread is unchanged by a global offset; no audio gain is fitted.
        const auto gainSpread=[&](const auto& output) {
            float low=1e9f,high=-1e9f;int occupied=0;
            for(int i=0;i<focus::SpectrumAnalyzer::points;++i)if(in[i]>-55.f) {
                const float gain=output[i]-in[i];
                low=std::min(low,gain);high=std::max(high,gain);++occupied;
            }
            require(occupied>=3,"frequency-selectivity fixture has too few occupied input bins");
            return high-low;
        };
        const float flatSpread=gainSpread(volumeOutput),processedSpread=gainSpread(out);
        require(flatSpread<.02f,"global-gain calibration unexpectedly changes the spectrum shape");
        require(processedSpread>.5f,"processed-output spectrum is only a global volume change");
        std::cout<<"Spectrum shape at "<<rate<<" Hz: processed "<<processedSpread
                 <<" dB, volume-only "<<flatSpread<<" dB\n";
        std::array<float,184> held{};
        for(int i=0;i<184;++i)held[i]=live->get(FocusDynamics::InputSpectrumStart+i);
        const auto fftBeforeFreeze=FocusQuickMatchTestAccess::fftCount(*live);
        const auto capturedBeforeFreeze=FocusQuickMatchTestAccess::capturedFrames(*live);
        require(fftBeforeFreeze>0,"Live fixture never executed an FFT");
        live->set(FocusDynamics::SpectrumMode,2);FocusQuickMatchTestAccess::publish(*live);
        for(int block=0;block<8;++block){render(pattern[block%4]);FocusQuickMatchTestAccess::publish(*live);}
        for(int i=0;i<184;++i)require(live->get(FocusDynamics::InputSpectrumStart+i)==held[i],"Freeze altered a published trace");
        require(FocusQuickMatchTestAccess::fftCount(*live)==fftBeforeFreeze &&
                FocusQuickMatchTestAccess::capturedFrames(*live)==capturedBeforeFreeze,
                "Freeze executed FFT work or copied new audio");
        require(FocusQuickMatchTestAccess::bytes(*live)==focus::SpectrumAnalyzer::bufferBytes() &&
                FocusQuickMatchTestAccess::allocations(*live)==firstGeneration &&
                FocusQuickMatchTestAccess::releases(*live)==0,"native Freeze did not retain its buffers");
        live->set(FocusDynamics::SpectrumMode,0);FocusQuickMatchTestAccess::publish(*live);
        for(int i=0;i<184;++i)require(live->get(FocusDynamics::InputSpectrumStart+i)==-72.f,"Off did not clear an exact display floor");
        require(FocusQuickMatchTestAccess::bytes(*live)==0 &&
                FocusQuickMatchTestAccess::releases(*live)==firstGeneration,"native Off did not reclaim spectrum buffers");
        for(int block=0;block<4;++block){render(pattern[block%4]);FocusQuickMatchTestAccess::publish(*live);}
        require(FocusQuickMatchTestAccess::bytes(*live)==0 &&
                FocusQuickMatchTestAccess::allocations(*live)==firstGeneration,"native Off reallocated spectrum buffers");
        require(FocusQuickMatchTestAccess::fftCount(*live)==fftBeforeFreeze &&
                FocusQuickMatchTestAccess::capturedFrames(*live)==capturedBeforeFreeze,
                "Off executed FFT work or copied new audio");
        live->set(FocusDynamics::SpectrumMode,1);FocusQuickMatchTestAccess::publish(*live);
        require(FocusQuickMatchTestAccess::bytes(*live)==focus::SpectrumAnalyzer::bufferBytes() &&
                FocusQuickMatchTestAccess::allocations(*live)==firstGeneration+1,"native Off/Live did not create fresh buffers");
        for(int i=0;i<184;++i)require(live->get(FocusDynamics::InputSpectrumStart+i)==-72.f,"native Off/Live restored stale spectral history");
        // A fresh 96 kHz generation needs 8,192 samples before its first FFT.
        for(int block=0;block<64;++block){render(pattern[block%4]);FocusQuickMatchTestAccess::publish(*live);}
        bool fresh=false;
        for(int i=0;i<184;++i)fresh=fresh||live->get(FocusDynamics::InputSpectrumStart+i)>-60.f;
        require(fresh,"native Off/Live did not resume spectral analysis");
        require(FocusQuickMatchTestAccess::fftCount(*live)>fftBeforeFreeze &&
                FocusQuickMatchTestAccess::capturedFrames(*live)>capturedBeforeFreeze,
                "Live did not resume actual FFT and capture work");
        int silentFrames=0;
        for(int block=0;silentFrames<int(5*rate);++block) {
            const int frames=pattern[block%4];render(frames,true);silentFrames+=frames;
            FocusQuickMatchTestAccess::publish(*live);
        }
        for(int i=0;i<184;++i)
            require(live->get(FocusDynamics::InputSpectrumStart+i)==-72.f,
                    "Live retained a faint spectrum bar after five seconds of silence");
        live->set(FocusDynamics::SpectrumMode,0);FocusQuickMatchTestAccess::publish(*live);
        require(FocusQuickMatchTestAccess::bytes(*live)==0 &&
                FocusQuickMatchTestAccess::releases(*live)==firstGeneration+1,"native second Off did not reclaim fresh buffers");
        require(FocusQuickMatchTestAccess::bytes(*off)==0 &&
                FocusQuickMatchTestAccess::allocations(*off)==0,"native never-enabled spectrum allocated during audio");
        require(FocusQuickMatchTestAccess::fftCount(*off)==0 &&
                FocusQuickMatchTestAccess::capturedFrames(*off)==0,
                "Never-enabled Off analyzer executed FFT or capture work");
        require(live->numParams()==387 && live->info().latencySamples==0,"display change altered identity or latency");
    }
    std::cout<<"Native spectrum: both smoothed traces, Freeze/Off and "<<compared<<" bit-exact audio samples passed\n";
    return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
