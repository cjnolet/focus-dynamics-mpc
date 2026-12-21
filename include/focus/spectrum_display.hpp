#pragma once
#include "spectrum_analyzer.hpp"
#include <dsp_lab/ui_spectrum.hpp>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>

namespace focus::ui {

// Focus's display recipe: three neighboring logarithmic-frequency bands,
// averaged in linear power. This runs only on the UI worker/preview. Raw FFT
// readings and the audio path do not use this visual smoothing.
inline std::array<float,SpectrumAnalyzer::points> spectrumDisplayLevels(
    const std::array<float,SpectrumAnalyzer::points>& rawDb,
    std::size_t activeBins=SpectrumAnalyzer::points) noexcept {
    constexpr std::array<double,3> weights{{1.,2.,1.}};
    std::array<double,SpectrumAnalyzer::points> power{},smoothed{};
    std::array<float,SpectrumAnalyzer::points> result{};
    result.fill(SpectrumAnalyzer::floorDb);
    activeBins=std::min(activeBins,power.size());
    for(std::size_t i=0;i<activeBins;++i) {
        const float db=rawDb[i];
        // The display floor is silence. Keep it exact so Off and silent bins
        // never acquire a faint baseline from a logarithm round trip.
        if(std::isfinite(db) && db>SpectrumAnalyzer::floorDb)
            power[i]=std::pow(10.,std::min(double(db),0.)*.1);
    }
    if(!dsp_lab::ui::smoothSpectrumNeighbors(power.data(),activeBins,
        weights.data(),1,smoothed.data(),dsp_lab::ui::SpectrumBoundary::Clamp))
        return result;
    for(std::size_t i=0;i<activeBins;++i)
        if(smoothed[i]>0.)result[i]=std::clamp(float(10.*std::log10(smoothed[i])),
                                            SpectrumAnalyzer::floorDb,0.f);
    return result;
}

} // namespace focus::ui
