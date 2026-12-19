# Experimental I100 feedback source — default off

This capsule contains original owned source for the private fresh-instance,
integer-Hz feedback experiment. It does not enable or replace the production
plugin. The tested actual VST3 matched twelve complete 30-second real-music
profiles; six were fresh direct comparisons against installed IDX Live.

The base project is the reviewed H100 desktop source represented by
[`e70c8e3`](https://github.com/cjnolet/focus-dynamics-mpc/tree/e70c8e39b538f4aee4a5537c4d3d5f303a51237a),
also proposed in PR15. That PR is a separate production-source review. This
capsule does not merge it or enable its source on main. The base Processor hash
and upstream wrapper hash are checked by the owned generator. The bundled
`base_exact_wrapper.py` is the exact owned generator used in the tested build;
no generated JUCE/SDK implementation is included.

For source inspection, set the task-specific `FOCUS_I100_BASE_SOURCE` environment
variable to an isolated checkout of that base, and `FOCUS_I100_EXPERIMENT_DIR`
to this directory. `prepare_private_integration.py --materialise-owned-sources`
writes an owned overlay under this directory's `candidate/`; it does not edit
the base or SDK. Default wrapper generation remains byte-exact to H100. The
explicit `--experimental-private-feedback` option generates the private hook.

The three compile definitions are `FOCUS_I090_PRIVATE_HYPOTHESIS_DIRECT_PERFORM_EDIT`,
`FOCUS_I090_DECLARE_FRESH_INTEGER_PROFILE`, and `FOCUS_I093_ENABLE_FREQ_EGRESS`.
All default to zero. A research build must deliberately set all three to one
on the desktop Processor and VST3 wrapper targets, supply this directory and
the external VST3 SDK headers as target-private include directories, and opt
into private wrapper generation. No SDK checkout or shared JUCE target should
be edited. Keep the base project's contraction-off/no-fast-math flags.

The current audio snapshot is frozen before notices; a normal incoming host
queue alone advances the next frequency delivery. The actual SDK controller
cache and standard public handler remain separate from the current image.
The private mode is explicitly a functional hypothesis; all factual runtime
route, thread, state, fractional-history and production qualifications remain
false. It does not enable the older disabled research proposals.

This tested prototype is restricted to fresh instances and complete integer-Hz
histories. General reset/reprepare/restore, fractional history, concurrency,
other hosts and MPC hardware remain unqualified. Do not replace the native
387-parameter MPC wrapper with this desktop Processor. No lifecycle safeguard
source that has not been built/tested is included in this capsule.

`PORTABILITY-CHECK.json` records that the portable generator emits the same
private wrapper C++ as the tested module (allowing only newline normalization),
the supplied Processor is byte-identical, and the default paths reconstruct
H100 exactly. This source portability check loads no plugin and retains no
generated SDK implementation. Reference audio, music, vendor extracts, SDK
implementation, compiled modules and binaries are excluded.
