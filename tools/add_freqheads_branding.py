"""Use a standalone FreqHeads logo, or a clean text placeholder until it is supplied."""
import argparse
import json
from pathlib import Path
import shutil
import struct
import sys

LOGO_WIDTH, LOGO_HEIGHT = 264, 70
LOGO_BOUNDS = '988 4 264 70'


def brand_skin(skins, sdk):
    sys.path.insert(0, str(Path(sdk) / 'tools'))
    import gen_ui as ui

    def get(value, key):
        return next(v for k, v in value if k == key)

    def put(value, key, replacement):
        for index, (k, _) in enumerate(value):
            if k == key:
                value[index] = (k, replacement)
                return
        value.append((key, replacement))

    skins = Path(skins)
    tree = json.loads((skins / 'TUI.json').read_text(), object_pairs_hook=ui.Obj)
    page = get(tree, 'pageData')
    definitions = get(get(page, 'componentDefinitions'), 'localComponentDefinitions')
    logo = Path(__file__).resolve().parents[1] / 'assets/freqheads-logo.png'
    if logo.exists():
        header = logo.read_bytes()[:24]
        if header[:8] != b'\x89PNG\r\n\x1a\n':
            raise ValueError('The standalone logo must be a PNG')
        width, height = struct.unpack('>II', header[16:24])
        scale = min(LOGO_WIDTH / width, LOGO_HEIGHT / height)
        w, h = width * scale, height * scale
        bounds = f'{(LOGO_WIDTH-w)/2:g} {(LOGO_HEIGHT-h)/2:g} {w:g} {h:g}'
        child = ui.entry('FreqHeads standalone logo', 'Image',
                         ui.obj(('version', 2), ('imageType', 'Regular'), ('colour', '0'),
                                ('image', 'freqheads-logo.png')),
                         bounds, 'No', 'Show', 'Always')
        shutil.copy2(logo, skins / 'freqheads-logo.png')
    else:
        child = ui.entry('FreqHeads text placeholder', 'Label',
                         ui.label_data('Text', 'fff0f1f7', 32, 'right', 'FreqHeads'),
                         f'0 0 {LOGO_WIDTH} {LOGO_HEIGHT}', 'No', 'Show', 'Always')
    definition = ui.component_definition([], [child], '00000000', ignore_mouse=True)
    existing = next((item for item in definitions if get(item, 'key') == 'FreqHeadsLogo'), None)
    if existing is None:
        definitions.append(ui.obj(('key', 'FreqHeadsLogo'), ('value', definition)))
    else:
        put(existing, 'value', definition)
    for tab in get(page, 'tabs'):
        components = get(get(tab, 'componentDefinition'), 'componentsData')
        already_branded = any(get(get(item, 'componentData'), 'name') == 'FreqHeads logo' for item in components)
        if get(tab, 'tabName') == 'MAIN' and not already_branded:
            for item in components:
                bounds = get(item, 'bounds')
                x, y, w, h = map(float, get(bounds, 'bounds').split())
                put(bounds, 'bounds', f'{x:g} {y+24:g} {w:g} {h:g}')
            rectangles = []
            for bounds in get(tab, 'qlinkBoundsData'):
                x, y, w, h = map(float, bounds.split())
                rectangles.append(f'{x:g} {y+24:g} {w:g} {h:g}')
            put(tab, 'qlinkBoundsData', rectangles)
        for item in components:
            if get(get(item, 'componentData'), 'name') == 'FreqHeads logo':
                put(get(item, 'bounds'), 'bounds', LOGO_BOUNDS)
            if get(get(item, 'componentData'), 'name') == 'Priority graph title':
                put(get(item, 'bounds'), 'bounds', '80 8 850 35')
        if not already_branded:
            components.append(ui.entry('FreqHeads logo', 'FreqHeadsLogo', ui.obj(('version', 1)),
                                       LOGO_BOUNDS, 'No', 'Show', 'Always'))
    # Remove the superseded FATSTACK artwork from the packaged skin.
    (skins / 'freqheads-source.png').unlink(missing_ok=True)
    (skins / 'TUI.json').write_text(ui.dump_json(tree) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sdk', type=Path, required=True)
    parser.add_argument('--skins', type=Path, default=Path('mpc/plugins/FOCUS Dynamics/skins'))
    args = parser.parse_args()
    brand_skin(args.skins, args.sdk)
