#include <cstddef>
// Numerical reducer only: procedural scalar powers, no FOCUS/vendor code/audio.
extern "C" double w049_ema(double state, double power, double alpha, std::size_t count) {
    for (std::size_t i=0;i<count;++i) state += alpha*(power-state);
    return state;
}
