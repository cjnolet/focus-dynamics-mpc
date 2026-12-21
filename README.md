# Focus DX

**Focus DX** by **FreqHeads** is a spectral dynamics processor designed to bring punch, clarity, and definition to tracks and mixes. It uses frequency-dependent compression to control excessive energy and reveal detail, with adjustable frequency weighting to guide where the processing works hardest. Use it for subtle tonal balancing, firmer dynamic control, or a more upfront, energetic sound.

The main branch is preparing **Focus DX 1.1.0**, which is unreleased. The current download remains **Focus Dynamics 1.0.0**, under its released name.

[Download Focus Dynamics 1.0.0](https://github.com/freqheads/focus-dx-mpc/releases/tag/v1.0.0) · [Install](docs/INSTALL.md) · [User guide](docs/USER_GUIDE.md) · [Documentation](docs/README.md)

![Focus DX 1.1.0 MPC interface preview](docs/images/focus-dx.png)

Unreleased 1.1.0 interface preview with native MPC controls and illustrative spectrum/meter levels. The offline rendering approximates their appearance; the actual MPC theme may differ.

## Shape the sound

- Set Threshold, Speed and Knee for gentle control or a firmer response.
- Guide frequency weighting with Bell, Low-Shelf or High-Shelf Priority and independent Tilt.
- Use Auto Gain while adjusting compression, then press Match for a level comparison.
- Blend with Mix and set Input/Output gain using the meter handles.
- Work from one touchscreen page, four Q-Link groups and four starting presets.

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

## Measured match to Waves IDX Live

![Focus DX 1.1.0 comparison: all 648 fresh reference cases pass; 529 music outputs are byte-exact and 119 differ only by subnormal values; all 1,592 cross-format complete output hashes agree.](docs/images/idx-live-match.svg)

These development-build results use 22 short, locally copied 44.1 kHz WAV
excerpts. The native MPC library was hosted on a Mac alongside the matching
experimental VST3. [Validation](docs/VALIDATION.md) explains the fresh-reference
and replay counts, numerical limits, saved-state checks and remaining scope.

## MPC requirements

Requires MPC OS **3.10.1 or later**, with **Enable Enhancements** and **External Plugin Support** enabled. Hardware verification currently covers the released **Focus Dynamics 1.0.0** on **MPC XL running OS 3.11.0.12**. Focus DX 1.1.0 has not yet been verified on hardware.

## License

Focus DX source is [MIT licensed](LICENSE). License notices accompany the plugin.

For source builds and contributions, see the [developer guides](docs/README.md#building-and-contributing).

Developer reference: [shared runtime DSP integration](docs/RUNTIME_DSP.md).
