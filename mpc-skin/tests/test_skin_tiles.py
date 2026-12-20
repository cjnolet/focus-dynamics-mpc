"""Lossless skin tiling and native interaction contracts, without Pillow."""
import hashlib
import json
from pathlib import Path
import struct
import unittest

from skin_tiles import SKIN, reconstructed_rows

# RGBA pixels of the six original strips at 1a11637 (before spatial tiling).
ORIGINALS = {
    'onepage-curve-243-edgeguard.png': (5, 43740, '3207890cc72294e94861e840a139f48f546d64bc476df12189d78bdd23b994f3'),
    'onepage-curve-inactive-243-edgeguard.png': (5, 43740, '935cdaed4d28d9a2270383c2c7999432e02218f99382de0d7ec51308bb072de4'),
    'onepage-input-cap.png': (56, 39240, '2100952b9c078e1524f7efd3f2d530a07f2265e1a09a74dbf2a0349fb1ebcf07'),
    'onepage-input-meter.png': (12, 47880, '68662b35c3604d5ccd309e4bad35d7880187de6589cde498ec3ce93a44c200ec'),
    'onepage-output-cap.png': (56, 39240, '40aafcf3ccd2e4f1f47d4d317d4dc91a8cde097141b7295a793c535dd40795a3'),
    'onepage-output-meter.png': (12, 47880, '06bd661ac920627deda1c71f6bf78ea84e2587f0522be7799bbae3d62ade357a'),
}


class SkinTiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree = json.loads((SKIN / 'TUI.json').read_text())
        page = cls.tree['pageData']
        cls.definitions = {d['key']: d['value'] for d in page['componentDefinitions']['localComponentDefinitions']}
        cls.top = page['tabs'][0]['componentDefinition']['componentsData']

    def test_all_shipped_png_dimensions_are_below_host_limit(self):
        for path in SKIN.glob('*.png'):
            width, height = struct.unpack('>II', path.read_bytes()[16:24])
            with self.subTest(image=path.name):
                self.assertTrue(0 < width < 16384)
                self.assertTrue(0 < height < 16384)

    def test_every_original_frame_is_pixel_exact(self):
        for name, (width, height, digest) in ORIGINALS.items():
            with self.subTest(image=name):
                self.assertFalse((SKIN / name).exists())
                w, h, rows = reconstructed_rows(SKIN / name)
                self.assertEqual((w, h), (width, height))
                self.assertEqual(hashlib.sha256(b''.join(rows)).hexdigest(), digest)

    def test_tiles_cover_each_control_without_gaps_or_rescaling(self):
        for name, (width, height, _) in ORIGINALS.items():
            definition = self.definitions['Tiled' + Path(name).stem.replace('-', '_')]
            children = definition['componentsData']
            images = [n for n in children if n['componentData']['type'] == 'Image']
            self.assertEqual(len(images), 3)
            y = 0
            for tile in images:
                x, top, w, h = map(int, tile['bounds']['bounds'].split())
                self.assertEqual((x, top, w), (0, y, width))
                data = tile['componentData']['data']
                self.assertEqual(data['handleName'], 'Data')
                self.assertEqual(data['imageType'], 'FilmStrip')
                pw, ph = struct.unpack('>II', (SKIN / data['image']).read_bytes()[16:24])
                self.assertEqual((pw, ph), (w, h * data['numFrames']))
                self.assertEqual(tile['bounds']['acceptsHWFocus'], 'No')
                y += h
            self.assertEqual(y * data['numFrames'], height)
            self.assertEqual(definition['actions'], [])
            if '-cap.' in name:
                self.assertFalse(definition['ignoreMousePresses'])
                drag = children[-1]
                self.assertEqual(drag['bounds']['bounds'], '0 0 56 360')
                self.assertEqual(drag['componentData']['type'], 'Knob')
                self.assertEqual(drag['componentData']['data']['knobType'], 'ValueSlider')
                self.assertEqual(drag['componentData']['data']['dragOrientation'], 'Vertical')
                self.assertEqual(drag['componentData']['data']['handleName'], 'Data')
            else:
                self.assertTrue(definition['ignoreMousePresses'])
                self.assertEqual(len(children), len(images))

    def test_fader_wrappers_keep_input_output_models_and_touch_bounds(self):
        for name, parameter in [('Input', 384), ('Output', 0)]:
            parent = next(n for n in self.top if n['componentData']['name'] == name)
            self.assertEqual(parent['handle remapping']['map'], [{'key': 'Data', 'value': f'Parameter {parameter}'}])
            children = self.definitions[parent['componentData']['type']]['componentsData']
            cap = next(n for n in children if n['componentData']['name'] == name + ' gain cap')
            self.assertEqual(cap['bounds']['bounds'], '36 88 56 360')
            self.assertEqual(cap['handle remapping']['map'], [{'key': 'Data', 'value': 'Data'}])


if __name__ == '__main__':
    unittest.main()
