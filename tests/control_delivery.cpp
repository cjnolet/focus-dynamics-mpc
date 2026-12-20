#include <focus/control_delivery.hpp>
#include <focus/control_delivery_publication.hpp>
#include <focus/committed_frequency.hpp>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <initializer_list>

namespace cd=focus::controlDelivery;
namespace {
unsigned checks=0;
void check(bool ok,const char* expression,int line) {
    ++checks;
    if(!ok){std::fprintf(stderr,"control delivery line %d: %s\n",line,expression);std::abort();}
}
#define CHECK(expression) check(bool(expression),#expression,__LINE__)
cd::OriginalImage defaults() {
    return {{{0,0},{.5f,-24},{0,0},{.5f,0},{.3843109f,10},{1,1},
             {.5f,0},{.5f,0},{1,100},{.5f,1000},{0,0},{1,1}}};
}
cd::ControlPoint priority(float value,bool selected=true) {
    return {cd::Parameter::priority,{(value+18.f)/36.f,value},selected};
}
cd::ControlPoint frequency(float hz) {
    // Conversion creates an input fact, not an expected transition oracle.
    return {cd::Parameter::priorityFrequency,{float(cd::source::sourceInverse(hz)/1000.),hz},true};
}
cd::Batch batch(std::initializer_list<cd::ControlPoint> points) {
    cd::Batch result;for(const auto& p:points)CHECK(result.append(p));return result;
}
float renderControls(cd::IncomingImage& image,const cd::Batch& input) {
    image.captureOriginal(input);CHECK(image.supported());
    const float frozen=image.freezeFrequency(-1.f);image.makeBandNotices();
    CHECK(image.freezeFrequency(-1.f)==frozen); // Notices never rewrite CURRENT.
    return frozen;
}
double noticeHz(const cd::IncomingImage& image,unsigned i=0) {
    CHECK(i<image.noticeCount());
    return cd::source::sourceForward(cd::source::stateFromRaw(image.notice(i).intent.sourceFrameworkRaw));
}
void startAt(cd::IncomingImage& model,float hz) {
    auto image=defaults();image[9]=frequency(hz).original;
    model.initialiseCanonical(image,{true},h007::reset(0,.5f));CHECK(model.supported());
}

void deliveryTransitions() {
    cd::IncomingImage model;startAt(model,20.f);
    CHECK(renderControls(model,batch({priority(-9),frequency(55)}))==55.f);
    CHECK(model.noticeCount()==1&&noticeHz(model)==20.);
    CHECK(model.notice(0).intent.trigger==cd::Trigger::priority);
    CHECK(model.originalImage()[9].physical==55.f);
    // Explicit ordinary host feedback is a later input fact, never a delay.
    CHECK(renderControls(model,batch({frequency(20)}))==20.f);
    CHECK(renderControls(model,batch({frequency(62),priority(9)}))==62.f);
    CHECK(model.noticeCount()==1&&noticeHz(model)==20.);
    CHECK(renderControls(model,batch({frequency(20)}))==20.f);
    for(float old:{37.f,54.f}) {
        startAt(model,old);
        CHECK(renderControls(model,batch({frequency(62),priority(9)}))==62.f);
        CHECK(model.noticeCount()==1&&noticeHz(model)==old);
        CHECK(renderControls(model,batch({frequency(old)}))==old);
    }
    // Dispatcher prefix is P/F/shape/on even with another input-point order.
    startAt(model,37.f);
    CHECK(renderControls(model,batch({frequency(62),
        {cd::Parameter::priorityShape,{1,2},true},priority(9)}))==62.f);
    CHECK(model.noticeCount()==1&&noticeHz(model)==37.);
    CHECK(model.notice(0).intent.batchOrder==0);
    startAt(model,37.f);
    CHECK(renderControls(model,batch({
        {cd::Parameter::priorityEnabled,{0,0},true},
        {cd::Parameter::priorityShape,{1,2},true},frequency(20),priority(9)}))==20.f);
    CHECK(model.noticeCount()==4);
    for(unsigned i=0;i<4;++i) {
        CHECK(unsigned(model.notice(i).intent.trigger)==i);
        CHECK(model.notice(i).intent.batchOrder==i);
        CHECK(noticeHz(model,i)==(i?20.:37.));
    }
    startAt(model,37.f);
    CHECK(renderControls(model,batch({priority(9,false),priority(-9)}))==37.f);
    CHECK(model.originalImage()[6].physical==-9.f&&model.noticeCount()==1);
}

void canonicalRecall() {
    cd::IncomingImage model;startAt(model,20.f);
    CHECK(renderControls(model,batch({priority(9),frequency(1000)}))==1000.f);
    CHECK(model.noticeCount()==1&&noticeHz(model)==20.);
    auto recalled=defaults();recalled[6]=priority(9).original;recalled[9]=frequency(37).original;
    model.initialiseCanonical(recalled,{true},h007::reset(0,.75f));
    CHECK(renderControls(model,batch({priority(18),frequency(62)}))==62.f);
    CHECK(model.noticeCount()==1&&noticeHz(model)==37.); // Old private 1000 reset.

    // A genuine shell-suppressed H007 history straddles the 9.05-dB boundary.
    const float upper=float((9.05+18.)/36.);
    auto held=h007::reset(0,std::nextafter(upper,0.f));
    CHECK(held.held==9.&&h007::reset(0,upper).held!=held.held);
    CHECK(!h007::write(held,0,upper)&&held.held==9.);
    recalled[6]={upper,9.f};recalled[9]=frequency(37).original;
    model.initialiseCanonical(recalled,{true},held);
    CHECK(renderControls(model,batch({priority(9)}))==37.f);
    CHECK(model.noticeCount()==0); // Preserve passed held9, not fresh raw9.1.
    CHECK(renderControls(model,batch({priority(18)}))==37.f);
    CHECK(model.noticeCount()==1&&noticeHz(model)==37.);
}

void invalidInputs() {
    cd::IncomingImage model;model.initialiseFresh(defaults(),{false});
    CHECK(!model.supported()&&model.freezeFrequency(997.f)==997.f);
    cd::Batch invalid;
    CHECK(!invalid.append({cd::Parameter::count,{0,0},true})&&!invalid.valid);
    cd::Batch notFinite;
    CHECK(!notFinite.append(priority(std::numeric_limits<float>::infinity())));
    cd::Batch overflow;
    for(unsigned i=0;i<cd::Batch::capacity;++i)CHECK(overflow.append(priority(0)));
    CHECK(!overflow.append(priority(0))&&!overflow.valid);
    startAt(model,37.f);model.captureOriginal(overflow);CHECK(!model.supported());
    cd::Batch forged;forged.count=cd::Batch::capacity+1;
    startAt(model,37.f);model.captureOriginal(forged);CHECK(!model.supported());
    startAt(model,37.f);model.captureOriginal(batch({frequency(62.5f)}));CHECK(!model.supported());
    model.captureOriginal(batch({frequency(62)}));CHECK(!model.supported());
    startAt(model,37.f);CHECK(model.supported());
}

void ingressTransactions() {
    using Pub=cd::IngressPublication<2>;
    Pub pub;CHECK(pub.apply(cd::Parameter::priority,priority(0).original)==cd::PublicationResult::Uninitialized);
    CHECK(pub.resetQuiescent(defaults()));cd::IngressCursor cursor;
    CHECK(pub.apply(cd::Parameter::priority,priority(0).original)==cd::PublicationResult::Accepted);
    cd::Batch selected;CHECK(cursor.select(pub.writerSnapshot(),selected));CHECK(selected.count==1);
    CHECK(cursor.select(pub.writerSnapshot(),selected)&&selected.count==0);
    CHECK(pub.apply(cd::Parameter::priority,priority(0).original)==cd::PublicationResult::Accepted);
    CHECK(cursor.select(pub.writerSnapshot(),selected)&&selected.count==1); // Equal write survives.
    const auto lastEpoch=cursor.epoch();auto bad=pub.writerSnapshot();bad.lastWriteEpoch[6]=bad.epoch+1;
    selected=batch({frequency(997)});
    CHECK(!cursor.select(bad,selected)&&cursor.epoch()==lastEpoch&&selected.count==1);
    CHECK(selected.points[0].original.physical==997.f);

    Pub ordered;CHECK(ordered.resetQuiescent(defaults()));cd::IngressCursor orderedCursor;
    CHECK(ordered.applySelectedBatch(batch({priority(9,false),frequency(62),priority(-9)}))==cd::PublicationResult::Accepted);
    CHECK(orderedCursor.select(ordered.writerSnapshot(),selected)&&selected.count==2);
    CHECK(selected.points[0].parameter==cd::Parameter::priorityFrequency);
    CHECK(selected.points[1].parameter==cd::Parameter::priority&&selected.points[1].original.physical==-9.f);
    using Limited=cd::IngressPublication<2,4,3>;Limited limited;CHECK(limited.resetQuiescent(defaults()));
    CHECK(limited.apply(cd::Parameter::priority,priority(0).original)==cd::PublicationResult::Accepted);
    CHECK(limited.applySelectedBatch(batch({priority(9),frequency(62),priority(-9)}))==cd::PublicationResult::Exhausted);
    CHECK(limited.writerSnapshot().epoch==1&&limited.writerSnapshot().original[6].physical==0.f);
    CHECK(limited.applySelectedBatch(batch({priority(9),frequency(62)}))==cd::PublicationResult::Accepted);
    CHECK(limited.writerSnapshot().epoch==3);
    CHECK(limited.apply(cd::Parameter::priority,priority(9).original)==cd::PublicationResult::Exhausted);
    const auto old=limited.writerSnapshot();auto malformed=defaults();malformed[9].physical=0;
    CHECK(!limited.resetQuiescent(malformed));CHECK(limited.writerSnapshot().epoch==old.epoch);

    Pub parked;CHECK(parked.resetQuiescent(defaults()));Pub::Pin audio,ui,another;
    CHECK(parked.tryPin(0,audio));
    CHECK(parked.apply(cd::Parameter::priority,priority(9).original)==cd::PublicationResult::Accepted);
    CHECK(parked.tryPin(1,ui)&&!parked.tryPin(0,another)&&!parked.tryPin(2,another));
    for(unsigned i=0;i<1000;++i)
        CHECK(parked.apply(cd::Parameter::priority,priority(i&1?9.f:-9.f).original)==cd::PublicationResult::Accepted);
    CHECK(audio.value().epoch==0&&audio.value().original[6].physical==0.f);
    CHECK(ui.value().epoch==1&&ui.value().original[6].physical==9.f);
}

void frequencyAuthority() {
    using Authority=cd::CommittedFrequency<>;using Result=Authority::Result;
    Authority frequency;CHECK(frequency.initialiseQuiescent(.1f,37.));
    auto old=frequency.read(0);Authority::Record host,ignored;
    CHECK(frequency.hostWrite(.2f,62.,1,host)==Result::Written);
    CHECK(frequency.tryFeedback(old,0.f,20.,0,ignored)==Result::Conflict);
    CHECK(frequency.read(2).physicalHz==62.&&frequency.read(2).token==host.token);
    old=host;
    const auto raced=frequency.tryFeedback(old,.1f,37.,1,ignored,[&](unsigned stage) {
        CHECK(stage==0);CHECK(frequency.hostWrite(.5f,997.,2,host)==Result::Written);
    });
    CHECK(raced==Result::Conflict&&frequency.read(2).physicalHz==997.);
    old=frequency.read(0);const auto epoch=old.hostEpoch;
    CHECK(frequency.hostWrite(old.normalized,old.physicalHz,3,host)==Result::Written);
    CHECK(host.hostEpoch==epoch+1&&host.token!=old.token);
    CHECK(frequency.tryFeedback(host,.1f,37.,3,ignored)==Result::Written);
    CHECK(ignored.hostEpoch==host.hostEpoch&&ignored.origin==Authority::Origin::Feedback);
    old=frequency.read(0);
    CHECK(frequency.tryFeedback(old,-1.f,37.,3,ignored)==Result::Invalid);
    CHECK(frequency.tryFeedback(old,.1f,37.5,3,ignored)==Result::Invalid);
    CHECK(!frequency.initialiseQuiescent(.1f,37.5)&&frequency.read(2).token==old.token);

    using Small=cd::CommittedFrequency<2>;using SmallResult=Small::Result;
    Small small;CHECK(small.initialiseQuiescent(.1f,37.));Small::Record step;
    CHECK(small.hostWrite(.2f,62.,1,step)==SmallResult::Written);
    CHECK(small.tryFeedback(step,.1f,37.,1,step)==SmallResult::Written);
    CHECK(small.hostWrite(.2f,62.,2,step)==SmallResult::Written);
    const auto exhausted=small.read(0);CHECK((exhausted.token>>3)==3);
    CHECK(small.tryFeedback(exhausted,.1f,37.,2,step)==SmallResult::Exhausted);
    CHECK(small.hostWrite(.3f,120.,3,step)==SmallResult::Exhausted);
    CHECK(small.read(2).token==exhausted.token&&small.read(2).physicalHz==62.);
}
}
int main() {
    deliveryTransitions();canonicalRecall();invalidInputs();ingressTransactions();frequencyAuthority();
    std::printf("Shared control-delivery regression: %u checks passed.\n",checks);
}
