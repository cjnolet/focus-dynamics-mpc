#!/usr/bin/env python3
"""Plot sanitized scalar music evidence, without reading audio or private inputs."""
import argparse
import json
import math
import re
from html import escape
from pathlib import Path


def render(native, vst3):
    expected = [f"excerpt-{n}-{shape}-r44100" for n in (1, 2, 3)
                for shape in ("bell", "shelves")]
    cases, rows = native["cases"], vst3["chart_rows"]
    if not native["complete"] or not vst3["review_pass"]:
        raise ValueError("Independent scalar reviews are required")
    if [x["profile"] for x in cases] != expected or [x["profile"] for x in rows] != expected:
        raise ValueError("Unexpected anonymized six-profile order")
    if not (native["profiles_raw_exact"] == 5
            and native["profiles_identical_between_candidate_and_baseline"] == 6
            and native["candidate_strict_failures"] == 24
            and native["unexpected_clipping_records"] == 2
            and vst3["vst3_reference_exact_profiles"] == 1
            and vst3["vst3_reference_strict_profiles"] == 5
            and vst3["original_all6_format_bitexact_gate"] is False
            and vst3["rate"] == native["rate"] == 44100
            and vst3["unique_music_seconds"] == native["unique_input_seconds"] == 90):
        raise ValueError("Scope/status changed; review the static annotations")
    for case, row in zip(cases, rows):
        values = [case["full"]["relative_rms"]]
        values += row.get("relative_rms_bounds", [row.get("full_relative_rms")])
        if any(x is None or not math.isfinite(x) or not 0 <= x <= 0.5 for x in values):
            raise ValueError("Residual outside the explicit axis")
    x0, x1, y0, dy = 228, 725, 214, 57
    pos = lambda residual: x0 + (x1 - x0) * residual / 0.5
    p = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1240" height="825" viewBox="0 0 1240 825" role="img" aria-labelledby="title description">',
        '<title id="title">Waveform residual on music: measured values and a bound</title>',
        '<desc id="description">Native candidate: five of six profiles sample-exact. Built VST3: one sample-exact and five of six strict-pass, including that exact case. The known-risk Bell profile remains a large failure. Its VST3 reference residual is rigorously bounded, not directly measured. No listening test was conducted.</desc>',
        '<rect width="1240" height="825" fill="white"/>',
        '<g font-family="Arial, Helvetica, sans-serif" fill="#172535">',
        '<text x="30" y="42" font-size="27" font-weight="700">Waveform residual on music: measured values and a bound</text>',
        '<text x="30" y="71" font-size="16">3 anonymized mixes × Bell/Shelves · 30 seconds/run · 90 seconds unique / 180 seconds processed</text>',
        '<text x="30" y="97" font-size="15" fill="#526273">44.1 kHz / 24-bit stereo inputs · original sample positions · no alignment, gain or phase fit</text>',
        '<circle cx="37" cy="124" r="5" fill="#146c52"/><text x="51" y="129" font-size="14">Native vs reference</text>',
        '<rect x="238" y="119" width="10" height="10" fill="#205b96"/><text x="259" y="129" font-size="14">Built VST3 vs reference</text>',
        '<path d="M495 118 l6 6 -6 6 -6 -6 Z" fill="none" stroke="#b5352d" stroke-width="2"/><text x="511" y="129" font-size="14">VST3 Bell bound; no direct scalar</text>',
        '<text x="30" y="163" font-size="16" font-weight="700">Whole-stream relative RMS residual — lower is better</text>',
        '<text x="779" y="185" font-size="14" font-weight="700">NATIVE</text>',
        '<text x="934" y="185" font-size="14" font-weight="700">BUILT VST3</text>',
    ]
    for tick in range(6):
        x = pos(tick / 10)
        p.append(f'<path d="M{x:.3f} 191 V533" stroke="#dbe2e8" stroke-width="1"/>')
        p.append(f'<text x="{x:.3f}" y="554" text-anchor="middle" font-size="14" fill="#526273">{tick / 10:.1f}</text>')
    for i, (case, row) in enumerate(zip(cases, rows)):
        match = re.fullmatch(r"excerpt-(\d)-(bell|shelves)-r44100", case["profile"])
        label = f"Mix {match.group(1)} · {match.group(2).capitalize()}"
        nrr, y = case["full"]["relative_rms"], y0 + i * dy
        native_color = "#146c52" if case["raw_exact"] else "#b5352d"
        p.append(f'<g data-profile="{escape(case["profile"])}" data-native-relative-rms="{nrr:.17g}">')
        if i % 2 == 0:
            p.append(f'<rect x="20" y="{y - 19}" width="1195" height="49" rx="4" fill="#f6f8fa"/>')
        p.append(f'<text x="30" y="{y + 7}" font-size="16">{escape(label)}</text>')
        if not case["raw_exact"]:
            p.append(f'<path d="M{x0} {y - 6} H{pos(nrr):.3f}" stroke="{native_color}" stroke-width="4"/>')
        p.append(f'<circle cx="{pos(nrr):.3f}" cy="{y - 6}" r="5" fill="{native_color}"/>')
        native_label = "0 · exact" if case["raw_exact"] else f"{nrr:.8f} · FAIL"
        p.append(f'<text x="779" y="{y + 6}" font-size="14" font-weight="700" fill="{native_color}">{native_label}</text>')
        if "relative_rms_bounds" in row:
            lo, hi = row["relative_rms_bounds"]
            mid = pos((lo + hi) / 2)
            p.append(f'<g data-vst3-bound-lower="{lo:.17g}" data-vst3-bound-upper="{hi:.17g}">')
            p.append(f'<title>VST3/reference relative RMS bounds [{lo:.17g}, {hi:.17g}]; not a direct measurement</title>')
            p.append(f'<path d="M{x0} {y + 7} H{mid:.3f}" stroke="#b5352d" stroke-width="2" stroke-dasharray="5 3"/>')
            p.append(f'<path d="M{mid:.3f} {y + 1} l6 6 -6 6 -6 -6 Z" fill="white" stroke="#b5352d" stroke-width="2"/>')
            p.append(f'<text x="934" y="{y - 3}" font-size="13" fill="#b5352d">[{lo:.10f},</text>')
            p.append(f'<text x="934" y="{y + 15}" font-size="13" font-weight="700" fill="#b5352d"> {hi:.10f}] · FAIL</text></g>')
        else:
            rr = row["full_relative_rms"]
            p.append(f'<g data-vst3-measured-relative-rms="{rr:.17g}">')
            p.append(f'<rect x="{pos(rr) - 5:.3f}" y="{y + 2}" width="10" height="10" fill="#205b96"/>')
            value = "0 · exact" if row["bit_exact_to_idx"] else f"{rr:.8g} · strict pass"
            p.append(f'<text x="934" y="{y + 6}" font-size="13" font-weight="700" fill="#205b96">{value}</text></g>')
        p.append('</g>')
    p.extend([
        '<text x="30" y="591" font-size="17" font-weight="700">Native: 5/6 sample-exact. Built VST3: 1/6 sample-exact; 5/6 strict-pass (including the exact case).</text>',
        '<text x="30" y="619" font-size="15">Four nonrisk VST3 residuals are small and nonzero; maximum nonrisk peak error is 2.7596951e-5.</text>',
        '<text x="30" y="647" font-size="15" font-weight="700" fill="#b5352d">The known-risk Bell profile retains 24 definite failed records. Its plotted VST3 interval is narrower than a pixel.</text>',
        '<text x="30" y="675" font-size="14">Native Bell has 2 unexpected-clipping records; actual VST3 Bell clipping counts are unmeasured.</text>',
        '<text x="30" y="703" font-size="14">All six native outputs equal their previous baseline. Native ↔ VST3 whole-stream bit equality remains false.</text>',
        '<text x="30" y="731" font-size="14">Five nonrisk VST3/reference metrics follow complete native = reference identity; the risk row uses triangle bounds.</text>',
        '<text x="30" y="759" font-size="15">No human listening/ABX test. Music coverage is 44.1 kHz only. No MPC hardware acceptance.</text>',
        '<text x="30" y="794" font-size="16" font-weight="700">Waveform error is not a perceptual similarity percentage. Full sonic parity remains failed.</text>',
        '</g></svg>',
    ])
    return "\n".join(p) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-summary", required=True, type=Path)
    parser.add_argument("--vst3-summary", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.write_text(render(json.loads(args.native_summary.read_text()),
                                json.loads(args.vst3_summary.read_text())), encoding="utf-8")
