// Exact before/after output at the same callback schedule; includes automation,
// reset/tails, latency, and analyzer output. No reference-plugin claim.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <focus/dynamics.hpp>
#include <focus/peak_limiter.hpp>
#include <focus/spectrum_analyzer.hpp>
template <class T> void emit(T value) {
    if (!std::isfinite(double(value)))
        std::abort();
    std::fwrite(&value, sizeof(value), 1, stdout);
}

int main() {
    for (float rate : {8000.f, 44100.f, 48000.f, 96000.f, 192000.f})
        for (int block : {1, 37, 128, 511}) {
            focus::Dynamics dsp;
            dsp.prepare(rate);
            emit(rate);
            emit(block);
            emit(dsp.latencySamples());
            focus::SpectrumAnalyzer analyzer;
            analyzer.setSampleRate(rate);
            // Compare a common initialized-active monitor state. Spectrum now
            // starts Off and allocates only on the worker's first update;
            // startup capture before that update is deliberately unsupported.
            // The frozen pre-extraction analyzer receives this same update.
            analyzer.update();
            std::array<float, 512> l{}, r{};
            focus::Parameters p;
            p.threshold = -24;
            p.auto_gain = false;
            for (int epoch = 0; epoch < 5; ++epoch) {
                p.priority = float(epoch * 6 - 12);
                p.tilt = float(epoch * 3 - 6);
                p.priority_freq = float(100 + epoch * 1800);
                p.speed = float(2 + epoch * 19);
                p.knee = epoch % 2 ? focus::Knee::Hard : focus::Knee::Soft;
                p.bypass = epoch == 2;
                p.mix = epoch == 1 ? 47.f : 100.f;
                if (epoch == 3)
                    dsp.reset();
                for (int at = 0; at < 12000; at += block) {
                    int n = std::min(block, 12000 - at);
                    for (int j = 0; j < n; ++j) {
                        double t = (at + j) / double(rate);
                        l[j] = epoch == 4
                                   ? 0.f
                                   : float(.31 * std::sin(691.15 * t) + .11 * std::sin(6264.3 * t));
                        r[j] = epoch == 4 ? 0.f : float(.23 * std::cos(1087.4 * t));
                        if (at + j == 7)
                            l[j] += .8f;
                    }
                    const bool captured = analyzer.beginInput(l.data(), r.data(), std::size_t(n));
                    dsp.process(l.data(), r.data(), std::size_t(n), p);
                    if (captured)
                        analyzer.finishOutput(l.data(), r.data());
                    if ((at / block) % 67 == 0) {
                        analyzer.update();
                        for (float v : analyzer.inputLevels())
                            emit(v);
                        for (float v : analyzer.outputLevels())
                            emit(v);
                    }
                    for (int j = 0; j < n; ++j) {
                        emit(l[j]);
                        emit(r[j]);
                    }
                }
            }
        }
    // This archived processor remains disconnected from the Live engine.
    for (int scale : {1, 2, 4}) {
        focus::PeakLimiter limiter;
        limiter.prepare(scale);
        emit(limiter.latencySamples());
        for (int i = 0; i < 20000; ++i) {
            float l = float(3 * std::sin(i * .17)), r = float(2 * std::cos(i * .31));
            limiter.process(l, r);
            emit(l);
            emit(r);
        }
    }
}
