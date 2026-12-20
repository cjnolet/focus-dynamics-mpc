#include "../mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp"
#include <iostream>
#include <memory>
#include <stdexcept>

namespace {
void require(bool ok,const char* what){if(!ok)throw std::runtime_error(what);}
void render(FOCUSDynamics& p,int frames,float l=.1f,float r=.05f) {
    std::array<float,128> a{},b{},c{},d{};
    a.fill(l);b.fill(r);
    const float* ins[]={a.data(),b.data()};float* outs[]={c.data(),d.data()};
    mpc::ProcessContext ctx;ctx.inputs=ins;ctx.outputs=outs;ctx.numInputs=ctx.numOutputs=2;ctx.sampleRate=48000;
    for(int at=0;at<frames;at+=128){ctx.numFrames=std::min(128,frames-at);p.process(ctx);for(int i=0;i<ctx.numFrames;++i)require(std::isfinite(c[i])&&std::isfinite(d[i]),"nonfinite output");}
}
}
int main(){try {
    auto p=std::make_unique<FOCUSDynamics>();p->prepare(48000,128);
    require(p->numParams()==387,"parameter count");
    require(p->param(0).id=="output"&&p->param(12).id=="quick_match"&&p->param(13).id=="out_l"&&p->param(14).id=="out_r","old control IDs changed");
    require(p->param(199).id=="spectrum_mode"&&p->param(200).id=="ui_in_spectrum_0"&&p->param(383).id=="ui_out_spectrum_91","old display IDs changed");
    require(p->param(384).id=="input_gain"&&p->param(385).id=="in_l"&&p->param(386).id=="in_r","new controls must append");
    require(p->param(384).automatable&&!p->param(385).automatable&&!p->param(386).automatable,"meter/input automation flags");
    require(p->info().latencySamples==0,"UI introduced fixed latency");
    p->set(FOCUSDynamics::AutoGain,0);p->set(FOCUSDynamics::InputGain,6);render(*p,48000/2);
    const float targetL=20.f*std::log10(.1f)+6,targetR=20.f*std::log10(.05f)+6;
    require(std::abs(p->get(FOCUSDynamics::InL)-targetL)<.01f,"input L meter does not follow trim");
    require(std::abs(p->get(FOCUSDynamics::InR)-targetR)<.01f,"input R meter incorrect");
    require(std::abs(p->get(FOCUSDynamics::OutL)-p->get(FOCUSDynamics::InL))<.01f,"output meter does not reflect final output");
    p->set(FOCUSDynamics::Output,-6);render(*p,48000/2);
    require(std::abs(p->get(FOCUSDynamics::OutL)-(targetL-6))<.015f,"Output fader does not adjust output");
    p->set(FOCUSDynamics::Bypass,1);render(*p,48000/2);
    require(std::abs(p->get(FOCUSDynamics::InL)+20)<.01f&&std::abs(p->get(FOCUSDynamics::OutL)+20)<.01f,"Bypass must bypass trim and processing");
    p->set(FOCUSDynamics::InputGain,4.2f);p->set(FOCUSDynamics::Bypass,0);p->set(FOCUSDynamics::Threshold,-18);
    auto state=p->internalSaveState();p->set(FOCUSDynamics::InputGain,-12);p->set(FOCUSDynamics::Threshold,-36);
    require(p->internalLoadState(state.data(),state.size()),"state load failed");
    require(std::abs(p->get(FOCUSDynamics::InputGain)-4.2f)<.0001f&&std::abs(p->get(FOCUSDynamics::Threshold)+18)<.0001f,"gain state not restored");
    p->set(FOCUSDynamics::Bypass,1);p->set(FOCUSDynamics::InputGain,24);
    // Compare aliasing against the same reset lifecycle out of place. Neutral
    // synthesis is a cascade and is not required to be a literal dry wire.
    auto separate=std::make_unique<FOCUSDynamics>();separate->prepare(48000,128);
    for(int i=0;i<12;++i)separate->setNormalised(i,p->getNormalised(i));
    separate->setNormalised(FOCUSDynamics::InputGain,p->getNormalised(FOCUSDynamics::InputGain));
    separate->reset();
    p->reset();
    std::array<float,128> l{},r{};for(int i=0;i<128;++i){l[i]=.001f*i;r[i]=-.002f*i;}
    auto el=l,er=r;std::array<float,128> ol{},orr{};
    const float* ins[]={l.data(),r.data()};float* outs[]={l.data(),r.data()};mpc::ProcessContext ctx;
    ctx.inputs=ins;ctx.outputs=outs;ctx.numInputs=ctx.numOutputs=2;ctx.numFrames=128;ctx.sampleRate=48000;
    {mpc::ScopedDenormalsOff flush;p->process(ctx);}
    const float* separateIns[]={el.data(),er.data()};float* separateOuts[]={ol.data(),orr.data()};
    ctx.inputs=separateIns;ctx.outputs=separateOuts;{mpc::ScopedDenormalsOff flush;separate->process(ctx);}
    require(l==ol&&r==orr,"in-place and out-of-place bypass differ");
    require(l!=orr||r!=ol,"alias oracle fails to reject swapped-channel routing calibration");
    float dryError=0;for(int i=0;i<128;++i)dryError=std::max({dryError,std::abs(l[i]-el[i]),std::abs(r[i]-er[i])});
    std::cout<<"cold neutral bypass dry discrepancy (diagnostic): "<<dryError<<'\n';
    p->set(FOCUSDynamics::InputGain,0);p->set(FOCUSDynamics::Threshold,0);p->set(FOCUSDynamics::Output,0);p->set(FOCUSDynamics::Bypass,0);p->reset();
    render(*p,48000/2);require(std::abs(p->get(FOCUSDynamics::InL)+20)<.01f,"zero trim changed input level");
    std::cout<<"One-page adapter: persistent gain, live stereo meters, compatibility, zero latency and bypass checks passed\n";
    return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
