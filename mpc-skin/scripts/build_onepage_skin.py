"""Generate the one-page MPC UI. Original artwork; IDX-inspired workflow."""
from pathlib import Path
import argparse,json,math,sys

# These are drawing scales only; neither changes parameter or DSP semantics.
PRIORITY_PROFILE_AXIS_DB=18.
def priority_axis_ticks(graph_y,graph_height):
    return [(step*PRIORITY_PROFILE_AXIS_DB/3.,graph_y+(3-step)*graph_height/6.) for step in range(3,-4,-1)]

def build(sdk,root):
    sys.path.insert(0,str(sdk/'tools'))
    import gen_ui as ui,make_ui_kit as kit
    from PIL import Image,ImageDraw,ImageFont,ImageOps
    out=root/'mpc/plugins/Focus DX/skins';out.mkdir(parents=True,exist_ok=True)
    get=lambda o,k:next(v for key,v in o if key==k)
    def put(o,k,v):
        for i,(key,_) in enumerate(o):
            if key==k:o[i]=(k,v);return
        o.append((k,v))
    tree=json.loads((out/'TUI.json').read_text(),object_pairs_hook=ui.Obj);page=get(tree,'pageData');defs=get(get(page,'componentDefinitions'),'localComponentDefinitions')
    white='fff0f1f7';muted='ffc4cede';blue='ff40a4ff';purple='ffad83ff'
    theme=kit.make_theme('violet',purple)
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
    def static_image(name,image,bounds):
        # Bind static artwork to a real boolean model, valid in either state.
        # The decoration has neither touch actions nor a hardware focus stop.
        width,height=bounds.split()[2:]
        artwork=ui.entry('Artwork','Image',ui.obj(('version',2),('imageType','Regular'),('colour','0'),('image',image)),f'0 0 {width} {height}','No','Show','Always')
        kind=definition('OnePage'+name.replace(' ',''),[artwork],[],ignore_mouse=True)
        return ui.entry(name,kind,ui.obj(('version',1),('handleName','Data')),bounds,'No','Show','Always',remap=[('Data','Parameter 10')],invalidating=['RangedEnabling/0/1/2/Parameter 10'])
    def native(name,kind,bounds,index):
        return ui.entry(name,kind,ui.obj(('version',1),('handleName','Data')),bounds,'Yes','Hide','Always',remap=[('Data',f'Parameter {index}')])
    def face_drag(bounds,handle='Data'):
        # ValueSlider supplies a rectangular, relative vertical drag surface.
        # Its transparent text keeps the separate artwork/readouts visible.
        style=get(ui.label_data('Value','00000000',26,'horizontallyCentred verticallyCentred'),'textStyle')
        data=ui.obj(('version',4),('knobType','ValueSlider'),('textStyle',style),('dragOrientation','Vertical'),('handleName',handle))
        return ui.entry('Full-face drag','Knob',data,bounds,'No','Show','Always')
    # Readouts occupy the faces; position indicators stay on the outer rings.
    def readout_knob_art(filename,size):
        static,geo=kit.knob_static(size,theme);rows=[]
        cx,cy,ring_in,ring_out,_,_=geo
        for frame in range(127):
            art=static.copy();angle=-kit.SWEEP/2+kit.SWEEP*frame/126
            if frame:kit.arc(art,cx,cy,ring_in,ring_out,-kit.SWEEP/2,angle,theme['accent'])
            kit.capsule(art,cx+math.sin(angle)*(ring_in+2),cy-math.cos(angle)*(ring_in+2),cx+math.sin(angle)*(ring_out-2),cy-math.cos(angle)*(ring_out-2),2.5,theme['pointer'])
            rows.extend(art.rows())
        kit.write_png(out/filename,size,rows)
    readout_knob_art('onepage-readout-knob.png',112)
    readout_knob_art('onepage-threshold-knob.png',128)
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
        return definition('OnePage'+name,[label('name',name,'16 4 128 32',26,white,align='horizontallyCentred'),ui.entry('rotary','Knob',ui.knob_filmstrip_data('onepage-readout-knob.png',127),'24 36 112 112','No','Show','Always'),label('value',None,'40 74 80 32',26,white,'Value',align='horizontallyCentred'),label('unit','ms' if name=='Speed' else '%','56 102 48 24',18,muted,align='horizontallyCentred'),face_drag('24 36 112 112')])
    # A grooved, horizontal thumbwheel. The center detent remains visible;
    # the cyan index and moving knurl indicate signed Tilt position.
    wheel=Image.new('RGBA',(192,36*127))
    face_mask=Image.new('L',(192,36));ImageDraw.Draw(face_mask).rounded_rectangle((10,4,181,31),13,fill=255)
    for frame in range(127):
        art=Image.new('RGBA',(192,36));d=ImageDraw.Draw(art)
        d.rounded_rectangle((0,0,191,35),9,fill='#080b12',outline='#526079',width=1)
        d.rounded_rectangle((3,3,188,32),7,fill='#020509')
        d.ellipse((5,7,18,29),fill='#273244',outline='#718098')
        d.ellipse((173,7,186,29),fill='#202a39',outline='#52627b')
        face=Image.new('RGBA',(192,36));pixels=face.load()
        for y in range(4,32):
            ny=(y-17.5)/14;vertical=max(0.,1-ny*ny)**.5
            gloss=22*math.exp(-((y-10)/3.4)**2)
            for x in range(10,182):
                nx=(x-95.5)/86;front=max(0.,1-nx*nx)**.5
                shade=round(15+70*(.25+.75*vertical)*front+gloss*front)
                pixels[x,y]=(shade,min(255,shade+6),min(255,shade+17),255)
        fd=ImageDraw.Draw(face)
        pitch=math.pi/16;phase=(frame%12)/12*pitch
        for ridge in range(-10,11):
            angle=ridge*pitch+phase
            if abs(angle)>=math.pi/2:continue
            x=round(95.5+85.5*math.sin(angle));front=math.cos(angle);width=1+round(front)
            fd.line((x,5,x,30),fill='#0c111a',width=width)
            light=round(42+78*front);fd.line((x+width,6,x+width,28),fill=(light,min(255,light+8),min(255,light+20)),width=1)
        marker=12+round(frame/126*168)
        fd.line((marker-2,6,marker-2,29),fill='#594779',width=1)
        fd.rectangle((marker-1,6,marker+1,29),fill='#ad83ff')
        face.putalpha(face_mask);art.alpha_composite(face)
        d=ImageDraw.Draw(art);d.line((96,33,96,35),fill='#f0f1f7',width=2)
        wheel.alpha_composite(art,(0,frame*36))
    wheel.save(out/'onepage-tilt-wheel.png')
    speed=knob('Speed')
    # A single clear graph and two integrated meter/fader strips.
    graphX,graphY,graphW,graphH=192,144,920,180
    for kind,colour,up in [('input',(64,164,255),True),('processed',(173,131,255),False)]:
        im=Image.new('RGBA',(10,90*73));d=ImageDraw.Draw(im)
        for frame in range(1,73):
            h=round(frame/72*90);base=frame*90
            for j in range(h):
                y=89-j if up else j;d.line((0,base+y,9,base+y),fill=(*colour,round(38+96*(j+1)/max(1,h))))
            edge=90-h if up else h-1;d.line((0,base+edge,9,base+edge),fill=(*colour,225))
        im.save(out/f'onepage-spectrum-{kind}.png')
    # New filenames avoid reusing assets from earlier 241/243-frame skins.
    for filename,colour in [('onepage-curve-243-edgeguard.png','#b69aff'),('onepage-curve-inactive-243-edgeguard.png','#858b96')]:
        im=Image.new('RGBA',(5,180*243));d=ImageDraw.Draw(im)
        for frame in range(1,242):
            y=frame*180+min(179,max(0,round((1-(frame-1)/240)*180)));d.rectangle((0,max(frame*180,y-1),4,min(frame*180+179,y+1)),fill=colour)
        im.save(out/filename)
    puck=Image.open(out/'priority-puck.png').convert('RGBA')
    grey=ImageOps.grayscale(puck).point(lambda v:round(v*.7))
    Image.merge('RGBA',(grey,grey,grey,puck.getchannel('A'))).save(out/'priority-puck-inactive.png')
    for kind in ['lowpass','highpass']:
        im=Image.new('RGBA',(36,28));d=ImageDraw.Draw(im)
        pts=[(2,7),(11,7),(25,22),(34,22)] if kind=='lowpass' else [(2,22),(11,22),(25,7),(34,7)]
        d.line(pts,fill='#d1d9e8',width=2);im.save(out/f'onepage-tilt-{kind}.png')
    tilt=definition('OnePageTiltWheel',[label('name','Tilt','48 0 64 28',26,white,align='right'),label('value',None,'128 0 112 28',26,white,'Value','WithSuffix[ dB]/Parameter 6'),ui.entry('Low-pass end','Image',ui.obj(('version',2),('imageType','Regular'),('colour','0'),('image','onepage-tilt-lowpass.png')),'0 40 36 28','No','Show','Always'),ui.entry('Tilt wheel','Knob',ui.knob_filmstrip_data('onepage-tilt-wheel.png',127,'Horizontal'),'48 36 192 36','No','Show','Always'),ui.entry('High-pass end','Image',ui.obj(('version',2),('imageType','Regular'),('colour','0'),('image','onepage-tilt-highpass.png')),'252 40 36 28','No','Show','Always')])
    # Reverse only Threshold's visual/touch handle; retain its physical dB readout.
    thresholdKnob=ui.knob_filmstrip_data('onepage-threshold-knob.png',127)
    put(thresholdKnob,'handleName','Invert/Parameter 1')
    threshold=definition('OnePageThresholdLarge',[label('name','Threshold','32 4 128 32',26,white,align='horizontallyCentred verticallyCentred'),ui.entry('Threshold knob','Knob',thresholdKnob,'32 36 128 128','No','Show','Always'),label('value',None,'48 78 96 40',32,white,'Value',align='horizontallyCentred'),label('unit','dB','72 110 48 26',20,muted,align='horizontallyCentred'),face_drag('32 36 128 128','Invert/Parameter 1')])
    mix=knob('Mix')
    def channel_strip(name,start,colour):
        # One spatial dB law covers both meter levels and gain positions.
        # Meter readings remain -60..+6 dBFS; gain remains -30..+24 dB.
        frames=109;meter_frames=133
        level_y=lambda db:11+round((24-db)/84*338)
        ticks=[24,12,0,-12,-24,-36,-48,-60]
        meter=Image.new('RGBA',(12,360*meter_frames));d=ImageDraw.Draw(meter)
        for frame in range(meter_frames):
            top=frame*360;db=-60+66*frame/(meter_frames-1);d.rectangle((0,top,11,top+359),fill='#101622')
            if frame:d.rectangle((0,top+level_y(db),11,top+level_y(-60)),fill=colour)
            for y in range(4,360,6):d.line((0,top+y,11,top+y),fill='#182333')
            if frame:d.line((0,top+level_y(db),11,top+level_y(db)),fill=colour,width=1)
        meter.save(out/f'onepage-{name.lower()}-meter.png')
        cap=Image.new('RGBA',(56,360*frames));d=ImageDraw.Draw(cap)
        for frame in range(frames):
            gain=-30+54*frame/(frames-1);y=frame*360+level_y(gain)
            d.rounded_rectangle((1,y-10,54,y+10),4,fill='#aab7ca',outline='#202c40',width=1)
            d.line((4,y-7,51,y-7),fill='#f1f4fa',width=1);d.line((4,y+7,51,y+7),fill=colour,width=2)
            d.text((28,y),'0' if gain==0 else f'{gain:+g}',font=font(18),anchor='mm',fill='#131a26')
        cap.save(out/f'onepage-{name.lower()}-cap.png')
        scale=Image.new('RGBA',(64,360));d=ImageDraw.Draw(scale)
        for db in ticks:d.line((0,level_y(db),63 if db==0 else 4,level_y(db)),fill=colour if db==0 else '#c4cede',width=2 if db==0 else 1)
        scale.save(out/f'onepage-{name.lower()}-shared-scale.png')
        accent=blue if name=='Input' else purple
        children=[label('name',name,'0 12 128 32',26,accent,align='horizontallyCentred verticallyCentred'),label('scale unit','dB','0 52 128 22',18,muted,align='horizontallyCentred verticallyCentred')]
        for channel,x in [(0,48),(1,64)]:children.append(ui.entry(f'{name} meter {start+channel}','Image',ui.obj(('version',2),('imageType','FilmStrip'),('colour','0'),('image',f'onepage-{name.lower()}-meter.png'),('numFrames',meter_frames),('handleName',f'Parameter {start+channel}')),f'{x} 88 12 360','No','Show','Always'))
        children.append(ui.entry(name+' shared scale','Image',ui.obj(('version',2),('imageType','Regular'),('colour','0'),('image',f'onepage-{name.lower()}-shared-scale.png')),'38 88 64 360','No','Show','Always'))
        for db in ticks:
            y=88+level_y(db);height=26 if db==0 else 22
            children.append(label('level '+str(db),f'{db:+d}' if db>0 else str(db),f'0 {y-height/2:g} 34 {height}',22 if db==0 else 18,white if db==0 else muted,align='right'))
        children += [ui.entry(name+' gain cap','Knob',ui.knob_filmstrip_data(f'onepage-{name.lower()}-cap.png',frames,'Vertical'),'36 88 56 360','No','Show','Always'),label('gain',None,'0 464 128 40',32,white,'Value',align='horizontallyCentred verticallyCentred'),label('gain caption','Gain (dB)','0 512 128 26',20,muted,align='horizontallyCentred verticallyCentred')]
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
    for hz in [20,50,100,200,500,1000,2000,5000,10000,20000]:
        x=graphX+graphW*math.log(hz/20)/math.log(1000);dr.line((x,graphY,x,graphY+graphH),fill='#222d40');dr.text((x,348),str(hz) if hz<1000 else f'{hz/1000:g}k',font=font(18,False),fill='#c4cede',anchor='mm')
    # Permanent pixels do not depend on a custom component's Data model.
    # The visible Priority profile and editing handle both use dB on the same scale.
    for target_db,y in priority_axis_ticks(graphY,graphH):
        dr.line((graphX,y,graphX+graphW,y),fill='#39465b' if target_db==0 else '#222d40')
        dr.text((180,y),f'{target_db:+g}' if target_db else '0',font=font(18,False),fill='#ad83ff',anchor='rm')
    bg.save(out/'onepage-surface.png')
    # Exact opaque copies restore only the gutters around the plot. They are
    # painted after curve strips and before the editing handle and controls.
    curve_masks=[('Priority plot top guard','onepage-curve-guard-top.png',(184,128,936,16)),('Priority plot bottom guard','onepage-curve-guard-bottom.png',(184,324,936,40))]
    for _,filename,(x,y,w,h) in curve_masks:bg.crop((x,y,x+w,y+h)).save(out/filename)
    children=[native('Bypass',bypass,'762 14 112 44',11),ui.entry('Priority Shape',shape,ui.obj(('version',1),('handleName','Data')),'354 18 156 36','Yes','Hide','Always',remap=[('Data','Parameter 9')],invalidating=['IndexedEnabling/1/2/Parameter 10']),ui.entry('Priority Shape disabled',shapeDisabled,ui.obj(('version',1),('handleName','Data')),'354 18 156 36','No','Hide','Always',remap=[('Data','Parameter 9')],invalidating=['IndexedEnabling/0/2/Parameter 10']),native('Priority On/Off',enabled,'534 14 204 44',10),native('Spectrum View',spectra,'884 88 228 32',199),label('Frequency caption','Frequency','192 88 104 32',22,muted),label('Frequency',None,'296 88 74 32',26,white,'Value','Parameter 8',align='right'),label('Frequency unit','Hz','378 90 40 28',20,muted),label('Priority caption','Priority gain','500 88 140 32',22,muted),label('Priority gain',None,'640 88 58 32',26,white,'Value','Parameter 5',align='right'),label('Priority unit','dB','706 90 40 28',20,muted)]
    for kind,start,y in [('input',200,234),('processed',292,144)]:
        for i in range(92):children.append(ui.entry(kind.title()+' spectrum '+str(i),'Image',ui.obj(('version',2),('imageType','FilmStrip'),('colour','0'),('image',f'onepage-spectrum-{kind}.png'),('numFrames',73),('handleName',f'Parameter {start+i}')),f'{192+i*10} {y} 10 90','No','Hide','Always',invalidating=['RangedEnabling/1/2/3/Parameter 199']))
    for active in (False,True):
        gate='IndexedEnabling/1/2/Parameter 10' if active else 'IndexedEnabling/0/2/Parameter 10'
        prefix='Priority curve ' if active else 'Inactive priority curve '
        image='onepage-curve-243-edgeguard.png' if active else 'onepage-curve-inactive-243-edgeguard.png'
        for i in range(184):children.append(ui.entry(prefix+str(i),'Image',ui.obj(('version',2),('imageType','FilmStrip'),('colour','0'),('image',image),('numFrames',243),('handleName',f'Parameter {15+i}')),f'{192+i*5} 144 5 180','No','Hide','Always',invalidating=[gate,f'RangedEnabling/1/241/243/Parameter {15+i}']))
    for name,image,bounds in curve_masks:children.append(static_image(name,image,' '.join(map(str,bounds))))
    for active in (False,True):
        gate='IndexedEnabling/1/2/Parameter 10' if active else 'IndexedEnabling/0/2/Parameter 10'
        name='Priority frequency / gain' if active else 'Inactive priority frequency / gain'
        image='priority-puck.png' if active else 'priority-puck-inactive.png'
        children.append(ui.entry(name,'XYPad',ui.obj(('version',1),('xPositionHandle','Parameter 8'),('yPositionHandle','Parameter 5'),('image',image)),'192 144 920 180','Yes' if active else 'No','Hide','Always',invalidating=[gate]))
    children.append(ui.entry('Priority disabled touch shield',priorityTouchShield,ui.obj(('version',1),('handleName','Data')),'192 144 920 180','No','Show','Always',invalidating=['IndexedEnabling/0/2/Parameter 10']))
    children += [native('Input',inputStrip,'8 80 128 544',384),native('Output',outputStrip,'1144 80 128 544',0),native('Threshold',threshold,'544 368 192 168',1),native('Speed',speed,'202 388 160 160',3),native('Knee',knee,'188 574 188 44',4),native('Tilt',tilt,'496 538 288 78',6),native('Auto Gain',auto,'880 574 236 44',2),native('Quick Match',quick,'202 14 112 44',12),native('Mix',mix,'918 388 160 160',7)]
    tab=get(page,'tabs')[0];put(tab,'tabName','Focus DX');put(tab,'componentDefinition',ui.component_definition([],children,'ff10141e',bg_image='onepage-surface.png'));put(tab,'qlinkBoundsData',['186 366 600 254','878 386 240 234','200 12 540 48','6 78 1268 548']);put(page,'tabs',[tab])
    # Tile oversized filmstrips spatially, preserving every source pixel/frame.
    # The host loads each PNG separately; keep both dimensions below 16384.
    # Local components retain the original bounds, model and visibility gates.
    def tile_filmstrips(value):
        if isinstance(value,ui.Obj):
            component=next((v for k,v in value if k=='componentData'),None)
            if component is not None:
                kind=get(component,'type');data=get(component,'data')
                field='filmStrip' if kind=='Knob' else 'image'
                filename=next((v for k,v in data if k==field),None)
                frames=next((v for k,v in data if k=='numFrames'),0)
                if kind in ('Image','Knob') and filename and frames:
                    with Image.open(out/filename) as source:
                        width,height=source.size
                        if height>=16384:
                            assert height%frames==0
                            frame_height=height//frames
                            parts=math.ceil(height/16383)
                            tile_height=math.ceil(frame_height/parts)
                            tiles=[]
                            for y in range(0,frame_height,tile_height):
                                h=min(tile_height,frame_height-y)
                                name=f'{Path(filename).stem}-tile-{y}.png'
                                tile=Image.new('RGBA',(width,h*frames))
                                for frame in range(frames):
                                    tile.paste(source.crop((0,frame*frame_height+y,width,frame*frame_height+y+h)),(0,frame*h))
                                tile.save(out/name)
                                tiles.append(ui.entry(f'Tile {y}','Image',ui.obj(('version',2),('imageType','FilmStrip'),('colour','0'),('image',name),('numFrames',frames),('handleName','Data')),f'0 {y} {width} {h}','No','Show','Always'))
                            if kind=='Knob':tiles.append(face_drag(f'0 0 {width} {frame_height}'))
                            model=get(data,'handleName')
                            wrapper=definition('Tiled'+Path(filename).stem.replace('-','_'),tiles,[],ignore_mouse=kind=='Image')
                            put(component,'type',wrapper)
                            put(component,'data',ui.obj(('version',1),('handleName','Data')))
                            put(value,'handle remapping',ui.obj(('version',1),('map',[ui.obj(('key','Data'),('value',model))])))
                            return
            for _,child in list(value):tile_filmstrips(child)
        elif isinstance(value,list):
            for child in list(value):tile_filmstrips(child)
    tile_filmstrips(get(tab,'componentDefinition'))
    for item in list(defs):tile_filmstrips(get(item,'value'))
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
    print('Generated one-page Focus DX UI, four colored stereo meters, Input/Output gain faders.')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--sdk',type=Path,required=True);p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2]);a=p.parse_args();build(a.sdk,a.root)
