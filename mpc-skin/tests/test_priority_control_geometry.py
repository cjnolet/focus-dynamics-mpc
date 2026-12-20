from pathlib import Path
import ast,json,math,struct,unittest,zlib
from skin_tiles import filmstrip, reconstructed_rows
S=Path(__file__).resolve().parents[2]/'mpc/plugins/Focus DX/skins'
def png_rows(path):
    if not path.exists():return reconstructed_rows(path)
    b=path.read_bytes();assert b[:8]==bytes([137,80,78,71,13,10,26,10]);at=8;compressed=b''
    while at<len(b):
        n=struct.unpack_from('>I',b,at)[0];kind=b[at+4:at+8];data=b[at+8:at+8+n];at+=12+n
        if kind==b'IHDR':w,h,depth,colour,_,_,interlace=struct.unpack('>IIBBBBB',data);assert (depth,colour,interlace)==(8,6,0)
        if kind==b'IDAT':compressed+=data
    raw=zlib.decompress(compressed);rows=[];previous=bytes(w*4)
    for row in range(h):
        start=row*(w*4+1);method=raw[start];current=bytearray(raw[start+1:start+1+w*4])
        for i in range(w*4):
            a=current[i-4] if i>=4 else 0;c=previous[i-4] if i>=4 else 0;p=previous[i]
            if method==1:current[i]=(current[i]+a)&255
            elif method==2:current[i]=(current[i]+p)&255
            elif method==3:current[i]=(current[i]+(a+p)//2)&255
            elif method==4:
                q=a+p-c;dist=[abs(q-a),abs(q-p),abs(q-c)];predict=[a,p,c][dist.index(min(dist))];current[i]=(current[i]+predict)&255
            elif method!=0:raise AssertionError('unknown PNG filter')
        rows.append(bytes(current));previous=rows[-1]
    return w,h,rows
class PriorityGeometry(unittest.TestCase):
    def test_exact_xy_and_filmstrip_geometry(self):
        tree=json.loads((S/'TUI.json').read_text());top=tree['pageData']['tabs'][0]['componentDefinition']['componentsData']
        for prefix in ['Priority curve ','Inactive priority curve ']:
            nodes=[n for n in top if n['componentData']['name'].startswith(prefix)];self.assertEqual(len(nodes),184)
            for i,n in enumerate(nodes):
                self.assertEqual(n['bounds']['bounds'],f'{192+i*5} 144 5 180');d=filmstrip(n,tree);self.assertEqual(d['numFrames'],243);self.assertEqual(d['handleName'],f'Parameter {15+i}')
        for name in ['Priority frequency / gain','Inactive priority frequency / gain']:
            n=next(n for n in top if n['componentData']['name']==name);self.assertEqual(n['bounds']['bounds'],'192 144 920 180');d=n['componentData']['data'];self.assertEqual((d['xPositionHandle'],d['yPositionHandle']),('Parameter 8','Parameter 5'))
        label=next(n for n in top if n['componentData']['name']=='Priority caption');self.assertEqual(label['componentData']['data']['text'],'Priority gain')
    def test_static_left_priority_ticks_without_extra_graph_labels(self):
        tree=json.loads((S/'TUI.json').read_text());page=tree['pageData'];top=page['tabs'][0]['componentDefinition']['componentsData']
        names={n['componentData']['name'] for n in top}
        definitions={d['key'] for d in page['componentDefinitions']['localComponentDefinitions']}
        self.assertNotIn('DSP threshold axis',names);self.assertNotIn('OnePageDspThresholdAxis',definitions)
        self.assertFalse(any(name.startswith('Priority gain level ') for name in names))
        self.assertFalse({'DSP threshold caption','Priority gain axis caption','DSP target range caption'} & names)
        # Execute the actual pure scale function and actual background tick block;
        # this remains standard-library-only, just like the filmstrip tests.
        source=(S.parents[3]/'mpc-skin/scripts/build_onepage_skin.py').read_text();generator=ast.parse(source)
        build=next(n for n in generator.body if isinstance(n,ast.FunctionDef) and n.name=='build')
        scale=[n for n in generator.body if (isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id in ['PRIORITY_PROFILE_AXIS_DB'] for t in n.targets)) or (isinstance(n,ast.FunctionDef) and n.name=='priority_axis_ticks')]
        tick_block=next(n for n in build.body if isinstance(n,ast.For) and isinstance(n.iter,ast.Call) and isinstance(n.iter.func,ast.Name) and n.iter.func.id=='priority_axis_ticks')
        class Draw:
            def __init__(self):self.labels=[]
            def line(self,*args,**kwargs):pass
            def text(self,position,text,**kwargs):self.labels.append((position,text,kwargs))
        draw=Draw();scope=dict(graphX=192,graphY=144,graphW=920,graphH=180,dr=draw,font=lambda *args:args)
        exec(compile(ast.Module(body=scale+[tick_block],type_ignores=[]),'<actual static axes>','exec'),scope)
        self.assertEqual(scope['PRIORITY_PROFILE_AXIS_DB'],18)
        self.assertEqual(scope['priority_axis_ticks'](144,180),[(18,144),(12,174),(6,204),(0,234),(-6,264),(-12,294),(-18,324)])
        w,h,rows=png_rows(S/'onepage-surface.png');self.assertEqual((w,h),(1280,628))
        self.assertEqual(len(draw.labels),7)
        for (target,y),left in zip(scope['priority_axis_ticks'](144,180),draw.labels):
            self.assertEqual((left[0],left[1]),((180,y),f'{target:+g}' if target else '0'))
            count=sum(rows[py][px*4:px*4+4]==bytes.fromhex('ad83ffff') for py in range(int(y)-11,int(y)+12) for px in range(142,181))
            self.assertGreater(count,0,'left dB tick is absent from permanent background pixels')
        # The user requested no right-hand dB scale and no left graph caption.
        for x0,x1,y0,y1 in [(1116,1144,133,336),(192,500,120,140),(954,1113,120,140)]:
            foreground=sum(rows[py][px*4:px*4+4] in [bytes.fromhex('ad83ffff'),bytes.fromhex('f0f1f7ff')] for py in range(y0,y1) for px in range(x0,x1))
            self.assertEqual(foreground,0,'removed graph label remains in background pixels')
    def test_generator_pixels_match_published_strips(self):
        # Run only the actual deterministic curve-generation block with a tiny
        # in-memory rectangle raster, avoiding Pillow and all unrelated artwork.
        case=self
        class Raster:
            def __init__(self,size):self.w,self.h=size;self.data=bytearray(self.w*self.h*4)
            def rectangle(self,bounds,fill):
                x0,y0,x1,y1=bounds;colour=bytes.fromhex(fill[1:])+bytes([255])
                for y in range(max(0,y0),min(self.h-1,y1)+1):
                    for x in range(max(0,x0),min(self.w-1,x1)+1):self.data[(y*self.w+x)*4:(y*self.w+x+1)*4]=colour
            def save(self,path):
                w,h,rows=png_rows(path);case.assertEqual((w,h),(self.w,self.h));case.assertEqual(b''.join(rows),bytes(self.data))
        class Image:
            @staticmethod
            def new(mode,size):case.assertEqual(mode,'RGBA');return Raster(size)
        class ImageDraw:
            @staticmethod
            def Draw(image):return image
        source=(S.parents[3]/'mpc-skin/scripts/build_onepage_skin.py').read_text();tree=ast.parse(source)
        blocks=[n for n in ast.walk(tree) if isinstance(n,ast.For) and isinstance(n.target,ast.Tuple) and any(isinstance(v,ast.Constant) and v.value=='onepage-curve-243-edgeguard.png' for v in ast.walk(n.iter))]
        self.assertEqual(len(blocks),1)
        exec(compile(ast.Module(body=blocks,type_ignores=[]),'<curve generator>','exec'),dict(Image=Image,ImageDraw=ImageDraw,out=S))
    def test_opaque_line_reaches_profile_coordinate_within_one_pixel(self):
        for filename in ['onepage-curve-243-edgeguard.png','onepage-curve-inactive-243-edgeguard.png']:
            w,h,rows=png_rows(S/filename);self.assertEqual((w,h),(5,180*243))
            opaque=[]
            for f in range(243):
                ys=[y for y in range(180) if rows[f*180+y][3]]
                if f in (0,242):self.assertFalse(ys,'out-of-view curve sentinel must be transparent')
                else:self.assertTrue(ys)
                self.assertTrue(all(rows[f*180+y][3]==rows[f*180+y][x*4+3] for y in range(180) for x in range(5)));opaque.append(ys)
            # Both the visible profile and editing handle use -18..18 dB.
            # Their values need not coincide for shelves or nonzero Tilt.
            for tick in range(18001):
                normalized=tick/18000;frame=1+math.floor(normalized*240+.5);xy=(1-normalized)*180
                self.assertLessEqual(min(abs(y-xy) for y in opaque[frame]),1.000001)
            for target_db in [-18,-12,-6,0,6,12,18]:
                monitor_db=target_db*240/242;normalized=(monitor_db+18)/36
                frame=math.floor(normalized*242+.5);target_y=(18-target_db)/36*180
                self.assertLessEqual(min(abs(y-target_y) for y in opaque[frame]),1.000001)
ROOT = Path(__file__).resolve().parents[2]
SKIN = ROOT / 'mpc/plugins/Focus DX/skins'
GUARDS = [
    ('Priority plot top guard', 'onepage-curve-guard-top.png', (184, 128, 936, 16)),
    ('Priority plot bottom guard', 'onepage-curve-guard-bottom.png', (184, 324, 936, 40)),
]
CURVE_IMAGES = {'onepage-curve-243-edgeguard.png', 'onepage-curve-inactive-243-edgeguard.png'}


def valid(handle, values):
    """Evaluate the documented discrete enabling law for boundary probes."""
    fields = handle.split('/')
    if fields[0] == 'IndexedEnabling':
        index, count = map(int, fields[1:3])
        value = values['/'.join(fields[3:])]
        return math.floor(max(0., min(1., value)) * (count - 1) + .5) == index
    if fields[0] == 'RangedEnabling':
        minimum, maximum, count = map(int, fields[1:4])
        value = values['/'.join(fields[4:])]
        index = math.floor(max(0., min(1., value)) * (count - 1) + .5)
        return minimum <= index <= maximum
    raise AssertionError('Unexpected visibility handle: ' + handle)


class PriorityCurveClipping(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree = json.loads((SKIN / 'TUI.json').read_text())
        page = cls.tree['pageData']
        cls.top = page['tabs'][0]['componentDefinition']['componentsData']
        cls.definitions = {item['key']: item['value'] for item in page['componentDefinitions']['localComponentDefinitions']}

    def test_both_colour_layers_hide_each_sentinel(self):
        for active, prefix in [(False, 'Inactive priority curve '), (True, 'Priority curve ')]:
            nodes = [n for n in self.top if n['componentData']['name'].startswith(prefix) and n['componentData']['type'].startswith('Tiled')]
            self.assertEqual(len(nodes), 184)
            for index, node in enumerate(nodes):
                bounds, data = node['bounds'], filmstrip(node, self.tree)
                self.assertEqual(bounds['version'], 2)
                self.assertEqual(bounds['showWhenDataModelInvalid'], 'Hide')
                self.assertEqual(bounds['acceptsHWFocus'], 'No')
                gates = bounds['additionalInvalidatingHandles']
                self.assertEqual(gates, [f'IndexedEnabling/{int(active)}/2/Parameter 10', f'RangedEnabling/1/241/243/Parameter {15+index}'])
                self.assertEqual(data['handleName'], f'Parameter {15+index}')
                self.assertEqual(data['numFrames'], 243)
                self.assertTrue(any(data['image'].startswith(Path(image).stem+'-tile-') for image in CURVE_IMAGES))
                for priority in (0., 1.):
                    for frame in range(243):
                        values = {'Parameter 10': priority, f'Parameter {15+index}': frame / 242.}
                        visible = all(valid(gate, values) for gate in gates)
                        self.assertEqual(visible, bool(priority) == active and 1 <= frame <= 241)

    def test_guard_pixels_exactly_restore_opaque_background(self):
        width, height, background = png_rows(SKIN / 'onepage-surface.png')
        self.assertEqual((width, height), (1280, 628))
        for _, image, (x, y, w, h) in GUARDS:
            mw, mh, rows = png_rows(SKIN / image)
            self.assertEqual((mw, mh), (w, h))
            for row in range(h):
                self.assertEqual(rows[row], background[y+row][x*4:(x+w)*4])
                self.assertTrue(all(alpha == 255 for alpha in rows[row][3::4]))
                # Even an opaque purple overflow across this entire row is
                # replaced exactly; no blend or approximate flat fill remains.
                fault = bytearray(bytes.fromhex('b69affff') * w)
                for pixel in range(w):
                    fault[pixel*4:pixel*4+4] = rows[row][pixel*4:pixel*4+4]
                self.assertEqual(bytes(fault), background[y+row][x*4:(x+w)*4])

    def test_guard_layering_focus_and_real_boolean_binding(self):
        curve_indices = [i for i, n in enumerate(self.top) if n['componentData']['type'].startswith('Tiledonepage_curve')]
        xy_indices = [i for i, n in enumerate(self.top) if n['componentData']['type'] == 'XYPad']
        self.assertEqual(len(curve_indices), 368)
        self.assertEqual(len(xy_indices), 2)
        for name, image, bounds in GUARDS:
            index, node = next((i, n) for i, n in enumerate(self.top) if n['componentData']['name'] == name)
            self.assertGreater(index, max(curve_indices))
            self.assertLess(index, min(xy_indices))
            self.assertEqual(node['bounds']['bounds'], ' '.join(map(str, bounds)))
            self.assertEqual(node['bounds']['acceptsHWFocus'], 'No')
            self.assertEqual(node['bounds']['showWhenDataModelInvalid'], 'Show')
            self.assertEqual(node['bounds']['whenVisible'], 'Always')
            self.assertEqual(node['bounds']['additionalInvalidatingHandles'], ['RangedEnabling/0/1/2/Parameter 10'])
            self.assertEqual(node['componentData']['data'], {'version': 1, 'handleName': 'Data'})
            self.assertEqual(node['handle remapping']['map'], [{'key': 'Data', 'value': 'Parameter 10'}])
            for priority in (0., .499, .5, 1.):
                self.assertTrue(valid(node['bounds']['additionalInvalidatingHandles'][0], {'Parameter 10': priority}))
            definition = self.definitions[node['componentData']['type']]
            self.assertEqual(definition['actions'], [])
            self.assertTrue(definition['ignoreMousePresses'])
            self.assertEqual(len(definition['componentsData']), 1)
            child = definition['componentsData'][0]
            self.assertEqual(child['componentData']['type'], 'Image')
            self.assertEqual(child['componentData']['data']['imageType'], 'Regular')
            self.assertEqual(child['componentData']['data']['image'], image)
            self.assertEqual(child['bounds']['acceptsHWFocus'], 'No')
            self.assertEqual(child['bounds']['showWhenDataModelInvalid'], 'Show')
            self.assertEqual(child['bounds']['bounds'], f'0 0 {bounds[2]} {bounds[3]}')
            # Guards occupy only the noninteractive plot gutters; the entire
            # XY editing rectangle remains clear, and the puck paints later.
            x, y, w, h = bounds
            self.assertTrue(y+h <= 144 or y >= 324)
            self.assertGreaterEqual(x, 184)
            self.assertLessEqual(x+w, 1120)

    def test_old_curve_names_are_unreferenced_and_unshipped(self):
        text = (SKIN / 'TUI.json').read_text()
        for filename in ['onepage-curve.png', 'onepage-curve-inactive.png']:
            self.assertNotIn('"' + filename + '"', text)
            self.assertFalse((SKIN / filename).exists())



if __name__=='__main__':unittest.main()
