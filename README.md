# Focus DX

**Focus DX** by **FreqHeads** helps tracks and mixes sound clearer, tighter and more present. Its spectral dynamics react to the music, controlling frequencies that become too prominent while bringing quieter details forward. Use it to tame a boomy bass, smooth harsh peaks, give drums more punch or bring a busy mix into balance.

From subtle cleanup to a firmer, more upfront sound, Focus DX combines dynamic control and tonal shaping in one MPC effect. It adds no plugin buffering latency, so it fits recording and performance as well as mixing.

[Download Focus DX 1.2.0](https://github.com/freqheads/focus-dx-mpc/releases/tag/v1.2.0) · [Install](docs/INSTALL.md) · [User guide](docs/USER_GUIDE.md) · [Documentation](docs/README.md)

![Focus DX MPC interface](docs/images/focus-dx.png)

Interface illustration rendered from the MPC skin. Native controls follow the MPC theme; this is not a device screenshot.

## When to use it

- **Drums and loops:** control uneven hits and bring out punch and texture.
- **Bass:** keep notes more consistent and rein in low-end buildup.
- **Vocals and instruments:** smooth prominent frequencies and reveal detail.
- **Mixes and groups:** settle competing elements into a clearer, more cohesive balance.

Start gently, compare at matched levels and increase the processing until it suits the track. One touchscreen page, four Q-Link groups and four starting presets keep the workflow direct.

## Get started

1. Follow the [installation guide](docs/INSTALL.md) for the current release.
2. Choose **Full Reset** and play a representative section of your track.
3. Turn the touchscreen Threshold dial clockwise for more compression. Adjust Speed to suit the movement of the sound; clockwise is slower.
4. Shape Priority or Tilt, press **Match**, and use **Bypass** to compare at a useful listening level.

The [user guide](docs/USER_GUIDE.md) explains the controls, graph, touch gestures and Q-Link assignments.

## Signal chain

```mermaid
flowchart LR
    In["Stereo input"] --> Trim["Input gain<br/>(MPC)"]
    Trim --> Dynamics["Stereo-linked spectral dynamics<br/>+ wet-level gain + Mix"]
    Dynamics --> Bypass["Bypass routing"]
    Bypass --> Protect["Peak protection"]
    Protect --> Out["Stereo output"]
    Shape["Threshold · Speed · Knee<br/>Priority · Tilt"] -.-> Dynamics
    Level["Auto Gain · Output<br/>Match updates Output"] -.-> Dynamics
```

Solid arrows carry audio; dashed arrows show controls. Auto Gain and Output set
the processed level, while Mix blends the processed band gains toward their
unprocessed settings. Match compares the post-Input signal with the pre-protection output and
makes a one-time Output adjustment. On MPC, Bypass skips Input gain; final peak
protection stays active at Mix 0% and during Bypass.

## MPC requirements

Requires MPC OS **3.10.1 or later**, with **Enable Enhancements** and **External Plugin Support** enabled. Both ARM32 and ARM64 builds are included. The current interface preview was checked on **MPC XL running OS 3.11.0.12**; that is distinct from an exact 1.2.0 release test. See [installation and hardware status](docs/INSTALL.md).

The MPC downloads use the optimized CPU profile. Actual CPU use depends on the device, audio and settings; [performance notes](docs/PERFORMANCE.md) describe the measured limits.

## License

Focus DX source is [MIT licensed](LICENSE). License notices accompany the plugin.

For source builds and contributions, see the [developer guides](docs/README.md#building-and-contributing).
