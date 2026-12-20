#!/usr/bin/env python3
"""Render Focus's scalar validation summary for the README; no audio or scoring."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--summary', type=Path, default=Path('docs/validation/summary.json'))
    parser.add_argument('--output', type=Path, default=Path('docs/images/idx-live-match.svg'))
    parser.add_argument('--preview', type=Path, help='Optional local PNG for visual review')
    args = parser.parse_args()
    data = json.loads(args.summary.read_text())
    if data['schema'] != 'focus-dx-validation-summary-v1':
        raise ValueError('Unrecognized validation summary')
    fresh = data['fresh_reference']
    total, exact, tiny = fresh['cases'], fresh['music_byte_exact'], fresh['music_subnormal_only']
    if exact + tiny != total or not data['all_cohorts']['all_music_mid_side_tail_full_numerical_gates_pass']:
        raise ValueError('Figure requires a complete passing study with explicit exactness counts')
    native = data['final_artifact_regression']['native']['full_output_hash_matches_to_both_frozen_formats']
    desktop = data['final_artifact_regression']['desktop']['full_output_hash_matches_to_both_frozen_formats']
    if native != desktop or native != data['all_cohorts']['cases_per_format']:
        raise ValueError('Cross-format counts do not agree')

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch, Rectangle

    plt.rcParams.update({'font.family': 'DejaVu Sans', 'svg.hashsalt': 'focus-dx-match-v1'})
    fig = plt.figure(figsize=(12.8, 6.3), facecolor='#f8fafc')
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.axis('off')
    ink, muted, purple, teal = '#172033', '#526174', '#7250c9', '#27aab0'

    ax.text(.045, .935, 'Focus DX vs Waves IDX Live', color=ink, fontsize=24,
            fontweight='bold', va='top')
    ax.text(.045, .865, 'Measured waveform agreement · 1.1.0 development builds',
            color=muted, fontsize=12.5, va='top')

    cards = [(.045, f'{total:,} / {total:,}', 'fresh reference cases pass',
              'Both numerical limits pass in every case', purple),
             (.358, '< 1.18 × 10⁻³⁸ FS', 'largest sample difference',
              'Across fresh comparison music and tails', purple),
             (.671, f'{native:,} / {native:,}', 'native ↔ matching VST3',
              'Complete output hashes agree, including tails', '#147b82')]
    peak = data['all_cohorts']['complete_stream_peak_error_FS_max']
    if not peak < 1.18e-38:
        raise ValueError('Update the displayed peak bound for this dataset')
    for x, value, title, note, color in cards:
        ax.add_patch(FancyBboxPatch((x, .565), .284, .225,
                     boxstyle='round,pad=0.012,rounding_size=0.015',
                     linewidth=1, edgecolor='#dce2ec', facecolor='white'))
        ax.text(x+.009, .747, value, color=color, fontsize=22, fontweight='bold', va='top')
        ax.text(x+.009, .666, title, color=ink, fontsize=12, fontweight='bold', va='top')
        ax.text(x+.009, .612, note, color=muted, fontsize=8.8, va='top')

    ax.text(.045, .49, f'Inside the {total:,} fresh comparisons: music frames',
            color=ink, fontsize=14, fontweight='bold', va='top')
    x, y, width, height = .045, .355, .91, .072
    split = width * exact / total
    ax.add_patch(Rectangle((x, y), split, height, facecolor=purple, linewidth=0))
    ax.add_patch(Rectangle((x+split, y), width-split, height, facecolor=teal, linewidth=0))
    ax.text(x+split/2, y+height/2, str(exact), color='white', fontsize=18,
            fontweight='bold', va='center', ha='center')
    ax.text(x+split+(width-split)/2, y+height/2, str(tiny), color=ink,
            fontsize=18, fontweight='bold', va='center', ha='center')
    ax.add_patch(Rectangle((.045, .295), .014, .021, facecolor=purple, linewidth=0))
    ax.text(.067, .306, f'{exact} byte-exact music outputs', color=ink, fontsize=11, va='center')
    ax.add_patch(Rectangle((.455, .295), .014, .021, facecolor=teal, linewidth=0))
    ax.text(.477, .306, f'{tiny} differ only by tiny subnormal values', color=ink, fontsize=11, va='center')

    ax.plot([.045, .955], [.247, .247], color='#dce2ec', linewidth=1)
    protocol = data['protocol']
    rates = ', '.join(f'{rate/1000:g}' for rate in protocol['sample_rates_hz'])
    ax.text(.045, .201,
            f"{protocol['unique_sources']} short WAV excerpts · {rates} kHz · "
            f"{protocol['unique_excerpt_seconds']:.2f} unique seconds · no alignment or gain fitting",
            color=muted, fontsize=10.2, va='center')
    replay = data['cohorts']['accepted_owned_output_replay']['cases']
    ax.text(.045, .153,
            f'{total} fresh reference cases + {replay} accepted-output replays. '
            'Final build replays add no fresh reference captures.',
            color=muted, fontsize=9.5, va='center')
    ax.text(.045, .105,
            'Native library hosted on Mac; experimental matching VST3 path. '
            'Finite numerical evidence; see the validation guide.',
            color=muted, fontsize=9.5, va='center')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, metadata={'Date': None,
                'Description': 'Focus-specific presentation of docs/validation/summary.json; music and replay scopes are distinct.'})
    if args.output.suffix.lower() == '.svg':
        # Matplotlib separates SVG path coordinates with trailing blanks; retain
        # the separating newlines while keeping the checked-in artifact tidy.
        args.output.write_text('\n'.join(line.rstrip() for line in args.output.read_text().splitlines())+'\n')
    if args.preview:
        args.preview.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(args.preview, dpi=150)
    plt.close(fig)


if __name__ == '__main__':
    main()
