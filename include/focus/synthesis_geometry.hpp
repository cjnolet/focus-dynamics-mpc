#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>

// Original analytic synthesis profiles: exact N grid and standard Kaiser(N,3).
// Shared profile validated on new signals after fitting disclosed observations.
// Contains no measured taps or reference samples. Shape remains approximate.
namespace focus::detail {
class SynthesisGeometry {
public:
    static constexpr std::size_t bands = 18;
    static constexpr std::size_t denseMultiplier = 1;
    static constexpr double anchorBand9Hz = 802.6752321584006;
    static constexpr double spacingOctaves = 0.5756409933408964;
    static constexpr double sinhWidth = 0.2443307242587091;
    static constexpr double profilePower = 4.0;
    static constexpr double denominatorExponent = 1.660564354626398;
    static constexpr double kaiserBeta = 3.0;

    SynthesisGeometry() noexcept {
        for (std::size_t b = 0; b < bands; ++b)
            centers_[b] = anchorBand9Hz *
                std::pow(2.0, (double(b) - 9.0) * spacingOctaves);
    }

    const std::array<double, bands>& centersHz() const noexcept { return centers_; }

    // PREPARATION ONLY. Call for bins k=0..M/2 inclusive, M=N.
    // Mirror the real weights to construct a real length-M inverse FFT.
    std::array<double, bands> normalizedWeightsForBin(
        std::size_t k, double sampleRate, std::size_t denseSize) const noexcept {
        const double actualHz = double(k) * sampleRate / double(denseSize);
        const double f = std::max(double(k), 0.00001) * sampleRate / double(denseSize);
        std::array<double, bands> q{};
        double sum = 0.0;
        for (std::size_t b = 0; b < bands; ++b) {
            const double ratio = f / centers_[b];
            const double x = (ratio - 1.0 / ratio) / (2.0 * sinhWidth);
            const double x2 = x * x;
            double h = std::exp(-denominatorExponent * std::log1p(x2 * x2));
            if ((b == 0 && actualHz < centers_[0]) ||
                (b + 1 == bands && actualHz > centers_[b])) h = 1.0;
            q[b] = h;
            sum += h;
        }
        for (auto& value : q) value /= sum;
        return q;
    }

    // PREPARATION ONLY. From the unit-normalized length-M inverse FFT,
    // retain h[lag mod M] for lag=-N/2+1..+N/2 and multiply by this window.
    // The N-tap output is ordered by increasing physical lag.
    // No additional normalization, taper, shift, or gain fit is permitted.
    static double cropWindowForLag(int lag, int physicalSize) noexcept {
        const double x = (2.0 * double(lag) - 1.0) / double(physicalSize - 1);
        return besselI0(kaiserBeta * std::sqrt(std::max(0.0, 1.0 - x * x))) /
               besselI0(kaiserBeta);
    }

private:
    static double besselI0(double x) noexcept {
        const double y = 0.25 * x * x;
        double sum = 1.0, term = 1.0;
        for (int k = 1; k <= 32; ++k) {
            term *= y / double(k * k);
            sum += term;
            if (term <= 1.0e-17 * sum) break;
        }
        return sum;
    }
    std::array<double, bands> centers_{};
};
}
