"""Build the Focus Dynamics touch UI: large native controls, graph-only priority editing."""
import argparse
import json
import math
from pathlib import Path
import sys


def build_skin(sdk, base_skins, out):
    sdk, base_skins, out = map(Path, (sdk, base_skins, out))
    sys.path.insert(0, str(sdk / 'tools'))
    import gen_ui as ui
    import make_ui_kit as kit
    def get(obj, key): return next(v for k, v in obj if k == key)
    def put(obj, key, value):
        for i, (k, _) in enumerate(obj):
            if k == key: obj[i] = (key, value); return
        obj.append((key, value))
    tree = json.loads((base_skins/'TUI.json').read_text(), object_pairs_hook=ui.Obj)
    page = get(tree, 'pageData')
    definitions = get(get(page, 'componentDefinitions'), 'localComponentDefinitions')
    out.mkdir(parents=True, exist_ok=True)
    import shutil
    if out.resolve() != base_skins.resolve():
        for asset in base_skins.iterdir():
            if asset.is_file() and asset.suffix == '.png': shutil.copy2(asset, out/asset.name)
    theme = kit.make_theme('violet', 'ffad83ff')
    def asset(name, width, render):
        if not (out/name).exists(): kit.write_png(out/name, width, render())
    asset('focus-knob-160.png',160,lambda:kit.render_knob(160,127,theme,False))
    asset('focus-knob-bi-112.png',112,lambda:kit.render_knob(112,127,theme,True))
    asset('focus-fader-212.png',40,lambda:kit.render_fader(212,40,127,theme,False,True))
    for active in (False,True):
        asset('focus-segment-'+('on' if active else 'off')+'.png',122,
              lambda active=active:kit.render_button(theme,active,122,44,led=False)[0])
        asset('focus-action-'+('on' if active else 'off')+'.png',248,
              lambda active=active:kit.render_button(theme,active,248,44,led=True)[0])
    def meter_image(active):
        c=kit.Canvas(12,194)
        kit.rrect(c,0,0,12,194,4,kit.parse_argb('ff10151f'))
        for i in range(32):
            colour=('fff17b6b' if i<3 else 'ffe7c16b' if i<8 else 'ffad83ff') if active else 'ff303749'
            kit.rrect(c,2,2+i*6,8,4,1,kit.parse_argb(colour))
        return c.rows()
    asset('focus-meter-off.png',12,lambda:meter_image(False))
    asset('focus-meter-on.png',12,lambda:meter_image(True))
    white,muted,accent='fff0f1f7','ff8d97ab','ffb69aff'
    def label(name,text,bounds,size=20,colour=muted,kind='Text',handle=None,align='left'):
        return ui.entry(name,'Label',ui.label_data(kind,colour,size,align,text if kind=='Text' else None),
                        bounds,'No','Show','Always',remap=[('Data',handle)] if handle else ())
    def image(name,file,bounds):
        return ui.entry(name,'Image',ui.obj(('version',2),('imageType','Regular'),('colour','0'),('image',file)),bounds,'No','Show','Always')
    def definition(name,children):
        value=ui.component_definition(ui.control_actions('knob overlay'),children,'00000000')
        existing=next((d for d in definitions if get(d,'key')==name),None)
        if existing is None: definitions.append(ui.obj(('key',name),('value',value)))
        else: put(existing,'value',value)
    def native(name,type_name,bounds,index):
        return ui.entry(name,type_name,ui.obj(('version',1),('handleName','Data')),bounds,'Yes','Hide','Always',remap=[('Data',f'Parameter {index}')])
    def rotary(name,index,unit,small=False):
        if small:
            children=[label('name',name.upper(),'128 12 150 26',18),
                      ui.entry('rotary','Knob',ui.knob_filmstrip_data('focus-knob-bi-112.png',127),'0 8 112 112','No','Show','Always'),
                      label('value',None,'112 48 112 44',28,white,'Value',align='right'),label('unit',unit,'232 52 50 36',17)]
        else:
            children=[label('name',name.upper(),'0 0 248 30',23,white,align='horizontallyCentred verticallyCentred'),
                      ui.entry('rotary','Knob',ui.knob_filmstrip_data('focus-knob-160.png',127),'44 40 160 160','No','Show','Always'),
                      label('value',None,'24 220 116 44',30,white,'Value',align='right'),
                      label('unit',unit,'148 228 50 30',17)]
        key='Focus'+name.replace(' ','');definition(key,children);return key
    threshold=rotary('Threshold',1,'dB');speed=rotary('Speed',3,'ms');tilt=rotary('Tilt',6,'dB',True)
    def fader(name,index,unit):
        children=[label('name',name.upper(),'0 0 248 30',23,white,align='horizontallyCentred verticallyCentred'),
                  ui.entry('fader','Knob',ui.knob_filmstrip_data('focus-fader-212.png',127),'104 36 40 212','No','Show','Always'),
                  label('value',None,'24 248 116 36',26,white,'Value',align='right'),
                  label('unit',unit,'148 250 50 32',17)]
        key='Focus'+name;definition(key,children);return key
    output=fader('Output',0,'dB');mix=fader('Mix',7,'%')
    def segments(name,choices,width):
        children=[label('name',name.upper(),f'0 0 {width} 26',18)]
        for i,caption in enumerate(choices):
            x=i*130
            children.extend([ui.entry('segment '+str(i),'Button',ui.button_data('focus-segment-on.png','focus-segment-off.png',i,len(choices)),f'{x} 36 122 44','No','Show','Always'),
                             label('caption '+str(i),caption,f'{x} 36 122 44',19,white,align='horizontallyCentred verticallyCentred')])
        key='Focus'+name.replace(' ','');definition(key,children);return key
    knee=segments('Knee',['Hard','Soft'],252);auto=segments('Auto Gain',['Manual','Auto'],252)
    bypass=segments('Bypass',['Off','On'],252);shape=segments('Band Shape',['Bell','Lo-Shelf','Hi-Shelf'],392)
    enabled=segments('Priority Band',['Off','On'],400)
    definition('FocusQuickMatch',[label('name','LEVEL MATCH','0 0 248 26',18),
               ui.entry('action','Button',ui.button_data('focus-action-on.png','focus-action-off.png',1,1),'0 36 248 44','No','Show','Always'),
               label('caption','QUICK MATCH','0 36 248 44',18,white,align='horizontallyCentred verticallyCentred')])
    # Backgrounds are drawn from UI primitives, not pictures of controls.
    def surface(priority=False):
        c=kit.Canvas(1280,628)
        kit.rrect(c,0,0,1280,628,0,kit.parse_argb('ff10131b'))
        kit.rrect(c,0,0,1280,82,0,kit.vgrad(0,82,kit.parse_argb('ff1b1d2b'),kit.parse_argb('ff131722')))
        kit.rrect(c,32,79,1216,1,0,kit.parse_argb('ff343447'))
        boxes=[(24,96,1232,346),(24,458,1232,154)] if priority else [(24,96,596,372),(640,96,616,372),(24,480,1232,132)]
        for x,y,w,h in boxes:
            kit.rrect(c,x,y,w,h,16,kit.vgrad(y,y+h,kit.parse_argb('ff222736'),kit.parse_argb('ff191e2b')))
            kit.rrect_outline(c,x,y,w,h,16,1,kit.parse_argb('ff343c50'))
            if y==96:kit.rrect(c,x+20,y+16,3,17,1,kit.parse_argb(accent))
        if priority:
            kit.rrect(c,88,160,1104,212,8,kit.parse_argb('ff111822'))
            for hz in [20,50,100,200,500,1000,2000,5000,10000,20000]:
                x=88+1104*math.log(hz/20)/math.log(1000)
                kit.rrect(c,x,160,1,212,0,kit.parse_argb('ff2a3345'))
            for gain in [-18,-12,-6,0,6,12,18]:
                y=160+(18-gain)/36*212
                kit.rrect(c,88,y,1104,1,0,kit.parse_argb(accent if gain==0 else 'ff2a3345'))
        return c.rows()
    kit.write_png(out/'focus-main-surface.png',1280,surface())
    kit.write_png(out/'focus-priority-surface.png',1280,surface(True))
    def header(page_name):
        return [label('Product title','Focus Dynamics','40 12 650 42',36,white),
                label('Product subtitle','SPECTRAL DYNAMICS  /  '+page_name,'42 54 740 22',15,muted),
                ui.entry('FreqHeads logo','FreqHeadsLogo',ui.obj(('version',1)),'1018 10 220 56','No','Show','Always')]
    main=header('DYNAMICS')+[label('Compression section','DYNAMICS','64 108 480 28',16),label('Output section','OUTPUT STAGE','680 108 450 28',16),
        native('Threshold',threshold,'48 152 248 288',1),native('Speed',speed,'356 152 248 288',3),
        native('Output',output,'664 152 248 288',0),native('Mix',mix,'972 152 248 288',7),
        native('Knee',knee,'48 504 252 88',4),native('Auto Gain',auto,'356 504 252 88',2),
        native('Bypass',bypass,'664 504 252 88',11),native('Quick Match','FocusQuickMatch','972 504 248 88',12)]
    main += [label('Output meter title','OUT','912 152 60 28',17,white,align='horizontallyCentred verticallyCentred'),
             label('Output meter unit','dBFS','912 410 60 24',13,muted,align='horizontallyCentred verticallyCentred')]
    for channel,x in [(13,916),(14,956)]:
        main.append(ui.entry('Output meter '+str(channel),'Meter',
            ui.obj(('version',3),('direction','Up'),('invert',False),
                   ('inactiveImage','focus-meter-off.png'),('peakImage','focus-meter-on.png'),('rmsImage','focus-meter-on.png'),
                   ('peakHandle',f'Parameter {channel}'),('rmsHandle',f'Parameter {channel}'),
                   ('peakHoldHandle',f'Hold/Parameter {channel}'),('peakHoldSize',2),('peakHoldColour',white)),
            f'{x} 196 12 194','No','Show','Always'))
    for tick in [0,-12,-24,-36,-48,-60]:
        y=196+(6-tick)/66*194
        main.append(label('Output tick '+str(tick),str(tick),f'930 {min(y-7,383):g} 24 16',11,muted,align='horizontallyCentred verticallyCentred'))
    priority=header('PRIORITY')+[label('Graph section','PRIORITY BAND','64 108 280 28',16),
        label('Graph help','DRAG TO SET FREQUENCY + GAIN','350 108 500 28',16),
        label('Frequency readout',None,'894 108 100 28',22,white,'Value','Parameter 8',align='right'),label('Frequency unit','Hz','1000 108 40 28',16),
        label('Gain readout',None,'1044 108 100 28',22,white,'Value','Parameter 5',align='right'),label('Gain unit','dB','1152 108 40 28',16),
        ui.entry('Priority frequency / gain','XYPad',ui.obj(('version',1),('xPositionHandle','Parameter 8'),('yPositionHandle','Invert/Parameter 5'),('image','priority-puck.png')),
                 '88 160 1104 212','Yes','Hide','Always'),
        native('Tilt',tilt,'48 470 284 130',6),native('Band Shape',shape,'372 470 392 130',9),native('Priority Band',enabled,'806 470 400 130',10)]
    for hz in [20,50,100,200,500,1000,2000,5000,10000,20000]:
        x=88+1104*math.log(hz/20)/math.log(1000)
        priority.append(label('Hz '+str(hz),str(hz) if hz<1000 else str(hz//1000)+'k',f'{x-30:g} 382 60 28',17,muted,align='horizontallyCentred verticallyCentred'))
    for gain in [-18,-12,-6,0,6,12,18]:
        y=160+(18-gain)/36*212
        priority.append(label('dB '+str(gain),f'{gain:+d}' if gain else '0',f'35 {y-12:g} 43 24',16,muted,align='right'))
    tabs=get(page,'tabs')
    for tab,children,bg,rects in [(tabs[0],main,'focus-main-surface.png',['36 140 1196 312','36 492 1196 112']),
                                 (tabs[1],priority,'focus-priority-surface.png',['36 458 1182 154'])]:
        component=ui.component_definition([],children,'ff10131b',bg_image=bg)
        put(tab,'componentDefinition',component);put(tab,'qlinkBoundsData',rects)
    (out/'TUI.json').write_text(ui.dump_json(tree)+'\n')
    q=json.loads((base_skins/'Q-Links.json').read_text())
    for tab,values in zip(q['Screen Mode Q-Links']['map'],[[1,3,0,7,4,2,11,12],[6,9,10]]):
        # RowTopDown uses physical Q-Links 13..16, then 9..12.
        order=[13,14,15,16,9,10,11,12,5,6,7,8,1,2,3,4]
        tab['Bank Direction']='RowTopDown';tab['Q-Links']={f'Q-Link {i}':-1 for i in range(1,17)}
        for index,value in zip(order,values):tab['Q-Links'][f'Q-Link {index}']=value
    for key,value in q['Program Mode Q-Links'].items():
        if value in [5,8]:q['Program Mode Q-Links'][key]=-1
    (out/'Q-Links.json').write_text(json.dumps(q,indent=2)+'\n')
    from add_freqheads_branding import brand_skin
    brand_skin(out,sdk)
    print('Built Focus Dynamics native skin: large knobs/faders; frequency and gain only on the XY view.')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--sdk',type=Path,required=True)
    p.add_argument('--base-skins',type=Path,required=True);p.add_argument('--out',type=Path,default=Path('mpc/plugins/FOCUS Dynamics/skins'))
    a=p.parse_args();build_skin(a.sdk,a.base_skins,a.out)

if __name__=='__main__':main()
