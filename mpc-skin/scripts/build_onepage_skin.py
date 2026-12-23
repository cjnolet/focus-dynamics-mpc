"""Generate the one-page MPC UI with native controls and fixed static artwork."""
from pathlib import Path
import argparse,json,math,sys

# These are drawing scales only; neither changes parameter or DSP semantics.
PRIORITY_PROFILE_AXIS_DB=18.
def priority_axis_ticks(graph_y,graph_height):
    return [(step*PRIORITY_PROFILE_AXIS_DB/3.,graph_y+(3-step)*graph_height/6.) for step in range(3,-4,-1)]

def build(sdk,root):
    sys.path.insert(0,str(sdk/'tools'))
    import gen_ui as ui
    from PIL import Image,ImageDraw,ImageFont,ImageOps
    out=root/'mpc/plugins/Focus DX/skins';out.mkdir(parents=True,exist_ok=True)
    get=lambda o,k:next(v for key,v in o if key==k)
    def put(o,k,v):
        for i,(key,_) in enumerate(o):
            if key==k:o[i]=(k,v);return
        o.append((k,v))
    tree=json.loads((out/'TUI.json').read_text(),object_pairs_hook=ui.Obj);page=get(tree,'pageData');defs=get(get(page,'componentDefinitions'),'localComponentDefinitions')
    white='fff0f1f7';muted='ffc4cede';blue='ff40a4ff';purple='ffad83ff'
    font=lambda n,bold=True:ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf' if bold else '/System/Library/Fonts/Supplemental/Arial.ttf',n)
    def label(name,text,bounds,size=18,colour=muted,kind='Text',handle=None,align='left'):
        if 'verticallyCentred' not in align:align+=' verticallyCentred'
        data=ui.label_data(kind,colour,size,align,text if kind=='Text' else None)
        style=get(data,'textStyle');face=get(style,'font');put(face,'name','Roboto');put(face,'style','Bold' if kind!='Text' or name=='level 0' else 'Medium')
        return ui.entry(name,'Label',data,bounds,'No','Show','Always',remap=[('Data',handle)] if handle else ())
    def definition(name,children,actions=None,background='00000000',ignore_mouse=False):
        value=ui.component_definition(ui.control_actions('knob overlay') if actions is None else actions,children,background,ignore_mouse=ignore_mouse)
        old=next((x for x in defs if get(x,'key')==name),None)
        if old is None:defs.append(ui.obj(('key',name),('value',value)))
        else:put(old,'value',value)
        return name
    def native(name,kind,bounds,index,invalidating=None):
        # Match the factory slot pattern: one parameter-bound focus target,
        # editing children that defer focus, and a native focus-only outline.
        value=get(next(item for item in defs if get(item,'key')==kind),'value')
        controls=get(value,'componentsData')
        for child in controls:
            put(get(child,'bounds'),'acceptsHWFocus','No')
        width,height=bounds.split()[2:]
        focus=ui.entry('Data wheel focus','Focus',ui.obj(('version',1),('backgroundColour','00000000'),('outlineColour',purple),('backgroundInset',4.),('outlineThickness',1.)),f'0 0 {width} {height}','No','Show','WhenFocussed')
        # No hardware focus does not imply touch pass-through. The factory
        # pattern paints this focus-only child beneath the actual editors.
        controls.insert(0,focus)
        return ui.entry(name,kind,ui.obj(('version',1),('handleName','Data')),bounds,'Yes','Hide','Always',remap=[('Data',f'Parameter {index}')],invalidating=invalidating)
    def face_drag(bounds,handle='Data'):
        # ValueSlider supplies a rectangular, relative vertical drag surface.
        # Its transparent text keeps the native indicator/readouts visible.
        style=get(ui.label_data('Value','00000000',26,'horizontallyCentred verticallyCentred'),'textStyle')
        data=ui.obj(('version',4),('knobType','ValueSlider'),('textStyle',style),('dragOrientation','Vertical'),('handleName',handle))
        return ui.entry('Full-face drag','Knob',data,bounds,'No','Show','Always')
    def colour_bar(name,handle,bounds,colour):
        data=ui.obj(('version',2),('sliderType','ColourBar'),('direction','Vertical'),('backgroundColour','00000000'),('outlineColour','00000000'),('valueColour',colour),('isBipolar',False),('handleName',handle))
        return ui.entry(name,'Slider',data,bounds,'No','Show','Always')
    def peak_cap(handle,size,colour,direction='Up'):
        # Genuine Meter v3 draws its peak-hold rectangle without bitmap layers.
        return ui.obj(('version',3),('direction',direction),('invert',False),('inactiveImage',''),('peakImage',''),('rmsImage',''),('peakHandle','Invalid'),('rmsHandle','Invalid'),('peakHoldHandle',handle),('peakHoldSize',size),('peakHoldColour',colour))
    # One tiny static conventional fader cap is shared by all three sliders.
    # Values move this native thumb; they never select frames or generate PNGs.
    fader_cap='onepage-fader-cap.png'
    cap_art=Image.new('RGBA',(24,20));cap_draw=ImageDraw.Draw(cap_art)
    cap_draw.rounded_rectangle((0,1,23,18),3,fill='#a5b1c2',outline='#101b28',width=1)
    cap_draw.line((3,2,20,2),fill='#e5eaf1');cap_draw.line((3,17,20,17),fill='#5a687c')
    cap_draw.line((2,4,2,15),fill='#c8d1dd');cap_draw.line((21,4,21,15),fill='#74839a')
    for grip in (8,11,14):
        cap_draw.line((grip,6,grip,13),fill='#5c687a')
        cap_draw.line((grip+1,6,grip+1,13),fill='#c6ceda')
    cap_art.save(out/fader_cap)
    def button_art(active,width,height):
        art=Image.new('RGBA',(width,height));d=ImageDraw.Draw(art)
        d.rounded_rectangle((1,1,width-2,height-2),8,fill='#815dce' if active else '#232c3a',outline='#ad8ded' if active else '#3e495b',width=1)
        return art
    def buttons(stem,text,width,height=36):
        for on in (False,True):
            name=stem+('-on.png' if on else '-off.png');im=button_art(on,width,height)
            ImageDraw.Draw(im).text((width/2,height/2),text,font=font(22 if height>=36 else 20),anchor='mm',fill='#f0f1f7');im.save(out/name)
        return stem+'-on.png',stem+'-off.png'
    def segment(name,choices,width=252,height=36,caption=True):
        gap=6;part=(width-gap*(len(choices)-1))//len(choices);children=[]
        if caption:children.append(label('name',name,f'0 0 {width} 22',16,white))
        for i,text in enumerate(choices):
            on,off=buttons('onepage-'+name.lower().replace(' ','-')+str(i),text,part,height)
            children.append(ui.entry('choice '+str(i),'Button',ui.button_data(on,off,i,len(choices)),f'{i*(part+gap)} {26 if caption else 0} {part} {height}','Yes','Show','Always'))
        return definition('OnePage'+name.replace(' ',''),children,[])
    def switch(name,left,right,mirrored=False):
        stem='onepage-switch-'+name.lower().replace(' ','-')
        for active in (False,True):
            filename=stem+('-on.png' if active else '-off.png');image=Image.new('RGBA',(112,44));d=ImageDraw.Draw(image)
            d.rounded_rectangle((1,4,110,39),18,fill='#815dce' if active else '#323c4b',outline='#b191f0' if active else '#596779',width=1)
            thumb=80 if active else 8;d.ellipse((thumb,10,thumb+23,33),fill='#f0f1f7')
            d.text((42 if active else 70,22),right if active else left,font=font(20),anchor='mm',fill='#f0f1f7');image.save(out/filename)
        label_width={'Knee':64,'Auto Gain':112,'Priority':80}[name];bx=0 if mirrored else label_width+12;lx=124 if mirrored else 0
        children=[label('name',name,f'{lx} 0 {label_width} 44',24,white,align='left' if mirrored else 'right'),ui.entry(name+' switch','Button',ui.button_data(stem+'-on.png',stem+'-off.png',1,1),f'{bx} 0 112 44','Yes','Show','Always')]
        return definition('OnePage'+name.replace(' ','')+'Switch',children,[])
    def shape_selector():
        children=[];disabled=[]
        for slot,(i,name) in enumerate([(1,'Low shelf'),(0,'Bell'),(2,'High shelf')]):
            stem='onepage-shape-icon-'+str(i)
            for active in (False,True):
                suffix='-on.png' if active else '-off.png';filename=stem+suffix;art=button_art(active,48,36);d=ImageDraw.Draw(art);points=[]
                for x in range(5,44):
                    t=(x-5)/38
                    if i==0:y=25-16*math.exp(-((t-.5)/.25)**2)
                    else:
                        v=1/(1+math.exp(-12*(t-.5)));y=10+15*(v if i==1 else 1-v)
                    points.append((x,round(y)))
                d.line(points,fill='#f0f1f7',width=2);art.save(out/filename)
                grey=ImageOps.grayscale(art).point(lambda v:round(v*.7))
                Image.merge('RGBA',(grey,grey,grey,art.getchannel('A'))).save(out/(stem+'-disabled'+suffix))
            bounds=f'{slot*54} 0 48 36'
            children.append(ui.entry(name,'Button',ui.button_data(stem+'-on.png',stem+'-off.png',i,3),bounds,'Yes','Show','Always'))
            for selected in (False,True):
                image=stem+'-disabled'+('-on.png' if selected else '-off.png')
                gate=[f'IndexedEnabling/{i}/3/Parameter 9'] if selected else None
                disabled.append(ui.entry(name+(' selected' if selected else ' inactive'),'Image',ui.obj(('version',2),('imageType','Regular'),('colour','0'),('image',image)),bounds,'No','Show','Always',invalidating=gate))
        return definition('OnePagePriorityShape',children,[]),definition('OnePagePriorityShapeDisabled',disabled,[])
    knee=switch('Knee','Hard','Soft',mirrored=True);auto=switch('Auto Gain','Off','On');shape,shapeDisabled=shape_selector();enabled=switch('Priority','Off','On')
    on,off=buttons('onepage-bypass-toggle','Bypass',112,44)
    bypass=definition('OnePageBypass',[ui.entry('Bypass','Button',ui.button_data(on,off,1,1),'0 0 112 44','Yes','Show','Always')],[])
    spectra=segment('Spectra',['Off','Live','Freeze'],228,32,False)
    priorityTouchShield=definition('OnePagePriorityDisabledTouchShield',[],[])
    on,off=buttons('onepage-quick-match','Match',112,44)
    quick=definition('OnePageQuickMatch',[ui.entry('Quick Match','Button',ui.button_data(on,off,1,1),'0 0 112 44','Yes','Show','Always')],[])
    def knob(name):
        return definition('OnePage'+name,[label('name',name,'16 4 128 32',26,white,align='horizontallyCentred'),ui.entry('rotary','Knob',ui.obj(('version',5),('knobType','GenericNoLabel'),('polarity','UniPolar'),('dragOrientation','Vertical'),('handleName','Data')),'24 36 112 112','No','Show','Always'),label('value',None,'40 74 80 32',26,white,'Value',align='horizontallyCentred'),label('unit','ms' if name=='Speed' else '%','56 102 48 24',18,muted,align='horizontallyCentred'),face_drag('24 36 112 112')])
    speed=knob('Speed')
    # A single clear graph and two integrated meter/fader strips.
    graphX,graphY,graphW,graphH=192,144,920,180
    puck=Image.open(out/'priority-puck.png').convert('RGBA')
    grey=ImageOps.grayscale(puck).point(lambda v:round(v*.7))
    Image.merge('RGBA',(grey,grey,grey,puck.getchannel('A'))).save(out/'priority-puck-inactive.png')
    # Draw the two static shelf glyphs with the same solid native components
    # as the meter segments. No Image widget, bitmap tint or opaque backplate.
    stroke=definition('OnePageTiltShelfStroke',[],[],background='ffd1d9e8',ignore_mouse=True)
    shelf_rects=[(2,6,10,3)]+[(11+2*i,6+2*i,2,5) for i in range(7)]+[(25,20,10,3)]
    def shelf_glyph(name,mirrored):
        children=[]
        for i,(x,y,w,h) in enumerate(shelf_rects):
            if mirrored:y=28-y-h
            children.append(ui.entry('Shelf stroke '+str(i),stroke,ui.obj(('version',1),('handleName','Data')),f'{x} {y} {w} {h}','No','Hide','Always'))
        return definition(name,children,[],ignore_mouse=True)
    tilt_low=shelf_glyph('OnePageTiltLowShelfIcon',False)
    tilt_high=shelf_glyph('OnePageTiltHighShelfIcon',True)
    def tilt_icon(name,kind,bounds):
        return ui.entry(name,kind,ui.obj(('version',1),('handleName','Data')),bounds,'No','Hide','Always',remap=[('Data','Parameter 6')])
    tilt=definition('OnePageTiltWheel',[label('name','Tilt','72 0 64 28',26,white,align='right'),label('value',None,'152 0 112 28',26,white,'Value','WithSuffix[ dB]/Parameter 6'),tilt_icon('Low-pass end',tilt_low,'0 40 36 28'),ui.entry('Tilt fader','Slider',ui.obj(('version',3),('sliderType','TrackAndThumb'),('direction','Horizontal'),('thumbImage',fader_cap),('thumbTrackVisible',True),('revealedImage',''),('handleName','Parameter 6')),'48 30 240 48','No','Show','Always'),tilt_icon('High-pass end',tilt_high,'300 40 36 28')])
    # Reverse only Threshold's visual/touch handle; retain its physical dB readout.
    thresholdKnob=ui.obj(('version',5),('knobType','GenericNoLabel'),('polarity','UniPolar'),('dragOrientation','Vertical'),('handleName','Invert/Parameter 1'))
    threshold=definition('OnePageThresholdLarge',[label('name','Threshold','32 4 128 32',26,white,align='horizontallyCentred verticallyCentred'),ui.entry('Threshold knob','Knob',thresholdKnob,'32 36 128 128','No','Show','Always'),label('value',None,'48 78 96 40',32,white,'Value',align='horizontallyCentred'),label('unit','dB','72 110 48 26',20,muted,align='horizontallyCentred'),face_drag('32 36 128 128','Invert/Parameter 1')])
    mix=knob('Mix')
    meter_segments={
        'Input':definition('OnePageInputMeterSegment',[],[],'ff55b4ff',ignore_mouse=True),
        'Output':definition('OnePageOutputMeterSegment',[],[],'ffc2a5ff',ignore_mouse=True),
        'yellow':definition('OnePageYellowMeterSegment',[],[],'ffffd95a',ignore_mouse=True),
        'orange':definition('OnePageOrangeMeterSegment',[],[],'ffffa75a',ignore_mouse=True),
        'red':definition('OnePageRedMeterSegment',[],[],'ffff7580',ignore_mouse=True),
    }
    meterTouchShield=definition('OnePageMeterTouchShield',[],[])
    def channel_strip(name,start,colour):
        # One spatial dB law covers both meter levels and gain positions.
        # Meter readings remain -60..+6 dBFS; gain remains -30..+24 dB.
        level_y=lambda db:11+round((24-db)/84*338)
        ticks=[24,12,0,-12,-24,-36,-48,-60]
        scale=Image.new('RGBA',(64,360));d=ImageDraw.Draw(scale)
        for db in ticks:d.line((0,level_y(db),63 if db==0 else 4,level_y(db)),fill=colour if db==0 else '#c4cede',width=2 if db==0 else 1)
        scale.save(out/f'onepage-{name.lower()}-shared-scale.png')
        accent=blue if name=='Input' else purple
        children=[label('name',name,'0 12 128 32',26,accent,align='horizontallyCentred verticallyCentred'),label('scale unit','dB','0 52 128 22',18,muted,align='horizontallyCentred verticallyCentred')]
        # Native meter tracks stay visible at silence. Forty-four static1.5dB
        # LED segments avoid rescaling/clipping an editable slider as a meter.
        meter_y=lambda db:88+11+(24-db)/84*338
        for channel,x in [(0,49),(1,65)]:
            monitor=start+channel
            monitor_handle=f'Parameter {monitor}'
            layers=[]
            canonical_top=meter_y(6);canonical_height=meter_y(-60)-canonical_top
            for segment in range(44):
                low=-60+segment*1.5;high=low+1.5
                top=round(meter_y(high));bottom=round(meter_y(low))
                palette=name if segment<36 else 'yellow' if segment<38 else 'orange' if segment<40 else 'red'
                gate=f'RangedEnabling/{max(1,segment*50)}/2200/2201/{monitor_handle}'
                layers.append(ui.entry(f'{name} meter {monitor} segment {segment}',meter_segments[palette],ui.obj(('version',1),('handleName',monitor_handle)),f'0 {top-171} 10 {bottom-top-1}','No','Show','Always',invalidating=[gate]))
            layers.append(ui.entry(f'{name} meter {monitor} instant peak','Meter',peak_cap(monitor_handle,1,'fff4f7ff'),f'0 {canonical_top-171} 10 {canonical_height}','No','Show','Always',invalidating=['RangedEnabling/1/4095/4096/'+monitor_handle]))
            track=definition(f'OnePage{name}Meter{monitor}Track',layers,[],'ff0c1421',ignore_mouse=True)
            children.append(ui.entry(f'{name} meter {monitor} track',track,ui.obj(('version',1),('handleName',monitor_handle)),f'{x} 171 10 266','No','Show','Always'))
            children.append(label(name+(' L' if channel==0 else ' R'),'L' if channel==0 else 'R',f'{x-5} 441 20 16',12,muted,align='horizontallyCentred'))
        # Keep the 0 dB reference continuous above both meter tracks. Fader
        # handles and touch editors are added later and remain in front.
        children.append(ui.entry(name+' shared scale','Image',ui.obj(('version',2),('imageType','Regular'),('colour','0'),('image',f'onepage-{name.lower()}-shared-scale.png')),'38 88 64 360','No','Show','Always'))
        for db in ticks:
            y=88+level_y(db);height=26 if db==0 else 22
            children.append(label('level '+str(db),f'{db:+d}' if db>0 else str(db),f'0 {y-height/2:g} 34 {height}',22 if db==0 else 18,white if db==0 else muted,align='right'))
        # Preserve the full-height drag surface and calibrate the native
        # thumb CENTER to the shared dB scale. The20px cap requires10px extra
        # travel inset at each end of the native Slider's bounds.
        gain_handle='Parameter 384' if name=='Input' else 'Parameter 0'
        # Hide the native fader's dark track so the channel-panel grey shows
        # through. Keep its moving thumb and the independent stereo meters.
        native_gain=ui.entry('Gain fader','Slider',ui.obj(('version',3),('sliderType','TrackAndThumb'),('direction','Vertical'),('thumbImage',fader_cap),('thumbTrackVisible',False),('revealedImage',''),('handleName',gain_handle)),f'14 1 24 {338.*54./84.+20.}','No','Show','Always')
        gain_control=definition('OnePage'+name+'GainFader',[native_gain,face_drag('0 0 56 360',gain_handle)],[])
        gain_readout=label('gain',None,'0 464 128 40',32,white,'Value',align='horizontallyCentred verticallyCentred')
        put(get(get(gain_readout,'componentData'),'data'),'handleName',gain_handle)
        # Keep the monitoring surface inert beneath the intended gain controls.
        children += [ui.entry(name+' meter touch shield',meterTouchShield,ui.obj(('version',1),('handleName',gain_handle)),'38 88 64 360','No','Show','Always'),ui.entry(name+' gain cap',gain_control,ui.obj(('version',1),('handleName',gain_handle)),'36 88 56 360','No','Show','Always'),gain_readout,label('gain caption','Gain (dB)','0 512 128 26',20,muted,align='horizontallyCentred verticallyCentred')]
        return definition('OnePage'+name+'Strip',children)
    inputStrip=channel_strip('Input',385,'#40a4ff');outputStrip=channel_strip('Output',13,'#ad83ff')
    bg=Image.new('RGBA',(1280,628),'#111620');dr=ImageDraw.Draw(bg)
    dr.rectangle((0,0,1279,72),fill='#181f2c');dr.line((24,72,1256,72),fill='#2b3546')
    dr.text((32,17),'Focus DX',font=font(30),fill='#f0f1f7')
    logo=Image.open(root/'mpc-skin/assets/freqheads-logo.png').convert('RGBA')
    visible=logo.getchannel('A').point(lambda a:255 if a>=32 else 0).getbbox()
    # Ignore faint transparent-edge noise when sizing and centering the visible brand.
    logo=logo.crop((max(0,visible[0]-2),max(0,visible[1]-2),min(logo.width,visible[2]+2),min(logo.height,visible[3]+2)))
    logo.thumbnail((216,64),Image.Resampling.LANCZOS)
    visible=logo.getchannel('A').point(lambda a:255 if a>=32 else 0).getbbox()
    logo_x=round(1148-(visible[0]+visible[2])/2);logo_y=round(36-(visible[1]+visible[3])/2)
    bg.alpha_composite(logo,(logo_x,logo_y))
    for x in [8,1144]:dr.rounded_rectangle((x,80,x+128,624),8,fill='#18202d')
    dr.rounded_rectangle((184,136,1120,332),6,fill='#090f19')
    # The graph grid and axes are native components, not background pixels.
    bg.save(out/'onepage-surface.png')
    grid_line = definition('OnePageSpectralGridLine', [], [], 'ff222d40', ignore_mouse=True)
    zero_line = definition('OnePageSpectralZeroLine', [], [], 'ff39465b', ignore_mouse=True)
    marking_x, marking_y = 142, 133
    markings = []
    for hz in [20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000]:
        x = graphX + graphW * math.log(hz / 20) / math.log(1000)
        clipped_x = min(x, graphX + graphW - 1)
        markings.append(ui.entry(f'Frequency grid {hz}', grid_line, ui.obj(('version',1),('handleName','Data')), f'{clipped_x-marking_x:g} {graphY-marking_y} 1 {graphH}', 'No', 'Show', 'Always'))
        text = str(hz) if hz < 1000 else f'{hz/1000:g}k'
        tick = label(f'Frequency tick {hz}', text, f'{x-marking_x-26:g} {348-marking_y-12} 52 24', 18, muted, align='horizontallyCentred')
        markings.append(tick)
    for target_db, y in priority_axis_ticks(graphY, graphH):
        clipped_y = min(y, graphY + graphH - 1)
        kind = zero_line if target_db == 0 else grid_line
        markings.append(ui.entry(f'Priority grid {target_db:g}', kind, ui.obj(('version',1),('handleName','Data')), f'{graphX-marking_x} {clipped_y-marking_y:g} {graphW} 1', 'No', 'Show', 'Always'))
        tick = label(f'Priority dB tick {target_db:g}', f'{target_db:+g}' if target_db else '0', f'0 {y-marking_y-11:g} 38 22', 18, purple, align='right')
        markings.append(tick)
    marking_group = definition('OnePageSpectralMarkings', markings, [], ignore_mouse=True)
    frequency_readout=definition('OnePagePriorityFrequencyReadout',[label('value',None,'0 0 74 32',26,white,'Value',align='right')],[])
    priority_readout=definition('OnePagePriorityGainReadout',[label('value',None,'0 0 58 32',26,white,'Value',align='right')],[])
    children=[native('Bypass',bypass,'868 14 112 44',11),native('Priority Shape',shape,'444 18 156 36',9,invalidating=['IndexedEnabling/1/2/Parameter 10']),ui.entry('Priority Shape disabled',shapeDisabled,ui.obj(('version',1),('handleName','Data')),'444 18 156 36','No','Hide','Always',remap=[('Data','Parameter 9')],invalidating=['IndexedEnabling/0/2/Parameter 10']),native('Priority On/Off',enabled,'632 14 204 44',10),native('Spectrum View',spectra,'884 88 228 32',199),label('Frequency caption','Frequency','192 88 104 32',22,muted),native('Frequency',frequency_readout,'296 88 74 32',8),label('Frequency unit','Hz','378 90 40 28',20,muted),label('Priority caption','Priority gain','500 88 140 32',22,muted),native('Priority gain',priority_readout,'640 88 58 32',5),label('Priority unit','dB','706 90 40 28',20,muted)]
    # Scalar ColourBars use the ordinary VST parameter contract. Each parent
    # clips the native2px inset away, preserving4px columns and6px clear gaps.
    output_cell=definition('OnePageOutputSpectrumCell',[],[],'ffad83ff',ignore_mouse=True)
    for kind,start,y,direction,colour in [('input',200,234,'Up','40a4ff'),('processed',292,144,'Down','ad83ff')]:
        for i in range(92):
            handle=f'Parameter {start+i}'
            if direction=='Up':
                content=[colour_bar('Native spectrum fill',handle,'-2 -2 8 94','ff'+colour)]
            else:
                # Adjoining native rectangles grow downward directly from the
                # output level. There is no full-height purple background,
                # inverse mask, per-level image or generated path string.
                content=[ui.entry(f'Output cell {row}',output_cell,
                    ui.obj(('version',1),('handleName',handle)),f'0 {row*2} 4 2',
                    'No','Hide','Always',invalidating=[f'RangedEnabling/{1+row*91}/4095/4096/{handle}'])
                    for row in range(45)]
            column=definition('OnePage'+kind.title()+'Spectrum'+str(i),content,[],ignore_mouse=True)
            children.append(ui.entry(kind.title()+' spectrum '+str(i),column,ui.obj(('version',1),('handleName',handle)),f'{195+i*10} {y} 4 90','No','Hide','Always',invalidating=['RangedEnabling/1/2/3/Parameter 199',f'RangedEnabling/1/4095/4096/{handle}']))
    # A shared native alpha ramp shades both the bars and their dark backdrop.
    # It uses fixed vector rows, not generated images or per-setting artwork.
    shades={}
    for alpha in range(33):
        shades[alpha]=definition(f'OnePageSpectrumShade{alpha}',[],[],f'{alpha:02x}000000',ignore_mouse=True)
    for kind,y,up in [('Input',234,True),('Processed',144,False)]:
        rows=[]
        for row in range(90):
            distance=(89-row if up else row)/89.
            alpha=round(32*distance)
            rows.append(ui.entry(f'Spectrum gradient row {row}',shades[alpha],ui.obj(('version',1),('handleName','Data')),f'0 {row} 920 1','No','Show','Always'))
        ramp=definition('OnePage'+kind+'SpectrumShading',rows,[],ignore_mouse=True)
        children.append(ui.entry(kind+' spectral shading',ramp,ui.obj(('version',1),('handleName','Data')),f'192 {y} 920 90','No','Show','Always',remap=[('Data','Parameter 199')],invalidating=['RangedEnabling/1/2/3/Parameter 199']))
    # The background grid must not cut opaque notches across spectrum bars.
    children.insert(0,ui.entry('Spectral markings', marking_group, ui.obj(('version',1),('handleName','Data')), '142 133 1002 230', 'No', 'Show', 'Always', remap=[('Data','Parameter 10')]))
    graph_background=definition('OnePageSpectralBackground',[],[],'ff090f19',ignore_mouse=True)
    children.insert(0,ui.entry('Spectral background',graph_background,ui.obj(('version',1),('handleName','Parameter 199')),'192 144 920 180','No','Show','Always'))
    for active in (False,True):
        gate='IndexedEnabling/1/2/Parameter 10' if active else 'IndexedEnabling/0/2/Parameter 10'
        prefix='Priority curve ' if active else 'Inactive priority curve '
        colour='ffb69aff' if active else 'ff858b96'
        caps=[]
        for i in range(184):
            handle=f'Parameter {15+i}'
            # Compensate only the published monitor codec's reserved0/1
            # sentinels. Native truncation leaves at most1px vertical error.
            caps.append(ui.entry(prefix+str(i),'Meter',peak_cap(handle,3,colour),f'{i*5} -.5 5 181.5','No','Show','Always',invalidating=[gate,f'RangedEnabling/1/241/243/{handle}']))
        layer=definition('OnePage'+('Active' if active else 'Inactive')+'PriorityCurve',caps,[],ignore_mouse=True)
        children.append(ui.entry(prefix+'layer',layer,ui.obj(('version',1),('handleName','Parameter 10')),'192 144 920 180','No','Show','Always',invalidating=[gate]))
    for active in (False,True):
        gate='IndexedEnabling/1/2/Parameter 10' if active else 'IndexedEnabling/0/2/Parameter 10'
        name='Priority frequency / gain' if active else 'Inactive priority frequency / gain'
        image='priority-puck.png' if active else 'priority-puck-inactive.png'
        pad_data=ui.obj(('version',1),('xPositionHandle','Parameter 8'),('yPositionHandle','Parameter 5'),('image',image))
        if active:
            # XY dragging still edits both axes. Its parent explicitly selects
            # frequency for the data wheel; gain has its own readout focus stop.
            pad=ui.entry('Priority XY drag','XYPad',pad_data,'0 0 920 180','No','Show','Always')
            pad_kind=definition('OnePagePriorityXY',[pad],[])
            children.append(native(name,pad_kind,'192 144 920 180',8,invalidating=[gate]))
        else:
            children.append(ui.entry(name,'XYPad',pad_data,'192 144 920 180','No','Hide','Always',invalidating=[gate]))
    children.append(ui.entry('Priority disabled touch shield',priorityTouchShield,ui.obj(('version',1),('handleName','Data')),'192 144 920 180','No','Show','Always',invalidating=['IndexedEnabling/0/2/Parameter 10']))
    children += [native('Input',inputStrip,'8 80 128 544',384),native('Output',outputStrip,'1144 80 128 544',0),native('Threshold',threshold,'544 368 192 168',1),native('Speed',speed,'202 388 160 160',3),native('Knee',knee,'188 574 188 44',4),native('Tilt',tilt,'472 538 336 78',6),native('Auto Gain',auto,'880 574 236 44',2),native('Quick Match',quick,'300 14 112 44',12),native('Mix',mix,'918 388 160 160',7)]
    tab=get(page,'tabs')[0];put(tab,'tabName','Focus DX');put(tab,'componentDefinition',ui.component_definition([],children,'ff10141e',bg_image='onepage-surface.png'));put(tab,'qlinkBoundsData',['186 366 600 254','878 386 240 234','298 12 684 48','6 78 1268 548']);put(page,'tabs',[tab])
    lookup={get(d,'key'):d for d in defs};needed=set()
    def refs(v):
        if isinstance(v,ui.Obj):
            for k,item in v:
                if k in ('type','additionalData') and isinstance(item,str) and item in lookup and item not in needed:needed.add(item);refs(get(lookup[item],'value'))
                refs(item)
        elif isinstance(v,list):
            for item in v:refs(item)
    refs(get(tab,'componentDefinition'));put(get(page,'componentDefinitions'),'localComponentDefinitions',[d for d in defs if get(d,'key') in needed]);(out/'TUI.json').write_text(ui.dump_json(tree)+'\n')
    q=json.loads((out/'Q-Links.json').read_text());qmap=q['Screen Mode Q-Links']['map'][0];qmap['Tab']=qmap['SubTab']=1;qmap['Bank Direction']='RowTopDown';order=[13,14,15,16,9,10,11,12,5,6,7,8,1,2,3,4];values=[3,4,1,6,7,2,-1,-1,12,9,10,-1,384,0,-1,-1];qmap['Q-Links']={f'Q-Link {k}':v for k,v in zip(order,values)};q['Screen Mode Q-Links']['map']=[qmap];(out/'Q-Links.json').write_text(json.dumps(q,indent=2)+'\n')
    layout={'kit':'violet','qlinkGroups':'rows','pages':[{'name':'Focus DX','controls':[{'param':name,'widget':widget} for name,widget in [('Threshold','knob'),('Speed','knob'),('Tilt','fader'),('Mix','knob'),('Knee','switch'),('Auto Gain','switch'),('Priority Type','switch'),('Priority On/Off','switch'),('Input','fader'),('Output','fader'),('Quick Match','switch'),('Bypass','switch')]]}]};(root/'mpc/plugins/Focus DX/ui.json').write_text(json.dumps(layout,indent=2)+'\n')
    # Ship only artwork reachable from this native page and its overlays.
    references=set()
    def image_refs(v):
        if isinstance(v,str) and v.lower().endswith('.png'):references.add(v)
        elif isinstance(v,ui.Obj):
            for _,x in v:image_refs(x)
        elif isinstance(v,list):
            for x in v:image_refs(x)
    image_refs(tree)
    for asset in out.glob('*.png'):
        if asset.name not in references:asset.unlink()
    print('Generated one-page Focus DX UI with native graph, knobs, faders and stereo meters.')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--sdk',type=Path,required=True);p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2]);a=p.parse_args();build(a.sdk,a.root)
