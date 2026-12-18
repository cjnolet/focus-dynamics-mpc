#include <algorithm>
#include <cmath>
extern "C" float w093_q(float p) {
 p=std::clamp(std::isfinite(p)?p:0.f,-30.f,24.f);
 const float z=(p+30.f)*10.f;
 const int b=std::clamp(int(std::floor(double(z)+.5)),0,540);
 return float(-30.+.1*double(b));
}
