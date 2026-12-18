#include <cstddef>
#include <cstdint>

namespace {
std::uint64_t readFpcr() noexcept {
#if defined(__aarch64__)
    std::uint64_t value;
    asm volatile("mrs %0, fpcr" : "=r"(value));
    return value;
#else
#error W023 requires the frozen ARM64 host FP environment.
#endif
}
void writeFpcr(std::uint64_t value) noexcept {
    asm volatile("msr fpcr, %0" : : "r"(value));
}
struct Scope {
    std::uint64_t before;
    explicit Scope(std::uint64_t* observed) : before(readFpcr()) {
        observed[0] = before;
        writeFpcr(before | (std::uint64_t(1) << 24));
        observed[1] = readFpcr();
    }
    ~Scope() { writeFpcr(before); }
};
}
extern "C" {
void w023_fz_process(void* function, void* handle, float* left, float* right,
                     std::size_t count, std::uint64_t* observed) {
    {
        Scope scope(observed);
        reinterpret_cast<void (*)(void*, float*, float*, std::size_t)>(function)(handle, left, right, count);
    }
    observed[2] = readFpcr();
}
float w023_fz_click(void* function, void* handle, std::uint64_t* observed) {
    float result;
    {
        Scope scope(observed);
        result = reinterpret_cast<float (*)(void*)>(function)(handle);
    }
    observed[2] = readFpcr();
    return result;
}
}
