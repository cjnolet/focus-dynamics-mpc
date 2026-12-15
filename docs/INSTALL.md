# Installation

## Current version (0.1.0)

There is no installable MPC package, VST3 or AU binary. Do not copy the desktop renderer to the MPC plugin directory or modify system files. For desktop evaluation, clone the repository and follow [BUILD.md](BUILD.md). The renderer runs directly from the checkout; no system installation is required.

## Future native installation checklist

Once a native release exists and has been validated, confirm the exact MPC model, firmware version, CPU architecture, supported Open MPC loader and package format in the release notes. Back up projects and existing plugin configurations. Use the documented loader/USB installation method for that release, then verify plugin discovery, stereo audio, bypass, parameter changes, project save/reload and CPU usage in a disposable project. Remove only the installed package using the loader's documented uninstall procedure if problems occur.

No exact USB directory, firmware compatibility, network deployment command or installer is currently verified. This guide deliberately does not invent those instructions. Native installation steps will be added alongside a real package.
