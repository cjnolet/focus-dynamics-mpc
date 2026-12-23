# Install on MPC

The current release is **Focus DX 1.2.0**. Its MPC download uses the optimized CPU profile. The older **Focus Dynamics 1.0.0** files remain available for rollback.

For building the main branch, see the separate [build guide](BUILD.md).

## Download

Open the [1.2.0 release](https://github.com/freqheads/focus-dx-mpc/releases/tag/v1.2.0) and download **`FOCUS-Dynamics-1.2.0-mpc-sdk.zip`**. This combined MPC package contains the complete plugin folder for the folder-copy installation below. The archive retains its legacy filename for catalog compatibility; the installed plugin is **Focus DX**.

The release also offers CPU-specific archives for OpenMPC catalog installers. Follow the chosen installer's instructions when using those archives.

## Folder-copy installation

1. Use MPC OS **3.10.1 or later**. Open **Preferences → Enhancements (Beta)** and enable both **Enable Enhancements** and **External Plugin Support**.
2. Unzip the combined MPC package. Keep the complete **`FreqHeads - VST - Focus DX`** folder together.
3. Copy that folder into **`VST2 Plugins`** at the root of your USB drive, SD card or internal drive. Create `VST2 Plugins` if needed. Move any existing copy to a backup location outside `VST2 Plugins` before replacing it.
4. Save your current project, then restart the MPC app so it rescans the plugin and interface.
5. Add **Focus DX** as an insert effect from **External Plugins**.

The folder should be arranged like this:

```text
<drive>/VST2 Plugins/FreqHeads - VST - Focus DX/
```

Keep the complete released folder together. The ZIP includes both ARM32 and ARM64 builds; the MPC chooses the appropriate binary.

## Check the installation

Play audio through the effect and check Input/Output meters, Threshold, Speed, Mix and the Priority shapes. Save a test project, reopen it and check your settings.

If the plugin is missing, check the folder placement, both enhancement switches and the MPC OS version, then restart the app. If an older interface remains after an update, try a new instance first. Save the plugin preset or note your settings before removing an existing instance, then re-add it in a test copy of the project.

To uninstall, remove the plugin's folder from `VST2 Plugins`. Projects using it need the plugin installed to reproduce its processing.

## Updating from Focus Dynamics or a preview

Version 1.2.0 uses **`FreqHeads - VST - Focus DX`**. Replace an earlier preview of that folder as a complete unit. For a local source build, follow the [build guide](BUILD.md).

Before testing it, save copies of your projects and plugin presets/settings. Move the old **`FreqHeads - VST - FOCUS Dynamics`** folder to a backup location **outside `VST2 Plugins`**, and keep the original 1.0.0 download. Keep only one of the old/new plugin folders installed while testing.

The catalog installer declares the old folder as retired when it carries the matching catalog ID. A hand-copied old folder may need to be moved manually. Keep only one copy of this plugin inside `VST2 Plugins`.

Saved-project discovery across the product and folder rename has not been verified on hardware. Test with project copies. Keep the old folder and original projects available so you can restore the previous setup.

## MPC Sample

The release includes Knob FX mappings for MPC Sample firmware **1.4.0 or later**. Enable **MIDI Config → Dev Enhancements (Beta) → Custom Plug-In Support** and use **SD Card Access** mode to install through the microSD card. MPC Sample uses Knob FX rather than the touchscreen page.

The three knobs control **Threshold, Speed and Tilt**. With SHIFT they control **Output, Mix and Auto Gain**. MPC Sample hardware has not been verified.

## Verified hardware

The owner accepted the latest optimized preview and UI corrections on **MPC XL, OS 3.11.0.12**. An exact **1.2.0** release-package hardware test is not recorded; this is not a claim of verification on every MPC generation or of measured device CPU usage.

The exact **Focus Dynamics 1.0.0** hardware record includes audio, Priority Bell/shelf extremes and saved-project recall. That record remains tied to 1.0.0.

Continue with the [user guide](USER_GUIDE.md).
