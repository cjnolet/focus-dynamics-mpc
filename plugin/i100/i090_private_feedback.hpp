#pragma once
// OWNED PRIVATE_HYPOTHESIS: DirectPerformEdit is an assumption, never a fact.
// No scheduler, outputParameterChanges route, audio buffer, FIFO or DSP maths.
#ifndef FOCUS_I090_PRIVATE_HYPOTHESIS_DIRECT_PERFORM_EDIT
#define FOCUS_I090_PRIVATE_HYPOTHESIS_DIRECT_PERFORM_EDIT 0
#endif
#ifndef FOCUS_I090_DECLARE_FRESH_INTEGER_PROFILE
#define FOCUS_I090_DECLARE_FRESH_INTEGER_PROFILE 0
#endif
#include "public_frequency_egress.hpp"
#include "feedback_intent.hpp"
#include <focus/history_native.hpp>
#include <focus/control_delivery.hpp>
#include <focus/dynamics.hpp>
#include <pluginterfaces/vst/ivstparameterchanges.h>
#include <pluginterfaces/vst/ivsteditcontroller.h>
#include <array>
#include <cstdint>
#include <memory>
#include <mutex>
#include <new>

namespace i090 {
inline constexpr bool privateHypothesis = FOCUS_I090_PRIVATE_HYPOTHESIS_DIRECT_PERFORM_EDIT != 0;
inline constexpr bool declaredFreshIntegerProfile = FOCUS_I090_DECLARE_FRESH_INTEGER_PROFILE != 0;
// None of these factual qualifications is changed by a private mode.
struct Qualification {
    bool runtimeRoute=false, callbackThread=false, fractionalHistory=false;
    bool state=false, lifecycle=false, actualCoalescing=false, production=false;
};
inline constexpr Qualification qualification{};
struct InputFact {
    int parameterIndex=-1, queueOrdinal=-1, pointOrdinal=-1, offset=0;
    Steinberg::Vst::ParamID id=0;
    double originalNormalized=0.;
    float physical=0.f;
    bool selected=false;
};
struct InputBatch {
    static constexpr unsigned capacity=256, maximumQueues=64;
    std::array<InputFact,capacity> points{};
    unsigned count=0, queues=0;
    bool valid=true;
};
// Read EVERY original point before any setter/cache callback. Unknown controls,
// missing queues, malformed points and overflow disable this private path.
// JUCE consumes only each queue's final point; retain all facts nonetheless.
template<class Resolve>
InputBatch captureOriginalBatch(Steinberg::Vst::IParameterChanges* changes,
                                int frames, Resolve resolve) noexcept {
    InputBatch batch;
    if (!changes) return batch;
    const int queues=changes->getParameterCount();
    if (queues<0 || queues>int(InputBatch::maximumQueues)) {batch.valid=false;return batch;}
    batch.queues=unsigned(queues);
    for(int q=0;q<queues;++q) {
        auto* queue=changes->getParameterData(q);
        if(!queue) {batch.valid=false;continue;}
        const auto id=queue->getParameterId();
        auto* parameter=resolve(id);
        const int n=queue->getPointCount();
        if(!parameter || parameter->getParameterIndex()<0 || parameter->getParameterIndex()>=12 || n<=0) {
            batch.valid=false;continue;
        }
        for(int p=0;p<n;++p) {
            int offset=0;double normalized=0.;
            if(queue->getPoint(p,offset,normalized)!=Steinberg::kResultTrue ||
               !std::isfinite(normalized) || normalized<0. || normalized>1. ||
               offset<0 || (frames>0 ? offset>=frames : offset!=0)) {batch.valid=false;continue;}
            const float physical=parameter->convertFrom0to1(float(normalized));
            if(!std::isfinite(physical) || batch.count==InputBatch::capacity) {batch.valid=false;continue;}
            batch.points[batch.count++]={parameter->getParameterIndex(),q,p,offset,id,normalized,physical,p==n-1};
        }
    }
    return batch;
}

// Standard extension registration, adapted from I088's ownership pattern.
// The shared ref is acquired under mutex; ALL COM/user calls and destruction
// happen outside it. In particular a handler may reenter replaceUnknown().
class HandlerSlot {
    struct Ref {
        explicit Ref(Steinberg::Vst::IComponentHandler* owned) noexcept: value(owned) {}
        ~Ref(){value->release();}
        Steinberg::Vst::IComponentHandler* const value;
    };
public:
    using Borrow=std::shared_ptr<const Ref>;
    ~HandlerSlot(){clear();}
    void replaceUnknown(Steinberg::FUnknown* unknown) noexcept {
        Steinberg::Vst::IComponentHandler* queried=nullptr;
        if(unknown && unknown->queryInterface(Steinberg::Vst::IComponentHandler::iid,
                      reinterpret_cast<void**>(&queried))!=Steinberg::kResultOk) queried=nullptr;
        std::shared_ptr<const Ref> incoming;
        if(queried) {
            try {incoming=std::make_shared<Ref>(queried);}
            catch(const std::bad_alloc&) {queried->release();}
        }
        // QI and allocation failure clear stale registration, fail closed.
        {std::lock_guard<std::mutex> lock(mutex_);incoming.swap(handler_);}
    }
    Borrow borrow() const noexcept {std::lock_guard<std::mutex> lock(mutex_);return handler_;}
    void clear() noexcept {
        Borrow old;
        {std::lock_guard<std::mutex> lock(mutex_);old.swap(handler_);}
    }
    static Steinberg::Vst::IComponentHandler* get(const Borrow& value) noexcept {
        return value ? value->value : nullptr;
    }
private:
    mutable std::mutex mutex_;
    Borrow handler_;
};
// Context points to a strong wrapper-local ACTUAL SDK controller. It never
// escapes the synchronous call. Callbacks use SDK EditController set/get, hence
// the actual JUCE Param::valueNormalized cache, including playing/stopped law.
struct ActualControllerAccess {
    void* context=nullptr;
    Steinberg::Vst::ParamID frequencyId=0;
    Steinberg::tresult (*set)(void*,Steinberg::Vst::ParamID,double)=nullptr;
    double (*get)(void*,Steinberg::Vst::ParamID)=nullptr;
    explicit operator bool()const noexcept{return context && set && get;}
};
struct Delivery {
    bool privateAssumption=false, notice=false, noHandler=false, noController=false;
    bool conversionRejected=false, cacheAccepted=false, handlerAccepted=false;
    i093::Projection projection{};i093::Readback readback{};
};
inline Delivery dispatchPrivateHypothesisDirectPerformEdit(
    HandlerSlot& slot, const ActualControllerAccess& controller,
    juce::RangedAudioParameter& frequencyParameter,
    const i011::NotifyIntent& intent,const i005::FrequencyHistory& history,
    bool completeIntegerHistory) noexcept {
    Delivery result;
    if(!privateHypothesis || !declaredFreshIntegerProfile || !intent.notify) return result;
    result.privateAssumption=true;result.notice=true;
    if(!controller){result.noController=true;return result;}
    auto borrowed=slot.borrow(); // no lock survives this statement
    auto* handler=HandlerSlot::get(borrowed);
    if(!handler){result.noHandler=true;return result;}
    result.projection=i093::projectNotice(intent.sourceFrameworkRaw,history.physicalHz,
                                          frequencyParameter,{completeIntegerHistory});
    if(!result.projection.accepted){result.conversionRejected=true;return result;}
    const double normalized=double(result.projection.juceIngressNormalized);
    result.cacheAccepted=controller.set(controller.context,controller.frequencyId,normalized)==Steinberg::kResultTrue;
    result.readback=i093::observeReadback(result.projection,frequencyParameter,
                                          controller.get(controller.context,controller.frequencyId));
    if(!result.cacheAccepted) return result;
    // Explicit PRIVATE_HYPOTHESIS only. Never calls the disabled I015/I085 path.
    if(intent.touch) handler->beginEdit(controller.frequencyId);
    result.handlerAccepted=handler->performEdit(controller.frequencyId,normalized)==Steinberg::kResultOk;
    if(intent.release) handler->endEdit(controller.frequencyId);
    return result;
}

// VST3 transport adapter around the shared, format-neutral delivery model.
// Original host facts and actual controller egress stay in this thin wrapper.
class IncomingImage {
public:
    void initialise(const std::array<juce::RangedAudioParameter*,12>& parameters) noexcept {
        focus::controlDelivery::OriginalImage image;
        for(unsigned i=0;i<12;++i) {
            const float normalized=parameters[i]->getValue();
            image[i]={normalized,parameters[i]->convertFrom0to1(normalized)};
        }
        shared.initialiseFresh(image,{declaredFreshIntegerProfile});
    }
    void initialiseCanonical(const std::array<juce::RangedAudioParameter*,12>& parameters,
                             const h007::Delivery& priorityHistory) noexcept {
        focus::controlDelivery::OriginalImage image;
        for(unsigned i=0;i<12;++i) {
            const float normalized=parameters[i]->getValue();
            image[i]={normalized,parameters[i]->convertFrom0to1(normalized)};
        }
        shared.initialiseCanonical(image,{declaredFreshIntegerProfile},priorityHistory);
    }
    void capture(const InputBatch& batch) noexcept {
        focus::controlDelivery::Batch original;
        original.valid=batch.valid;
        for(unsigned n=0;n<batch.count;++n) {
            const auto& fact=batch.points[n];
            original.append({static_cast<focus::controlDelivery::Parameter>(fact.parameterIndex),
                {float(fact.originalNormalized),fact.physical},fact.selected});
        }
        shared.captureOriginal(original);
    }
    void overlayFrequency(focus::Parameters& p)const noexcept {
        p.priority_freq=shared.freezeFrequency(p.priority_freq);
    }
    bool supported()const noexcept{return shared.supported();}
    bool saw(unsigned i)const noexcept{return shared.saw(static_cast<focus::controlDelivery::Parameter>(i));}
    void makeSourceNotices() noexcept {shared.makeBandNotices();}
    using Notice=focus::controlDelivery::IncomingImage::Notice;
    unsigned noticeCount()const noexcept{return shared.noticeCount();}
    const Notice& notice(unsigned i)const noexcept{return shared.notice(i);}
private:
    focus::controlDelivery::IncomingImage shared;
};
struct Provider {
    virtual ~Provider()=default;
    virtual void i090CaptureOriginalInput(const InputBatch&)noexcept=0;
    virtual void i090FreezeCurrentDelivery()noexcept=0;
    virtual void i090DispatchPrivate(const ActualControllerAccess&)noexcept=0;
};
} // namespace i090
