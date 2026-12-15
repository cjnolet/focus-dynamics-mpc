#include <focus/dynamics.hpp>
#include <iostream>
#include <array>
#include <string>
#include <stdexcept>

int main(int argc,char** argv) {
 try {
  focus::Parameters p;
  focus::Calibration calibration;
  float sampleRate=48000.f;
  auto boolean=[](const std::string& v) {
   if(v=="true" || v=="1") return true;
   if(v=="false" || v=="0") return false;
   throw std::invalid_argument("Expected true or false");
  };
  auto number=[](const std::string& v) {
   std::size_t end; float f=std::stof(v,&end);
   if(end!=v.size() || !std::isfinite(f)) throw std::invalid_argument("Invalid finite number: "+v);
   return f;
  };
  if((argc-1)%2) throw std::invalid_argument("Expected --parameter value pairs");
  for(int i=1;i<argc;i+=2) {
   std::string key=argv[i],value=argv[i+1];
   if(key=="--sample-rate") sampleRate=number(value);
   else if(key=="--bypass") p.bypass=boolean(value);
   else if(key=="--threshold") p.threshold=number(value);
   else if(key=="--auto_gain") {
    if(value=="Auto ") p.auto_gain=true;
    else if(value=="Manual ") p.auto_gain=false;
    else throw std::invalid_argument("Expected IDX auto_gain enum");
   }
   else if(key=="--output") p.output=number(value);
   else if(key=="--speed") p.speed=number(value);
   else if(key=="--knee") {
    if(value=="Soft ") p.knee=focus::Knee::Soft;
    else if(value=="Hard ") p.knee=focus::Knee::Hard;
    else throw std::invalid_argument("Expected IDX knee enum");
   }
   else if(key=="--priority") p.priority=number(value);
   else if(key=="--tilt") p.tilt=number(value);
   else if(key=="--mix") p.mix=number(value);
   else if(key=="--priority_freq") p.priority_freq=number(value);
   else if(key=="--priority_type") {
    if(value=="Bell ") p.priority_type=focus::PriorityType::Bell;
    else if(value=="Lo-Shelf ") p.priority_type=focus::PriorityType::LowShelf;
    else if(value=="Hi-Shelf ") p.priority_type=focus::PriorityType::HighShelf;
    else throw std::invalid_argument("Expected IDX priority_type enum");
   }
   else if(key=="--priority_on_off") {
    if(value=="On ") p.priority_on_off=true;
    else if(value=="Off ") p.priority_on_off=false;
    else throw std::invalid_argument("Expected IDX priority_on_off enum");
   }
   else if(key=="--calibration-ratio") calibration.ratio=number(value);
   else if(key=="--calibration-threshold-offset") calibration.threshold_offset=number(value);
   else if(key=="--calibration-release-multiplier") calibration.release_multiplier=number(value);
   else if(key=="--calibration-knee-width") calibration.knee_width=number(value);
   else throw std::invalid_argument("Unknown parameter: "+key);
  }
  std::ios::sync_with_stdio(false);
  std::cin.tie(nullptr);
  focus::Dynamics d; d.prepare(sampleRate); d.setCalibration(calibration);
  constexpr std::size_t blockSize=512;
  std::array<float,blockSize*2> interleaved{};
  std::array<float,blockSize> left{},right{};
  std::size_t discard=static_cast<std::size_t>(d.latencySamples());
  auto emit=[&](std::size_t frames) {
   const auto skip=std::min(discard,frames);discard-=skip;
   for(std::size_t i=skip;i<frames;++i) {interleaved[2*(i-skip)]=left[i];interleaved[2*(i-skip)+1]=right[i];}
   std::cout.write(reinterpret_cast<char*>(interleaved.data()),static_cast<std::streamsize>((frames-skip)*2*sizeof(float)));
  };
  while(std::cin) {
   std::cin.read(reinterpret_cast<char*>(interleaved.data()),sizeof(interleaved));
   const auto bytes=std::cin.gcount();
   if(bytes % (2*sizeof(float))) throw std::invalid_argument("Incomplete stereo float32 frame");
   const auto frames=static_cast<std::size_t>(bytes)/(2*sizeof(float));
   for(std::size_t i=0;i<frames;++i) {left[i]=interleaved[2*i];right[i]=interleaved[2*i+1];}
   d.process(left.data(),right.data(),frames,p);
   emit(frames);
  }
  for(std::size_t remaining=static_cast<std::size_t>(d.latencySamples());remaining;) {
   const auto frames=std::min(remaining,blockSize);left.fill(0.f);right.fill(0.f);
   d.process(left.data(),right.data(),frames,p);emit(frames);remaining-=frames;
  }
  return std::cout && std::cin.eof()?0:2;
 } catch(const std::exception& e) {
  std::cerr<<e.what()<<'\n'; return 1;
 }
}
