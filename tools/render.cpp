#include <focus/dynamics.hpp>
#include <iostream>
#include <vector>
#include <cstdlib>
int main(int argc,char** argv) {
 if(argc!=8) return 1;
 focus::Dynamics d; d.prepare(std::atof(argv[1]));
 focus::Parameters p; p.amount=std::atof(argv[2]); p.tilt=std::atof(argv[3]); p.hard=std::atoi(argv[4]); p.inputDb=std::atof(argv[5]); p.outputDb=std::atof(argv[6]); p.mix=std::atof(argv[7]);
 float pair[2];
 while(std::cin.read(reinterpret_cast<char*>(pair),sizeof(pair))) {
 d.process(pair,pair+1,1,p);
 std::cout.write(reinterpret_cast<char*>(pair),sizeof(pair));
 }
 return std::cout?0:2;
}
