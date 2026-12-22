#pragma once
// Diagnostic-only Focus labels/boundaries. All clocks, transport, statistics
// and file-report mechanisms are supplied by pinned DSP Lab.
#include <dsp_lab/runtime_profile.hpp>
#include "dynamics.hpp"
#include "spectrum_analyzer.hpp"
#ifndef FOCUS_CPU_PROFILE_TAG
#define FOCUS_CPU_PROFILE_TAG "custom"
#endif
namespace focus {
class CpuProfile {
public:
    using Profiler=dsp_lab::profile::Session<28,13,1024>;
    using AudioScope=Profiler::AudioScope;
    using WorkerScope=Profiler::WorkerScope;
    using Values=Profiler::Values;
    AudioScope audio(std::uint32_t frames,std::uint32_t rate) noexcept {return profiler.audio(frames,rate);}
    WorkerScope worker(unsigned mode) noexcept {return profiler.worker(dsp_lab::profile::Role::uiWorker,24+std::min(mode,2u));}
    WorkerScope analyzer(unsigned mode) noexcept {return profiler.worker(dsp_lab::profile::Role::analyzerUpdate,24+std::min(mode,2u));}
    void context(AudioScope& scope,const Parameters& p,double outputTarget,double inputGain,unsigned mode,bool silent) noexcept {
        const Values values{{p.threshold,p.speed,p.priority,p.tilt,p.mix,p.priority_freq,p.output,outputTarget,inputGain,
            double(int(p.knee)),double(int(p.priority_type)),p.priority_on_off?1.:0.,p.auto_gain?1.:0.}};
        const bool changed=!known||values!=previous||p.bypass!=previousBypass;
        previous=values;previousBypass=p.bypass;known=true;
        const unsigned id=std::min(mode,2u)+(p.bypass?3u:0u)+(silent?6u:0u)+(changed?12u:0u);
        scope.context(id,values);
    }
    void startWorker(const std::string& directory) noexcept {
        try{
            Profiler::Config config;config.directory=directory;config.buildTag=FOCUS_CPU_PROFILE_TAG;
            config.settingNames={{"threshold_db","speed_ms","priority_db","tilt_db","mix_percent","priority_hz",
                "output_requested_db","output_target_db","input_gain_db","knee","priority_type","priority_enabled","auto_gain"}};
            config.counterNames={{"fft_transforms","captured_frames","dropped_capture_blocks"}};
            constexpr const char* modes[]{"Off","Live","Freeze"};
            for(unsigned changed=0;changed<2;++changed)for(unsigned silent=0;silent<2;++silent)
                for(unsigned bypass=0;bypass<2;++bypass)for(unsigned mode=0;mode<3;++mode){
                    const unsigned id=mode+bypass*3+silent*6+changed*12;
                    config.contextNames[id]=std::string("Spectrum=")+modes[mode]+", Bypass="+(bypass?"On":"Off")+
                        ", Input="+(silent?"zero":"nonzero")+", Delivered controls="+(changed?"changed":"steady");
                }
            config.contextNames[24]="Spectrum=Off; worker";
            config.contextNames[25]="Spectrum=Live; worker";
            config.contextNames[26]="Spectrum=Freeze; worker";
            config.contextNames[27]="Profiler service and file reporting";config.serviceContext=27;
            profiler.configure(std::move(config));
        }catch(...){/* Measurement IO/configuration failure must not stop audio. */}
    }
    void service(const SpectrumAnalyzer& spectrum,bool final=false) noexcept {
        profiler.externalCounter(0,spectrum.fftCount());profiler.externalCounter(1,spectrum.capturedFrames());
        profiler.externalCounter(2,spectrum.droppedBlocks());profiler.service(final);
    }
    // Worker or quiescent test owner only; never read mutable statistics on audio.
    const Profiler& measurements() const noexcept {return profiler;}
private:
    Profiler profiler;
    Values previous{};bool previousBypass=false,known=false; // audio owner only
};
}
