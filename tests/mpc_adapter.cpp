#include "../mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp"
#include <array>
#include <iostream>

int main() {
    FOCUSDynamics adapter;
    if(adapter.numParams()!=FOCUSDynamics::Count || adapter.param(0).id!="output" || adapter.info().uniqueId!=MPC_FOURCC('F','Q','s','g')) return 1;
    std::array<float,512> inputL{},inputR{},actualL{},actualR{},expectedL{},expectedR{};
    for(float rate : {8000.f,44100.f,48000.f,96000.f,192000.f}) {
        for(int configuration=0;configuration<8;++configuration) {
            focus::Parameters p;
            p.threshold=-24;p.auto_gain=false;p.priority=6;p.tilt=3;
            if(configuration==1) p.knee=focus::Knee::Hard;
            if(configuration==2) p.auto_gain=true;
            if(configuration==3) {p.speed=400;p.priority_type=focus::PriorityType::HighShelf;}
            if(configuration==4) {p.priority_freq=120;p.priority_type=focus::PriorityType::LowShelf;}
            if(configuration==5) {p.output=-6;p.mix=35;}
            if(configuration==6) p.bypass=true;
            if(configuration==7) p.priority_on_off=false;
            adapter.prepare(rate,512);
            adapter.set(FOCUSDynamics::SpectrumMode,float(configuration%3));
            adapter.set(FOCUSDynamics::Output,p.output);adapter.set(FOCUSDynamics::Threshold,p.threshold);
            adapter.set(FOCUSDynamics::AutoGain,p.auto_gain?1:0);adapter.set(FOCUSDynamics::Speed,p.speed);
            adapter.set(FOCUSDynamics::Knee,p.knee==focus::Knee::Soft?1:0);
            adapter.set(FOCUSDynamics::Priority,p.priority);adapter.set(FOCUSDynamics::Tilt,p.tilt);
            adapter.set(FOCUSDynamics::Mix,p.mix);adapter.set(FOCUSDynamics::PriorityFreq,p.priority_freq);
            adapter.set(FOCUSDynamics::PriorityType,static_cast<float>(p.priority_type));
            adapter.set(FOCUSDynamics::PriorityOn,p.priority_on_off?1:0);adapter.set(FOCUSDynamics::Bypass,p.bypass?1:0);
            // SDK physical values round-trip through normalized float storage.
            // Gate every public mapping before comparing DSP at the values the
            // wrapper actually exposes. Keep reference/held-out waveform tests
            // on requested physical controls; this split only tests SDK wiring.
            const std::array<float,12> requested{{p.output,p.threshold,p.auto_gain?1.f:0.f,p.speed,
                p.knee==focus::Knee::Soft?1.f:0.f,p.priority,p.tilt,p.mix,p.priority_freq,
                static_cast<float>(p.priority_type),p.priority_on_off?1.f:0.f,p.bypass?1.f:0.f}};
            // Bounds are in public physical units (dB, ms, %, Hz); choices exact.
            constexpr std::array<float,12> tolerance{{3e-6f,5e-6f,0,1e-4f,0,3e-6f,2e-6f,1e-5f,1e-3f,0,0,0}};
            std::array<float,12> exposed{};
            for(std::size_t index=0;index<requested.size();++index) {
                exposed[index]=adapter.get(int(index));
                if(!std::isfinite(exposed[index]) || std::abs(exposed[index]-requested[index])>tolerance[index]) {
                    std::cerr<<"MPC physical mapping mismatch at "<<rate<<" Hz, configuration "<<configuration
                             <<", "<<adapter.param(int(index)).id<<": requested="<<requested[index]
                             <<" exposed="<<exposed[index]<<" tolerance="<<tolerance[index]<<'\n';return 2;
                }
            }
            p.output=exposed[0];p.threshold=exposed[1];p.auto_gain=exposed[2]==1;
            p.speed=exposed[3];p.knee=exposed[4]==1?focus::Knee::Soft:focus::Knee::Hard;
            p.priority=exposed[5];p.tilt=exposed[6];p.mix=exposed[7];p.priority_freq=exposed[8];
            p.priority_type=static_cast<focus::PriorityType>(int(exposed[9]));p.priority_on_off=exposed[10]==1;p.bypass=exposed[11]==1;
            focus::Dynamics core;core.prepare(rate);
            for(int block=0;block<24;++block) {
                const int frames=block%2?37:512;
                for(int i=0;i<frames;++i) {
                    inputL[i]=expectedL[i]=.4f*std::sin(float(block*512+i)*.13f);
                    inputR[i]=expectedR[i]=.3f*std::sin(float(block*512+i)*.031f);
                }
                mpc::ProcessContext ctx;
                const float* input[]={inputL.data(),inputR.data()};
                float* output[]={actualL.data(),actualR.data()};
                ctx.inputs=input;ctx.outputs=output;ctx.numInputs=ctx.numOutputs=2;ctx.numFrames=frames;ctx.sampleRate=rate;
                adapter.process(ctx);core.process(expectedL.data(),expectedR.data(),static_cast<std::size_t>(frames),p);
                for(int i=0;i<frames;++i)
                    if(actualL[i]!=expectedL[i] || actualR[i]!=expectedR[i]) {
                        std::cerr<<"MPC/core mismatch at "<<rate<<" Hz, configuration "<<configuration<<'\n';return 3;
                    }
            }
        }
    }
    std::cout<<"MPC/core parity passed: 480 physical mapping checks, bit-exact DSP at exposed values; 5 rates, 8 configurations, variable blocks\n";
}
