"""Owned absolute-frame generators. No media files, PRNG state or block padding."""
import math
import numpy as np


def generate(case, start, count):
    """Return planar float32 for exactly [start,start+count), never a whole corpus.

    dyadic_v1 is counter-based unsigned integer arithmetic modulo 2**32;
    values before scaling are signed 16-bit integers. tone_v1 uses absolute
    integer frames and binary64 sin, then one final binary32 conversion.
    Neither depends on block partitioning. Seed is an explicit plan input.
    """
    spec = case['generator']
    frame = np.arange(start, start + count, dtype=np.uint64)
    kind = spec['kind']
    if kind == 'zero_v1':
        out = np.zeros((2, count), dtype=np.float32)
    elif kind == 'impulse_v1':
        out = np.zeros((2, count), dtype=np.float32)
        for position in spec['positions']:
            if start <= position < start + count:
                out[:, position - start] = np.asarray(spec['amplitudes'], np.float32)
    elif kind == 'dyadic_v1':
        channels = []
        for channel in range(2):
            value = (frame + int(spec['seed']) + (channel + 1) * 0x9E3779B9) & 0xFFFFFFFF
            value = ((value ^ (value >> 16)) * 0x45D9F3B) & 0xFFFFFFFF
            value = ((value ^ (value >> 16)) * 0x45D9F3B) & 0xFFFFFFFF
            value ^= value >> 16
            signed = (value & 65535).astype(np.int64) - 32768
            channels.append(np.ldexp(signed.astype(np.float64), -int(spec['shift'])))
        out = np.asarray(channels, dtype=np.float32)
    elif kind == 'tone_v1':
        out = np.zeros((2, count), dtype=np.float64)
        t = frame.astype(np.float64) / float(case['rate'])
        for c, tones in enumerate(spec['channels']):
            for tone in tones:
                out[c] += float(tone['amplitude']) * np.sin(
                    2.0 * math.pi * float(tone['frequency']) * t + float(tone.get('phase', 0)))
        out = out.astype(np.float32)
    else:
        raise ValueError('Unknown procedural generator: ' + str(kind))
    for interval in spec.get('amplitude_intervals', []):
        mask = (frame >= interval['start']) & (frame < interval['end'])
        out[:, mask] *= np.float32(interval['gain'])
    if not np.isfinite(out).all():
        raise ValueError('Nonfinite generated input')
    return np.ascontiguousarray(out)


def canonical_bytes(planar):
    """Raw SHA convention: frame-major L,R little-endian binary32; no header."""
    return np.asarray(planar.T, dtype='<f4', order='C').tobytes()
