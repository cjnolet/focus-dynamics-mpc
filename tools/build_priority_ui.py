"""Add a native priority XY pad to the generated MPC skin; preserve duplicate JSON keys."""
import argparse
import importlib.util
import json
import math
from pathlib import Path
import shutil
import struct
import sys
import zlib


def png(path, width, height, pixel):
    def chunk(kind, data):
        return struct.pack('!I', len(data)) + kind + data + struct.pack('!I', zlib.crc32(kind + data) & 0xffffffff)
    rows = b''.join(b'\0' + b''.join(bytes(pixel(x, y)) for x in range(width)) for y in range(height))
    path.write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('!IIBBBBB', width, height, 8, 6, 0, 0, 0))
                     + chunk(b'IDAT', zlib.compress(rows, 9)) + chunk(b'IEND', b''))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sdk', type=Path, required=True)
    parser.add_argument('--base-skins', type=Path, required=True, help='Fresh SDK-generated skin, before this customization')
    parser.add_argument('--out', type=Path, default=Path('mpc/plugins/FOCUS Dynamics/skins'))
    args = parser.parse_args()
    if args.out.resolve() == args.base_skins.resolve():
        parser.error('Use a separate output folder')
    sys.path.insert(0, str(args.sdk / 'tools'))
    import gen_ui as ui

    def get(value, key):
        return next(v for k, v in value if k == key)

    def put(value, key, replacement):
        for i, (k, _) in enumerate(value):
            if k == key:
                value[i] = (k, replacement)
                return
        value.append((key, replacement))

    tree = json.loads((args.base_skins / 'TUI.json').read_text(), object_pairs_hook=ui.Obj)
    page = get(tree, 'pageData')
    tab = next(tab for tab in get(page, 'tabs') if get(tab, 'tabName') == 'PRIORITY')
    definition = get(tab, 'componentDefinition')
    original = get(definition, 'componentsData')
    for entry in original:
        bounds = get(entry, 'bounds')
        x, y, w, h = map(float, get(bounds, 'bounds').split())
        y += 325 if y < 160 else 304
        put(bounds, 'bounds', f'{x:g} {y:g} {w:g} {h:g}')
    # Keep Q-Link focus rectangles aligned with the relocated original controls.
    rects = []
    for rect in get(tab, 'qlinkBoundsData'):
        x, y, w, h = map(float, rect.split())
        y += 325 if y < 160 else 304
        rects.append(f'{x:g} {y:g} {w:g} {h:g}')
    put(tab, 'qlinkBoundsData', rects)
    background = get(definition, 'backgroundData')
    for side in ['focussed', 'unfocussed']:
        put(get(background, side), 'image', 'priority-grid.png')

    xy = ui.entry('Priority frequency / gain', 'XYPad',
                  ui.obj(('version', 1), ('xPositionHandle', 'Parameter 8'),
                         ('yPositionHandle', 'Invert/Parameter 5'), ('image', 'priority-puck.png')),
                  '80 60 1120 260', 'Yes', 'Hide', 'Always')
    labels = []
    def label(name, text, bounds, justify='horizontallyCentred verticallyCentred'):
        labels.append(ui.entry(name, 'Label', ui.label_data('Text', 'ffcdd4df', 19, justify, text),
                               bounds, 'No', 'Show', 'Always'))
    label('Priority graph title', 'PRIORITY - drag frequency / boost or attenuation', '80 8 1120 35', 'left')
    for hz in [20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000]:
        x = 80 + 1120 * math.log(hz / 20) / math.log(1000)
        label(f'Frequency {hz}', str(hz) if hz < 1000 else f'{hz//1000}k', f'{x-28:g} 324 56 26')
    for db in [-18, -12, -6, 0, 6, 12, 18]:
        y = 60 + (18-db)/36 * 260
        label(f'Gain {db}', f'{db:+d}' if db else '0 dB', f'4 {y-12:g} 65 24')
    put(definition, 'componentsData', [xy, *labels, *original])
    args.out.mkdir(parents=True, exist_ok=True)
    for asset in args.base_skins.iterdir():
        if asset.is_file() and asset.name != 'TUI.json':
            shutil.copy2(asset, args.out / asset.name)
    (args.out / 'TUI.json').write_text(ui.dump_json(tree) + '\n')
    vertical = {round(80 + 1120 * math.log(hz/20)/math.log(1000)) for hz in [20,50,100,200,500,1000,2000,5000,10000,20000]}
    horizontal = {round(60 + (18-db)/36*260) for db in [-18,-12,-6,0,6,12,18]}
    def grid(x, y):
        if 80 <= x <= 1200 and 60 <= y <= 320:
            if abs(y-190) <= 1: return (102,109,126,255)
            if x in vertical or y in horizontal: return (54,60,73,255)
            return (21,25,30,255)
        return (30,29,30,255)
    def puck(x, y):
        r = math.hypot(x-11.5, y-11.5)
        if r > 11: return (0,0,0,0)
        if r > 9: return (239,229,255,255)
        if abs(x-11.5)<1 or abs(y-11.5)<1: return (251,247,255,255)
        return (155,99,255,255)
    png(args.out / 'priority-grid.png', 1280, 628, grid)
    png(args.out / 'priority-puck.png', 24, 24, puck)
    print(f'Wrote native priority XY skin to {args.out}; hardware touch orientation remains to be verified.')


if __name__ == '__main__':
    main()
