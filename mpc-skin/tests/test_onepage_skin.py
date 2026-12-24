from pathlib import Path
import json,unittest
S=Path(__file__).resolve().parents[2]/'mpc/plugins/Focus DX/skins'
def walk(v):
    if isinstance(v,dict):
        yield v
        for x in v.values():yield from walk(x)
    elif isinstance(v,list):
        for x in v:yield from walk(x)
class OnePageSkin(unittest.TestCase):
    def setUp(self):
        self.tree=json.loads((S/'TUI.json').read_text());self.tabs=self.tree['pageData']['tabs'];self.nodes=list(walk(self.tree));self.top=self.tabs[0]['componentDefinition']['componentsData']
    def test_everything_is_on_one_page(self):
        self.assertEqual(len(self.tabs),1);self.assertEqual(self.tabs[0]['tabName'],'Focus DX')
        handles={n['value'] for n in self.nodes if n.get('key')=='Data' and isinstance(n.get('value'),str)}
        self.assertTrue({f'Parameter {i}' for i in [0,1,2,3,4,6,7,9,10,11,12,199,384]}<=handles)
        pad=next(n['componentData']['data'] for n in self.top if n['componentData']['type']=='XYPad');self.assertEqual((pad['xPositionHandle'],pad['yPositionHandle']),('Parameter 8','Parameter 5'))
    def test_meter_color_and_bindings(self):
        definitions={n['key']:n['value'] for n in self.tree['pageData']['componentDefinitions']['localComponentDefinitions']}
        tracks=[n for n in self.nodes if n.get('componentData',{}).get('name','').endswith(' track')]
        self.assertEqual(len(tracks),4)
        self.assertEqual({n['componentData']['data']['handleName'] for n in tracks},{'Parameter 13','Parameter 14','Parameter 385','Parameter 386'})
        for track in tracks:
            monitor=track['componentData']['data']['handleName']
            self.assertEqual(track['handle remapping']['map'],[])
            definition=definitions[track['componentData']['type']]
            self.assertEqual(definition['backgroundData']['unfocussed']['colour'],'ff0c1421')
            self.assertEqual(track['bounds']['showWhenDataModelInvalid'],'Show')
            self.assertNotIn('additionalInvalidatingHandles',track['bounds'])
            layers=definition['componentsData'];self.assertEqual(len(layers),49)
            for layer in layers:
                d=layer['componentData']['data'];name=layer['componentData']['name']
                if name.endswith('instant peak'):
                    self.assertEqual(layer['bounds']['additionalInvalidatingHandles'],['RangedEnabling/1/4095/4096/'+monitor])
                    self.assertEqual(layer['componentData']['type'],'Meter')
                    self.assertEqual((d['peakHoldHandle'],d['peakHoldSize'],d['peakHoldColour']),(monitor,1,'fff4f7ff'))
                else:
                    segment=int(name.split()[-1])
                    self.assertEqual(layer['bounds']['additionalInvalidatingHandles'],[f'RangedEnabling/{max(1,segment*50)}/2400/2401/'+monitor])
                    self.assertEqual(d['handleName'],monitor)
                    shape=definitions[layer['componentData']['type']]
                    self.assertEqual(shape['componentsData'],[])
                    colour='ffff7580' if segment>=40 else 'ffffa75a' if segment>=38 else 'ffffd95a' if segment>=36 else 'ff55b4ff' if name.startswith('Input') else 'ffc2a5ff'
                    self.assertEqual(shape['backgroundData']['unfocussed']['colour'],colour)
    def test_top_level_bounds_and_single_qlink_map(self):
        for n in self.top:
            x,y,w,h=map(float,n['bounds']['bounds'].split());self.assertGreaterEqual(min(x,y,w,h),0);self.assertLessEqual(x+w,1280);self.assertLessEqual(y+h,628)
        q=json.loads((S/'Q-Links.json').read_text());maps=q['Screen Mode Q-Links']['map'];self.assertEqual(len(maps),1);self.assertEqual((maps[0]['Tab'],maps[0]['SubTab']),(1,1));self.assertEqual(set(maps[0]['Q-Links'].values())-{-1},set([0,1,2,3,4,6,7,9,10,12,384]))
    def test_analyzer_and_curve_are_below_touch_surface(self):
        pad=next(i for i,n in enumerate(self.top) if n['componentData']['name']=='Priority frequency / gain');curves=[i for i,n in enumerate(self.top) if n['componentData']['name'] in ('Priority curve layer','Inactive priority curve layer')];self.assertEqual(len(curves),2)
        for kind in ['Input','Processed']:
            nodes=[(i,n) for i,n in enumerate(self.top) if n['componentData']['name'].startswith(kind+' spectrum ')];self.assertEqual(len(nodes),92)
            for i,n in nodes:self.assertLess(i,min(curves));self.assertEqual(n['bounds']['additionalInvalidatingHandles'],['RangedEnabling/1/2/3/Parameter 199','RangedEnabling/1/4095/4096/'+n['componentData']['data']['handleName']])
        self.assertLess(max(curves),pad)
    def test_requested_switches_and_tilt_wheel(self):
        definitions={n['key']:n['value'] for n in self.tree['pageData']['componentDefinitions']['localComponentDefinitions']}
        for name in ['Knee','AutoGain','Priority']:
            component=definitions['OnePage'+name+'Switch'];buttons=[n for n in walk(component) if n.get('componentData',{}).get('type')=='Button'];self.assertEqual(len(buttons),1);data=buttons[0]['componentData']['data'];self.assertEqual((data['buttonId'],data['numButtonsInGroup']),(1,1))
        wheel=definitions['OnePageTiltWheel'];nodes=list(walk(wheel))
        for child in wheel['componentsData']:
            kind=child['componentData']['type']
            if kind in definitions:nodes.extend(walk(definitions[kind]))
        self.assertFalse(any(n.get('text') in ('DARKER','BRIGHTER') for n in nodes))
        for kind in ['OnePageTiltLowShelfIcon','OnePageTiltHighShelfIcon']:
            self.assertTrue(definitions[kind]['componentsData'])
            self.assertFalse(any(isinstance(n.get('image'),str) and n['image'].endswith('.png') for n in walk(definitions[kind])))
        slider=next(n['componentData']['data'] for n in nodes if n.get('componentData',{}).get('type')=='Slider');self.assertEqual((slider['sliderType'],slider['direction'],slider['version']),('TrackAndThumb','Horizontal',3));self.assertTrue(slider['thumbTrackVisible']);self.assertEqual(slider['thumbImage'],'onepage-fader-cap.png');self.assertEqual(slider['revealedImage'],'')
    def test_gain_caps_keep_meter_bounds(self):
        definitions={n['key']:n['value'] for n in self.tree['pageData']['componentDefinitions']['localComponentDefinitions']}
        for name in ['Input','Output']:
            children=definitions['OnePage'+name+'Strip']['componentsData'];cap=next(n for n in children if n['componentData']['name']==name+' gain cap');x,y,w,h=map(int,cap['bounds']['bounds'].split());drag=definitions[cap['componentData']['type']]['componentsData'][-1];self.assertEqual(drag['componentData']['data']['dragOrientation'],'Vertical');self.assertEqual(drag['bounds']['bounds'],'0 0 56 360')
            for meter in [n for n in children if n['componentData']['name'].endswith(' track')]:
                mx,my,mw,mh=map(int,meter['bounds']['bounds'].split());self.assertGreaterEqual(my,y);self.assertLessEqual(my+mh,y+h);self.assertTrue(x<=mx and mx+mw<=x+w)
        auto=next(n for n in self.top if n['componentData']['name']=='Auto Gain');mix=next(n for n in self.top if n['componentData']['name']=='Mix')
        _,ay,_,ah=map(int,auto['bounds']['bounds'].split());mixx,miy,miw,mih=map(int,mix['bounds']['bounds'].split())
        self.assertGreaterEqual(ay-(miy+mih),16)
    def test_header_group_is_centered_with_even_control_and_shape_spacing(self):
        definitions={n['key']:n['value'] for n in self.tree['pageData']['componentDefinitions']['localComponentDefinitions']}
        bounds=[]
        for name,expected in [('Quick Match',(300,14,112,44)),('Priority Shape',(444,18,156,36)),('Priority On/Off',(632,14,204,44)),('Bypass',(868,14,112,44))]:
            node=next(n for n in self.top if n['componentData']['name']==name)
            actual=tuple(map(int,node['bounds']['bounds'].split()))
            self.assertEqual(actual,expected);bounds.append(actual)
        self.assertEqual((bounds[0][0]+bounds[-1][0]+bounds[-1][2])/2,640)
        self.assertEqual([bounds[i+1][0]-(bounds[i][0]+bounds[i][2]) for i in range(3)],[32,32,32])
        self.assertEqual({y+h/2 for x,y,w,h in bounds},{36})
        for name in ['Priority Shape','Priority Shape disabled']:
            node=next(n for n in self.top if n['componentData']['name']==name)
            self.assertEqual(node['bounds']['bounds'],'444 18 156 36')
            entries=definitions[node['componentData']['type']]['componentsData']
            self.assertEqual({n['bounds']['bounds'] for n in entries if n['componentData']['type']!='Focus'},{f'{x} 0 48 36' for x in [0,54,108]})
        self.assertEqual(self.tabs[0]['qlinkBoundsData'][2],'298 12 684 48')
    def test_knob_faces_and_readouts_accept_drag(self):
        definitions={n['key']:n['value'] for n in self.tree['pageData']['componentDefinitions']['localComponentDefinitions']}
        for name in ['Speed','Threshold','Mix']:
            with self.subTest(control=name):
                parent=next(n for n in self.top if n['componentData']['name']==name)
                children=definitions[parent['componentData']['type']]['componentsData']
                art=next(n for n in children if n['componentData']['type']=='Knob' and n['componentData']['data']['knobType']=='GenericNoLabel')
                x,y,w,h=map(float,art['bounds']['bounds'].split())
                points=[(x+w*.25,y+h*.5),(x+w*.5,y+h*.5),(x+w*.75,y+h*.5),(x+w*.5,y+h*.25),(x+w*.5,y+h*.75)]
                for child in children:
                    if child['componentData']['name'] in ['value','unit']:
                        lx,ly,lw,lh=map(float,child['bounds']['bounds'].split())
                        points.extend([(lx+lw*.25,ly+lh*.5),(lx+lw*.5,ly+lh*.5),(lx+lw*.75,ly+lh*.5)])
                for px,py in points:
                    hit=next(n for n in reversed(children) if (lambda r:r[0]<=px<r[0]+r[2] and r[1]<=py<r[1]+r[3])(list(map(float,n['bounds']['bounds'].split()))))
                    data=hit['componentData']
                    self.assertIn(data['type'],['Knob','Slider'],'The face/readout intercepts touch without editing the knob')
                    self.assertEqual(data['data']['handleName'],'Invert/Parameter 1' if name=='Threshold' else 'Data')
                    self.assertEqual(data['data'].get('dragOrientation',data['data'].get('direction')),'Vertical')
    def test_threshold_touch_direction_keeps_physical_readout(self):
        definitions={n['key']:n['value'] for n in self.tree['pageData']['componentDefinitions']['localComponentDefinitions']}
        children=definitions['OnePageThresholdLarge']['componentsData']
        controls=[n['componentData']['data'] for n in children if n['componentData']['type']=='Knob']
        self.assertEqual(len(controls),2)
        self.assertTrue(all(c['handleName']=='Invert/Parameter 1' for c in controls))
        native=next(c for c in controls if c['knobType']=='GenericNoLabel')
        self.assertEqual((native['version'],native['polarity']),(5,'UniPolar'))
        self.assertNotIn('invert',native,'Threshold reverses only its handle, not the native knob twice')
        readout=next(n['componentData']['data'] for n in children if n['componentData']['name']=='value')
        self.assertEqual((readout['type'],readout['handleName']),('Value','Data'))
        parent=next(n for n in self.top if n['componentData']['name']=='Threshold')
        self.assertEqual(parent['handle remapping']['map'],[{'key':'Data','value':'Parameter 1'}])
if __name__=='__main__':unittest.main()
