"""Focus/wheel binding contracts; these do not simulate the MPC event loop."""
import json
from pathlib import Path
import unittest

SKIN=Path(__file__).resolve().parents[2]/'mpc/plugins/Focus DX/skins'


class NativeFocus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree=json.loads((SKIN/'TUI.json').read_text())
        page=cls.tree['pageData']
        cls.top=page['tabs'][0]['componentDefinition']['componentsData']
        cls.definitions={d['key']:d['value'] for d in page['componentDefinitions']['localComponentDefinitions']}
        cls.targets={'Bypass':11,'Priority Shape':9,'Priority On/Off':10,
                     'Spectrum View':199,'Input':384,'Output':0,'Threshold':1,
                     'Speed':3,'Knee':4,'Tilt':6,'Auto Gain':2,'Quick Match':12,
                     'Mix':7,'Frequency':8,'Priority gain':5,'Priority frequency / gain':8}

    def test_each_editable_slot_has_one_correctly_bound_native_focus_outline(self):
        actual={n['componentData']['name'] for n in self.top if n['bounds']['acceptsHWFocus']=='Yes'}
        self.assertEqual(actual,set(self.targets))
        for name,index in self.targets.items():
            with self.subTest(control=name):
                slot=next(n for n in self.top if n['componentData']['name']==name)
                self.assertEqual(slot['componentData']['data']['handleName'],'Data')
                self.assertEqual(slot['handle remapping']['map'],[{'key':'Data','value':f'Parameter {index}'}])
                children=self.definitions[slot['componentData']['type']]['componentsData']
                outlines=[n for n in children if n['componentData']['type']=='Focus']
                self.assertEqual(len(outlines),1)
                outline=outlines[0];data=outline['componentData']['data']
                self.assertIs(children[0],outline,'Focus must stay behind editors because it can consume touches')
                self.assertEqual(data,{'version':1,'backgroundColour':'00000000',
                    'outlineColour':'ffad83ff','backgroundInset':4.,'outlineThickness':1.})
                self.assertEqual(outline['bounds']['acceptsHWFocus'],'No')
                self.assertEqual(outline['bounds']['showWhenDataModelInvalid'],'Show')
                self.assertEqual(outline['bounds']['whenVisible'],'WhenFocussed')
                _,_,width,height=slot['bounds']['bounds'].split()
                self.assertEqual(outline['bounds']['bounds'],f'0 0 {width} {height}')
                self.assertTrue(all(n['bounds']['acceptsHWFocus']=='No' for n in children))

    def test_editing_children_defer_focus_and_keep_the_slots_parameter_target(self):
        for name,index in self.targets.items():
            slot=next(n for n in self.top if n['componentData']['name']==name)
            editors=[]
            def inspect(entry):
                node=entry['componentData'];kind=node['type'];data=node['data']
                self.assertEqual(entry['bounds']['acceptsHWFocus'],'No')
                if kind in ('Button','Knob','Slider') and data.get('sliderType')!='ColourBar':
                    editors.append(data)
                    self.assertIn(data['handleName'],('Data',f'Parameter {index}',f'Invert/Parameter {index}'))
                if kind in self.definitions:
                    for child in self.definitions[kind]['componentsData']:inspect(child)
            for child in self.definitions[slot['componentData']['type']]['componentsData']:inspect(child)
            if name not in ('Frequency','Priority gain','Priority frequency / gain'):
                self.assertTrue(editors,name)
        # Monitor widgets and fixed markings never create their own focus stop.
        for definition in self.definitions.values():
            for entry in definition['componentsData']:
                if entry['componentData']['type'] in ('Label','Image','Meter','Focus','HaloDisplay'):
                    self.assertEqual(entry['bounds']['acceptsHWFocus'],'No')

    def test_graph_wheel_selects_frequency_and_gain_has_a_separate_focus_slot(self):
        graph=next(n for n in self.top if n['componentData']['name']=='Priority frequency / gain')
        self.assertEqual(graph['handle remapping']['map'],[{'key':'Data','value':'Parameter 8'}])
        self.assertEqual(graph['bounds']['additionalInvalidatingHandles'],['IndexedEnabling/1/2/Parameter 10'])
        children=self.definitions[graph['componentData']['type']]['componentsData']
        pad=next(n for n in children if n['componentData']['type']=='XYPad')
        self.assertEqual(pad['componentData']['data'],{'version':1,'xPositionHandle':'Parameter 8','yPositionHandle':'Parameter 5','image':'priority-puck.png'})
        self.assertEqual(pad['bounds']['acceptsHWFocus'],'No')
        gain=next(n for n in self.top if n['componentData']['name']=='Priority gain')
        self.assertEqual(gain['handle remapping']['map'],[{'key':'Data','value':'Parameter 5'}])
        self.assertEqual(gain['bounds']['acceptsHWFocus'],'Yes')
        inactive=next(n for n in self.top if n['componentData']['name']=='Inactive priority frequency / gain')
        self.assertEqual(inactive['bounds']['acceptsHWFocus'],'No')
        self.assertEqual(inactive['bounds']['additionalInvalidatingHandles'],['IndexedEnabling/0/2/Parameter 10'])

    def test_purple_focus_remains_without_misplaced_halo_touch_surfaces(self):
        for name in ['Threshold','Speed','Mix']:
            parent=next(n for n in self.top if n['componentData']['name']==name)
            children=self.definitions[parent['componentData']['type']]['componentsData']
            self.assertFalse(any(n['componentData']['type']=='HaloDisplay' for n in children))
            self.assertEqual(children[0]['componentData']['type'],'Focus')
            self.assertEqual(children[0]['componentData']['data']['outlineColour'],'ffad83ff')

    def test_select_then_drag_hits_editors_before_focus_for_faders_tilt_and_knobs(self):
        # This is a conservative authored-rectangle/layer check, not a native
        # event-loop simulation. Focus counts as a consuming child when shown.
        def hit(definition,px,py,focused):
            for entry in reversed(definition['componentsData']):
                visible=entry['bounds']['whenVisible']
                if visible=='WhenFocussed' and not focused:continue
                if visible=='WhenNotFocussed' and focused:continue
                x,y,w,h=map(float,entry['bounds']['bounds'].split())
                if not (x<=px<x+w and y<=py<y+h):continue
                kind=entry['componentData']['type']
                if kind in self.definitions:
                    child=self.definitions[kind]
                    found=hit(child,px-x,py-y,focused)
                    if found is not None:return found
                    if not child['ignoreMousePresses']:return entry
                else:
                    return entry
            return None
        recipes=[('Input','Parameter 384',[(40,100),(62,200),(88,440)]),
                 ('Output','Parameter 0',[(40,100),(62,200),(88,440)]),
                 ('Tilt','Parameter 6',[(49,31),(60,54),(168,54),(276,54),(287,77)]),
                 ('Speed','Data',[(25,37),(80,92),(135,147)]),
                 ('Mix','Data',[(25,37),(80,92),(135,147)]),
                 ('Threshold','Invert/Parameter 1',[(33,37),(96,100),(159,163)])]
        for name,handle,points in recipes:
            parent=next(n for n in self.top if n['componentData']['name']==name)
            definition=self.definitions[parent['componentData']['type']]
            for point in points:
                for selected in (False,True):
                    with self.subTest(control=name,point=point,selected=selected):
                        target=hit(definition,*point,selected)
                        self.assertIsNotNone(target)
                        self.assertIn(target['componentData']['type'],('Knob','Slider'))
                        self.assertEqual(target['componentData']['data']['handleName'],handle)


if __name__=='__main__':unittest.main()
