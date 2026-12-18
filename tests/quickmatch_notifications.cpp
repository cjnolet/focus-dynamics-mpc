#include "../mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp"
#include <array>
#include <cstring>
#include <iostream>
#include <memory>
#include <stdexcept>

// A single friend declaration gives tests lifecycle and drain access. Pending
// notifications are produced only by real process() calls, never injected.
struct FocusQuickMatchTestAccess {
    static void stopWorker(FOCUSDynamics& plugin) {
        plugin.stopMeters.store(true, std::memory_order_release);
        if (plugin.meterThread.joinable()) plugin.meterThread.join();
    }
    static void drain(FOCUSDynamics& plugin) {
        plugin.publishMatchNotifications();
    }
};

namespace {
void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}
std::string expectedId(int i) {
    const std::array<const char*, 15> first{{"output", "threshold", "auto_gain", "speed", "knee",
        "priority", "tilt", "mix", "priority_freq", "priority_type", "priority_on_off",
        "bypass", "quick_match", "out_l", "out_r"}};
    if (i < 15) return first[i];
    if (i < 199) return "ui_curve_" + std::to_string(i - 15);
    if (i == 199) return "spectrum_mode";
    if (i < 292) return "ui_in_spectrum_" + std::to_string(i - 200);
    if (i < 384) return "ui_out_spectrum_" + std::to_string(i - 292);
    return i == 384 ? "input_gain" : i == 385 ? "in_l" : "in_r";
}
struct Event { int index; float value; };
class Fixture {
public:
    Fixture(int sampleRate, bool mirror) : rate(sampleRate), reflecting(mirror) {
        auto owned = std::make_unique<FOCUSDynamics>();
        // The worker is joined while SDK host_/effect_ are still null. This
        // avoids racing their non-atomic assignment in the owned test host.
        FocusQuickMatchTestAccess::stopWorker(*owned);
        plugin = owned.get();
        effect = mpc::detail::createEffect(owned.release(), &callback);
        require(effect != nullptr, "SDK effect allocation failed");
        effect->user = this;
        effect->dispatcher(effect, effSetSampleRate, 0, 0, nullptr, float(rate));
        effect->dispatcher(effect, effSetBlockSize, 0, 128, nullptr, 0);
        effect->dispatcher(effect, effMainsChanged, 0, 1, nullptr, 0);
        plugin->set(FOCUSDynamics::Threshold, 0);
        plugin->set(FOCUSDynamics::AutoGain, 0);
        plugin->set(FOCUSDynamics::PriorityOn, 0);
        plugin->set(FOCUSDynamics::Output, -6);
    }
    ~Fixture() {
        if (effect) effect->dispatcher(effect, effClose, 0, 0, nullptr, 0);
    }
    Fixture(const Fixture&) = delete;
    Fixture& operator=(const Fixture&) = delete;

    float output() const { return effect->getParameter(effect, FOCUSDynamics::Output); }
    float trigger() const { return effect->getParameter(effect, FOCUSDynamics::QuickMatch); }
    void setOutput(float db) { setHost(FOCUSDynamics::Output, plugin->param(FOCUSDynamics::Output).toNormalised(db)); }
    void setHost(int index, float normalized) { effect->setParameter(effect, index, normalized); }
    void process(int frames = 128, bool silence = false) {
        std::array<float, 128> left{}, right{};
        require(frames > 0 && frames <= 128, "test block bounds");
        for (int i = 0; i < frames; ++i) {
            const double t = double(position + i) / rate;
            if (!silence) {
                left[i] = float(.08 * std::sin(6.283185307179586 * 997 * t));
                right[i] = float(.06 * std::sin(6.283185307179586 * 613 * t + .2));
            }
        }
        float* channels[]{left.data(), right.data()};
        processing = true;
        effect->processReplacing(effect, channels, channels, frames);
        processing = false;
        position += frames;
        for (int i = 0; i < frames; ++i)
            require(std::isfinite(left[i]) && std::isfinite(right[i]), "nonfinite audio");
        require(!audioNotification, "parameter notification from process");
    }
    void warm(bool silence = false) {
        for (int at = 0; at < rate / 2; at += 128)
            process(std::min(128, rate / 2 - at), silence);
    }
    void click(bool silence = false) {
        setHost(FOCUSDynamics::QuickMatch, 1);
        process(128, silence);
        require(trigger() == 0, "real process did not consume Quick Match");
    }
    void changedClick() {
        const float before = output();
        click();
        require(output() != before, "fixture did not create actual Output change");
    }
    void drain(unsigned outputs, unsigned resets, float expectedOutput) {
        count = 0;
        FocusQuickMatchTestAccess::drain(*plugin);
        unsigned outputCount = 0, resetCount = 0;
        for (unsigned i = 0; i < count; ++i) {
            const auto event = events[i];
            if (event.index == FOCUSDynamics::Output) {
                ++outputCount;
                require(event.value == expectedOutput, "deferred Output payload is stale");
            } else {
                require(event.index == FOCUSDynamics::QuickMatch && event.value == 0,
                        "Quick Match notification must be explicit zero");
                ++resetCount;
            }
        }
        require(outputCount == outputs && resetCount == resets, "notification counts differ");
        require(output() == expectedOutput, "host reflection overwrote latest Output");
    }
    void metadata() {
        require(plugin->numParams() == 387 && effect->numPrograms == 4, "inventory changed");
        for (int i = 0; i < 387; ++i) require(plugin->param(i).id == expectedId(i), "ordered ID changed");
        require(std::strcmp(plugin->info().vendor, "FreqHeads") == 0 && effect->uniqueID == MPC_FOURCC('F','Q','s','g')
                && effect->version == 505 && effect->initialDelay == 0, "identity or latency changed");
        const auto state = plugin->internalSaveState();
        require(state.size() == 8944 && std::memcmp(state.data(), "MPCP", 4) == 0
                && state[4] == 2 && state[5] == 0 && state[6] == 0 && state[7] == 0,
                "state format changed");
    }
    FOCUSDynamics* plugin = nullptr;
private:
    static VstIntPtr callback(AEffect* effect, VstInt32 opcode, VstInt32 index,
                             VstIntPtr, void*, float value) {
        if (opcode == audioMasterVersion) return 2400;
        if (!effect || !effect->user) return 0;
        auto& self = *static_cast<Fixture*>(effect->user);
        if (opcode == audioMasterAutomate) {
            if (self.processing) self.audioNotification = true;
            require(index == FOCUSDynamics::Output || index == FOCUSDynamics::QuickMatch,
                    "unexpected notification from focused drain");
            require(self.count < self.events.size(), "notification overflow");
            require(std::isfinite(value) && value >= 0 && value <= 1, "invalid normalized payload");
            self.events[self.count++] = {index, value};
            if (self.reflecting) effect->setParameter(effect, index, value);
            return 1;
        }
        return 0;
    }
    AEffect* effect = nullptr;
    int rate;
    bool reflecting, processing = false, audioNotification = false;
    int position = 0;
    std::array<Event, 8> events{};
    unsigned count = 0;
};

void latestOutput(int rate, bool mirror, bool restoreState) {
    Fixture f(rate, mirror);
    f.metadata();
    f.setOutput(9);
    const float b = f.output();
    auto saved = f.plugin->internalSaveState();
    f.setOutput(-6);
    f.warm();
    f.changedClick(); // A is published by actual processing, not test injection.
    require(f.output() != b, "A and B must be distinct");
    if (restoreState)
        require(f.plugin->internalLoadState(saved.data(), saved.size()), "state restore failed");
    else f.setOutput(9);
    require(f.output() == b, "newer B missing before drain");
    f.drain(1, 1, b);
    require(f.trigger() == 0, "settled reset missing");
    f.drain(0, 0, b);
}
void pendingNewClick(int rate, bool mirror) {
    Fixture f(rate, mirror);
    f.warm();
    f.changedClick();
    const float a = f.output();
    f.setHost(FOCUSDynamics::QuickMatch, 1);
    f.drain(1, 0, a);
    require(f.trigger() == 1, "old reset erased newer unconsumed click");
    f.process();
    require(f.trigger() == 0, "next process did not consume newer click");
    f.drain(f.output() != a ? 1 : 0, 1, f.output());
    f.drain(0, 0, f.output());
}
void coalescing(int rate, bool mirror) {
    Fixture f(rate, mirror);
    f.warm();
    f.changedClick();
    f.setOutput(-9);
    f.changedClick();
    f.plugin->set(FOCUSDynamics::Bypass, 1);
    const float latest = f.output();
    f.click();
    require(f.output() == latest, "bypass changed Output");
    f.drain(1, 1, latest); // Earlier changed event survives the unchanged click.
    f.drain(0, 0, latest);
}
void unchanged(int rate, bool mirror, int kind) {
    Fixture f(rate, mirror);
    if (kind == 0) f.plugin->set(FOCUSDynamics::Mix, 0);
    if (kind == 1) f.plugin->set(FOCUSDynamics::Bypass, 1);
    if (kind == 3) f.setOutput(0);
    f.warm(kind == 2);
    const float before = f.output();
    f.click(kind == 2);
    require(f.output() == before, "guard or neutral click changed Output");
    f.drain(0, 1, before);
    f.drain(0, 0, before);
}
}
int main() {
    try {
        unsigned cases = 0;
        for (int rate : {44100, 96000}) for (bool mirror : {false, true}) {
            for (bool restore : {false, true}) { latestOutput(rate, mirror, restore); ++cases; }
            pendingNewClick(rate, mirror); ++cases;
            coalescing(rate, mirror); ++cases;
            for (int guard = 0; guard < 4; ++guard) { unchanged(rate, mirror, guard); ++cases; }
        }
        require(cases == 32, "case coverage changed");
        std::cout << "Quick Match notifications: " << cases
                  << " deterministic SDK cases passed (latest Output/state, pending click, coalescing and guards)\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
