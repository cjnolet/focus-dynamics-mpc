#include "focus/spectrum_display.hpp"
#include <iostream>
#include <limits>
#include <memory>
#include <stdexcept>

namespace {
void require(bool condition,const char* message) {
    if(!condition)throw std::runtime_error(message);
}
bool close(float a,double b) {return std::abs(double(a)-b)<.00002;}
}

int main() {try {
    using Analyzer=focus::SpectrumAnalyzer;
    std::array<float,Analyzer::points> raw{};
    raw.fill(Analyzer::floorDb);
    const auto silent=focus::ui::spectrumDisplayLevels(raw);
    require(raw==silent,"silence must remain at the exact display floor");
    raw.fill(-24.f);
    const auto constant=focus::ui::spectrumDisplayLevels(raw);
    for(float db:constant)require(close(db,-24.),"constant spectrum level changed at an edge");

    raw.fill(Analyzer::floorDb);raw[46]=-6.f;
    const auto before=raw;
    const auto peak=focus::ui::spectrumDisplayLevels(raw);
    require(raw==before,"display smoothing modified raw FFT readings");
    require(close(peak[46],-6.+10.*std::log10(2./4.)),"isolated peak power level");
    require(close(peak[45],-6.+10.*std::log10(1./4.)),"neighbor power level");
    require(peak[45]==peak[47],"smoothing shifts a centered peak");
    require(peak[44]==Analyzer::floorDb && peak[48]==Analyzer::floorDb,"smoothing bandwidth grew beyond three bins");
    double sum=0.;for(float db:peak)if(db>Analyzer::floorDb)sum+=std::pow(10.,double(db)*.1);
    require(std::abs(sum-std::pow(10.,-.6))<.000001,"interior smoothing does not preserve total power");

    raw.fill(-12.f);
    const auto limited=focus::ui::spectrumDisplayLevels(raw,37);
    for(std::size_t i=0;i<limited.size();++i)
        require(i<37?close(limited[i],-12.):limited[i]==Analyzer::floorDb,
                "smoothing leaked into bins above Nyquist");
    const auto noBins=focus::ui::spectrumDisplayLevels(raw,0);
    require(noBins==silent,"empty spectrum is not silent");
    raw.fill(std::numeric_limits<float>::quiet_NaN());
    require(focus::ui::spectrumDisplayLevels(raw)==silent,"invalid monitor readings became visible");
    raw.fill(12.f);
    for(float db:focus::ui::spectrumDisplayLevels(raw))require(close(db,0.),"display ceiling clamp");

    auto analyzer=std::make_unique<Analyzer>();
    for(float rate:{8000.f,16000.f,44100.f,48000.f,96000.f,192000.f}) {
        analyzer->setSampleRate(rate);analyzer->update();
        std::size_t expected=0;
        for(int i=0;i<Analyzer::points;++i)
            if(20.f*std::pow(1000.f,float(i)/Analyzer::points)<rate*.5f)++expected;
        require(analyzer->activeDisplayPoints()==expected,"active spectrum extent differs from configured FFT bands");
    }
    std::cout<<"Spectrum display: power contour, floor, symmetry, bandwidth, raw preservation and Nyquist checks passed\n";
    return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
