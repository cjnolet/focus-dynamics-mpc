"""Native control bindings, calibrated display geometry and artwork RAM budget."""
import json
import math
from pathlib import Path
import struct
import unittest

from test_priority_control_geometry import png_rows,valid

ROOT=Path(__file__).resolve().parents[2]
SKIN=ROOT/'mpc/plugins/Focus DX/skins'


def walk(value):
    if isinstance(value,dict):
        yield value
        for child in value.values():yield from walk(child)
    elif isinstance(value,list):
        for child in value:yield from walk(child)


class NativeControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree=json.loads((SKIN/'TUI.json').read_text())
        page=cls.tree['pageData']
        cls.top=page['tabs'][0]['componentDefinition']['componentsData']
        cls.definitions={r['key']:r['value'] for r in page['componentDefinitions']['localComponentDefinitions']}
        cls.nodes=list(walk(cls.tree))

    def test_native_knobs_preserve_direction_models_and_physical_readouts(self):
        for name,index in [('Threshold',1),('Speed',3),('Mix',7)]:
            parent=next(n for n in self.top if n['componentData']['name']==name)
            self.assertEqual(parent['handle remapping']['map'],[{'key':'Data','value':f'Parameter {index}'}])
            children=self.definitions[parent['componentData']['type']]['componentsData']
            knob=next(n for n in children if n['componentData'].get('data',{}).get('knobType')=='GenericNoLabel')
            d=knob['componentData']['data']
            self.assertEqual((d['version'],d['polarity'],d['dragOrientation']),(5,'UniPolar','Vertical'))
            self.assertEqual(d['handleName'],'Invert/Parameter 1' if name=='Threshold' else 'Data')
            self.assertNotIn('invert',d)
            readout=next(n for n in children if n['componentData']['name']=='value')
            self.assertEqual((readout['componentData']['data']['type'],readout['componentData']['data']['handleName']),('Value','Data'))
            drag=next(n for n in children if n['componentData']['name']=='Full-face drag')
            self.assertEqual(drag['componentData']['data']['knobType'],'ValueSlider')
            self.assertEqual(drag['bounds']['bounds'],knob['bounds']['bounds'])

    def test_tilt_is_a_simple_visible_track_and_thumb_fader(self):
        parent=next(n for n in self.top if n['componentData']['name']=='Tilt')
        self.assertEqual(parent['handle remapping']['map'],[{'key':'Data','value':'Parameter 6'}])
        nodes=list(walk(self.definitions[parent['componentData']['type']]))
        slider=next(n for n in nodes if n.get('componentData',{}).get('type')=='Slider')
        d=slider['componentData']['data']
        self.assertEqual(parent['bounds']['bounds'],'472 538 336 78')
        self.assertEqual(slider['bounds']['bounds'],'48 30 240 48')
        self.assertEqual((d['version'],d['sliderType'],d['direction'],d['handleName']),(3,'TrackAndThumb','Horizontal','Parameter 6'))
        self.assertTrue(d['thumbTrackVisible']);self.assertEqual(d['revealedImage'],'')
        self.assertEqual(d['thumbImage'],'onepage-fader-cap.png')
        tw,th=struct.unpack('>II',(SKIN/d['thumbImage']).read_bytes()[16:24])
        x,y,w,h=map(float,slider['bounds']['bounds'].split())
        self.assertLessEqual(tw,w);self.assertLessEqual(th,h)
        # Tilt's unchanged -12..+12 dB control has normalized0.5 at its0dB
        # default. A real static thumb is present at the track center even then.
        default=(0.-(-12.))/24.
        center=x+tw*.5+default*(w-tw)
        self.assertEqual((default,center),(.5,x+w*.5))
        self.assertEqual(472+center,640.)
        left=next(n for n in self.definitions[parent['componentData']['type']]['componentsData'] if n['componentData']['name']=='Low-pass end')
        right=next(n for n in self.definitions[parent['componentData']['type']]['componentsData'] if n['componentData']['name']=='High-pass end')
        lx,ly,lw,lh=map(float,left['bounds']['bounds'].split())
        rx,ry,rw,rh=map(float,right['bounds']['bounds'].split())
        self.assertEqual(x-(lx+lw),12.)
        self.assertEqual(rx-(x+w),12.)
        glyph_pixels=[]
        for icon,kind in [(left,'OnePageTiltLowShelfIcon'),(right,'OnePageTiltHighShelfIcon')]:
            with self.subTest(icon=kind):
                self.assertEqual(icon['componentData']['type'],kind)
                self.assertEqual(icon['componentData']['data']['handleName'],'Data')
                self.assertEqual(icon['handle remapping']['map'],[{'key':'Data','value':'Parameter 6'}])
                self.assertEqual(icon['bounds']['acceptsHWFocus'],'No')
                self.assertEqual(icon['bounds']['whenVisible'],'Always')
                definition=self.definitions[kind]
                self.assertEqual(definition['actions'],[])
                self.assertTrue(definition['ignoreMousePresses'])
                for state in ['focussed','unfocussed']:
                    self.assertEqual(definition['backgroundData'][state]['image'],'')
                    self.assertEqual(definition['backgroundData'][state]['colour'],'00000000')
                pixels=set()
                for child in definition['componentsData']:
                    self.assertEqual(child['bounds']['acceptsHWFocus'],'No')
                    self.assertEqual(child['componentData']['data']['handleName'],'Data')
                    shape=self.definitions[child['componentData']['type']]
                    self.assertEqual(shape['componentsData'],[])
                    self.assertEqual(shape['actions'],[])
                    self.assertTrue(shape['ignoreMousePresses'])
                    for state in ['focussed','unfocussed']:
                        self.assertEqual(shape['backgroundData'][state]['image'],'')
                        self.assertEqual(shape['backgroundData'][state]['colour'],'ffd1d9e8')
                    sx,sy,sw,sh=map(int,child['bounds']['bounds'].split())
                    self.assertTrue(0<=sx<sx+sw<=36 and 0<=sy<sy+sh<=28)
                    pixels.update((px,py) for px in range(sx,sx+sw) for py in range(sy,sy+sh))
                # The native steps form one continuous visible stroke, with
                # horizontal shelf plateaus at distinct heights on each end.
                self.assertGreater(len(pixels),100)
                visited=set();pending=[next(iter(pixels))]
                while pending:
                    point=pending.pop()
                    if point in visited:continue
                    visited.add(point);px,py=point
                    pending.extend(p for p in [(px-1,py),(px+1,py),(px,py-1),(px,py+1)] if p in pixels and p not in visited)
                self.assertEqual(visited,pixels)
                self.assertGreater(abs(sum(py for px,py in pixels if px==3)/3-sum(py for px,py in pixels if px==33)/3),10)
                glyph_pixels.append(pixels)
        self.assertEqual(glyph_pixels[1],{(px,27-py) for px,py in glyph_pixels[0]})

    def test_three_native_faders_share_one_tiny_static_conventional_cap(self):
        sliders=[n['componentData']['data'] for n in self.nodes if n.get('componentData',{}).get('type')=='Slider' and n['componentData']['data'].get('sliderType')=='TrackAndThumb']
        self.assertEqual(len(sliders),3)
        self.assertEqual({d['thumbImage'] for d in sliders},{'onepage-fader-cap.png'})
        self.assertTrue(all(d['sliderType']=='TrackAndThumb' and d['version']==3 for d in sliders))
        width,height,rows=png_rows(SKIN/'onepage-fader-cap.png')
        self.assertEqual((width,height),(24,20))
        self.assertLessEqual(width*height*4,2048)
        self.assertEqual(rows[0][3],0)
        self.assertTrue(all(rows[10][x*4+3]==255 for x in range(2,22)))
        pads=[n['componentData']['data'] for n in self.nodes if n.get('componentData',{}).get('type')=='XYPad']
        self.assertEqual({d['image'] for d in pads},{'priority-puck.png','priority-puck-inactive.png'})
        self.assertTrue(all(d['thumbImage'] not in {p['image'] for p in pads} for d in sliders))

    def test_gain_fader_centers_keep_calibrated_scale_and_full_continuous_touch_area(self):
        for name,index in [('Input',384),('Output',0)]:
            parent=next(n for n in self.top if n['componentData']['name']==name)
            self.assertEqual(parent['handle remapping']['map'],[{'key':'Data','value':f'Parameter {index}'}])
            strip=self.definitions[parent['componentData']['type']]['componentsData']
            cap=next(n for n in strip if n['componentData']['name']==name+' gain cap')
            self.assertEqual(cap['bounds']['bounds'],'36 88 56 360')
            gain_handle=f'Parameter {index}'
            self.assertEqual(cap['componentData']['data']['handleName'],gain_handle)
            self.assertEqual(cap['handle remapping']['map'],[])
            readout=next(n for n in strip if n['componentData']['name']=='gain')
            self.assertEqual(readout['componentData']['data']['handleName'],gain_handle)
            self.assertEqual(readout['handle remapping']['map'],[])
            controls=self.definitions[cap['componentData']['type']]['componentsData']
            self.assertEqual(len(controls),2)
            slider,drag=controls
            self.assertEqual(slider['componentData']['type'],'Slider')
            d=slider['componentData']['data']
            self.assertEqual((d['version'],d['sliderType'],d['direction'],d['handleName']),(3,'TrackAndThumb','Vertical',gain_handle))
            self.assertFalse(d['thumbTrackVisible']);self.assertEqual(d['revealedImage'],'')
            self.assertEqual(d['thumbImage'],'onepage-fader-cap.png')
            tw,th=struct.unpack('>II',(SKIN/d['thumbImage']).read_bytes()[16:24])
            self.assertEqual((tw,th),(24,20))
            x,y,w,h=map(float,slider['bounds']['bounds'].split())
            self.assertEqual((x,y,w),(14.,1.,24.))
            self.assertAlmostEqual(h,338*54/84+20)
            # Native inset travel accounts for the cap's height. Its CENTER,
            # not the slider rectangle edge, follows the existing dB scale.
            self.assertEqual(36+x+w*.5,62.)
            centers=[]
            for step in range(109):
                gain=-30.+step*.5;normalized=(gain+30)/54
                center_y=88+y+th*.5+(1-normalized)*(h-th)
                centers.append(center_y)
                shared_scale_y=88+11+round((24-gain)/84*338)
                self.assertLessEqual(abs(center_y-shared_scale_y),.500001)
            self.assertAlmostEqual(centers[0],88+228.28571428571428)
            self.assertAlmostEqual(centers[-1],88+11)
            default=(0.+30)/54
            zero_center=88+y+th*.5+(1-default)*(h-th)
            self.assertAlmostEqual(zero_center,88+11+24/84*338)
            self.assertEqual(drag['bounds']['bounds'],'0 0 56 360')
            self.assertEqual(drag['componentData']['type'],'Knob')
            self.assertEqual(drag['componentData']['data']['knobType'],'ValueSlider')
            self.assertEqual(drag['componentData']['data']['dragOrientation'],'Vertical')
            self.assertEqual(drag['componentData']['data']['handleName'],gain_handle)
            for px,py in [(0,0),(55.9,359.9),(28,80),(28,180),(28,300),(2,250),(54,250)]:
                hit=next(n for n in reversed(controls) if (lambda r:r[0]<=px<r[0]+r[2] and r[1]<=py<r[1]+r[3])(list(map(float,n['bounds']['bounds'].split()))))
                self.assertIs(hit,drag)

    def test_stereo_meter_tracks_are_permanent_and_noninteractive(self):
        for name,channels in [('Input',(385,386)),('Output',(13,14))]:
            nodes=self.definitions['OnePage'+name+'Strip']['componentsData']
            scale_index=next(i for i,n in enumerate(nodes) if n['componentData']['name']==name+' shared scale')
            gain_index=next(i for i,n in enumerate(nodes) if n['componentData']['name']==name+' gain cap')
            self.assertLess(scale_index,gain_index,'The fader handle must remain above the 0 dB reference')
            for channel,x,letter in zip(channels,(49,65),('L','R')):
                track=next(n for n in nodes if n['componentData']['name']==f'{name} meter {channel} track')
                self.assertLess(nodes.index(track),scale_index,'The meter tracks must not break the solid 0 dB reference')
                self.assertEqual(track['bounds']['bounds'],f'{x} 171 10 266')
                self.assertEqual(track['bounds']['acceptsHWFocus'],'No')
                self.assertEqual(track['bounds']['showWhenDataModelInvalid'],'Show')
                self.assertNotIn('additionalInvalidatingHandles',track['bounds'])
                monitor=f'Parameter {channel}'
                self.assertEqual(track['componentData']['data']['handleName'],monitor)
                self.assertEqual(track['handle remapping']['map'],[])
                definition=self.definitions[track['componentData']['type']]
                self.assertEqual(definition['actions'],[]);self.assertTrue(definition['ignoreMousePresses'])
                self.assertEqual(definition['backgroundData']['unfocussed']['colour'],'ff0c1421')
                label=next(n for n in nodes if n['componentData']['name']==name+' '+letter)
                self.assertEqual(label['componentData']['data']['text'],letter)
                lx,ly,lw,lh=map(float,label['bounds']['bounds'].split())
                self.assertEqual(lx+lw*.5,x+5)
                self.assertEqual((ly,lh),(441.,16.))
                self.assertGreaterEqual(ly,171+266)
                self.assertLessEqual(ly+lh,464)
                for layer in definition['componentsData']:
                    px,py,pw,ph=map(float,layer['bounds']['bounds'].split())
                    self.assertEqual((px,pw),(0,10));self.assertGreaterEqual(py,0);self.assertLessEqual(py+ph,266.000001)
                    self.assertEqual(layer['bounds']['acceptsHWFocus'],'No')
                    d=layer['componentData']['data']
                    if layer['componentData']['type']=='Meter':
                        self.assertEqual(layer['bounds']['additionalInvalidatingHandles'],['RangedEnabling/1/4095/4096/'+monitor])
                        self.assertEqual(d['peakHoldHandle'],monitor)
                    else:
                        segment=int(layer['componentData']['name'].split()[-1])
                        self.assertEqual(layer['bounds']['additionalInvalidatingHandles'],[f'RangedEnabling/{max(1,segment*50)}/2200/2201/'+monitor])
                        self.assertEqual(d['handleName'],monitor)
                        self.assertEqual(self.definitions[layer['componentData']['type']]['componentsData'],[])

    def test_native_led_segments_follow_shared_scale_and_warn_at_physical_levels(self):
        for name,channels,base in [('Input',(385,386),'ff55b4ff'),('Output',(13,14),'ffc2a5ff')]:
            for channel in channels:
                monitor=f'Parameter {channel}'
                layers=self.definitions[f'OnePage{name}Meter{channel}Track']['componentsData']
                self.assertEqual(len(layers),45)
                segments=layers[:-1]
                expected_colours=[base]*36+['ffffd95a']*2+['ffffa75a']*2+['ffff7580']*4
                for index,(node,colour) in enumerate(zip(segments,expected_colours)):
                    self.assertEqual(node['componentData']['name'],f'{name} meter {channel} segment {index}')
                    self.assertEqual(node['componentData']['data']['handleName'],monitor)
                    gate=f'RangedEnabling/{max(1,index*50)}/2200/2201/{monitor}'
                    self.assertEqual(node['bounds']['additionalInvalidatingHandles'],[gate])
                    self.assertEqual(node['bounds']['acceptsHWFocus'],'No')
                    definition=self.definitions[node['componentData']['type']]
                    self.assertTrue(definition['ignoreMousePresses'])
                    self.assertEqual(definition['componentsData'],[])
                    self.assertEqual(definition['backgroundData']['unfocussed']['colour'],colour)
                    low=-60+index*1.5;high=low+1.5
                    top=round(88+11+(24-high)/84*338)
                    bottom=round(88+11+(24-low)/84*338)
                    self.assertEqual(tuple(map(int,node['bounds']['bounds'].split())),(0,top-171,10,bottom-top-1))
                for db,expected in [(-60,None),(-12,base),(-6.05,base),(-6,'ffffd95a'),(-3.05,'ffffd95a'),(-3,'ffffa75a'),(-.05,'ffffa75a'),(0,'ffff7580'),(6,'ffff7580')]:
                    normalized=(db+60)/66
                    lit=[n for n in segments if valid(n['bounds']['additionalInvalidatingHandles'][0],{monitor:normalized})]
                    if expected is None:self.assertEqual(lit,[])
                    else:
                        self.assertTrue(lit)
                        self.assertEqual(self.definitions[lit[-1]['componentData']['type']]['backgroundData']['unfocussed']['colour'],expected)
                    if db==6:self.assertEqual(len(lit),44)

    def test_native_led_gaps_and_white_cap_keep_track_bounds_and_scale(self):
        self.assertNotIn('OnePageMeterNotch',self.definitions)
        for name,channels in [('Input',(385,386)),('Output',(13,14))]:
            for channel in channels:
                layers=self.definitions[f'OnePage{name}Meter{channel}Track']['componentsData']
                segments,cap=layers[:-1],layers[-1]
                self.assertEqual(len(segments),44)
                rectangles=[tuple(map(int,n['bounds']['bounds'].split())) for n in segments]
                for x,y,w,h in rectangles:
                    self.assertEqual((x,w),(0,10));self.assertIn(h,(5,6))
                    self.assertGreaterEqual(y,0);self.assertLessEqual(y+h,266)
                for lower,higher in zip(rectangles,rectangles[1:]):
                    self.assertEqual(lower[1]-(higher[1]+higher[3]),1)
                self.assertEqual(cap['componentData']['type'],'Meter')
                self.assertTrue(cap['componentData']['name'].endswith('instant peak'))
                self.assertEqual(cap['componentData']['data'],{'version':3,'direction':'Up','invert':False,
                    'inactiveImage':'','peakImage':'','rmsImage':'','peakHandle':'Invalid','rmsHandle':'Invalid',
                    'peakHoldHandle':f'Parameter {channel}','peakHoldSize':1,'peakHoldColour':'fff4f7ff'})
                self.assertEqual(cap['bounds']['additionalInvalidatingHandles'],[f'RangedEnabling/1/4095/4096/Parameter {channel}'])
                _,y,_,height=map(float,cap['bounds']['bounds'].split())
                for db in (-60,-48,-24,-6,-3,0,3,6):
                    normalized=(db+60)/66
                    drawn=171+y+math.trunc((1-normalized)*height)+.5
                    analytical=88+11+(24-db)/84*338
                    self.assertLessEqual(abs(drawn-analytical),1.)

    def test_meter_touch_shields_cover_all_leds_below_gain_controls(self):
        shield_definition=self.definitions['OnePageMeterTouchShield']
        self.assertEqual(shield_definition['actions'],[])
        self.assertEqual(shield_definition['componentsData'],[])
        self.assertFalse(shield_definition['ignoreMousePresses'])
        for name,index,channels in [('Input',384,(385,386)),('Output',0,(13,14))]:
            nodes=self.definitions['OnePage'+name+'Strip']['componentsData']
            shield=next(n for n in nodes if n['componentData']['name']==name+' meter touch shield')
            gain=next(n for n in nodes if n['componentData']['name']==name+' gain cap')
            self.assertEqual(shield['bounds']['bounds'],'38 88 64 360')
            self.assertEqual(shield['componentData']['data']['handleName'],f'Parameter {index}')
            self.assertEqual(shield['bounds']['acceptsHWFocus'],'No')
            self.assertEqual(shield['bounds']['showWhenDataModelInvalid'],'Show')
            self.assertEqual(shield['handle remapping']['map'],[])
            self.assertLess(nodes.index(shield),nodes.index(gain))
            sx,sy,sw,sh=map(float,shield['bounds']['bounds'].split())
            gx,gy,gw,gh=map(float,gain['bounds']['bounds'].split())
            gain_children=self.definitions[gain['componentData']['type']]['componentsData']
            self.assertEqual(gain_children[-1]['componentData']['name'],'Full-face drag')
            for channel in channels:
                track=next(n for n in nodes if n['componentData']['name']==f'{name} meter {channel} track')
                self.assertLess(nodes.index(track),nodes.index(shield))
                tx,ty,tw,th=map(float,track['bounds']['bounds'].split())
                self.assertGreaterEqual(tx,sx);self.assertGreaterEqual(ty,sy)
                self.assertLessEqual(tx+tw,sx+sw);self.assertLessEqual(ty+th,sy+sh)
                layers=self.definitions[track['componentData']['type']]['componentsData']
                segments=layers[:-1];self.assertEqual(len(segments),44)
                for zone in segments:
                    zx,zy,zw,zh=map(float,zone['bounds']['bounds'].split())
                    self.assertEqual(self.definitions[zone['componentData']['type']]['componentsData'],[])
                    # Any visible part of each clipped fill stays within the
                    # track shield and within the higher gain drag surface.
                    for px,py in [(tx+zx+.1,ty+zy+.1),(tx+zx+zw-.1,ty+zy+zh-.1),(tx+zx+zw*.5,ty+zy+zh*.5)]:
                        self.assertTrue(sx<=px<sx+sw and sy<=py<sy+sh)
                        self.assertTrue(gx<=px<gx+gw and gy<=py<gy+gh)
                        # If the higher gain control does not consume a touch,
                        # the inert shield is still above every meter track.
                        candidates=[n for n in nodes[:nodes.index(gain)] if n['componentData']['name'].endswith((' track',' touch shield')) and (lambda r:r[0]<=px<r[0]+r[2] and r[1]<=py<r[1]+r[3])(list(map(float,n['bounds']['bounds'].split())))]
                        self.assertIs(candidates[-1],shield)

    def test_static_meter_scale_remains_aligned_and_opaque_on_ticks(self):
        for name,colour in [('input',bytes.fromhex('40a4ffff')),('output',bytes.fromhex('ad83ffff'))]:
            width,height,rows=png_rows(SKIN/f'onepage-{name}-shared-scale.png')
            self.assertEqual((width,height),(64,360))
            for db in [24,12,0,-12,-24,-36,-48,-60]:
                y=11+round((24-db)/84*338)
                self.assertEqual(rows[y][:4],colour if db==0 else bytes.fromhex('c4cedeff'))
            self.assertEqual(rows[11+round(24/84*338)][63*4:64*4],colour)

    def test_dynamic_controls_use_no_image_strips_and_fit_artwork_budget(self):
        for node in self.nodes:
            self.assertNotEqual(node.get('imageType'),'FilmStrip')
            self.assertNotEqual(node.get('knobType'),'FilmStrip')
            self.assertNotIn('numFrames',node)
        definitions=self.tree['pageData']['componentDefinitions']['localComponentDefinitions']
        self.assertFalse(any(d['key'].startswith('Tiled') for d in definitions))
        self.assertFalse(any(n.get('componentData',{}).get('type')=='Plotter' for n in self.nodes))
        meters=[n['componentData']['data'] for n in self.nodes if n.get('componentData',{}).get('type')=='Meter']
        self.assertEqual(len(meters),372,'Only the Priority curve and four meter caps use Meter')
        self.assertTrue(all(m['inactiveImage']==m['peakImage']==m['rmsImage']=='' for m in meters))
        self.assertTrue(all('handleName' not in m and m['peakHandle']==m['rmsHandle']=='Invalid' for m in meters))
        bars=[n for n in self.nodes if n.get('componentData',{}).get('type')=='Slider' and n['componentData']['data'].get('sliderType')=='ColourBar']
        self.assertEqual(len(bars),92,'Only the input spectrum uses scalar ColourBars')
        self.assertTrue(all(n['bounds']['acceptsHWFocus']=='No' for n in bars))
        self.assertTrue(all(n['componentData']['data']['handleName'].startswith(('Parameter ','Invert/Parameter ')) or n['componentData']['data']['handleName'] in ('Data','Invert/Data') for n in bars))
        decoded=0
        for path in SKIN.glob('*.png'):
            width,height=struct.unpack('>II',path.read_bytes()[16:24])
            self.assertTrue(0<width<16384 and 0<height<=800)
            decoded+=width*height*4
        self.assertLess(decoded,4*1024*1024,'Dynamic strips reintroduced a large decoded artwork pool')
        for pattern in ['onepage-curve*.png','onepage-input-cap*.png','onepage-output-cap*.png','onepage-*-meter*.png','onepage-*-knob.png','onepage-tilt-wheel.png','onepage-spectrum-*.png']:
            self.assertFalse(list(SKIN.glob(pattern)),pattern)


if __name__=='__main__':unittest.main()
