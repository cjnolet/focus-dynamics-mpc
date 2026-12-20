#pragma once
#include <cstdint>
#include <cstring>
namespace focus_vst3 {
// Opt in only when every public normalized binary32 request is persistent state.
// The wrapper must still return the parameter's honest current normalized value.
struct ExactNormalizedDelivery { virtual ~ExactNormalizedDelivery() = default; };
template <typename Parameter>
bool redundantUpdate(Parameter& parameter,float next) noexcept {
 const float current=parameter.getValue();
 if(dynamic_cast<const ExactNormalizedDelivery*>(&parameter)!=nullptr) {
  std::uint32_t a=0,b=0;
  static_assert(sizeof(a)==sizeof(current));
  std::memcpy(&a,&current,sizeof(a));std::memcpy(&b,&next,sizeof(b));
  return a==b;
 }
 return juce::approximatelyEqual(current,next);
}
}
