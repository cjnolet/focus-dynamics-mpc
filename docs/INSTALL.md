# Install on MPC

The main branch is preparing **Focus DX 1.1.0**, which is unreleased. The current download is **FOCUS Dynamics 1.0.0**. The steps below install that released version, using its original name and folder.

For building the main branch, see the separate [build guide](BUILD.md).

## Download

Open the [1.0.0 release](https://github.com/cjnolet/focus-dynamics-mpc/releases/tag/v1.0.0) and download **`focus-dynamics-1.0.0-mpc.zip`**. This combined MPC package contains the complete plugin folder for the folder-copy installation below.

The release also offers CPU-specific archives for OpenMPC catalog installers. Follow the chosen installer's instructions when using those archives.

## Folder-copy installation

1. Use MPC OS **3.10.1 or later**. Open **Preferences → Enhancements (Beta)** and enable both **Enable Enhancements** and **External Plugin Support**.
2. Unzip the combined MPC package. Keep the complete **`FreqHeads - VST - FOCUS Dynamics`** folder together.
3. Copy that folder into **`VST2 Plugins`** at the root of your USB drive, SD card or internal drive. Create `VST2 Plugins` if needed. Move any existing copy to a backup location outside `VST2 Plugins` before replacing it.
4. Save your current project, then restart the MPC app so it rescans the plugin and interface.
5. Add **FOCUS Dynamics** as an insert effect from **External Plugins**.

The folder should be arranged like this:

```text
<drive>/VST2 Plugins/FreqHeads - VST - FOCUS Dynamics/
```

Keep the released folder name intact. The Focus DX name on the main branch does not change the 1.0.0 download or the name shown by that installed release.

## Check the installation

Play audio through the effect and check Input/Output meters, Threshold, Speed, Mix and the Priority shapes. Save a test project, reopen it and check your settings.

If the plugin is missing, check the folder placement, both enhancement switches and the MPC OS version, then restart the app. If an older interface remains after an update, try a new instance first. Save the plugin preset or note your settings before removing an existing instance, then re-add it in a test copy of the project.

To uninstall, remove the plugin's folder from `VST2 Plugins`. Projects using it need the plugin installed to reproduce its processing.

## Testing an unreleased source build

Focus DX 1.1.0 builds from the main branch use **`FreqHeads - VST - Focus DX`**. Follow the [build guide](BUILD.md) to create a source build; there is no published 1.1.0 download yet.

Before testing it, save copies of your projects and plugin presets/settings. Move the old **`FreqHeads - VST - FOCUS Dynamics`** folder to a backup location **outside `VST2 Plugins`**, and keep the original 1.0.0 download. Keep only one of the old/new plugin folders installed while testing.

Saved-project discovery across the product and folder rename has not been verified on hardware. Test with project copies. Keep the old folder and original projects available so you can restore the released setup.

## MPC Sample

The release includes Knob FX mappings for MPC Sample firmware **1.4.0 or later**. Enable **MIDI Config → Dev Enhancements (Beta) → Custom Plug-In Support** and use **SD Card Access** mode to install through the microSD card. MPC Sample uses Knob FX rather than the touchscreen page.

The three knobs control **Threshold, Speed and Tilt**. With SHIFT they control **Output, Mix and Auto Gain**. MPC Sample hardware has not been verified.

## Verified hardware

The owner verified exact **FOCUS Dynamics 1.0.0** on **MPC XL, OS 3.11.0.12**, including audio, Priority Bell/shelf extremes and saved-project recall. Focus DX 1.1.0 is still in development and has no version-specific hardware verification yet.

Continue with the [user guide](USER_GUIDE.md).

## Development measurements

[DSP Lab setup](DSP_LAB.md) covers Python tools for source checks and audio
experiments. These tools are optional for users installing a released plugin.
