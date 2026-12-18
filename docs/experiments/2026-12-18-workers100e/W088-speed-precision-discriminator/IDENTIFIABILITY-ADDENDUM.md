# W088 scope clarification after the original seal

**The 1–4 ms cached panel cannot identify fractional release behavior above 5 ms.** It supports the measured nearest-1 ms plateau pattern on these sources and controls. It does not distinguish attack-only rounding from rounding both attack and release.

The pinned current-core release table uses `max(10, 2*ms)` before applying its per-band time factor. Every integer release-table anchor from Speed 1 through 5 therefore has the same value. Linear interpolation between the tested 1–4 ms anchors also leaves release unchanged. Consequently, this panel's current-core continuous/rounded classifier differences exercise its attack path. No inference is made that the vendor implements this exact attack/release separation or time law.

The original `RESULT.json`, `REPORT.md`, `PLAN-FREEZE.json` and `FINAL-PINS.json` remain unchanged. This addendum narrows their interpretation without changing samples, pairs, numerical rules, results or classifications. Both source arms proposed by root—attack-only public-nearest-ms and attack/release public-nearest-ms—require separate prospective studies and regressions. No arm is accepted by W088.

The original selected pairs avoid nominal half ties. The three nominal `.5` cases were included in archive/headroom/onset checks but are not tie-classification evidence. Their public binary32 normalized values can invert to slightly below the nominal half. W088 therefore makes no universal exact-tie or physical-versus-public-inverse rounding claim.
