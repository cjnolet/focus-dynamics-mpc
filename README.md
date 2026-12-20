# Focus DX

**Focus DX** by **FreqHeads** is a spectral dynamics processor designed to bring punch, clarity, and definition to tracks and mixes. It uses frequency-dependent compression to control excessive energy and reveal detail, with adjustable frequency weighting to guide where the processing works hardest. Use it for subtle tonal balancing, firmer dynamic control, or a more upfront, energetic sound.

The main branch is preparing **Focus DX 1.1.0**, which is unreleased. The current download remains **Focus Dynamics 1.0.0**, under its released name.

[Download Focus Dynamics 1.0.0](https://github.com/freqheads/focus-dx-mpc/releases/tag/v1.0.0) · [Install](docs/INSTALL.md) · [User guide](docs/USER_GUIDE.md) · [Documentation](docs/README.md)

![Focus DX 1.1.0 MPC interface preview](mpc-skin/previews/focus-dx.png)

Unreleased 1.1.0 interface preview, rendered offline.

## Shape the sound

- Set Threshold, Speed and Knee for gentle control or a firmer response.
- Guide frequency weighting with Bell, Low-Shelf or High-Shelf Priority and independent Tilt.
- Use Auto Gain while adjusting compression, then press Match for a level comparison.
- Blend with Mix and set Input/Output gain using the meter handles.
- Work from one touchscreen page, four Q-Link groups and four starting presets.

## Signal chain

```mermaid
flowchart LR
    I[Stereo input] --> T[Input trim on MPC]
    T --> E[Dynamic EQ synthesis]
    T -.-> A[Band analysis]
    A --> D[Weighted dynamics detectors]
    D -. gain controls .-> E
    E --> B[Bypass routing and output guard]
    T -. dry input .-> B
    B --> O[Stereo output]
```

Priority and Tilt weight the detectors; Threshold, Speed and Knee control their
response. Auto Gain, Output and Mix are incorporated into the smoothed band
gains used by the EQ synthesis. The diagram describes the current Live engine;
archived Standard-engine experiments use a different model.

## Get started

1. Follow the [installation guide](docs/INSTALL.md) for the current release.
2. Choose **Full Reset** and play a representative section of your track.
3. Turn the touchscreen Threshold dial clockwise for more compression. Adjust Speed to suit the movement of the sound; clockwise is slower.
4. Shape Priority or Tilt, press **Match**, and use **Bypass** to compare at a useful listening level.

The [user guide](docs/USER_GUIDE.md) explains the controls, graph, touch gestures and Q-Link assignments.

## MPC requirements

Requires MPC OS **3.10.1 or later**, with **Enable Enhancements** and **External Plugin Support** enabled. Hardware verification currently covers the released **Focus Dynamics 1.0.0** on **MPC XL running OS 3.11.0.12**. Focus DX 1.1.0 has not yet been verified on hardware.

## License

Focus DX source is [MIT licensed](LICENSE). License notices accompany the plugin.

## DSP experiments

Development measurements use [FreqHeads DSP Lab](https://github.com/freqheads/dsp-lab).
See [experiment setup and usage](docs/DSP_LAB.md) for the pinned installation,
existing commands, and contribution guidance. Released plugins install normally
without DSP Lab.
