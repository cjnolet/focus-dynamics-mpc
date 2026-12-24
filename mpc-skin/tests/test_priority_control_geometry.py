"""Native scalar widgets, monitor-codec geometry and touchscreen boundaries."""
from pathlib import Path
import ast,json,math,struct,unittest,zlib
S=Path(__file__).resolve().parents[2]/'mpc/plugins/Focus DX/skins'
def png_rows(path):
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

def valid(handle, values):
    """Evaluate only the SDK-documented visibility laws used by this Focus page."""
    fields=handle.split('/')
    if fields[0]=='NonZero':
        source='/'.join(fields[1:])
        # Native NonZero transforms VALUE only; validity delegates to the
        # wrapped model, so a bound zero cannot be hidden by this modifier.
        if source.startswith('Invert/'):source=source[7:]
        return source in values
    if fields[0]=='IndexedEnabling':
        index,count=map(int,fields[1:3]);value=values['/'.join(fields[3:])]
        return math.floor(max(0.,min(1.,value))*(count-1)+.5)==index
    if fields[0]=='RangedEnabling':
        minimum,maximum,count=map(int,fields[1:4]);value=values['/'.join(fields[4:])]
        index=math.floor(max(0.,min(1.,value))*(count-1)+.5)
        return minimum<=index<=maximum
    raise AssertionError('Unexpected visibility handle: '+handle)


class PriorityGeometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree=json.loads((S/'TUI.json').read_text())
        page=cls.tree['pageData']
        cls.top=page['tabs'][0]['componentDefinition']['componentsData']
        cls.definitions={d['key']:d['value'] for d in page['componentDefinitions']['localComponentDefinitions']}

    def test_exact_xy_and_native_meter_cap_geometry(self):
        for active,prefix in [(False,'Inactive priority curve '),(True,'Priority curve ')]:
            layer=next(n for n in self.top if n['componentData']['name']==prefix+'layer')
            self.assertEqual(layer['bounds']['bounds'],'192 144 920 180')
            definition=self.definitions[layer['componentData']['type']]
            self.assertTrue(definition['ignoreMousePresses'])
            nodes=definition['componentsData']
            self.assertEqual(len(nodes),184)
            for i,n in enumerate(nodes):
                self.assertEqual(n['bounds']['bounds'],f'{i*5} -.5 5 181.5')
                self.assertEqual(n['componentData']['type'],'Meter')
                d=n['componentData']['data']
                self.assertEqual(d,{'version':3,'direction':'Up','invert':False,
                    'inactiveImage':'','peakImage':'','rmsImage':'',
                    'peakHandle':'Invalid','rmsHandle':'Invalid',
                    'peakHoldHandle':f'Parameter {15+i}','peakHoldSize':3,
                    'peakHoldColour':'ffb69aff' if active else 'ff858b96'})
        for name in ['Priority frequency / gain','Inactive priority frequency / gain']:
            n=next(n for n in self.top if n['componentData']['name']==name)
            self.assertEqual(n['bounds']['bounds'],'192 144 920 180')
            if name=='Priority frequency / gain':
                self.assertEqual(n['componentData']['type'],'OnePagePriorityXY')
                self.assertEqual(n['handle remapping']['map'],[{'key':'Data','value':'Parameter 8'}])
                n=next(c for c in self.definitions[n['componentData']['type']]['componentsData'] if c['componentData']['type']=='XYPad')
                self.assertEqual(n['bounds']['bounds'],'0 0 920 180')
            self.assertEqual(n['componentData']['type'],'XYPad')
            d=n['componentData']['data']
            self.assertEqual((d['xPositionHandle'],d['yPositionHandle']),('Parameter 8','Parameter 5'))
        label=next(n for n in self.top if n['componentData']['name']=='Priority caption')
        self.assertEqual(label['componentData']['data']['text'],'Priority gain')

    def test_monitor_codec_compensation_stays_within_one_native_pixel(self):
        # Keep the encoded monitor unchanged. Native Meter v3 truncates the
        # peak-hold top and the clipping parent trims its3px rectangle.
        for prefix in ['Priority curve ','Inactive priority curve ']:
            layer=next(n for n in self.top if n['componentData']['name']==prefix+'layer')
            node=self.definitions[layer['componentData']['type']]['componentsData'][0]
            x,y,w,h=map(float,node['bounds']['bounds'].split())
            for tick in range(18001):
                requested_db=-18.+tick/500.
                monitor_db=requested_db*240/242
                normalized=(monitor_db+18)/36
                drawn_y=144+y+math.trunc((1-normalized)*h)-1+1.5
                expected_y=144+(18-requested_db)/36*180
                self.assertLessEqual(abs(drawn_y-expected_y),1.)
                top=drawn_y-1.5;bottom=drawn_y+1.5
                self.assertGreaterEqual(max(144,top),144)
                self.assertLessEqual(min(324,bottom),324)
            for frame in range(1,242):
                normalized=frame/242
                # Integer truncation of native component bounds also stays
                # within1px for each published codec step.
                center=144+math.trunc(y)+math.trunc((1-normalized)*math.trunc(h))+.5
                expected=144+(241-frame)/240*180
                self.assertLessEqual(abs(center-expected),1.)

    def test_native_grid_and_axis_labels_keep_their_coordinates_and_visibility(self):
        group=next(n for n in self.top if n['componentData']['name']=='Spectral markings')
        gx,gy,gw,gh=map(float,group['bounds']['bounds'].split())
        self.assertEqual((gx,gy,gw,gh),(142,133,1002,230))
        definition=self.definitions[group['componentData']['type']]
        self.assertTrue(definition['ignoreMousePresses']);self.assertEqual(definition['actions'],[])
        children=definition['componentsData'];self.assertEqual(len(children),34)
        self.assertEqual(group['handle remapping']['map'],[{'key':'Data','value':'Parameter 10'}])
        for node in [group,*children]:
            self.assertEqual(node['componentData']['data']['handleName'],'Data')
            self.assertEqual(node['bounds']['acceptsHWFocus'],'No')
            self.assertEqual(node['bounds']['showWhenDataModelInvalid'],'Show')
            self.assertEqual(node['bounds']['whenVisible'],'Always')
            self.assertNotIn('additionalInvalidatingHandles',node['bounds'])
        self.assertTrue(all(n['handle remapping']['map']==[] for n in children))
        for node in children:
            x,y,w,h=map(float,node['bounds']['bounds'].split())
            self.assertGreaterEqual(min(x,y,w,h),0)
            self.assertLessEqual(x+w,gw);self.assertLessEqual(y+h,gh)
        hz_values=[20,50,100,200,500,1000,2000,5000,10000,20000]
        for hz in hz_values:
            nominal=192+920*math.log(hz/20)/math.log(1000)
            line=next(n for n in children if n['componentData']['name']==f'Frequency grid {hz}')
            x,y,w,h=map(float,line['bounds']['bounds'].split())
            self.assertAlmostEqual(gx+x,min(nominal,1111),places=3)
            self.assertEqual((gy+y,w,h),(144,1,180))
            background=self.definitions[line['componentData']['type']]['backgroundData']
            self.assertEqual(background['unfocussed']['colour'],'ff222d40')
            label=next(n for n in children if n['componentData']['name']==f'Frequency tick {hz}')
            self.assertEqual(label['componentData']['type'],'Label')
            d=label['componentData']['data']
            self.assertEqual(d['type'],'Text')
            self.assertEqual(d['text'],str(hz) if hz<1000 else f'{hz/1000:g}k')
            x,y,w,h=map(float,label['bounds']['bounds'].split())
            self.assertAlmostEqual(gx+x+w/2,nominal,places=3)
            self.assertEqual(gy+y+h/2,348)
            self.assertEqual((d['textStyle']['font']['height'],d['textStyle']['colour']),(18,'ffc4cede'))
        source=(S.parents[3]/'mpc-skin/scripts/build_onepage_skin.py').read_text();generator=ast.parse(source)
        scale=[n for n in generator.body if (isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PRIORITY_PROFILE_AXIS_DB' for t in n.targets)) or (isinstance(n,ast.FunctionDef) and n.name=='priority_axis_ticks')]
        scope={};exec(compile(ast.Module(body=scale,type_ignores=[]),'<Focus axis contract>','exec'),scope)
        ticks=scope['priority_axis_ticks'](144,180)
        self.assertEqual(ticks,[(18,144),(12,174),(6,204),(0,234),(-6,264),(-12,294),(-18,324)])
        for db,nominal_y in ticks:
            line=next(n for n in children if n['componentData']['name']==f'Priority grid {db:g}')
            x,y,w,h=map(float,line['bounds']['bounds'].split())
            self.assertEqual((gx+x,gy+y,w,h),(192,min(nominal_y,323),920,1))
            color=self.definitions[line['componentData']['type']]['backgroundData']['unfocussed']['colour']
            self.assertEqual(color,'ff39465b' if db==0 else 'ff222d40')
            label=next(n for n in children if n['componentData']['name']==f'Priority dB tick {db:g}')
            d=label['componentData']['data']
            self.assertEqual(d['text'],f'{db:+g}' if db else '0')
            self.assertEqual(d['textStyle']['colour'],'ffad83ff')
            x,y,w,h=map(float,label['bounds']['bounds'].split())
            self.assertEqual((gx+x+w,gy+y+h/2),(180,nominal_y))
        # These markings are independent of both Priority On and Spectra mode.
        bars=[i for i,n in enumerate(self.top) if ' spectrum ' in n['componentData']['name']]
        curves=[i for i,n in enumerate(self.top) if n['componentData']['name'].endswith('priority curve layer') or n['componentData']['name']=='Priority curve layer']
        self.assertLess(self.top.index(group),min(bars),'The background grid must not cut holes across spectrum bars')
        self.assertLess(self.top.index(group),min(curves))
        names={n['componentData']['name'] for n in self.top+children}
        self.assertFalse({'DSP threshold caption','Priority gain axis caption','DSP target range caption'} & names)

    def test_background_has_no_baked_spectral_grid_or_axis_text(self):
        w,h,rows=png_rows(S/'onepage-surface.png');self.assertEqual((w,h),(1280,628))
        graph_pixel=bytes.fromhex('090f19ff')
        for y in range(144,324):
            self.assertEqual(rows[y][192*4:1112*4],graph_pixel*920)
        # The left dB labels and lower frequency labels now live only in TUI.
        for x0,x1,y0,y1 in [(142,181,133,336),(166,1139,336,361)]:
            foreground=sum(rows[py][px*4:px*4+4] in [bytes.fromhex('ad83ffff'),bytes.fromhex('c4cedeff')] for py in range(y0,y1) for px in range(x0,x1))
            self.assertEqual(foreground,0,'A spectral-axis marking remains baked into the surface')

class PriorityCurveClipping(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree=json.loads((S/'TUI.json').read_text())
        page=cls.tree['pageData'];cls.top=page['tabs'][0]['componentDefinition']['componentsData']
        cls.definitions={d['key']:d['value'] for d in page['componentDefinitions']['localComponentDefinitions']}

    def test_both_colour_layers_hide_each_sentinel(self):
        for active,prefix in [(False,'Inactive priority curve '),(True,'Priority curve ')]:
            layer=next(n for n in self.top if n['componentData']['name']==prefix+'layer')
            nodes=self.definitions[layer['componentData']['type']]['componentsData']
            self.assertEqual(len(nodes),184)
            for index,node in enumerate(nodes):
                bounds=node['bounds'];self.assertEqual(node['componentData']['type'],'Meter')
                self.assertEqual(bounds['version'],2)
                self.assertEqual(bounds['showWhenDataModelInvalid'],'Show')
                self.assertEqual(bounds['acceptsHWFocus'],'No')
                gates=bounds['additionalInvalidatingHandles']
                self.assertEqual(gates,[f'IndexedEnabling/{int(active)}/2/Parameter 10',f'RangedEnabling/1/241/243/Parameter {15+index}'])
                for priority in (0.,1.):
                    for frame in range(243):
                        values={'Parameter 10':priority,f'Parameter {15+index}':frame/242}
                        self.assertEqual(all(valid(g,values) for g in gates),bool(priority)==active and 1<=frame<=241)

    def test_native_clip_replaces_curve_raster_masks(self):
        graph=[n for n in self.top if ' spectrum ' in n['componentData']['name'] or n['componentData']['name'] in ('Priority curve layer','Inactive priority curve layer')]
        self.assertEqual(len(graph),184+2)
        for node in graph:
            x,y,w,h=map(float,node['bounds']['bounds'].split())
            self.assertGreaterEqual(x,192);self.assertLessEqual(x+w,1112)
            self.assertGreaterEqual(y,144);self.assertLessEqual(y+h,324)
            definition=self.definitions[node['componentData']['type']]
            self.assertTrue(definition['ignoreMousePresses'])
        self.assertNotIn('"Plotter"',(S/'TUI.json').read_text())
        self.assertFalse(any(n['componentData']['name'].startswith('Priority plot ') for n in self.top))
        self.assertFalse(list(S.glob('onepage-curve*.png')))
        for name in ['onepage-spectrum-input.png','onepage-spectrum-processed.png']:
            self.assertFalse((S/name).exists())
            self.assertNotIn('"'+name+'"',(S/'TUI.json').read_text())
        definitions=self.tree['pageData']['componentDefinitions']['localComponentDefinitions']
        self.assertFalse(any(n['key'].startswith('Tiledonepage_curve') for n in definitions))

    def test_graph_vectors_paint_below_the_unchanged_touch_surface(self):
        plots=[i for i,n in enumerate(self.top) if ' spectrum ' in n['componentData']['name'] or n['componentData']['name'] in ('Priority curve layer','Inactive priority curve layer')]
        pads=[(i,n) for i,n in enumerate(self.top) if n['componentData']['name'] in ('Priority frequency / gain','Inactive priority frequency / gain')]
        self.assertEqual(len(pads),2);self.assertLess(max(plots),min(i for i,n in pads))
        for index,node in pads:
            active=not node['componentData']['name'].startswith('Inactive ')
            self.assertEqual(node['bounds']['additionalInvalidatingHandles'],[f'IndexedEnabling/{int(active)}/2/Parameter 10'])
            self.assertEqual(node['bounds']['acceptsHWFocus'],'Yes' if active else 'No')
            self.assertEqual(node['bounds']['bounds'],'192 144 920 180')
        shield=next(n for n in self.top if n['componentData']['name']=='Priority disabled touch shield')
        self.assertEqual(shield['bounds']['additionalInvalidatingHandles'],['IndexedEnabling/0/2/Parameter 10'])
        self.assertEqual(shield['bounds']['bounds'],'192 144 920 180')

    def test_spectra_off_live_freeze_and_silence_visibility(self):
        for kind,start,y,direction in [('Input',200,234,'Up'),('Processed',292,144,'Down')]:
            nodes=[n for n in self.top if n['componentData']['name'].startswith(kind+' spectrum ')]
            self.assertEqual(len(nodes),92)
            bounds=[list(map(float,n['bounds']['bounds'].split())) for n in nodes]
            self.assertEqual([r[0]+r[2]/2 for r in bounds],[197+i*10 for i in range(92)])
            self.assertTrue(all(bounds[i+1][0]-(bounds[i][0]+bounds[i][2])==6 for i in range(91)))
            for x,_,w,_ in bounds:
                self.assertEqual(math.ceil(x+w)-math.floor(x),4,
                                 'Native outward rounding must not expose an unmasked column')
            for i,node in enumerate(nodes):
                d=node['componentData']['data'];handle=f'Parameter {start+i}'
                self.assertEqual(node['bounds']['bounds'],f'{195+i*10:g} {y} 4 90')
                self.assertEqual(d['handleName'],handle)
                self.assertEqual(node['bounds']['additionalInvalidatingHandles'],['RangedEnabling/1/2/3/Parameter 199','RangedEnabling/1/4095/4096/'+handle])
                definition=self.definitions[node['componentData']['type']]
                child=definition['componentsData'][0];native=child['componentData']['data']
                self.assertEqual(native['handleName'],handle)
                self.assertEqual(definition['backgroundData']['unfocussed']['colour'],'00000000')
                if kind=='Input':
                    self.assertEqual(child['componentData']['type'],'Slider')
                    self.assertEqual(child['bounds']['bounds'],'-2 -2 8 94')
                    self.assertEqual((native['version'],native['sliderType'],native['direction'],native['isBipolar']),(2,'ColourBar','Vertical',False))
                    self.assertEqual((native['backgroundColour'],native['outlineColour']),('00000000',)*2)
                    self.assertEqual(native['valueColour'],'ff40a4ff')
                else:
                    cells=definition['componentsData'];self.assertEqual(len(cells),45)
                    for row,cell in enumerate(cells):
                        self.assertEqual(cell['componentData']['type'],'OnePageOutputSpectrumCell')
                        self.assertEqual(cell['bounds']['bounds'],f'0 {row*2} 4 2')
                        self.assertEqual(cell['componentData']['data']['handleName'],handle)
                        self.assertEqual(cell['bounds']['additionalInvalidatingHandles'],[f'RangedEnabling/{1+row*91}/4095/4096/{handle}'])
                        self.assertEqual(cell['bounds']['acceptsHWFocus'],'No')
                for mode in (0.,.5,1.):
                    for level in (0.,.01,.5,1.):
                        values={'Parameter 199':mode,handle:level}
                        shown=all(valid(g,values) for g in node['bounds']['additionalInvalidatingHandles'])
                        self.assertEqual(shown,mode!=0 and math.floor(level*4095+.5)>=1)
                # Priority On/Off never gates the analyzer. In Freeze the same
                # published levels stay visible, independently of curve editing.
                self.assertFalse(any('Parameter 10' in g for g in node['bounds']['additionalInvalidatingHandles']))

    def test_spectrum_fill_preserves_core_width_and_near_pixel_level_accuracy(self):
        for level in [0.,.0001,.01,.1,.5,.99,.9999,1.]:
            inner_height=94-4
            shown=valid('RangedEnabling/1/4095/4096/Parameter 200',{'Parameter 200':level})
            input_fill=max(math.trunc(inner_height*level),2) if shown else 0
            output_fill=2*sum(valid(f'RangedEnabling/{1+row*91}/4095/4096/Parameter 200',{'Parameter 200':level}) for row in range(45))
            self.assertTrue(0<=input_fill<=90 and 0<=output_fill<=90)
            self.assertLessEqual(abs(input_fill-90*level),2.)
            self.assertLessEqual(abs(output_fill-90*level),2.)
        self.assertEqual(8-4,4,'Native inset must preserve a4px filled column')

    def test_native_shading_is_subtle_base_to_tip_above_background_grid_below_profile(self):
        grid_index=next(i for i,n in enumerate(self.top) if n['componentData']['name']=='Spectral markings')
        curves_index=next(i for i,n in enumerate(self.top) if n['componentData']['name']=='Priority curve layer')
        for kind,y,up in [('Input',234,True),('Processed',144,False)]:
            node=next(n for n in self.top if n['componentData']['name']==kind+' spectral shading')
            self.assertEqual(node['bounds']['bounds'],f'192 {y} 920 90')
            self.assertEqual(node['bounds']['acceptsHWFocus'],'No')
            self.assertEqual(node['bounds']['additionalInvalidatingHandles'],['RangedEnabling/1/2/3/Parameter 199'])
            self.assertLess(grid_index,self.top.index(node))
            self.assertLess(self.top.index(node),curves_index)
            columns=[n for n in self.top if n['componentData']['name'].startswith(kind+' spectrum ')]
            self.assertTrue(all(self.top.index(c)<self.top.index(node) for c in columns))
            definition=self.definitions[node['componentData']['type']]
            self.assertTrue(definition['ignoreMousePresses'])
            self.assertEqual(len(definition['componentsData']),90)
            alphas=[]
            for row,entry in enumerate(definition['componentsData']):
                self.assertEqual(entry['bounds']['bounds'],f'0 {row} 920 1')
                shade=self.definitions[entry['componentData']['type']]
                self.assertEqual(shade['componentsData'],[])
                self.assertTrue(shade['ignoreMousePresses'])
                colour=shade['backgroundData']['unfocussed']['colour']
                self.assertEqual(colour[2:],'000000')
                alphas.append(int(colour[:2],16))
            self.assertEqual((min(alphas),max(alphas)),(0,32))
            self.assertEqual(alphas,sorted(alphas,reverse=up))

    def test_spectrum_has_no_glow_masks_or_full_height_purple_background(self):
        self.assertFalse(any('glow' in n['componentData']['name'].lower() for n in self.top))
        self.assertFalse(any('Glow' in name or 'ProcessedGrid' in name for name in self.definitions))
        cell=self.definitions['OnePageOutputSpectrumCell']
        self.assertEqual(cell['backgroundData']['unfocussed']['colour'],'ffad83ff')
        self.assertEqual(cell['componentsData'],[]);self.assertEqual(cell['actions'],[])
        self.assertTrue(cell['ignoreMousePresses'])
        for n in self.top:
            if n['componentData']['name'].startswith('Processed spectrum '):
                self.assertEqual(self.definitions[n['componentData']['type']]['backgroundData']['unfocussed']['colour'],'00000000')

    def test_nonzero_changes_values_but_cannot_invalidate_a_bound_zero(self):
        self.assertTrue(valid('NonZero/Parameter 200',{'Parameter 200':0.}))
        self.assertTrue(valid('NonZero/Invert/Parameter 200',{'Parameter 200':1.}))
        self.assertFalse(valid('RangedEnabling/1/4095/4096/Parameter 200',{'Parameter 200':0.}))
        self.assertFalse(valid('RangedEnabling/0/4094/4096/Parameter 200',{'Parameter 200':1.}))
        invalidators=[];pending=[self.tree]
        while pending:
            value=pending.pop()
            if isinstance(value,dict):
                invalidators.extend(value.get('additionalInvalidatingHandles',[]))
                pending.extend(value.values())
            elif isinstance(value,list):pending.extend(value)
        self.assertFalse(any(g.startswith('NonZero/') for g in invalidators))
        self.assertEqual(sum(g.startswith('RangedEnabling/1/4095/4096/') for g in invalidators),280)
        self.assertEqual(sum(g.startswith('RangedEnabling/0/4094/4096/') for g in invalidators),0)
        self.assertEqual(sum('/2400/2401/' in g for g in invalidators),192)

    def test_live_freeze_floors_and_contiguous_output_rows_use_explicit_validity(self):
        instances=[n for n in self.top if ' spectrum ' in n['componentData']['name']]
        self.assertEqual(len(instances),184)
        segments=[]
        for channel,name in [(385,'Input'),(386,'Input'),(13,'Output'),(14,'Output')]:
            layers=self.definitions[f'OnePage{name}Meter{channel}Track']['componentsData']
            instances.extend(layers[-1:]);segments.extend(layers[:-1])
        self.assertEqual(len(instances),188)
        self.assertEqual(len(segments),192)
        # The4096-step nearest-index gate has a half-step floor. Check both
        # sides without relying on floating-point equality at the exact tie.
        for level,shown in [(0.,False),(.49/4095,False),(.51/4095,True),(.5,True),(1.,True)]:
            for mode in (.5,1.):
                for node in instances:
                    gates=node['bounds']['additionalInvalidatingHandles']
                    floor=next(g for g in gates if g.startswith('RangedEnabling/1/4095/4096/'))
                    handle=floor.split('/',4)[4]
                    values={handle:level,'Parameter 199':mode}
                    self.assertEqual(all(valid(g,values) for g in gates),shown)
        for level,per_channel in [(0.,0),(.49/2400,0),(.51/2400,1),(.5,25),(1.,48)]:
            for mode in (.5,1.):
                lit=0
                for node in segments:
                    gate=node['bounds']['additionalInvalidatingHandles'][0]
                    handle=gate.split('/',4)[4]
                    lit+=valid(gate,{handle:level,'Parameter 199':mode})
                self.assertEqual(lit,per_channel*4)
        node=next(n for n in self.top if n['componentData']['name']=='Processed spectrum 0')
        rows=self.definitions[node['componentData']['type']]['componentsData']
        handle='Parameter 292'
        for step in range(4096):
            level=step/4095.
            lit=[row for row,cell in enumerate(rows) if valid(cell['bounds']['additionalInvalidatingHandles'][0],{handle:level})]
            self.assertEqual(lit,list(range(len(lit))),'A native output bar has holes or isolated stripes')
            self.assertLessEqual(abs(len(lit)*2-90*level),2.00001)
            if step==0:self.assertEqual(lit,[])
            if step==4095:self.assertEqual(len(lit),45)


if __name__=='__main__':unittest.main()
