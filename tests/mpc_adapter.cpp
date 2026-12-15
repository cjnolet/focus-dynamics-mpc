#include "../mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp"
#include <array>
#include <iostream>

int main() {
    FOCUSDynamics adapter;
    if(adapter.numParams()!=13 || adapter.param(0).id!="output" || adapter.info().uniqueId!=MPC_FOURCC('F','Q','s','g')) return 1;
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
            adapter.set(FOCUSDynamics::Output,p.output);adapter.set(FOCUSDynamics::Threshold,p.threshold);
            adapter.set(FOCUSDynamics::AutoGain,p.auto_gain?1:0);adapter.set(FOCUSDynamics::Speed,p.speed);
            adapter.set(FOCUSDynamics::Knee,p.knee==focus::Knee::Soft?1:0);
            adapter.set(FOCUSDynamics::Priority,p.priority);adapter.set(FOCUSDynamics::Tilt,p.tilt);
            adapter.set(FOCUSDynamics::Mix,p.mix);adapter.set(FOCUSDynamics::PriorityFreq,p.priority_freq);
            adapter.set(FOCUSDynamics::PriorityType,static_cast<float>(p.priority_type));
            adapter.set(FOCUSDynamics::PriorityOn,p.priority_on_off?1:0);adapter.set(FOCUSDynamics::Bypass,p.bypass?1:0);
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
                    if(std::abs(actualL[i]-expectedL[i])>1e-5f || std::abs(actualR[i]-expectedR[i])>1e-5f) {
                        std::cerr<<"MPC/core mismatch at "<<rate<<" Hz, configuration "<<configuration<<'\n';return 2;
                    }
            }
        }
    }
    std::cout<<"MPC/core parity passed: 5 rates, 8 control configurations, variable blocks\n";
}
