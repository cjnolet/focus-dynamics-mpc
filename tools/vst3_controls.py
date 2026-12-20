"""Set Focus public VST3 normalized values from its advertised physical units.

This uses JUCE's declared linear/skewed range conversions, not Pedalboard's
numeric inversion of rounded display text. User parameter IDs, units, physical
requests, and the values passed to the independent core remain unchanged.
"""
import math

# id: physical low, physical high, JUCE centre (None means linear)
CONTINUOUS_RANGES = {
    'threshold': (-48.0, 0.0, None),
    'output': (-30.0, 24.0, 0.0),
    'speed': (1.0, 400.0, 10.0),
    'priority': (-18.0, 18.0, None),
    'tilt': (-12.0, 12.0, None),
    'mix': (0.0, 100.0, None),
    'priority_freq': (20.0, 20000.0, 1000.0),
}
CHOICE_VALUES = {
    'auto_gain': ('Manual ', 'Auto '),
    'knee': ('Hard ', 'Soft '),
    'priority_type': ('Bell ', 'Lo-Shelf ', 'Hi-Shelf '),
    'priority_on_off': ('Off ', 'On '),
}
BOOLEAN_PARAMETERS = {'bypass'}
PARAMETER_KEYS = set(CONTINUOUS_RANGES) | set(CHOICE_VALUES) | BOOLEAN_PARAMETERS


def normalized_from_physical(parameter, value):
    """Return the normalized value for the unchanged Focus parameter request."""
    if parameter in CONTINUOUS_RANGES:
        low, high, centre = CONTINUOUS_RANGES[parameter]
        physical = float(value)
        if not math.isfinite(physical) or not low <= physical <= high:
            raise ValueError((parameter, value, 'outside physical range'))
        proportion = (physical - low) / (high - low)
        if centre is not None:
            skew = math.log(.5) / math.log((centre - low) / (high - low))
            proportion = proportion ** skew
        return proportion
    if parameter in CHOICE_VALUES:
        choices = CHOICE_VALUES[parameter]
        return choices.index(value) / (len(choices) - 1)
    if parameter in BOOLEAN_PARAMETERS:
        if not isinstance(value, bool):
            raise ValueError((parameter, value, 'expected boolean'))
        return float(value)
    raise ValueError(f'Unknown Focus parameter: {parameter}')


def raw_controls(controls):
    return {key: normalized_from_physical(key, value) for key, value in controls.items()}


def set_controls_precisely(plugin, controls):
    """Use public raw setters and retain requested/actual raw and display values.

    Readback issues are reported without replacing any requested core controls.
    Float round-trip tolerance checks the public normalized channel separately
    from display rounding; final waveform parity remains the integration gate.
    """
    if set(plugin.parameters) != PARAMETER_KEYS:
        raise ValueError('Actual VST3 parameter keys differ from the twelve IDX audio controls')
    requested_raw = raw_controls(controls)
    displayed, actual_raw, issues = {}, {}, []
    for key, value in controls.items():
        plugin.parameters[key].raw_value = requested_raw[key]
        raw = float(plugin.parameters[key].raw_value)
        actual_raw[key] = raw
        if abs(raw - requested_raw[key]) > 1e-6:
            issues.append({'parameter': key, 'kind': 'normalized_roundtrip',
                           'requested': requested_raw[key], 'actual': raw, 'tolerance': 1e-6})
        actual = getattr(plugin, key)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            tolerance = .051 if key == 'threshold' else .050001
            if abs(float(actual) - float(value)) > tolerance:
                issues.append({'parameter': key, 'kind': 'display_rounding',
                               'requested': value, 'actual': float(actual), 'tolerance': tolerance})
            actual = float(actual)
        else:
            if actual != value:
                issues.append({'parameter': key, 'kind': 'enum_display',
                               'requested': value, 'actual': str(actual)})
            actual = bool(actual) if isinstance(value, bool) else str(actual)
        displayed[key] = actual
    return {'displayed': displayed, 'requested_raw': requested_raw,
            'actual_raw': actual_raw, 'issues': issues}
