"""Guard against accepting equal levels/spectra as waveform identity."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from verify_reference import measure


class IdentityMetrics(unittest.TestCase):
    def setUp(self):
        self.rate = 48000
        self.t = np.arange(2 * self.rate) / self.rate
        self.x = np.stack([.5 * np.sin(2 * np.pi * 1000 * self.t)] * 2, axis=1).astype(np.float32)

    def test_identical_waveform_passes(self):
        result = measure(self.x, self.x, self.x.copy(), self.rate, 'tone_1000')
        self.assertTrue(result['sample_identity_gate_pass'])

    def test_equal_level_phase_difference_fails(self):
        shifted = np.stack([.5 * np.sin(2 * np.pi * 1000 * self.t + np.pi / 8)] * 2, axis=1).astype(np.float32)
        result = measure(self.x, self.x, shifted, self.rate, 'tone_1000')
        self.assertAlmostEqual(result['rms_gain_difference_db'], 0, places=5)
        self.assertFalse(result['sample_identity_gate_pass'])
        self.assertAlmostEqual(result['focus_transfer']['phase_degrees'], 22.5, places=4)

    def test_level_difference_fails(self):
        result = measure(self.x, self.x, self.x * .9, self.rate, 'tone_1000')
        self.assertFalse(result['sample_identity_gate_pass'])

    def test_silence_has_finite_metrics(self):
        x = np.zeros_like(self.x)
        result = measure(x, x, x, self.rate, 'silence')
        self.assertTrue(result['sample_identity_gate_pass'])
        self.assertEqual(result['spectral_rmse_db'], 0)
        self.assertEqual(result['envelope_rmse_db'], 0)


if __name__ == '__main__':
    unittest.main()
