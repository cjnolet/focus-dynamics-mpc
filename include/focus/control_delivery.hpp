#pragma once
// Format-neutral ORIGINAL-INPUT control image. This does not write parameters,
// dispatch callbacks, choose host feedback timing, or alter any DSP equation.
#include "frequency_notice.hpp"
#include "history_native.hpp"
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <type_traits>

namespace focus::controlDelivery {
enum class Parameter : std::uint8_t {
    bypass, threshold, autoGain, output, speed, knee, priority, tilt, mix,
    priorityFrequency, priorityShape, priorityEnabled, count
};
inline constexpr unsigned parameterCount=unsigned(Parameter::count);
inline constexpr std::array<const char*,parameterCount> parameterIds{{
    "bypass","threshold","auto_gain","output","speed","knee","priority","tilt",
    "mix","priority_freq","priority_type","priority_on_off"}};
struct OriginalValue {float normalized=0.f,physical=0.f;};
using OriginalImage=std::array<OriginalValue,parameterCount>;
struct ControlPoint {
    Parameter parameter=Parameter::bypass;
    OriginalValue original{};
    bool selected=true; // Last point consumed for the actual format's queue.
};
struct Batch {
    static constexpr unsigned capacity=256;
    std::array<ControlPoint,capacity> points{};
    unsigned count=0;
    bool valid=true;
    bool append(ControlPoint point) noexcept {
        if(unsigned(point.parameter)>=parameterCount ||
           !std::isfinite(point.original.normalized) ||
           point.original.normalized<0.f || point.original.normalized>1.f ||
           !std::isfinite(point.original.physical) || count==capacity) {
            valid=false;return false;
        }
        points[count++]=point;return true;
    }
};
struct FreshIntegerProfile {bool explicitlyQualified=false;};
inline bool validOriginal(Parameter parameter,OriginalValue value) noexcept {
    constexpr float lows[]={0,-48,0,-30,1,0,-18,-12,0,20,0,0};
    constexpr float highs[]={1,0,1,24,400,1,18,12,100,20000,2,1};
    const unsigned i=unsigned(parameter);
    if(i>=parameterCount || !std::isfinite(value.normalized) ||
       value.normalized<0.f || value.normalized>1.f ||
       !std::isfinite(value.physical) || value.physical<lows[i] || value.physical>highs[i])return false;
    return (i!=0&&i!=2&&i!=5&&i!=10&&i!=11)||std::floor(value.physical)==value.physical;
}

class IncomingImage {
public:
    // Quiescent new-instance initialization only. Reusing this after a state
    // restore is a DIFFERENT contract requiring a complete history restoration.
    void initialiseFresh(const OriginalImage& image,FreshIntegerProfile facts) noexcept {
        image_=image;seen_.fill(false);noticeCount_=0;
        frequency_=source::FrequencyHistory{};
        supported_=facts.explicitlyQualified;
        for(unsigned i=0;i<parameterCount;++i)
            supported_=supported_ && validOriginal(Parameter(i),image_[i]);
        if(!supported_)return;
        sourcePriority_=h007::reset(0,image_[unsigned(Parameter::priority)].normalized);
        sourceShape_=unsigned(image_[unsigned(Parameter::priorityShape)].physical);
        sourceOn_=image_[unsigned(Parameter::priorityEnabled)].physical>.5f;
    }
    // Explicit Focus load contract: recall controls/held Priority, then reset
    // NEW feedback/frequency history to those recalled controls. This is not an
    // uninterrupted private-history/vendor-state restoration promise.
    void initialiseCanonical(const OriginalImage& image,FreshIntegerProfile facts,
                             const h007::Delivery& priorityHistory) noexcept {
        initialiseFresh(image,facts);
        if(supported_) {
            frequency_=source::FrequencyHistory(image_[unsigned(Parameter::priorityFrequency)].physical);
            sourcePriority_=priorityHistory;
        }
    }
    void captureOriginal(const Batch& batch) noexcept {
        seen_.fill(false);noticeCount_=0;
        supported_=supported_ && batch.valid && batch.count<=Batch::capacity;
        if(!supported_)return;
        for(unsigned n=0;n<batch.count;++n) {
            const auto& p=batch.points[n];if(!p.selected)continue;
            const unsigned i=unsigned(p.parameter);
            if(!validOriginal(p.parameter,p.original)) {supported_=false;return;}
            image_[i]=p.original;seen_[i]=true;
        }
        const auto f=unsigned(Parameter::priorityFrequency);
        if(seen_[f] && (std::floor(image_[f].physical)!=image_[f].physical ||
                        image_[f].physical<20.f || image_[f].physical>20000.f))
            supported_=false;
    }
    // Call BEFORE makeBandNotices/format egress. A changed public cache alone
    // must not leak into the CURRENT delivery; only captureOriginal advances it.
    float freezeFrequency(float ordinaryFrequency) const noexcept {
        return supported_?image_[unsigned(Parameter::priorityFrequency)].physical:ordinaryFrequency;
    }
    bool supported()const noexcept{return supported_;}
    bool saw(Parameter p)const noexcept{return seen_[unsigned(p)];}
    const OriginalImage& originalImage()const noexcept{return image_;}
    void makeBandNotices() noexcept {
        noticeCount_=0;if(!supported_)return;
        // Preserve the owned source-dispatch prefix, not GUI setter ordering.
        constexpr Parameter prefix[]={Parameter::priority,Parameter::priorityFrequency,
                                      Parameter::priorityShape,Parameter::priorityEnabled};
        for(unsigned n=0;n<4;++n) {
            const unsigned i=unsigned(prefix[n]);if(!seen_[i])continue;
            bool entered=false;
            if(n==0) {
                const double old=sourcePriority_.held;
                h007::write(sourcePriority_,0,image_[i].normalized);
                entered=std::abs(sourcePriority_.held-old)>=1.e-10;
            }
            if(n==1) {
                frequency_.writeRaw(float(source::sourceInverse(image_[i].physical)/1000.));
                entered=frequency_.drain().callback;
            }
            if(n==2) {
                const auto next=unsigned(image_[i].physical);
                entered=next!=sourceShape_;sourceShape_=next;
            }
            if(n==3) {
                const bool next=image_[i].physical>.5f;
                entered=next!=sourceOn_;sourceOn_=next;
            }
            const auto intent=makeIntent(frequency_,
                {Trigger(n),entered,n,sourceOn_,sourceShape_},false);
            if(intent.notify)notices_[noticeCount_++]={intent,frequency_};
        }
    }
    struct Notice {NotifyIntent intent{};source::FrequencyHistory history{};};
    unsigned noticeCount()const noexcept{return noticeCount_;}
    const Notice& notice(unsigned i)const noexcept{return notices_[i];}
private:
    OriginalImage image_{};
    std::array<bool,parameterCount> seen_{};
    h007::Delivery sourcePriority_{};
    source::FrequencyHistory frequency_{};
    std::array<Notice,4> notices_{};
    unsigned noticeCount_=0,sourceShape_=0;
    bool sourceOn_=true,supported_=false;
};
static_assert(std::is_trivially_copyable<Batch>::value,"bounded input facts");
static_assert(std::is_trivially_copyable<IncomingImage>::value,"no owned heap or host handles");
} // namespace focus::controlDelivery
