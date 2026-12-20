from pathlib import Path
import json,struct,unittest
from PIL import Image
S=Path(__file__).resolve().parents[1]/'mpc/plugins/FOCUS Dynamics/skins'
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
        self.assertEqual(len(self.tabs),1);self.assertEqual(self.tabs[0]['tabName'],'FOCUS')
        handles={n['value'] for n in self.nodes if n.get('key')=='Data' and isinstance(n.get('value'),str)}
        self.assertTrue({f'Parameter {i}' for i in [0,1,2,3,4,6,7,9,10,11,12,199,384]}<=handles)
        pad=next(n['componentData']['data'] for n in self.top if n['componentData']['type']=='XYPad');self.assertEqual((pad['xPositionHandle'],pad['yPositionHandle']),('Parameter 8','Parameter 5'))
    def test_meter_color_and_bindings(self):
        meters=[n['componentData'] for n in self.nodes if ' meter ' in n.get('componentData',{}).get('name','')];self.assertEqual(len(meters),4)
        self.assertEqual({m['data']['handleName'] for m in meters},{'Parameter 13','Parameter 14','Parameter 385','Parameter 386'})
        for m in meters:
            self.assertEqual(m['type'],'Image');self.assertEqual(m['data']['imageType'],'FilmStrip');im=Image.open(S/m['data']['image']);self.assertEqual(im.size,(12,360*133));im.close()
        a=Image.open(S/'onepage-input-meter.png');o=Image.open(S/'onepage-output-meter.png');b=a.getpixel((1,132*360+349));p=o.getpixel((1,132*360+349));a.close();o.close();self.assertEqual(b[:3],(64,164,255));self.assertEqual(p[:3],(173,131,255))
    def test_top_level_bounds_and_single_qlink_map(self):
        for n in self.top:
            x,y,w,h=map(float,n['bounds']['bounds'].split());self.assertGreaterEqual(min(x,y,w,h),0);self.assertLessEqual(x+w,1280);self.assertLessEqual(y+h,628)
        q=json.loads((S/'Q-Links.json').read_text());maps=q['Screen Mode Q-Links']['map'];self.assertEqual(len(maps),1);self.assertEqual((maps[0]['Tab'],maps[0]['SubTab']),(1,1));self.assertEqual(set(maps[0]['Q-Links'].values())-{-1},set([0,1,2,3,4,6,7,9,10,12,384]))
    def test_analyzer_and_curve_are_below_touch_surface(self):
        pad=next(i for i,n in enumerate(self.top) if n['componentData']['type']=='XYPad');curves=[i for i,n in enumerate(self.top) if n['componentData']['name'].startswith('Priority curve ')];self.assertEqual(len(curves),184)
        for kind in ['Input','Processed']:
            nodes=[(i,n) for i,n in enumerate(self.top) if n['componentData']['name'].startswith(kind+' spectrum ')];self.assertEqual(len(nodes),92)
            for i,n in nodes:self.assertLess(i,min(curves));self.assertEqual(n['bounds']['additionalInvalidatingHandles'],['RangedEnabling/1/2/3/Parameter 199'])
        self.assertLess(max(curves),pad)
    def test_requested_switches_and_tilt_wheel(self):
        definitions={n['key']:n['value'] for n in self.tree['pageData']['componentDefinitions']['localComponentDefinitions']}
        for name in ['Knee','AutoGain','Priority']:
            component=definitions['OnePage'+name+'Switch'];buttons=[n for n in walk(component) if n.get('componentData',{}).get('type')=='Button'];self.assertEqual(len(buttons),1);data=buttons[0]['componentData']['data'];self.assertEqual((data['buttonId'],data['numButtonsInGroup']),(1,1))
        wheel=definitions['OnePageTiltWheel'];nodes=list(walk(wheel));self.assertFalse(any(n.get('text') in ('DARKER','BRIGHTER') for n in nodes));images={n.get('image') for n in nodes if 'image' in n};self.assertTrue({'onepage-tilt-lowpass.png','onepage-tilt-highpass.png'}<=images);knob=next(n['componentData']['data'] for n in nodes if n.get('componentData',{}).get('type')=='Knob');self.assertEqual(knob['dragOrientation'],'Horizontal');self.assertEqual(knob['version'],3)
    def test_gain_caps_and_swapped_priority_match_positions(self):
        definitions={n['key']:n['value'] for n in self.tree['pageData']['componentDefinitions']['localComponentDefinitions']}
        for name in ['Input','Output']:
            children=definitions['OnePage'+name+'Strip']['componentsData'];cap=next(n for n in children if n['componentData']['name']==name+' gain cap');x,y,w,h=map(int,cap['bounds']['bounds'].split());self.assertEqual(cap['componentData']['data']['dragOrientation'],'Vertical')
            for meter in [n for n in children if ' meter ' in n['componentData']['name']]:
                mx,my,mw,mh=map(int,meter['bounds']['bounds'].split());self.assertEqual((y,h),(my,mh));self.assertTrue(x<=mx and mx+mw<=x+w)
        shape=next(n for n in self.top if n['componentData']['name']=='Priority Shape');priority=next(n for n in self.top if n['componentData']['name']=='Priority On/Off');match=next(n for n in self.top if n['componentData']['name']=='Quick Match')
        x,y,w,h=map(int,shape['bounds']['bounds'].split());px,py,pw,ph=map(int,priority['bounds']['bounds'].split());mx,my,mw,mh=map(int,match['bounds']['bounds'].split())
        self.assertEqual(y+h/2,py+ph/2);self.assertGreaterEqual(px,x+w);self.assertLessEqual(px-(x+w),24);self.assertLessEqual(py+ph,64)
        auto=next(n for n in self.top if n['componentData']['name']=='Auto Gain');mix=next(n for n in self.top if n['componentData']['name']=='Mix')
        _,ay,_,ah=map(int,auto['bounds']['bounds'].split());mixx,miy,miw,mih=map(int,mix['bounds']['bounds'].split())
        bypass=next(n for n in self.top if n['componentData']['name']=='Bypass');bx,by,bw,bh=map(int,bypass['bounds']['bounds'].split())
        self.assertGreaterEqual(x-(mx+mw),16);self.assertGreaterEqual(bx-(px+pw),16);self.assertLessEqual(max(my+mh,by+bh),72);self.assertGreaterEqual(ay-(miy+mih),16)
    def test_knob_faces_and_readouts_accept_drag(self):
        definitions={n['key']:n['value'] for n in self.tree['pageData']['componentDefinitions']['localComponentDefinitions']}
        for name in ['Speed','Threshold','Mix']:
            with self.subTest(control=name):
                parent=next(n for n in self.top if n['componentData']['name']==name)
                children=definitions[parent['componentData']['type']]['componentsData']
                art=next(n for n in children if n['componentData']['type']=='Knob' and n['componentData']['data']['knobType']=='FilmStrip')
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
        film=next(c for c in controls if c['knobType']=='FilmStrip')
        self.assertFalse(film['invert'],'The inverted handle must not invert its filmstrip twice')
        readout=next(n['componentData']['data'] for n in children if n['componentData']['name']=='value')
        self.assertEqual((readout['type'],readout['handleName']),('Value','Data'))
        parent=next(n for n in self.top if n['componentData']['name']=='Threshold')
        self.assertEqual(parent['handle remapping']['map'],[{'key':'Data','value':'Parameter 1'}])
if __name__=='__main__':unittest.main()
