"""Read spatially tiled filmstrips for pixel and geometry regressions."""
import json
from pathlib import Path

SKIN = Path(__file__).resolve().parents[1] / 'mpc/plugins/Focus DX/skins'

def filmstrip(node, tree):
    """Return a tile's image metadata with the outer model binding resolved."""
    component = node['componentData']
    definitions = {d['key']: d['value'] for d in tree['pageData']['componentDefinitions']['localComponentDefinitions']}
    definition = definitions[component['type']]
    tiles = [n for n in definition['componentsData'] if n['componentData']['type'] == 'Image']
    data = dict(tiles[0]['componentData']['data'])
    data['handleName'] = node['handle remapping']['map'][0]['value']
    return data

def reconstructed_rows(path):
    """Reassemble every logical frame from shipped tiles, in drawing order."""
    from test_priority_control_geometry import png_rows
    tree = json.loads((path.parent / 'TUI.json').read_text())
    name = 'Tiled' + path.stem.replace('-', '_')
    definition = next(d['value'] for d in tree['pageData']['componentDefinitions']['localComponentDefinitions'] if d['key'] == name)
    tiles = [n for n in definition['componentsData'] if n['componentData']['type'] == 'Image']
    decoded = []
    for tile in tiles:
        data = tile['componentData']['data']
        width, height, rows = png_rows(path.parent / data['image'])
        frames = data['numFrames']
        decoded.append((height // frames, rows))
    rows = [row for frame in range(frames) for height, pixels in decoded for row in pixels[frame*height:(frame+1)*height]]
    return width, len(rows), rows
