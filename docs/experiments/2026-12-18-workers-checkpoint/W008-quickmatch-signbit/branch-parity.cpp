#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>

static std::uint64_t bits(double value) {
    std::uint64_t result;
    std::memcpy(&result, &value, sizeof(result));
    return result;
}

int main(int argc, char** argv) {
    if(argc != 2) return 2;
    std::ifstream input(argv[1]);
    if(!input) return 2;
    double pd, pw, cross, m, threshold, expected;
    int hard, automatic, rows=0, unchanged=0, negativeZero=0, failures=0;
    while(input >> pd >> pw >> cross >> m >> threshold >> hard >> automatic >> expected) {
        const double dry=1.-m, A=m*m*pw, B=2.*m*dry*cross, C=(dry*dry-1.)*pd;
        const double q=-.5*(B+std::copysign(std::sqrt(B*B-4.*A*C),B));
        const double oldRoot=B>=0.?(q!=0.?C/q:0.):q/A;
        const double newRoot=!std::signbit(B)?(q!=0.?C/q:0.):q/A;
        if(B == 0. && std::signbit(B)) {
            ++negativeZero;
            if(!(oldRoot < 0. && newRoot > 0. && std::isfinite(newRoot))) ++failures;
        } else {
            ++unchanged;
            if(bits(oldRoot) != bits(newRoot)) ++failures;
        }
        ++rows;
    }
    const bool pass=rows==675 && unchanged==621 && negativeZero==54 && failures==0;
    std::cout << "{\"all_pass\":" << (pass?"true":"false")
              << ",\"rows\":" << rows << ",\"nonzero_or_positivezero_unchanged\":" << unchanged
              << ",\"negativezero_repaired\":" << negativeZero << ",\"failures\":" << failures << "}\n";
    return pass?0:2;
}
